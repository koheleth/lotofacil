import numpy as np
import pytest

from lotolab.core.bitmask import MascaraInvalida, encode
from lotolab.core.configuracoes import Rules
from lotolab.financeiro.regras import OrcamentoExcedido, centavos_para_reais, jogos_no_orcamento, validate_portfolio
from lotolab.financeiro.risco import cvar_perda, drawdown_maximo, maior_sequencia, metricas_financeiras, quantil, wilson


def test_drawdown_inclui_zero_inicial():
    assert drawdown_maximo([-350, -350, 700, -350]) == 700
    assert drawdown_maximo([700, -350, -700]) == 1050
    assert drawdown_maximo([]) == 0


def test_cvar_e_quantis():
    perdas = np.array([0, 0, 0, 0, 100])
    assert cvar_perda(perdas, alfa=0.8) == pytest.approx(100)
    assert cvar_perda(perdas, alfa=0.6) == pytest.approx(50)  # massa fracionada no quantil
    assert quantil([1, 2, 3, 4], q=0.5) == 2
    assert quantil([5, 1], pesos=[0.9, 0.1], q=0.05) == 1


def test_metricas_e_zero():
    m = metricas_financeiras([0, 700, 1400], 700, [0.8, 0.15, 0.05])
    assert m["p_recuperacao"] == pytest.approx(0.2) and m["p_lucro"] == pytest.approx(0.05)
    assert m["p_empate"] == pytest.approx(0.15) and m["p_perda_integral"] == pytest.approx(0.8)
    assert m["roi"] == pytest.approx((175 - 700) / 700)
    z = metricas_financeiras([0], 0)
    assert z["p_recuperacao"] is None and z["roi"] is None


def test_orcamento_e_validacao():
    r = Rules()
    a, b = encode(range(1, 16)), encode(range(2, 17))
    validate_portfolio([a, b], 700, r)
    with pytest.raises(OrcamentoExcedido):
        validate_portfolio([a, b], 699, r)
    with pytest.raises(MascaraInvalida):
        validate_portfolio([a, a], 700, r)
    with pytest.raises(MascaraInvalida):
        validate_portfolio([0b111], 350, r)
    validate_portfolio([], 0, r)
    assert jogos_no_orcamento(3500, r) == 10 and jogos_no_orcamento(349, r) == 0
    assert centavos_para_reais(89830) == "R$ 898,30" and centavos_para_reais(-123456) == "-R$ 1.234,56"
    assert centavos_para_reais(None) == "N/A"


def test_regras_validam():
    with pytest.raises(ValueError):
        Rules(fixed_prizes_cents={14: 100})
    with pytest.raises(ValueError):
        Rules(ticket_cents=0)


def test_sequencia_wilson():
    assert maior_sequencia([1, 1, 0, 1, 1, 1, 0]) == 3
    lo, hi = wilson(50, 100)
    assert lo < 0.5 < hi
