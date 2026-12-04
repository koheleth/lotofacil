"""Modelos de marginais (seção 9.1), do mais simples ao mais complexo. Todos recebem só dados de treino.

Interface: ``ajustar(X, Y)`` com X (N, 25, F) e Y (N, 25) do treino; ``prever(X_alvo, hist_Y)`` -> 25
marginais projetadas para soma 15. ``hist_Y`` é o histórico (< alvo) para modelos de contagem.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.special import betaln

from .calibracao import projetar_soma


class Modelo:
    familia = "base"
    hiper: dict = {}

    def ajustar(self, X: np.ndarray, Y: np.ndarray) -> Modelo:
        return self

    def prever(self, x_alvo: np.ndarray, hist_Y: np.ndarray) -> np.ndarray:
        raise NotImplementedError

    @property
    def nome(self) -> str:
        if not self.hiper:
            return self.familia
        return self.familia + "(" + ",".join(f"{k}={v}" for k, v in self.hiper.items()) + ")"


@dataclass
class Uniforme(Modelo):
    familia: str = "uniforme"
    hiper: dict = field(default_factory=dict)

    def prever(self, x_alvo, hist_Y):
        return np.full(25, 0.6)


@dataclass
class FrequenciaJanela(Modelo):
    janela: int = 100
    familia: str = "freq_janela"

    @property
    def hiper(self):
        return {"w": self.janela}

    def prever(self, x_alvo, hist_Y):
        return projetar_soma(np.clip(hist_Y[-self.janela:].mean(axis=0), 0.01, 0.99))


@dataclass
class EWMA(Modelo):
    meia_vida: int = 50
    familia: str = "ewma"

    @property
    def hiper(self):
        return {"h": self.meia_vida}

    def prever(self, x_alvo, hist_Y):
        alfa = 1 - 0.5 ** (1 / self.meia_vida)
        n = min(len(hist_Y), 20 * self.meia_vida)
        pesos = alfa * (1 - alfa) ** np.arange(n)[::-1]
        e = 0.6 * (1 - alfa) ** n + (pesos[:, None] * hist_Y[-n:]).sum(axis=0)
        return projetar_soma(np.clip(e, 0.01, 0.99))


@dataclass
class BayesShrinkage(Modelo):
    """Beta-binomial: prior Beta(0,6κ, 0,4κ); κ por máxima verossimilhança marginal NO TREINO."""

    familia: str = "bayes"
    kappa: float | None = None

    @property
    def hiper(self):
        return {"kappa": None if self.kappa is None else round(self.kappa, 1)}

    def ajustar(self, X, Y):
        n = len(Y)
        c = Y.sum(axis=0)
        grade = np.logspace(1, 7, 121)
        ll = [float((betaln(c + 0.6 * k, n - c + 0.4 * k) - betaln(0.6 * k, 0.4 * k)).sum()) for k in grade]
        self.kappa = float(grade[int(np.argmax(ll))])
        return self

    def prever(self, x_alvo, hist_Y):
        n = len(hist_Y)
        c = hist_Y.sum(axis=0)
        k = self.kappa if self.kappa is not None else 1e6
        return projetar_soma((c + 0.6 * k) / (n + k))


@dataclass
class Logistica(Modelo):
    """Regressão logística L2 (scikit-learn) com uma linha por (concurso, dezena)."""

    C: float = 0.1
    familia: str = "logistica"
    _m: object = None

    @property
    def hiper(self):
        return {"C": self.C}

    def ajustar(self, X, Y):
        from sklearn.linear_model import LogisticRegression
        self._m = LogisticRegression(C=self.C, max_iter=500).fit(X.reshape(-1, X.shape[2]), Y.reshape(-1))
        return self

    def prever(self, x_alvo, hist_Y):
        return projetar_soma(self._m.predict_proba(x_alvo)[:, 1])


@dataclass
class GradienteBoosting(Modelo):
    """Árvores (HistGradientBoosting) — experimental, só após baselines."""

    profundidade: int = 2
    iteracoes: int = 60
    familia: str = "gbm"
    _m: object = None

    @property
    def hiper(self):
        return {"depth": self.profundidade, "iter": self.iteracoes}

    def ajustar(self, X, Y):
        from sklearn.ensemble import HistGradientBoostingClassifier
        self._m = HistGradientBoostingClassifier(max_depth=self.profundidade, max_iter=self.iteracoes,
                                                 learning_rate=0.05, early_stopping=False, random_state=0)
        self._m.fit(X.reshape(-1, X.shape[2]), Y.reshape(-1))
        return self

    def prever(self, x_alvo, hist_Y):
        return projetar_soma(self._m.predict_proba(x_alvo)[:, 1])


@dataclass
class Ensemble(Modelo):
    """Média das marginais de modelos já ajustados (experimental)."""

    membros: list = field(default_factory=list)
    familia: str = "ensemble"

    @property
    def hiper(self):
        return {"n": len(self.membros)}

    def ajustar(self, X, Y):
        for mdl in self.membros:
            mdl.ajustar(X, Y)
        return self

    def prever(self, x_alvo, hist_Y):
        return projetar_soma(np.mean([mdl.prever(x_alvo, hist_Y) for mdl in self.membros], axis=0))


# Famílias e grades pré-registradas (validação aninhada escolhe dentro de cada família)
FAMILIAS = {
    "uniforme": [Uniforme],
    "freq_janela": [lambda: FrequenciaJanela(50), lambda: FrequenciaJanela(100), lambda: FrequenciaJanela(200),
                    lambda: FrequenciaJanela(500)],
    "ewma": [lambda: EWMA(10), lambda: EWMA(25), lambda: EWMA(50), lambda: EWMA(100)],
    "bayes": [BayesShrinkage],
    "logistica": [lambda: Logistica(0.01), lambda: Logistica(0.1), lambda: Logistica(1.0)],
    "gbm": [lambda: GradienteBoosting(2, 60)],
}
