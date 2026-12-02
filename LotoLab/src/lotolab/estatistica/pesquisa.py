"""Orquestração da pesquisa estatística (Fase 3): estatísticas globais, nulo simulado, correções.

Cada hipótese tem ID, estatística, baseline e teste registrados ANTES de olhar o resultado; os
lags/janelas são fixos neste arquivo (registro de pré-especificação).
"""

from __future__ import annotations

import numpy as np

from ..core.sementes import rng_derivado
from . import ciclos, correlacoes, diagnosticos, frequencias, markov
from .equilibrio import testes_categorias
from .nulo import historia_nula, ordem_nula
from .testes import benjamini_hochberg, holm, pvalor_empirico

LAGS = 10
JANELAS_GRUPOS = (10, 50, 200)

HIPOTESES = [
    # id, método, descrição, estatística, cauda
    ("H01", "M29/M05", "Uniformidade marginal das 25 dezenas", "chi2_uniformidade", "superior"),
    ("H02", "M05", "Desvio extremo de alguma dezena", "max_abs_z_dezena", "superior"),
    ("H03", "M02", "Persistência/compensação entre blocos de 100", "regressao_media", "bilateral"),
    ("H04", "M07", "Dependência de 1ª ordem presença/ausência", "chi2_markov", "superior"),
    ("H05", "M11", "Duração média dos ciclos de cobertura", "ciclo_medio", "bilateral"),
    ("H06", "M12", "Hazard por atraso difere de 0,6", "chi2_atrasos", "superior"),
    ("H07", "M13", "Coocorrência de pares (global)", "soma_z2_pares", "superior"),
    ("H08", "M13", "Par extremo", "max_abs_z_par", "superior"),
    ("H09", "M14", "Coocorrência de trios (global)", "soma_z2_trios", "superior"),
    ("H10", "M14", "Trio extremo", "max_abs_z_trio", "superior"),
    ("H11", "M24", "Informação mútua lag 1 (soma das dezenas)", "mi_lag1", "superior"),
    ("H12", "M29", "Runs (soma z²)", "soma_z2_runs", "superior"),
    ("H13", "M29", "Autocorrelação lags 1–10 (soma dos quadrados)", "soma_ac2", "superior"),
    ("H14", "M21", "Pico de periodograma", "pico_fourier", "superior"),
    ("H15", "M23", "Homogeneidade entre 4 eras", "chi2_eras", "superior"),
    ("H16", "M23", "CUSUM máximo", "cusum_max", "superior"),
    ("H17", "M15", "Entropia marginal (desvio do máximo)", "deficit_entropia", "superior"),
    ("H19", "M13", "Pares condicionais às marginais observadas", "soma_z2_pares_cond", "superior"),
    ("H20", "M05/M23", "Replicação: correlação dos Z entre metades do histórico", "corr_z_metades", "bilateral"),
]


def estatisticas_globais(mat: np.ndarray) -> dict[str, float]:
    z = frequencias.zscores(mat)
    zp = correlacoes.z_pares(mat)
    zt = correlacoes.z_trios(mat)
    ac = diagnosticos.autocorrelacoes(mat, LAGS)
    ent = diagnosticos.entropia_marginal(mat)
    cic = ciclos.ciclos(mat)
    return {
        "chi2_uniformidade": frequencias.chi2_uniformidade(mat),
        "max_abs_z_dezena": float(np.abs(z).max()),
        "regressao_media": frequencias.regressao_media(mat, 100),
        "chi2_markov": markov.chi2_markov_por_dezena(mat),
        "ciclo_medio": float(cic.mean()) if len(cic) else float("nan"),
        "chi2_atrasos": ciclos.atrasos(mat)["chi2"],
        "soma_z2_pares": float((zp**2).sum()),
        "max_abs_z_par": float(np.abs(zp).max()),
        "soma_z2_trios": float((zt**2).sum()),
        "max_abs_z_trio": float(np.abs(zt).max()),
        "mi_lag1": float(correlacoes.informacao_mutua_lag(mat, 1).sum()),
        "soma_z2_runs": float((diagnosticos.runs_z(mat) ** 2).sum()),
        "soma_ac2": float((ac**2).sum()),
        "pico_fourier": diagnosticos.periodograma_max(mat)[0],
        "chi2_eras": diagnosticos.homogeneidade_eras(mat)["chi2"],
        "cusum_max": float(diagnosticos.cusum_max(mat).max()),
        "deficit_entropia": ent["maximo"] - ent["plugin"],
        "soma_z2_pares_cond": float((correlacoes.z_pares_condicional(mat) ** 2).sum()),
        "corr_z_metades": float(np.corrcoef(frequencias.zscores(mat[: len(mat) // 2]),
                                            frequencias.zscores(mat[len(mat) // 2:]))[0, 1]),
    }


def executar_pesquisa(mat: np.ndarray, bolas: np.ndarray | None, reps: int, seed: int, alfa: float = 0.05,
                      progresso=None, cancelar=None) -> dict:
    obs = estatisticas_globais(mat)
    nulos: dict[str, list[float]] = {k: [] for k in obs}
    pos_nulo: list[float] = []
    pos_obs = diagnosticos.chi2_posicoes(bolas) if bolas is not None else None
    for r in range(reps):
        if cancelar is not None and cancelar():
            raise InterruptedError("pesquisa cancelada")
        sim = historia_nula(len(mat), rng_derivado(seed, "pesquisa", r))
        for k, v in estatisticas_globais(sim).items():
            nulos[k].append(v)
        if bolas is not None:  # ordem nula: permutação uniforme dentro de cada sorteio REAL
            pos_nulo.append(diagnosticos.chi2_posicoes(ordem_nula(mat, rng_derivado(seed, "pos", r))))
        if progresso:
            progresso(r + 1, reps)
    linhas = []
    for hid, metodo, desc, est, cauda in HIPOTESES:
        arr = np.array(nulos[est])
        linhas.append({"id": hid, "metodo": metodo, "descricao": desc, "estatistica": est,
                       "observado": obs[est], "nulo_media": float(arr.mean()), "nulo_p95": float(np.quantile(arr, .95)),
                       "p_simulado": pvalor_empirico(obs[est], arr, bilateral=(cauda == "bilateral")),
                       "simulacoes": reps})
    if pos_obs is not None:
        arr = np.array(pos_nulo)
        linhas.append({"id": "H18", "metodo": "M29", "descricao": "Posição de extração uniforme (25×15)",
                       "estatistica": "chi2_posicoes", "observado": pos_obs, "nulo_media": float(arr.mean()),
                       "nulo_p95": float(np.quantile(arr, .95)), "p_simulado": pvalor_empirico(pos_obs, arr, False),
                       "simulacoes": reps})
    p = [x["p_simulado"] for x in linhas]
    ph, pb = holm(p), benjamini_hochberg(p)
    for x, a, b in zip(linhas, ph, pb, strict=True):
        x["p_holm"], x["p_bh"] = float(a), float(b)
        x["rejeita_nulo_holm"] = bool(a < alfa)
    detalhes = {
        "dezenas": frequencias.tabela_dezenas(mat),
        "chi2_uniformidade_p_aprox": float(__import__("scipy.stats", fromlist=["chi2"]).chi2.sf(
            obs["chi2_uniformidade"], 24)),
        "pares_top": correlacoes.tabela_pares(mat),
        "grafo": correlacoes.grafo_comunidades(mat),
        "markov_ordem1": markov.transicoes(mat, 1),
        "markov_ordem2": markov.transicoes(mat, 2),
        "atrasos": ciclos.atrasos(mat),
        "ciclos": {"n": int(len(ciclos.ciclos(mat))), "media": obs["ciclo_medio"]},
        "eras": diagnosticos.homogeneidade_eras(mat),
        "entropia": diagnosticos.entropia_marginal(mat),
        "categorias": testes_categorias(mat),
        "grupos_futuros": {str(j): frequencias.grupos_futuros(mat, j, 1000) for j in JANELAS_GRUPOS},
        "metades": {"chi2_1a": frequencias.chi2_uniformidade(mat[: len(mat) // 2]),
                    "chi2_2a": frequencias.chi2_uniformidade(mat[len(mat) // 2:]),
                    "z_1a": frequencias.zscores(mat[: len(mat) // 2]).tolist(),
                    "z_2a": frequencias.zscores(mat[len(mat) // 2:]).tolist()},
        "posicoes": diagnosticos.matriz_posicoes(bolas).tolist() if bolas is not None else None,
    }
    return {"hipoteses": linhas, "detalhes": detalhes, "alfa": alfa,
            "n_hipoteses_familia": len(linhas), "janelas_registradas": list(JANELAS_GRUPOS), "lags": LAGS}
