"""Universo de combinações, vizinhanças de 14 pontos e fechamentos (seções 4.2, 4.3 e 7.2)."""

from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from itertools import combinations
from math import comb
from pathlib import Path

import numpy as np

from .bitmask import N_DEZENAS, K, encode, validate_mask

D = comb(N_DEZENAS, K)  # 3.268.760
UNIVERSO_VERSAO = "universo-v1-recursivo-colex"


def _gerar(n: int, k: int) -> np.ndarray:
    """Todas as máscaras de k bits entre os n inferiores, em ordem colexicográfica."""
    # tabela[j] = combinações de j bits entre os i primeiros, atualizada para i=1..n
    tabela: list[np.ndarray] = [np.zeros(1, dtype=np.uint32)] + [np.zeros(0, dtype=np.uint32)] * k
    for i in range(n):
        bit = np.uint32(1 << i)
        nova = list(tabela)
        for j in range(min(i + 1, k), 0, -1):
            nova[j] = np.concatenate([tabela[j], tabela[j - 1] | bit])
        tabela = nova
    return tabela[k]


def universo(cache_dir: str | Path | None = None) -> np.ndarray:
    """Vetor uint32 com as D máscaras; opcionalmente em cache binário com checksum."""
    if cache_dir is None:
        return _universo_memoria()
    cache = Path(cache_dir)
    arq, meta = cache / "universo_v1.npy", cache / "universo_v1.json"
    if arq.exists() and meta.exists():
        info = json.loads(meta.read_text())
        dados = arq.read_bytes()
        if info.get("versao") == UNIVERSO_VERSAO and hashlib.sha256(dados).hexdigest() == info.get("sha256"):
            u = np.load(arq)
            if len(u) == D:
                return u
    u = _universo_memoria()
    cache.mkdir(parents=True, exist_ok=True)
    np.save(arq, u)
    meta.write_text(json.dumps({"versao": UNIVERSO_VERSAO, "n": int(len(u)),
                                "sha256": hashlib.sha256(arq.read_bytes()).hexdigest()}))
    return u


@lru_cache(maxsize=1)
def _universo_memoria() -> np.ndarray:
    u = _gerar(N_DEZENAS, K)
    u.setflags(write=False)
    return u


def vizinhos_14(mask: int) -> list[int]:
    """As 150 combinações com exatamente 14 pontos em relação a ``mask``."""
    mask = validate_mask(mask)
    dentro = [1 << i for i in range(N_DEZENAS) if mask >> i & 1]
    fora = [1 << i for i in range(N_DEZENAS) if not mask >> i & 1]
    return [mask ^ a ^ b for a in dentro for b in fora]


def bola_1(mask: int) -> set[int]:
    """B1(A) = {S : dJ(A,S) <= 1}: o próprio jogo + 150 vizinhos (151 resultados)."""
    s = set(vizinhos_14(mask))
    s.add(int(mask))
    return s


def fechamento_completo(dezenas: list[int] | tuple[int, ...]) -> list[int]:
    """Todas as C(v,15) apostas simples contidas em ``dezenas`` (15 <= v <= 25)."""
    v = sorted(set(dezenas))
    if len(v) != len(dezenas) or not K <= len(v) <= N_DEZENAS:
        raise ValueError("fechamento precisa de 15 a 25 dezenas distintas")
    return [encode(c) for c in combinations(v, K)]


def multiplicidade_faixa(v: int, s: int, k: int) -> int:
    """Nº de jogos com k pontos num fechamento completo de v dezenas com s sorteadas dentro."""
    if k > s or K - k > v - s or k < 0:
        return 0
    return comb(s, k) * comb(v - s, K - k)
