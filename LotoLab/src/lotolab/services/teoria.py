"""Relatório teórico exato por número de jogos e estrutura (Fase 1)."""

from __future__ import annotations

from ..core import probabilidades as P
from ..core.avaliacao import exact_evaluate
from ..core.combinacoes import D
from ..core.configuracoes import Config
from ..otimizacao.templates import estruturas_neutras


def relatorio_teorico(cfg: Config, tamanhos: list[int]) -> dict:
    regras = cfg.rules
    e1 = P.esperanca_fixa_centavos_por_jogo(regras.fixed_prizes_cents)
    out = {
        "D": D,
        "tabela_pontos": P.tabela_pontos(),
        "esperanca_pontos": float(P.esperanca_pontos()),
        "prob_faixas": {k: P.prob_pontos(k) for k in range(11, 16)},
        "esperanca_fixa_por_jogo_cents": float(e1),
        "retorno_relativo_fixo": float(e1) / regras.ticket_cents,
        "aviso": "Sob uniformidade E[R_f] = m·E[r] para QUALQUER estrutura; P(15) = m/D. "
                 "Estruturas mudam a distribuição (recuperação, perda integral, cobertura 14+), não a média.",
        "por_m": [],
    }
    for m in tamanhos:
        if m == 0:
            out["por_m"].append({"m": 0, "estrutura": "NaoApostar", "custo_cents": 0, "receita_esperada_cents": 0,
                                 "p_15": 0.0, "nota": "taxas de retorno/recuperação N/A (custo zero)"})
            continue
        for nome, jogos in estruturas_neutras(m, cfg.seed).items():
            rep = exact_evaluate(jogos.tolist(), regras, batch_size=cfg.execution.batch_size)
            mf, cob = rep.metricas_fixas, rep.cobertura
            out["por_m"].append({
                "m": m, "estrutura": nome, "custo_cents": rep.custo_cents,
                "receita_esperada_cents": mf["receita_esperada_cents"],
                "p_15": cob["p_15"], "p_14mais": cob["p_14mais"], "p_melhor_14": cob["p_melhor_14"],
                "eficiencia_cobertura": cob["eficiencia"],
                "p_algum_premio": rep.p_algum_premio, "p_recuperacao": mf["p_recuperacao"],
                "p_lucro": mf["p_lucro"], "p_perda_integral": mf["p_perda_integral"],
                "p_recupera_50": mf["p_recupera_50"], "e_numero_premios": rep.e_numero_premios,
                "cvar95_perda_cents": float(mf["cvar95_perda_cents"]),
                "limite_markov": P.limite_markov_recuperacao(m, regras.ticket_cents, regras.fixed_prizes_cents),
            })
    return out
