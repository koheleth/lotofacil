"""Métricas de retorno e risco (seções 5.2 e 11).

Dinheiro em inteiros (centavos); probabilidades em float64. Distribuições discretas
são passadas como (valores, pesos). Pesos não precisam somar 1 (normalizados aqui).
"""

from __future__ import annotations

import math

import numpy as np


def _norm(valores, pesos=None):
    v = np.asarray(valores, dtype=np.int64)
    w = np.ones(len(v), dtype=np.float64) if pesos is None else np.asarray(pesos, dtype=np.float64)
    if len(v) == 0:
        raise ValueError("distribuição vazia")
    return v, w / w.sum()


def quantil(valores, pesos=None, q: float = 0.5) -> int:
    """Quantil inferior discreto: menor x com F(x) >= q."""
    v, w = _norm(valores, pesos)
    ordem = np.argsort(v, kind="stable")
    acum = np.cumsum(w[ordem])
    idx = int(np.searchsorted(acum, q - 1e-12, side="left"))
    return int(v[ordem][min(idx, len(v) - 1)])


def cvar_perda(perdas, pesos=None, alfa: float = 0.95) -> float:
    """CVaR_alfa da perda (média da cauda superior de massa 1-alfa).

    Tratamento de massa no quantil (Rockafellar–Uryasev): o átomo no VaR entra
    fracionado, de modo que a cauda tenha exatamente massa 1-alfa.
    """
    v, w = _norm(perdas, pesos)
    ordem = np.argsort(-v, kind="stable")
    v, w = v[ordem].astype(np.float64), w[ordem]
    cauda = 1.0 - alfa
    if cauda <= 0:
        return float(v.max())
    acum = np.cumsum(w)
    total, restante = 0.0, cauda
    for x, p in zip(v, w, strict=True):
        usar = min(p, restante)
        total += usar * x
        restante -= usar
        if restante <= 1e-15:
            break
    del acum
    return total / cauda


def drawdown_maximo(saldos_por_periodo) -> int:
    """Maior queda do saldo acumulado a partir do pico (pico inicial = 0)."""
    acumulado = np.concatenate([[0], np.cumsum(np.asarray(saldos_por_periodo, dtype=np.int64))])
    pico = np.maximum.accumulate(acumulado)
    return int((pico - acumulado).max())


def maior_sequencia(condicao) -> int:
    melhor = atual = 0
    for c in np.asarray(condicao, dtype=bool):
        atual = atual + 1 if c else 0
        melhor = max(melhor, atual)
    return melhor


def metricas_financeiras(receita, custo_cents: int, pesos=None) -> dict:
    """Métricas de um portfólio dado a distribuição da receita fixa por resultado."""
    r, w = _norm(receita, pesos)
    out: dict = {"custo_cents": int(custo_cents)}
    esperada = float((r * w).sum())
    out["receita_esperada_cents"] = esperada
    out["saldo_esperado_cents"] = esperada - custo_cents
    out["p_receita_positiva"] = float(w[r > 0].sum())
    if custo_cents <= 0:
        for k in ("p_recuperacao", "p_lucro", "p_empate", "p_perda_integral", "retorno_relativo",
                  "roi", "p_recupera_25", "p_recupera_50", "p_recupera_75"):
            out[k] = None  # N/A: sem custo não há taxa definida
        out["perda_esperada_cents"] = 0.0
        out["cvar95_perda_cents"] = 0.0
        out["quantis_saldo_cents"] = {"5%": 0, "50%": 0, "95%": 0}
        return out
    perda = np.maximum(custo_cents - r, 0)
    out.update(
        p_recuperacao=float(w[r >= custo_cents].sum()),
        p_lucro=float(w[r > custo_cents].sum()),
        p_empate=float(w[r == custo_cents].sum()),
        p_perda_integral=float(w[r == 0].sum()),
        p_recupera_25=float(w[4 * r >= custo_cents].sum()),
        p_recupera_50=float(w[2 * r >= custo_cents].sum()),
        p_recupera_75=float(w[4 * r >= 3 * custo_cents].sum()),
        retorno_relativo=esperada / custo_cents,
        roi=(esperada - custo_cents) / custo_cents,
        perda_esperada_cents=float((perda * w).sum()),
        cvar95_perda_cents=cvar_perda(perda, w, 0.95),
        quantis_saldo_cents={f"{int(q * 100)}%": quantil(r - custo_cents, w, q) for q in (0.05, 0.5, 0.95)},
    )
    return out


def wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Intervalo de Wilson para proporção."""
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    den = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / den
    meia = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centro - meia), min(1.0, centro + meia))
