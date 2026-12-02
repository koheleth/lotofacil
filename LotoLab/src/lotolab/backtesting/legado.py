"""Adaptador do estudo anterior (``simulacao_lotofacil.py``) para regressão — seção 2.2.

Preserva a lógica e as seeds originais; a única troca é a leitura do XLSX (``artifact_tool`` ->
``Historico`` do LotoLab). Não é a arquitetura definitiva do backtest.
"""

from __future__ import annotations

import csv
import io
import json
import zipfile
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

from ..core.bitmask import masks_from_indices
from ..core.combinacoes import universo
from ..data.repositorio import Historico
from ..otimizacao.templates import templates_legado

SEED_RANK = 10013843
SEED_CONTROLE = 20261202
NS = [2, 4, 6, 10]
FIX = np.zeros(16, dtype=np.int16)
FIX[11:14] = [7, 14, 35]


def _exato_legado(patterns) -> dict:
    masks = universo()
    exact = {}
    for s, p in patterns.items():
        hs = [np.bitwise_count(masks & masks_from_indices(b)) for b in p]
        H = np.stack(hs, axis=1)
        for n in NS:
            h = H[:, :n]
            r = FIX[h].sum(axis=-1)
            exact[(s, n)] = [float((h.max(axis=1) >= 11).mean()), float((r >= n * 3.5).mean()),
                             float((r > n * 3.5).mean()), float((h.max(axis=1) >= 14).mean())]
    return exact


def executar_legado(hist: Historico, com_controle: bool = True) -> dict:
    """Executa o estudo legado sobre a base importada. Retorna resultados + linhas de detalhe."""
    D = hist.matriz().astype(np.int8)
    if len(D) < 3843 or list(hist.concursos[:3843]) != list(range(1, 3844)):
        raise ValueError("o adaptador legado exige os concursos 1..3843")
    D = D[:3843]
    C = np.vstack([np.zeros(25, dtype=int), D.cumsum(axis=0)])
    N, start = 3843, 1000
    T = N - start
    patterns = templates_legado()
    exact = _exato_legado(patterns)
    rr = np.random.default_rng(SEED_RANK)
    tie = rr.random((T, 25))
    perm = np.argsort(tie, axis=1)
    counts50 = C[start:N] - C[start - 50:N - 50]
    countsall = C[start:N]
    ranks = {"Neutro": perm, "Quentes50": np.lexsort((tie, -counts50), axis=1),
             "Frias50": np.lexsort((tie, counts50), axis=1),
             "QuentesTotal": np.lexsort((tie, -countsall), axis=1),
             "FriasTotal": np.lexsort((tie, countsall), axis=1)}
    actual = D[start:]
    out, details = [], []
    for s, p in patterns.items():
        for label, rank in ranks.items():
            if s == "Disperso" and label != "Neutro":
                continue
            bets = rank[:, p]
            H = np.take_along_axis(actual[:, None, :], bets, axis=2).sum(axis=2)
            for n in NS:
                h = H[:, :n]
                r = FIX[h].sum(axis=-1)
                nwin = (h >= 11).sum(axis=1)
                counts = [int((h == k).sum()) for k in range(11, 16)]
                recover = int((r >= n * 3.5).sum())
                p0 = exact[(s, n)][1]
                out.append({"estrutura": s, "criterio": label, "jogos": n, "premios": counts,
                            "premiados": int((nwin > 0).sum()), "multiplos": int((nwin > 1).sum()),
                            "recuperados": recover, "lucro": int((r > n * 3.5).sum()), "receita": int(r.sum()),
                            "media": float(h.mean()), "p0": p0, "pvalor": binomtest(recover, T, p0).pvalue,
                            "periodos": [int((r[a:b] >= n * 3.5).sum()) for a, b in [(0, 1000), (1000, 2000),
                                                                                         (2000, T)]]})
                for i in range(T):
                    details.append([i + 1001, s, label, n, *[int((h[i] == k).sum()) for k in range(11, 16)],
                                    int(r[i]), n * 3.5, int(r[i] >= n * 3.5),
                                    " | ".join(" ".join(f"{x + 1:02d}" for x in sorted(b)) for b in bets[i, :n])])
    aleatorio = None
    if com_controle:
        rep = 100
        rng2 = np.random.default_rng(SEED_CONTROLE)
        sums = {n: np.zeros(4) for n in NS}
        for _ in range(rep):
            b = np.argsort(rng2.random((T, 10, 25)), axis=2)[:, :, :15]
            b.sort(axis=2)
            for j in range(1, 10):
                dupe = np.any(np.all(b[:, j, None, :] == b[:, :j, :], axis=2), axis=1)
                while dupe.any():
                    b[dupe, j, :] = np.sort(np.argsort(rng2.random((dupe.sum(), 25)), axis=1)[:, :15], axis=1)
                    dupe = np.any(np.all(b[:, j, None, :] == b[:, :j, :], axis=2), axis=1)
            h = np.take_along_axis(actual[:, None, :], b, axis=2).sum(axis=2)
            for n in NS:
                hh = h[:, :n]
                r = FIX[hh].sum(axis=-1)
                sums[n] += [(hh.max(axis=1) >= 11).mean(), (r >= n * 3.5).mean(), r.mean() / (n * 3.5),
                            (hh.max(axis=1) >= 14).mean()]
        aleatorio = {str(n): (sums[n] / rep).tolist() for n in NS}
    return {"T": T, "resultados": out, "exato": {f"{s}-{n}": v for (s, n), v in exact.items()},
            "aleatorio": aleatorio, "detalhes": details}


def ler_referencia(arquivo_zip: str | Path) -> tuple[dict, list[list[str]]]:
    with zipfile.ZipFile(arquivo_zip) as z:
        js = json.loads(z.read("lotofacil_resultados.json"))
        texto = z.read("lotofacil_simulacao_concurso_a_concurso.csv").decode("utf-8-sig")
    linhas = list(csv.reader(io.StringIO(texto), delimiter=";"))
    return js, linhas


def _fmt_linha(r: list) -> list[str]:
    return [str(x) for x in r]


def comparar(novo: dict, arquivo_zip: str | Path, tol: float = 1e-9) -> dict:
    """Compara resultados reexecutados com JSON e CSV de referência. Nada é ajustado."""
    ref, linhas = ler_referencia(arquivo_zip)
    difs: list[dict] = []
    if ref["T"] != novo["T"]:
        difs.append({"campo": "T", "ref": ref["T"], "novo": novo["T"]})
    chave = lambda v: (v["estrutura"], v["criterio"], v["jogos"])  # noqa: E731
    rmap = {chave(v): v for v in ref["resultados"]}
    nmap = {chave(v): v for v in novo["resultados"]}
    if set(rmap) != set(nmap):
        difs.append({"campo": "modelos", "so_ref": sorted(set(rmap) - set(nmap)),
                     "so_novo": sorted(set(nmap) - set(rmap))})
    for k in sorted(set(rmap) & set(nmap)):
        for campo, vr in rmap[k].items():
            vn = nmap[k][campo]
            igual = (abs(vr - vn) <= tol * max(1.0, abs(vr))) if isinstance(vr, float) else vr == vn
            if not igual:
                difs.append({"modelo": k, "campo": campo, "ref": vr, "novo": vn})
    for k, vr in ref["exato"].items():
        vn = novo["exato"].get(k)
        if vn is None or max(abs(a - b) for a, b in zip(vr, vn, strict=True)) > tol:
            difs.append({"exato": k, "ref": vr, "novo": vn})
    if novo.get("aleatorio") is not None:
        for k, vr in ref["aleatorio"].items():
            vn = novo["aleatorio"][k]
            if max(abs(a - b) for a, b in zip(vr, vn, strict=True)) > tol:
                difs.append({"aleatorio": k, "ref": vr, "novo": vn})
    cab, corpo = linhas[0], linhas[1:]
    novas = [_fmt_linha(r) for r in novo["detalhes"]]
    linhas_dif = [i for i, (a, b) in enumerate(zip(corpo, novas, strict=False)) if a != b]
    # agregados conferidos linha a linha a partir do próprio CSV de referência
    agreg_dif = []
    por_modelo: dict[tuple, list] = {}
    for r in corpo:
        por_modelo.setdefault((r[1], r[2], int(r[3])), []).append(r)
    for k, rows in por_modelo.items():
        v = rmap.get(k)
        if v is None:
            continue
        premios = [sum(int(r[4 + j]) for r in rows) for j in range(5)]
        rec = sum(int(r[11]) for r in rows)
        receita = sum(int(r[9]) for r in rows)
        if premios != v["premios"] or rec != v["recuperados"] or receita != v["receita"]:
            agreg_dif.append({"modelo": k, "csv": [premios, rec, receita],
                              "json": [v["premios"], v["recuperados"], v["receita"]]})
    return {
        "modelos_ref": len(rmap), "modelos_novo": len(nmap), "linhas_csv_ref": len(corpo),
        "linhas_novas": len(novas), "cabecalho_csv": cab, "linhas_diferentes": len(linhas_dif),
        "primeiras_linhas_diferentes": linhas_dif[:10], "diferencas_json": difs,
        "csv_vs_json_agregados": agreg_dif, "identico": not difs and not linhas_dif and len(corpo) == len(novas)
        and not agreg_dif,
    }


FIXTURE_HIBRIDO_Q50_2 = {"recuperados": 616, "lucro": 134, "multiplos": 44, "premios": [559, 91, 10, 0, 0],
                         "receita_cents": 553700, "custo_cents": 1990100, "periodos": [230, 216, 170]}
