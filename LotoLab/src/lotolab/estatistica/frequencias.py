"""Frequências, Z, binomial, convergência, janelas móveis, EWMA, regressão à média (M01, M02, M04, M05, M08–M10)."""

from __future__ import annotations

import numpy as np
from scipy import stats

from ..financeiro.risco import wilson

P = 0.6


def contagens(mat: np.ndarray) -> np.ndarray:
    return mat.sum(axis=0).astype(np.int64)


def chi2_uniformidade(mat: np.ndarray) -> float:
    """sum((c_i - 0,6n)^2) / (0,25 n) — aproximação qui-quadrado com 24 g.l. (seção 6.2)."""
    n = len(mat)
    c = contagens(mat)
    return float(((c - P * n) ** 2).sum() / (0.25 * n))


def zscores(mat: np.ndarray) -> np.ndarray:
    n = len(mat)
    return (contagens(mat) - P * n) / np.sqrt(0.24 * n)


def tabela_dezenas(mat: np.ndarray) -> list[dict]:
    """M04/M05: contagem, proporção, IC de Wilson, Z e p binomial bruto por dezena."""
    n = len(mat)
    c = contagens(mat)
    z = zscores(mat)
    out = []
    for i in range(25):
        lo, hi = wilson(int(c[i]), n)
        out.append({"dezena": i + 1, "contagem": int(c[i]), "esperado": P * n, "proporcao": c[i] / n,
                    "ic95": (lo, hi), "z": float(z[i]),
                    "p_binomial": float(stats.binomtest(int(c[i]), n, P).pvalue)})
    return out


def convergencia(mat: np.ndarray) -> np.ndarray:
    """M01: frequência relativa acumulada (n, 25)."""
    acum = np.cumsum(mat, axis=0)
    return acum / np.arange(1, len(mat) + 1)[:, None]


def media_movel(mat: np.ndarray, janela: int) -> np.ndarray:
    """M09: frequência na janela que TERMINA no concurso anterior ao alvo (linha t usa t-janela..t-1)."""
    acum = np.vstack([np.zeros((1, 25)), np.cumsum(mat, axis=0)])
    out = np.full((len(mat), 25), np.nan)
    for t in range(janela, len(mat)):
        out[t] = (acum[t] - acum[t - janela]) / janela
    return out


def ewma(mat: np.ndarray, meia_vida: float) -> np.ndarray:
    """M10: EWMA causal (linha t usa apenas concursos < t), inicializada em 0,6."""
    alfa = 1 - 0.5 ** (1 / meia_vida)
    out = np.empty((len(mat), 25))
    e = np.full(25, P)
    for t in range(len(mat)):
        out[t] = e
        e = (1 - alfa) * e + alfa * mat[t]
    return out


def ranking_acumulado(mat: np.ndarray, desempate: np.ndarray) -> np.ndarray:
    """M08: ordem quente->fria com empate determinístico."""
    return np.lexsort((desempate, -contagens(mat)))


def regressao_media(mat: np.ndarray, bloco: int = 100) -> float:
    """M02: correlação entre desvio no bloco k e desvio no bloco k+1 (por dezena, agregada).

    Sob o nulo a correlação esperada é ~0 (blocos independentes); compensação implicaria negativa,
    persistência positiva. Significância por simulação nula.
    """
    nb = len(mat) // bloco
    if nb < 3:
        return float("nan")
    blocos = mat[: nb * bloco].reshape(nb, bloco, 25).sum(axis=1) - P * bloco
    a, b = blocos[:-1].ravel(), blocos[1:].ravel()
    return float(np.corrcoef(a, b)[0, 1])


def expectativa_condicional(c: int, n: int, k: int) -> float:
    """(c + 0,6k)/(n+k): sem compensação do déficit absoluto (seção 6.1)."""
    return (c + P * k) / (n + k)


def grupos_futuros(mat: np.ndarray, janela: int, inicio: int) -> dict:
    """Frequência futura dos grupos atrasado/neutro/adiantado definidos pela janela anterior (causal)."""
    acum = np.vstack([np.zeros((1, 25)), np.cumsum(mat, axis=0)])
    tot = {"atrasado": [0, 0], "neutro": [0, 0], "adiantado": [0, 0]}
    for t in range(max(inicio, janela), len(mat)):
        dev = (acum[t] - acum[t - janela]) - P * janela
        ordem = np.argsort(dev, kind="stable")
        grupos = {"atrasado": ordem[:8], "neutro": ordem[8:17], "adiantado": ordem[17:]}
        for g, idx in grupos.items():
            tot[g][0] += int(mat[t, idx].sum())
            tot[g][1] += len(idx)
    out = {}
    for g, (k, n) in tot.items():
        lo, hi = wilson(k, n)
        out[g] = {"presencas": k, "oportunidades": n, "taxa": k / n if n else None, "ic95": (lo, hi)}
    tabela = np.array([[v[0], v[1] - v[0]] for v in tot.values()])
    out["chi2_homogeneidade_p"] = float(stats.chi2_contingency(tabela)[1])
    return out
