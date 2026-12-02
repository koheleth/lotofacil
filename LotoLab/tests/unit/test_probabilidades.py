from fractions import Fraction
from math import comb

import numpy as np

from lotolab.core import probabilidades as P
from lotolab.core.bitmask import popcount
from lotolab.core.combinacoes import D, universo

TABELA = {5: 3003, 6: 50050, 7: 289575, 8: 772200, 9: 1051050, 10: 756756, 11: 286650, 12: 54600,
          13: 4725, 14: 150, 15: 1}


def test_tabela_pontos_e_esperanca():
    assert D == 3268760
    assert P.tabela_pontos() == TABELA
    assert sum(TABELA.values()) == D
    assert P.esperanca_pontos() == 9
    assert sum(TABELA[k] for k in range(11, 16)) == 346126


def test_universo_completo_unico_e_histograma():
    u = universo()
    assert len(u) == D and len(np.unique(u)) == D
    assert (popcount(u) == 15).all() and int(u.max()) < (1 << 25)
    t = int(u[12345])
    h = np.bincount(popcount(u & np.uint32(t)), minlength=16)
    assert {k: int(h[k]) for k in range(5, 16)} == TABELA


def test_esperanca_fixa():
    e = P.esperanca_fixa_centavos_por_jogo({11: 700, 12: 1400, 13: 3500})
    assert abs(float(e) / 100 - 0.8982993551071354) < 1e-10
    assert abs(float(e) / 350 - 0.256657) < 1e-6
    assert abs(3.5 - float(e) / 100 - 2.6017006449) < 1e-9


def test_marginais_pares_grupos():
    assert P.MARGINAL == 0.6 and abs(P.PAR - 0.35) < 1e-15
    assert abs(P.COVARIANCIA + 0.01) < 1e-15 and abs(P.CORRELACAO + 1 / 24) < 1e-12
    assert abs(P.prob_grupo_contido(1) - 0.6) < 1e-15
    assert abs(P.prob_grupo_contido(2) - 0.35) < 1e-15
    assert P.prob_grupo_contido(15) == 1 / D
    assert abs(sum(P.prob_impares(x) for x in range(16)) - 1) < 1e-12
    assert abs(sum(x * P.prob_impares(x) for x in range(16)) - 15 * 13 / 25) < 1e-12


def test_soma_e_moldura_por_enumeracao():
    u = universo()
    mat = ((u[:, None] >> np.arange(25, dtype=np.uint32)) & 1).astype(np.int8)
    soma = mat @ np.arange(1, 26)
    assert abs(soma.mean() - 195) < 1e-9
    moldura = [1, 2, 3, 4, 5, 6, 10, 11, 15, 16, 20, 21, 22, 23, 24, 25]
    assert len(moldura) == 16
    assert abs(mat[:, [d - 1 for d in moldura]].sum(axis=1).mean() - 16 * 0.6) < 1e-9


def test_markov():
    lim = P.limite_markov_recuperacao(1, 350, {11: 700, 12: 1400, 13: 3500})
    assert abs(lim - 0.8982993551071354 / 7) < 1e-12  # limiar discreto 700
    lim2 = P.limite_markov_recuperacao(2, 350, {11: 700, 12: 1400, 13: 3500})
    assert abs(lim2 - 2 * 0.8982993551071354 / 7) < 1e-12
    assert Fraction(comb(15, 11) * comb(10, 4), D) == Fraction(286650, D)
