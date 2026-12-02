"""Simulador nulo (M22): históricos de sorteios uniformes válidos (15 sem reposição por concurso)."""

from __future__ import annotations

import numpy as np

from ..core.sementes import rng_derivado


def historia_nula(n: int, rng: np.random.Generator) -> np.ndarray:
    """Matriz (n, 25) int8 com exatamente 15 uns por linha."""
    idx = np.argpartition(rng.random((n, 25)), 15, axis=1)[:, :15]
    mat = np.zeros((n, 25), dtype=np.int8)
    np.put_along_axis(mat, idx, 1, axis=1)
    return mat


def ordem_nula(mat: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Ordem de extração uniforme dado o conjunto: (n, 15) dezenas 1..25 em ordem aleatória."""
    n = len(mat)
    dez = np.nonzero(mat)[1].reshape(n, 15) + 1
    perm = np.argsort(rng.random((n, 15)), axis=1)
    return np.take_along_axis(dez, perm, axis=1)


def historias(n: int, reps: int, seed: int, rotulo: str):
    for r in range(reps):
        yield r, historia_nula(n, rng_derivado(seed, "nulo", rotulo, r))
