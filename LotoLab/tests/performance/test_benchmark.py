import time

import pytest

from lotolab.core.avaliacao import exact_evaluate, monte_carlo_evaluate
from lotolab.core.configuracoes import Rules
from lotolab.core.sementes import rng_derivado
from lotolab.otimizacao.templates import aleatorio_distinto


@pytest.mark.slow
def test_exato_10_jogos_e_mc_concordam():
    jogos = aleatorio_distinto(10, rng_derivado(1, "bench")).tolist()
    t = time.perf_counter()
    ex = exact_evaluate(jogos, Rules())
    dt = time.perf_counter() - t
    assert dt < 60, f"avaliação exata levou {dt:.1f}s"
    mc = monte_carlo_evaluate(jogos, Rules(), 200000, 3)
    for k in ("p_recuperacao", "p_perda_integral", "p_recupera_50"):
        assert abs(mc.metricas_fixas[k] - ex.metricas_fixas[k]) <= 4.5 * mc.erro_padrao[k]
