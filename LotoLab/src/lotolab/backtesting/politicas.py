"""Políticas de seleção causais: recebem SOMENTE ``HistoryView`` (concursos < alvo).

Motor A (uniform_combinatorial): estrutura fixa + nomes de dezenas aleatórios (controle de permutação).
Hipóteses históricas: o mesmo template mapeado por um ranking calculado no passado.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ..core.bitmask import masks_from_indices
from ..data.repositorio import HistoryView
from ..otimizacao.templates import aleatorio_distinto, templates_legado


def contagens(view: HistoryView, janela: int | None) -> np.ndarray:
    mat = view.matriz()
    if janela is not None:
        mat = mat[-janela:]
    return mat.sum(axis=0).astype(np.int64)


def atraso_atual(view: HistoryView) -> np.ndarray:
    """Nº de concursos desde a última presença (censurado = len(view) se nunca saiu)."""
    mat = view.matriz()
    n = len(mat)
    if n == 0:
        return np.zeros(25, dtype=np.int64)
    rev = mat[::-1].astype(bool)
    desde = rev.argmax(axis=0).astype(np.int64)
    desde[~rev.any(axis=0)] = n
    return desde


def ranking(view: HistoryView, criterio: str, desempate: np.ndarray) -> np.ndarray:
    """Ordem das 25 dezenas (índices 0..24); empates resolvidos por ``desempate`` (independe do alvo)."""
    if criterio == "Neutro":
        return np.argsort(desempate)
    if criterio.startswith("Quentes") or criterio.startswith("Frias"):
        sufixo = criterio.removeprefix("Quentes").removeprefix("Frias")
        janela = None if sufixo == "Total" else int(sufixo)
        c = contagens(view, janela)
        chave = -c if criterio.startswith("Quentes") else c
        return np.lexsort((desempate, chave))
    if criterio == "Atrasadas":
        return np.lexsort((desempate, -atraso_atual(view)))
    raise ValueError(f"critério desconhecido: {criterio}")


@dataclass
class Contexto:
    """Informação disponível antes do alvo + desempate independente do alvo, com rankings em cache."""

    view: HistoryView
    desempate: np.ndarray
    _cache: dict = field(default_factory=dict)

    def ranking(self, criterio: str) -> np.ndarray:
        if criterio not in self._cache:
            self._cache[criterio] = ranking(self.view, criterio, self.desempate)
        return self._cache[criterio]


@dataclass(frozen=True)
class PoliticaTemplate:
    estrutura: str
    criterio: str
    motor: str = "historico_hipotese"

    @property
    def nome(self) -> str:
        return f"{self.estrutura}/{self.criterio}"

    def gerar(self, ctx: Contexto, m: int, rng: np.random.Generator) -> np.ndarray:
        t = _TEMPLATES[self.estrutura]
        if m > len(t):
            raise ValueError(f"template {self.estrutura} tem só {len(t)} jogos")
        return masks_from_indices(ctx.ranking(self.criterio)[t[:m]])


@dataclass(frozen=True)
class PoliticaAleatoria:
    motor: str = "controle"

    @property
    def nome(self) -> str:
        return "Aleatorio/Uniforme"

    def gerar(self, ctx: Contexto, m: int, rng: np.random.Generator) -> np.ndarray:
        return aleatorio_distinto(m, rng)


_TEMPLATES = templates_legado()


def politicas_padrao(criterios: list[str] | None = None) -> list:
    criterios = criterios or ["Neutro", "Quentes50", "Frias50", "QuentesTotal", "FriasTotal", "Atrasadas"]
    pol: list = [PoliticaAleatoria()]
    for est in ("Disperso", "Concentrado", "Hibrido"):
        for c in criterios:
            motor = "uniform_combinatorial" if c == "Neutro" else "historico_hipotese"
            pol.append(PoliticaTemplate(est, c, motor))
    return pol
