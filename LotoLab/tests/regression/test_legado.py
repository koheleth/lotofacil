from pathlib import Path

import pytest

from lotolab.backtesting.legado import FIXTURE_HIBRIDO_Q50_2, comparar, executar_legado

ZIP = Path(__file__).resolve().parents[2] / "reference/lotofacil_auditoria.zip"


@pytest.mark.slow
def test_legado_reproduz_json_e_csv(historico):
    novo = executar_legado(historico)
    c = comparar(novo, ZIP)
    assert c["modelos_novo"] == 44 and c["linhas_csv_ref"] == 125092 == c["linhas_novas"]
    assert c["linhas_diferentes"] == 0 and c["diferencas_json"] == [] and c["csv_vs_json_agregados"] == []
    assert c["identico"]
    chave = ("Hibrido", "Quentes50", 2)
    v = next(x for x in novo["resultados"] if (x["estrutura"], x["criterio"], x["jogos"]) == chave)
    f = FIXTURE_HIBRIDO_Q50_2
    assert v["recuperados"] == f["recuperados"] and v["lucro"] == f["lucro"] and v["multiplos"] == f["multiplos"]
    assert v["premios"] == f["premios"] and v["receita"] * 100 == f["receita_cents"]
    assert novo["T"] * 2 * 350 == f["custo_cents"] and v["periodos"] == f["periodos"]
