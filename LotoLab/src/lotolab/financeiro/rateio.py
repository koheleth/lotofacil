"""Popularidade das combinações e efeito no rateio de 14/15 pontos.

Prêmios de 14 e 15 são divididos entre os ganhadores. A escolha das dezenas NÃO muda a chance de acertar, mas
combinações pouco jogadas dividem com menos gente. Este módulo:

1. importa rateios e nº de ganhadores por concurso (arquivo manual; nenhum dado é inventado);
2. calcula features de "popularidade" de uma combinação (sequências, linhas/colunas completas do volante 5×5,
   repetição do concurso anterior, ímpares, soma);
3. com dados de ganhadores, ajusta uma regressão de Poisson: ganhadores_15(S) ~ Poisson(apostas/D · exp(β·x(S)));
4. converte a popularidade estimada em multiplicador do rateio: com K outros ganhadores ~ Poisson(λ), a fração
   esperada do prêmio é E[1/(1+K)] = (1 − e^{−λ})/λ.

Sem dados de ganhadores o índice é apenas HEURÍSTICO (não calibrado) e é rotulado assim.
"""

from __future__ import annotations

import csv
import hashlib
import math
import sqlite3
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ..core.bitmask import N_DEZENAS, decode
from ..core.combinacoes import D

FEATURES = ["maior_sequencia", "linhas_completas", "colunas_completas", "repetidas_anterior", "desvio_impares",
            "desvio_soma"]


def features_popularidade(mask: int, anterior: int | None = None) -> np.ndarray:
    """Vetor de features de uma combinação (anterior = resultado do concurso anterior, se conhecido)."""
    d = decode(mask)
    presente = np.zeros(N_DEZENAS + 2, dtype=bool)
    presente[list(d)] = True
    seq = melhor = 0
    for i in range(1, N_DEZENAS + 1):
        seq = seq + 1 if presente[i] else 0
        melhor = max(melhor, seq)
    grade = presente[1:26].reshape(5, 5)  # linha k = dezenas 5k+1..5k+5 (volante)
    linhas = int(grade.all(axis=1).sum())
    colunas = int(grade.all(axis=0).sum())
    rep = (int(mask) & int(anterior)).bit_count() if anterior is not None else 9
    impares = sum(1 for x in d if x % 2)
    return np.array([melhor, linhas, colunas, rep - 9, abs(impares - 7.8), abs(sum(d) - 195) / 10], dtype=float)


def indice_heuristico(mask: int, anterior: int | None = None) -> float:
    """Índice NÃO CALIBRADO: soma de desvios em direção a padrões tidos como populares (≥ 0; 0 = típico)."""
    x = features_popularidade(mask, anterior)
    return float(max(0, x[0] - 4) + 2 * x[1] + 2 * x[2] + max(0, x[3]) / 2)


def fracao_esperada(lam: float) -> float:
    """E[1/(1+K)], K ~ Poisson(λ): fração do prêmio que cabe a um ganhador dado λ outros esperados."""
    if lam < 1e-12:
        return 1.0
    return (1 - math.exp(-lam)) / lam


@dataclass
class ModeloPopularidade:
    beta: np.ndarray  # coeficientes das FEATURES (escala exp)
    intercepto: float
    faixa: int
    n: int
    deviance_reducao: float | None
    calibrado: bool

    def lambda_relativo(self, x: np.ndarray) -> float:
        return float(math.exp(self.intercepto + x @ self.beta))

    def multiplicador(self, x: np.ndarray, x_medio: np.ndarray | None = None) -> float:
        """Fração esperada para a combinação ÷ fração para uma combinação de popularidade média."""
        base = x_medio if x_medio is not None else np.zeros_like(x)
        return fracao_esperada(self.lambda_relativo(x)) / fracao_esperada(self.lambda_relativo(base))


def ajustar_poisson(X: np.ndarray, ganhadores: np.ndarray, exposicao: np.ndarray | None = None,
                    faixa: int = 15, l2: float = 1e-3) -> ModeloPopularidade:
    """MLE da regressão de Poisson com offset log(exposição), por Newton–Raphson (sem dependência extra).

    ``ganhadores`` = nº de ganhadores observados no concurso cujo resultado tinha features X. Para a faixa 15,
    exposição = apostas/D (prob. de um bilhete aleatório ser igual ao resultado).
    """
    X = np.asarray(X, float)
    y = np.asarray(ganhadores, float)
    off = np.log(np.asarray(exposicao, float)) if exposicao is not None else np.zeros(len(y))
    A = np.column_stack([np.ones(len(y)), X])
    w = np.zeros(A.shape[1])
    w[0] = math.log(max(y.mean(), 1e-9)) - off.mean()
    for _ in range(100):
        mu = np.exp(np.clip(off + A @ w, -50, 50))
        g = A.T @ (y - mu) - l2 * np.r_[0, w[1:]]
        H = A.T @ (A * mu[:, None]) + l2 * np.diag(np.r_[0, np.ones(len(w) - 1)])
        passo = np.linalg.solve(H, g)
        w += passo
        if np.abs(passo).max() < 1e-10:
            break
    mu = np.exp(off + A @ w)
    mu0 = np.exp(off + math.log(max(y.sum(), 1e-9) / np.exp(off).sum()))

    def dev(m):
        with np.errstate(divide="ignore", invalid="ignore"):
            t = np.where(y > 0, y * np.log(y / m), 0.0)
        return float(2 * (t - (y - m)).sum())
    d0, d1 = dev(mu0), dev(mu)
    return ModeloPopularidade(w[1:], float(w[0]), faixa, len(y), (d0 - d1) / d0 if d0 > 0 else None, True)


# ------------------------------------------------------------------ importação manual de rateios

COLUNAS = {"concurso": ("concurso",), "ganhadores_15": ("ganhadores_15", "ganhadores 15", "ganhadores15"),
           "rateio_15": ("rateio_15", "rateio 15", "premio_15"), "ganhadores_14": ("ganhadores_14", "ganhadores 14"),
           "rateio_14": ("rateio_14", "rateio 14", "premio_14"), "arrecadacao": ("arrecadacao", "arrecadação",
                                                                               "arrecadacao_total")}


def _valor(txt: str | None) -> int | None:
    """'1.234.567,89' ou '1234567.89' -> centavos; vazio -> None (desconhecido, nunca zero)."""
    if txt is None or str(txt).strip() in ("", "-", "NA", "N/A"):
        return None
    s = str(txt).strip().replace("R$", "").replace(" ", "")
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    return int(round(float(s) * 100))


def _inteiro(txt: str | None) -> int | None:
    if txt is None or str(txt).strip() in ("", "-", "NA", "N/A"):
        return None
    return int(str(txt).strip().replace(".", ""))


def importar_rateios(con: sqlite3.Connection, dataset_id: int, arquivo: str | Path) -> dict:
    """CSV (';' ou ',') com colunas: concurso; ganhadores_15; rateio_15; ganhadores_14; rateio_14; [arrecadacao].

    Valores em reais (formato pt-BR aceito). Células vazias = desconhecido (NULL), nunca zero.
    """
    p = Path(arquivo)
    dados = p.read_bytes()
    sha = hashlib.sha256(dados).hexdigest()
    texto = dados.decode("utf-8-sig")
    delim = ";" if texto[:2000].count(";") >= texto[:2000].count(",") else ","
    linhas = list(csv.DictReader(texto.splitlines(), delimiter=delim))
    if not linhas:
        raise ValueError("arquivo de rateios vazio")
    mapa = {}
    for chave, nomes in COLUNAS.items():
        col = next((c for c in linhas[0] if c and c.strip().lower() in nomes), None)
        if col is None and chave in ("concurso", "ganhadores_15"):
            raise ValueError(f"coluna obrigatória ausente: {chave}")
        mapa[chave] = col
    ja = con.execute("SELECT id FROM payout_import WHERE sha256=?", (sha,)).fetchone()
    if ja:
        return {"payout_import_id": ja[0], "linhas": len(linhas), "novo": False}
    from ..data.repositorio import agora
    reg_payout, reg_vendas = [], []
    with con:
        cur = con.execute("INSERT INTO payout_import(source, sha256, imported_at, rows) VALUES(?,?,?,?)",
                          (str(p), sha, agora(), len(linhas)))
        imp = cur.lastrowid
        for r in linhas:
            c = _inteiro(r[mapa["concurso"]])
            for faixa in (15, 14):
                g = _inteiro(r.get(mapa[f"ganhadores_{faixa}"])) if mapa[f"ganhadores_{faixa}"] else None
                v = _valor(r.get(mapa[f"rateio_{faixa}"])) if mapa[f"rateio_{faixa}"] else None
                reg_payout.append((dataset_id, c, faixa, v, g, f"manual:{p.name}:{sha[:12]}", agora()))
            if mapa["arrecadacao"]:
                reg_vendas.append((imp, c, _valor(r.get(mapa["arrecadacao"]))))
        con.executemany("INSERT OR REPLACE INTO payout VALUES(?,?,?,?,?,?,?)", reg_payout)
        con.executemany("INSERT OR REPLACE INTO contest_sales VALUES(?,?,?)", reg_vendas)
    return {"payout_import_id": imp, "linhas": len(linhas), "novo": True, "sha256": sha}


def ajustar_do_banco(con: sqlite3.Connection, hist, faixa: int = 15,
                     preco_cents: int = 350) -> ModeloPopularidade | None:
    """Ajusta o modelo com os concursos que têm nº de ganhadores conhecido (e arrecadação, se houver)."""
    linhas = con.execute("SELECT contest_id, winners FROM payout WHERE dataset_id=? AND hits=? AND winners IS NOT NULL"
                         " ORDER BY contest_id", (hist.dataset_id, faixa)).fetchall()
    vendas = dict(con.execute("SELECT contest_id, sales_cents FROM contest_sales WHERE sales_cents IS NOT NULL"))
    X, y, expo = [], [], []
    for c, g in linhas:
        try:
            i = hist.indice(c)
        except KeyError:
            continue
        ant = int(hist.masks[i - 1]) if i > 0 else None
        X.append(features_popularidade(int(hist.masks[i]), ant))
        y.append(g)
        expo.append((vendas[c] / preco_cents) / D if c in vendas else 1.0)
    if len(y) < 50:
        return None
    return ajustar_poisson(np.array(X), np.array(y), np.array(expo), faixa)
