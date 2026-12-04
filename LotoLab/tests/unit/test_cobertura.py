import random

import numpy as np
import pytest

from lotolab.core.avaliacao import coverage_14plus, exact_evaluate, monte_carlo_evaluate
from lotolab.core.bitmask import encode, hits, popcount
from lotolab.core.combinacoes import D, bola_1, fechamento_completo, multiplicidade_faixa, universo, vizinhos_14
from lotolab.core.configuracoes import PayoutScenario, Rules

R = Rules()


def test_vizinhanca_151():
    a = encode(range(1, 16))
    v = vizinhos_14(a)
    assert len(v) == 150 and len(set(v)) == 150 and all(hits(a, x) == 14 for x in v)
    assert len(bola_1(a)) == 151
    u = universo()
    assert int((popcount(u & np.uint32(a)) >= 14).sum()) == 151


@pytest.mark.parametrize("inter", [5, 10, 12, 13, 14])
def test_uniao_por_intersecao(inter):
    a = encode(range(1, 16))
    b = encode(list(range(1, inter + 1)) + list(range(16, 16 + 15 - inter)))
    c = coverage_14plus([a, b])
    u = universo()
    hh = np.maximum(popcount(u & np.uint32(a)), popcount(u & np.uint32(b)))
    assert c.resultados_14mais == int((hh >= 14).sum())  # vizinhança == enumeração
    assert c.melhor_faixa_14 == int((hh == 14).sum())
    if inter <= 12:
        assert c.resultados_14mais == 302 and c.sobreposicao == 0
    else:
        assert c.resultados_14mais < 302


def test_melhor14_vs_existe14():
    a = encode(range(1, 16))
    b = encode(list(range(1, 15)) + [16])  # vizinhos: b tem 14 pontos quando a faz 15
    c = coverage_14plus([a, b])
    assert c.existe_14 != c.melhor_faixa_14
    u = universo()
    ha, hb = popcount(u & np.uint32(a)), popcount(u & np.uint32(b))
    assert c.existe_14 == int(((ha == 14) | (hb == 14)).sum())


def test_portfolio_duplicado_rejeitado():
    a = encode(range(1, 16))
    with pytest.raises(ValueError):
        coverage_14plus([a, a])
    with pytest.raises(ValueError):
        exact_evaluate([a, a], R)


def test_dois_jogos_intersecao_5():
    a, b = encode(range(1, 16)), encode(list(range(1, 6)) + list(range(16, 26)))
    rep = exact_evaluate([a, b], R)
    assert rep.p_algum_premio * D == pytest.approx(2 * 346126)
    # no modo fixo 14/15 não têm valor: receita positiva exclui essas faixas
    assert rep.metricas_fixas["p_receita_positiva"] * D == pytest.approx(2 * (286650 + 54600 + 4725))
    assert rep.metricas_fixas["p_recuperacao"] * D == pytest.approx(2 * (286650 + 54600 + 4725))
    assert max(rep.n_premios_dist) == 1  # nunca ambos >= 11
    assert rep.metricas_fixas["p_lucro"] * D == pytest.approx(2 * (54600 + 4725))
    assert rep.metricas_fixas["p_empate"] * D == pytest.approx(2 * 286650)
    assert rep.premios_por_faixa[15] == 2 and rep.cobertura["p_15"] == 2 / D


def test_esperanca_proporcional_a_m_em_estruturas_diferentes():
    rng = random.Random(5)
    e1 = 0.8982993551071354 * 100
    for m in (1, 3, 5):
        jogos = list({encode(sorted(rng.sample(range(1, 26), 15))) for _ in range(m)})
        rep = exact_evaluate(jogos, R)
        assert rep.metricas_fixas["receita_esperada_cents"] == pytest.approx(len(jogos) * e1, abs=1e-8)
    conc = [encode(list(range(1, 15)) + [j]) for j in range(15, 20)]
    assert exact_evaluate(conc, R).metricas_fixas["receita_esperada_cents"] == pytest.approx(5 * e1, abs=1e-8)


def test_fechamento_16():
    dez = list(range(1, 17))
    jogos = fechamento_completo(dez)
    assert len(jogos) == 16 == len(set(jogos))
    s12 = encode(list(range(1, 13)) + [17, 18, 19])  # 12 das 16 sorteadas
    h = [hits(j, s12) for j in jogos]
    assert h.count(11) == 12 and h.count(12) == 4
    assert sum({11: 700, 12: 1400}.get(x, 0) for x in h) == 14000
    s15 = encode(range(1, 16))
    h = [hits(j, s15) for j in jogos]
    assert h.count(14) == 15 and h.count(15) == 1
    for s in range(5, 17):
        for k in range(5, 16):
            assert multiplicidade_faixa(16, s, k) == (
                sum(1 for j in jogos if hits(j, encode(list(range(1, s + 1)) + list(range(17, 17 + 15 - s)))) == k)
                if s <= 15 and 15 - s <= 9 else multiplicidade_faixa(16, s, k))


def test_cinco_jogos_balanceados_soma_45():
    jogos = [encode(sorted(((np.arange(15) + 5 * i) % 25) + 1)) for i in range(5)]
    cont = np.zeros(25, int)
    for j in jogos:
        for d in range(25):
            cont[d] += j >> d & 1
    assert (cont == 3).all()
    u = universo()
    soma = sum(popcount(u & np.uint32(j)).astype(int) for j in jogos)
    assert (soma == 45).all()


def test_exato_vs_monte_carlo():
    rng = random.Random(9)
    jogos = list({encode(sorted(rng.sample(range(1, 26), 15))) for _ in range(4)})
    ex = exact_evaluate(jogos, R)
    mc = monte_carlo_evaluate(jogos, R, 200000, seed=11)
    for k in ("p_receita_positiva", "p_recuperacao", "p_perda_integral"):
        se = mc.erro_padrao[k]
        assert abs(mc.metricas_fixas[k] - ex.metricas_fixas[k]) < 4.5 * se + 1e-9
    assert mc.metodologia == "mc" and ex.metodologia == "exact"


def test_cenario_variavel_separado_e_m_zero():
    a = encode(range(1, 16))
    cen = PayoutScenario(nome="hipotetico", prize14_cents=150000, prize15_cents=100000000)
    rep = exact_evaluate([a], R, cen)
    assert rep.receita_variavel == "hipotetico" and rep.metricas_cenario is not None
    assert rep.metricas_fixas["receita_esperada_cents"] < rep.metricas_cenario["receita_esperada_cents"]
    zero = exact_evaluate([], R)
    assert zero.custo_cents == 0 and zero.metricas_fixas["p_recuperacao"] is None
    assert zero.metricas_fixas["saldo_esperado_cents"] == 0
