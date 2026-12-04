"""Serviço de otimização combinatória (Fase 4) — motor A ``uniform_combinatorial``.

Fluxo por m: baselines neutros + greedy + busca local multi-start + NSGA-II (MC com CRN) ->
reavaliação EXATA dos finalistas e baselines -> fronteira de Pareto exata + hipervolume + CP-SAT.
"""

from __future__ import annotations

import time
import tracemalloc
from collections.abc import Callable

import numpy as np
import pandas as pd

from ..auditoria.manifesto import Execucao
from ..auditoria.registro_experimentos import registrar
from ..core.avaliacao import monte_carlo_evaluate
from ..core.bitmask import fmt
from ..core.combinacoes import D
from ..core.configuracoes import Config
from ..core.sementes import derivar_semente, rng_derivado
from ..financeiro.regras import centavos_para_reais
from ..otimizacao.busca import greedy, multi_start
from ..otimizacao.cobertura import balanceamento, distancia_minima
from ..otimizacao.exato import cobertura_maxima_cpsat
from ..otimizacao.genetico import nsga2
from ..otimizacao.objetivos import SENTIDO, Avaliador
from ..otimizacao.pareto import fronteira, hipervolume
from ..otimizacao.restricoes import chave, portfolio_valido
from ..otimizacao.templates import aleatorio_distinto, estruturas_neutras
from .importar import abrir_banco

PESOS = [{"recovery_fixed": 1.0}, {"coverage14plus": 1e-4, "loss_integral": 1.0},
         {"recovery_fixed": 1.0, "loss_integral": 0.5}]


def otimizar_m(m: int, cfg: Config, log: Callable | None = None, cancelar: Callable[[], bool] | None = None) -> dict:
    o = cfg.optimizer
    objetivos = list(o.objectives)
    t0 = time.time()
    aval = Avaliador(cfg.rules, o.mc_samples, derivar_semente(cfg.seed, "crn", m))
    rng = rng_derivado(cfg.seed, "otimizacao", m)
    candidatos: dict[tuple, dict] = {}

    def add(origem: str, t):
        t = [int(x) for x in t]
        if len(t) != m or not portfolio_valido(t):
            raise AssertionError(f"solução inválida de {origem}")
        candidatos.setdefault(chave(t), {"origem": origem, "jogos": sorted(t)})

    for nome, t in estruturas_neutras(m, cfg.seed).items():
        add(f"baseline:{nome}", t.tolist())
    pool = np.unique(np.concatenate([aleatorio_distinto(o.pool_size, rng)]
                                    + [t for t in estruturas_neutras(m, cfg.seed).values()]))
    t_greedy = time.time()
    for i, pesos in enumerate(PESOS):
        add(f"greedy:{i}", greedy(m, aval, pool[: min(len(pool), 300)], pesos))
        for s in multi_start(m, aval, pesos, rng, inicios=2, iteracoes=150):
            add(f"local:{i}", s)
    t_ga = time.time()
    ga = nsga2(m, aval, objetivos, o.population, o.generations, derivar_semente(cfg.seed, "nsga2", m),
               [c["jogos"] for c in candidatos.values()], cancelar)
    for s in ga["solucoes"]:
        add("nsga2", s)
    t_mc = time.time()
    # fronteira MC sobre todos os candidatos; finalistas = fronteira (até max_finalists) + todos os baselines
    lista = list(candidatos.values())
    F_mc = np.array([aval.mc(c["jogos"]).vetor_min(objetivos) for c in lista])
    nd = fronteira(F_mc)
    ordem = sorted(nd, key=lambda i: tuple(F_mc[i]))
    passo = max(1, len(ordem) // o.max_finalists)
    finalistas = {i for i in ordem[::passo][: o.max_finalists]}
    finalistas |= {i for i, c in enumerate(lista) if c["origem"].startswith("baseline")}
    # reavaliação exata + rechecagem MC com amostra NOVA independente
    linhas = []
    for i in sorted(finalistas):
        c = lista[i]
        ve, rep = aval.exato(c["jogos"])
        mc_novo = monte_carlo_evaluate(c["jogos"], cfg.rules, 20000, derivar_semente(cfg.seed, "rechecagem", m, i))
        vm = aval.mc(c["jogos"])
        bal = balanceamento(c["jogos"])
        linhas.append({
            "m": m, "origem": c["origem"], "jogos": " | ".join(fmt(t) for t in c["jogos"]),
            "mascaras": " ".join(map(str, c["jogos"])),
            "cobertura14mais": ve.coverage14plus, "p14mais": ve.coverage14plus / D, "p15": m / D,
            "eficiencia": ve.coverage14plus / (151 * m), "p_recuperacao": ve.recovery_fixed,
            "p_recupera_50": ve.recovery_50, "p_perda_integral": ve.loss_integral,
            "p_algum_premio": rep["p_algum_premio"], "p_lucro": rep["metricas_fixas"]["p_lucro"],
            "e_receita_cents": rep["metricas_fixas"]["receita_esperada_cents"],
            "cvar95_perda_cents": rep["metricas_fixas"]["cvar95_perda_cents"],
            "e_numero_premios": rep["e_numero_premios"],
            "mc_busca_p_recuperacao": vm.recovery_fixed, "mc_busca_se": vm.se,
            "mc_novo_p_recuperacao": mc_novo.metricas_fixas["p_recuperacao"],
            "dist_minima": distancia_minima(c["jogos"]), "desvio_balanceamento": bal["desvio_quadratico"],
            "avaliacao": "exact",
        })
    df = pd.DataFrame(linhas)
    F_ex = np.column_stack([-df.cobertura14mais, -df.p_recuperacao, df.p_perda_integral])
    nd_ex = set(fronteira(F_ex).tolist())
    df["pareto_exato"] = [i in nd_ex for i in range(len(df))]
    ref = np.array([0.0, 0.0, 1.0])  # pior caso: cobertura 0, recuperação 0, perda integral 1
    F_norm = F_ex / np.array([151 * m, 1, 1])
    hv = hipervolume(F_norm[df.pareto_exato.to_numpy()], ref)
    t_cp = time.time()
    cp = cobertura_maxima_cpsat(pool[: min(len(pool), 400)].tolist(), m, o.cpsat_time_limit_s,
                                seed=derivar_semente(cfg.seed, "cpsat", m) % 1000)
    tempos = {"greedy_local_s": t_ga - t_greedy, "nsga2_s": t_mc - t_ga, "exato_finalistas_s": t_cp - t_mc,
              "cpsat_s": time.time() - t_cp, "total_s": time.time() - t0}
    if log:
        log("otimizacao_m", m=m, candidatos=len(lista), finalistas=len(df), **tempos)
    return {"m": m, "tabela": df, "hipervolume": hv, "referencia_hv": ref.tolist(), "cpsat": cp,
            "candidatos": len(lista), "avaliacoes_mc": aval.avaliacoes, "amostra_mc": o.mc_samples,
            "objetivos": {k: SENTIDO[k] for k in objetivos}, "tempos": tempos,
            "invariantes": {"p15": m / D, "e_receita_fixa_cents": float(df.e_receita_cents.iloc[0])}}


def executar_otimizacao(cfg: Config, tamanhos: list[int] | None = None, saida=None, cancelar=None,
                        progresso=None) -> dict:
    tamanhos = tamanhos or cfg.optimizer.sizes
    ex = Execucao("otimizacao", cfg, saida, {"motor": "uniform_combinatorial", "tamanhos": tamanhos,
                                             "avaliacao_busca": "Monte Carlo com CRN", "finalistas": "exata"})
    tracemalloc.start()
    try:
        res = []
        validos = [m for m in tamanhos if m > 0]
        for i, m in enumerate(validos):
            if cancelar is not None and cancelar():
                raise InterruptedError("otimização cancelada")
            res.append(otimizar_m(m, cfg, ex.evento, cancelar))
            if progresso:
                progresso(i + 1, len(validos))
        pico = tracemalloc.get_traced_memory()[1]
        tabela = pd.concat([r["tabela"] for r in res], ignore_index=True)
        tabela.to_csv(ex.dir / "pareto.csv", sep=";", index=False, encoding="utf-8-sig")
        metricas = {"por_m": [{k: v for k, v in r.items() if k != "tabela"} for r in res],
                    "pico_memoria_python_mb": pico / 2**20, "nao_apostar": {"custo_cents": 0, "saldo_cents": 0}}
        (ex.dir / "report.md").write_text(relatorio_otimizacao(res), encoding="utf-8")
        ex.finalizar("ok", metricas)
        registrar(abrir_banco(cfg), ex, None, "uniforme exato", {"tamanhos": tamanhos})
        return {"id": ex.id, "dir": str(ex.dir), "resultados": res, "tabela": tabela, **metricas}
    except BaseException as e:
        ex.finalizar("cancelado" if isinstance(e, InterruptedError) else "erro", erro=repr(e))
        raise
    finally:
        tracemalloc.stop()


def _p(x, c=4):
    return f"{100 * x:.{c}f}%"


def relatorio_otimizacao(res: list[dict]) -> str:
    l = ["# Otimização combinatória — motor uniforme (exato nos finalistas)", "",
         "> Sob uniformidade, **P(15) = m/D e E[receita fixa] = m·R$ 0,898** são invariantes: nenhuma combinação "
         "muda a média. A otimização troca cobertura 14+, chance de recuperar o custo e chance de receita zero "
         "entre si. Não apostar: custo R$ 0,00. Simulação apenas.", ""]
    for r in res:
        m, df, cp = r["m"], r["tabela"], r["cpsat"]
        l += [f"## m = {m} (custo {centavos_para_reais(m * 350)})", "",
              f"Candidatos avaliados por MC (CRN, {r['amostra_mc']} sorteios): {r['candidatos']}; "
              f"hipervolume da fronteira exata (normalizado; ref. {r['referencia_hv']}): {r['hipervolume']:.6f}. "
              f"CP-SAT (cobertura 14+, pool {cp.get('pool')}): **{cp['status']}**, cobertura {cp.get('cobertura')}"
              f" de {151 * m}. Tempos: " + ", ".join(f"{k} {v:.1f}" for k, v in r["tempos"].items()), "",
              "| origem | Pareto | cobertura 14+ | efic. | P(recupera) | P(≥50%) | P(receita 0) | P(lucro) | "
              "E[receita] | MC busca ± ep | MC novo | dist. mín. |", "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for _, x in df.sort_values(["pareto_exato", "p_recuperacao"], ascending=False).iterrows():
            l.append(f"| {x.origem} | {'✓' if x.pareto_exato else ''} | {x.cobertura14mais} | {x.eficiencia:.3f} | "
                     f"{_p(x.p_recuperacao, 3)} | {_p(x.p_recupera_50, 3)} | {_p(x.p_perda_integral, 3)} | "
                     f"{_p(x.p_lucro, 3)} | {centavos_para_reais(x.e_receita_cents)} | "
                     f"{_p(x.mc_busca_p_recuperacao, 2)} ± {_p(x.mc_busca_se, 2)} | {_p(x.mc_novo_p_recuperacao, 2)}"
                     f" | {x.dist_minima} |")
        l.append("")
    return "\n".join(l) + "\n"
