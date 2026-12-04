"""Pastas de execução imutáveis, manifesto com hashes e log estruturado (seções 13 e 15)."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import platform
import subprocess
import sys
import time
from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path

import yaml

from .. import __version__
from ..core.configuracoes import RAIZ, Config

PACOTES = ["numpy", "pandas", "scipy", "openpyxl", "pydantic", "PyYAML", "pymoo", "ortools", "scikit-learn",
           "streamlit", "plotly", "pyarrow"]


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_arquivo(p: str | Path) -> str:
    return sha256_bytes(Path(p).read_bytes())


def hash_codigo() -> str:
    """Hash do código-fonte do pacote (independe do Git)."""
    h = hashlib.sha256()
    base = Path(__file__).resolve().parents[1]
    for f in sorted(base.rglob("*.py")):
        h.update(str(f.relative_to(base)).encode())
        h.update(f.read_bytes())
    return h.hexdigest()


def revisao_git() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=RAIZ, capture_output=True, text=True,
                              timeout=5).stdout.strip() or None
    except Exception:
        return None


def versoes() -> dict:
    out = {"python": sys.version.split()[0], "lotolab": __version__}
    for p in PACOTES:
        try:
            out[p] = metadata.version(p)
        except metadata.PackageNotFoundError:
            out[p] = None
    return out


def ambiente() -> dict:
    return {"plataforma": platform.platform(), "processador": platform.processor() or platform.machine(),
            "cpus": os.cpu_count()}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        d = {"t": datetime.now(UTC).isoformat(timespec="milliseconds"), "nivel": record.levelname,
             "msg": record.getMessage()}
        if isinstance(record.args, dict):
            d.update(record.args)
        extra = getattr(record, "dados", None)
        if extra:
            d.update(extra)
        return json.dumps(d, ensure_ascii=False, default=str)


class Execucao:
    """Uma execução = pasta nova em outputs/<id>/ (nunca sobrescrita)."""

    def __init__(self, tipo: str, cfg: Config, saida: str | Path | None = None, extra: dict | None = None):
        self.tipo, self.cfg = tipo, cfg
        self.inicio = time.time()
        carimbo = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        self.id = f"{carimbo}_{tipo}_{cfg.hash()[:8]}"
        base = Path(saida) if saida else RAIZ / "outputs"
        d = base / self.id
        n = 1
        while d.exists():
            n += 1
            d = base / f"{self.id}-{n}"
        self.id = d.name
        d.mkdir(parents=True)
        self.dir = d
        (d / "config.resolved.yaml").write_text(yaml.safe_dump(cfg.model_dump(mode="json"), sort_keys=False,
                                                               allow_unicode=True), encoding="utf-8")
        self.manifesto = {
            "id": self.id, "tipo": tipo, "status": "running",
            "iniciado_em": datetime.now(UTC).isoformat(timespec="seconds"),
            "config_hash": cfg.hash(), "seed": cfg.seed, "modo": cfg.mode, "perfil": cfg.profile,
            "regras": cfg.rules.model_dump(mode="json"), "codigo_hash": hash_codigo(), "git": revisao_git(),
            "versoes": versoes(), "ambiente": ambiente(), **(extra or {}),
        }
        self._gravar_manifesto()
        self.log = logging.getLogger(f"lotolab.{self.id}")
        self.log.setLevel(logging.INFO)
        self.log.propagate = False
        fh = logging.FileHandler(d / "run.log", encoding="utf-8")
        fh.setFormatter(JsonFormatter())
        self.log.addHandler(fh)
        self._fh = fh
        self.evento("inicio", tipo=tipo)

    def evento(self, msg: str, **dados) -> None:
        self.log.info(msg, extra={"dados": dados})

    def _gravar_manifesto(self) -> None:
        (self.dir / "manifest.json").write_text(json.dumps(self.manifesto, indent=2, ensure_ascii=False,
                                                           default=str), encoding="utf-8")

    def gravar_json(self, nome: str, obj) -> Path:
        p = self.dir / nome
        p.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
        return p

    def finalizar(self, status: str = "ok", metricas: dict | None = None, erro: str | None = None) -> None:
        if metricas is not None:
            self.gravar_json("metrics.json", metricas)
        self.manifesto.update(status=status, erro=erro,
                              finalizado_em=datetime.now(UTC).isoformat(timespec="seconds"),
                              duracao_s=round(time.time() - self.inicio, 3))
        self.evento("fim", status=status, duracao_s=self.manifesto["duracao_s"])
        self.manifesto["arquivos"] = {f.name: sha256_arquivo(f) for f in sorted(self.dir.iterdir())
                                      if f.is_file() and f.name not in ("manifest.json",)}
        self._gravar_manifesto()
        self.log.removeHandler(self._fh)
        self._fh.close()
