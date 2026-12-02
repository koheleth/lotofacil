import sqlite3

import numpy as np
import pandas as pd
import pytest

from lotolab.backtesting.nested_walk_forward import executar_nested
from lotolab.core.configuracoes import Config
from lotolab.services import prospectivo
from lotolab.services.importar import importar


@pytest.fixture()
def cfg_tmp(tmp_path):
    c = Config()
    return c.model_copy(update={"source": c.source.model_copy(update={"database": str(tmp_path / "db.sqlite")})})


def test_prospectivo_imutavel_idempotente(cfg_tmp, tmp_path):
    importar(cfg_tmp)
    r1 = prospectivo.registrar_prospectivo(cfg_tmp)
    r2 = prospectivo.registrar_prospectivo(cfg_tmp)
    assert r1["novo"] and not r2["novo"] and r1["forecast_id"] == r2["forecast_id"] and r1["alvo"] == 3844
    con = sqlite3.connect(cfg_tmp.source.database, isolation_level=None)
    with pytest.raises(sqlite3.DatabaseError):
        con.execute("UPDATE forecast SET budget_cents=1 WHERE id=?", (r1["forecast_id"],))
    with pytest.raises(sqlite3.DatabaseError):
        con.execute("DELETE FROM forecast")
    with pytest.raises(sqlite3.DatabaseError):
        con.execute("UPDATE forecast_ticket SET mask=1")
    with pytest.raises(LookupError):
        prospectivo.avaliar_prospectivo(cfg_tmp, 3844)
    # nova versão da base com o concurso 3844 (sintético, só para o teste) -> avaliação separada e idempotente
    csv = tmp_path / "novo.csv"
    from lotolab.services.importar import historico
    h = historico(cfg_tmp)
    linhas = ["Concurso;Data;" + ";".join(f"bola {i}" for i in range(1, 16))]
    for c, b in zip(h.concursos, h.bolas, strict=True):
        linhas.append(f"{c};01/01/2020;" + ";".join(map(str, b)))
    linhas.append("3844;02/12/2026;" + ";".join(map(str, range(1, 16))))
    csv.write_text("\n".join(linhas), encoding="utf-8")
    importar(cfg_tmp, csv)
    a1 = prospectivo.avaliar_prospectivo(cfg_tmp, 3844)
    a2 = prospectivo.avaliar_prospectivo(cfg_tmp, 3844)
    assert a1[0]["nova"] and not a2[0]["nova"] and a1[0]["faixas"] == a2[0]["faixas"]
    with pytest.raises(sqlite3.DatabaseError):
        con.execute("UPDATE forecast SET target_contest=1")


def test_nested_sem_vazamento(historico):
    fam = ["uniforme", "bayes", "freq_janela"]
    a = executar_nested(historico, fam, 1001, 1040, refit=20, validacao=100, treino_min=600, conjunto=False)
    rng = np.random.default_rng(1)
    from lotolab.backtesting.controle_aleatorio import portfolios_aleatorios
    alt = historico.com_alteracao(1021, portfolios_aleatorios(len(historico), 1, rng)[:, 0])
    b = executar_nested(alt, fam, 1001, 1040, refit=20, validacao=100, treino_min=600, conjunto=False)
    cols = ["concurso", "familia", "modelo", "train_end", "marginais"]
    pd.testing.assert_frame_equal(a[a.concurso <= 1021][cols].reset_index(drop=True),
                                  b[b.concurso <= 1021][cols].reset_index(drop=True))
    assert (a.train_end < a.concurso).all()


def test_protocolo_p2_congelado_causal_e_checkpoint(cfg_tmp, tmp_path):
    from lotolab.core.configuracoes import ProspectiveCfg
    from lotolab.services.importar import historico
    importar(cfg_tmp)
    p2 = ProspectiveCfg(protocolo="P2", modelo="quentes-janela", janela=500, jogos=1, budget_cents=350,
                        checkpoints=[1, 2])
    cfg = cfg_tmp.model_copy(update={"prospective_protocols": [p2]})
    r = prospectivo.registrar_prospectivo(cfg, protocolo="P2")[0]
    assert r["novo"] and r["alvo"] == 3844
    # mesma ID com definição diferente é recusada; banco impede alteração
    alterado = cfg_tmp.model_copy(update={"prospective_protocols": [p2.model_copy(update={"janela": 100})]})
    with pytest.raises(prospectivo.ProtocoloAlterado):
        prospectivo.registrar_prospectivo(alterado, protocolo="P2")
    con = sqlite3.connect(cfg_tmp.source.database, isolation_level=None)
    with pytest.raises(sqlite3.DatabaseError):
        con.execute("UPDATE protocol SET definition_json='{}'")
    # causal: o jogo depende só dos concursos < alvo
    h = historico(cfg)
    t1 = prospectivo.gerar_portfolio(p2, h, 3000, cfg.seed)
    alt = h.com_alteracao(3000, np.zeros(len(h), dtype=np.uint32) + np.uint32((1 << 15) - 1))
    assert np.array_equal(t1, prospectivo.gerar_portfolio(p2, alt, 3000, cfg.seed))
    st = prospectivo.analisar_protocolo(cfg, "P2")
    assert st["avaliados"] == 0 and st["analise"] is None and st["concursos_para_detectar_efeito_minimo"] > 10000
    mu, sd = prospectivo.momentos_nulos_por_jogo(cfg)
    assert abs(mu - 89.82993551071354) < 1e-9 and 280 < sd < 300
