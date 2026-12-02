import math

import numpy as np
import pytest

from lotolab.core.bitmask import encode
from lotolab.data.repositorio import conectar
from lotolab.financeiro.rateio import (
    ajustar_poisson,
    features_popularidade,
    fracao_esperada,
    importar_rateios,
    indice_heuristico,
)


def test_fracao_esperada_vs_simulacao():
    rng = np.random.default_rng(1)
    for lam in (0.0, 0.3, 1.0, 4.0):
        k = rng.poisson(lam, 400000)
        assert fracao_esperada(lam) == pytest.approx((1 / (1 + k)).mean(), abs=3e-3)
    assert fracao_esperada(0) == 1.0


def test_features_e_heuristico():
    seq = encode(range(1, 16))
    x = features_popularidade(seq)
    assert x[0] == 15 and x[1] == 3 and x[2] == 0
    col = encode([1, 6, 11, 16, 21, 2, 7, 12, 17, 22, 3, 8, 13, 18, 23])  # 3 colunas completas
    assert features_popularidade(col)[2] == 3
    assert indice_heuristico(seq) > indice_heuristico(encode([1, 3, 4, 7, 9, 10, 11, 12, 13, 15, 16, 17, 21, 23, 24]))


def test_poisson_recupera_coeficientes():
    rng = np.random.default_rng(2)
    n = 4000
    X = rng.normal(size=(n, 2))
    expo = rng.uniform(0.5, 2, n)
    beta = np.array([0.4, -0.3])
    y = rng.poisson(expo * np.exp(0.2 + X @ beta))
    m = ajustar_poisson(X, y, expo, l2=0)
    assert np.allclose(m.beta, beta, atol=0.05) and abs(m.intercepto - 0.2) < 0.05
    assert m.deviance_reducao > 0
    # combinação mais popular divide mais: multiplicador < 1
    assert m.multiplicador(np.array([2.0, 0.0])) < 1 < m.multiplicador(np.array([-2.0, 0.0]))


def test_importar_rateios_desconhecido_nao_vira_zero(tmp_path):
    con = conectar(tmp_path / "r.sqlite")
    con.execute("INSERT INTO dataset_version(source, sha256, imported_at, parser_version, quality_status)"
                " VALUES('x','y','z','p','ok')")
    arq = tmp_path / "rateios.csv"
    arq.write_text("Concurso;Ganhadores_15;Rateio_15;Ganhadores_14;Rateio_14;Arrecadacao\n"
                   "1;2;1.234.567,89;300;1.500,00;10.000.000,00\n2;;;150;;\n", encoding="utf-8")
    r = importar_rateios(con, 1, arq)
    assert r["novo"] and r["linhas"] == 2
    assert not importar_rateios(con, 1, arq)["novo"]  # idempotente
    sql = "SELECT contest_id, hits, prize_cents, winners FROM payout"
    rows = dict(((c, h), (v, g)) for c, h, v, g in con.execute(sql))
    assert rows[(1, 15)] == (123456789, 2) and rows[(1, 14)] == (150000, 300)
    assert rows[(2, 15)] == (None, None) and rows[(2, 14)] == (None, 150)
    assert math.isclose(con.execute("SELECT sales_cents FROM contest_sales WHERE contest_id=1").fetchone()[0], 1e9)
