"""Benchmark real (tempo, memória, hardware) — seções 7.2 e 14.3. Nada aqui é número ilustrativo."""

from __future__ import annotations

import resource
import time
import tracemalloc

from ..auditoria.manifesto import Execucao, ambiente, versoes
from ..core.avaliacao import coverage_14plus, exact_evaluate, monte_carlo_evaluate
from ..core.combinacoes import D, _universo_memoria, universo
from ..core.configuracoes import Config
from ..core.sementes import rng_derivado
from ..otimizacao.templates import aleatorio_distinto


def _medir(f):
    tracemalloc.start()
    t = time.perf_counter()
    r = f()
    dt = time.perf_counter() - t
    pico = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return r, dt, pico / 2**20


def executar_benchmark(cfg: Config, m: int = 10, amostra_mc: int = 200000) -> dict:
    ex = Execucao("benchmark", cfg)
    _universo_memoria.cache_clear()
    u, t_u, mem_u = _medir(universo)
    jogos = aleatorio_distinto(m, rng_derivado(cfg.seed, "bench")).tolist()
    rep, t_ex, mem_ex = _medir(lambda: exact_evaluate(jogos, cfg.rules, batch_size=cfg.execution.batch_size))
    mc, t_mc, mem_mc = _medir(lambda: monte_carlo_evaluate(jogos, cfg.rules, amostra_mc, cfg.seed))
    cob, t_cob, _ = _medir(lambda: coverage_14plus(jogos))
    comp = {}
    for k in ("p_recuperacao", "p_perda_integral", "p_recupera_50"):
        e, a, se = rep.metricas_fixas[k], mc.metricas_fixas[k], mc.erro_padrao.get(k)
        comp[k] = {"exato": e, "mc": a, "erro_padrao_mc": se, "z": (a - e) / se if se else None,
                   "dentro_4_ep": abs(a - e) <= 4 * se if se else None}
    r = {"m": m, "D": D, "universo": {"tempo_s": t_u, "pico_python_mb": mem_u, "bytes": int(u.nbytes)},
         "exato": {"tempo_s": t_ex, "pico_python_mb": mem_ex, "throughput_sorteios_por_s": D / t_ex,
                   "lote": cfg.execution.batch_size},
         "monte_carlo": {"amostras": amostra_mc, "tempo_s": t_mc, "pico_python_mb": mem_mc},
         "cobertura_vizinhanca": {"tempo_s": t_cob, "resultados": cob.resultados_14mais},
         "exato_vs_mc": comp, "rss_max_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
         "hardware": ambiente(), "versoes": versoes()}
    ex.finalizar("ok", r)
    return {"dir": str(ex.dir), **r}
