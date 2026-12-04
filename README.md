# lotofacil
Script para estudo das probabilidades da Lotofácil.
Criei como passatempo para testar algumas ideias sobre
como ganhar na Lotofácil.
Comecei e vou atualizando na medida que vou lendo o livro.

## Requisitos
Python 3.8+ e `xlrd` (para ler `D_LOTFAC.xls`):

    pip install xlrd

## Uso

    python3 lotofacil.py analise     # frequências, padrões e testes qui-quadrado
    python3 lotofacil.py esperado    # probabilidades e retorno teórico por tamanho de aposta
    python3 lotofacil.py simular     # backtest das estratégias nos concursos reais

Exemplos de simulação:

    python3 lotofacil.py simular --dezenas 18 --estrategias quentes aleatoria
    python3 lotofacil.py simular --janela 100 --estrategias quentes frias
    python3 lotofacil.py simular --fixas "1 2 3 4 5 6 7 8 9 10 11 12 13 14 15"
    python3 lotofacil.py simular --sinteticos 100000   # sorteios aleatórios gerados

Estratégias disponíveis: `aleatoria`, `quentes`, `frias`, `atrasadas`, `repetir`,
`padrao` e `fixa`. Cada uma escolhe as dezenas usando **apenas** os concursos
anteriores (sem olhar o futuro) e joga uma vez em cada concurso.

Os prêmios e o preço da aposta são aproximados; ajuste com `--preco` e
`--premio11` … `--premio15` conforme os valores atuais da Caixa.

## O que os resultados mostram
- Os testes qui-quadrado não encontram desvio em relação a sorteios puramente
  aleatórios (p-valores 0,32 para dezenas e 0,66 para padrões).
- Toda escolha de dezenas tem o mesmo retorno teórico (≈ 41% do valor apostado
  com os prêmios padrão), seja qual for a estratégia ou o tamanho da aposta.
- Diferenças entre estratégias no backtest vêm de sorte (um único 14 acertos
  muda o resultado) e desaparecem com `--sinteticos` grande.

## LotoLab

A pasta [`LotoLab/`](LotoLab/) contém o laboratório completo de pesquisa e simulação (motor matemático exato,
backtest walk-forward, estatística, otimização, modelos e interface Streamlit). Veja `LotoLab/README.md`.
Uso exclusivo para pesquisa: nenhuma aposta real é feita e nenhum resultado simulado é promessa de retorno.
