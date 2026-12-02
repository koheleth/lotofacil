"""Comandos das fases 5+ (modelos, prospectivo)."""

from __future__ import annotations

import json
import sys
from pathlib import Path


def _prog(i, n):
    print(f"  pontos de refit: {i}/{n}", file=sys.stderr, flush=True)


def cmd_models(a, cfg):
    from .services.modelos import executar_modelos
    r = executar_modelos(cfg, a.familias, a.start, a.end, _prog)
    print((Path(r["dir"]) / "report.md").read_text(encoding="utf-8"))
    print("Artefatos:", r["dir"])
    return 0


def cmd_pros_reg(a, cfg):
    from .services.prospectivo import registrar_prospectivo
    r = registrar_prospectivo(cfg, protocolo=a.protocolo)
    print(json.dumps(r, indent=2, ensure_ascii=False))
    print("SIMULAÇÃO: nenhum bilhete foi comprado ou enviado.")
    return 0


def cmd_pros_eval(a, cfg):
    from .services.prospectivo import avaliar_prospectivo
    print(json.dumps(avaliar_prospectivo(cfg, a.contest), indent=2, ensure_ascii=False))
    return 0


def cmd_pros_status(a, cfg):
    from .services.prospectivo import analisar_protocolo
    print(json.dumps(analisar_protocolo(cfg, a.protocolo), indent=2, ensure_ascii=False))
    return 0


def cmd_import_payouts(a, cfg):
    from .services.popularidade import importar
    print(json.dumps(importar(cfg, a.file), indent=2, ensure_ascii=False))
    return 0


def cmd_popularity(a, cfg):
    from .services.popularidade import avaliar_jogos
    jogos = [[int(x) for x in j.replace(",", " ").split()] for j in a.jogo]
    print(json.dumps(avaliar_jogos(cfg, jogos), indent=2, ensure_ascii=False))
    return 0


def registrar(sub) -> None:
    s = sub.add_parser("models", help="walk-forward aninhado dos modelos + Champion–Challenger")
    s.add_argument("--familias", nargs="+", default=["uniforme", "freq_janela", "ewma", "bayes", "logistica"])
    s.add_argument("--start", type=int, default=None)
    s.add_argument("--end", type=int, default=None)
    s.add_argument("--config", dest="config_sub", default=None)
    s.set_defaults(func=cmd_models)
    s = sub.add_parser("prospective-register", help="registrar previsão SIMULADA imutável do próximo concurso")
    s.add_argument("--config", dest="config_sub", default=None)
    s.add_argument("--protocolo", default=None, help="ID do protocolo (padrão: todos da configuração)")
    s.set_defaults(func=cmd_pros_reg)
    s = sub.add_parser("prospective-evaluate", help="avaliar previsões registradas após importar o resultado")
    s.add_argument("--contest", type=int, required=True)
    s.set_defaults(func=cmd_pros_eval)
    s = sub.add_parser("prospective-status", help="análise do protocolo nos checkpoints pré-registrados")
    s.add_argument("--protocolo", required=True)
    s.add_argument("--config", dest="config_sub", default=None)
    s.set_defaults(func=cmd_pros_status)
    s = sub.add_parser("import-payouts", help="importar rateios e nº de ganhadores (CSV manual)")
    s.add_argument("--file", required=True)
    s.set_defaults(func=cmd_import_payouts)
    s = sub.add_parser("popularity", help="índice de popularidade e efeito estimado no rateio de 14/15")
    s.add_argument("--jogo", action="append", required=True, help='15 dezenas, ex.: "1 2 3 ... 15" (repita)')
    s.set_defaults(func=cmd_popularity)
