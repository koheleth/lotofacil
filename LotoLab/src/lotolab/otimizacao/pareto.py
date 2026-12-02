"""Dominância, fronteira de Pareto e hipervolume (M26). Todos os vetores em sentido de MINIMIZAÇÃO."""

from __future__ import annotations

import numpy as np

TOL = 1e-12


def domina(a, b, tol: float = TOL) -> bool:
    a, b = np.asarray(a, float), np.asarray(b, float)
    return bool(np.all(a <= b + tol) and np.any(a < b - tol))


def fronteira(F) -> np.ndarray:
    """Índices das soluções não dominadas (duplicatas exatas mantêm só a primeira)."""
    F = np.asarray(F, float)
    idx = []
    for i in range(len(F)):
        if any(domina(F[j], F[i]) for j in range(len(F)) if j != i):
            continue
        if any(np.allclose(F[i], F[j], atol=TOL) for j in idx):
            continue
        idx.append(i)
    return np.array(idx, dtype=int)


def hipervolume(F, ref) -> float:
    """Hipervolume exato (2D por varredura; n-D pela implementação do pymoo quando disponível)."""
    F = np.asarray(F, float)
    ref = np.asarray(ref, float)
    F = F[np.all(F < ref, axis=1)]
    if len(F) == 0:
        return 0.0
    if F.shape[1] == 2:
        F = F[fronteira(F)]
        F = F[np.argsort(F[:, 0])]
        hv, y_prev = 0.0, ref[1]
        for x, y in F:
            hv += (ref[0] - x) * (y_prev - y)
            y_prev = y
        return float(hv)
    try:
        from pymoo.indicators.hv import HV
        return float(HV(ref_point=ref)(F))
    except ImportError:  # Monte Carlo rotulado
        rng = np.random.default_rng(0)
        lo = F.min(axis=0)
        pts = lo + rng.random((200000, F.shape[1])) * (ref - lo)
        dom = np.zeros(len(pts), bool)
        for f in F:
            dom |= np.all(pts >= f, axis=1)
        return float(dom.mean() * np.prod(ref - lo))
