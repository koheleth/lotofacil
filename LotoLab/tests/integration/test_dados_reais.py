import json

import pytest

from lotolab.data.importacao import LinhaSorteio, importar_arquivo
from lotolab.data.repositorio import carregar_historico, conectar, registrar_importacao
from lotolab.data.validacao import validar

FREQ = [2327, 2294, 2320, 2323, 2318, 2261, 2269, 2229, 2292, 2383, 2363, 2312, 2344, 2321, 2304, 2201, 2257,
        2283, 2290, 2394, 2284, 2291, 2260, 2338, 2387]


def test_fixtures_xlsx(importacao_real):
    imp = importacao_real
    assert imp.aba == "lotofacil_www.asloterias.com.br" and imp.linha_cabecalho == 7
    assert imp.declara_ordem_extracao and not imp.tem_rateio and not imp.erros
    rel = validar(imp)
    r = rel.resumo()
    # anomalia real da fonte: concurso 3082 datado 08/04/2024, antes do 3081 (17/04/2024) — registrada, não corrigida
    assert r["status"] == "com_alertas" and r["datas_incoerentes"] == 1
    assert rel.datas_incoerentes[0]["concurso"] == 3082
    assert r["concursos_validos"] == 3843 and r["lacunas"] == [] and r["rejeitados"] == 0
    assert r["min_concurso"] == 1 and r["max_concurso"] == 3843
    assert r["primeira_data"] == "2003-09-29" and r["ultima_data"] == "2026-12-01"
    assert r["ocorrencias_dezenas"] == 57645 and r["frequencias"] == FREQ
    assert rel.validos[0].bolas == (18, 20, 25, 23, 10, 11, 24, 14, 6, 2, 13, 9, 5, 16, 3)
    assert rel.validos[-1].bolas == (24, 6, 25, 9, 10, 4, 7, 13, 8, 11, 3, 16, 2, 21, 5)


def test_banco_idempotente_e_historico(tmp_path, importacao_real, historico):
    con = conectar(tmp_path / "x.sqlite")
    rel = validar(importacao_real)
    a, nova = registrar_importacao(con, importacao_real, rel, tmp_path / "raw")
    b, nova2 = registrar_importacao(con, importacao_real, rel, tmp_path / "raw")
    assert nova and not nova2 and a == b
    h = carregar_historico(con)
    assert len(h) == 3843 and h.concursos[0] == 1 and h.concursos[-1] == 3843
    assert list(h.bolas[-1]) == [24, 6, 25, 9, 10, 4, 7, 13, 8, 11, 3, 16, 2, 21, 5]
    assert h.matriz().sum(axis=0).tolist() == FREQ


def _linhas(spec):
    return [LinhaSorteio(c, None, tuple(b), i) for i, (c, b) in enumerate(spec)]


def test_sinteticos_duplicata_conflito_lacuna_invalido():
    ok = list(range(1, 16))
    outro = list(range(2, 17))
    rel = validar(_linhas([(1, ok), (2, ok), (2, ok), (3, ok), (3, outro), (5, ok), (6, ok[:14] + [14]),
                           (7, ok[:14] + [26])]))
    assert rel.duplicatas_identicas == [2]
    assert [c["concurso"] for c in rel.conflitos] == [3] and rel.status == "quarentena"
    assert [s.concurso for s in rel.validos] == [1, 2, 5]
    assert len(rel.rejeitados) == 2 and (3, 4) in rel.lacunas


def test_cabecalho_diferente_csv(tmp_path):
    p = tmp_path / "x.csv"
    linhas = ["Lixo;;", "CONCURSO;Data Sorteio;" + ";".join(f"Dezena {i}" for i in range(1, 16))]
    linhas += ["2;06/10/2003;" + ";".join(map(str, range(2, 17))), "1;29/09/2003;" + ";".join(map(str, range(1, 16))),
               "3;xx/10/2003;" + ";".join(map(str, range(1, 16)))]
    p.write_text("\n".join(linhas), encoding="utf-8")
    imp = importar_arquivo(p)
    assert imp.linha_cabecalho == 2 and len(imp.linhas) == 2 and len(imp.erros) == 1
    rel = validar(imp)
    assert [s.concurso for s in rel.validos] == [1, 2]


def test_sem_cabecalho_falha(tmp_path):
    p = tmp_path / "y.csv"
    p.write_text("a;b\n1;2\n", encoding="utf-8")
    with pytest.raises(ValueError):
        importar_arquivo(p)


def test_relatorio_json(importacao_real):
    assert json.dumps(validar(importacao_real).resumo())
