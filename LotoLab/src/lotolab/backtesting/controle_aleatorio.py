"""Controle aleatório (jogos distintos, mesmo m e calendário) — seção 10.3."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from ..core.bitmask import masks_from_indices, popcount
from ..core.configuracoes import Rules
from ..core.sementes import rng_derivado
from ..financeiro.regras import tabela_fixa


def portfolios_aleatorios(n_alvos: int, m: int, rng: np.random.Generator) -> np.ndarray:
    """(n_alvos, m) máscaras uniformes, distintas dentro de cada alvo."""
    if m == 0:
        return np.zeros((n_alvos, 0), dtype=np.uint32)
    idx = np.argpartition(rng.random((n_alvos, m, 25)), 15, axis=2)[:, :, :15]
    t = masks_from_indices(idx)
    for j in range(1, m):
        dup = (t[:, j, None] == t[:, :j]).any(axis=1)
        while dup.any():
            novo = np.argpartition(rng.random((int(dup.sum()), 25)), 15, axis=1)[:, :15]
            t[dup, j] = masks_from_indices(novo)
            dup = (t[:, j, None] == t[:, :j]).any(axis=1)
    return t


def controle_aleatorio(sorteios: np.ndarray, tamanhos: Sequence[int], rules: Rules, repeticoes: int,
                       seed: int) -> dict[int, dict[str, np.ndarray]]:
    """Distribuição, sobre ``repeticoes`` réplicas independentes, dos agregados do backtest."""
    fixa = tabela_fixa(rules)
    s = np.asarray(sorteios, dtype=np.uint32)
    out: dict[int, dict[str, list]] = {m: {k: [] for k in ("recuperados", "lucro", "premiados", "receita_cents",
                                                          "p11", "p12", "p13", "p14", "p15", "perda_integral")}
                                       for m in tamanhos}
    for r in range(repeticoes):
        for m in tamanhos:
            if m == 0:
                continue
            t = portfolios_aleatorios(len(s), m, rng_derivado(seed, "controle", m, r))
            h = popcount(t & s[:, None]).astype(np.int64)
            rec = fixa[h].sum(axis=1)
            c = m * rules.ticket_cents
            o = out[m]
            o["recuperados"].append(int((rec >= c).sum()))
            o["lucro"].append(int((rec > c).sum()))
            o["premiados"].append(int(((h >= 11).sum(axis=1) > 0).sum()))
            o["perda_integral"].append(int((rec == 0).sum()))
            o["receita_cents"].append(int(rec.sum()))
            for k in range(11, 16):
                o[f"p{k}"].append(int((h == k).sum()))
    return {m: {k: np.array(v) for k, v in d.items()} for m, d in out.items() if m != 0}


def controle_permutacao(matriz_alvos: np.ndarray, template: np.ndarray, tamanhos: Sequence[int], rules: Rules,
                        repeticoes: int, seed: int, nome: str) -> dict[int, dict[str, np.ndarray]]:
    """Mesmo template, nomes das dezenas permutados ao acaso a cada alvo (isola o efeito do ranking)."""
    fixa = tabela_fixa(rules)
    a = np.asarray(matriz_alvos, dtype=np.int8)
    out: dict[int, dict[str, list]] = {m: {"recuperados": [], "receita_cents": [], "premiados": []}
                                       for m in tamanhos if m > 0}
    for r in range(repeticoes):
        rng = rng_derivado(seed, "permutacao", nome, r)
        rank = np.argsort(rng.random((len(a), 25)), axis=1)
        bets = rank[:, template]  # (T, 10, 15)
        h_all = np.take_along_axis(a[:, None, :], bets, axis=2).sum(axis=2).astype(np.int64)
        for m in out:
            h = h_all[:, :m]
            rec = fixa[h].sum(axis=1)
            c = m * rules.ticket_cents
            out[m]["recuperados"].append(int((rec >= c).sum()))
            out[m]["receita_cents"].append(int(rec.sum()))
            out[m]["premiados"].append(int(((h >= 11).sum(axis=1) > 0).sum()))
    return {m: {k: np.array(v) for k, v in d.items()} for m, d in out.items()}
