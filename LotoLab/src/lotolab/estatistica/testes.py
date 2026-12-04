"""Testes de hipótese e correções de multiplicidade (M29)."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
from scipy import stats


def holm(p: Sequence[float]) -> np.ndarray:
    p = np.asarray(p, dtype=float)
    n = len(p)
    if n == 0:
        return p
    ordem = np.argsort(p)
    ajust = np.empty(n)
    acum = 0.0
    for i, idx in enumerate(ordem):
        acum = max(acum, min(1.0, (n - i) * p[idx]))
        ajust[idx] = acum
    return ajust


def bonferroni(p: Sequence[float]) -> np.ndarray:
    p = np.asarray(p, dtype=float)
    return np.minimum(1.0, p * len(p))


def benjamini_hochberg(p: Sequence[float]) -> np.ndarray:
    p = np.asarray(p, dtype=float)
    n = len(p)
    if n == 0:
        return p
    ordem = np.argsort(p)[::-1]
    ajust = np.empty(n)
    menor = 1.0
    for i, idx in enumerate(ordem):
        rank = n - i
        menor = min(menor, p[idx] * n / rank)
        ajust[idx] = menor
    return ajust


def corrigir(p: Sequence[float], metodo: str) -> np.ndarray:
    return {"holm": holm, "bonferroni": bonferroni, "bh": benjamini_hochberg}[metodo](p)


def binomial_bilateral(k: int, n: int, p0: float) -> float:
    return float(stats.binomtest(int(k), int(n), p0).pvalue)


def pvalor_empirico(observado: float, nulos: np.ndarray, bilateral: bool = True) -> float:
    """p-valor por simulação com correção +1 (Davison & Hinkley)."""
    nulos = np.asarray(nulos, dtype=float)
    if bilateral:
        centro = nulos.mean()
        ext = np.abs(nulos - centro) >= abs(observado - centro) - 1e-12
    else:
        ext = nulos >= observado - 1e-12
    return float((ext.sum() + 1) / (len(nulos) + 1))
