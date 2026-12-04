"""Runs, autocorrelação, Fourier, entropia, mudança estrutural e posição de extração (M15, M21, M23, M29)."""

from __future__ import annotations

import numpy as np


def runs_z(mat: np.ndarray) -> np.ndarray:
    """Teste de runs de Wald–Wolfowitz por dezena (z)."""
    m = mat.astype(np.int64)
    n = len(m)
    n1 = m.sum(axis=0).astype(float)
    n0 = n - n1
    runs = 1 + (m[1:] != m[:-1]).sum(axis=0)
    mu = 2 * n1 * n0 / n + 1
    var = 2 * n1 * n0 * (2 * n1 * n0 - n) / (n * n * (n - 1))
    return (runs - mu) / np.sqrt(var)


def autocorrelacoes(mat: np.ndarray, lags: int = 10) -> np.ndarray:
    """(lags, 25) autocorrelação amostral das séries binárias."""
    x = mat.astype(float) - mat.mean(axis=0)
    den = (x * x).sum(axis=0)
    return np.array([(x[k:] * x[:-k]).sum(axis=0) / den for k in range(1, lags + 1)])


def periodograma_max(mat: np.ndarray) -> tuple[float, np.ndarray]:
    """M21: maior pico normalizado do periodograma por dezena; retorna (máximo global, picos)."""
    x = mat.astype(float) - mat.mean(axis=0)
    f = np.abs(np.fft.rfft(x, axis=0))[1:] ** 2
    f /= f.mean(axis=0)
    picos = f.max(axis=0)
    return float(picos.max()), picos


def entropia_marginal(mat: np.ndarray) -> dict:
    """M15: entropia da distribuição das ocorrências entre dezenas (plug-in e Miller–Madow), máx ln 25."""
    c = mat.sum(axis=0).astype(float)
    p = c / c.sum()
    h = float(-(p * np.log(p)).sum())
    return {"plugin": h, "miller_madow": h + (25 - 1) / (2 * c.sum()), "maximo": float(np.log(25)),
            "aviso": "entropia marginal; não é entropia conjunta dos sorteios (ln D)"}


def homogeneidade_eras(mat: np.ndarray, eras: int = 4) -> dict:
    """M23: qui-quadrado de contingência 25 × eras (blocos cronológicos de tamanho igual)."""
    n = len(mat) // eras * eras
    t = mat[:n].reshape(eras, -1, 25).sum(axis=1).T.astype(float)  # (25, eras)
    esp = t.sum(axis=1, keepdims=True) * t.sum(axis=0, keepdims=True) / t.sum()
    chi2 = float(((t - esp) ** 2 / esp).sum())
    return {"chi2": chi2, "gl": 24 * (eras - 1), "contagens": t.astype(int).tolist()}


def cusum_max(mat: np.ndarray) -> np.ndarray:
    """M23: máximo |CUSUM| padronizado por dezena (estatística de ponte browniana)."""
    x = mat.astype(float) - 0.6
    s = np.cumsum(x, axis=0)
    n = len(mat)
    return np.abs(s - np.outer(np.arange(1, n + 1) / n, s[-1])).max(axis=0) / np.sqrt(0.24 * n)


def matriz_posicoes(bolas: np.ndarray) -> np.ndarray:
    """25 × 15: quantas vezes a dezena i saiu na posição j da ordem de extração declarada."""
    out = np.zeros((25, 15), dtype=np.int64)
    for j in range(15):
        out[:, j] = np.bincount(bolas[:, j].astype(int) - 1, minlength=25)
    return out


def chi2_posicoes(bolas: np.ndarray) -> float:
    """Condicional ao conjunto sorteado: E_ij = contagem_i / 15 (ordem uniforme)."""
    o = matriz_posicoes(bolas).astype(float)
    e = o.sum(axis=1, keepdims=True) / 15
    return float(((o - e) ** 2 / e).sum())
