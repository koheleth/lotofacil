"""Utilidades da interface: configuração, estado da base, jobs em segundo plano com progresso e cancelamento."""

from __future__ import annotations

import json
import threading
import time
import traceback
from dataclasses import dataclass, field
from pathlib import Path

import streamlit as st

from ..core.configuracoes import RAIZ, carregar_config
from ..financeiro.regras import centavos_para_reais

SAIDAS = RAIZ / "outputs"
JOBS = SAIDAS / "_jobs"


def cfg_atual():
    caminho = st.session_state.get("config_path", str(RAIZ / "configs/default.yaml"))
    return carregar_config(caminho)


def banco():
    from ..services.importar import abrir_banco
    return abrir_banco(cfg_atual())


def historico_ou_none():
    try:
        from ..services.importar import historico
        return historico(cfg_atual())
    except LookupError:
        return None


def cabecalho(titulo: str) -> None:
    st.title(titulo)
    st.info("**Modo simulação de pesquisa.** Nenhuma aposta é comprada ou enviada. Resultados passados não "
            "garantem retorno; sob sorteio uniforme a perda esperada é ~74% do valor apostado (só faixas fixas).",
            icon="🔬")
    h = historico_ou_none()
    if h is None:
        st.warning("Nenhuma base importada. Vá em **Base de sorteios** e importe o XLSX/CSV.")
    else:
        st.caption(f"Base: versão {h.dataset_id} · {len(h)} concursos · último {int(h.concursos[-1])} "
                   f"({_data_br(h.datas[-1])}) · sha256 {h.sha256[:12]}… · rateios 14/15: **não fornecidos**")


def _data_br(iso: str | None) -> str:
    if not iso:
        return "—"
    a, m, d = iso.split("-")
    return f"{d}/{m}/{a}"


def reais(c) -> str:
    return centavos_para_reais(c)


def pct(x, casas: int = 4) -> str:
    return "N/A" if x is None else f"{100 * x:.{casas}f}%".replace(".", ",")


def experimentos(tipo: str | None = None) -> list[dict]:
    from ..auditoria.registro_experimentos import listar
    try:
        return listar(banco(), tipo)
    except Exception:
        return []


def ler_json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


# ---------------- jobs em segundo plano ----------------

@dataclass
class Job:
    id: str
    tipo: str
    cancelar: threading.Event = field(default_factory=threading.Event)
    progresso: tuple[int, int] = (0, 0)
    status: str = "rodando"
    resultado: dict | None = None
    erro: str | None = None
    inicio: float = field(default_factory=time.time)

    def persistir(self) -> None:
        JOBS.mkdir(parents=True, exist_ok=True)
        (JOBS / f"{self.id}.json").write_text(json.dumps({
            "id": self.id, "tipo": self.tipo, "status": self.status, "progresso": list(self.progresso),
            "erro": self.erro, "inicio": self.inicio, "dir": (self.resultado or {}).get("dir")}), encoding="utf-8")


def iniciar_job(tipo: str, alvo, **kwargs) -> Job:
    job = Job(id=f"{int(time.time())}_{tipo}", tipo=tipo)

    def prog(i, n):
        job.progresso = (i, n)
        if i % 10 == 0 or i == n:
            job.persistir()

    def rodar():
        try:
            job.resultado = alvo(progresso=prog, cancelar=job.cancelar.is_set, **kwargs)
            job.status = "concluido"
        except InterruptedError:
            job.status = "cancelado"
        except Exception as e:  # mostrado na UI, não silenciado
            job.status, job.erro = "erro", f"{e!r}\n{traceback.format_exc()[-1500:]}"
        job.persistir()

    job.persistir()
    threading.Thread(target=rodar, daemon=True).start()
    st.session_state.setdefault("jobs", {})[tipo] = job
    return job


def painel_job(tipo: str) -> Job | None:
    job: Job | None = st.session_state.get("jobs", {}).get(tipo)
    if job is None:
        return None

    @st.fragment(run_every=1.0 if job.status == "rodando" else None)
    def _painel():
        i, n = job.progresso
        if job.status == "rodando":
            st.progress(i / n if n else 0.0, text=f"Executando: {i}/{n} etapas reais "
                        f"({time.time() - job.inicio:.0f}s)")
            if st.button("Cancelar execução", key=f"cancel_{tipo}"):
                job.cancelar.set()
        elif job.status == "concluido":
            st.success(f"Concluído em {time.time() - job.inicio:.0f}s. Pasta: {job.resultado.get('dir')}")
        elif job.status == "cancelado":
            st.warning("Execução cancelada; artefatos parciais marcados como cancelados.")
        else:
            st.error(f"Erro: {job.erro}")
    _painel()
    return job
