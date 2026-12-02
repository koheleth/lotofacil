"""Walk-forward aninhado para modelos preditivos (seção 10.2).

Para cada ponto de refit r (a cada ``refit_every`` alvos, a partir de ``inicio``):
  * validação interna: treino = concursos < r - V; validação = os V concursos [r-V, r-1], previstos
    concurso a concurso com o modelo treinado antes da janela (sem usar o resultado validado);
  * escolhe o hiperparâmetro da família pelo Brier interno;
  * reajusta com todos os concursos < r e prevê os alvos r .. r+refit-1 (modelo congelado; features causais).
Registra quando houve refit e quando o modelo foi apenas reutilizado.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pandas as pd

from ..data.repositorio import Historico
from ..inteligencia_artificial import features as F
from ..inteligencia_artificial.avaliacao import brier, scores
from ..inteligencia_artificial.modelos import FAMILIAS


def _ajustar_e_prever(fabrica, Xf, Y, treino_fim: int, alvos: range) -> tuple[object, np.ndarray]:
    mdl = fabrica()
    mdl.ajustar(Xf[:treino_fim], Y[:treino_fim])
    prev = np.array([mdl.prever(Xf[t], Y[:t]) for t in alvos])
    return mdl, prev


def executar_nested(hist: Historico, familias: list[str], inicio: int, fim: int, refit: int = 20,
                    validacao: int = 200, treino_min: int = 600, conjunto: bool = True,
                    cancelar: Callable[[], bool] | None = None, progresso=None) -> pd.DataFrame:
    Y = hist.matriz().astype(np.int8)
    Xf = F.calcular(Y)
    idx_ini = int(np.searchsorted(hist.concursos, inicio))
    idx_fim = int(np.searchsorted(hist.concursos, fim, side="right"))
    linhas = []
    pontos = list(range(idx_ini, idx_fim, refit))
    for k, r in enumerate(pontos):
        if cancelar is not None and cancelar():
            raise InterruptedError("nested walk-forward cancelado")
        alvos = range(r, min(r + refit, idx_fim))
        for fam in familias:
            grade = FAMILIAS[fam]
            # ---- validação interna (inteiramente < r) ----
            ini_val = max(r - validacao, treino_min)
            if len(grade) > 1 and ini_val < r:
                escores = []
                for fab in grade:
                    _, pv = _ajustar_e_prever(fab, Xf, Y, ini_val, range(ini_val, r))
                    escores.append(np.mean([brier(p, Y[t]) for p, t in zip(pv, range(ini_val, r), strict=True)]))
                escolhido = int(np.argmin(escores))
            else:
                escores, escolhido = [], 0
            mdl, prev = _ajustar_e_prever(grade[escolhido], Xf, Y, r, alvos)
            for j, t in enumerate(alvos):
                p = prev[j]
                s = scores(p, Y[t], conjunto)
                linhas.append({"concurso": int(hist.concursos[t]), "familia": fam, "modelo": mdl.nome,
                               "train_end": int(hist.concursos[r - 1]), "refit": j == 0,
                               "brier_interno": float(escores[escolhido]) if escores else None, **s,
                               "marginais": " ".join(f"{x:.5f}" for x in p)})
        if progresso:
            progresso(k + 1, len(pontos))
    return pd.DataFrame(linhas)
