"""Sementes derivadas por hash estável (não usa ``hash()`` do Python)."""

from __future__ import annotations

import hashlib

import numpy as np


def derivar_semente(*partes) -> int:
    h = hashlib.sha256("|".join(str(p) for p in partes).encode()).digest()
    return int.from_bytes(h[:8], "little")


def rng_derivado(*partes) -> np.random.Generator:
    return np.random.default_rng(derivar_semente(*partes))
