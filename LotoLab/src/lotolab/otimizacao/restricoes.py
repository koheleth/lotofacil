"""Reparo e validação de portfólios: 15 dezenas por jogo, jogos únicos (seção 8.2)."""

from __future__ import annotations

import numpy as np

from ..core.bitmask import FULL, K


def reparar_jogo(mask: int, rng: np.random.Generator) -> int:
    """Ajusta para exatamente 15 bits removendo/adicionando dezenas aleatórias."""
    mask = int(mask) & FULL
    bits = [i for i in range(25) if mask >> i & 1]
    if len(bits) > K:
        for i in rng.choice(bits, len(bits) - K, replace=False):
            mask &= ~(1 << int(i))
    elif len(bits) < K:
        livres = [i for i in range(25) if not mask >> i & 1]
        for i in rng.choice(livres, K - len(bits), replace=False):
            mask |= 1 << int(i)
    return mask


def trocar_dezena(mask: int, rng: np.random.Generator) -> int:
    dentro = [i for i in range(25) if mask >> i & 1]
    fora = [i for i in range(25) if not mask >> i & 1]
    return int(mask) ^ (1 << int(rng.choice(dentro))) ^ (1 << int(rng.choice(fora)))


def reparar_portfolio(tickets, rng: np.random.Generator) -> list[int]:
    """Garante 15 bits por jogo e unicidade (duplicatas recebem trocas até ficarem distintas)."""
    vistos: set[int] = set()
    out = []
    for t in tickets:
        t = reparar_jogo(t, rng)
        while t in vistos:
            t = trocar_dezena(t, rng)
        vistos.add(t)
        out.append(t)
    return sorted(out)


def portfolio_valido(tickets) -> bool:
    return len(set(tickets)) == len(tickets) and all(0 <= int(t) <= FULL and int(t).bit_count() == K
                                                     for t in tickets)


def chave(tickets) -> tuple[int, ...]:
    return tuple(sorted(int(t) for t in tickets))
