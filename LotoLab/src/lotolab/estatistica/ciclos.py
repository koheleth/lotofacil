"""Ciclos (M11) e atrasos/sobrevivência (M12)."""

from __future__ import annotations

import numpy as np

from ..financeiro.risco import wilson


def ciclos(mat: np.ndarray) -> np.ndarray:
    """Comprimentos dos ciclos: nº de concursos até todas as 25 dezenas aparecerem (reinicia a cada ciclo)."""
    out = []
    vistos = np.zeros(25, dtype=bool)
    inicio = 0
    for t in range(len(mat)):
        vistos |= mat[t].astype(bool)
        if vistos.all():
            out.append(t - inicio + 1)
            vistos[:] = False
            inicio = t + 1
    return np.array(out, dtype=np.int64)


def atrasos(mat: np.ndarray, d_max: int = 15) -> dict:
    """Hazard empírico: P(presente em t | atraso EXATO d antes de t) e P(| atraso >= d).

    Atraso = concursos consecutivos ausentes imediatamente antes de t. O início é censurado:
    concursos antes da primeira aparição de cada dezena não entram (atraso desconhecido).
    """
    n = len(mat)
    exato = np.zeros((d_max + 1, 2), dtype=np.int64)  # [d] -> (presenças, oportunidades)
    atraso = np.full(25, -1, dtype=np.int64)  # -1 = censurado
    for t in range(n):
        linha = mat[t].astype(bool)
        validos = atraso >= 0
        d = np.minimum(atraso[validos], d_max)
        np.add.at(exato[:, 0], d, linha[validos].astype(np.int64))
        np.add.at(exato[:, 1], d, 1)
        atraso = np.where(linha, 0, np.where(atraso >= 0, atraso + 1, -1))
    pelo_menos = np.cumsum(exato[::-1], axis=0)[::-1]
    tab = []
    for d in range(d_max + 1):
        k, m = exato[d]
        k2, m2 = pelo_menos[d]
        tab.append({"atraso": d if d < d_max else f">={d_max}", "presencas": int(k), "oportunidades": int(m),
                    "hazard": k / m if m else None, "ic95": wilson(int(k), int(m)),
                    "hazard_pelo_menos": k2 / m2 if m2 else None, "p_nulo_atraso_pre": 0.4 ** d})
    obs = exato[:, 0]
    esp = exato[:, 1] * 0.6
    ok = exato[:, 1] > 0
    chi2 = float((((obs[ok] - esp[ok]) ** 2) / (exato[ok, 1] * 0.24)).sum())
    return {"tabela": tab, "chi2": chi2, "gl": int(ok.sum())}
