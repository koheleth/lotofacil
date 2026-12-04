"""Serviço da Fase 5/6: nested walk-forward dos modelos, Champion–Challenger e registro de decisões."""

from __future__ import annotations

import json
from dataclasses import asdict

import numpy as np

from ..auditoria.manifesto import Execucao, hash_codigo
from ..auditoria.registro_experimentos import registrar
from ..backtesting.champion_challenger import Protocolo, avaliar, decisoes_df, hits_portfolio_preditivo, medias
from ..backtesting.nested_walk_forward import executar_nested
from ..core.configuracoes import Config
from ..data.repositorio import agora
from ..financeiro.regras import tabela_fixa
from ..inteligencia_artificial import features as F
from ..otimizacao.templates import templates_legado
from .backtest import salvar_tabela
from .importar import abrir_banco, historico


def protocolo_de(cfg: Config) -> Protocolo:
    v = cfg.validation
    return Protocolo(alfa=v.alpha, correcao=v.correction, efeito_minimo=v.min_effect_brier,
                     min_concursos=v.min_review_contests, revisar_a_cada=v.review_every,
                     promocao_preditiva=v.predictive_promotion)


def executar_modelos(cfg: Config, familias: list[str], inicio: int | None = None, fim: int | None = None,
                     progresso=None, cancelar=None) -> dict:
    h = historico(cfg)
    inicio = inicio or cfg.backtest.start
    fim = min(fim or cfg.backtest.end, int(h.concursos[-1]))
    prot = protocolo_de(cfg)
    ex = Execucao("modelos", cfg, extra={"dataset_sha256": h.sha256, "familias": familias, "inicio": inicio,
                                        "fim": fim, "protocolo": asdict(prot), "feature_schema": F.SCHEMA,
                                        "motor": "predictive_experimental",
                                        "registro_protocolo_em": agora(),
                                        "rotulo": "retrospectivo (histórico já explorado)"})
    ex.gravar_json("protocolo.json", asdict(prot))  # registrado ANTES da execução
    try:
        df = executar_nested(h, familias, inicio, fim, cfg.backtest.refit_every, cfg.backtest.inner_validation,
                             cfg.backtest.initial_train, True, cancelar, progresso)
        decs, estado = avaliar(df, prot)
        med = medias(df).reset_index()
        # motor B: desempenho financeiro secundário (template Híbrido, m=2), mesma regra e calendário
        fixa = tabela_fixa(cfg.rules)
        tpl = templates_legado()["Hibrido"]
        mat = h.matriz()
        fin = []
        for fam, g in df.groupby("familia"):
            rec = 0
            for _, row in g.iterrows():
                p = np.array([float(x) for x in row.marginais.split()])
                hh = hits_portfolio_preditivo(p, tpl, mat[h.indice(row.concurso)], 2)
                rec += int(fixa[hh].sum() >= 2 * cfg.rules.ticket_cents)
            fin.append({"familia": fam, "m": 2, "recuperacoes": rec, "concursos": len(g)})
        salvar_tabela(df, ex, "scores")
        salvar_tabela(decisoes_df(decs), ex, "decisoes")
        con = abrir_banco(cfg)
        with con:
            for fam in df.familia.unique():
                con.execute("INSERT OR IGNORE INTO model_version VALUES(?,?,?,?,?,?,?)",
                            (f"{fam}@{ex.id}", fam, hash_codigo(), json.dumps({"grade": fam}), F.SCHEMA,
                             estado.get(fam, "experimental"), agora()))
            con.executemany("INSERT INTO model_decision(experiment_id, decision_at_contest, champion, challenger,"
                            " metric, effect, uncertainty, correction, decision, reason, decided_at)"
                            " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                            [(ex.id, d.revisao_no_concurso, d.campeao, d.desafiante, d.metrica, d.efeito,
                              json.dumps({"ic95": d.ic95, "p_bruto": d.p_bruto, "alfa_revisao": d.alfa_revisao}),
                              f"{prot.correcao}+bonferroni-revisoes", d.decisao, d.razao, agora()) for d in decs])
        metricas = {"medias": med.to_dict(orient="records"), "estado_final": estado, "financeiro_motor_B": fin,
                    "baselines": {"brier": 0.24, "logloss": 0.6730116670092565, "logloss_conjunto": 14.99992},
                    "n_decisoes": len(decs)}
        (ex.dir / "report.md").write_text(relatorio_modelos(metricas, decs, prot, inicio, fim), encoding="utf-8")
        ex.finalizar("ok", metricas)
        registrar(con, ex, h.sha256, f"nested {inicio}-{fim}", {"estado": estado})
        return {"id": ex.id, "dir": str(ex.dir), "scores": df, "decisoes": decs, **metricas}
    except BaseException as e:
        ex.finalizar("erro", erro=repr(e))
        raise


def relatorio_modelos(m: dict, decs, prot: Protocolo, ini: int, fim: int) -> str:
    l = [f"# Modelos preditivos — walk-forward aninhado {ini}–{fim}", "",
         "> Retrospectivo sobre histórico já explorado. Marginais projetadas para soma 15; log-loss conjunto pelo "
         "modelo de tamanho fixo P(S) ∝ ∏w_i. Baselines: Brier 0,24; log-loss 0,6730; conjunto ln D ≈ 15,0000.",
         "", f"Protocolo: métrica {prot.metrica}, campeão inicial {prot.campeao_inicial}, alfa {prot.alfa} "
         f"({prot.correcao} + Bonferroni sobre revisões), efeito mínimo {prot.efeito_minimo}, revisões a cada "
         f"{prot.revisar_a_cada} após {prot.min_concursos}; promoção preditiva "
         f"{'ATIVA' if prot.promocao_preditiva else 'DESATIVADA'}.", "",
         "| família | Brier | log-loss | log-loss conjunto | n | refits | modelos escolhidos | estado final |",
         "|---|---:|---:|---:|---:|---:|---|---|"]
    for r in m["medias"]:
        l.append(f"| {r['familia']} | {r['brier']:.6f} | {r['logloss']:.6f} | {r.get('logloss_conjunto', float('nan')):.5f}"
                 f" | {r['n']} | {r['refits']} | {r['modelos_escolhidos'][:60]} | {m['estado_final'].get(r['familia'])} |")
    l += ["", "## Desempenho financeiro secundário (motor B, Híbrido m=2; NÃO é critério de promoção)", ""]
    for f in m["financeiro_motor_B"]:
        l.append(f"- {f['familia']}: {f['recuperacoes']} recuperações em {f['concursos']} concursos "
                 f"({100 * f['recuperacoes'] / f['concursos']:.2f}%; nulo exato 19,50%).")
    l += ["", "## Decisões registradas (última revisão)", "", "| desafiante | efeito (Brier) | IC95 | p bruto | "
          "p corrigido | alfa revisão | decisão | razão |", "|---|---:|---|---:|---:|---:|---|---|"]
    ult = max((d.revisao_no_concurso for d in decs), default=None)
    for d in decs:
        if d.revisao_no_concurso == ult:
            l.append(f"| {d.desafiante} | {d.efeito:.2e} | [{d.ic95[0]:.2e}; {d.ic95[1]:.2e}] | {d.p_bruto:.3g} | "
                     f"{d.p_corrigido:.3g} | {d.alfa_revisao:.2g} | {d.decisao} | {d.razao} |")
    campeoes = [k for k, v in m["estado_final"].items() if v == "champion"]
    l += ["", f"**Campeão vigente:** {', '.join(campeoes)}. Nenhum modelo é apresentado como superior sem "
          "aprovação no protocolo e confirmação prospectiva."]
    return "\n".join(l) + "\n"
