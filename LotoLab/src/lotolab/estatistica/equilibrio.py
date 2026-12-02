"""Categorias (M03): ímpares, moldura, soma — distribuição observada vs hipergeométrica exata."""

from __future__ import annotations

import numpy as np
from scipy import stats

from ..core.bitmask import matrix_from_masks
from ..core.combinacoes import universo

IMPARES = np.array([d % 2 == 1 for d in range(1, 26)])
MOLDURA = np.array([d in (1, 2, 3, 4, 5, 6, 10, 11, 15, 16, 20, 21, 22, 23, 24, 25) for d in range(1, 26)])


def _dist_exata(func) -> np.ndarray:
    u = universo()
    out = None
    for i in range(0, len(u), 262144):
        v = func(matrix_from_masks(u[i:i + 262144]))
        b = np.bincount(v, minlength=400)
        out = b if out is None else out + b
    return out / out.sum()


def _teste(obs_vals: np.ndarray, probs: np.ndarray) -> dict:
    n = len(obs_vals)
    o = np.bincount(obs_vals, minlength=len(probs)).astype(float)
    e = probs * n
    # agrupa categorias com esperado < 5 nas caudas
    ordem = np.flatnonzero(e > 0)
    grupos, acc_o, acc_e = [], 0.0, 0.0
    for i in ordem:
        acc_o += o[i]
        acc_e += e[i]
        if acc_e >= 5:
            grupos.append((acc_o, acc_e))
            acc_o = acc_e = 0.0
    if acc_e > 0 and grupos:
        go, ge = grupos[-1]
        grupos[-1] = (go + acc_o, ge + acc_e)
    oo = np.array([g[0] for g in grupos])
    ee = np.array([g[1] for g in grupos])
    chi2 = float(((oo - ee) ** 2 / ee).sum())
    return {"chi2": chi2, "gl": len(grupos) - 1, "p": float(stats.chi2.sf(chi2, len(grupos) - 1)),
            "media_obs": float(obs_vals.mean()), "media_teorica": float((np.arange(len(probs)) * probs).sum())}


def testes_categorias(mat: np.ndarray) -> dict:
    return {
        "impares": _teste(mat[:, IMPARES].sum(axis=1), _dist_exata(lambda m: m[:, IMPARES].sum(axis=1))),
        "moldura": _teste(mat[:, MOLDURA].sum(axis=1), _dist_exata(lambda m: m[:, MOLDURA].sum(axis=1))),
        "soma": _teste(mat @ np.arange(1, 26), _dist_exata(lambda m: m @ np.arange(1, 26))),
        "repeticao_anterior": _teste((mat[1:] & mat[:-1]).sum(axis=1).astype(int),
                                     np.array([stats.hypergeom.pmf(k, 25, 15, 15) for k in range(16)])),
    }
