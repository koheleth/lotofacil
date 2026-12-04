"""Champion–Challenger com protocolo registrado antes da execução (seção 10.4).

Métrica primária: Brier marginal médio (menor é melhor). Comparação pareada por concurso contra o
campeão. Em cada revisão (a cada ``review_every`` concursos, após ``min_review_contests``):
  * teste t pareado unilateral + IC95 por bootstrap de blocos;
  * Holm entre desafiantes; gasto de alfa por Bonferroni sobre o nº de revisões planejadas
    (alfa_revisao = alfa / n_revisoes — conservador e válido para olhadas repetidas);
  * exige efeito mínimo, IC inferior > 0 e mesmo sinal nas duas metades (estabilidade).
Com ``predictive_promotion = false`` um aprovado vira ``challenger`` (aguarda prospectivo), nunca champion.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

from ..estatistica.testes import holm
from ..inteligencia_artificial.avaliacao import bootstrap_blocos, teste_pareado

ESTADOS = ("baseline", "experimental", "observacao", "challenger", "champion", "rejeitado", "arquivado")


@dataclass
class Protocolo:
    metrica: str = "brier"
    campeao_inicial: str = "uniforme"
    alfa: float = 0.05
    correcao: str = "holm"
    efeito_minimo: float = 0.0005
    min_concursos: int = 500
    revisar_a_cada: int = 100
    promocao_preditiva: bool = False
    criterios_secundarios: str = "recuperação fixa e cobertura 14+ reportadas, sem peso na decisão"


@dataclass
class Decisao:
    revisao_no_concurso: int
    campeao: str
    desafiante: str
    metrica: str
    efeito: float
    ic95: tuple[float, float]
    p_bruto: float
    p_corrigido: float
    alfa_revisao: float
    decisao: str
    razao: str


def avaliar(scores_df: pd.DataFrame, prot: Protocolo) -> tuple[list[Decisao], dict[str, str]]:
    piv = scores_df.pivot_table(index="concurso", columns="familia", values=prot.metrica).sort_index()
    if prot.campeao_inicial not in piv:
        raise ValueError("campeão inicial ausente dos scores")
    desafiantes = [c for c in piv.columns if c != prot.campeao_inicial]
    concursos = piv.index.to_numpy()
    revisoes = [i for i in range(prot.min_concursos, len(concursos) + 1, prot.revisar_a_cada)]
    alfa_rev = prot.alfa / max(1, len(revisoes))
    estado = {c: "experimental" for c in desafiantes} | {prot.campeao_inicial: "champion"}
    decisoes: list[Decisao] = []
    for n in revisoes:
        sub = piv.iloc[:n]
        res = {}
        for d in desafiantes:
            dif = (sub[prot.campeao_inicial] - sub[d]).to_numpy()  # > 0: desafiante melhor
            t = teste_pareado(dif)
            ic = bootstrap_blocos(dif, 20, 1000, seed=n)
            metade = len(dif) // 2
            estavel = bool(dif[:metade].mean() > 0 and dif[metade:].mean() > 0)
            res[d] = (t, ic, estavel, dif.mean())
        p_corr = holm([res[d][0]["p_unilateral"] for d in desafiantes])
        for d, pc in zip(desafiantes, p_corr, strict=True):
            t, ic, estavel, efeito = res[d]
            if pc < alfa_rev and efeito >= prot.efeito_minimo and ic[0] > 0 and estavel:
                dec = "champion" if prot.promocao_preditiva else "challenger"
                razao = ("aprovado em todos os critérios" if prot.promocao_preditiva else
                         "aprovado retrospectivamente; promoção preditiva desativada — aguarda validação prospectiva")
            elif ic[1] < 0:
                dec, razao = "rejeitado", "pior que o campeão (IC95 inteiramente negativo)"
            elif efeito > 0:
                dec, razao = "observacao", (f"efeito {efeito:.2e} sem significância corrigida/efeito mínimo/"
                                            "estabilidade")
            else:
                dec, razao = "observacao", "sem melhoria sobre o campeão"
            estado[d] = dec
            decisoes.append(Decisao(int(concursos[n - 1]), prot.campeao_inicial, d, prot.metrica, float(efeito),
                                    (float(ic[0]), float(ic[1])), float(t["p_unilateral"]), float(pc), alfa_rev,
                                    dec, razao))
    return decisoes, estado


def decisoes_df(decs: list[Decisao]) -> pd.DataFrame:
    return pd.DataFrame([asdict(d) for d in decs])


def medias(scores_df: pd.DataFrame) -> pd.DataFrame:
    g = scores_df.groupby("familia")[["brier", "logloss"] + (["logloss_conjunto"] if "logloss_conjunto" in
                                                             scores_df else [])]
    out = g.mean()
    out["n"] = scores_df.groupby("familia").size()
    out["modelos_escolhidos"] = scores_df.groupby("familia")["modelo"].agg(lambda s: ", ".join(sorted(set(s))))
    out["refits"] = scores_df.groupby("familia")["refit"].sum()
    return out


def hits_portfolio_preditivo(marginais: np.ndarray, template: np.ndarray, sorteio: np.ndarray, m: int) -> np.ndarray:
    """Motor B (experimental): ranking pelas marginais do modelo mapeado no template."""
    rank = np.argsort(-marginais, kind="stable")
    bets = rank[template[:m]]
    return sorteio[bets].sum(axis=1)
