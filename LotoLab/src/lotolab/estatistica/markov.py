"""Transições presença/ausência (M07), ordens 1 e 2, contra o nulo 0,6."""

from __future__ import annotations

import numpy as np


def transicoes(mat: np.ndarray, ordem: int = 1) -> dict:
    """Para cada estado dos ``ordem`` concursos anteriores, contagem de presenças no seguinte (agregado)."""
    m = mat.astype(np.int64)
    n = len(m)
    estado = np.zeros((n - ordem, 25), dtype=np.int64)
    for k in range(ordem):
        estado = estado * 2 + m[k:n - ordem + k]
    alvo = m[ordem:]
    out = {}
    chi2 = 0.0
    for s in range(2**ordem):
        sel = estado == s
        k, tot = int(alvo[sel].sum()), int(sel.sum())
        rotulo = "".join("P" if (s >> (ordem - 1 - i)) & 1 else "A" for i in range(ordem))
        out[rotulo] = {"presencas": k, "oportunidades": tot, "taxa": k / tot if tot else None}
        if tot:
            chi2 += (k - 0.6 * tot) ** 2 / (0.24 * tot)
    return {"estados": out, "chi2_vs_0_6": chi2, "gl": 2**ordem}


def chi2_markov_por_dezena(mat: np.ndarray) -> float:
    """Soma sobre dezenas do qui-quadrado 2x2 (anterior P/A × atual P/A) vs 0,6 — estatística global."""
    m = mat.astype(np.int64)
    a, b = m[:-1], m[1:]
    total = 0.0
    for prev in (0, 1):
        sel = a == prev
        tot = sel.sum(axis=0)
        k = (b * sel).sum(axis=0)
        ok = tot > 0
        total += float((((k - 0.6 * tot) ** 2) / (0.24 * np.maximum(tot, 1)))[ok].sum())
    return total
