"""CP-SAT (OR-Tools): escolher m jogos de um pool finito maximizando resultados cobertos com 14+ (seção 8.2).

Status informado: ótimo para o pool restrito, factível com gap, ou sem solução. Quando o valor atinge o
limite superior 151·m, o ótimo é GLOBAL (certificado pelo limite), não apenas para o pool.
"""

from __future__ import annotations

from ..core.combinacoes import bola_1


def cobertura_maxima_cpsat(pool: list[int], m: int, limite_s: float = 20.0, min_distancia: int | None = None,
                           seed: int = 0) -> dict:
    from ortools.sat.python import cp_model

    pool = sorted(set(int(p) for p in pool))
    modelo = cp_model.CpModel()
    x = [modelo.NewBoolVar(f"x{j}") for j in range(len(pool))]
    modelo.Add(sum(x) == m)
    cobre: dict[int, list[int]] = {}
    for j, t in enumerate(pool):
        for s in bola_1(t):
            cobre.setdefault(s, []).append(j)
    y = {}
    for s, js in cobre.items():
        v = modelo.NewBoolVar("")
        modelo.AddBoolOr([x[j] for j in js]).OnlyEnforceIf(v)
        y[s] = v
    if min_distancia is not None:
        for a in range(len(pool)):
            for b in range(a + 1, len(pool)):
                if 15 - (pool[a] & pool[b]).bit_count() < min_distancia:
                    modelo.AddBoolOr([x[a].Not(), x[b].Not()])
    modelo.Maximize(sum(y.values()))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = limite_s
    solver.parameters.num_workers = 2
    solver.parameters.random_seed = seed
    st = solver.Solve(modelo)
    nome = solver.StatusName(st)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return {"status": nome, "solucao": None}
    sol = [pool[j] for j in range(len(pool)) if solver.Value(x[j])]
    valor = int(round(solver.ObjectiveValue()))
    limite = int(round(solver.BestObjectiveBound()))
    global_cert = valor == 151 * m
    return {"status": "OTIMO_GLOBAL_CERTIFICADO_PELO_LIMITE_151m" if global_cert else
            ("OTIMO_PARA_POOL_RESTRITO" if st == cp_model.OPTIMAL else "FACTIVEL_COM_GAP"),
            "status_solver": nome, "solucao": sorted(sol), "cobertura": valor, "limite_superior_pool": limite,
            "gap": limite - valor, "pool": len(pool), "tempo_s": solver.WallTime()}
