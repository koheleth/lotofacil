"""Comandos das fases 3+ (estatística, otimização, modelos, prospectivo)."""

from __future__ import annotations

import sys
from pathlib import Path


def _prog(i, n):
    if i % 25 == 0 or i == n:
        print(f"  simulações: {i}/{n}", file=sys.stderr, flush=True)


def cmd_stats(a, cfg):
    from .services.estatistica import executar_estatistica
    r = executar_estatistica(cfg, a.reps, a.start, a.end, _prog)
    print((Path(r["dir"]) / "report.md").read_text(encoding="utf-8"))
    print("Artefatos:", r["dir"])
    return 0


def registrar(sub) -> None:
    s = sub.add_parser("stats", help="pesquisa estatística M01–M24/M29 com nulo simulado e correções")
    s.add_argument("--reps", type=int, default=None, help="nº de históricos nulos simulados")
    s.add_argument("--start", type=int, default=None)
    s.add_argument("--end", type=int, default=None)
    s.add_argument("--config", dest="config_sub", default=None)
    s.set_defaults(func=cmd_stats)
    from . import cli_fases2
    cli_fases2.registrar(sub)
