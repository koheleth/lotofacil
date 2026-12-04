import math
from itertools import combinations

import numpy as np
import pandas as pd
import pytest

from lotolab.backtesting.champion_challenger import Protocolo, avaliar
from lotolab.core.bitmask import matrix_from_masks
from lotolab.core.combinacoes import D, universo
from lotolab.estatistica.nulo import historia_nula
from lotolab.inteligencia_artificial import features as F
from lotolab.inteligencia_artificial.avaliacao import (
    BRIER_NULO,
    LOGLOSS_CONJ_NULO,
    LOGLOSS_NULO,
    bootstrap_blocos,
    scores,
)
from lotolab.inteligencia_artificial.calibracao import (
    esp,
    log_loss_conjunto,
    log_normalizador,
    marginais_induzidas,
    pesos_para_marginais,
    projetar_soma,
)
from lotolab.inteligencia_artificial.modelos import BayesShrinkage, Logistica


def test_features_causais():
    m = historia_nula(700, np.random.default_rng(1))
    a = F.calcular(m)
    m2 = m.copy()
    m2[400:] = historia_nula(300, np.random.default_rng(2))
    b = F.calcular(m2)
    assert np.array_equal(a[:401], b[:401])  # linha t usa só < t
    assert not np.array_equal(a[401:], b[401:])
    assert a.shape == (700, 25, len(F.NOMES))


def test_projecao_e_modelo_conjunto():
    p = projetar_soma(np.random.default_rng(3).uniform(0.3, 0.9, 25))
    assert abs(p.sum() - 15) < 1e-9 and (p > 0).all() and (p < 1).all()
    w = np.ones(25)
    assert math.isclose(log_normalizador(w), math.log(D), rel_tol=1e-12)
    assert np.allclose(marginais_induzidas(w), 0.6)
    s = np.zeros(25, bool)
    s[:15] = True
    assert math.isclose(log_loss_conjunto(w, s), math.log(D), rel_tol=1e-12)
    alvo = projetar_soma(np.random.default_rng(4).uniform(0.5, 0.7, 25))
    wa = pesos_para_marginais(alvo)
    assert np.allclose(marginais_induzidas(wa), alvo, atol=1e-8)


def test_normalizacao_por_enumeracao():
    rng = np.random.default_rng(5)
    w = rng.uniform(0.5, 2, 25)
    u = universo()
    total = 0.0
    lw = np.log(w)
    for i in range(0, D, 500000):
        total += np.exp(matrix_from_masks(u[i:i + 500000]) @ lw).sum()
    assert math.isclose(total, esp(w)[15], rel_tol=1e-9)
    w8 = rng.uniform(0.5, 2, 8)
    soma = sum(np.prod(w8[list(c)]) for c in combinations(range(8), 3))
    assert math.isclose(soma, esp(w8, 3)[3], rel_tol=1e-12)


def test_baselines_scores():
    y = np.zeros(25)
    y[:15] = 1
    s = scores(np.full(25, 0.6), y)
    assert math.isclose(s["brier"], BRIER_NULO) and math.isclose(s["logloss"], LOGLOSS_NULO)
    assert math.isclose(s["logloss_conjunto"], LOGLOSS_CONJ_NULO, rel_tol=1e-9)


def test_modelos_ajustam_so_no_treino():
    m = historia_nula(800, np.random.default_rng(6))
    X = F.calcular(m)
    b = BayesShrinkage().ajustar(X[:600], m[:600])
    p = b.prever(X[600], m[:600])
    assert abs(p.sum() - 15) < 1e-6 and b.kappa > 100  # nulo: forte shrinkage
    lg = Logistica(0.1).ajustar(X[:600], m[:600])
    assert abs(lg.prever(X[600], m[:600]).sum() - 15) < 1e-6


def _scores_sinteticos(melhora: float, n: int = 800, seed: int = 0):
    rng = np.random.default_rng(seed)
    base = 0.24 + rng.normal(0, 0.002, n)
    linhas = []
    for i in range(n):
        linhas += [{"concurso": i, "familia": "uniforme", "brier": base[i]},
                   {"concurso": i, "familia": "bom", "brier": base[i] - melhora + rng.normal(0, 0.0005)},
                   {"concurso": i, "familia": "ruim", "brier": base[i] + 0.002 + rng.normal(0, 0.0005)}]
    return pd.DataFrame(linhas)


def test_champion_challenger_promove_e_rejeita():
    decs, est = avaliar(_scores_sinteticos(0.002), Protocolo())
    assert est["bom"] == "challenger" and est["ruim"] == "rejeitado" and est["uniforme"] == "champion"
    decs, est = avaliar(_scores_sinteticos(0.002), Protocolo(promocao_preditiva=True))
    assert est["bom"] == "champion"
    decs, est = avaliar(_scores_sinteticos(0.0), Protocolo())
    assert est["bom"] in ("observacao", "rejeitado")
    assert all(d.alfa_revisao == pytest.approx(0.05 / 4) for d in decs)


def test_bootstrap():
    lo, hi = bootstrap_blocos(np.random.default_rng(1).normal(1, 1, 500))
    assert lo < 1 < hi
