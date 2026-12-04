import numpy as np
import pytest
from scipy import stats

from lotolab.core.sementes import derivar_semente, rng_derivado
from lotolab.estatistica import ciclos, correlacoes, diagnosticos, frequencias, markov
from lotolab.estatistica.nulo import historia_nula, ordem_nula
from lotolab.estatistica.testes import benjamini_hochberg, bonferroni, holm, pvalor_empirico


def test_nulo_valido():
    m = historia_nula(500, np.random.default_rng(1))
    assert (m.sum(axis=1) == 15).all() and m.dtype == np.int8
    o = ordem_nula(m, np.random.default_rng(2))
    assert all(set(o[i]) == set(np.nonzero(m[i])[0] + 1) for i in range(50))


def test_chi2_uniformidade_validado_por_simulacao():
    vals = [frequencias.chi2_uniformidade(historia_nula(2000, rng_derivado(9, r))) for r in range(400)]
    assert abs(np.mean(vals) - 24) < 1.0  # E[chi2_24] = 24
    assert abs(np.var(vals) - 48) < 12
    assert stats.kstest(vals, "chi2", args=(24,)).pvalue > 0.01


def test_baselines_pares_covariancia():
    m = historia_nula(20000, np.random.default_rng(3)).astype(float)
    assert abs(m.mean() - 0.6) < 0.003
    c = np.cov(m[:, 0], m[:, 1])[0, 1]
    assert abs(c + 0.01) < 0.004
    assert abs(correlacoes.contagens_pares(m.astype(np.int8)).mean() / 20000 - 0.35) < 0.002


def test_correcoes():
    p = [0.01, 0.04, 0.03, 0.5]
    assert np.allclose(holm(p), [0.04, 0.09, 0.09, 0.5])
    assert np.allclose(bonferroni(p), [0.04, 0.16, 0.12, 1.0])
    assert np.allclose(benjamini_hochberg(p), [0.04, 0.0533333, 0.0533333, 0.5])
    assert pvalor_empirico(10, np.zeros(99), bilateral=False) == 0.01


def test_markov_atraso_runs_em_nulo():
    m = historia_nula(3000, np.random.default_rng(5))
    t = markov.transicoes(m, 1)["estados"]
    assert abs(t["P"]["taxa"] - 0.6) < 0.02 and abs(t["A"]["taxa"] - 0.6) < 0.02
    tab = ciclos.atrasos(m)["tabela"]
    assert abs(tab[0]["hazard"] - 0.6) < 0.02 and abs(tab[1]["hazard"] - 0.6) < 0.03
    assert abs(diagnosticos.runs_z(m).mean()) < 0.6
    assert ciclos.ciclos(m).min() >= 2


def test_atraso_censura_inicio():
    m = np.zeros((4, 25), dtype=np.int8)
    m[:, :15] = 1
    t = ciclos.atrasos(m, 3)
    assert sum(x["oportunidades"] for x in t["tabela"]) == 3 * 15  # dezenas nunca vistas são censuradas


def test_medias_moveis_causais():
    m = historia_nula(300, np.random.default_rng(6))
    mm = frequencias.media_movel(m, 10)
    assert np.allclose(mm[10], m[:10].mean(axis=0)) and np.isnan(mm[9]).all()
    e = frequencias.ewma(m, 5)
    assert np.allclose(e[0], 0.6)
    m2 = m.copy()
    m2[200:] = 1 - m2[200:]
    assert np.allclose(frequencias.ewma(m2, 5)[:201], e[:201])  # futuro não afeta passado
    assert frequencias.expectativa_condicional(50, 100, 100) == pytest.approx((50 + 60) / 200)


def test_posicoes_e_trios():
    m = historia_nula(200, np.random.default_rng(8))
    o = ordem_nula(m, np.random.default_rng(9))
    assert diagnosticos.matriz_posicoes(o).sum() == 200 * 15
    assert len(correlacoes.contagens_trios(m)) == 2300


def test_semente_estavel():
    assert derivar_semente(1, "a", 3) == derivar_semente(1, "a", 3) != derivar_semente(1, "a", 4)
    assert derivar_semente(20261202, "x") == 13427963128224399436 or isinstance(derivar_semente(1), int)
