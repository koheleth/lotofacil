import random

import numpy as np
import pytest

from lotolab.core.bitmask import (
    MascaraInvalida,
    complemento,
    decode,
    encode,
    hamming,
    hits,
    johnson,
    popcount,
    popcount_lut,
    validate_mask,
)


def test_roundtrip_e_hits_como_sets():
    rng = random.Random(1)
    for _ in range(2000):
        a, s = sorted(rng.sample(range(1, 26), 15)), sorted(rng.sample(range(1, 26), 15))
        ma, ms = encode(a), encode(s)
        assert decode(ma) == tuple(a)
        assert hits(ma, ms) == len(set(a) & set(s))
        assert johnson(ma, ms) == 15 - hits(ma, ms)
        assert hamming(ma, ms) == 2 * johnson(ma, ms)
        assert complemento(ma).bit_count() == 10
        assert hits(ma, ms) == 5 + hits(complemento(ma), complemento(ms))


@pytest.mark.parametrize("ruim", [range(1, 15), range(1, 17), [0] + list(range(1, 15)), list(range(12, 27)),
                                  [1] * 15, [1.5] + list(range(2, 16)), [True] + list(range(2, 16))])
def test_rejeita_invalidos(ruim):
    with pytest.raises(MascaraInvalida):
        encode(ruim)


def test_validate_mask():
    with pytest.raises(MascaraInvalida):
        validate_mask(1 << 25)
    with pytest.raises(MascaraInvalida):
        validate_mask(0b111)
    assert validate_mask(encode(range(1, 16))) == (1 << 15) - 1


def test_popcount_confere_com_lut_e_bit_count():
    rng = np.random.default_rng(3)
    x = rng.integers(0, 1 << 25, 100000, dtype=np.uint32)
    assert np.array_equal(popcount(x), popcount_lut(x))
    assert all(int(v).bit_count() == int(c) for v, c in zip(x[:2000], popcount(x[:2000]), strict=True))
