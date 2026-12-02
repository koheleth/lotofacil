# LotoLab — especificação mestra para Claude Code

**Projeto:** laboratório adaptativo de otimização matemática e estatística da Lotofácil  
**Documento:** instruções permanentes de implementação, validação e auditoria  
**Versão da especificação:** 1.0 — 02/12/2026  
**Idioma da interface, documentação e relatórios:** português do Brasil  
**Público:** desenvolvedor e agente Claude Code

## 0. Missão e instruções para o Claude Code

Você é o engenheiro responsável por implementar o LotoLab integralmente neste repositório. Leia este arquivo antes de modificar código. Trate requisitos marcados **DEVE**, invariantes e critérios de aceite como obrigatórios. A aplicação será um laboratório de pesquisa local, reproduzível e auditável, e não uma promessa de previsão ou lucro. Implemente código funcional, testes, documentação e interface; não entregue somente um plano, telas estáticas, pseudocódigo ou números fictícios.

Objetivo: estudar, com orçamento fixo, combinações de apostas distintas que conciliem cobertura dos resultados de 14 e 15 pontos, recuperação total ou parcial do gasto, controle da exposição financeira e validação de eventuais hipóteses preditivas. Manter separadas a melhoria combinatória comprovável e a hipótese de previsibilidade histórica. Em sorteios uniformes e independentes, o histórico não torna uma combinação específica mais provável. Não transformar ganhos simulados em promessa de retorno futuro. O usuário controla o orçamento; não implementar compra, envio ou registro automático de apostas, acesso a conta de loteria, reinvestimento automático de prêmios, martingale ou recomendações para aumentar gastos. Toda execução padrão é uma simulação sem dinheiro real; incluir alternativa de não apostar.

### 0.1 Modo de trabalho obrigatório

1. Inspecione o repositório, ambiente e arquivos fornecidos. Não sobrescreva a base original. Crie `docs/IMPLEMENTATION_PLAN.md`, `docs/DECISIONS.md` e `docs/STATUS.md` a partir desta especificação. Registre versões, escolhas, pendências e limites reais.
2. Construa por etapas verticais, na ordem da seção 16. Em cada etapa: implemente, rode testes, revise resultados, atualize documentação e registre critérios de aceite atingidos. Nunca declare fase concluída sem evidência executada. Preserve módulos já aprovados.
3. Tome decisões técnicas reversíveis razoáveis sem exigir perguntas repetitivas. Se faltar arquivo, dependência, permissão ou evidência, registre o bloqueio, implemente a parte independente e continue. Não simule sucesso. Não invente dados oficiais, preços, resultados, links ou métricas.
4. Use ambiente virtual, dependências fixadas em lockfile, Git se disponível, configuração centralizada, testes unitários e de integração, logs estruturados, artefatos com hashes, e comandos de execução reproduzíveis. Evite serviços pagos, GPU e nuvem como requisitos iniciais.
5. Se uma biblioteca não estiver disponível, implemente fallback verificável ou documente a limitação. Não use dependências privadas do ambiente que produziu a simulação antiga (por exemplo, `artifact_tool`). Não use segredos em código, não execute comandos destrutivos, não publique dados e não configure serviços externos sem autorização.
6. Antes de encerrar cada sessão, informe arquivos alterados, comandos efetivamente executados, resultados de testes, fase atual e próximos passos. Mantenha `docs/STATUS.md` atualizado para retomar em outra sessão. Não omita erros ou divergências.

## 1. Escopo e princípios científicos

### 1.1 Objetivos distintos

- Custo bruto: respeitar teto por concurso e por período; minimizar gastos para determinada cobertura desejada.
- Cobertura do prêmio principal: para `m` combinações distintas, probabilidade exata `m / 3.268.760` sob uniformidade. Não há variável de seleção de dezenas que melhore esse valor no modelo nulo. Comparar orçamentos distintos separadamente.
- Cobertura de 14 pontos ou mais: maximizar o número de resultados diferentes que produzem pelo menos 14 pontos; distinguir exatamente 14 e pelo menos 14. Avaliar sobreposição, não apenas somar probabilidades marginais.
- Recuperação financeira: medir probabilidade de retorno bruto >= custo, retorno parcial, lucro estrito, perda total e distribuição do saldo. Não confundir frequência de premiação com retorno esperado.
- Risco: medir prejuízo líquido esperado, dispersão de perdas, quantis, CVaR, drawdown máximo e sequências de perdas; apresentar valores absolutos e por real gasto.
- Validação preditiva: testar hipóteses de frequência, equilíbrio, atraso, correlação e aprendizado de máquina contra referências neutras, em ordem temporal, sem vazamento e com controle de múltiplas comparações.

### 1.2 Restrições não negociáveis

- Cada jogo simples contém exatamente 15 dezenas distintas de 1 a 25; não repetir jogos dentro de um portfólio/concurso. Permitir repetição entre concursos, registrando isso sem tratá-la como perda de chance.
- Orçamento é entrada configurável, nunca aumentado automaticamente. Valores monetários em centavos inteiros ou `Decimal`. Comparações com orçamentos iguais e calendário igual.
- O padrão de referência é o sorteio uniforme sem reposição dentro do concurso e independente entre concursos. Não supor que atraso gera compensação. Aprender um padrão não comprova causalidade.
- Um modelo sem validação não deve ser apresentado como superior. Se nenhum modelo passar os testes, mantenha o modelo nulo. Otimização combinatória pode melhorar cobertura e frequência de eventos, mas não modifica a esperança das faixas fixas para `m` apostas sob uniformidade.
- Sempre diferenciar dados observados, estimativas, valores hipotéticos, simulação retrospectiva, previsão registrada antes do sorteio e resultados prospectivos. Exibir intervalos de incerteza e tamanho da amostra.
- Não misturar premiações de faixas diferentes dentro do mesmo jogo simples: cada jogo recebe somente a faixa correspondente à sua pontuação final. Somar prêmios de jogos distintos (inclusive equivalentes a apostas múltiplas).

## 2. Arquivos fornecidos e auditoria inicial

No pacote inicial, procurar:

```text
data/raw/loto_facil_asloterias_ate_concurso_3843_sorteio.xlsx
reference/lotofacil_auditoria.zip
```

Se o usuário colocar os arquivos na raiz, localizar pelos nomes e orientar cópia para os caminhos acima. O XLSX é uma base de terceiros (As Loterias), não uma comprovação independente do histórico oficial. Não declarar verificação Caixa até realizá-la.

### 2.1 Layout do XLSX efetivamente inspecionado

- Aba: `lotofacil_www.asloterias.com.br`; 17 colunas, 3.850 linhas utilizadas.
- Cabeçalho na linha 7: `Concurso`, `Data`, `bola 1` ... `bola 15`.
- Dados nas linhas 8–3850; ordem original decrescente de concursos (ordenar internamente crescente).
- Concursos 1–3843, sem lacunas na base fornecida; datas 29/09/2003 a 01/12/2026; 57.645 ocorrências de dezenas no total.
- A planilha declara ordem de extração. Preservar a ordem original de bolas, armazenando também uma representação de conjunto. Não confundir a ordenação crescente com a posição de extração.
- Não contém valores históricos de prêmios/rateios. Importador deve detectar colunas reais e não presumir que existam.
- Frequências observadas para 01 a 25 (fixture de auditoria desta versão): `[2327,2294,2320,2323,2318,2261,2269,2229,2292,2383,2363,2312,2344,2321,2304,2201,2257,2283,2290,2394,2284,2291,2260,2338,2387]`.
- Concurso 1: data 29/09/2003; ordem `[18,20,25,23,10,11,24,14,6,2,13,9,5,16,3]`.
- Concurso 3843: data 01/12/2026; ordem `[24,6,25,9,10,4,7,13,8,11,3,16,2,21,5]`.

### 2.2 Material anterior para regressão, não verdade absoluta

`reference/lotofacil_auditoria.zip` inclui `simulacao_lotofacil.py`, `lotofacil_resultados.json` e `lotofacil_simulacao_concurso_a_concurso.csv`. Inspecionar antes de reutilizar. O código anterior usou uma dependência específica do ambiente (`artifact_tool`); substituir importação por `openpyxl`/Pandas. Preservar lógica e seeds em um adaptador legado para verificar resultados, sem transformar o código antigo em arquitetura definitiva.

O estudo anterior contém 44 combinações de estrutura/critério/orçamento, 2.843 concursos externos (1001–3843), 125.092 linhas de detalhe e controle aleatório de 100 repetições por orçamento. Seeds legadas: `8122026` para construção dos templates, `10013843` para desempate/rank, `20261202` para controle. Os templates foram definidos por posições, posteriormente permutadas conforme critérios; por isso, sua probabilidade nula exata independe do nome das dezenas. Reproduzir os arrays e métricas a partir do código real, não de tabelas narrativas anteriores. O JSON usa `exato` com posições `[P(algum prêmio), P(recuperação fixa), P(lucro fixo), P(14+)]`; não interpretar a terceira como múltiplas premiações. O CSV contém apostas simuladas e pontuações agregadas por concurso.

Fixture de regressão: modelo `Hibrido`, `Quentes50`, 2 jogos, 616 concursos com recuperação fixa, 134 com lucro fixo, 44 com múltiplos prêmios; contagens 11–15 `[559,91,10,0,0]`; receita fixa 553700 centavos; custo 1990100 centavos; recuperações por período `[230,216,170]`. Seu resultado nominal não demonstrou vantagem robusta após correção de 44 testes. Caso haja divergência em versões de bibliotecas, registrar diferenças de seeds, desempates e templates; não ajustar artificialmente os resultados.

Os resultados históricos já foram explorados até 3843, inclusive para propor novas hipóteses. Portanto, **nenhum trecho desse histórico é um teste prospectivo totalmente intocado do projeto como um todo**. Separações retrospectivas continuam úteis, mas devem ser rotuladas corretamente. Reservar concursos futuros para validação prospectiva real.

## 3. Stack, arquitetura e padrões de engenharia

- Python 3.11+ (selecionar versão suportada pelas bibliotecas e documentar); `numpy`, `pandas` ou `polars`, `scipy`, `openpyxl`, `pydantic`, `PyYAML`, `pytest`, `ruff`, `plotly`, `streamlit`.
- Aceleração opcional: Numba, multiprocessing/process pool com sementes independentes e controle de threads; usar NumPy vetorizado. C++/Rust somente se benchmarks demonstrarem necessidade; interface estável do core.
- Otimização: OR-Tools CP-SAT ou solver equivalente para problemas discretos; `pymoo` NSGA-II inicialmente e NSGA-III opcional; busca local, greedy, multi-start e Optuna para hiperparâmetros com validação aninhada. Não iniciar por redes neurais.
- ML: scikit-learn (primeiro), XGBoost/LightGBM e PyTorch opcionais, isolados por extras. Sem dependência de API de IA para executar a aplicação.
- SQLite local com migrações, WAL quando apropriado, transações e índices. Parquet/CSV para resultados volumosos, com metadados no banco; PostgreSQL como evolução opcional, não requisito.
- Streamlit para interface inicial, Plotly para gráficos, CLI como caminho independente e automatizável. FastAPI na fase de integração, opcional para a primeira versão funcional. API e interface devem chamar os mesmos serviços de domínio, sem duplicar fórmulas.
- Gerenciamento: `pyproject.toml` + lockfile, configuração por YAML, `.env.example` sem credenciais. Testes determinísticos com RNG explícito. Funções puras para cálculos, I/O isolado, type hints. Windows, macOS e Linux sempre que possível; documentar comandos PowerShell e Bash.

```text
LotoLab/
  CLAUDE.md
  README.md
  pyproject.toml
  configs/{default,quick,full,prospective}.yaml
  data/{raw,processed,cache}/
  reference/
  docs/{IMPLEMENTATION_PLAN,DECISIONS,STATUS,MATH,DATA,VALIDATION,USER_GUIDE}.md
  src/lotolab/
    core/{bitmask,combinacoes,probabilidades,configuracoes}.py
    data/{importacao,validacao,repositorio,migracoes,caixa}.py
    estatistica/{frequencias,equilibrio,ciclos,correlacoes,bayes,markov,diagnosticos}.py
    inteligencia_artificial/{features,modelos,calibracao,ensemble,avaliacao}.py
    otimizacao/{templates,cobertura,pareto,genetico,restricoes,exato}.py
    backtesting/{walk_forward,nested_walk_forward,controle_aleatorio,champion_challenger}.py
    financeiro/{regras,custos,retorno,risco}.py
    auditoria/{manifesto,registro_experimentos,relatorios}.py
    services/{experimentos,importar,avaliar,simular}.py
    ui/{app,pages}/
    api/  # opcional até fase de integração
    cli.py
  tests/{unit,integration,regression,leakage,performance}/
  scripts/
  outputs/  # ignorado no Git, salvo exemplos pequenos
```

Evite criar módulos vazios para fingir completude. Cada módulo deve ter responsabilidade definida, API e testes; se estiver adiado, marque no catálogo.

## 4. Fundamentos matemáticos e invariantes

Defina `U={1,...,25}`, sorteio `S` de tamanho 15 e jogo `A` de tamanho 15. Total `D=C(25,15)=3.268.760`. Pontuação `h(A,S)=|A∩S|`. Modelo uniforme: todos os `S` têm probabilidade `1/D`. Para aposta simples, `X~Hipergeométrica(N=25,K=15,n=15)`. Fórmula `P(X=k)=C(15,k)C(10,15-k)/D`, `k=5,...,15`. Contagens exatas:

| k | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| resultados | 3003 | 50050 | 289575 | 772200 | 1051050 | 756756 | 286650 | 54600 | 4725 | 150 | 1 |

A soma é D e a esperança de pontos é 9. `P(X>=11)=346126/D` (aprox. 10,5889%). Para cada dezena `P(i∈S)=0,6`; para par `P(i,j∈S)=15*14/(25*24)=0,35`; covariância entre indicadores de dezenas diferentes dentro do sorteio = -0,01, correlação = -1/24. Para grupo de `r` dezenas fixas, `P(grupo⊆S)=C(25-r,15-r)/D`, `r≤15`. A análise de pares e trios deve usar esse baseline e não independência entre dezenas no mesmo sorteio.

A repetição entre dois concursos independentes tem a mesma hipergeométrica, média 9. Quantidade de ímpares: hipergeométrica com K=13, n=15. Soma das dezenas: esperança 195. Moldura 16, miolo 9. Frequências por categorias dependem do tamanho do grupo; nenhuma categoria torna uma combinação individual mais provável sob uniformidade.

### 4.1 Representação binária e complemento

`uint32` com apenas os 25 bits inferiores. Bit `i-1` representa a dezena `i`. Validar `0 <= mask < 2**25` e `mask.bit_count()==15`. Implementar encode/decode, `hits=(a&s).bit_count()`, distância de Johnson `dJ=15-h`, distância de Hamming `2*dJ`. Complemento `C(A)=((1<<25)-1)^A` tem 10 bits; `h(A,S)=5+|C(A)∩C(S)|`. Armazenar máscaras de sorteio em ordem estável; `D*4` bytes = 13.075.040 bytes (~12,47 MiB) para o universo bruto.

### 4.2 Cobertura exata de 14 e 15

Para portfólio de `m` jogos diferentes, `P(max hits=15)=m/D`. Cada jogo tem 150 vizinhos com exatamente 14 pontos e a própria combinação, total 151. Definir `B1(A)={S:dJ(A,S)<=1}`. `P(max hits>=14)=|∪B1(A)|/D`. É possível calcular sem enumerar o universo: gerar a própria máscara + 15*10 trocas de uma dezena presente por uma ausente, inserir em conjunto. Para jogos que compartilham no máximo 12 dezenas (`dJ>=3`), os B1 são disjuntos. Limite superior `min(D,151*m)/D`, atingível apenas quando existe configuração sem sobreposição. A cobertura de exatamente 14 como **melhor faixa** é `(|∪B1|-m)/D`. Se desejar `P(existe jogo com exatamente 14)`, usar união dos vizinhos sem o centro; pode incluir sorteios em que outro jogo faz 15. Não confundir as duas métricas. A cobertura de 15 não precisa de algoritmo genético para `m` fixo: é invariante.

Se um jogo acerta 15, os pontos de outro são sua interseção com o vencedor. Isso explica premiações simultâneas, não uma probabilidade maior de ganhar o prêmio principal. Expor número de resultados cobertos, sobreposição, eficiência da cobertura `|∪B1|/(151*m)` e distribuição de acertos por cenário.

### 4.3 Fechamentos e design combinatório

Aposta de `v` dezenas (15≤v≤20 nas regras consideradas, parametrizar) equivale a `C(v,15)` jogos simples; preço = custo unitário * combinações, salvo tabela oficial específica. Fechamentos reduzidos: declarar universo, número de jogos, condição de garantia e prova enumerativa. Não prometer garantia incondicional. Para fechamento completo com `s` dezenas sorteadas dentro de universo `v`, multiplicidade de faixa k = `C(s,k) C(v-s,15-k)` (combinações inválidas valem zero).

Testar estruturas neutras: aleatória distinta, dispersa, concentrada (14 comuns), híbrida (10 comuns), grupos com alta correlação interna e menor externa, blocos equilibrados, permutações cíclicas e designs aproximados de pares/trios. Para frequência individual `r_i` no portfólio, `sum r_i=15*m`, ideal médio `0,6*m`; minimizar desbalanceamento como objetivo opcional, não como garantia de prêmio. Para m múltiplo de 5, equilíbrio individual exato é possível em estruturas apropriadas; com m=5 e cada dezena presente 3 vezes, soma de acertos =45 para todo S. BIBD completo só quando parâmetros inteiros e design realizável: `vr=bk` e `λ(v-1)=r(k-1)`; para v=25,k=15, nem todo m permite equilíbrio exato de pares. Não impor BIBD impossível.

## 5. Dados, regras financeiras e persistência

### 5.1 Importação e qualidade

Importar XLSX/CSV por caminho local, reconhecer cabeçalhos e formatos de data pt-BR, validar IDs, unicidade, 15 dezenas inteiras válidas, datas coerentes e lacunas. Duplicata idêntica de concurso é idempotente; conflito deve entrar em quarentena e exigir resolução explícita. Não preencher lacunas artificialmente. Rejeitar sorteios inválidos. Armazenar arquivo bruto imutável, SHA-256, origem, data de coleta, versão do parser, contagem de linhas e relatório de erros. Nova importação cria versão da base e não altera resultados antigos de experimentos.

Importação oficial de sorteios, rateios e preços é fase separada: pesquisar documentação e termos vigentes da Caixa, utilizar fonte oficial verificável, cache local, timeout, retentativa limitada e respeito às condições de uso. Não inventar endpoint, não contornar bloqueio. Permitir importação manual se API indisponível. Comparar concurso, data e conjunto de dezenas com a base fornecida; validar ordem de extração apenas quando fonte oficial a fornecer. Diferenças vão para relatório e aprovação. Sem depender da rede para rodar as fases iniciais.

### 5.2 Regras monetárias e modos

Configuração de referência usada nos estudos (não assumir vigência eterna): preço 350 centavos, prêmios fixos 11=700, 12=1400, 13=3500; 14 e 15 variáveis. Configurar `fixed_reference` e `historical_actual` como modos distintos. Verificar regras, datas de vigência e preços oficiais antes de afirmar que são atuais. Registrar fonte e versão. Em modo histórico, preço e regras disponíveis antes de cada concurso; rateios efetivamente realizados só entram na avaliação posterior. Nunca utilizar o valor final do prêmio ou número de ganhadores do concurso-alvo como feature preditiva. Para cenários de rateio, registrar premissas e explicitar que o pagamento observado pode mudar em contrafactual com novos ganhadores. Não inferir zero quando dado ausente; marcar `unknown` e mostrar resultado parcial só das faixas fixas ou cenários declarados. Concursos especiais, regras de acumulação e preços variáveis requerem versões separadas.

Para portfólio `A_1..A_m`, `R_f(S)=sum r(h(A_j,S))`, r(11)=700,r(12)=1400,r(13)=3500 e r=0 nas demais **apenas no modo de receita fixa**. `C=m*350`; `saldo=R-C`; `perda=max(C-R,0)`; `custo_líquido=C-R`; `recuperação=(R>=C)` para C>0; lucro `(R>C)`, empate `(R=C)`, perda integral `(R=0)` para C>0. Zero apostas: C=R=0, saldo zero; taxas de retorno/recuperação por aposta N/A, não 100% artificial. Medir também `P(R>=0,25*C)`, 50%, 75% e 100%. Guardar receita fixa e variável separadas.

Sob uniformidade, esperança fixa por jogo = `(286650*7+54600*14+4725*35)/D = R$ 0,8982993551071354`; retorno relativo ~25,6657%; custo líquido esperado considerando apenas fixos ~R$ 2,6017006449 por jogo. Independentemente da correlação dos jogos, `E[R_f]=m*E[r]`. Desigualdade de Markov: `P(R_f>=C) <= E[R_f]/C`, aproximadamente 25,67%, sem incluir 14/15. Se C não for múltiplo de 700, limiar discreto mínimo `700*ceil(C/700)`; limite pode ser refinado usando esse valor. Não vender otimização da probabilidade de recuperar custo como redução da perda média esperada. A diferença do modelo de não apostar é obrigatória nos painéis de risco.

### 5.3 Banco e contratos de dados

Entidades mínimas (nomes podem ser ajustados mantendo contratos):

- `dataset_version(id, source, sha256, imported_at, parser_version, min_contest, max_contest, quality_status)`;
- `draw(dataset_id, contest_id, draw_date, mask, ordered_balls_json)`; chave composta, restrições e ordem crescente;
- `rule_version(id, effective_from, effective_to, price_cents, fixed_prizes_json, source, verified_at)`;
- `payout(dataset_id, contest_id, hits, prize_cents_nullable, winners_nullable, source, observed_at)`;
- `model_version(id, family, code_hash, parameters_json, feature_schema, status, created_at)`;
- `experiment(id, config_hash, dataset_hash, code_hash, seed, mode, split, status, started_at, finished_at, artifact_dir)`;
- `forecast(experiment_id, model_version, target_contest, train_end, portfolio_hash, predicted_at, is_prospective, budget_cents, metadata_json)`;
- `forecast_ticket(forecast_id, ticket_index, mask)`; unicidade de máscara por forecast;
- `evaluation(forecast_id, actual_draw_id, hits_counts_json, fixed_revenue_cents, variable_revenue_cents_nullable, cost_cents, complete_payout, metrics_json)`;
- `model_decision(experiment_id, decision_at_contest, champion, challenger, metric, effect, uncertainty, correction, reason)`.

Para backtests grandes, salvar previsões e avaliações em Parquet/CSV particionado com schema e hashes; banco mantém catálogo e índices dos artefatos, não precisa duplicar milhões de linhas. Interface deve permitir auditoria por concurso, filtro e exportação. Nunca sobrescrever previsão registrada depois de revelar resultado; criar nova versão.

## 6. Motor de estatística e investigação de hipóteses

Manter registro de cada hipótese com ID, descrição, premissas, dados exigidos, feature calculada, janela temporal, baseline, teste, efeito esperado, método de correção, status e referências. Não contar uma fórmula descritiva como modelo preditivo validado. Implementar métodos comuns primeiro e registrar o restante como experimental até existir teste real.

| ID | Método | Implementação / uso verificável |
|---|---|---|
| M01 | Lei dos Grandes Números | Frequência acumulada e erro relativo frente a 0,6; gráfico de convergência |
| M02 | Regressão à média | Frequência futura condicionada a desvios anteriores; distinguir convergência de compensação |
| M03 | Hipergeométrica | Probabilidades exatas de pontos, categorias e repetição de dezenas |
| M04 | Binomial | Frequência individual em n concursos; intervalos e testes |
| M05 | Escore Z | `(observado-0,6*n)/sqrt(0,24*n)` com incerteza e ajuste de multiplicidade |
| M06 | Bayes | Shrinkage das probabilidades para 0,6 e análise de incerteza; ver seção 9 |
| M07 | Markov | Transições presença/ausência e ordens superiores, testadas contra 0,6 |
| M08 | Frequência acumulada | Contagens desde concurso 1, ranking quente/frio com empate determinístico |
| M09 | Médias móveis | Janelas 5,10,25,50,100,200,500; avaliar antes do alvo |
| M10 | Média móvel exponencial | EWMA e meias-vidas configuráveis; normalizar e validar |
| M11 | Ciclos | Tempo até cobertura das 25 dezenas; comparar com simulação nula |
| M12 | Sobrevivência/atrasos | Atraso consecutivo, hazard empírico, amostras por atraso, baseline 0,6 |
| M13 | Pares | 300 pares; frequência conjunta e desvios do baseline 0,35 |
| M14 | Trios | 2.300 trios; usar probabilidade conjunta correta, shrinkage e multiplicidade |
| M15 | Entropia | Entropia empírica e vieses de estimação; não confundir marginal e conjunta |
| M16 | Grafos | Nós=dezenas; arestas=desvios de coocorrência; comunidades exploratórias |
| M17 | Conjuntos | Interseção, complemento, união e inclusão-exclusão |
| M18 | Códigos | Distância de Johnson, packing, distribuição de distâncias |
| M19 | Blocos balanceados | Balanceamento individual, de pares/trios e restrições de viabilidade |
| M20 | Fechamentos | Garantias condicionais, verificação exata e custo em jogos equivalentes |
| M21 | Fourier | Periodograma de séries binárias, significância via simulação nula |
| M22 | Monte Carlo | Simulação de sorteios uniformes válidos, controle de erro e seeds |
| M23 | Mudança estrutural | Pontos de mudança, efeitos por período e estabilidade |
| M24 | Informação mútua | Dependências temporais e não lineares, estimativa corrigida por amostra |
| M25 | Cobertura | União de regiões de acerto e avaliação de prêmios |
| M26 | Pareto | Soluções não dominadas, fronteira por orçamento |
| M27 | Algoritmos genéticos | Busca multiobjetivo com invariantes e reavaliação exata |
| M28 | Valor esperado | Receita fixa, cenários de rateio, custo e esperança |
| M29 | Testes | Hipóteses, qui-quadrado, runs, autocorrelação, correções e simulação |
| M30 | Risco | Distribuição de perdas, quantis, CVaR, drawdown e sequências |

### 6.1 Frequências, equilíbrio e atrasos

Para `n` concursos prévios, `E[count_i]=0,6*n`, `sd=sqrt(0,24*n)`. A faixa normal aproximada de 95% por dezena não é faixa simultânea para 25. Para frequência acumulada condicional após n concursos com c aparições, a expectativa após k concursos futuros é `(c+0,6*k)/(n+k)`; não há necessidade de compensar o déficit absoluto. Para um atraso pré-especificado de d sorteios, probabilidade nula `0,4**d`; a probabilidade de presença no próximo sorteio permanece 0,6 sob independência. Para investigar empiricamente, calcular denominador por atraso exato e por atraso pelo menos d, marcar censura no início, estratificar períodos e exibir intervalos. Não confundir essas duas definições.

Calcular frequências quente/fria para janelas móveis e acumuladas, ranks com empates definidos por RNG independente do alvo, streak de presença/ausência, dias desde última presença quando confiável, mudanças de rank, Z-score, EWMA e interações pré-especificadas. Registrar o número de modelos/janelas realmente tentados. Para cada janela, comparar frequência futura de grupos atrasado, neutro e adiantado e verificar estabilidade por período. Frequências e rankings nunca incluem o concurso-alvo.

### 6.2 Uniformidade, dependências e posição de extração

- Teste marginal: `counts_i` sob sorteios independentes tem variância `n*0,24` e covariância `-n*0,01`. Para uniformidade global das 25 contagens, usar `sum((counts_i-0,6*n)**2)/(0,25*n)` como aproximação qui-quadrado com 24 graus de liberdade. Validar via simulação de sorteios uniformes de 15 sem reposição; não usar Pearson multinomial ingênuo para as 15 bolas dependentes. Exibir p bruto, tamanho do efeito, p corrigido e premissas.
- Pares e trios: comparar contagem com probabilidade hipergeométrica de inclusão; correlações negativas dentro do mesmo sorteio são naturais. Para significância global/individual, usar simulação nula que preserve exatamente 15 dezenas por concurso e ajuste para os grupos avaliados. Não interpretar centenas de desvios nominais como prova de viés.
- Posição de extração: 25 dezenas × 15 posições; baseline `1/25` por posição se a ordem for uniforme. Verificar se a fonte realmente guarda ordem de extração. Testar matriz global com simulação de permutações sem reposição; corrigir múltiplos testes e comparar épocas. Se ordem não confiável, desativar módulo, não fabricar dados.
- Tempo: autocorrelações, runs, transições de Markov, informação mútua, Fourier, detecção de mudanças e estabilidade entre blocos cronológicos. Simulações devem preservar a estrutura de cada sorteio. Registrar escolha de lags/janelas antes de testar. Não atribuir anomalias a equipamento, bola ou fraude sem evidência externa.
- Estatística exploratória do histórico completo não é previsão. Usar subamostras, efeitos e incerteza; separar hipóteses confirmatórias novas para concursos futuros.

## 7. Engine de avaliação exata e Monte Carlo

### 7.1 Interfaces de domínio mínimas

```python
encode(numbers: Iterable[int]) -> int
decode(mask: int) -> tuple[int, ...]
hits(ticket: int, draw: int) -> int
validate_portfolio(tickets: Sequence[int], budget_cents: int, rules: Rules) -> None
coverage_14plus(tickets: Sequence[int]) -> CoverageReport
exact_evaluate(tickets: Sequence[int], rules: Rules, payout_scenario: PayoutScenario | None) -> EvaluationReport
monte_carlo_evaluate(tickets: Sequence[int], rules: Rules, sample_size: int, seed: int) -> EvaluationReport
```

`EvaluationReport` deve conter metodologia (`exact`/`mc`/`historical`), tamanho da amostra, denominadores, cobertura 14/15, prêmios por faixa, distribuição de melhor faixa, total de prêmios por resultado, distribuição de receita e saldo, taxa de recuperação, perda integral, perda esperada, quantis e CVaR. Indicadores de receita variável ausente são N/A; receita fixa permanece separada. Usar schema versionado e testes de consistência. Separar `P(existe prêmio)` de `E[número de prêmios]`; não chamar lucro de múltiplas premiações.

### 7.2 Processamento

Gerar universo de 3.268.760 máscaras com `itertools.combinations` ou combinadic; cache binário imutável com versão e checksum. Calcular popcount por `int.bit_count`, lookup table de 16 bits, função vetorizada disponível ou Numba, sempre conferindo com referência simples. Processar lotes configuráveis (ex.: 32k–256k) e acumular histogramas em centavos inteiros; não manter matriz de todas as soluções × todos os sorteios na memória. Reutilizar avaliações por máscara/assinatura canônica quando seguro; permutações de dezenas equivalem sob uniformidade, mas **não** necessariamente em histórico ponderado. Cache precisa incluir regra e modelo de probabilidades.

A cobertura 14+ é exata por vizinhança, sem Monte Carlo; não tentar estimar evento raro apenas por poucos sorteios simulados. Na busca inicial, Monte Carlo com amostras uniformes válidas e sementes fixas compartilhadas entre candidatos (common random numbers), calcular erro padrão/intervalos. Amostras novas independentes para rechecagem; evitar otimizar ruído do mesmo conjunto simulado. Reavaliar finalistas exatamente. Comparar método exato com Monte Carlo para testes pequenos e grandes; resultado aproximado deve ser explicitamente rotulado.

Avaliação de portfolio fixo no modelo uniforme é independente de histórico; não enumerar universo a cada concurso se apenas permutação de nomes do mesmo template. Para 14/15, evitar enumeração completa quando método de vizinhança resolve. Incluir benchmark de throughput, tempo e memória reais. Definir perfis `quick` e `full`, limites de CPU/RAM e cancelamento seguro; não prometer tempo fixo antes de benchmark.

## 8. Otimização combinatória multiobjetivo

### 8.1 Formulação e metas

Por orçamento fixo `B` e número `m=floor(B/preço)` ou `m` escolhido pelo usuário, espaço de soluções = conjuntos de m jogos distintos. Objetivos calculados separadamente, minimização/maximização explícita:

1. Maximizar cobertura única 14+ (ou minimizar sobreposição), com `P15=m/D` registrada como invariante.
2. Maximizar `P(receita fixa>=custo)` e, opcionalmente, recuperação 50%; manter diferença entre prêmios fixos e total.
3. Minimizar `P(receita fixa=0)` e risco de perda/CVaR; medir consequências de maior concentração.
4. Minimizar custo bruto para meta de cobertura quando comparar m distintos. Minimizar prejuízo esperado apenas quando variável de custo ou modelo de pagamento efetivamente o altera. Sob uniformidade com m fixo, a esperança fixa é constante: não usá-la como critério ilusório de seleção.
5. Métricas secundárias: equilíbrio individual, pares/trios, distância mínima, múltiplos prêmios e simplicidade. Não tratar equilíbrio ou múltiplas premiações como benefício financeiro automático.

Comparar `m=0,1,2,3,4,5,6,8,10,16,20` com limites configuráveis. Preservar casos de 2,4,6,10 da pesquisa anterior. Valores-padrão de orçamento R$ 7/14/21/35 são referências de **simulação**, não sugestão para gastar. Quando m=0, excluir métricas de taxa indefinida. Separar fronteiras por m e comparar depois custo × objetivos. Não ocultar alternativa zero.

### 8.2 Algoritmos

- Baselines: aleatório sem duplicata; modelos disperso, concentrado, híbrido e agrupado; templates fixos e balanceados; incluir legado exatamente para regressão. Configuração dos templates e seed explícitas.
- Busca greedy: escolher máscaras com maior ganho marginal de cobertura/objetivo, com restrição de unicidade e orçamento; iniciar de várias soluções e registrar limite computacional. Pode usar cobertura como conjunto de vizinhos e índices invertidos.
- Busca local: trocar uma dezena, substituir um jogo inteiro, mover entre grupos, alterar núcleo ou permutar posições, aceitando apenas solução válida; aplicar multi-start. Para um objetivo sob restrições, comparar com referência simples.
- NSGA-II via `pymoo`: cromossomo de m máscaras ou estrutura discreta equivalente; geração inicial mista; cruzamento por subconjuntos de jogos ou dezenas, mutação por trocas, reparo para 15 bits e jogos únicos; deduplicar portfólios por máscaras ordenadas. Usar seleção não dominada e diversidade; preservar elites. NSGA-III opcional se muitos objetivos. Não codificar como vetores contínuos arredondados sem reparo validado.
- CP-SAT/OR-Tools: quando apropriado, escolher m jogos de um conjunto candidato finito, restrições de cobertura, frequência e distância; modelar indicadores de resultado coberto via OR e maximizar soma. Informar se solução é ótima para pool restrito, factível com gap, ou heurística. Não afirmar ótimo global sem certificado ou enumeração completa. Pool e critérios versionados.
- Otimização de Pareto: `A` domina `B` se não é pior em todos os objetivos e melhor em pelo menos um. Guardar valores brutos e objetivos com sentido explícito; tolerância numérica documentada. Calcular fronteira com testes; métricas de estabilidade (hipervolume com referência fixa, diversidade e gap quando há limite). Não impor um único escore arbitrário como verdade. Permitir seleção de compromisso visualmente e cenários de restrição `coverage>=alvo`.

Perfil inicial proposto, **não validado**: quick pool 500–2.000 candidatos, 32–64 indivíduos, 20–40 gerações, amostra MC 20.000–50.000; full pool maior, população 128–256 e 100+ gerações se benchmark permitir. Exato para finalistas, controle de tempo, possibilidade de pausar/cancelar execução local. Ajuste de parâmetros só com dados anteriores ao alvo se forem usados para hipóteses históricas; não calibrar ao conjunto de teste.

### 8.3 Otimização sem e com hipótese preditiva

Dois motores independentes, com logs separados: (A) `uniform_combinatorial`, avaliado exatamente sob sorteios equiprováveis; (B) `predictive_experimental`, no qual pesos/probabilidades provêm de modelos treinados apenas no passado. A nunca deve receber rótulos futuros; B só pode superar A em status oficial de modelo se passar critérios científicos da seção 10. Não misturar pesos de IA com probabilidade matemática uniforme sem indicar a mudança de hipótese. Guardar fronteira e comparação com mesma m e regras.

## 9. Machine learning e modelos probabilísticos experimentais

### 9.1 Sequência de complexidade

1. Baseline uniforme marginal `p_i=0,6`; baseline conjunto `1/D`.
2. Frequências acumuladas e móveis, quente/frio, EWMA e modelos de compensação como hipóteses testáveis, não verdades.
3. Bayes com shrinkage: prior centrado em 0,6 (por exemplo Beta com concentração ajustada só no treino), posterior marginal aproximado; probabilidades de inclusão precisam ser reconciliadas com tamanho fixo do sorteio.
4. Regressão logística regularizada e modelos lineares de features por dezena.
5. Random Forest, Gradient Boosting, XGBoost, LightGBM e ensembles somente depois de baseline e calibração aprovados.
6. MLP, LSTM e Transformers opcionais e experimentais; série de apenas alguns milhares de concursos é pequena, risco elevado de overfitting. Não exigir GPU. Limitar parâmetros, early stopping, regularização e avaliação justa.
7. Modelos de dependência por pares/trios ou interação com validação; não usar milhares de parâmetros sem controle de complexidade.

Features: frequência por janela, desvio, posição/rank, streak, ausência, EWMA, mudança de regime, medidas de pares/trios com shrinkage, indicadores conhecidos antes do sorteio. O alvo é vetor binário de 25 com soma 15. Se usar uma linha por dezena, agrupar por concurso em cada split, nunca separar dezenas do mesmo sorteio entre treino e teste. Não incluir coluna de data futura não disponível; calendário conhecido pode ser analisado, mas não assumir relevância. Não usar frequência global calculada depois da data-alvo.

### 9.2 Probabilidade conjunta e calibração

Marginais calibradas devem estar em [0,1] e somar 15 por concurso, com método de projeção documentado. Isso por si só **não define uma distribuição conjunta**. Não calcular chance de 15 pontos como produto de 15 probabilidades marginais. Se precisar atribuir peso a combinações, utilizar modelo válido de subconjuntos de tamanho fixo, por exemplo `P(S)=prod(w_i para i∈S)/Z_15(w)` com pesos positivos e normalizador por polinômio simétrico elementar; calcular Z por programação dinâmica ou enumeração e conferir normalização. Neste modelo, pesos iguais recuperam uniformidade; marginais induzidas são calculadas pela distribuição, não confundidas com pesos de entrada. Alternativa: amostrador sem reposição corretamente especificado com validação da distribuição induzida. Explicitar quando joint log-loss não está disponível. Hipóteses de dependência exigem probabilidade conjunta válida ou avaliação estritamente empírica, sem atribuir chances numéricas injustificadas.

Métricas: Brier score médio dos 25 indicadores (baseline 0,24 por sorteio), log-loss marginal binário (baseline `-0,6 ln 0,6-0,4 ln 0,4`), log-loss conjunto quando normalizado (baseline `ln D`), calibração/reliability, distribuição de acertos, desempenho financeiro e cobertura. Brier e log-loss são proper scoring rules; não substituir por acurácia de dezenas isolada. Reportar diferenças pareadas por concurso e intervalos de incerteza; não misturar score marginal com log-loss conjunto.

## 10. Walk-Forward, Nested Walk-Forward e Champion–Challenger

### 10.1 Regra central: informação disponível antes do concurso

Para todo alvo `t`, a base de treinamento contém somente concursos com ID menor que t. Primeira iteração externa = concurso 1001; treinar/ajustar a partir de 1..1000. Iteração seguinte = 1002, histórico 1..1001. Continuar até 3843 (2.843 avaliações). Usar janela expansiva como padrão; janelas móveis apenas como opções explícitas. Não ordenar datas incorretamente nem embaralhar treino/teste. Parâmetros, normalização, rank, seleção de features, modelos, regras de desempate e escolha do portfólio devem ser determinados exclusivamente pelo passado do alvo. Pré-cálculo de prefix sums e features é permitido se causal e testado.

```text
para t de start até end (inclusive):
    H = histórico com concurso < t
    assert max(H.concurso) < t
    regras = regras conhecidas antes de t
    modelo = política de seleção causal(H, avaliações anteriores)
    previsao = modelo.gerar(H, orçamento, seed_derivada, regras)
    validar unicidade, orçamento, quantidade de dezenas e corte temporal
    persistir previsão + manifesto/hash em transação
    somente então consultar resultado t para avaliação
    calcular hits, prêmios, saldo, cobertura e métricas
    persistir avaliação e atualizar estado para t+1
```

O código deve impor a fronteira de informação, não apenas uma convenção. Função de treino recebe `HistoryView` imutável com corte; função avaliadora recebe resultado-alvo após registro. Backtest deve rodar com resultado t oculto da função de previsão. Para cada forecast: `train_end=t-1`, ou último concurso conhecido se lacuna aprovada, e `max_feature_source<t`. Mesmo quando todas as linhas estão carregadas, impedir acesso acidental ao futuro. Em testes, modificar resultados t..fim e exigir que previsões até t sejam idênticas; truncar base e repetir. Testar t=1001, 1002, 1003 e últimos concursos. Usar RNG derivado deterministicamente de seed global, versão, modelo, alvo e repetição (hash estável; não `hash()` variável do Python).

### 10.2 Validação aninhada

Para cada alvo externo, validar hiperparâmetros e seleção de modelo em splits temporais internos inteiramente anteriores ao alvo. Exemplo inicial para t=1001: treino inicial 1..600; validação progressiva 601..800; confirmação interna 801..1000. Para t=1002, expandir histórico até 1001; fronteiras internas podem mover por proporções ou tamanho fixo documentado (ex.: últimos 200 para confirmação). Não chamar janela externa expansiva de janela móvel; explicitar configuração. Nas validações internas, simular previsões concurso a concurso, não treinar usando o próprio resultado validado. Selecionar hiperparâmetros usando somente métricas internas, refazer treino com histórico admissível e gerar previsão externa. Para controlar custo computacional, permitir refit periódico predefinido, atualização incremental e cache com corte temporal, mantendo causalidade. Registrar quando modelo é refitado e quando é apenas reutilizado.

### 10.3 Controles e comparação justa

- Referência uniforme exata para cada estrutura e m. Para portfólios que mudam ao longo do tempo, recalcular ou usar cache por equivalência; a probabilidade de recuperação pode variar por alvo. Para somas de eventos com probabilidades nulas distintas, usar Poisson-binomial ou simulação condicional adequada, não binomial simples com p fixo sem justificativa.
- Controle aleatório com jogos distintos, mesma m, regras e calendário; no mínimo 100 repetições no modo completo, seeds independentes, reportar média e distribuição, e não apenas uma execução ruim.
- Controle por permutação dos nomes das dezenas em templates fixos; isola a contribuição do ranking histórico da estrutura combinatória.
- Controle de não apostar, como custo zero, não comparar taxa indefinida como sucesso.
- Comparar candidatos de forma pareada nos mesmos concursos; bootstrap por blocos se necessário para autocorrelação de diferenças, ou testes/simulações adequados sob nulo. Usar intervalos e tamanho de efeito; não interpretar p pequeno como lucro.
- Estatística rara: para m=10, em 2.843 concursos, número esperado de acertos de 15 é `2843*10/D ≈ 0,0087`; ausência de 15 pontos é normal. Usar cobertura exata como métrica central de 14+ e 15; não escolher modelos por um prêmio principal isolado no histórico.

### 10.4 Champion–Challenger e critérios de promoção

Estados: `baseline`, `experimental`, `observacao`, `challenger`, `champion`, `rejeitado`, `arquivado`. Champion inicial = referência uniforme/neutral, com fronteira combinatória, não modelo quente/frio escolhido retrospectivamente. Registrar protocolo de seleção antes de executar: métrica primária (ex.: Brier marginal ou log-loss conjunto quando disponível), critérios secundários financeiros/14+, orçamento e efeito mínimo relevante, número de hipóteses, janela de avaliação, nível alfa e método de correção. Sugestão inicial configurável: alfa 0,05, Holm ou Bonferroni para família confirmatória, Benjamini-Hochberg apenas para exploração; amostra mínima baseada em poder estatístico, com 500 concursos como piso operacional inicial, não garantia de suficiência.

Promover somente se melhoria fora da amostra atingir efeito mínimo e significância corrigida, sem degradação material nas restrições declaradas, com estabilidade temporal e ausência de vazamento. Comparar também estabilidade de calibração. Resultados financeiros históricos com poucos prêmios raros não bastam. Não promover modelo apenas por vencer muitos concorrentes, por lucro pontual ou por acertar dezenas quentes. Se evidência insuficiente, manter observação/baseline. Definir cadência de revisão (ex.: a cada 100 concursos, configurável e registrada) em vez de testes repetidos a cada novo resultado sem correção; para monitoramento sequencial, usar abordagem de gasto de alfa/e-values validada antes de declarar significância. Registrar decisão e razão, inclusive rejeição. Não usar dados do futuro para revisar retrospectivamente decisões já registradas.

### 10.5 Validação prospectiva

A partir de 3844 ou primeiro concurso realmente desconhecido na implantação, registrar protocolo, versão, data/hora, corte, máscara, modelo, orçamento simulado e hash antes da publicação do sorteio. Não rotular registros retroativos como prospectivos. Após importar resultado, conferir previsão imutável. Se já houve sorteios após 3843 antes de instalar, tratá-los como retrospectivos e começar prospectivo no próximo genuinamente desconhecido. Não buscar automaticamente novas apostas nem aumentar valor. A atualização é uma rotina local acionada pelo usuário ou cron explicitamente configurado, com simulação apenas.

## 11. Motor financeiro, risco e análise de eficiência

Relatórios por concurso, modelo, orçamento, período e faixa: número de apostas, prêmios 11–15, quantidade de concursos com prêmio, múltiplos prêmios, custo bruto, receita fixa, receita variável conhecida, saldo, custo líquido por aposta, custo líquido por cobertura de 14+ e por oportunidade de 15 (definir denominador), ROI `(R-C)/C`, recuperação `R/C`, taxas de lucro/empate/prejuízo, perda integral, quantis, CVaR de perda e pior sequência. Para CVaR discreto, documentar tratamento de massa no quantil; separar perda não negativa e saldo negativo. Drawdown: queda do saldo acumulado a partir de seu pico (incluir saldo inicial zero), reportar máximo. Usar números inteiros para dinheiro e float64 apenas para probabilidades/indicadores. Não dividir por zero; desconhecidos não viram zero.

Comparar estruturas em mesmo m e calendário, com tabela de Pareto e intervalos. Em simulação exata uniforme, a esperança de premiação fixa deve ser invariável para o mesmo m; diferenças observadas no histórico não são automaticamente diferenças de expectativa futura. Risco de receber zero pode aumentar com concentração mesmo que frequência de recuperação melhore. Expor ambos. Quando 14/15 desconhecidos, mostrar claramente `resultado parcial (11–13)` e a contagem dos prêmios variáveis; não afirmar prejuízo total real se há prêmios faltantes. Cenários de rateio hipotéticos devem ser separados da contabilidade histórica.

Incluir alertas de orçamento, nenhum estímulo de recuperação de perdas, nenhum indicador de "aposta imperdível", nenhuma escalada automática. Permitir cenários com custo zero. Não confundir prêmio acumulado com maior probabilidade de acerto; condições de pagamento podem alterar valor esperado. Não sugerir investimento, crédito ou reinvestimento.

## 12. Interface Streamlit e usabilidade

Design limpo, profissional, responsivo, português pt-BR, moeda R$, datas dd/mm/aaaa, número de combinações inteiro e porcentagens precisas (até 6–8 casas para eventos raros); cores acessíveis, legendas, tooltips e texto para status. Não utilizar visual de cassino, gamificação de perdas, contagem regressiva ou incentivo ao gasto. Toda página deixa claro o modo simulado e estado da base. Dados dos painéis vêm do motor, não hardcode de resultados narrativos. Deve funcionar offline após instalação e importação.

Páginas e critérios:

1. **Visão geral:** dataset, último concurso, qualidade, D, resumo do experimento selecionado, status de hipóteses, custo e perdas, ressalva sobre 14/15 ausentes. Comparação com nulo e não apostar.
2. **Base de sorteios:** importador de XLSX/CSV, preview, validação, lacunas, origem, hash, ordem de extração, conflitos, datas de vigência e atualização manual. Filtrar concurso e exportar relatório de integridade.
3. **Laboratório estatístico:** mapa 5×5 de frequência, gráfico de convergência, intervalos, atrasos, pares/trios, correlações, testes, período e janelas selecionáveis; explicações de baseline e multiplicidade.
4. **Cobertura combinatória:** configuração de m/orçamento, estruturas e análise de máscaras simuladas, interseções, matriz de distância, contagem de cobertura exata 14/15, simetria e equilíbrio; importação manual de portfólio para avaliação. Não apresentar combinações como prognóstico comprovado.
5. **Backtesting:** start=1001/end=último disponível, escolha dos modelos, seeds, modos financeiro e quick/full, execução local com progresso real e cancelamento, exportação; auditoria por concurso (dados anteriores, previsão, resultado, acertos e custos). Modo aninhado e controle aleatório.
6. **Otimização:** selecionar restrições/objetivos, iniciar/parar experimento, mostrar métricas de desempenho computacional, fronteira de Pareto, gráfico de dispersão e comparação com baselines; indicar avaliação aproximada/exata e limite/ótimo certificado ou heurística.
7. **Modelos:** catálogo M01..M30 e ML, versões, scores e calibração, estado Champion–Challenger, testes e correções, histórico de decisões. Marcar explicitamente módulos pendentes.
8. **Financeiro e risco:** receita por faixa, custos, drawdown, intervalos, perda total, recuperação, saldo acumulado, comparação de cenários e zero aposta. Mostrar sempre se faltam rateios.
9. **Auditoria e exportação:** manifesto, versão de dados, seed, código, parâmetros, métricas por concurso, relatório, logs, arquivo CSV/JSON e Parquet quando configurado. Relatório de validação sem dados inventados.
10. **Configurações:** caminho de dados, perfis, orçamento máximo, regras, CPU/RAM, seeds, janelas e critérios de promoção. Mudanças criam novo experimento/versionamento. Módulos de rede desligados por padrão.

Componentes devem tratar estado vazio, arquivo inválido, dependência ausente, cancelamento e erro com mensagens úteis. Processos longos rodam em worker local controlado, status persistido e botão de cancelar; não travar interface nem declarar progresso fictício. Sem autenticação/servidor remoto na versão local; se API futura, bind localhost por padrão e proteger uploads, validar tamanho/caminhos.

## 13. CLI, configuração, automação local e artefatos

CLI desejada (implementar com argparse/Typer; documentar exatamente os comandos reais):

```bash
python -m lotolab import --file data/raw/loto_facil_asloterias_ate_concurso_3843_sorteio.xlsx
python -m lotolab validate-data
python -m lotolab theory --tickets 2 4 6 10
python -m lotolab legacy-audit --archive reference/lotofacil_auditoria.zip
python -m lotolab backtest --start 1001 --end 3843 --config configs/quick.yaml
python -m lotolab backtest --start 1001 --end 3843 --config configs/full.yaml
python -m lotolab optimize --config configs/full.yaml
python -m lotolab report --experiment ID
python -m lotolab prospective-register --config configs/prospective.yaml
python -m lotolab prospective-evaluate --contest N
streamlit run src/lotolab/ui/app.py
```

`prospective-register` registra previsão **simulada** somente quando há novo concurso futuro identificável, sem interação com site de apostas. Não transmitir dinheiro ou realizar transação. Se data oficial desconhecida, registrar a limitação e não falsificar timestamp de anterioridade.

Configuração proposta (valores iniciais, ajustáveis e não validados):

```yaml
project: LotoLab
seed: 20261202
mode: research_simulation
source:
  historical_file: data/raw/loto_facil_asloterias_ate_concurso_3843_sorteio.xlsx
  official_sync_enabled: false
rules:
  mode: fixed_reference
  ticket_cents: 350
  fixed_prizes_cents: {11: 700, 12: 1400, 13: 3500}
  variable_payout_policy: unknown
backtest:
  start: 1001
  end: 3843
  expanding: true
  windows: [5, 10, 25, 50, 100, 200, 500]
  random_replicates: 100
  nested: true
  initial_train: 600
  inner_tune: 200
  inner_validation: 200
  refit_every: 20
portfolio:
  sizes: [0, 1, 2, 3, 4, 5, 6, 8, 10]
  max_budget_cents: 3500
  require_unique: true
  real_betting_enabled: false
optimizer:
  method: nsga2
  population: 64
  generations: 40
  mc_samples: 50000
  exact_finalists: true
  objectives: [coverage14plus, recovery_fixed, loss_integral]
validation:
  alpha: 0.05
  correction: holm
  min_review_contests: 500
  review_every: 100
  predictive_promotion: false  # ativar apenas após protocolo confirmatório definido
execution:
  batch_size: 131072
  max_workers: 2
```

Não usar os valores da configuração como sugestão financeira. `quick.yaml` reduz custo computacional, mas não omite validações essenciais; `full.yaml` executa pesquisa completa e `prospective.yaml` congela protocolo. Validar schema e combinações de parâmetros. Cada execução tem ID, pasta `outputs/<id>/`, `manifest.json`, `metrics.json`, `predictions.parquet` ou `.csv`, `evaluations`, `pareto` quando aplicável, `report.md`/HTML, `run.log`, `config.resolved.yaml`, hashes e tempos reais. Nunca sobrescrever execução anterior. Exportação CSV deve ser compatível com Excel pt-BR (delimitador/encoding documentados). Permitir retomar execução interrompida somente se hashes e configuração coincidirem, com idempotência.

## 14. Testes obrigatórios e exemplos de aceite

### 14.1 Matemática e propriedades

- D=3268760; histograma de pontos da seção 4 soma D; expectativa 9; prêmio principal de m distintos é m/D.
- Encode/decode round-trip de dezenas, rejeitar valores inválidos, 15 únicos; `hits` igual a interseção Python de sets; complementaridade `hits=5+hits_complemento`.
- 151 vizinhos distintos com `hits>=14` por máscara, 150 exatamente 14; união de duas bolas disjuntas quando interseção ≤12; testar também interseções 13/14 e portfólio duplicado rejeitado. Verificar diferença entre melhor faixa 14 e existe 14.
- Probabilidades exatas de faixas 11–15; retorno fixo esperado R$0,8982993551071354 por aposta dentro de tolerância `1e-10`; esperança fixa do portfólio proporcional a m em estruturas diferentes.
- 2 jogos com interseção 5: não podem ambos obter >=11; probabilidade de algum prêmio `2*346126/D` e de recuperação fixa com custo R$7 `2*(286650+54600+4725)/D`. Excluir 14/15 apenas no modo fixo. Validar separadamente lucro, empate e múltiplas premiações.
- Fechamento completo de 16 dezenas gera 16 jogos únicos; se 12 das 16 foram sorteadas, há 12 prêmios de 11 e 4 de 12, receita fixa R$140. Se 15 foram sorteadas, há 15 prêmios de 14 e 1 de 15. Garantias condicionais verificadas por enumeração.
- Cinco jogos balanceados com cada dezena em três jogos: soma de acertos 45 em todos os cenários testados. Não inferir garantia de prêmio.
- Marginais 0,6, soma 15, covariância -0,01, baseline de pares 0,35; teste de uniformidade validado por simulação; modelo conjunto uniforme normaliza a 1.
- Markov bound da recuperação fixa, ROI, drawdown, quantis, CVaR, ausência de rateio, orçamento zero, moedas em centavos, arredondamento e datas de vigência.
- Dominância de Pareto, restrições de cardinalidade/orçamento, crossover/mutação/reparo, integridade da fronteira; nenhuma solução inválida persiste. Comparar coverage exato por vizinhos e enumeração em exemplos.

### 14.2 Dados e regressão

- Importar o XLSX real, detectar header e ordem, conferir fixtures da seção 2, 3.843 IDs, 57.645 dezenas, todas as frequências. Testar cabeçalho diferente, duplicata idêntica/conflitante, lacunas e valores inválidos em fixtures sintéticas.
- Reexecutar o legado a partir da lógica e arquivos reais, comparar resultados JSON e CSV; documentar discrepâncias entre outputs reais e descrições antigas. Critério: nenhuma alteração silenciosa para atingir valores de referência. Testar o modelo Hibrido/Quentes50/2 jogos com fixture fornecida. Conferir agregados com registros linha a linha.
- Backtest 1001..3843: 2.843 avaliações por modelo completo; somas por faixa consistentes; registros completos para os 44 modelos legados (125.092). Random control é agregado à parte. Nenhuma previsão acessa alvo/futuro.
- Testes de vazamento: trocar resultado t e todos posteriores, previsões até t devem ser byte-a-byte iguais exceto timestamps; alterar futuro não muda features prévias; não permitir tuning usando outer holdout. Repetição com mesma seed reproduz artefatos determinísticos.
- Previsão prospectiva imutável, avaliação posterior separada, idempotência, hashes e controle de versões. Testar recuperação de interrupção.

### 14.3 Integração, performance e interface

- Instalação limpa, comandos do README funcionam em ambiente documentado; `pytest` e lint sem erros críticos. Executar smoke test end-to-end importação → cálculo teórico → backtest pequeno → relatório → interface.
- Testar modo offline, rateio ausente, fonte indisponível, erro de formato, m=0, orçamento insuficiente, cancelamento e reinício. Sem chamadas externas não autorizadas.
- Benchmark com universo real e pelo menos um portfólio de 10 jogos: registrar tempo, pico de memória, hardware/versões; não usar número ilustrativo como medição. Comparar resultado exato e Monte Carlo com tolerância explicada.
- Interface mostra métricas reais e estado correto; filtros e exportação funcionam; tela não congela ao executar experimento; logs de progresso verificáveis. Testar estado vazio e acessibilidade básica.
- `pytest -q` e `ruff check` documentados; se testes demorados, marcar `slow` e rodar subset na rotina rápida, suíte completa antes de release. Não ignorar falhas sem justificativa explícita.

## 15. Segurança científica, rastreabilidade e limites

Definir versão semântica da aplicação, schema e configuração. Manifesto inclui hash do código/revisão Git, dataset e arquivos, regras, seed global, seeds derivadas, método, dependências, horário, corte, CPU, status e erros. Tornar outputs de pesquisa comparáveis. Arquivos de previsão não contêm credenciais. Dados públicos ou fornecidos pelo usuário permanecem locais. Não depender de serviços pagos.

Nunca esconder modelos malsucedidos; registrar todos os experimentos relevantes e famílias de hipóteses. Não apresentar apenas o melhor backtest, não refazer teste repetidamente até obter p baixo, não usar dados já examinados como confirmação independente. Evitar seleção do melhor modelo por 14/15 isolados. Não atribuir previsibilidade a viés histórico sem replicação e teste prospectivo. Registrar explicitamente hipóteses sem evidência e a diferença entre otimização de cobertura e melhora da previsão. O resultado padrão, se nada superar o nulo, é manter nulo e informar que a loteria permanece aleatória no modelo adotado.

## 16. Roteiro de implementação e entregáveis por fase

**Prioridade:** entregar um produto mínimo funcional cedo, depois evolução; não implementar IA antes de validar a matemática e os dados. Todas as fases devem conservar compatibilidade de contratos ou fornecer migração.

| Fase | Entrega verificável | Gate de aprovação |
|---|---|---|
| 0 — Bootstrap | Repo, dependências, configuração, README, plano, status, fixtures, importação do material legado | Instalação limpa; caminhos e arquivos reconhecidos; versões registradas |
| 1 — Motor matemático | Importador, SQLite, bitmask, probabilidades, cobertura 14+, avaliação exata e MC, regras financeiras | Todos os invariantes e fixtures de dados passam; relatório teórico reproduzível |
| 2 — Simulador | Templates e 44 modelos legados, auditoria, Walk-Forward 1001–3843, 100 controles, relatórios e UI mínima | Regressão e testes de vazamento; resultado real registrado com limites de rateio |
| 3 — Pesquisa estatística | M01–M16/M21/M23/M24/M29, gráficos, testes e correções | Baseline nulo validado; todas as hipóteses e janelas registradas; sem falsas alegações |
| 4 — Otimização | Fechamentos, distância, balanceamento, greedy, busca local, Pareto, NSGA-II, CP-SAT quando útil | Soluções válidas, finalistas avaliados exatamente, benchmark e comparação com baseline |
| 5 — Modelos preditivos | Bayes, regressão logística, calibração, depois modelos de árvores/ensembles opcionais | Nested walk-forward sem leakage, scores e correções; não promover sem evidência |
| 6 — Evolução adaptativa | Champion–Challenger, experiment tracker, protocolo prospectivo, decisões auditáveis | Registro prospectivo imutável, testes de promoção/rejeição e revisão |
| 7 — Financeiro completo e integração | Importação oficial verificável, regras históricas, rateios, API opcional, UI completa e exportação | Sem rateios inventados, reconciliação de fontes, custos e riscos completos quando dados existem |
| 8 — Release | Manual, scripts de instalação, testes completos, benchmarks, changelog, limitações, pacote local | Executar fluxo completo em ambiente limpo; entregar aplicação utilizável e status dos módulos |

Se fonte oficial estiver indisponível, manter fase 7 parcial com modo referência e importação manual funcional. Se dependência pesada não instalar, manter modelos opcionais desativados e demonstrar os demais. O produto não precisa de uma estratégia lucrativa para ser considerado funcional; precisa demonstrar cálculos corretos, hipóteses testadas, resultados auditáveis e controle de orçamento.

### 16.1 Definição de pronto do produto

- Importa a base histórica fornecida e gera relatório de qualidade; atualizações preservam versões.
- Calcula probabilidades e cobertura 14/15 sem erros, exato para finalistas, com orçamento restrito.
- Reproduz a simulação anterior e executa novo backtest expansivo/aninhado sem vazamento; histórico de 1001 a 3843 completo no modo full, salvo bloqueio documentado.
- Compara estruturas, modelos e controle aleatório; fronteira de Pareto auditável; mostra que P15 é fixa para mesmo m sob nulo.
- Calcula resultados financeiros, risco e custo, distingue fixo/variável e não aposta.
- Módulos estatísticos e ML têm status explícito, resultados replicáveis e decisões de promoção documentadas. Não exigir que modelos superem o acaso.
- Interface, CLI, documentação, testes, instalação e exportações funcionam; código modular, sem compras automatizadas.
- Relatório final inclui versões, testes efetivamente executados, benchmarks, limites, divergências e próximos estudos. Sem placeholders no caminho crítico.

## 17. Primeiro comando e orientação de execução

Depois de extrair o pacote, abrir o diretório que contém este `CLAUDE.md` no Claude Code. Se necessário, inicializar Git apenas se não houver repositório. Enviar a mensagem abaixo:

> Leia integralmente o CLAUDE.md desta pasta e use-o como especificação mestra do LotoLab. Inspecione os dados em data/raw e a auditoria em reference. Crie o plano técnico, arquivos de status e estrutura do projeto. Implemente as fases na ordem definida, começando pelo motor matemático e pela auditoria dos dados. Execute os testes de cada fase, corrija falhas e documente resultados reais. Não pare em um esqueleto ou uma descrição. Continue para as fases seguintes enquanto o ambiente permitir, sem sacrificar validação, sem inventar resultados e sem alterar o arquivo histórico bruto. A aplicação é exclusivamente de pesquisa e simulação. Ao final de cada sessão registre o que foi implementado, o que falta e os comandos para retomar. Utilize os critérios de aceite deste documento.

Em outra sessão, usar: "Leia CLAUDE.md e docs/STATUS.md, confira o estado real do repositório e continue da primeira fase incompleta. Execute testes antes de declarar a fase aprovada." Não confiar apenas na memória da conversa. Caso o agente proponha mudanças importantes de escopo, registrar em `docs/DECISIONS.md`; requisitos matemáticos e validação não podem ser flexibilizados sem correção fundamentada e aprovação do usuário.

---

**Nota final:** este documento é uma especificação técnica baseada no planejamento e nos arquivos de pesquisa já fornecidos. Não é a aplicação implementada. Parâmetros computacionais e escolhas de frameworks são defaults propostos; devem ser confirmados por testes e benchmarks. O histórico de terceiros não foi confrontado integralmente com a Caixa, e os rateios históricos não foram fornecidos. O objetivo é um laboratório que possa reconhecer a ausência de vantagem estatística, e não uma garantia de ganho.
