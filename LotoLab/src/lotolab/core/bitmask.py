"""Representação binária de jogos e sorteios (seção 4.1 do CLAUDE.md).

Bit ``i-1`` representa a dezena ``i``; somente os 25 bits inferiores são usados.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

import numpy as np

N_DEZENAS = 25
K = 15
FULL = (1 << N_DEZENAS) - 1


class MascaraInvalida(ValueError):
    """Jogo/sorteio que não tem exatamente 15 dezenas distintas entre 1 e 25."""


def encode(numbers: Iterable[int]) -> int:
    nums = list(numbers)
    mask = 0
    for n in nums:
        if isinstance(n, bool) or int(n) != n:
            raise MascaraInvalida(f"dezena não inteira: {n!r}")
        n = int(n)
        if not 1 <= n <= N_DEZENAS:
            raise MascaraInvalida(f"dezena fora de 1..25: {n}")
        bit = 1 << (n - 1)
        if mask & bit:
            raise MascaraInvalida(f"dezena repetida: {n}")
        mask |= bit
    if len(nums) != K:
        raise MascaraInvalida(f"esperadas {K} dezenas, recebidas {len(nums)}")
    return mask


def validate_mask(mask: int, k: int = K) -> int:
    mask = int(mask)
    if not 0 <= mask < (1 << N_DEZENAS):
        raise MascaraInvalida(f"máscara fora do intervalo: {mask}")
    if mask.bit_count() != k:
        raise MascaraInvalida(f"máscara com {mask.bit_count()} bits (esperado {k})")
    return mask


def decode(mask: int) -> tuple[int, ...]:
    mask = int(mask)
    if not 0 <= mask < (1 << N_DEZENAS):
        raise MascaraInvalida(f"máscara fora do intervalo: {mask}")
    return tuple(i + 1 for i in range(N_DEZENAS) if mask >> i & 1)


def hits(ticket: int, draw: int) -> int:
    return (int(ticket) & int(draw)).bit_count()


def johnson(a: int, b: int) -> int:
    """Distância de Johnson entre dois jogos de 15 dezenas: 15 - |A∩B|."""
    return K - hits(a, b)


def hamming(a: int, b: int) -> int:
    return (int(a) ^ int(b)).bit_count()


def complemento(mask: int) -> int:
    return FULL ^ int(mask)


def fmt(mask: int) -> str:
    return " ".join(f"{d:02d}" for d in decode(mask))


def popcount(arr: np.ndarray) -> np.ndarray:
    """Popcount vetorizado (``np.bitwise_count``) — conferido contra LUT nos testes."""
    return np.bitwise_count(arr)


_LUT16 = np.array([i.bit_count() for i in range(1 << 16)], dtype=np.uint8)


def popcount_lut(arr: np.ndarray) -> np.ndarray:
    """Referência independente por tabela de 16 bits."""
    a = np.asarray(arr, dtype=np.uint32)
    return _LUT16[a & 0xFFFF] + _LUT16[a >> 16]


def masks_from_matrix(mat: np.ndarray) -> np.ndarray:
    """Matriz booleana (n, 25) -> vetor uint32 de máscaras."""
    pesos = (1 << np.arange(N_DEZENAS, dtype=np.uint64)).astype(np.uint64)
    return (np.asarray(mat, dtype=np.uint64) @ pesos).astype(np.uint32)


def matrix_from_masks(masks: Sequence[int] | np.ndarray) -> np.ndarray:
    m = np.asarray(masks, dtype=np.uint32)[:, None]
    return ((m >> np.arange(N_DEZENAS, dtype=np.uint32)) & 1).astype(np.int8)


def masks_from_indices(idx: np.ndarray) -> np.ndarray:
    """Índices 0..24 (..., 15) -> máscaras uint32 (...)."""
    return np.bitwise_or.reduce(np.left_shift(np.uint32(1), np.asarray(idx, dtype=np.uint32)), axis=-1)
