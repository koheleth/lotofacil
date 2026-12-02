"""Migrações versionadas do SQLite (seção 5.3)."""

from __future__ import annotations

import sqlite3

MIGRACOES: list[tuple[int, str]] = [
    (1, """
CREATE TABLE dataset_version(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  source TEXT NOT NULL, sha256 TEXT NOT NULL, imported_at TEXT NOT NULL,
  parser_version TEXT NOT NULL, min_contest INTEGER, max_contest INTEGER,
  quality_status TEXT NOT NULL, row_count INTEGER, report_json TEXT,
  raw_copy TEXT
);
CREATE TABLE draw(
  dataset_id INTEGER NOT NULL REFERENCES dataset_version(id),
  contest_id INTEGER NOT NULL CHECK(contest_id > 0),
  draw_date TEXT,
  mask INTEGER NOT NULL CHECK(mask >= 0 AND mask < 33554432),
  ordered_balls_json TEXT NOT NULL,
  PRIMARY KEY(dataset_id, contest_id)
);
CREATE TABLE quarantine(
  dataset_id INTEGER NOT NULL REFERENCES dataset_version(id),
  contest_id INTEGER NOT NULL, detail_json TEXT NOT NULL, resolved INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE rule_version(
  id INTEGER PRIMARY KEY AUTOINCREMENT, effective_from TEXT, effective_to TEXT,
  price_cents INTEGER NOT NULL CHECK(price_cents > 0), fixed_prizes_json TEXT NOT NULL,
  source TEXT NOT NULL, verified_at TEXT
);
CREATE TABLE payout(
  dataset_id INTEGER NOT NULL, contest_id INTEGER NOT NULL, hits INTEGER NOT NULL CHECK(hits BETWEEN 11 AND 15),
  prize_cents INTEGER, winners INTEGER, source TEXT NOT NULL, observed_at TEXT,
  PRIMARY KEY(dataset_id, contest_id, hits)
);
CREATE TABLE model_version(
  id TEXT PRIMARY KEY, family TEXT NOT NULL, code_hash TEXT NOT NULL, parameters_json TEXT NOT NULL,
  feature_schema TEXT, status TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE experiment(
  id TEXT PRIMARY KEY, kind TEXT NOT NULL, config_hash TEXT NOT NULL, dataset_hash TEXT, code_hash TEXT,
  seed INTEGER, mode TEXT, split TEXT, status TEXT NOT NULL, started_at TEXT NOT NULL, finished_at TEXT,
  artifact_dir TEXT, summary_json TEXT
);
CREATE TABLE forecast(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  experiment_id TEXT NOT NULL, model_version TEXT NOT NULL, target_contest INTEGER NOT NULL,
  train_end INTEGER NOT NULL, portfolio_hash TEXT NOT NULL, predicted_at TEXT NOT NULL,
  is_prospective INTEGER NOT NULL, budget_cents INTEGER NOT NULL, metadata_json TEXT,
  CHECK(train_end < target_contest),
  UNIQUE(experiment_id, model_version, target_contest)
);
CREATE TABLE forecast_ticket(
  forecast_id INTEGER NOT NULL REFERENCES forecast(id), ticket_index INTEGER NOT NULL, mask INTEGER NOT NULL,
  PRIMARY KEY(forecast_id, ticket_index), UNIQUE(forecast_id, mask)
);
CREATE TABLE evaluation(
  forecast_id INTEGER PRIMARY KEY REFERENCES forecast(id), actual_contest INTEGER NOT NULL,
  hits_counts_json TEXT NOT NULL, fixed_revenue_cents INTEGER NOT NULL, variable_revenue_cents INTEGER,
  cost_cents INTEGER NOT NULL, complete_payout INTEGER NOT NULL, metrics_json TEXT, evaluated_at TEXT NOT NULL
);
CREATE TABLE model_decision(
  id INTEGER PRIMARY KEY AUTOINCREMENT, experiment_id TEXT NOT NULL, decision_at_contest INTEGER NOT NULL,
  champion TEXT NOT NULL, challenger TEXT NOT NULL, metric TEXT NOT NULL, effect REAL, uncertainty TEXT,
  correction TEXT, decision TEXT NOT NULL, reason TEXT NOT NULL, decided_at TEXT NOT NULL
);
CREATE INDEX idx_forecast_target ON forecast(target_contest);
CREATE INDEX idx_experiment_kind ON experiment(kind, started_at);
-- previsões registradas são imutáveis
CREATE TRIGGER forecast_imutavel BEFORE UPDATE ON forecast BEGIN
  SELECT RAISE(ABORT, 'previsão registrada é imutável; crie nova versão');
END;
CREATE TRIGGER forecast_ticket_imutavel BEFORE UPDATE ON forecast_ticket BEGIN
  SELECT RAISE(ABORT, 'previsão registrada é imutável');
END;
CREATE TRIGGER forecast_sem_delete BEFORE DELETE ON forecast BEGIN
  SELECT RAISE(ABORT, 'previsão registrada não pode ser apagada');
END;
"""),
    (2, """
CREATE TABLE protocol(
  id TEXT PRIMARY KEY, definition_hash TEXT NOT NULL, definition_json TEXT NOT NULL,
  registered_at TEXT NOT NULL, first_target INTEGER NOT NULL
);
CREATE TRIGGER protocol_imutavel BEFORE UPDATE ON protocol BEGIN
  SELECT RAISE(ABORT, 'protocolo registrado é imutável; crie um novo ID');
END;
CREATE TRIGGER protocol_sem_delete BEFORE DELETE ON protocol BEGIN
  SELECT RAISE(ABORT, 'protocolo registrado não pode ser apagado');
END;
CREATE TABLE payout_import(
  id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT NOT NULL, sha256 TEXT NOT NULL UNIQUE,
  imported_at TEXT NOT NULL, rows INTEGER NOT NULL
);
CREATE TABLE contest_sales(
  payout_import_id INTEGER NOT NULL, contest_id INTEGER NOT NULL, sales_cents INTEGER,
  PRIMARY KEY(payout_import_id, contest_id)
);
"""),
]


def migrar(con: sqlite3.Connection) -> int:
    con.execute("CREATE TABLE IF NOT EXISTS schema_version(version INTEGER PRIMARY KEY, applied_at TEXT)")
    atual = con.execute("SELECT COALESCE(MAX(version), 0) FROM schema_version").fetchone()[0]
    for v, sql in MIGRACOES:
        if v > atual:
            with con:
                con.executescript(sql)
                con.execute("INSERT INTO schema_version VALUES(?, datetime('now'))", (v,))
            atual = v
    return atual
