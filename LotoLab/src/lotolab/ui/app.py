"""Interface Streamlit do LotoLab. Execute: ``streamlit run src/lotolab/ui/app.py``."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

if __package__ in (None, ""):  # executado via `streamlit run caminho/app.py`
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from lotolab.ui.pages import paginas_a as A  # noqa: E402
    from lotolab.ui.pages import paginas_b as B  # noqa: E402
else:
    from .pages import paginas_a as A
    from .pages import paginas_b as B

st.set_page_config(page_title="LotoLab — pesquisa e simulação", page_icon="🔬", layout="wide")

PAGINAS = [
    st.Page(A.visao_geral, title="Visão geral", default=True),
    st.Page(A.base_sorteios, title="Base de sorteios", url_path="base"),
    st.Page(A.laboratorio, title="Laboratório estatístico", url_path="estatistica"),
    st.Page(A.cobertura, title="Cobertura combinatória", url_path="cobertura"),
    st.Page(B.backtesting, title="Backtesting", url_path="backtesting"),
    st.Page(B.otimizacao, title="Otimização", url_path="otimizacao"),
    st.Page(B.modelos, title="Modelos", url_path="modelos"),
    st.Page(B.financeiro, title="Financeiro e risco", url_path="financeiro"),
    st.Page(B.auditoria, title="Auditoria e exportação", url_path="auditoria"),
    st.Page(B.configuracoes, title="Configurações", url_path="configuracoes"),
]
st.navigation(PAGINAS).run()
