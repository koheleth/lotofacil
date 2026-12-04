"""Protocolos prospectivos congelados, registro imutável de previsões e análise nos checkpoints (seção 10.5).

Simulação apenas: nada é comprado ou enviado. Cada protocolo é gravado na tabela ``protocol`` (imutável) com o
hash da definição na primeira vez em que é usado; uma definição diferente com o mesmo ID é recusada.
"""

from __future__ import annotations

import hashlib
import json
import math
import sqlite3
from fractions import Fraction

import numpy as np

from ..backtesting.walk_forward import hash_portfolio
from ..core.bitmask import fmt, masks_from_indices, popcount
from ..core.combinacoes import D
from ..core.configuracoes import Config, ProspectiveCfg
from ..core.probabilidades import contagem_pontos
from ..core.sementes import rng_derivado
from ..data.repositorio import Historico, agora
from ..financeiro.regras import tabela_fixa, validate_portfolio
from ..otimizacao.templates import aplicar_ranking, templates_legado
from .importar import abrir_banco, historico

MODELOS_NULOS = {"nulo-uniforme-disperso": "Disperso", "nulo-uniforme-hibrido": "Hibrido"}


class ProtocoloAlterado(ValueError):
    pass


def definicao(p: ProspectiveCfg) -> dict:
    return p.model_dump(mode="json")


def hash_definicao(p: ProspectiveCfg) -> str:
    return hashlib.sha256(json.dumps(definicao(p), sort_keys=True).encode()).hexdigest()


def registrar_protocolo(con: sqlite3.Connection, p: ProspectiveCfg, primeiro_alvo: int) -> dict:
    h = hash_definicao(p)
    ja = con.execute("SELECT definition_hash, registered_at, first_target FROM protocol WHERE id=?",
                     (p.protocolo,)).fetchone()
    if ja:
        if ja[0] != h:
            raise ProtocoloAlterado(f"protocolo {p.protocolo} já registrado com outra definição (hash {ja[0][:12]}); "
                                    "protocolos são imutáveis — use um novo ID")
        return {"id": p.protocolo, "hash": h, "registrado_em": ja[1], "primeiro_alvo": ja[2], "novo": False}
    with con:
        con.execute("INSERT INTO protocol VALUES(?,?,?,?,?)",
                    (p.protocolo, h, json.dumps(definicao(p), ensure_ascii=False), agora(), primeiro_alvo))
    return {"id": p.protocolo, "hash": h, "registrado_em": agora(), "primeiro_alvo": primeiro_alvo, "novo": True}


def gerar_portfolio(p: ProspectiveCfg, h: Historico, alvo: int, seed: int) -> np.ndarray:
    """Gera os jogos SÓ com concursos < alvo (HistoryView)."""
    view = h.antes_de(alvo)
    desempate = rng_derivado(seed, "prospectivo", p.protocolo, alvo).random(25)
    if p.modelo in MODELOS_NULOS:
        rank = np.argsort(desempate)
        return aplicar_ranking(templates_legado()[MODELOS_NULOS[p.modelo]][: p.jogos], rank)
    if p.modelo == "quentes-janela":
        if p.jogos != 1 or not p.janela:
            raise ValueError("quentes-janela exige jogos=1 e janela definida")
        cont = view.matriz()[-p.janela:].sum(axis=0)
        top = np.lexsort((desempate, -cont))[:15]
        return np.array([masks_from_indices(top)], dtype=np.uint32)
    raise ValueError(f"modelo prospectivo desconhecido: {p.modelo}")


def _registrar_um(con, cfg: Config, p: ProspectiveCfg, h: Historico) -> dict:
    ultimo = int(h.concursos[-1])
    alvo = ultimo + 1
    if p.budget_cents < p.jogos * cfg.rules.ticket_cents:
        raise ValueError(f"{p.protocolo}: orçamento simulado insuficiente")
    prot = registrar_protocolo(con, p, alvo)
    exp_id = f"prospectivo-{p.protocolo}"
    ja = con.execute("SELECT id, predicted_at, portfolio_hash FROM forecast WHERE experiment_id=? AND model_version=?"
                     " AND target_contest=?", (exp_id, p.modelo, alvo)).fetchone()
    if ja:
        return {"protocolo": p.protocolo, "forecast_id": ja[0], "alvo": alvo, "registrado_em": ja[1], "hash": ja[2],
                "novo": False}
    t = gerar_portfolio(p, h, alvo, cfg.seed)
    validate_portfolio(t.tolist(), p.budget_cents, cfg.rules)
    meta = {"protocolo": definicao(p), "protocolo_hash": prot["hash"], "dataset_sha256": h.sha256,
            "ultimo_conhecido": ultimo, "seed": cfg.seed, "regras": cfg.rules.model_dump(mode="json"),
            "anterioridade": "timestamp local; data/hora oficial do sorteio não verificada automaticamente",
            "simulacao": True, "jogos_txt": [fmt(x) for x in t]}
    momento = agora()
    with con:
        cur = con.execute("INSERT INTO forecast(experiment_id, model_version, target_contest, train_end, portfolio_hash,"
                          " predicted_at, is_prospective, budget_cents, metadata_json) VALUES(?,?,?,?,?,?,?,?,?)",
                          (exp_id, p.modelo, alvo, ultimo, hash_portfolio(t.tolist()), momento, 1, p.budget_cents,
                           json.dumps(meta, ensure_ascii=False)))
        fid = cur.lastrowid
        con.executemany("INSERT INTO forecast_ticket VALUES(?,?,?)", [(fid, i, int(x)) for i, x in enumerate(t)])
    return {"protocolo": p.protocolo, "forecast_id": fid, "alvo": alvo, "registrado_em": momento,
            "hash": hash_portfolio(t.tolist()), "jogos": meta["jogos_txt"], "novo": True}


def registrar_prospectivo(cfg: Config, con: sqlite3.Connection | None = None,
                          protocolo: str | None = None) -> list[dict] | dict:
    con = con or abrir_banco(cfg)
    h = historico(cfg)
    prots = [p for p in cfg.protocolos() if protocolo is None or p.protocolo == protocolo]
    if not prots:
        raise ValueError(f"protocolo {protocolo} não está na configuração")
    out = [_registrar_um(con, cfg, p, h) for p in prots]
    return out[0] if len(out) == 1 and protocolo is None and not cfg.prospective_protocols else out


def avaliar_prospectivo(cfg: Config, concurso: int, con: sqlite3.Connection | None = None) -> list[dict]:
    con = con or abrir_banco(cfg)
    h = historico(cfg)
    if concurso not in set(h.concursos.tolist()):
        raise LookupError(f"resultado do concurso {concurso} ainda não importado")
    sorteio = np.uint32(h.resultado(concurso))
    fixa = tabela_fixa(cfg.rules)
    out = []
    for fid, exp, modelo in con.execute("SELECT id, experiment_id, model_version FROM forecast WHERE"
                                        " target_contest=? AND is_prospective=1", (concurso,)).fetchall():
        ja = con.execute("SELECT hits_counts_json, fixed_revenue_cents FROM evaluation WHERE forecast_id=?",
                         (fid,)).fetchone()
        if ja:
            out.append({"forecast_id": fid, "protocolo": exp, "modelo": modelo, "faixas": json.loads(ja[0]),
                        "receita_fixa_cents": ja[1], "nova": False})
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
        out.append({"forecast_id": fid, "protocolo": exp, "modelo": modelo, "faixas": faixas, "pontos": hh.tolist(),
                    "receita_fixa_cents": receita, "custo_cents": custo, "rateio_completo": bool(completo),
                    "nova": True})
    return out


def momentos_nulos_por_jogo(cfg: Config) -> tuple[float, float]:
    """Média e desvio-padrão EXATOS da receita fixa de UM jogo sob uniformidade (centavos)."""
    pr = cfg.rules.fixed_prizes_cents
    e1 = Fraction(sum(contagem_pontos(k) * v for k, v in pr.items()), D)
    e2 = Fraction(sum(contagem_pontos(k) * v * v for k, v in pr.items()), D)
    return float(e1), math.sqrt(float(e2 - e1 * e1))


def analisar_protocolo(cfg: Config, protocolo: str, con: sqlite3.Connection | None = None) -> dict:
    """Análise conforme o protocolo: teste só nos checkpoints pré-registrados (protocolo de 1 jogo por concurso).

    Para m jogos por concurso, a variância nula por concurso depende da estrutura; aqui a estatística z é
    calculada para protocolos de 1 jogo (P2). Para os demais, só o acumulado descritivo é reportado.
    """
    con = con or abrir_banco(cfg)
    row = con.execute("SELECT definition_json, definition_hash, registered_at, first_target FROM protocol WHERE id=?",
                      (protocolo,)).fetchone()
    if row is None:
        raise LookupError(f"protocolo {protocolo} não registrado")
    p = ProspectiveCfg.model_validate(json.loads(row[0]))
    linhas = con.execute("SELECT f.target_contest, e.fixed_revenue_cents, e.cost_cents FROM forecast f JOIN evaluation e"
                         " ON e.forecast_id=f.id WHERE f.experiment_id=? ORDER BY f.target_contest",
                         (f"prospectivo-{protocolo}",)).fetchall()
    n = len(linhas)
    receita = np.array([r[1] for r in linhas], dtype=float)
    custo = int(sum(r[2] for r in linhas))
    mu0, sd0 = momentos_nulos_por_jogo(cfg)
    out = {"protocolo": protocolo, "hash": row[1], "registrado_em": row[2], "primeiro_alvo": row[3],
           "hipotese": p.hipotese, "avaliados": n, "custo_cents": custo, "receita_fixa_cents": int(receita.sum()),
           "retorno_fixo": (receita.sum() / custo) if custo else None,
           "retorno_nulo": mu0 / cfg.rules.ticket_cents, "checkpoints": p.checkpoints,
           "alfa_por_checkpoint": p.alfa / len(p.checkpoints)}
    if p.jogos == 1:
        z_crit = _z_critico(out["alfa_por_checkpoint"])
        out["efeito_minimo_detectavel_pp"] = (100 * z_crit * sd0 / math.sqrt(n) / cfg.rules.ticket_cents) if n else None
        out["concursos_para_detectar_efeito_minimo"] = math.ceil(
            (z_crit * sd0 / (p.efeito_minimo_pp / 100 * cfg.rules.ticket_cents)) ** 2)
        alcancados = [c for c in p.checkpoints if n >= c]
        if alcancados:
            c = alcancados[-1]
            m = receita[:c].mean()
            z = (m - mu0) / (sd0 / math.sqrt(c))
            from scipy.stats import norm
            pv = float(norm.sf(z))
            out["analise"] = {"checkpoint": c, "media_cents": float(m), "z": float(z), "p_unilateral": pv,
                              "rejeita_nulo": bool(pv < out["alfa_por_checkpoint"])}
        else:
            out["analise"] = None
            out["status"] = f"acumulando: próximo checkpoint em {p.checkpoints[0]} concursos avaliados (sem teste antes)"
    return out


def _z_critico(alfa: float) -> float:
    from scipy.stats import norm
    return float(norm.isf(alfa))
