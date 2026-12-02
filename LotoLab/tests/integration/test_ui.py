"""Smoke test da interface com streamlit.testing (renderiza todas as páginas sem exceção)."""

import pytest

st_testing = pytest.importorskip("streamlit.testing.v1")

PAGINAS = ["visao_geral", "base_sorteios", "laboratorio", "cobertura", "backtesting", "otimizacao", "modelos",
           "financeiro", "auditoria", "configuracoes"]


@pytest.mark.parametrize("nome", PAGINAS)
def test_pagina_renderiza(nome):
    mod = "paginas_a" if nome in PAGINAS[:4] else "paginas_b"
    script = f"from lotolab.ui.pages.{mod} import {nome}\n{nome}()\n"
    at = st_testing.AppTest.from_string(script, default_timeout=120)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("simulação" in i.value.lower() for i in at.info)
