from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
XLSX = RAIZ / "data/raw/loto_facil_asloterias_ate_concurso_3843_sorteio.xlsx"


@pytest.fixture(scope="session")
def importacao_real():
    from lotolab.data.importacao import importar_arquivo
    return importar_arquivo(XLSX)


@pytest.fixture(scope="session")
def historico(tmp_path_factory, importacao_real):
    from lotolab.data.repositorio import carregar_historico, conectar, registrar_importacao
    from lotolab.data.validacao import validar
    con = conectar(tmp_path_factory.mktemp("db") / "t.sqlite")
    ds, _ = registrar_importacao(con, importacao_real, validar(importacao_real))
    return carregar_historico(con, ds)
