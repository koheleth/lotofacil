"""Probabilidades exatas sob o modelo uniforme (seção 4)."""

from __future__ import annotations

from fractions import Fraction
from math import comb

from .combinacoes import D

K = 15
N = 25


def contagem_pontos(k: int) -> int:
    """Nº de sorteios em que uma aposta simples faz exatamente k pontos."""
    if not 0 <= k <= K:
        return 0
    return comb(K, k) * comb(N - K, K - k)


def tabela_pontos() -> dict[int, int]:
    return {k: contagem_pontos(k) for k in range(5, 16)}


def prob_pontos(k: int) -> float:
    return contagem_pontos(k) / D


def esperanca_pontos() -> Fraction:
    return Fraction(sum(k * c for k, c in tabela_pontos().items()), D)


def prob_grupo_contido(r: int) -> float:
    """P(r dezenas fixas ⊆ S)."""
    if r > K:
        return 0.0
    return comb(N - r, K - r) / D


MARGINAL = 0.6
PAR = 15 * 14 / (25 * 24)  # 0,35
COVARIANCIA = PAR - MARGINAL**2  # -0,01
CORRELACAO = COVARIANCIA / (MARGINAL * (1 - MARGINAL))  # -1/24


def hipergeometrica(n_pop: int, k_suc: int, n_amostra: int, x: int) -> float:
    if x < 0 or x > n_amostra or x > k_suc or n_amostra - x > n_pop - k_suc:
        return 0.0
    return comb(k_suc, x) * comb(n_pop - k_suc, n_amostra - x) / comb(n_pop, n_amostra)


def prob_impares(x: int) -> float:
    """Quantidade de ímpares no sorteio: hipergeométrica(25, 13, 15)."""
    return hipergeometrica(25, 13, 15, x)


def esperanca_fixa_centavos_por_jogo(premios: dict[int, int]) -> Fraction:
    """E[r] exata em centavos (fração) para prêmios fixos por faixa."""
    return Fraction(sum(contagem_pontos(k) * v for k, v in premios.items()), D)


def limite_markov_recuperacao(m: int, preco: int, premios: dict[int, int]) -> float:
    """P(R_f >= C) <= E[R_f] / C, usando o limiar discreto mínimo múltiplo do menor prêmio."""
    if m <= 0:
        return float("nan")
    custo = m * preco
    menor = min(v for v in premios.values() if v > 0)
    limiar = -(-custo // menor) * menor
    return min(1.0, float(m * esperanca_fixa_centavos_por_jogo(premios) / limiar))
