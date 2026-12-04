"""Comandos das fases 2+ da CLI."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from .core.configuracoes import RAIZ


def _barra(i, n):
    if i % 200 == 0 or i == n:
        print(f"  progresso: {i}/{n} concursos", file=sys.stderr, flush=True)


def cmd_legacy(a, cfg):
    from .auditoria.manifesto import Execucao
    from .backtesting.legado import comparar, executar_legado
    from .services.importar import historico
    h = historico(cfg)
    ex = Execucao("legacy-audit", cfg, extra={"arquivo": a.archive, "dataset_sha256": h.sha256})
    novo = executar_legado(h, com_controle=not a.sem_controle)
    c = comparar(novo, a.archive)
    ex.gravar_json("comparacao.json", c)
    ex.finalizar("ok" if c["identico"] else "divergente", {k: v for k, v in c.items()
                                                          if k != "primeiras_linhas_diferentes"})
    print(json.dumps({k: c[k] for k in ("modelos_ref", "modelos_novo", "linhas_csv_ref", "linhas_novas",
                                        "linhas_diferentes", "identico")}, indent=2))
    print("diferenças JSON:", len(c["diferencas_json"]), "| agregados CSV×JSON divergentes:",
          len(c["csv_vs_json_agregados"]), "| pasta:", ex.dir)
    return 0 if c["identico"] else 1


def cmd_backtest(a, cfg):
    from .services.backtest import executar_backtest
    r = executar_backtest(cfg, a.start, a.end, progresso=_barra)
    print((Path(r["dir"]) / "report.md").read_text(encoding="utf-8"))
    print("Artefatos:", r["dir"])
    return 0


def cmd_report(a, cfg):
    base = RAIZ / "outputs"
    alvo = base / a.experiment if a.experiment else max(base.iterdir(), key=lambda p: p.name)
    for nome in ("report.md", "metrics.json"):
        p = alvo / nome
        if p.exists():
            texto = p.read_text(encoding="utf-8")
            print(texto if nome.endswith(".md") else texto[:4000])
            return 0
    print(f"experimento sem relatório: {alvo}")
    return 1


def registrar(sub) -> None:
    s = sub.add_parser("legacy-audit", help="reexecutar e comparar o estudo anterior (regressão)")
    s.add_argument("--archive", default=str(RAIZ / "reference/lotofacil_auditoria.zip"))
    s.add_argument("--sem-controle", action="store_true", help="pular as 100 réplicas aleatórias")
    s.set_defaults(func=cmd_legacy)
    s = sub.add_parser("backtest", help="walk-forward expansivo com controles")
    s.add_argument("--start", type=int, default=None)
    s.add_argument("--end", type=int, default=None)
    s.add_argument("--config", dest="config_sub", default=None)
    s.set_defaults(func=cmd_backtest)
    s = sub.add_parser("report", help="mostrar relatório de um experimento (padrão: o mais recente)")
    s.add_argument("--experiment", default=None)
    s.set_defaults(func=cmd_report)
    from . import cli_fases
    cli_fases.registrar(sub)
