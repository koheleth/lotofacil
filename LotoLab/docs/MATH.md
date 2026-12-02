# Fundamentos matemáticos implementados

Todos os valores abaixo são verificados por testes (`tests/unit/test_probabilidades.py`, `test_cobertura.py`).

- `D = C(25,15) = 3.268.760`. Pontos de uma aposta simples ~ Hipergeométrica(25, 15, 15):
  `5:3003, 6:50050, 7:289575, 8:772200, 9:1051050, 10:756756, 11:286650, 12:54600, 13:4725, 14:150, 15:1`
  (soma D; média 9; `P(X≥11) = 346126/D ≈ 10,5889%`). Conferido por enumeração do universo.
- Marginal 0,6; par 0,35; covariância −0,01; correlação −1/24; `P(grupo de r ⊆ S) = C(25−r,15−r)/D`.
  Ímpares ~ Hipergeométrica(25,13,15); soma esperada 195; moldura 16 dezenas (média 9,6).
- Bitmask uint32 (bit i−1 = dezena i); `hits = popcount(a&s)`; Johnson `15−h`; Hamming `2·dJ`;
  complemento com 10 bits e `h(A,S) = 5 + |C(A)∩C(S)|`.
- Cobertura 14+: `B1(A)` = o jogo + 150 vizinhos (troca de 1 dezena). `P(max ≥ 14) = |∪B1|/D` exato, sem MC.
  Melhor faixa 14 = `(|∪B1| − m)/D`; "existe 14" usa a união só dos vizinhos (são métricas diferentes).
  B1 disjuntas sse todo par compartilha ≤ 12 dezenas; limite `min(D,151m)/D`.
- Receita fixa (modo `fixed_reference`): 11 → R$ 7, 12 → R$ 14, 13 → R$ 35, 14/15 desconhecidos.
  `E[r] = (286650·7 + 54600·14 + 4725·35)/D = R$ 0,8982993551071354` por jogo (retorno 25,6657%), e
  `E[R_f] = m·E[r]` para QUALQUER portfólio de m jogos distintos. Markov: `P(R_f ≥ C) ≤ E[R_f]/(700·⌈C/700⌉)`.
- Fechamento completo de v dezenas: `C(v,15)` jogos; com s sorteadas dentro, `C(s,k)·C(v−s,15−k)` jogos fazem k.
- Balanceamento: 5 jogos cíclicos (passo 5) põem cada dezena em 3 jogos → soma de acertos = 45 em todo sorteio
  (verificado nos D resultados). BIBD(25, b, r, 15, λ) exige `25r = 15b` e `24λ = 14r` → menor b = 60.
- Modelo conjunto de tamanho fixo: `P(S) = ∏_{i∈S} w_i / e_15(w)`, `e_15` por programação dinâmica; normalização
  conferida por enumeração dos D subconjuntos; pesos iguais → uniforme; marginais induzidas calculadas pela
  distribuição e ajustadas por ponto fixo. Log-loss conjunto do nulo = ln D ≈ 14,99993.
- Uniformidade marginal: `Σ(c_i − 0,6n)² / (0,25n)` ~ χ²₂₄ (a covariância −0,01 torna a matriz `0,25n(I − J/25)`);
  validado por 400 históricos simulados (média ≈ 24, KS contra χ²₂₄).
- Risco: CVaR discreto à la Rockafellar–Uryasev (átomo do VaR entra fracionado); drawdown a partir do pico com
  saldo inicial 0; quantil inferior discreto.
