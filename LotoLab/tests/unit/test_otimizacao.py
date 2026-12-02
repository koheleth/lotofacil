import numpy as np
import pytest

from lotolab.core.avaliacao import coverage_14plus
from lotolab.core.bitmask import encode
from lotolab.core.combinacoes import fechamento_completo
from lotolab.core.configuracoes import Rules
from lotolab.otimizacao.busca import busca_local, greedy
from lotolab.otimizacao.cobertura import (
    balanceamento,
    bibd_viavel,
    bolas_disjuntas,
    distribuicao_distancias,
    garantia_fechamento,
    menor_b_bibd,
)
from lotolab.otimizacao.exato import cobertura_maxima_cpsat
from lotolab.otimizacao.genetico import nsga2
from lotolab.otimizacao.objetivos import Avaliador
from lotolab.otimizacao.pareto import domina, fronteira, hipervolume
from lotolab.otimizacao.restricoes import portfolio_valido, reparar_portfolio
from lotolab.otimizacao.templates import aleatorio_distinto, balanceado_5, estruturas_neutras

R = Rules()


def test_pareto():
    assert domina([1, 1], [1, 2]) and not domina([1, 1], [1, 1]) and not domina([0, 2], [1, 1])
    F = np.array([[1, 3], [2, 2], [3, 1], [2, 3], [1, 3]])
    assert sorted(fronteira(F).tolist()) == [0, 1, 2]
    assert hipervolume([[1, 3], [2, 2], [3, 1]], [4, 4]) == pytest.approx(6.0)
    assert hipervolume([[0, 0, 0]], [1, 1, 1]) == pytest.approx(1.0)


def test_reparo_e_unicidade():
    rng = np.random.default_rng(1)
    for _ in range(200):
        bruto = [int(rng.integers(0, 1 << 25)) for _ in range(6)] + [encode(range(1, 16))] * 3
        p = reparar_portfolio(bruto, rng)
        assert portfolio_valido(p) and len(p) == 9


def test_estruturas_validas():
    for m in (1, 2, 3, 4, 5, 6, 8, 10, 16, 20):
        for nome, t in estruturas_neutras(m, 3).items():
            assert len(t) == m and portfolio_valido(t.tolist()), nome
    assert balanceamento(balanceado_5().tolist())["exato_individual"]


def test_cobertura_vizinhos_vs_enumeracao_pequena():
    rng = np.random.default_rng(2)
    t = aleatorio_distinto(6, rng).tolist()
    c = coverage_14plus(t)
    assert (c.resultados_14mais == 151 * 6) == bolas_disjuntas(t)
    assert sum(distribuicao_distancias(t).values()) == 15


def test_bibd_e_fechamento():
    assert not bibd_viavel(25, 15, 4)["viavel"]
    b = menor_b_bibd()
    v = bibd_viavel(25, 15, b)
    assert v["viavel"] and v["r"] * 25 == b * 15
    jogos = fechamento_completo(list(range(1, 18)))  # 136 jogos
    g = garantia_fechamento(jogos, range(1, 18), 15, 15)
    assert g["valida"] and g["casos_testados"] == 136
    g2 = garantia_fechamento(jogos[:10], range(1, 18), 15, 15)
    assert g2["valida"] is False


def test_greedy_local_ga_cpsat_validos():
    aval = Avaliador(R, 4000, 5)
    rng = np.random.default_rng(3)
    pool = aleatorio_distinto(60, rng)
    g = greedy(3, aval, pool, {"recovery_fixed": 1})
    assert portfolio_valido(g) and len(g) == 3
    loc = busca_local(g, aval, {"recovery_fixed": 1}, rng, 50)
    assert portfolio_valido(loc) and aval.mc(loc).recovery_fixed >= aval.mc(g).recovery_fixed
    ga = nsga2(3, aval, ["coverage14plus", "recovery_fixed", "loss_integral"], 8, 3, 1)
    assert ga["solucoes"] and all(portfolio_valido(s) and len(s) == 3 for s in ga["solucoes"])
    cp = cobertura_maxima_cpsat(pool.tolist(), 3, 5)
    assert cp["solucao"] is not None and portfolio_valido(cp["solucao"]) and cp["cobertura"] <= 453


def test_crn_cache_consistente():
    aval = Avaliador(R, 3000, 9)
    t = aleatorio_distinto(2, np.random.default_rng(4)).tolist()
    a, b = aval.mc(t), aval.mc(list(reversed(t)))
    assert a is b and aval.avaliacoes == 1
