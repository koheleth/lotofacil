"""Comandos das fases 4+."""

from __future__ import annotations

import json
from pathlib import Path


def cmd_optimize(a, cfg):
    from .services.otimizar import executar_otimizacao
    r = executar_otimizacao(cfg, a.tickets)
    print((Path(r["dir"]) / "report.md").read_text(encoding="utf-8"))
    print("Artefatos:", r["dir"])
    return 0


def cmd_benchmark(a, cfg):
    from .services.benchmark import executar_benchmark
    r = executar_benchmark(cfg, a.m, a.mc)
    print(json.dumps({k: v for k, v in r.items() if k not in ("versoes",)}, indent=2, ensure_ascii=False,
                     default=str))
    return 0


def registrar(sub) -> None:
    s = sub.add_parser("optimize", help="otimização combinatória multiobjetivo (motor uniforme)")
    s.add_argument("--tickets", type=int, nargs="+", default=None)
    s.add_argument("--config", dest="config_sub", default=None)
    s.set_defaults(func=cmd_optimize)
    s = sub.add_parser("benchmark", help="tempo/memória reais da avaliação exata e MC")
    s.add_argument("--m", type=int, default=10)
    s.add_argument("--mc", type=int, default=200000)
    s.set_defaults(func=cmd_benchmark)
    from . import cli_fases3
    cli_fases3.registrar(sub)
