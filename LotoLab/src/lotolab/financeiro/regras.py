"""Regras de premiação e contabilidade em centavos (seção 5.2)."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from ..core.bitmask import MascaraInvalida, validate_mask
from ..core.configuracoes import PayoutScenario, Rules


class OrcamentoExcedido(ValueError):
    pass


def tabela_fixa(rules: Rules) -> np.ndarray:
    """Vetor 0..15 -> prêmio fixo em centavos (int64). 14/15 = 0 no modo fixo."""
    t = np.zeros(16, dtype=np.int64)
    for k, v in rules.fixed_prizes_cents.items():
        t[k] = v
    return t


def tabela_variavel(cenario: PayoutScenario | None) -> np.ndarray | None:
    if cenario is None:
        return None
    t = np.zeros(16, dtype=np.int64)
    t[14], t[15] = cenario.prize14_cents, cenario.prize15_cents
    return t


def validate_portfolio(tickets: Sequence[int], budget_cents: int, rules: Rules) -> None:
    """Exatamente 15 dezenas por jogo, jogos únicos, custo dentro do orçamento."""
    vistos: set[int] = set()
    for t in tickets:
        try:
            validate_mask(t)
        except MascaraInvalida as e:
            raise MascaraInvalida(f"jogo inválido: {e}") from e
        if int(t) in vistos:
            raise MascaraInvalida("jogo repetido no mesmo portfólio")
        vistos.add(int(t))
    custo = len(tickets) * rules.ticket_cents
    if budget_cents < 0:
        raise OrcamentoExcedido("orçamento negativo")
    if custo > budget_cents:
        raise OrcamentoExcedido(f"custo {custo} centavos excede orçamento {budget_cents}")


def custo(m: int, rules: Rules) -> int:
    return int(m) * rules.ticket_cents


def jogos_no_orcamento(budget_cents: int, rules: Rules) -> int:
    return max(0, budget_cents) // rules.ticket_cents


def centavos_para_reais(c: int | float | None) -> str:
    if c is None:
        return "N/A"
    neg = c < 0
    c = abs(int(round(c)))
    s = f"{c // 100:,}".replace(",", ".") + f",{c % 100:02d}"
    return ("-R$ " if neg else "R$ ") + s
