"""Busca greedy e busca local multi-start (seção 8.2)."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from .objetivos import Avaliador
from .restricoes import chave, portfolio_valido, trocar_dezena
from .templates import aleatorio_distinto


def escore_escalar(v, pesos: dict[str, float]) -> float:
    """Escalarização usada SÓ para guiar buscas locais; a fronteira final não usa escore único."""
    return (pesos.get("coverage14plus", 0) * v.coverage14plus / 151 + pesos.get("recovery_fixed", 0) * v.recovery_fixed
            - pesos.get("loss_integral", 0) * v.loss_integral + pesos.get("recovery_50", 0) * v.recovery_50)


def greedy(m: int, aval: Avaliador, pool: np.ndarray, pesos: dict[str, float]) -> list[int]:
    """Adiciona, um a um, o candidato do pool com maior ganho marginal do escore."""
    escolhidos: list[int] = []
    for _ in range(m):
        melhor, melhor_v = None, -np.inf
        for c in pool:
            c = int(c)
            if c in escolhidos:
                continue
            v = escore_escalar(aval.mc(escolhidos + [c]), pesos)
            if v > melhor_v:
                melhor, melhor_v = c, v
        escolhidos.append(melhor)
    return sorted(escolhidos)


def busca_local(inicial: list[int], aval: Avaliador, pesos: dict[str, float], rng: np.random.Generator,
                iteracoes: int = 300, cancelar: Callable[[], bool] | None = None) -> list[int]:
    """Hill-climbing por troca de uma dezena em um jogo; aceita apenas portfólios válidos que melhoram."""
    atual = sorted(int(t) for t in inicial)
    v_atual = escore_escalar(aval.mc(atual), pesos)
    for _ in range(iteracoes):
        if cancelar is not None and cancelar():
            break
        j = int(rng.integers(len(atual)))
        cand = list(atual)
        cand[j] = trocar_dezena(cand[j], rng)
        if not portfolio_valido(cand):
            continue
        v = escore_escalar(aval.mc(cand), pesos)
        if v > v_atual:
            atual, v_atual = sorted(cand), v
    return atual


def multi_start(m: int, aval: Avaliador, pesos: dict[str, float], rng: np.random.Generator, inicios: int = 4,
                iteracoes: int = 200) -> list[list[int]]:
    vistos, out = set(), []
    for _ in range(inicios):
        s = busca_local(aleatorio_distinto(m, rng).tolist(), aval, pesos, rng, iteracoes)
        if chave(s) not in vistos:
            vistos.add(chave(s))
            out.append(s)
    return out
