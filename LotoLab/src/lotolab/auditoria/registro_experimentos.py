"""Catálogo de experimentos no SQLite (metadados; artefatos volumosos ficam em outputs/)."""

from __future__ import annotations

import json
import sqlite3

from .manifesto import Execucao


def registrar(con: sqlite3.Connection, ex: Execucao, dataset_hash: str | None, split: str | None = None,
              resumo: dict | None = None) -> None:
    m = ex.manifesto
    with con:
        con.execute(
            "INSERT OR REPLACE INTO experiment(id, kind, config_hash, dataset_hash, code_hash, seed, mode, split,"
            " status, started_at, finished_at, artifact_dir, summary_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (ex.id, ex.tipo, m["config_hash"], dataset_hash, m["codigo_hash"], m["seed"], m["modo"], split,
             m["status"], m["iniciado_em"], m.get("finalizado_em"), str(ex.dir),
             json.dumps(resumo or {}, ensure_ascii=False, default=str)))


def listar(con: sqlite3.Connection, tipo: str | None = None) -> list[dict]:
    cols = ["id", "kind", "status", "started_at", "finished_at", "artifact_dir", "summary_json"]
    sql = f"SELECT {','.join(cols)} FROM experiment"
    args: tuple = ()
    if tipo:
        sql += " WHERE kind=?"
        args = (tipo,)
    sql += " ORDER BY started_at DESC"
    return [dict(zip(cols, r, strict=True)) for r in con.execute(sql, args)]
