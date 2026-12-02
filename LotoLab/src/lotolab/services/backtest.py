"""Serviço de backtest: walk-forward + controles + resumo + artefatos (Fase 2)."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pandas as pd

from ..auditoria.manifesto import Execucao
from ..auditoria.registro_experimentos import registrar
from ..auditoria.relatorios import relatorio_backtest
from ..backtesting.controle_aleatorio import controle_aleatorio, controle_permutacao
from ..backtesting.politicas import PoliticaTemplate, politicas_padrao
from ..backtesting.walk_forward import ResultadoBacktest, executar_walk_forward
from ..core.avaliacao import exact_evaluate
from ..core.configuracoes import Config
from ..data.repositorio import Historico
from ..estatistica.testes import binomial_bilateral, corrigir
from ..financeiro.risco import drawdown_maximo, maior_sequencia, wilson
from ..otimizacao.templates import aplicar_ranking, templates_legado
from .importar import abrir_banco, historico


def _p0_template(estrutura: str, m: int, cfg: Config, cache: dict) -> float:
    """P(recuperação fixa) exata sob uniformidade; invariante à permutação dos nomes das dezenas."""
    chave = (estrutura, m)
    if chave not in cache:
        t = aplicar_ranking(templates_legado()[estrutura][:m], np.arange(25))
        cache[chave] = exact_evaluate(t.tolist(), cfg.rules).metricas_fixas["p_recuperacao"]
    return cache[chave]


def periodos(inicio: int, fim: int) -> list[tuple[int, int]]:
    cortes = list(range(inicio, fim + 1, 1000)) + [fim + 1]
    return [(a, b - 1) for a, b in zip(cortes, cortes[1:], strict=False)]


def resumir(res: ResultadoBacktest, cfg: Config, politicas, controle: dict | None,
            permutacao: dict | None = None) -> pd.DataFrame:
    av = res.avaliacoes
    motores = {p.nome: p for p in politicas}
    cache: dict = {}
    linhas = []
    for (nome, m), g in av.groupby(["politica", "jogos"], sort=False):
        g = g.sort_values("concurso")
        c = int(g["custo_cents"].iloc[0])
        r = g["receita_fixa_cents"].to_numpy()
        n = len(g)
        nprem = g[["p11", "p12", "p13", "p14", "p15"]].sum(axis=1).to_numpy()
        rec = int((r >= c).sum())
        pol = motores[nome]
        p0 = _p0_template(pol.estrutura, m, cfg, cache) if isinstance(pol, PoliticaTemplate) else None
        lo, hi = wilson(rec, n)
        linha = {
            "politica": nome, "motor": pol.motor, "jogos": m, "concursos": n,
            "p11": int(g.p11.sum()), "p12": int(g.p12.sum()), "p13": int(g.p13.sum()),
            "p14": int(g.p14.sum()), "p15": int(g.p15.sum()),
            "premiados": int((nprem > 0).sum()), "multiplos": int((nprem > 1).sum()),
            "recuperados": rec, "taxa_recuperacao": rec / n, "ic95_recuperacao": f"[{lo:.4f}; {hi:.4f}]",
            "lucro": int((r > c).sum()), "perda_integral": int((r == 0).sum()),
            "receita_fixa_cents": int(r.sum()), "custo_cents": c * n, "saldo_fixo_cents": int(r.sum()) - c * n,
            "retorno_fixo": r.sum() / (c * n), "drawdown_max_cents": drawdown_maximo(r - c),
            "maior_seq_sem_recuperar": maior_sequencia(r < c),
            "rateio_desconhecido_em": int((g.p14 + g.p15 > 0).sum()),
            "recuperados_por_periodo": [int(((g.concurso >= a) & (g.concurso <= b) & (g.receita_fixa_cents >= c)).sum())
                                        for a, b in periodos(res.inicio, res.fim)],
            "p0_exato": p0,
            "p_binomial": binomial_bilateral(rec, n, p0) if p0 is not None else None,
            "efeito_vs_p0": (rec / n - p0) if p0 is not None else None,
        }
        # controle adequado: permutação do MESMO template (estruturas) ou aleatório distinto (política aleatória)
        ctl = None
        if isinstance(pol, PoliticaTemplate) and permutacao and pol.estrutura in permutacao:
            ctl, tipo = permutacao[pol.estrutura].get(m, {}).get("recuperados"), "permutacao"
        elif controle and m in controle:
            ctl, tipo = controle[m]["recuperados"], "aleatorio"
        if ctl is not None:
            linha["controle"] = tipo
            linha["controle_media_recuperados"] = float(ctl.mean())
            linha["percentil_no_controle"] = float((ctl < rec).mean() + 0.5 * (ctl == rec).mean())
        linhas.append(linha)
    df = pd.DataFrame(linhas)
    hip = df["p_binomial"].notna() & (df["motor"] == "historico_hipotese")
    df["p_corrigido"] = None
    if hip.any():
        df.loc[hip, "p_corrigido"] = corrigir(df.loc[hip, "p_binomial"].astype(float), cfg.validation.correction)
    df["significativo_corrigido"] = df["p_corrigido"].apply(
        lambda x: None if x is None or pd.isna(x) else bool(x < cfg.validation.alpha))
    return df


def salvar_tabela(df: pd.DataFrame, ex: Execucao, nome: str) -> list[str]:
    """CSV compatível com Excel pt-BR (';' e UTF-8 com BOM) + Parquet quando pyarrow existe."""
    arquivos = []
    df.to_csv(ex.dir / f"{nome}.csv", sep=";", index=False, encoding="utf-8-sig")
    arquivos.append(f"{nome}.csv")
    try:
        df.to_parquet(ex.dir / f"{nome}.parquet", index=False)
        arquivos.append(f"{nome}.parquet")
    except Exception as e:  # pyarrow ausente: CSV basta
        ex.evento("parquet_indisponivel", erro=str(e))
    return arquivos


def executar_backtest(cfg: Config, inicio: int | None = None, fim: int | None = None,
                      hist: Historico | None = None, politicas=None, saida=None,
                      cancelar: Callable[[], bool] | None = None,
                      progresso: Callable[[int, int], None] | None = None) -> dict:
    hist = hist or historico(cfg)
    inicio = inicio or cfg.backtest.start
    fim = min(fim or cfg.backtest.end, int(hist.concursos[-1]))
    politicas = politicas or politicas_padrao()
    tamanhos = [m for m in cfg.backtest.sizes if m > 0]
    ex = Execucao("backtest", cfg, saida, {"dataset_sha256": hist.sha256, "dataset_id": hist.dataset_id,
                                          "inicio": inicio, "fim": fim, "janela": "expansiva",
                                          "politicas": [p.nome for p in politicas], "tamanhos": tamanhos,
                                          "rateio": "desconhecido — somente faixas fixas 11–13 contabilizadas"})
    try:
        def prog(i, n):
            if i % 250 == 0 or i == n:
                ex.evento("progresso", concluidos=i, total=n)
            if progresso:
                progresso(i, n)

        res = executar_walk_forward(hist, politicas, inicio, fim, tamanhos, cfg.rules, cfg.seed, cancelar, prog)
        idx = (hist.concursos >= inicio) & (hist.concursos <= fim)
        controle = controle_aleatorio(hist.masks[idx], tamanhos, cfg.rules, cfg.backtest.random_replicates, cfg.seed)
        mat_alvos = hist.matriz()[idx]
        estruturas = sorted({p.estrutura for p in politicas if isinstance(p, PoliticaTemplate)})
        permut = {e: controle_permutacao(mat_alvos, templates_legado()[e], tamanhos, cfg.rules,
                                         cfg.backtest.random_replicates, cfg.seed, e) for e in estruturas}
        resumo = resumir(res, cfg, politicas, controle, permut)
        salvar_tabela(res.previsoes, ex, "predictions")
        salvar_tabela(res.avaliacoes, ex, "evaluations")
        salvar_tabela(resumo, ex, "summary")
        ctl = {str(m): {k: {"media": float(v.mean()), "p05": float(np.percentile(v, 5)),
                            "p95": float(np.percentile(v, 95))} for k, v in d.items()} for m, d in controle.items()}
        metricas = {"inicio": inicio, "fim": fim, "avaliacoes": len(res.avaliacoes),
                    "concursos": int(idx.sum()), "controle_aleatorio": ctl,
                    "replicas_controle": cfg.backtest.random_replicates,
                    "resumo": resumo.to_dict(orient="records")}
        ex.gravar_json("controle_aleatorio.json", ctl)
        ex.gravar_json("controle_permutacao.json", {e: {str(m): {k: {"media": float(v.mean()),
                       "p05": float(np.percentile(v, 5)), "p95": float(np.percentile(v, 95))}
                       for k, v in d.items()} for m, d in pm.items()} for e, pm in permut.items()})
        (ex.dir / "report.md").write_text(relatorio_backtest(metricas, cfg), encoding="utf-8")
        ex.finalizar("ok", metricas)
        registrar(abrir_banco(cfg), ex, hist.sha256, f"walk-forward {inicio}-{fim}",
                  {"avaliacoes": len(res.avaliacoes)})
        return {"id": ex.id, "dir": str(ex.dir), "metricas": metricas, "resultado": res, "resumo": resumo}
    except BaseException as e:
        ex.finalizar("cancelado" if isinstance(e, InterruptedError) else "erro", erro=repr(e))
        raise
