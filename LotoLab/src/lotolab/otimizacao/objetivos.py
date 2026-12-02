"""Avaliador de objetivos com números aleatórios comuns (CRN) e reavaliação exata (seções 7.2 e 8.1).

Objetivos (sentido explícito):
  coverage14plus  — MAXIMIZAR |∪B1| (exato por vizinhança)
  recovery_fixed  — MAXIMIZAR P(receita fixa ≥ custo) (MC na busca; exato nos finalistas)
  loss_integral   — MINIMIZAR P(receita fixa = 0)     (MC na busca; exato nos finalistas)
  recovery_50     — MAXIMIZAR P(receita fixa ≥ 50% do custo)
Invariante registrada: P(15) = m/D. E[receita fixa] = m·E[r] (não é objetivo).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..core.avaliacao import amostrar_sorteios, coverage_14plus, exact_evaluate
from ..core.bitmask import popcount
from ..core.configuracoes import Rules
from ..financeiro.regras import tabela_fixa

SENTIDO = {"coverage14plus": "max", "recovery_fixed": "max", "loss_integral": "min", "recovery_50": "max",
           "cvar95": "min"}


@dataclass
class ValoresObjetivos:
    coverage14plus: int
    recovery_fixed: float
    loss_integral: float
    recovery_50: float
    metodo: str  # "mc" ou "exact"
    se: float | None = None

    def vetor_min(self, objetivos: list[str]) -> np.ndarray:
        v = {"coverage14plus": -self.coverage14plus, "recovery_fixed": -self.recovery_fixed,
             "loss_integral": self.loss_integral, "recovery_50": -self.recovery_50}
        return np.array([v[o] for o in objetivos], dtype=float)


class Avaliador:
    def __init__(self, rules: Rules, amostras: int, seed: int):
        self.rules = rules
        self.draws = amostrar_sorteios(amostras, seed)  # CRN: mesmo conjunto para todos os candidatos
        self.fixa = tabela_fixa(rules)
        self._hits: dict[int, np.ndarray] = {}
        self._cache: dict[tuple, ValoresObjetivos] = {}
        self.avaliacoes = 0

    def _h(self, mask: int) -> np.ndarray:
        h = self._hits.get(mask)
        if h is None:
            h = popcount(self.draws & np.uint32(mask)).astype(np.int8)
            if len(self._hits) > 200000:
                self._hits.clear()
            self._hits[mask] = h
        return h

    def mc(self, tickets) -> ValoresObjetivos:
        k = tuple(sorted(int(t) for t in tickets))
        if k in self._cache:
            return self._cache[k]
        self.avaliacoes += 1
        c = len(k) * self.rules.ticket_cents
        receita = np.zeros(len(self.draws), dtype=np.int64)
        for t in k:
            receita += self.fixa[self._h(t)]
        n = len(self.draws)
        rec = float((receita >= c).mean())
        v = ValoresObjetivos(coverage_14plus(k).resultados_14mais, rec, float((receita == 0).mean()),
                             float((2 * receita >= c).mean()), "mc", (rec * (1 - rec) / n) ** 0.5)
        self._cache[k] = v
        return v

    def exato(self, tickets) -> tuple[ValoresObjetivos, dict]:
        rep = exact_evaluate(list(tickets), self.rules)
        mf = rep.metricas_fixas
        return (ValoresObjetivos(rep.cobertura["resultados_14mais"], mf["p_recuperacao"], mf["p_perda_integral"],
                                 mf["p_recupera_50"], "exact"), rep.to_dict())
