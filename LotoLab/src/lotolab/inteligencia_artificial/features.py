"""Features causais por (concurso, dezena): a linha t usa SOMENTE concursos 0..t-1 (seção 9.1).

Calculadas para todo o histórico com somas de prefixo; o teste de vazamento confere que alterar o
concurso t não muda nenhuma feature das linhas <= t.
"""

from __future__ import annotations

import numpy as np

JANELAS = (10, 25, 50, 100, 200, 500)
MEIAS_VIDAS = (10, 50)
NOMES = ([f"z_janela_{w}" for w in JANELAS] + ["z_acumulado", "log_atraso", "seq_presenca", "lag1", "lag2"]
         + [f"ewma_{h}" for h in MEIAS_VIDAS])
SCHEMA = "features-v1:" + ",".join(NOMES)


def calcular(mat: np.ndarray) -> np.ndarray:
    """(n, 25, F) float32. Linhas iniciais sem histórico suficiente recebem o valor neutro (0 ou 0,6)."""
    n = len(mat)
    m = mat.astype(np.float64)
    acum = np.vstack([np.zeros((1, 25)), np.cumsum(m, axis=0)])  # acum[t] = soma das linhas < t
    feats = []
    t_idx = np.arange(n)
    for w in JANELAS:
        ini = np.maximum(t_idx - w, 0)
        cnt = acum[t_idx] - acum[ini]
        nn = (t_idx - ini)[:, None].astype(float)
        with np.errstate(invalid="ignore", divide="ignore"):
            z = np.where(nn > 0, (cnt - 0.6 * nn) / np.sqrt(0.24 * np.maximum(nn, 1)), 0.0)
        feats.append(z)
    nn = t_idx[:, None].astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        feats.append(np.where(nn > 0, (acum[t_idx] - 0.6 * nn) / np.sqrt(0.24 * np.maximum(nn, 1)), 0.0))
    atraso = np.zeros((n, 25))
    seq = np.zeros((n, 25))
    a = np.zeros(25)
    s = np.zeros(25)
    for t in range(n):
        atraso[t], seq[t] = a, s
        presente = m[t] > 0
        a = np.where(presente, 0, a + 1)
        s = np.where(presente, s + 1, 0)
    feats += [np.log1p(atraso), seq / 10.0]
    lag1 = np.vstack([np.full((1, 25), 0.6), m[:-1]])
    lag2 = np.vstack([np.full((2, 25), 0.6), m[:-2]])[:n]
    feats += [lag1, lag2]
    for h in MEIAS_VIDAS:
        alfa = 1 - 0.5 ** (1 / h)
        e = np.full(25, 0.6)
        out = np.empty((n, 25))
        for t in range(n):
            out[t] = e
            e = (1 - alfa) * e + alfa * m[t]
        feats.append((out - 0.6) / 0.1)
    return np.stack(feats, axis=2).astype(np.float32)
