# Laboratório estatístico — histórico completo

> **Exploratório e retrospectivo.** O histórico já foi examinado antes; p-valores aqui não são confirmatórios. Fonte de terceiros (As Loterias), não conferida com a Caixa. Significância por simulação nula que preserva 15 dezenas por concurso (500 históricos), família corrigida por Holm (e BH como referência exploratória).

Concursos analisados: 3843. Hipóteses na família: 20.

| ID | método | hipótese | observado | média nula | p simulado | p Holm | p BH | rejeita (Holm) |
|---|---|---|---:|---:|---:|---:|---:|---|
| H01 | M29/M05 | Uniformidade marginal das 25 dezenas | 56.19 | 24.07 | 0.001996 | 0.03992 | 0.00998 | sim |
| H02 | M05 | Desvio extremo de alguma dezena | 3.451 | 2.247 | 0.01796 | 0.2335 | 0.04491 | não |
| H03 | M02 | Persistência/compensação entre blocos de 100 | 0.01674 | -8.106e-05 | 0.6427 | 1 | 0.7632 | não |
| H04 | M07 | Dependência de 1ª ordem presença/ausência | 79.06 | 50.19 | 0.005988 | 0.09581 | 0.02395 | não |
| H05 | M11 | Duração média dos ciclos de cobertura | 4.727 | 4.769 | 0.3852 | 1 | 0.6953 | não |
| H06 | M12 | Hazard por atraso difere de 0,6 | 18.55 | 12.03 | 0.1038 | 1 | 0.2076 | não |
| H07 | M13 | Coocorrência de pares (global) | 595.5 | 300.4 | 0.001996 | 0.03992 | 0.00998 | sim |
| H08 | M13 | Par extremo | 3.989 | 2.984 | 0.01397 | 0.2096 | 0.04491 | não |
| H09 | M14 | Coocorrência de trios (global) | 3894 | 2301 | 0.001996 | 0.03992 | 0.00998 | sim |
| H10 | M14 | Trio extremo | 4.282 | 3.52 | 0.05389 | 0.6467 | 0.1198 | não |
| H11 | M24 | Informação mútua lag 1 (soma das dezenas) | -0.0005348 | 1.817e-05 | 0.7285 | 1 | 0.7795 | não |
| H12 | M29 | Runs (soma z²) | 20.58 | 25.13 | 0.7405 | 1 | 0.7795 | não |
| H13 | M29 | Autocorrelação lags 1–10 (soma dos quadrados) | 0.06389 | 0.0653 | 0.5948 | 1 | 0.7632 | não |
| H14 | M21 | Pico de periodograma | 11.46 | 11.42 | 0.4172 | 1 | 0.6953 | não |
| H15 | M23 | Homogeneidade entre 4 eras | 29.42 | 30.01 | 0.523 | 1 | 0.7632 | não |
| H16 | M23 | CUSUM máximo | 1.391 | 1.476 | 0.6407 | 1 | 0.7632 | não |
| H17 | M15 | Entropia marginal (desvio do máximo) | 0.0002031 | 8.698e-05 | 0.001996 | 0.03992 | 0.00998 | sim |
| H19 | M13 | Pares condicionais às marginais observadas | 70.28 | 75.47 | 0.8104 | 1 | 0.8104 | não |
| H20 | M05/M23 | Replicação: correlação dos Z entre metades do histórico | 0.4965 | 0.005241 | 0.01597 | 0.2236 | 0.04491 | não |
| H18 | M29 | Posição de extração uniforme (25×15) | 337.1 | 348.2 | 0.6487 | 1 | 0.7632 | não |

Qui-quadrado de uniformidade (aprox. 24 g.l.): p ≈ 0.000216. Metades: χ² = 27.1 (1ª) e 49.0 (2ª).

## Dezenas (Z = (obs − 0,6n)/√(0,24n); faixa de 95% individual NÃO é simultânea)

| dezena | contagem | esperado | Z | p binomial bruto |
|---:|---:|---:|---:|---:|
| 01 | 2327 | 2305.8 | +0.70 | 0.489 |
| 02 | 2294 | 2305.8 | -0.39 | 0.705 |
| 03 | 2320 | 2305.8 | +0.47 | 0.645 |
| 04 | 2323 | 2305.8 | +0.57 | 0.576 |
| 05 | 2318 | 2305.8 | +0.40 | 0.693 |
| 06 | 2261 | 2305.8 | -1.48 | 0.143 |
| 07 | 2269 | 2305.8 | -1.21 | 0.229 |
| 08 | 2229 | 2305.8 | -2.53 | 0.0118 |
| 09 | 2292 | 2305.8 | -0.45 | 0.657 |
| 10 | 2383 | 2305.8 | +2.54 | 0.0112 |
| 11 | 2363 | 2305.8 | +1.88 | 0.0605 |
| 12 | 2312 | 2305.8 | +0.20 | 0.843 |
| 13 | 2344 | 2305.8 | +1.26 | 0.211 |
| 14 | 2321 | 2305.8 | +0.50 | 0.621 |
| 15 | 2304 | 2305.8 | -0.06 | 0.961 |
| 16 | 2201 | 2305.8 | -3.45 | 0.000579 |
| 17 | 2257 | 2305.8 | -1.61 | 0.11 |
| 18 | 2283 | 2305.8 | -0.75 | 0.459 |
| 19 | 2290 | 2305.8 | -0.52 | 0.61 |
| 20 | 2394 | 2305.8 | +2.90 | 0.00375 |
| 21 | 2284 | 2305.8 | -0.72 | 0.479 |
| 22 | 2291 | 2305.8 | -0.49 | 0.633 |
| 23 | 2260 | 2305.8 | -1.51 | 0.134 |
| 24 | 2338 | 2305.8 | +1.06 | 0.292 |
| 25 | 2387 | 2305.8 | +2.67 | 0.00764 |

## Atrasos (hazard empírico; nulo 0,6 para qualquer atraso)

| atraso | oportunidades | presenças | hazard | IC95 |
|---|---:|---:|---:|---|
| 0 | 57630 | 34477 | 0.5982 | [0.5942; 0.6022] |
| 1 | 23147 | 13900 | 0.6005 | [0.5942; 0.6068] |
| 2 | 9245 | 5531 | 0.5983 | [0.5882; 0.6082] |
| 3 | 3713 | 2284 | 0.6151 | [0.5994; 0.6307] |
| 4 | 1428 | 905 | 0.6338 | [0.6084; 0.6584] |
| 5 | 523 | 330 | 0.6310 | [0.5888; 0.6712] |
| 6 | 193 | 107 | 0.5544 | [0.4839; 0.6228] |
| 7 | 86 | 52 | 0.6047 | [0.4990; 0.7014] |
| 8 | 34 | 18 | 0.5294 | [0.3674; 0.6855] |
| 9 | 16 | 7 | 0.4375 | [0.2310; 0.6682] |
| 10 | 9 | 5 | 0.5556 | [0.2667; 0.8112] |
| 11 | 4 | 3 | 0.7500 | [0.3006; 0.9544] |
| 12 | 1 | 1 | 1.0000 | [0.2065; 1.0000] |
| 13 | 0 | 0 | — | — |
| 14 | 0 | 0 | — | — |
| >=15 | 0 | 0 | — | — |

## Grupos atrasado/neutro/adiantado (janela anterior ao alvo, alvos ≥ 1001)

- janela 10: atrasado 0.6042; neutro 0.5992; adiantado 0.5967 — p homogeneidade 0.244
- janela 50: atrasado 0.6008; neutro 0.5974; adiantado 0.6021 — p homogeneidade 0.548
- janela 200: atrasado 0.5988; neutro 0.5982; adiantado 0.6032 — p homogeneidade 0.476

## Categorias (distribuição exata por enumeração)

- impares: média observada 7.8103 vs teórica 7.8000; χ² = 2.98 (7 g.l.), p = 0.887
- moldura: média observada 9.6404 vs teórica 9.6000; χ² = 13.15 (7 g.l.), p = 0.0685
- soma: média observada 195.1499 vs teórica 195.0000; χ² = 108.72 (92 g.l.), p = 0.112
- repeticao_anterior: média observada 8.9737 vs teórica 9.0000; χ² = 8.69 (7 g.l.), p = 0.275

## Conclusão automática

Hipóteses com rejeição do nulo após Holm (retrospectivo, NÃO confirmatório): H01 (Uniformidade marginal das 25 dezenas), H07 (Coocorrência de pares (global)), H09 (Coocorrência de trios (global)), H17 (Entropia marginal (desvio do máximo)).
Os desvios de pares/trios (H07/H09) desaparecem quando o baseline usa as marginais observadas (H19 não rejeita): são consequência do desvio marginal, não de afinidade entre dezenas.
Isso descreve o histórico desta fonte; não prova previsibilidade nem lucro. Exige confirmação prospectiva pré-registrada, conferência com a fonte oficial e efeito financeiro relevante.
