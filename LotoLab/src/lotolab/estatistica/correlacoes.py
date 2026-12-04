"""Pares (M13), trios (M14), grafo de coocorrência (M16) e informação mútua temporal (M24)."""

from __future__ import annotations

from itertools import combinations
from math import comb

import numpy as np

P_PAR = 15 * 14 / (25 * 24)
P_TRIO = comb(22, 12) / comb(25, 15)
IU = np.triu_indices(25, 1)


def contagens_pares(mat: np.ndarray) -> np.ndarray:
    m = mat.astype(np.int32)
    return (m.T @ m)[IU]  # 300


def z_pares(mat: np.ndarray) -> np.ndarray:
    n = len(mat)
    return (contagens_pares(mat) - n * P_PAR) / np.sqrt(n * P_PAR * (1 - P_PAR))


def z_pares_condicional(mat: np.ndarray) -> np.ndarray:
    """Pares relativos às marginais OBSERVADAS: e_ij = n·f_i·f_j·(0,35/0,36). Separa efeito de par do marginal."""
    n = len(mat)
    f = mat.mean(axis=0)
    e = n * np.outer(f, f)[IU] * (P_PAR / 0.36)
    return (contagens_pares(mat) - e) / np.sqrt(e * (1 - e / n))


def contagens_trios(mat: np.ndarray) -> np.ndarray:
    m = mat.astype(np.int32)
    pares = m[:, :, None] * m[:, None, :]  # (n,25,25)
    cont = np.einsum("nij,nk->ijk", pares, m, optimize=True)
    idx = np.array(list(combinations(range(25), 3)))
    return cont[idx[:, 0], idx[:, 1], idx[:, 2]]  # 2300


def z_trios(mat: np.ndarray) -> np.ndarray:
    n = len(mat)
    return (contagens_trios(mat) - n * P_TRIO) / np.sqrt(n * P_TRIO * (1 - P_TRIO))


def tabela_pares(mat: np.ndarray, top: int = 15) -> list[dict]:
    z = z_pares(mat)
    c = contagens_pares(mat)
    ordem = np.argsort(-np.abs(z))[:top]
    return [{"par": (int(IU[0][i]) + 1, int(IU[1][i]) + 1), "contagem": int(c[i]), "esperado": len(mat) * P_PAR,
             "z": float(z[i])} for i in ordem]


def grafo_comunidades(mat: np.ndarray, limiar_z: float = 2.0) -> dict:
    """M16 (exploratório): arestas com |z| >= limiar; componentes conexas das arestas positivas."""
    z = z_pares(mat)
    arestas = [(int(IU[0][i]) + 1, int(IU[1][i]) + 1, float(z[i])) for i in range(300) if abs(z[i]) >= limiar_z]
    pai = list(range(26))

    def raiz(x):
        while pai[x] != x:
            pai[x] = pai[pai[x]]
            x = pai[x]
        return x

    for a, b, w in arestas:
        if w > 0:
            pai[raiz(a)] = raiz(b)
    comp: dict[int, list[int]] = {}
    for d in range(1, 26):
        comp.setdefault(raiz(d), []).append(d)
    return {"limiar_z": limiar_z, "arestas": arestas, "esperado_nulo_aprox": 300 * 0.0455,
            "componentes_positivas": [c for c in comp.values() if len(c) > 1],
            "aviso": "exploratório; centenas de pares geram ~14 arestas |z|>=2 por acaso"}


def informacao_mutua_lag(mat: np.ndarray, lag: int = 1) -> np.ndarray:
    """M24: MI (nats) entre presença em t-lag e t por dezena, com correção de Miller–Madow."""
    a, b = mat[:-lag].astype(np.int64), mat[lag:].astype(np.int64)
    n = len(a)
    out = np.empty(25)
    for d in range(25):
        conj = np.bincount(a[:, d] * 2 + b[:, d], minlength=4) / n
        pa = np.array([1 - a[:, d].mean(), a[:, d].mean()])
        pb = np.array([1 - b[:, d].mean(), b[:, d].mean()])
        mi = 0.0
        for i in range(2):
            for j in range(2):
                p = conj[i * 2 + j]
                if p > 0:
                    mi += p * np.log(p / (pa[i] * pb[j]))
        # Miller–Madow: viés ≈ (células_conj - células_a - células_b + 1)/(2n) = 1/(2n)
        out[d] = mi - 1 / (2 * n)
    return out
