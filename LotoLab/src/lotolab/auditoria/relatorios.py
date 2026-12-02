"""Relatórios Markdown gerados a partir das métricas reais (sem números narrativos)."""

from __future__ import annotations

from ..core.configuracoes import Config
from ..financeiro.regras import centavos_para_reais

RESSALVA = ("> **Simulação retrospectiva.** O histórico 1–3843 já foi explorado em estudos anteriores; nenhum trecho "
            "dele é teste prospectivo intocado. Rateios de 14/15 não foram fornecidos: valores contabilizados são "
            "**parciais (faixas fixas 11–13)**. Nenhuma aposta real foi feita.")


def _pct(x) -> str:
    return "N/A" if x is None else f"{100 * x:.2f}%"


def relatorio_backtest(m: dict, cfg: Config) -> str:
    linhas = [f"# Relatório de backtest — concursos {m['inicio']} a {m['fim']}", "", RESSALVA, "",
              f"- Janela expansiva; previsões geradas só com concursos < alvo; {m['avaliacoes']} avaliações.",
              f"- Regras: {cfg.rules.mode}, aposta {centavos_para_reais(cfg.rules.ticket_cents)}, prêmios fixos "
              f"{ {k: centavos_para_reais(v) for k, v in cfg.rules.fixed_prizes_cents.items()} }.",
              f"- Controle aleatório: {m['replicas_controle']} réplicas por m. Correção: {cfg.validation.correction}, "
              f"alfa {cfg.validation.alpha}.", "- Alternativa **não apostar**: custo R$ 0,00, saldo R$ 0,00.", "",
              "| política | motor | m | recuperados | taxa | p0 exato | controle (média) | p bruto | p corrigido |"
              " receita fixa | custo | saldo parcial | 14/15 (rateio desconhecido) |",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in m["resumo"]:
        def f(x, casas=4):
            return "—" if x is None or x != x else f"{x:.{casas}g}"
        linhas.append(
            f"| {r['politica']} | {r['motor']} | {r['jogos']} | {r['recuperados']} | {_pct(r['taxa_recuperacao'])} | "
            f"{_pct(r['p0_exato']) if r['p0_exato'] is not None else '—'} | "
            f"{f(r.get('controle_media_recuperados'), 5)} | {f(r['p_binomial'])} | {f(r['p_corrigido'])} | "
            f"{centavos_para_reais(r['receita_fixa_cents'])} | {centavos_para_reais(r['custo_cents'])} | "
            f"{centavos_para_reais(r['saldo_fixo_cents'])} | {r['p14']}/{r['p15']} |")
    sig = [r for r in m["resumo"] if r.get("significativo_corrigido")]
    linhas += ["", "## Conclusão automática", ""]
    n_hip = sum(1 for r in m["resumo"] if r.get("p_corrigido") is not None)
    if sig:
        linhas.append(f"{len(sig)} de {n_hip} hipóteses com p corrigido < alfa **nesta amostra retrospectiva** "
                      "(já explorada; não é teste prospectivo). Isso não autoriza promoção (seção 10.4):")
        for r in sig:
            direcao = "ACIMA" if r["efeito_vs_p0"] > 0 else "ABAIXO"
            linhas.append(f"- {r['politica']} m={r['jogos']}: recuperação {_pct(r['taxa_recuperacao'])} vs nulo "
                          f"{_pct(r['p0_exato'])} ({direcao} do nulo; p corrigido {r['p_corrigido']:.4g}).")
    else:
        linhas.append("Nenhuma hipótese histórica difere do nulo após correção de multiplicidade. "
                      "O modelo nulo (sorteio uniforme) permanece.")
    linhas.append("Saldos são negativos ou parciais; nenhum resultado simulado é promessa de retorno.")
    return "\n".join(linhas) + "\n"


def relatorio_estatistica(r: dict) -> str:
    l = ["# Laboratório estatístico — histórico completo", "",
         "> **Exploratório e retrospectivo.** O histórico já foi examinado antes; p-valores aqui não são "
         "confirmatórios. Fonte de terceiros (As Loterias), não conferida com a Caixa. Significância por "
         f"simulação nula que preserva 15 dezenas por concurso ({r['hipoteses'][0]['simulacoes']} históricos), "
         "família corrigida por Holm (e BH como referência exploratória).", "",
         f"Concursos analisados: {r['concursos']}. Hipóteses na família: {r['n_hipoteses_familia']}.", "",
         "| ID | método | hipótese | observado | média nula | p simulado | p Holm | p BH | rejeita (Holm) |",
         "|---|---|---|---:|---:|---:|---:|---:|---|"]
    for x in r["hipoteses"]:
        l.append(f"| {x['id']} | {x['metodo']} | {x['descricao']} | {x['observado']:.4g} | {x['nulo_media']:.4g} | "
                 f"{x['p_simulado']:.4g} | {x['p_holm']:.4g} | {x['p_bh']:.4g} | "
                 f"{'sim' if x['rejeita_nulo_holm'] else 'não'} |")
    d = r["detalhes"]
    l += ["", f"Qui-quadrado de uniformidade (aprox. 24 g.l.): p ≈ {d['chi2_uniformidade_p_aprox']:.3g}. "
          f"Metades: χ² = {d['metades']['chi2_1a']:.1f} (1ª) e {d['metades']['chi2_2a']:.1f} (2ª).", "",
          "## Dezenas (Z = (obs − 0,6n)/√(0,24n); faixa de 95% individual NÃO é simultânea)", "",
          "| dezena | contagem | esperado | Z | p binomial bruto |", "|---:|---:|---:|---:|---:|"]
    for x in d["dezenas"]:
        l.append(f"| {x['dezena']:02d} | {x['contagem']} | {x['esperado']:.1f} | {x['z']:+.2f} | "
                 f"{x['p_binomial']:.3g} |")
    l += ["", "## Atrasos (hazard empírico; nulo 0,6 para qualquer atraso)", "",
          "| atraso | oportunidades | presenças | hazard | IC95 |", "|---|---:|---:|---:|---|"]
    for x in d["atrasos"]["tabela"]:
        lo, hi = x["ic95"]
        l.append(f"| {x['atraso']} | {x['oportunidades']} | {x['presencas']} | "
                 f"{x['hazard']:.4f} | [{lo:.4f}; {hi:.4f}] |" if x["hazard"] is not None else
                 f"| {x['atraso']} | 0 | 0 | — | — |")
    l += ["", "## Grupos atrasado/neutro/adiantado (janela anterior ao alvo, alvos ≥ 1001)", ""]
    for j, g in d["grupos_futuros"].items():
        l.append(f"- janela {j}: " + "; ".join(f"{k} {v['taxa']:.4f}" for k, v in g.items() if isinstance(v, dict))
                 + f" — p homogeneidade {g['chi2_homogeneidade_p']:.3g}")
    l += ["", "## Categorias (distribuição exata por enumeração)", ""]
    for k, v in d["categorias"].items():
        l.append(f"- {k}: média observada {v['media_obs']:.4f} vs teórica {v['media_teorica']:.4f}; "
                 f"χ² = {v['chi2']:.2f} ({v['gl']} g.l.), p = {v['p']:.3g}")
    rej = [x for x in r["hipoteses"] if x["rejeita_nulo_holm"]]
    l += ["", "## Conclusão automática", ""]
    if rej:
        l.append("Hipóteses com rejeição do nulo após Holm (retrospectivo, NÃO confirmatório): "
                 + ", ".join(f"{x['id']} ({x['descricao']})" for x in rej) + ".")
        ids = {x["id"] for x in rej}
        h19 = next((x for x in r["hipoteses"] if x["id"] == "H19"), None)
        if ids & {"H07", "H09"} and h19 is not None and not h19["rejeita_nulo_holm"]:
            l.append("Os desvios de pares/trios (H07/H09) desaparecem quando o baseline usa as marginais observadas "
                     "(H19 não rejeita): são consequência do desvio marginal, não de afinidade entre dezenas.")
        l.append("Isso descreve o histórico desta fonte; não prova previsibilidade nem lucro. Exige confirmação "
                 "prospectiva pré-registrada, conferência com a fonte oficial e efeito financeiro relevante.")
    else:
        l.append("Nenhuma hipótese rejeita o nulo após correção. O modelo uniforme permanece.")
    return "\n".join(l) + "\n"
