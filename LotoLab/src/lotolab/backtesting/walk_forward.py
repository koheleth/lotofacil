"""Walk-forward expansivo com fronteira de informação imposta (seção 10.1)."""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

from ..core.bitmask import popcount
from ..core.configuracoes import Rules
from ..core.sementes import rng_derivado
from ..data.repositorio import Historico
from ..financeiro.regras import tabela_fixa, validate_portfolio
from .politicas import Contexto

VERSAO_WF = "walk-forward-v1"


def hash_portfolio(masks: Sequence[int]) -> str:
    return hashlib.sha256(",".join(str(int(x)) for x in sorted(masks)).encode()).hexdigest()[:16]


@dataclass
class ResultadoBacktest:
    previsoes: pd.DataFrame
    avaliacoes: pd.DataFrame
    inicio: int
    fim: int


def executar_walk_forward(hist: Historico, politicas: Sequence, inicio: int, fim: int, tamanhos: Sequence[int],
                          rules: Rules, seed: int, cancelar: Callable[[], bool] | None = None,
                          progresso: Callable[[int, int], None] | None = None) -> ResultadoBacktest:
    """Para cada alvo t: gera TODAS as previsões só com concursos < t, e só depois consulta t."""
    if inicio <= int(hist.concursos[0]):
        raise ValueError("início precisa ter histórico anterior")
    fixa = tabela_fixa(rules)
    prev_rows: list[tuple] = []
    aval_rows: list[tuple] = []
    alvos = [int(c) for c in hist.concursos if inicio <= c <= fim]
    for i, t in enumerate(alvos):
        if cancelar is not None and cancelar():
            raise InterruptedError(f"backtest cancelado antes do concurso {t}")
        view = hist.antes_de(t)
        if len(view) and view.train_end >= t:
            raise AssertionError("vazamento temporal")
        ctx = Contexto(view, rng_derivado(seed, VERSAO_WF, "desempate", t).random(25))
        lote = []
        for pol in politicas:
            for m in tamanhos:
                tickets = pol.gerar(ctx, m, rng_derivado(seed, VERSAO_WF, pol.nome, m, t))
                validate_portfolio(tickets.tolist(), m * rules.ticket_cents, rules)
                lote.append((pol, m, tickets))
                prev_rows.append((t, pol.nome, pol.motor, m, view.train_end, m * rules.ticket_cents,
                                  " ".join(str(int(x)) for x in tickets), hash_portfolio(tickets.tolist())))
        # ---- fronteira: o resultado do alvo só é lido depois de registradas todas as previsões ----
        sorteio = np.uint32(hist.resultado(t))
        for pol, m, tickets in lote:
            h = popcount(tickets & sorteio).astype(np.int64)
            faixas = [int((h == k).sum()) for k in range(11, 16)]
            receita = int(fixa[h].sum())
            aval_rows.append((t, pol.nome, m, *faixas, receita, m * rules.ticket_cents, int(h.max(initial=0)),
                              int(faixas[3] + faixas[4] == 0)))
        if progresso is not None:
            progresso(i + 1, len(alvos))
    previsoes = pd.DataFrame(prev_rows, columns=["concurso", "politica", "motor", "jogos", "train_end",
                                                 "orcamento_cents", "mascaras", "portfolio_hash"])
    avaliacoes = pd.DataFrame(aval_rows, columns=["concurso", "politica", "jogos", "p11", "p12", "p13", "p14",
                                                  "p15", "receita_fixa_cents", "custo_cents", "max_pontos",
                                                  "rateio_completo"])
    avaliacoes["receita_variavel_cents"] = pd.NA  # rateios históricos não fornecidos: unknown, não zero
    return ResultadoBacktest(previsoes, avaliacoes, inicio, fim)
