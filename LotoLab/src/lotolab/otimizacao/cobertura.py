"""Códigos, distâncias, balanceamento e viabilidade de BIBD (M17–M20, M25)."""

from __future__ import annotations

from collections.abc import Sequence
from itertools import combinations
from math import gcd

import numpy as np

from ..core.bitmask import K, hits, matrix_from_masks


def matriz_intersecoes(tickets: Sequence[int]) -> np.ndarray:
    t = [int(x) for x in tickets]
    return np.array([[hits(a, b) for b in t] for a in t], dtype=np.int64)


def matriz_distancias(tickets: Sequence[int]) -> np.ndarray:
    """Distância de Johnson dJ = 15 - |A∩B|."""
    return K - matriz_intersecoes(tickets)


def distribuicao_distancias(tickets: Sequence[int]) -> dict[int, int]:
    d = matriz_distancias(tickets)
    iu = np.triu_indices(len(tickets), 1)
    v, c = np.unique(d[iu], return_counts=True)
    return {int(a): int(b) for a, b in zip(v, c, strict=True)}


def distancia_minima(tickets: Sequence[int]) -> int | None:
    if len(tickets) < 2:
        return None
    d = matriz_distancias(tickets)
    return int(d[np.triu_indices(len(tickets), 1)].min())


def bolas_disjuntas(tickets: Sequence[int]) -> bool:
    """B1 disjuntas sse todo par compartilha no máximo 12 dezenas (dJ >= 3)."""
    m = distancia_minima(tickets)
    return m is None or m >= 3


def balanceamento(tickets: Sequence[int]) -> dict:
    """Frequência individual r_i (soma 15m, ideal 0,6m) e de pares."""
    m = len(tickets)
    if m == 0:
        return {"r": [0] * 25, "desvio_quadratico": 0.0, "ideal": 0.0}
    mat = matrix_from_masks(np.array(tickets, dtype=np.uint32)).astype(np.int64)
    r = mat.sum(axis=0)
    pares = (mat.T @ mat)[np.triu_indices(25, 1)]
    ideal = 0.6 * m
    ideal_par = m * 0.35
    return {"r": r.tolist(), "ideal": ideal, "desvio_quadratico": float(((r - ideal) ** 2).sum()),
            "exato_individual": bool((r == ideal).all()), "pares_min": int(pares.min()), "pares_max": int(pares.max()),
            "desvio_quadratico_pares": float(((pares - ideal_par) ** 2).sum())}


def bibd_viavel(v: int, k: int, b: int) -> dict:
    """Condições necessárias de BIBD(v, b, r, k, λ): vr = bk e λ(v-1) = r(k-1), inteiros."""
    if (b * k) % v:
        return {"viavel": False, "motivo": f"r = bk/v = {b * k}/{v} não é inteiro"}
    r = b * k // v
    if (r * (k - 1)) % (v - 1):
        return {"viavel": False, "r": r, "motivo": f"λ = r(k-1)/(v-1) = {r * (k - 1)}/{v - 1} não é inteiro"}
    lam = r * (k - 1) // (v - 1)
    return {"viavel": True, "r": r, "lambda": lam, "nota": "condição necessária, não suficiente (Fisher: b ≥ v)"
            + ("; viola Fisher" if b < v else "")}


def menor_b_bibd(v: int = 25, k: int = 15) -> int:
    """Menor b que satisfaz as condições de divisibilidade (para v=25, k=15)."""
    # vr = bk -> b múltiplo de v/gcd(v,k); λ(v-1) = r(k-1)
    b = v // gcd(v, k)
    while not bibd_viavel(v, k, b)["viavel"]:
        b += v // gcd(v, k)
    return b


def garantia_fechamento(tickets: Sequence[int], universo_dezenas: Sequence[int], s: int, alvo: int) -> dict:
    """Verifica por ENUMERAÇÃO: para todo sorteio com exatamente ``s`` dezenas dentro do universo do fechamento,
    existe jogo com pelo menos ``alvo`` pontos? Retorna contraexemplo se houver."""
    univ = sorted(universo_dezenas)
    fora = [d for d in range(1, 26) if d not in univ]
    if len(fora) < 15 - s or s > len(univ):
        return {"valida": None, "motivo": "condição impossível"}
    from ..core.bitmask import encode
    piores = 15
    casos = 0
    # dezenas fora do universo não pontuam em nenhum jogo do fechamento: basta fixar uma escolha
    resto = fora[: 15 - s]
    for dentro in combinations(univ, s):
        casos += 1
        sm = encode(list(dentro) + resto)
        melhor = max(hits(t, sm) for t in tickets)
        if melhor < piores:
            piores = melhor
        if melhor < alvo:
            return {"valida": False, "contraexemplo": list(dentro) + resto, "casos_testados": casos}
    return {"valida": True, "casos_testados": casos, "pior_caso": piores,
            "condicao": f"se {s} das {len(univ)} dezenas do universo forem sorteadas, algum jogo faz ≥ {alvo}"}
