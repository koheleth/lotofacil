# Guia do usuário

> O LotoLab é **exclusivamente pesquisa e simulação**. Ele não compra, não envia e não registra apostas reais,
> não acessa contas e não sugere aumentar gastos. Sob sorteio uniforme, cada R$ 3,50 apostado devolve em média
> R$ 0,90 nas faixas fixas: perda esperada ≈ 74%.

## Instalação
Bash: `bash scripts/instalar.sh` · PowerShell: `powershell -File scripts\instalar.ps1`.
Manual: `python -m venv .venv`, `pip install -r requirements.lock`, `pip install --no-deps -e .`.

## Comandos (todos testados nesta versão)
```bash
python -m lotolab import --file data/raw/loto_facil_asloterias_ate_concurso_3843_sorteio.xlsx
python -m lotolab validate-data
python -m lotolab theory --tickets 0 1 2 4 6 10
python -m lotolab legacy-audit --archive reference/lotofacil_auditoria.zip
python -m lotolab backtest --start 1001 --end 3843 --config configs/quick.yaml
python -m lotolab backtest --start 1001 --end 3843 --config configs/full.yaml
python -m lotolab stats --reps 500
python -m lotolab optimize --config configs/full.yaml
python -m lotolab models --start 1001 --end 3843
python -m lotolab benchmark
python -m lotolab report [--experiment ID]
python -m lotolab prospective-register --config configs/prospective.yaml
python -m lotolab prospective-evaluate --contest 3844
python -m lotolab prospective-status --protocolo P2 --config configs/prospective.yaml
python -m lotolab import-payouts --file rateios.csv
python -m lotolab popularity --jogo "1 2 3 4 5 6 7 8 9 10 11 12 13 14 15"
streamlit run src/lotolab/ui/app.py
```
`--config` também pode vir antes do subcomando. Perfis: `quick` (rápido, validações mantidas), `default`,
`full` (pesquisa completa), `prospective` (protocolo congelado).

## Artefatos
Cada execução cria `outputs/<id>/` (nunca sobrescrita) com `manifest.json` (hash do código, Git, dataset, seed,
versões, hardware, tempos, SHA-256 dos arquivos), `config.resolved.yaml`, `run.log` (JSON por linha),
`metrics.json`, `report.md` e tabelas CSV (`;`, UTF-8 com BOM, abre no Excel pt-BR) + Parquet.

## Interface
10 páginas: Visão geral, Base de sorteios, Laboratório estatístico, Cobertura combinatória, Backtesting,
Otimização, Modelos, Financeiro e risco, Auditoria e exportação, Configurações. Execuções longas rodam em
thread local com progresso real (status persistido em `outputs/_jobs/`) e botão de cancelar.

## Fluxo prospectivo
1. Antes do sorteio: `prospective-register` (registra a previsão SIMULADA do próximo concurso, imutável).
2. Depois: importe a base atualizada (`import --file …`) e rode `prospective-evaluate --contest N`.
A anterioridade é o timestamp local; a hora oficial do sorteio não é verificada automaticamente.

Protocolos ficam em `configs/prospective.yaml` (`prospective_protocols`). No primeiro registro a definição é gravada
na tabela `protocol` com hash; mudar a definição de um ID existente é recusado (crie P3, P4…). Rode
`prospective-register` antes de CADA sorteio e `prospective-evaluate` depois. `prospective-status` só testa nos
checkpoints pré-registrados (500, 1000, 2000, 5000 concursos), com alfa dividido entre eles.

## Rateios e popularidade
Formato do CSV de rateios (`;` ou `,`, valores em reais pt-BR, vazio = desconhecido):
`Concurso;Ganhadores_15;Rateio_15;Ganhadores_14;Rateio_14;Arrecadacao`. Com ≥ 50 concursos com ganhadores,
`popularity` ajusta uma regressão de Poisson (ganhadores ~ popularidade do resultado) e mostra o multiplicador
estimado do rateio (> 1 = divide com menos gente). A chance de acertar nunca muda.
