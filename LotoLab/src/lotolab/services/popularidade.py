"""Serviço de popularidade/rateio: importar rateios, ajustar o modelo e avaliar jogos."""

from __future__ import annotations

import numpy as np

from ..core.bitmask import encode, fmt
from ..core.configuracoes import Config
from ..core.sementes import rng_derivado
from ..financeiro.rateio import FEATURES, ajustar_do_banco, features_popularidade, importar_rateios, indice_heuristico
from ..otimizacao.templates import aleatorio_distinto
from .importar import abrir_banco, historico


def importar(cfg: Config, arquivo: str) -> dict:
    h = historico(cfg)
    return importar_rateios(abrir_banco(cfg), h.dataset_id, arquivo)


def avaliar_jogos(cfg: Config, jogos: list[list[int]]) -> dict:
    """Índice heurístico sempre; multiplicador de rateio estimado só se houver modelo calibrado com dados reais."""
    con = abrir_banco(cfg)
    h = historico(cfg)
    anterior = int(h.masks[-1])
    modelos = {f: ajustar_do_banco(con, h, f, cfg.rules.ticket_cents) for f in (15, 14)}
    # referência: popularidade média de combinações uniformes
    ref = aleatorio_distinto(2000, rng_derivado(cfg.seed, "popularidade-ref"))
    X_ref = np.array([features_popularidade(int(t), anterior) for t in ref])
    x_medio = X_ref.mean(axis=0)
    out = []
    for j in jogos:
        m = encode(j)
        x = features_popularidade(m, anterior)
        item = {"jogo": fmt(m), "features": dict(zip(FEATURES, x.round(3).tolist(), strict=True)),
                "indice_heuristico": indice_heuristico(m, anterior),
                "percentil_heuristico": float((np.array([indice_heuristico(int(t), anterior) for t in ref])
                                               < indice_heuristico(m, anterior)).mean())}
        for f, mod in modelos.items():
            item[f"multiplicador_rateio_{f}"] = None if mod is None else mod.multiplicador(x, x_medio)
        out.append(item)
    return {
        "jogos": out,
        "modelo_calibrado": {f: (None if mod is None else {"n": mod.n, "beta": dict(zip(FEATURES, mod.beta.tolist(),
                                                                                         strict=True)),
                                                           "reducao_deviance": mod.deviance_reducao})
                             for f, mod in modelos.items()},
        "aviso": ("Sem rateios/ganhadores importados: só o índice HEURÍSTICO (não calibrado) está disponível. "
                  "Importe com `python -m lotolab import-payouts --file rateios.csv`."
                  if all(v is None for v in modelos.values()) else
                  "Multiplicador > 1 = divide o prêmio com menos gente que uma combinação típica (estimativa). "
                  "A chance de acertar não muda."),
    }
