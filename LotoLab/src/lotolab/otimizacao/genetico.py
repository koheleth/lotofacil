"""NSGA-II (pymoo) com cromossomo = conjunto de m máscaras, cruzamento por subconjuntos de jogos,
mutação por troca de dezena e reparo (15 bits, jogos únicos). Sem codificação contínua arredondada.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from .objetivos import Avaliador
from .restricoes import chave, reparar_portfolio, trocar_dezena
from .templates import aleatorio_distinto


def nsga2(m: int, aval: Avaliador, objetivos: list[str], populacao: int, geracoes: int, seed: int,
          iniciais: list[list[int]] | None = None, cancelar: Callable[[], bool] | None = None) -> dict:
    from pymoo.algorithms.moo.nsga2 import NSGA2
    from pymoo.core.crossover import Crossover
    from pymoo.core.duplicate import ElementwiseDuplicateElimination
    from pymoo.core.mutation import Mutation
    from pymoo.core.problem import ElementwiseProblem
    from pymoo.core.repair import Repair
    from pymoo.core.sampling import Sampling
    from pymoo.optimize import minimize
    from pymoo.termination import get_termination

    rng = np.random.default_rng(seed)

    class Problema(ElementwiseProblem):
        def __init__(self):
            super().__init__(n_var=1, n_obj=len(objetivos), vtype=object)

        def _evaluate(self, x, out, *args, **kwargs):
            out["F"] = aval.mc(x[0]).vetor_min(objetivos)

    class Amostragem(Sampling):
        def _do(self, problem, n_samples, **kwargs):
            X = np.empty((n_samples, 1), dtype=object)
            base = list(iniciais or [])
            for i in range(n_samples):
                X[i, 0] = reparar_portfolio(base[i], rng) if i < len(base) else \
                    sorted(aleatorio_distinto(m, rng).tolist())
            return X

    class CruzamentoSubconjunto(Crossover):
        def __init__(self):
            super().__init__(2, 2)

        def _do(self, problem, X, **kwargs):
            _, n_matings, _ = X.shape
            Y = np.empty_like(X)
            for k in range(n_matings):
                a, b = list(X[0, k, 0]), list(X[1, k, 0])
                juntos = list(dict.fromkeys(a + b))
                for f in range(2):
                    filho = [juntos[i] for i in rng.choice(len(juntos), m, replace=False)] if len(juntos) >= m \
                        else juntos + aleatorio_distinto(m - len(juntos), rng).tolist()
                    Y[f, k, 0] = reparar_portfolio(filho, rng)
            return Y

    class MutacaoTroca(Mutation):
        def _do(self, problem, X, **kwargs):
            for i in range(len(X)):
                p = list(X[i, 0])
                for _ in range(int(rng.integers(1, 3))):
                    j = int(rng.integers(m))
                    p[j] = trocar_dezena(p[j], rng)
                X[i, 0] = reparar_portfolio(p, rng)
            return X

    class Reparo(Repair):
        def _do(self, problem, X, **kwargs):
            for i in range(len(X)):
                X[i, 0] = reparar_portfolio(X[i, 0], rng)
            return X

    class Duplicatas(ElementwiseDuplicateElimination):
        def is_equal(self, a, b):
            return chave(a.X[0]) == chave(b.X[0])

    alg = NSGA2(pop_size=populacao, sampling=Amostragem(), crossover=CruzamentoSubconjunto(),
                mutation=MutacaoTroca(), repair=Reparo(), eliminate_duplicates=Duplicatas())
    res = minimize(Problema(), alg, get_termination("n_gen", geracoes), seed=seed % (2**31), verbose=False)
    X = res.X if res.X is not None else np.empty((0, 1), dtype=object)
    sols = [list(x[0]) for x in np.atleast_2d(X)]
    return {"solucoes": sols, "F": np.atleast_2d(res.F).tolist() if res.F is not None else [],
            "avaliacoes_mc": aval.avaliacoes}
