"""Engine de avaliação exata (enumeração do universo) e Monte Carlo — seção 7.

Decisão D-004: o engine fica em ``core`` porque é usado por otimização, backtest e UI.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field

import numpy as np

from ..financeiro.regras import tabela_fixa, tabela_variavel, validate_portfolio
from ..financeiro.risco import metricas_financeiras
from .bitmask import K, masks_from_indices, popcount
from .combinacoes import D, bola_1, universo, vizinhos_14
from .configuracoes import PayoutScenario, Rules

SCHEMA_VERSAO = "evaluation-report-v1"


@dataclass
class CoverageReport:
    m: int
    resultados_14mais: int  # |∪B1|
    resultados_15: int  # = m
    melhor_faixa_14: int  # |∪B1| - m
    existe_14: int  # |∪ vizinhos (sem centros)|
    soma_bolas: int  # 151*m
    sobreposicao: int  # 151*m - |∪B1|
    eficiencia: float | None
    p_14mais: float
    p_15: float
    p_melhor_14: float
    p_existe_14: float
    limite_superior_p14mais: float


def coverage_14plus(tickets: Sequence[int]) -> CoverageReport:
    """Cobertura exata de 14+ por vizinhança (sem Monte Carlo, sem enumerar o universo)."""
    tickets = [int(t) for t in tickets]
    if len(set(tickets)) != len(tickets):
        raise ValueError("portfólio com jogos repetidos")
    uniao: set[int] = set()
    viz: set[int] = set()
    for t in tickets:
        uniao |= bola_1(t)
        viz.update(vizinhos_14(t))
    m = len(tickets)
    return CoverageReport(
        m=m,
        resultados_14mais=len(uniao),
        resultados_15=m,
        melhor_faixa_14=len(uniao) - m,
        existe_14=len(viz),
        soma_bolas=151 * m,
        sobreposicao=151 * m - len(uniao),
        eficiencia=(len(uniao) / (151 * m)) if m else None,
        p_14mais=len(uniao) / D,
        p_15=m / D,
        p_melhor_14=(len(uniao) - m) / D,
        p_existe_14=len(viz) / D,
        limite_superior_p14mais=min(D, 151 * m) / D,
    )


@dataclass
class EvaluationReport:
    metodologia: str  # exact | mc | historical
    amostra: int
    denominador: int
    m: int
    custo_cents: int
    regras: dict
    cobertura: dict | None
    melhor_faixa: dict[int, int]  # contagem de resultados por melhor pontuação
    premios_por_faixa: dict[int, int]  # soma sobre resultados do nº de jogos em cada faixa
    n_premios_dist: dict[int, int]  # nº de jogos premiados (11+) por resultado
    receita_fixa_dist: dict[int, int]  # receita fixa (centavos) -> nº de resultados
    metricas_fixas: dict
    receita_variavel: str  # "unknown" ou nome do cenário hipotético
    metricas_cenario: dict | None
    e_numero_premios: float
    p_algum_premio: float  # P(algum jogo com 11+ pontos), inclui 14/15 mesmo sem valor conhecido
    erro_padrao: dict = field(default_factory=dict)
    schema: str = SCHEMA_VERSAO
    seed: int | None = None

    def to_dict(self) -> dict:
        d = asdict(self)
        for chave in ("melhor_faixa", "premios_por_faixa", "n_premios_dist", "receita_fixa_dist"):
            d[chave] = {str(k): int(v) for k, v in sorted(d[chave].items())}
        return d


def _acumular(draws: np.ndarray, tickets: np.ndarray, fixa: np.ndarray, var: np.ndarray | None, acc: dict) -> None:
    if len(tickets) == 0:
        n = len(draws)
        acc["best"][0] += n
        acc["nprem"][0] += n
        acc["rec"][0] += n
        if var is not None:
            acc["rec_var"][0] += n
        return
    h = popcount(draws[:, None] & tickets[None, :]).astype(np.int64)  # (n, m)
    receita = fixa[h].sum(axis=1)
    best = np.bincount(h.max(axis=1), minlength=16)
    for k in np.nonzero(best)[0]:
        acc["best"][int(k)] += int(best[k])
    por_faixa = np.stack([(h == k).sum() for k in range(16)])
    for k in range(11, 16):
        acc["faixa"][k] += int(por_faixa[k])
    nprem = (h >= 11).sum(axis=1)
    for v, c in zip(*np.unique(nprem, return_counts=True), strict=True):
        acc["nprem"][int(v)] += int(c)
    for v, c in zip(*np.unique(receita, return_counts=True), strict=True):
        acc["rec"][int(v)] += int(c)
    if var is not None:
        total = receita + var[h].sum(axis=1)
        for v, c in zip(*np.unique(total, return_counts=True), strict=True):
            acc["rec_var"][int(v)] += int(c)


def _novo_acc() -> dict:
    return {"best": Counter(), "faixa": Counter(), "nprem": Counter(), "rec": Counter(), "rec_var": Counter()}


def _relatorio(acc, tickets, rules, cenario, metodologia, amostra, denom, seed=None) -> EvaluationReport:
    m = len(tickets)
    c = m * rules.ticket_cents
    valores = np.array(sorted(acc["rec"]), dtype=np.int64)
    pesos = np.array([acc["rec"][v] for v in valores], dtype=np.float64)
    met = metricas_financeiras(valores, c, pesos)
    met_cen = None
    if cenario is not None:
        vv = np.array(sorted(acc["rec_var"]), dtype=np.int64)
        pv = np.array([acc["rec_var"][v] for v in vv], dtype=np.float64)
        met_cen = metricas_financeiras(vv, c, pv) | {
            "rotulo": "CENÁRIO HIPOTÉTICO de rateio", "premissas": cenario.premissas}
    nprem = {k: v for k, v in acc["nprem"].items() if v}
    e_n = sum(k * v for k, v in nprem.items()) / amostra
    cob = asdict(coverage_14plus(tickets)) if m else None
    return EvaluationReport(
        metodologia=metodologia, amostra=amostra, denominador=denom, m=m, custo_cents=c,
        regras=rules.model_dump(mode="json"), cobertura=cob,
        melhor_faixa={k: v for k, v in acc["best"].items() if v},
        premios_por_faixa={k: acc["faixa"][k] for k in range(11, 16)},
        n_premios_dist=nprem, receita_fixa_dist={k: v for k, v in acc["rec"].items() if v},
        metricas_fixas=met, receita_variavel=cenario.nome if cenario else "unknown",
        metricas_cenario=met_cen, e_numero_premios=e_n, seed=seed,
        p_algum_premio=1 - nprem.get(0, 0) / amostra,
    )


def exact_evaluate(tickets: Sequence[int], rules: Rules, payout_scenario: PayoutScenario | None = None,
                   batch_size: int = 262144, cancelar=None) -> EvaluationReport:
    """Avaliação exata sob uniformidade: enumera as D combinações em lotes."""
    t = np.array(sorted(int(x) for x in tickets), dtype=np.uint32)
    validate_portfolio(t.tolist(), len(t) * rules.ticket_cents, rules)
    u = universo()
    fixa, var = tabela_fixa(rules), tabela_variavel(payout_scenario)
    acc = _novo_acc()
    for i in range(0, D, batch_size):
        if cancelar is not None and cancelar():
            raise InterruptedError("avaliação cancelada")
        _acumular(u[i:i + batch_size], t, fixa, var, acc)
    return _relatorio(acc, t.tolist(), rules, payout_scenario, "exact", D, D)


def amostrar_sorteios(n: int, seed: int) -> np.ndarray:
    """n sorteios uniformes válidos (15 sem reposição) como máscaras uint32."""
    rng = np.random.default_rng(seed)
    idx = np.argpartition(rng.random((n, 25)), K, axis=1)[:, :K]
    return masks_from_indices(idx)


def monte_carlo_evaluate(tickets: Sequence[int], rules: Rules, sample_size: int, seed: int,
                         payout_scenario: PayoutScenario | None = None,
                         draws: np.ndarray | None = None) -> EvaluationReport:
    """Avaliação APROXIMADA por Monte Carlo (rotulada 'mc'), com erro padrão das proporções."""
    t = np.array(sorted(int(x) for x in tickets), dtype=np.uint32)
    validate_portfolio(t.tolist(), len(t) * rules.ticket_cents, rules)
    s = amostrar_sorteios(sample_size, seed) if draws is None else draws
    acc = _novo_acc()
    _acumular(s, t, tabela_fixa(rules), tabela_variavel(payout_scenario), acc)
    rep = _relatorio(acc, t.tolist(), rules, payout_scenario, "mc", len(s), len(s), seed)
    n = len(s)
    rep.erro_padrao = {k: (v * (1 - v) / n) ** 0.5 for k, v in rep.metricas_fixas.items()
                       if k.startswith("p_") and isinstance(v, float)}
    return rep


def hits_matriz(draws: np.ndarray, tickets: np.ndarray) -> np.ndarray:
    """Pontuações (n_sorteios, m) — usada pelos otimizadores com números aleatórios comuns."""
    return popcount(np.asarray(draws, dtype=np.uint32)[:, None] & np.asarray(tickets, dtype=np.uint32)[None, :])
