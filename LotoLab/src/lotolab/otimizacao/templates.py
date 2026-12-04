"""Estruturas neutras de portfólio (seção 4.3 / 8.2), incluindo os templates legados exatos.

Templates são definidos por POSIÇÕES 0..24; um ranking de dezenas mapeia posição -> dezena.
Sob uniformidade a avaliação exata independe dessa permutação.
"""

from __future__ import annotations

import numpy as np

from ..core.bitmask import masks_from_indices

SEED_TEMPLATES_LEGADO = 8122026


def templates_legado(seed: int = SEED_TEMPLATES_LEGADO) -> dict[str, np.ndarray]:
    """Reprodução literal da construção de ``simulacao_lotofacil.py`` (posições, shape (10, 15))."""
    rng = np.random.default_rng(seed)
    pool = np.array([rng.choice(25, 15, replace=False) for _ in range(4000)])
    pool = np.sort(pool, axis=1)
    pool = np.unique(pool, axis=0)
    P = np.zeros((len(pool), 25), dtype=np.int16)
    np.put_along_axis(P, pool, 1, axis=1)
    sel = [np.arange(15), np.r_[np.arange(5), np.arange(15, 25)]]
    while len(sel) < 10:
        B = np.zeros((len(sel), 25), dtype=np.int16)
        np.put_along_axis(B, np.array(sel), 1, axis=1)
        inter = P @ B.T
        balance = (P + B.sum(axis=0)) ** 2
        idx = np.lexsort((balance.sum(axis=1), (inter**2).sum(axis=1), inter.max(axis=1)))[0]
        sel.append(pool[idx])
    hy = [np.r_[np.arange(10), 10 + (np.arange(5) + s) % 15] for s in [0, 5, 10, 1, 6, 11, 2, 7, 12, 3]]
    con = [np.r_[np.arange(14), 14 + j] for j in range(10)]
    return {"Disperso": np.array(sel), "Concentrado": np.array(con), "Hibrido": np.array(hy)}


def aplicar_ranking(template: np.ndarray, ranking: np.ndarray) -> np.ndarray:
    """ranking[pos] = índice da dezena (0..24). Retorna máscaras uint32 dos jogos."""
    return masks_from_indices(np.asarray(ranking)[np.asarray(template)])


def aleatorio_distinto(m: int, rng: np.random.Generator) -> np.ndarray:
    """m jogos uniformes distintos (rejeição de duplicatas)."""
    vistos: list[int] = []
    while len(vistos) < m:
        idx = np.argpartition(rng.random(25), 15)[:15]
        mk = int(masks_from_indices(idx))
        if mk not in vistos:
            vistos.append(mk)
    return np.array(vistos, dtype=np.uint32)


def ciclico(m: int, passo: int = 5) -> np.ndarray:
    """Permutações cíclicas: jogo i = posições (i*passo + 0..14) mod 25."""
    pos = [(np.arange(15) + i * passo) % 25 for i in range(m)]
    t = masks_from_indices(np.array(pos))
    if len(set(t.tolist())) != m:
        raise ValueError("passo gera jogos repetidos para este m")
    return t


def balanceado_5() -> np.ndarray:
    """5 jogos com cada dezena em exatamente 3 jogos (soma de acertos = 45 para todo sorteio)."""
    return ciclico(5, 5)


def agrupado(m: int, nucleo: int) -> np.ndarray:
    """Núcleo comum de ``nucleo`` posições + complementos cíclicos (concentrado=14, híbrido=10)."""
    resto = 25 - nucleo
    livres = 15 - nucleo
    # deslocamentos em passos de ``livres`` primeiro (extras disjuntos), depois intercalados
    blocos = -(-resto // livres)
    deslocamentos = [b * livres + o for o in range(livres) for b in range(blocos)]
    jogos: list[int] = []
    for s in deslocamentos:
        extra = nucleo + (np.arange(livres) + s) % resto
        mk = int(masks_from_indices(np.r_[np.arange(nucleo), extra]))
        if mk not in jogos:
            jogos.append(mk)
        if len(jogos) == m:
            return np.array(jogos, dtype=np.uint32)
    raise ValueError("núcleo grande demais para m jogos distintos")


def estruturas_neutras(m: int, seed: int) -> dict[str, np.ndarray]:
    """Catálogo de estruturas usadas em teoria/otimização (todas válidas e distintas)."""
    leg = templates_legado()
    ident = np.arange(25)
    out: dict[str, np.ndarray] = {"Aleatorio": aleatorio_distinto(m, np.random.default_rng(seed))}
    if m <= 10:
        for nome, t in leg.items():
            out[f"Legado-{nome}"] = aplicar_ranking(t[:m], ident)
    for nome, nuc in (("Concentrado14", 14), ("Hibrido10", 10), ("Nucleo12", 12)):
        try:
            out[nome] = agrupado(m, nuc)
        except ValueError:
            pass
    try:
        out["Ciclico5"] = ciclico(m, 5)
    except ValueError:
        pass
    return out
