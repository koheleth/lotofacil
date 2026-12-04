"""Importação de XLSX/CSV com detecção de cabeçalho (seção 5.1)."""

from __future__ import annotations

import csv
import hashlib
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

PARSER_VERSAO = "importador-v1"


@dataclass
class LinhaSorteio:
    concurso: int
    data: date | None
    bolas: tuple[int, ...]  # ordem original de extração declarada pela fonte
    linha_origem: int


@dataclass
class ResultadoImportacao:
    arquivo: str
    sha256: str
    aba: str | None
    linha_cabecalho: int
    colunas: list[str]
    linhas: list[LinhaSorteio] = field(default_factory=list)
    erros: list[dict] = field(default_factory=list)
    linhas_lidas: int = 0
    tem_rateio: bool = False
    declara_ordem_extracao: bool = False
    parser_versao: str = PARSER_VERSAO


def sha256_arquivo(caminho: str | Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def _norm(s) -> str:
    s = "" if s is None else str(s)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().strip()
    return re.sub(r"\s+", " ", s)


def _eh_cabecalho(linha) -> bool:
    cel = [_norm(c) for c in linha]
    if not cel or not cel[0].startswith("concurso"):
        return False
    return sum(1 for c in cel if re.fullmatch(r"(bola|dezena|d)\s*\d{1,2}", c)) >= 15


def _data(v) -> date | None:
    if v is None or v == "":
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    s = str(v).strip()
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d/%m/%y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"data não reconhecida: {s!r}")


def _inteiro(v) -> int:
    if isinstance(v, bool):
        raise ValueError("booleano não é dezena")
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        if v != int(v):
            raise ValueError(f"valor não inteiro: {v}")
        return int(v)
    s = str(v).strip()
    if not re.fullmatch(r"\d+", s):
        raise ValueError(f"valor não inteiro: {s!r}")
    return int(s)


def _linhas_arquivo(caminho: Path) -> tuple[str | None, list[tuple]]:
    if caminho.suffix.lower() in (".xlsx", ".xlsm"):
        import openpyxl

        wb = openpyxl.load_workbook(caminho, read_only=True, data_only=True)
        ws = wb.worksheets[0]
        linhas = [tuple(r) for r in ws.iter_rows(values_only=True)]
        aba = ws.title
        wb.close()
        return aba, linhas
    if caminho.suffix.lower() in (".csv", ".txt"):
        texto = caminho.read_text(encoding="utf-8-sig")
        amostra = texto[:4096]
        delim = max(";,\t", key=amostra.count)  # delimitador mais frequente (Excel pt-BR usa ';')
        return None, [tuple(r) for r in csv.reader(texto.splitlines(), delimiter=delim)]
    raise ValueError(f"formato não suportado: {caminho.suffix}")


def importar_arquivo(caminho: str | Path) -> ResultadoImportacao:
    """Lê o arquivo, detecta o cabeçalho e devolve as linhas válidas + erros por linha.

    Não altera o arquivo. Não preenche lacunas. Linhas inválidas vão para ``erros``.
    """
    p = Path(caminho)
    aba, linhas = _linhas_arquivo(p)
    cab = next((i for i, linha in enumerate(linhas) if _eh_cabecalho(linha)), None)
    if cab is None:
        raise ValueError("cabeçalho 'Concurso, Data, bola 1..15' não encontrado")
    colunas = [str(c) if c is not None else "" for c in linhas[cab]]
    norm = [_norm(c) for c in colunas]
    i_conc = 0
    i_data = next((i for i, c in enumerate(norm) if c.startswith("data")), None)
    i_bolas = [i for i, c in enumerate(norm) if re.fullmatch(r"(bola|dezena|d)\s*\d{1,2}", c)][:15]
    texto_previo = " ".join(_norm(c) for linha in linhas[:cab] for c in linha if c)
    res = ResultadoImportacao(
        arquivo=str(p), sha256=sha256_arquivo(p), aba=aba, linha_cabecalho=cab + 1, colunas=colunas,
        tem_rateio=any(("rateio" in c or "premio" in c or "ganhador" in c) for c in norm),
        declara_ordem_extracao=("ordem de sorteio" in texto_previo or "ordem de extracao" in texto_previo),
    )
    for n, linha in enumerate(linhas[cab + 1:], start=cab + 2):
        if all(c is None or str(c).strip() == "" for c in linha):
            continue
        res.linhas_lidas += 1
        try:
            conc = _inteiro(linha[i_conc])
            dt = _data(linha[i_data]) if i_data is not None else None
            bolas = tuple(_inteiro(linha[i]) for i in i_bolas)
            res.linhas.append(LinhaSorteio(conc, dt, bolas, n))
        except (ValueError, IndexError, TypeError) as e:
            res.erros.append({"linha": n, "erro": str(e), "conteudo": [str(c) for c in linha]})
    return res
