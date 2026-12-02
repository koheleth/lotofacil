"""Registro prospectivo imutável e avaliação posterior (seção 10.5). Simulação apenas."""

from __future__ import annotations

import json
import sqlite3

import numpy as np

from ..backtesting.walk_forward import hash_portfolio
from ..core.bitmask import fmt, popcount
from ..core.configuracoes import Config
from ..core.sementes import rng_derivado
from ..data.repositorio import agora
from ..financeiro.regras import tabela_fixa, validate_portfolio
from ..otimizacao.templates import aplicar_ranking, templates_legado
from .importar import abrir_banco, historico

MODELOS = {"nulo-uniforme-disperso": ("Disperso", "Neutro"), "nulo-uniforme-hibrido": ("Hibrido", "Neutro")}


class NaoProspectivo(ValueError):
    pass


def gerar_portfolio(modelo: str, alvo: int, m: int, seed: int) -> np.ndarray:
    est, crit = MODELOS[modelo]
    if crit != "Neutro":
        raise ValueError("somente modelos do motor uniforme estão aprovados para registro prospectivo")
    rank = np.argsort(rng_derivado(seed, "prospectivo", modelo, alvo).random(25))
    return aplicar_ranking(templates_legado()[est][:m], rank)


def registrar_prospectivo(cfg: Config, con: sqlite3.Connection | None = None) -> dict:
    p = cfg.prospective
    if p.budget_cents < p.jogos * cfg.rules.ticket_cents:
        raise ValueError("orçamento simulado insuficiente para o nº de jogos do protocolo")
    con = con or abrir_banco(cfg)
    h = historico(cfg)
    ultimo = int(h.concursos[-1])
    alvo = ultimo + 1
    exp_id = f"prospectivo-{p.protocolo}"
    ja = con.execute("SELECT id, predicted_at, portfolio_hash FROM forecast WHERE experiment_id=? AND model_version=?"
                     " AND target_contest=?", (exp_id, p.modelo, alvo)).fetchone()
    if ja:
        return {"forecast_id": ja[0], "alvo": alvo, "registrado_em": ja[1], "hash": ja[2], "novo": False}
    t = gerar_portfolio(p.modelo, alvo, p.jogos, cfg.seed)
    validate_portfolio(t.tolist(), p.budget_cents, cfg.rules)
    meta = {"protocolo": p.model_dump(), "dataset_sha256": h.sha256, "ultimo_conhecido": ultimo,
            "seed": cfg.seed, "regras": cfg.rules.model_dump(mode="json"),
            "anterioridade": "timestamp local; data/hora oficial do sorteio não verificada automaticamente",
            "simulacao": True, "jogos_txt": [fmt(x) for x in t]}
    with con:
        cur = con.execute("INSERT INTO forecast(experiment_id, model_version, target_contest, train_end, portfolio_hash,"
                          " predicted_at, is_prospective, budget_cents, metadata_json) VALUES(?,?,?,?,?,?,?,?,?)",
                          (exp_id, p.modelo, alvo, ultimo, hash_portfolio(t.tolist()), agora(), 1, p.budget_cents,
                           json.dumps(meta, ensure_ascii=False)))
        fid = cur.lastrowid
        con.executemany("INSERT INTO forecast_ticket VALUES(?,?,?)", [(fid, i, int(x)) for i, x in enumerate(t)])
    return {"forecast_id": fid, "alvo": alvo, "registrado_em": con.execute("SELECT predicted_at FROM forecast WHERE id=?", (fid,)).fetchone()[0], "hash": hash_portfolio(t.tolist()),
            "jogos": meta["jogos_txt"], "novo": True}


def avaliar_prospectivo(cfg: Config, concurso: int, con: sqlite3.Connection | None = None) -> list[dict]:
    con = con or abrir_banco(cfg)
    h = historico(cfg)
    if concurso not in set(h.concursos.tolist()):
        raise LookupError(f"resultado do concurso {concurso} ainda não importado")
    sorteio = np.uint32(h.resultado(concurso))
    fixa = tabela_fixa(cfg.rules)
    out = []
    for fid, modelo, _orcamento in con.execute("SELECT id, model_version, budget_cents FROM forecast WHERE"
                                           " target_contest=? AND is_prospective=1", (concurso,)).fetchall():
        ja = con.execute("SELECT hits_counts_json, fixed_revenue_cents FROM evaluation WHERE forecast_id=?",
                         (fid,)).fetchone()
        if ja:
            out.append({"forecast_id": fid, "modelo": modelo, "faixas": json.loads(ja[0]), "receita_fixa_cents": ja[1],
                        "nova": False})
            continue
        t = np.array([r[0] for r in con.execute("SELECT mask FROM forecast_ticket WHERE forecast_id=? ORDER BY "
                                                "ticket_index", (fid,))], dtype=np.uint32)
        hh = popcount(t & sorteio).astype(np.int64)
        faixas = {str(k): int((hh == k).sum()) for k in range(11, 16)}
        receita = int(fixa[hh].sum())
        custo = len(t) * cfg.rules.ticket_cents
        completo = int(faixas["14"] + faixas["15"] == 0)
        with con:
            con.execute("INSERT INTO evaluation VALUES(?,?,?,?,?,?,?,?,?)",
                        (fid, concurso, json.dumps(faixas), receita, None, custo, completo,
                         json.dumps({"pontos": hh.tolist(), "saldo_parcial_cents": receita - custo}), agora()))
        out.append({"forecast_id": fid, "modelo": modelo, "faixas": faixas, "pontos": hh.tolist(),
                    "receita_fixa_cents": receita, "custo_cents": custo, "rateio_completo": bool(completo),
                    "nova": True})
    return out
