"""Serviço da pesquisa estatística (Fase 3)."""

from __future__ import annotations

from ..auditoria.manifesto import Execucao
from ..auditoria.registro_experimentos import registrar
from ..auditoria.relatorios import relatorio_estatistica
from ..core.configuracoes import Config
from ..estatistica.pesquisa import executar_pesquisa
from .importar import abrir_banco, historico


def executar_estatistica(cfg: Config, reps: int | None = None, inicio: int | None = None, fim: int | None = None,
                         progresso=None, cancelar=None) -> dict:
    h = historico(cfg)
    sel = (h.concursos >= (inicio or 1)) & (h.concursos <= (fim or int(h.concursos[-1])))
    mat = h.matriz()[sel]
    bolas = h.bolas[sel].astype(int)
    reps = reps or cfg.validation.null_simulations
    ex = Execucao("estatistica", cfg, extra={"dataset_sha256": h.sha256, "concursos": int(sel.sum()),
                                             "simulacoes_nulas": reps,
                                             "rotulo": "exploratório retrospectivo (histórico já examinado)"})
    try:
        r = executar_pesquisa(mat, bolas, reps, cfg.seed, cfg.validation.alpha, progresso, cancelar)
        r["concursos"] = int(sel.sum())
        (ex.dir / "report.md").write_text(relatorio_estatistica(r), encoding="utf-8")
        ex.finalizar("ok", r)
        registrar(abrir_banco(cfg), ex, h.sha256, "historico completo",
                  {"rejeicoes_holm": sum(x["rejeita_nulo_holm"] for x in r["hipoteses"])})
        return {"id": ex.id, "dir": str(ex.dir), **r}
    except BaseException as e:
        ex.finalizar("erro", erro=repr(e))
        raise
