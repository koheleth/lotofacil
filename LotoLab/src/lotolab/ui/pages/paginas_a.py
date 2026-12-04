"""Páginas 1–4: Visão geral, Base de sorteios, Laboratório estatístico, Cobertura combinatória."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from ...core import probabilidades as P
from ...core.combinacoes import D
from ...core.configuracoes import RAIZ
from ..comum import cabecalho, cfg_atual, experimentos, historico_ou_none, iniciar_job, ler_json, painel_job, pct, reais


def visao_geral():
    cabecalho("LotoLab — visão geral")
    cfg = cfg_atual()
    h = historico_ou_none()
    e1 = float(P.esperanca_fixa_centavos_por_jogo(cfg.rules.fixed_prizes_cents))
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Combinações possíveis (D)", f"{D:,}".replace(",", "."))
    c2.metric("Último concurso na base", int(h.concursos[-1]) if h is not None else "—")
    c3.metric("E[receita fixa] por jogo", reais(e1), help="Exato sob uniformidade; 14/15 sem rateio conhecido")
    c4.metric("Retorno fixo esperado", pct(e1 / cfg.rules.ticket_cents, 2), help="Perda esperada ≈ 74%")
    st.subheader("Comparação com o nulo e com não apostar")
    linhas = [{"cenário": "Não apostar", "custo": reais(0), "E[receita fixa]": reais(0), "E[saldo]": reais(0),
               "P(15)": "0"}]
    for m in cfg.portfolio.sizes:
        if m > 0:
            linhas.append({"cenário": f"{m} jogo(s) distintos (qualquer estrutura)", "custo": reais(m * cfg.rules.ticket_cents),
                           "E[receita fixa]": reais(m * e1), "E[saldo]": reais(m * e1 - m * cfg.rules.ticket_cents),
                           "P(15)": f"{m}/{D} = {pct(m / D, 6)}"})
    st.dataframe(pd.DataFrame(linhas), hide_index=True, use_container_width=True)
    st.caption("Valores de orçamento são referências de simulação, não sugestão de gasto.")
    st.subheader("Experimentos recentes")
    exps = experimentos()
    if exps:
        st.dataframe(pd.DataFrame(exps)[["id", "kind", "status", "started_at", "finished_at"]], hide_index=True,
                     use_container_width=True)
    else:
        st.write("Nenhum experimento registrado ainda.")
    est = next((e for e in experimentos("estatistica") if e["status"] == "ok"), None)
    if est:
        m = ler_json(Path(est["artifact_dir"]) / "metrics.json") or {}
        hip = m.get("hipoteses", [])
        st.subheader("Status das hipóteses estatísticas (última pesquisa)")
        st.dataframe(pd.DataFrame(hip)[["id", "descricao", "p_simulado", "p_holm", "rejeita_nulo_holm"]],
                     hide_index=True, use_container_width=True)
        st.caption("Retrospectivo e exploratório: rejeições não comprovam previsibilidade nem lucro.")


def base_sorteios():
    cabecalho("Base de sorteios")
    from ...services.importar import importar, listar_versoes
    cfg = cfg_atual()
    st.subheader("Importar arquivo (XLSX/CSV)")
    up = st.file_uploader("Arquivo da base (o original nunca é alterado; cada importação cria nova versão)",
                          type=["xlsx", "csv"])
    col1, col2 = st.columns(2)
    if col1.button("Importar arquivo padrão da configuração"):
        try:
            st.session_state["ult_import"] = importar(cfg)
        except Exception as e:
            st.error(f"Falha: {e}")
    if up is not None and col2.button("Importar arquivo enviado"):
        dados = up.getvalue()
        if len(dados) > 50 * 2**20:
            st.error("Arquivo maior que 50 MB recusado.")
        else:
            destino = RAIZ / "data/raw/uploads" / f"{hashlib.sha256(dados).hexdigest()[:16]}{Path(up.name).suffix}"
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(dados)
            try:
                st.session_state["ult_import"] = importar(cfg, destino)
            except Exception as e:
                st.error(f"Arquivo inválido: {e}")
    r = st.session_state.get("ult_import")
    if r:
        st.write(f"Status de qualidade: **{r['status']}** · versão {r['dataset_id']} "
                 f"({'nova' if r['nova_versao'] else 'já existente — importação idempotente'})")
        st.json({k: v for k, v in r.items() if k != "frequencias"}, expanded=False)
        st.download_button("Baixar relatório de integridade (JSON)", json.dumps(r, ensure_ascii=False, indent=2,
                                                                              default=str), "integridade.json")
    st.subheader("Versões da base")
    try:
        st.dataframe(pd.DataFrame(listar_versoes(cfg)), hide_index=True, use_container_width=True)
    except Exception:
        st.write("—")
    h = historico_ou_none()
    if h is None:
        return
    st.subheader("Consulta por concurso")
    a, b = st.slider("Intervalo de concursos", int(h.concursos[0]), int(h.concursos[-1]),
                     (int(h.concursos[-1]) - 20, int(h.concursos[-1])))
    sel = (h.concursos >= a) & (h.concursos <= b)
    df = pd.DataFrame({"concurso": h.concursos[sel], "data": [h.datas[i] for i in np.flatnonzero(sel)],
                       "ordem de extração (declarada pela fonte)": [" ".join(f"{x:02d}" for x in r) for r in h.bolas[sel]],
                       "conjunto ordenado": [" ".join(f"{x:02d}" for x in sorted(r)) for r in h.bolas[sel]]})
    st.dataframe(df.iloc[::-1], hide_index=True, use_container_width=True)
    st.download_button("Exportar seleção (CSV ; UTF-8)", df.to_csv(sep=";", index=False).encode("utf-8-sig"),
                       "concursos.csv")


def laboratorio():
    cabecalho("Laboratório estatístico")
    h = historico_ou_none()
    if h is None:
        return
    from ...estatistica import ciclos, correlacoes, frequencias
    cfg = cfg_atual()
    a, b = st.slider("Período analisado", int(h.concursos[0]), int(h.concursos[-1]),
                     (int(h.concursos[0]), int(h.concursos[-1])))
    sel = (h.concursos >= a) & (h.concursos <= b)
    mat = h.matriz()[sel]
    n = len(mat)
    z = frequencias.zscores(mat).reshape(5, 5)
    st.subheader(f"Mapa 5×5 de Z por dezena (n = {n}; baseline 0,6)")
    fig = px.imshow(z, color_continuous_scale="RdBu_r", zmin=-4, zmax=4,
                    x=[f"col {i}" for i in range(1, 6)], y=[f"linha {i}" for i in range(1, 6)])
    rotulos = np.array([f"<b>{d:02d}</b><br>{v:+.2f}" for d, v in zip(range(1, 26), z.ravel(), strict=True)])
    fig.update_traces(text=rotulos.reshape(5, 5), texttemplate="%{text}", customdata=np.arange(1, 26).reshape(5, 5),
                      hovertemplate="dezena %{customdata:02d}<br>Z=%{z:.2f}<extra></extra>")
    st.plotly_chart(fig, use_container_width=True)
    st.caption(f"Faixa individual de 95% (|Z|<1,96) não é simultânea para 25 dezenas. χ² de uniformidade "
               f"(24 g.l., seção 6.2) = {frequencias.chi2_uniformidade(mat):.2f}.")
    st.subheader("Convergência da frequência relativa (M01)")
    dez = st.multiselect("Dezenas", list(range(1, 26)), default=[8, 16, 20, 25])
    conv = frequencias.convergencia(mat)
    if dez:
        dfc = pd.DataFrame(conv[:, [d - 1 for d in dez]], columns=[f"{d:02d}" for d in dez])
        dfc["concurso"] = h.concursos[sel]
        st.plotly_chart(px.line(dfc, x="concurso", y=[f"{d:02d}" for d in dez]).add_hline(y=0.6, line_dash="dot"),
                        use_container_width=True)
    st.subheader("Atrasos — hazard empírico (M12)")
    st.dataframe(pd.DataFrame(ciclos.atrasos(mat)["tabela"]), hide_index=True, use_container_width=True)
    st.subheader("Pares com maior desvio do baseline 0,35 (M13)")
    st.dataframe(pd.DataFrame(correlacoes.tabela_pares(mat)), hide_index=True, use_container_width=True)
    st.caption("Com 300 pares, ~14 desvios |Z| ≥ 2 são esperados por acaso.")
    st.subheader("Pesquisa completa com nulo simulado e correção de Holm")
    from ...services.estatistica import executar_estatistica
    reps = st.number_input("Históricos nulos simulados", 20, 2000, cfg.validation.null_simulations, step=20)
    if st.button("Executar pesquisa"):
        iniciar_job("estatistica", executar_estatistica, cfg=cfg, reps=int(reps), inicio=a, fim=b)
    painel_job("estatistica")
    est = next((e for e in experimentos("estatistica") if e["status"] == "ok"), None)
    if est:
        st.markdown((Path(est["artifact_dir"]) / "report.md").read_text(encoding="utf-8"))


def cobertura():
    cabecalho("Cobertura combinatória (motor uniforme)")
    from ...core.avaliacao import coverage_14plus, exact_evaluate
    from ...core.bitmask import encode, fmt
    from ...otimizacao.cobertura import balanceamento, matriz_intersecoes
    from ...otimizacao.templates import estruturas_neutras
    cfg = cfg_atual()
    st.caption("Combinações aqui NÃO são prognóstico: sob uniformidade todas têm a mesma chance de 15 pontos.")
    m = st.slider("Número de jogos (m)", 1, 20, 2)
    st.write(f"Custo simulado: **{reais(m * cfg.rules.ticket_cents)}** · orçamento máximo configurado: "
             f"{reais(cfg.portfolio.max_budget_cents)}")
    if m * cfg.rules.ticket_cents > cfg.portfolio.max_budget_cents:
        st.warning("Acima do orçamento máximo configurado (apenas simulação; nada é aumentado automaticamente).")
    estr = estruturas_neutras(m, cfg.seed)
    modo = st.radio("Portfólio", ["Estrutura neutra", "Digitar jogos"], horizontal=True)
    jogos: list[int] = []
    if modo == "Estrutura neutra":
        nome = st.selectbox("Estrutura", list(estr))
        jogos = estr[nome].tolist()
    else:
        txt = st.text_area("Um jogo por linha (15 dezenas separadas por espaço)", height=150)
        try:
            jogos = [encode(int(x) for x in linha.split()) for linha in txt.strip().splitlines() if linha.strip()]
            if len(set(jogos)) != len(jogos):
                st.error("Jogos repetidos não são permitidos.")
                jogos = []
        except Exception as e:
            st.error(f"Jogo inválido: {e}")
            jogos = []
    if not jogos:
        return
    st.code("\n".join(fmt(j) for j in jogos))
    c = coverage_14plus(jogos)
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Resultados com 14+", c.resultados_14mais, help="|∪B1| exato por vizinhança")
    k2.metric("P(14+)", pct(c.p_14mais, 6))
    k3.metric("P(15) = m/D", pct(c.p_15, 6))
    k4.metric("Eficiência |∪B1|/151m", f"{c.eficiencia:.3f}")
    st.write(f"Melhor faixa = 14: {c.melhor_faixa_14} resultados · existe jogo com exatamente 14: {c.existe_14} · "
             f"sobreposição: {c.sobreposicao}")
    st.subheader("Matriz de interseções (dezenas em comum)")
    st.plotly_chart(px.imshow(matriz_intersecoes(jogos), text_auto=True, color_continuous_scale="Blues"),
                    use_container_width=True)
    from ...financeiro.rateio import indice_heuristico
    h = historico_ou_none()
    ant = int(h.masks[-1]) if h is not None else None
    st.write("Índice HEURÍSTICO de popularidade por jogo (0 = típico; maior = padrão mais jogado → divide mais o "
             "rateio de 14/15; não calibrado sem dados de ganhadores):",
             [round(indice_heuristico(j, ant), 1) for j in jogos])
    bal = balanceamento(jogos)
    st.write(f"Frequência individual r_i (ideal 0,6m = {bal['ideal']:.1f}): {bal['r']}")
    if st.button("Avaliação EXATA sobre as 3.268.760 combinações"):
        with st.spinner("Enumerando o universo…"):
            rep = exact_evaluate(jogos, cfg.rules)
        mf = rep.metricas_fixas
        st.dataframe(pd.DataFrame([{
            "P(algum prêmio 11+)": pct(rep.p_algum_premio), "P(recuperar custo, fixo)": pct(mf["p_recuperacao"]),
            "P(≥50%)": pct(mf["p_recupera_50"]), "P(lucro)": pct(mf["p_lucro"]),
            "P(receita zero)": pct(mf["p_perda_integral"]), "E[receita fixa]": reais(mf["receita_esperada_cents"]),
            "E[saldo]": reais(mf["saldo_esperado_cents"]), "CVaR95 perda": reais(mf["cvar95_perda_cents"]),
            "E[nº de prêmios]": f"{rep.e_numero_premios:.4f}"}]).T.rename(columns={0: "valor (exato)"}),
            use_container_width=True)
        st.bar_chart(pd.Series({int(k): v / D for k, v in rep.melhor_faixa.items()}, name="P(melhor pontuação)"))
