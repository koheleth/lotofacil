"""Serviço de importação/validação usado pela CLI e pela interface."""

from __future__ import annotations

from pathlib import Path

from ..core.configuracoes import Config
from ..data.importacao import importar_arquivo
from ..data.repositorio import carregar_historico, conectar, registrar_importacao, versoes
from ..data.validacao import validar


def abrir_banco(cfg: Config):
    return conectar(cfg.caminho(cfg.source.database))


def importar(cfg: Config, arquivo: str | Path | None = None) -> dict:
    caminho = Path(arquivo) if arquivo else cfg.caminho(cfg.source.historical_file)
    if not caminho.exists():
        raise FileNotFoundError(f"arquivo não encontrado: {caminho}")
    imp = importar_arquivo(caminho)
    rel = validar(imp)
    con = abrir_banco(cfg)
    ds, nova = registrar_importacao(con, imp, rel, cfg.caminho("data/processed/raw_snapshots"))
    return {"dataset_id": ds, "nova_versao": nova, "sha256": imp.sha256, "arquivo": str(caminho),
            "linha_cabecalho": imp.linha_cabecalho, "tem_rateio": imp.tem_rateio,
            "declara_ordem_extracao": imp.declara_ordem_extracao, **rel.resumo(),
            "detalhe_rejeitados": rel.rejeitados[:20], "detalhe_datas_incoerentes": rel.datas_incoerentes,
            "detalhe_conflitos": rel.conflitos[:20]}


def historico(cfg: Config, dataset_id: int | None = None):
    return carregar_historico(abrir_banco(cfg), dataset_id)


def listar_versoes(cfg: Config) -> list[dict]:
    return versoes(abrir_banco(cfg))
