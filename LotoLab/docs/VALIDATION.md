# Validação — LotoLab

`pytest -q` → **86 testes passando** (inclui `slow`); `ruff check src tests` → limpo.

| Grupo | Arquivo | O que garante |
|---|---|---|
| Matemática | `tests/unit/test_probabilidades.py` | D, tabela de pontos, média 9, E[r] com tolerância 1e-10, marginais/pares/covariância, soma 195, moldura, Markov |
| Bitmask | `tests/unit/test_bitmask.py` | round-trip, rejeição de inválidos, hits = interseção de sets, complemento, popcount vs LUT |
| Cobertura/avaliação | `tests/unit/test_cobertura.py` | 151 vizinhos, união por interseção 5/10/12/13/14 vs enumeração, melhor-14 ≠ existe-14, duplicata rejeitada, 2 jogos com interseção 5, E ∝ m, fechamento 16, balanceado soma 45, exato vs MC, cenário hipotético separado, m=0 |
| Financeiro | `tests/unit/test_financeiro.py` | drawdown, CVaR com massa fracionada, quantis, N/A com custo zero, orçamento, centavos |
| Estatística | `tests/unit/test_estatistica.py` | nulo válido, χ²₂₄ validado por 400 simulações (KS), Holm/Bonferroni/BH, causalidade de médias móveis/EWMA, censura de atrasos |
| Otimização | `tests/unit/test_otimizacao.py` | dominância, fronteira, hipervolume, reparo, estruturas válidas, BIBD, garantia de fechamento por enumeração, greedy/local/NSGA-II/CP-SAT sem soluções inválidas |
| ML | `tests/unit/test_ml.py` | features causais, projeção soma 15, normalização do modelo conjunto por enumeração dos D subconjuntos, baselines, Champion–Challenger promove/rejeita |
| Dados reais | `tests/integration/test_dados_reais.py` | fixtures §2.1, banco idempotente, duplicata/conflito/lacuna/inválido, CSV com cabeçalho diferente |
| Prospectivo/nested | `tests/integration/test_prospectivo_nested.py` | registro imutável (UPDATE/DELETE abortam), idempotência, avaliação separada; nested sem vazamento |
| Vazamento | `tests/leakage/test_vazamento.py` | alterar o resultado t e posteriores (t = 1001, 1003, 3842) não muda previsões ≤ t; truncar a base idem; mesma seed reproduz; `HistoryView` somente leitura |
| Regressão | `tests/regression/test_legado.py` | reexecução legada idêntica + fixture Híbrido/Quentes50/2 |
| Performance | `tests/performance/test_benchmark.py` | exato m=10 < 60 s e concordância com MC (≤ 4,5 ep) |
| Interface | `tests/integration/test_ui.py` | as 10 páginas renderizam sem exceção e exibem o aviso de simulação |

## Divergências e limites conhecidos
- Nenhuma divergência na regressão legada.
- Fonte de dados não conferida com a Caixa; alerta de data no concurso 3082.
- Todo o histórico 1–3843 já foi explorado: resultados são **retrospectivos**, não confirmatórios.
- p-valores simulados têm resolução 1/(reps+1) (500 reps → 0,002).
- Gasto de alfa do Champion–Challenger por Bonferroni sobre revisões é conservador (baixo poder).
