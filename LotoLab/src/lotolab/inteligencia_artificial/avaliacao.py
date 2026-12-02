"""Scores próprios (Brier, log-loss marginal e conjunto), calibração e comparação pareada (seção 9.2)."""

from __future__ import annotations

import math

import numpy as np

from ..core.combinacoes import D
from .calibracao import log_loss_conjunto, pesos_para_marginais

BRIER_NULO = 0.24
LOGLOSS_NULO = -(0.6 * math.log(0.6) + 0.4 * math.log(0.4))
LOGLOSS_CONJ_NULO = math.log(D)


def brier(p: np.ndarray, y: np.ndarray) -> float:
    return float(((p - y) ** 2).mean())


def log_loss_marginal(p: np.ndarray, y: np.ndarray) -> float:
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return float(-(y * np.log(p) + (1 - y) * np.log(1 - p)).mean())


def scores(p: np.ndarray, y: np.ndarray, conjunto: bool = True) -> dict:
    out = {"brier": brier(p, y), "logloss": log_loss_marginal(p, y)}
    if conjunto:
        out["logloss_conjunto"] = log_loss_conjunto(pesos_para_marginais(p), y.astype(bool))
    return out


def bootstrap_blocos(dif: np.ndarray, bloco: int = 20, reps: int = 2000, seed: int = 0) -> tuple[float, float]:
    """IC95 da média de diferenças pareadas por bootstrap de blocos móveis."""
    dif = np.asarray(dif, float)
    n = len(dif)
    if n < bloco:
        return (math.nan, math.nan)
    rng = np.random.default_rng(seed)
    nb = math.ceil(n / bloco)
    inicios = rng.integers(0, n - bloco + 1, size=(reps, nb))
    idx = (inicios[:, :, None] + np.arange(bloco)).reshape(reps, -1)[:, :n]
    medias = dif[idx].mean(axis=1)
    return (float(np.quantile(medias, 0.025)), float(np.quantile(medias, 0.975)))


def teste_pareado(dif: np.ndarray) -> dict:
    """Teste t pareado (unilateral: desafiante melhor => dif = score_campeao - score_desafiante > 0)."""
    from scipy import stats
    dif = np.asarray(dif, float)
    n = len(dif)
    if n < 3 or dif.std(ddof=1) == 0:
        return {"n": n, "media": float(dif.mean()) if n else math.nan, "p_unilateral": 1.0}
    t = dif.mean() / (dif.std(ddof=1) / math.sqrt(n))
    return {"n": n, "media": float(dif.mean()), "t": float(t), "p_unilateral": float(stats.t.sf(t, n - 1))}


def calibracao(p: np.ndarray, y: np.ndarray, faixas: int = 10) -> list[dict]:
    p, y = np.asarray(p).ravel(), np.asarray(y).ravel()
    bordas = np.quantile(p, np.linspace(0, 1, faixas + 1))
    out = []
    for a, b in zip(bordas[:-1], bordas[1:], strict=True):
        sel = (p >= a) & (p <= b)
        if sel.any():
            out.append({"faixa": (float(a), float(b)), "p_media": float(p[sel].mean()),
                        "freq_obs": float(y[sel].mean()), "n": int(sel.sum())})
    return out
