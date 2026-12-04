"""Persistência SQLite e visão histórica com corte temporal imposto (seções 5.3 e 10.1)."""

from __future__ import annotations

import json
import shutil
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from ..core.bitmask import matrix_from_masks
from .importacao import ResultadoImportacao
from .migracoes import migrar
from .validacao import RelatorioQualidade


def agora() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def conectar(caminho: str | Path) -> sqlite3.Connection:
    p = Path(caminho)
    p.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(p)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA foreign_keys=ON")
    migrar(con)
    return con


def registrar_importacao(con: sqlite3.Connection, imp: ResultadoImportacao, rel: RelatorioQualidade,
                         raw_dir: str | Path | None = None) -> tuple[int, bool]:
    """Cria nova versão da base (ou reutiliza se o mesmo arquivo já foi importado). -> (id, nova?)"""
    ja = con.execute("SELECT id FROM dataset_version WHERE sha256=? AND parser_version=?",
                     (imp.sha256, imp.parser_versao)).fetchone()
    if ja:
        return int(ja[0]), False
    copia = None
    if raw_dir is not None:  # cópia imutável do bruto, nomeada pelo hash
        destino = Path(raw_dir) / f"{imp.sha256[:16]}_{Path(imp.arquivo).name}"
        if not destino.exists():
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(imp.arquivo, destino)
        copia = str(destino)
    resumo = rel.resumo() | {"rejeitados_detalhe": rel.rejeitados[:200], "linha_cabecalho": imp.linha_cabecalho,
                             "aba": imp.aba, "tem_rateio": imp.tem_rateio,
                             "declara_ordem_extracao": imp.declara_ordem_extracao}
    with con:
        cur = con.execute(
            "INSERT INTO dataset_version(source, sha256, imported_at, parser_version, min_contest, max_contest,"
            " quality_status, row_count, report_json, raw_copy) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (imp.arquivo, imp.sha256, agora(), imp.parser_versao, resumo["min_concurso"], resumo["max_concurso"],
             rel.status, imp.linhas_lidas, json.dumps(resumo, ensure_ascii=False), copia))
        ds = int(cur.lastrowid)
        con.executemany("INSERT INTO draw VALUES(?,?,?,?,?)",
                        [(ds, s.concurso, s.data, s.mask, json.dumps(list(s.bolas))) for s in rel.validos])
        con.executemany("INSERT INTO quarantine(dataset_id, contest_id, detail_json) VALUES(?,?,?)",
                        [(ds, c["concurso"], json.dumps(c, default=str)) for c in rel.conflitos])
    return ds, True


def versoes(con: sqlite3.Connection) -> list[dict]:
    cols = ["id", "source", "sha256", "imported_at", "parser_version", "min_contest", "max_contest",
            "quality_status", "row_count"]
    return [dict(zip(cols, r, strict=True)) for r in
            con.execute(f"SELECT {','.join(cols)} FROM dataset_version ORDER BY id")]


@dataclass(frozen=True)
class Historico:
    """Base completa (somente leitura). NÃO deve ser entregue a políticas de previsão."""

    dataset_id: int
    sha256: str
    concursos: np.ndarray  # int64, crescente
    masks: np.ndarray  # uint32
    datas: tuple[str | None, ...]
    bolas: np.ndarray  # (n, 15) ordem de extração

    def __post_init__(self):
        for a in (self.concursos, self.masks, self.bolas):
            a.setflags(write=False)
        if len(self.concursos) and np.any(np.diff(self.concursos) <= 0):
            raise ValueError("concursos devem estar em ordem crescente e únicos")

    def __len__(self) -> int:
        return len(self.concursos)

    def indice(self, concurso: int) -> int:
        i = int(np.searchsorted(self.concursos, concurso))
        if i >= len(self) or self.concursos[i] != concurso:
            raise KeyError(f"concurso {concurso} ausente")
        return i

    def antes_de(self, alvo: int) -> HistoryView:
        """Visão imutável com todos os concursos de ID < alvo (cópia; o futuro não é acessível)."""
        n = int(np.searchsorted(self.concursos, alvo, side="left"))
        return HistoryView(alvo, self.concursos[:n].copy(), self.masks[:n].copy())

    def resultado(self, concurso: int) -> int:
        return int(self.masks[self.indice(concurso)])

    def matriz(self) -> np.ndarray:
        return matrix_from_masks(self.masks)

    def com_alteracao(self, a_partir: int, novas_masks: np.ndarray) -> Historico:
        """Cópia com resultados >= a_partir substituídos (usada nos testes de vazamento)."""
        m = self.masks.copy()
        i = int(np.searchsorted(self.concursos, a_partir))
        m[i:] = novas_masks[: len(m) - i]
        return Historico(self.dataset_id, "alterado", self.concursos.copy(), m, self.datas, self.bolas.copy())


class HistoryView:
    """Histórico disponível antes do concurso-alvo. Arrays são cópias somente leitura."""

    __slots__ = ("alvo", "_concursos", "_masks", "_mat")

    def __init__(self, alvo: int, concursos: np.ndarray, masks: np.ndarray):
        if len(concursos) and int(concursos.max()) >= alvo:
            raise AssertionError("vazamento: histórico contém concurso >= alvo")
        concursos.setflags(write=False)
        masks.setflags(write=False)
        self.alvo = int(alvo)
        self._concursos, self._masks = concursos, masks
        self._mat = None

    @property
    def concursos(self) -> np.ndarray:
        return self._concursos

    @property
    def masks(self) -> np.ndarray:
        return self._masks

    @property
    def train_end(self) -> int:
        return int(self._concursos[-1]) if len(self._concursos) else 0

    def __len__(self) -> int:
        return len(self._concursos)

    def matriz(self) -> np.ndarray:
        if self._mat is None:
            m = matrix_from_masks(self._masks)
            m.setflags(write=False)
            self._mat = m
        return self._mat


def carregar_historico(con: sqlite3.Connection, dataset_id: int | None = None) -> Historico:
    if dataset_id is None:
        r = con.execute("SELECT MAX(id) FROM dataset_version").fetchone()
        if r is None or r[0] is None:
            raise LookupError("nenhuma base importada — rode `python -m lotolab import`")
        dataset_id = int(r[0])
    sha = con.execute("SELECT sha256 FROM dataset_version WHERE id=?", (dataset_id,)).fetchone()[0]
    linhas = con.execute("SELECT contest_id, draw_date, mask, ordered_balls_json FROM draw WHERE dataset_id=?"
                         " ORDER BY contest_id", (dataset_id,)).fetchall()
    return Historico(
        dataset_id=dataset_id, sha256=sha,
        concursos=np.array([r[0] for r in linhas], dtype=np.int64),
        masks=np.array([r[2] for r in linhas], dtype=np.uint32),
        datas=tuple(r[1] for r in linhas),
        bolas=np.array([json.loads(r[3]) for r in linhas], dtype=np.int8).reshape(-1, 15),
    )
