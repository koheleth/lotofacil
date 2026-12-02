"""Páginas 5–10: Backtesting, Otimização, Modelos, Financeiro e risco, Auditoria, Configurações."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
import yaml

from ...core.configuracoes import RAIZ, Config
from ...estatistica.catalogo import CATALOGO, ML
from ...financeiro.risco import drawdown_maximo
from ..comum import cabecalho, cfg_atual, experimentos, historico_ou_none, iniciar_job, ler_json, painel_job, reais


def _escolher_exp(tipo: str, rotulo: str):
    exps = [e for e in experimentos(tipo) if e["status"] == "ok"]
    if not exps:
        st.write(f"Nenhum experimento '{tipo}' concluído.")
        return None
    e = st.selectbox(rotulo, exps, format_func=lambda x: x["id"])
    return Path(e["artifact_dir"])


def _ler_tabela(d: Path, nome: str) -> pd.DataFrame | None:
    for ext in ("parquet", "csv"):
        p = d / f"{nome}.{ext}"
        if p.exists():
            return pd.read_parquet(p) if ext == "parquet" else pd.read_csv(p, sep=";", encoding="utf-8-sig")
    return None


def backtesting():
    cabecalho("Backtesting walk-forward")
    h = historico_ou_none()
    if h is None:
        return
    from ...services.backtest import executar_backtest
    cfg = cfg_atual()
    c1, c2, c3 = st.columns(3)
    ini = c1.number_input("Início", 2, int(h.concursos[-1]), cfg.backtest.start)
    fim = c2.number_input("Fim", 2, int(h.concursos[-1]), min(cfg.backtest.end, int(h.concursos[-1])))
    perfil = c3.selectbox("Perfil", ["quick", "default", "full"])
    st.caption("Janela expansiva; previsões geradas só com concursos < alvo. Controle aleatório e de permutação "
               "com as réplicas do perfil.")
    if st.button("Executar backtest"):
        from ...core.configuracoes import carregar_config
        iniciar_job("backtest", executar_backtest, cfg=carregar_config(RAIZ / f"configs/{perfil}.yaml"),
                    inicio=int(ini), fim=int(fim))
    painel_job("backtest")
    d = _escolher_exp("backtest", "Resultado")
    if d is None:
        return
    st.markdown((d / "report.md").read_text(encoding="utf-8"))
    st.subheader("Auditoria por concurso")
    av, pr = _ler_tabela(d, "evaluations"), _ler_tabela(d, "predictions")
    alvo = st.number_input("Concurso", int(av.concurso.min()), int(av.concurso.max()), int(av.concurso.min()))
    pol = st.selectbox("Política", sorted(av.politica.unique()))
    linha = pr[(pr.concurso == alvo) & (pr.politica == pol)]
    from ...core.bitmask import fmt
    for _, r in linha.iterrows():
        st.write(f"m={r.jogos} · treino até {r.train_end} · hash {r.portfolio_hash}")
        st.code("\n".join(fmt(int(x)) for x in str(r.mascaras).split()))
    st.write("Resultado real:", fmt(h.resultado(int(alvo))))
    st.dataframe(av[(av.concurso == alvo) & (av.politica == pol)], hide_index=True, use_container_width=True)
    st.download_button("Baixar avaliações (CSV)", (d / "evaluations.csv").read_bytes(), "evaluations.csv")


def otimizacao():
    cabecalho("Otimização multiobjetivo")
    from ...services.otimizar import executar_otimizacao
    cfg = cfg_atual()
    tam = st.multiselect("Tamanhos m", [1, 2, 3, 4, 5, 6, 8, 10], default=cfg.optimizer.sizes)
    perfil = st.selectbox("Perfil", ["quick", "default", "full"])
    st.caption("Busca por Monte Carlo com números aleatórios comuns; finalistas reavaliados EXATAMENTE. "
               "CP-SAT informa se o ótimo é global (limite 151m), do pool restrito ou heurístico.")
    if st.button("Executar otimização"):
        from ...core.configuracoes import carregar_config
        iniciar_job("otimizacao", executar_otimizacao, cfg=carregar_config(RAIZ / f"configs/{perfil}.yaml"),
                    tamanhos=tam)
    painel_job("otimizacao")
    d = _escolher_exp("otimizacao", "Resultado")
    if d is None:
        return
    df = pd.read_csv(d / "pareto.csv", sep=";", encoding="utf-8-sig")
    m = st.selectbox("m", sorted(df.m.unique()))
    sub = df[df.m == m]
    fig = px.scatter(sub, x="p_perda_integral", y="p_recuperacao", color="pareto_exato", symbol="origem",
                     size="cobertura14mais", hover_data=["origem", "jogos", "eficiencia"],
                     labels={"p_perda_integral": "P(receita fixa = 0) ↓", "p_recuperacao": "P(recuperar custo) ↑"})
    st.plotly_chart(fig, use_container_width=True)
    st.markdown((d / "report.md").read_text(encoding="utf-8"))


def modelos():
    cabecalho("Modelos e Champion–Challenger")
    st.subheader("Catálogo M01–M30")
    st.dataframe(pd.DataFrame(CATALOGO, columns=["ID", "método", "módulo", "status", "nota"]), hide_index=True,
                 use_container_width=True)
    st.subheader("Modelos de aprendizado")
    st.dataframe(pd.DataFrame(ML, columns=["família", "status", "nota"]), hide_index=True, use_container_width=True)
    from ...services.modelos import executar_modelos
    cfg = cfg_atual()
    fams = st.multiselect("Famílias", ["uniforme", "freq_janela", "ewma", "bayes", "logistica", "gbm"],
                          default=["uniforme", "freq_janela", "ewma", "bayes", "logistica"])
    c1, c2 = st.columns(2)
    ini = c1.number_input("Início", 700, 3843, 1001)
    fim = c2.number_input("Fim", 700, 3843, 1600)
    if st.button("Executar walk-forward aninhado"):
        if "uniforme" not in fams:
            st.error("O campeão inicial 'uniforme' precisa estar incluído.")
        else:
            iniciar_job("modelos", executar_modelos, cfg=cfg, familias=fams, inicio=int(ini), fim=int(fim))
    painel_job("modelos")
    d = _escolher_exp("modelos", "Resultado")
    if d is not None:
        st.markdown((d / "report.md").read_text(encoding="utf-8"))
        dec = _ler_tabela(d, "decisoes")
        if dec is not None:
            st.subheader("Histórico de decisões")
            st.dataframe(dec, hide_index=True, use_container_width=True)


def financeiro():
    cabecalho("Financeiro e risco")
    st.warning("Rateios de 14 e 15 pontos não foram fornecidos: saldos abaixo são **parciais (faixas 11–13)**.")
    d = _escolher_exp("backtest", "Backtest")
    if d is None:
        return
    av = _ler_tabela(d, "evaluations")
    m = st.selectbox("m", sorted(av.jogos.unique()))
    pols = st.multiselect("Políticas", sorted(av.politica.unique()),
                          default=["Aleatorio/Uniforme", "Hibrido/Neutro", "Hibrido/Quentes50"])
    curvas, linhas = [], []
    for p in pols:
        g = av[(av.politica == p) & (av.jogos == m)].sort_values("concurso")
        saldo = (g.receita_fixa_cents - g.custo_cents).to_numpy()
        curvas.append(pd.DataFrame({"concurso": g.concurso, "saldo_acumulado_R$": np.cumsum(saldo) / 100,
                                    "política": p}))
        linhas.append({"política": p, "custo": reais(g.custo_cents.sum()), "receita fixa": reais(g.receita_fixa_cents.sum()),
                       "saldo parcial": reais(saldo.sum()), "drawdown máx.": reais(drawdown_maximo(saldo)),
                       "11": int(g.p11.sum()), "12": int(g.p12.sum()), "13": int(g.p13.sum()),
                       "14 (rateio ?)": int(g.p14.sum()), "15 (rateio ?)": int(g.p15.sum())})
    linhas.append({"política": "Não apostar", "custo": reais(0), "receita fixa": reais(0), "saldo parcial": reais(0),
                   "drawdown máx.": reais(0)})
    if curvas:
        fig = px.line(pd.concat(curvas), x="concurso", y="saldo_acumulado_R$", color="política")
        fig.add_hline(y=0, line_dash="dot", annotation_text="não apostar")
        st.plotly_chart(fig, use_container_width=True)
    st.dataframe(pd.DataFrame(linhas), hide_index=True, use_container_width=True)


def auditoria():
    cabecalho("Auditoria e exportação")
    exps = experimentos()
    if not exps:
        st.write("Nenhum experimento.")
        return
    e = st.selectbox("Experimento", exps, format_func=lambda x: f"{x['id']} ({x['status']})")
    d = Path(e["artifact_dir"])
    man = ler_json(d / "manifest.json") or {}
    st.json(man, expanded=False)
    for f in sorted(d.iterdir()):
        if f.is_file():
            st.download_button(f"{f.name} ({f.stat().st_size / 1024:.0f} KB) · sha256 "
                               f"{man.get('arquivos', {}).get(f.name, '—')[:12]}", f.read_bytes(), f.name, key=str(f))
    log = d / "run.log"
    if log.exists():
        st.subheader("Log estruturado")
        st.code(log.read_text(encoding="utf-8")[-5000:])


def configuracoes():
    cabecalho("Configurações")
    perfis = sorted((RAIZ / "configs").glob("*.yaml"))
    atual = st.selectbox("Perfil em uso", perfis, format_func=lambda p: p.name,
                         index=[p.name for p in perfis].index("default.yaml") if any(p.name == "default.yaml" for p in perfis) else 0)
    st.session_state["config_path"] = str(atual)
    texto = st.text_area("YAML (salvar cria NOVO arquivo versionado; o original não é alterado)",
                         atual.read_text(encoding="utf-8"), height=400)
    if st.button("Validar e salvar como novo perfil"):
        try:
            cfg = Config.model_validate(yaml.safe_load(texto))
            if cfg.source.official_sync_enabled:
                st.warning("Sincronização oficial ainda não implementada; permanece desligada.")
            novo = RAIZ / "configs" / f"usuario_{cfg.hash()[:8]}.yaml"
            novo.write_text(texto, encoding="utf-8")
            st.success(f"Salvo em {novo.name} (hash {cfg.hash()[:12]}). Execuções futuras com ele geram novos experimentos.")
        except Exception as e:
            st.error(f"Configuração inválida: {e}")
    st.caption("real_betting_enabled é fixado em false pelo schema; módulos de rede desligados por padrão.")
    st.json(json.loads(cfg_atual().model_dump_json()), expanded=False)
