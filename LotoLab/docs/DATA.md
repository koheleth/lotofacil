# Dados

## Base fornecida
- Arquivo: `data/raw/loto_facil_asloterias_ate_concurso_3843_sorteio.xlsx` (não é alterado).
- SHA-256: `bea488c8bfb7a1606db8d8aeafc700891da336cd87750245d46828e54a02a535`.
- Fonte: As Loterias (terceiros). **Não conferida com a Caixa** — fase 7 pendente.
- Aba `lotofacil_www.asloterias.com.br`; cabeçalho detectado na linha 7; 3.843 concursos (1–3843),
  29/09/2003 a 01/12/2026; 57.645 ocorrências; sem lacunas, sem duplicatas, sem linhas rejeitadas.
- A planilha declara "POR ORDEM DE SORTEIO": a ordem original é preservada (`ordered_balls_json`) além da máscara.
- Não há colunas de rateio/prêmio: 14 e 15 pontos ficam `unknown` (nunca zero).
- Frequências 01–25 conferem com a fixture da spec: `[2327, 2294, 2320, 2323, 2318, 2261, 2269, 2229, 2292, 2383,
  2363, 2312, 2344, 2321, 2304, 2201, 2257, 2283, 2290, 2394, 2284, 2291, 2260, 2338, 2387]`.

## Alerta de qualidade encontrado
- **Concurso 3082 com data 08/04/2024, anterior ao 3081 (17/04/2024)**; vizinhos 3083 = 19/04/2024. Provável erro de
  digitação na fonte (esperado ≈ 18/04/2024). Status da versão: `com_alertas`. Dado **mantido como está**.

## Importação e versões
- `python -m lotolab import [--file X]` cria uma `dataset_version` nova (SHA-256, parser, data, relatório JSON) e
  guarda cópia imutável em `data/processed/raw_snapshots/`. O mesmo arquivo reimportado é idempotente.
- Duplicata idêntica de concurso: ignorada (idempotente). Conflito: concurso inteiro em `quarantine`, status
  `quarentena`. Lacunas são relatadas, nunca preenchidas. Datas pt-BR (`dd/mm/aaaa`) e ISO aceitas.
- CSV: delimitador detectado (`;`, `,` ou tab); cabeçalhos `Concurso`, `Data…`, `bola N`/`dezena N`/`dN`.

## Material legado (`reference/lotofacil_auditoria.zip`, SHA-256 `80a08a62…dc2733`)
- `simulacao_lotofacil.py` usava `artifact_tool` (indisponível); substituído por `Historico` em
  `backtesting/legado.py`, preservando lógica e seeds (8122026, 10013843, 20261202).
- Reexecução: **idêntica** — 44 modelos, 125.092 linhas do CSV iguais linha a linha, JSON (`resultados`, `exato`,
  `aleatorio`) igual, agregados do CSV batem com o JSON, fixture Híbrido/Quentes50/2 confere.
