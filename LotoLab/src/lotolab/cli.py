"""CLI do LotoLab. Toda execução é simulação de pesquisa — nenhuma aposta real é feita."""

from __future__ import annotations

import argparse
import json
import sys

from .core.configuracoes import carregar_config
from .financeiro.regras import centavos_para_reais

AVISO = "LotoLab — pesquisa e simulação. Nenhuma aposta é realizada; resultados passados não garantem retorno."


def _pct(x, casas=4):
    return "N/A" if x is None else f"{100 * x:.{casas}f}%"


def cmd_import(a, cfg):
    from .services.importar import importar
    r = importar(cfg, a.file)
    print(json.dumps({k: v for k, v in r.items() if k != "frequencias"}, indent=2, ensure_ascii=False, default=str))
    return 0 if r["status"] != "quarentena" else 2


def cmd_validate(a, cfg):
    from .services.importar import historico, listar_versoes
    for v in listar_versoes(cfg):
        print(f"versão {v['id']}: {v['source']} sha256={v['sha256'][:16]}… concursos {v['min_contest']}–"
              f"{v['max_contest']} status={v['quality_status']} importado={v['imported_at']}")
    h = historico(cfg, a.dataset)
    freq = h.matriz().sum(axis=0)
    print(f"Base em uso: versão {h.dataset_id}, {len(h)} concursos, {int(freq.sum())} ocorrências de dezenas")
    print("Frequências 01–25:", freq.tolist())
    return 0


def cmd_theory(a, cfg):
    from .services.teoria import relatorio_teorico
    r = relatorio_teorico(cfg, a.tickets)
    print(f"D = {r['D']:,}".replace(",", "."), "| E[pontos] =", r["esperanca_pontos"])
    print("E[receita fixa] por jogo:", centavos_para_reais(r["esperanca_fixa_por_jogo_cents"]),
          f"({r['esperanca_fixa_por_jogo_cents'] / 100:.16f}) retorno relativo {_pct(r['retorno_relativo_fixo'])}")
    print(r["aviso"])
    cab = f"{'m':>3} {'estrutura':<20}{'custo':>10}{'E[receita]':>12}{'P(15)':>13}{'P(14+)':>13}{'efic.':>7}" \
          f"{'P(prêmio)':>11}{'P(recup.)':>11}{'P(lucro)':>10}{'P(zero)':>10}{'Markov':>9}"
    print(cab)
    for x in r["por_m"]:
        if x["m"] == 0:
            print(f"{0:>3} {'NaoApostar':<20}{'R$ 0,00':>10}{'R$ 0,00':>12}   (taxas N/A — custo zero)")
            continue
        print(f"{x['m']:>3} {x['estrutura']:<20}{centavos_para_reais(x['custo_cents']):>10}"
              f"{centavos_para_reais(x['receita_esperada_cents']):>12}{_pct(x['p_15'], 6):>13}"
              f"{_pct(x['p_14mais'], 6):>13}{x['eficiencia_cobertura']:>7.3f}{_pct(x['p_algum_premio'], 2):>11}"
              f"{_pct(x['p_recuperacao'], 2):>11}{_pct(x['p_lucro'], 2):>10}{_pct(x['p_perda_integral'], 2):>10}"
              f"{_pct(x['limite_markov'], 2):>9}")
    if a.json:
        print(json.dumps(r, indent=2, ensure_ascii=False, default=str))
    return 0


def construir_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="lotolab", description=AVISO)
    p.add_argument("--config", default=None, help="YAML de configuração (padrão configs/default.yaml)")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("import", help="importar XLSX/CSV (cria nova versão da base)")
    s.add_argument("--file", default=None)
    s.set_defaults(func=cmd_import)
    s = sub.add_parser("validate-data", help="relatório de versões e qualidade da base")
    s.add_argument("--dataset", type=int, default=None)
    s.set_defaults(func=cmd_validate)
    s = sub.add_parser("theory", help="relatório teórico exato por m e estrutura")
    s.add_argument("--tickets", type=int, nargs="+", default=[0, 1, 2, 4, 6, 10])
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_theory)
    _registrar_extras(sub)
    return p


def _registrar_extras(sub) -> None:
    """Comandos das fases 2+ (importados sob demanda)."""
    from . import cli_extras
    cli_extras.registrar(sub)


def main(argv=None) -> int:
    a = construir_parser().parse_args(argv)
    cfg = carregar_config(getattr(a, "config_sub", None) or a.config)
    print(AVISO, file=sys.stderr)
    return a.func(a, cfg)
