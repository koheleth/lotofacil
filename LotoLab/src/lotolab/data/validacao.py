"""Validação e relatório de qualidade da base (seção 5.1)."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ..core.bitmask import MascaraInvalida, encode
from .importacao import LinhaSorteio, ResultadoImportacao


@dataclass
class Sorteio:
    concurso: int
    data: str | None  # ISO
    mask: int
    bolas: tuple[int, ...]


@dataclass
class RelatorioQualidade:
    validos: list[Sorteio] = field(default_factory=list)
    rejeitados: list[dict] = field(default_factory=list)
    duplicatas_identicas: list[int] = field(default_factory=list)
    conflitos: list[dict] = field(default_factory=list)  # quarentena
    lacunas: list[tuple[int, int]] = field(default_factory=list)
    datas_incoerentes: list[dict] = field(default_factory=list)
    status: str = "ok"

    def resumo(self) -> dict:
        ids = [s.concurso for s in self.validos]
        freq = frequencias(self.validos) if self.validos else []
        return {
            "status": self.status,
            "concursos_validos": len(self.validos),
            "min_concurso": min(ids) if ids else None,
            "max_concurso": max(ids) if ids else None,
            "primeira_data": self.validos[0].data if self.validos else None,
            "ultima_data": self.validos[-1].data if self.validos else None,
            "ocorrencias_dezenas": int(sum(freq)) if self.validos else 0,
            "frequencias": [int(x) for x in freq],
            "rejeitados": len(self.rejeitados),
            "duplicatas_identicas": len(self.duplicatas_identicas),
            "conflitos_quarentena": len(self.conflitos),
            "lacunas": [list(x) for x in self.lacunas],
            "datas_incoerentes": len(self.datas_incoerentes),
        }


def frequencias(sorteios: list[Sorteio]) -> np.ndarray:
    f = np.zeros(25, dtype=np.int64)
    for s in sorteios:
        for b in s.bolas:
            f[b - 1] += 1
    return f


def validar(imp: ResultadoImportacao | list[LinhaSorteio]) -> RelatorioQualidade:
    linhas = imp.linhas if isinstance(imp, ResultadoImportacao) else imp
    rel = RelatorioQualidade()
    if isinstance(imp, ResultadoImportacao):
        rel.rejeitados.extend(imp.erros)
    por_id: dict[int, Sorteio] = {}
    for ln in linhas:
        if ln.concurso <= 0:
            rel.rejeitados.append({"linha": ln.linha_origem, "erro": f"concurso inválido {ln.concurso}"})
            continue
        try:
            mask = encode(ln.bolas)
        except MascaraInvalida as e:
            rel.rejeitados.append({"linha": ln.linha_origem, "concurso": ln.concurso, "erro": str(e)})
            continue
        s = Sorteio(ln.concurso, ln.data.isoformat() if ln.data else None, mask, tuple(ln.bolas))
        if ln.concurso in por_id:
            anterior = por_id[ln.concurso]
            if (anterior.mask, anterior.data, anterior.bolas) == (s.mask, s.data, s.bolas):
                rel.duplicatas_identicas.append(ln.concurso)  # idempotente
            else:
                rel.conflitos.append({"concurso": ln.concurso, "existente": anterior.__dict__, "novo": s.__dict__})
            continue
        por_id[ln.concurso] = s
    conflitantes = {c["concurso"] for c in rel.conflitos}
    for c in conflitantes:  # conflito: concurso inteiro vai para quarentena
        por_id.pop(c, None)
    rel.validos = [por_id[k] for k in sorted(por_id)]
    ids = [s.concurso for s in rel.validos]
    for a, b in zip(ids, ids[1:], strict=False):
        if b != a + 1:
            rel.lacunas.append((a + 1, b - 1))
    for a, b in zip(rel.validos, rel.validos[1:], strict=False):
        if a.data and b.data and b.data < a.data:
            rel.datas_incoerentes.append({"concurso": b.concurso, "data": b.data, "anterior": a.data})
    if rel.conflitos:
        rel.status = "quarentena"
    elif rel.rejeitados or rel.lacunas or rel.datas_incoerentes:
        rel.status = "com_alertas"
    return rel
