"""Configuração centralizada (YAML validado por pydantic) — seção 13."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

RAIZ = Path(__file__).resolve().parents[3]


class Rules(BaseModel):
    """Regras monetárias. Valores em centavos inteiros. 14/15 são variáveis (rateio)."""

    model_config = ConfigDict(frozen=True)
    mode: Literal["fixed_reference", "historical_actual"] = "fixed_reference"
    ticket_cents: int = Field(350, gt=0)
    fixed_prizes_cents: dict[int, int] = Field(default_factory=lambda: {11: 700, 12: 1400, 13: 3500})
    variable_payout_policy: Literal["unknown", "scenario"] = "unknown"
    effective_from: str | None = None
    effective_to: str | None = None
    source: str = "referência de estudo do CLAUDE.md §5.2 — não verificada como vigente"

    @field_validator("fixed_prizes_cents")
    @classmethod
    def _faixas(cls, v: dict[int, int]) -> dict[int, int]:
        for k, c in v.items():
            if int(k) not in (11, 12, 13) or int(c) < 0:
                raise ValueError("prêmios fixos só nas faixas 11–13, em centavos >= 0")
        return {int(k): int(c) for k, c in v.items()}


class PayoutScenario(BaseModel):
    """Cenário HIPOTÉTICO de rateio para 14/15 (nunca contabilidade histórica)."""

    model_config = ConfigDict(frozen=True)
    nome: str
    prize14_cents: int = Field(ge=0)
    prize15_cents: int = Field(ge=0)
    premissas: str = "valores hipotéticos declarados pelo usuário"


class SourceCfg(BaseModel):
    historical_file: str = "data/raw/loto_facil_asloterias_ate_concurso_3843_sorteio.xlsx"
    official_sync_enabled: bool = False
    database: str = "data/processed/lotolab.sqlite"


class BacktestCfg(BaseModel):
    start: int = 1001
    end: int = 3843
    expanding: bool = True
    windows: list[int] = [5, 10, 25, 50, 100, 200, 500]
    random_replicates: int = Field(100, ge=1)
    nested: bool = True
    initial_train: int = 600
    inner_tune: int = 200
    inner_validation: int = 200
    refit_every: int = Field(20, ge=1)
    sizes: list[int] = [2, 4, 6, 10]
    models: list[str] = ["legado"]

    @model_validator(mode="after")
    def _ordem(self) -> BacktestCfg:
        if self.start < 2 or self.end < self.start:
            raise ValueError("backtest: exige 2 <= start <= end")
        return self


class PortfolioCfg(BaseModel):
    sizes: list[int] = [0, 1, 2, 3, 4, 5, 6, 8, 10]
    max_budget_cents: int = Field(3500, ge=0)
    require_unique: bool = True
    real_betting_enabled: Literal[False] = False


class OptimizerCfg(BaseModel):
    method: Literal["nsga2", "greedy", "local", "cpsat"] = "nsga2"
    population: int = Field(64, ge=4)
    generations: int = Field(40, ge=1)
    mc_samples: int = Field(50000, ge=1000)
    exact_finalists: bool = True
    max_finalists: int = 8
    objectives: list[str] = ["coverage14plus", "recovery_fixed", "loss_integral"]
    sizes: list[int] = [2, 4, 6, 10]
    pool_size: int = 1000
    cpsat_time_limit_s: float = 20.0


class ValidationCfg(BaseModel):
    alpha: float = Field(0.05, gt=0, lt=1)
    correction: Literal["holm", "bonferroni", "bh"] = "holm"
    min_review_contests: int = 500
    review_every: int = 100
    predictive_promotion: bool = False
    null_simulations: int = 200
    min_effect_brier: float = 0.0005


class ExecutionCfg(BaseModel):
    batch_size: int = Field(131072, ge=1024)
    max_workers: int = Field(2, ge=1)


class ProspectiveCfg(BaseModel):
    protocolo: str = "P1"
    modelo: str = "nulo-uniforme-disperso"
    jogos: int = Field(2, ge=0)
    budget_cents: int = Field(700, ge=0)
    congelado: bool = True
    janela: int | None = None
    hipotese: str = "controle nulo: retorno fixo esperado = 25,67%"
    metrica: str = "receita fixa média por jogo"
    teste: str = "z unilateral contra a média nula exata, variância nula exata"
    checkpoints: list[int] = [500, 1000, 2000, 5000]
    alfa: float = 0.05
    efeito_minimo_pp: float = 1.0


class Config(BaseModel):
    project: str = "LotoLab"
    profile: str = "default"
    seed: int = 20261202
    mode: Literal["research_simulation"] = "research_simulation"
    source: SourceCfg = SourceCfg()
    rules: Rules = Rules()
    backtest: BacktestCfg = BacktestCfg()
    portfolio: PortfolioCfg = PortfolioCfg()
    optimizer: OptimizerCfg = OptimizerCfg()
    validation: ValidationCfg = ValidationCfg()
    execution: ExecutionCfg = ExecutionCfg()
    prospective: ProspectiveCfg = ProspectiveCfg()
    prospective_protocols: list[ProspectiveCfg] = []

    def protocolos(self) -> list[ProspectiveCfg]:
        return self.prospective_protocols or [self.prospective]

    def hash(self) -> str:
        return hashlib.sha256(json.dumps(self.model_dump(mode="json"), sort_keys=True).encode()).hexdigest()

    def caminho(self, rel: str) -> Path:
        p = Path(rel)
        return p if p.is_absolute() else RAIZ / p


def carregar_config(caminho: str | Path | None = None) -> Config:
    if caminho is None:
        caminho = RAIZ / "configs" / "default.yaml"
    p = Path(caminho)
    if not p.is_absolute() and not p.exists():
        p = RAIZ / p
    dados = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    return Config.model_validate(dados)
