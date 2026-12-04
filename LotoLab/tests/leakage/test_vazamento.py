import numpy as np
import pandas as pd
import pytest

from lotolab.backtesting.controle_aleatorio import portfolios_aleatorios
from lotolab.backtesting.politicas import politicas_padrao
from lotolab.backtesting.walk_forward import executar_walk_forward
from lotolab.core.configuracoes import Rules
from lotolab.data.repositorio import Historico, HistoryView

R = Rules()
POL = politicas_padrao()


def _prev(hist, a, b):
    return executar_walk_forward(hist, POL, a, b, [2, 10], R, 123).previsoes


def _truncar(h: Historico, ultimo: int) -> Historico:
    n = int(np.searchsorted(h.concursos, ultimo, side="right"))
    return Historico(h.dataset_id, "trunc", h.concursos[:n].copy(), h.masks[:n].copy(), h.datas[:n],
                     h.bolas[:n].copy())


@pytest.mark.parametrize("a,b,altera", [(1001, 1004, 1001), (1001, 1004, 1003), (3840, 3843, 3842)])
def test_alterar_futuro_nao_muda_previsoes(historico, a, b, altera):
    base = _prev(historico, a, b)
    rng = np.random.default_rng(7)
    novas = portfolios_aleatorios(len(historico), 1, rng)[:, 0]
    alterado = historico.com_alteracao(altera, novas)
    assert not np.array_equal(alterado.masks, historico.masks)
    outro = _prev(alterado, a, b)
    ate = base.concurso <= altera
    depois = outro[outro.concurso <= altera].reset_index(drop=True)
    pd.testing.assert_frame_equal(base[ate].reset_index(drop=True), depois)


def test_truncar_base_mesmas_previsoes(historico):
    base = _prev(historico, 1001, 1003)
    trunc = _prev(_truncar(historico, 1003), 1001, 1003)
    pd.testing.assert_frame_equal(base, trunc)


def test_mesma_seed_reproduz(historico):
    pd.testing.assert_frame_equal(_prev(historico, 2000, 2002), _prev(historico, 2000, 2002))


def test_history_view_imposta(historico):
    v = historico.antes_de(1001)
    assert v.train_end == 1000 and len(v) == 1000
    with pytest.raises(ValueError):
        v.masks[0] = 1
    with pytest.raises(AssertionError):
        HistoryView(10, np.arange(1, 12), np.zeros(11, dtype=np.uint32))
    assert not hasattr(v, "_hist") and not hasattr(v, "resultado")


def test_train_end_menor_que_alvo(historico):
    p = _prev(historico, 1001, 1010)
    assert (p.train_end < p.concurso).all() and (p.train_end == p.concurso - 1).all()
