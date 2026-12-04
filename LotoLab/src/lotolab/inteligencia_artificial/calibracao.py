"""Projeção de marginais para soma 15 e modelo conjunto de tamanho fixo (seção 9.2).

P(S) = prod_{i∈S} w_i / e_15(w), com e_k o polinômio simétrico elementar (programação dinâmica).
Pesos iguais recuperam a uniforme. Marginais induzidas são calculadas pela distribuição.
"""

from __future__ import annotations

import numpy as np

K = 15
EPS = 1e-6


def projetar_soma(p: np.ndarray, alvo: float = 15.0) -> np.ndarray:
    """Desloca no logit até sum(p) = alvo, mantendo [EPS, 1-EPS] (bisseção monotônica)."""
    p = np.clip(np.asarray(p, float), EPS, 1 - EPS)
    lg = np.log(p / (1 - p))
    lo, hi = -50.0, 50.0
    for _ in range(200):
        mid = (lo + hi) / 2
        s = (1 / (1 + np.exp(-(lg + mid)))).sum()
        if s > alvo:
            hi = mid
        else:
            lo = mid
    return 1 / (1 + np.exp(-(lg + (lo + hi) / 2)))


def esp(w: np.ndarray, k: int = K) -> np.ndarray:
    """e_0..e_k(w) por DP (em escala real; usar pesos ~1)."""
    e = np.zeros(k + 1)
    e[0] = 1.0
    for x in w:
        e[1:] = e[1:] + x * e[:-1]
    return e


def log_normalizador(w: np.ndarray, k: int = K) -> float:
    return float(np.log(esp(w, k)[k]))


def marginais_induzidas(w: np.ndarray, k: int = K) -> np.ndarray:
    ez = esp(w, k)[k]
    out = np.empty(len(w))
    for i in range(len(w)):
        e_sem = esp(np.delete(w, i), k - 1)[k - 1]
        out[i] = w[i] * e_sem / ez
    return out


def pesos_para_marginais(alvo: np.ndarray, k: int = K, iters: int = 500, tol: float = 1e-10) -> np.ndarray:
    """Pesos w tais que as marginais induzidas igualem ``alvo`` (soma k). Iteração de ponto fixo."""
    alvo = np.asarray(alvo, float)
    w = alvo / (1 - alvo)
    w /= np.exp(np.log(w).mean())
    for _ in range(iters):
        pi = marginais_induzidas(w, k)
        if np.abs(pi - alvo).max() < tol:
            break
        w *= (alvo / pi) * ((1 - pi) / (1 - alvo))
        w /= np.exp(np.log(w).mean())
    return w


def log_loss_conjunto(w: np.ndarray, sorteio_bool: np.ndarray, k: int = K) -> float:
    """-ln P(S) no modelo de tamanho fixo. Baseline uniforme: ln D."""
    return float(-(np.log(w[sorteio_bool])).sum() + log_normalizador(w, k))
