# Relatório de backtest — concursos 1001 a 3843

> **Simulação retrospectiva.** O histórico 1–3843 já foi explorado em estudos anteriores; nenhum trecho dele é teste prospectivo intocado. Rateios de 14/15 não foram fornecidos: valores contabilizados são **parciais (faixas fixas 11–13)**. Nenhuma aposta real foi feita.

- Janela expansiva; previsões geradas só com concursos < alvo; 216068 avaliações.
- Regras: fixed_reference, aposta R$ 3,50, prêmios fixos {11: 'R$ 7,00', 12: 'R$ 14,00', 13: 'R$ 35,00'}.
- Controle aleatório: 100 réplicas por m. Correção: holm, alfa 0.05.
- Alternativa **não apostar**: custo R$ 0,00, saldo R$ 0,00.

| política | motor | m | recuperados | taxa | p0 exato | controle (média) | p bruto | p corrigido | receita fixa | custo | saldo parcial | 14/15 (rateio desconhecido) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Aleatorio/Uniforme | controle | 2 | 580 | 20.40% | nan% | 572.77 | — | — | R$ 5.159,00 | R$ 19.901,00 | -R$ 14.742,00 | 0/0 |
| Aleatorio/Uniforme | controle | 4 | 345 | 12.14% | nan% | 310.86 | — | — | R$ 10.801,00 | R$ 39.802,00 | -R$ 29.001,00 | 0/0 |
| Aleatorio/Uniforme | controle | 6 | 171 | 6.01% | nan% | 163.25 | — | — | R$ 15.036,00 | R$ 59.703,00 | -R$ 44.667,00 | 2/0 |
| Aleatorio/Uniforme | controle | 10 | 73 | 2.57% | nan% | 77.41 | — | — | R$ 25.452,00 | R$ 99.505,00 | -R$ 74.053,00 | 1/0 |
| Disperso/Neutro | uniform_combinatorial | 2 | 599 | 21.07% | 21.17% | 601.65 | 0.9086 | — | R$ 5.117,00 | R$ 19.901,00 | -R$ 14.784,00 | 1/0 |
| Disperso/Neutro | uniform_combinatorial | 4 | 283 | 9.95% | 9.33% | 265.07 | 0.2591 | — | R$ 10.479,00 | R$ 39.802,00 | -R$ 29.323,00 | 1/0 |
| Disperso/Neutro | uniform_combinatorial | 6 | 91 | 3.20% | 2.79% | 79.59 | 0.19 | — | R$ 15.421,00 | R$ 59.703,00 | -R$ 44.282,00 | 2/0 |
| Disperso/Neutro | uniform_combinatorial | 10 | 44 | 1.55% | 1.48% | 43.09 | 0.756 | — | R$ 25.991,00 | R$ 99.505,00 | -R$ 73.514,00 | 2/0 |
| Disperso/Quentes50 | historico_hipotese | 2 | 597 | 21.00% | 21.17% | 601.65 | 0.8364 | 1 | R$ 5.138,00 | R$ 19.901,00 | -R$ 14.763,00 | 0/0 |
| Disperso/Quentes50 | historico_hipotese | 4 | 283 | 9.95% | 9.33% | 265.07 | 0.2591 | 1 | R$ 10.465,00 | R$ 39.802,00 | -R$ 29.337,00 | 1/0 |
| Disperso/Quentes50 | historico_hipotese | 6 | 93 | 3.27% | 2.79% | 79.59 | 0.124 | 1 | R$ 14.959,00 | R$ 59.703,00 | -R$ 44.744,00 | 1/0 |
| Disperso/Quentes50 | historico_hipotese | 10 | 47 | 1.65% | 1.48% | 43.09 | 0.4374 | 1 | R$ 25.620,00 | R$ 99.505,00 | -R$ 73.885,00 | 4/0 |
| Disperso/Frias50 | historico_hipotese | 2 | 610 | 21.46% | 21.17% | 601.65 | 0.7134 | 1 | R$ 5.313,00 | R$ 19.901,00 | -R$ 14.588,00 | 0/0 |
| Disperso/Frias50 | historico_hipotese | 4 | 279 | 9.81% | 9.33% | 265.07 | 0.384 | 1 | R$ 10.080,00 | R$ 39.802,00 | -R$ 29.722,00 | 0/0 |
| Disperso/Frias50 | historico_hipotese | 6 | 87 | 3.06% | 2.79% | 79.59 | 0.3927 | 1 | R$ 15.400,00 | R$ 59.703,00 | -R$ 44.303,00 | 0/0 |
| Disperso/Frias50 | historico_hipotese | 10 | 48 | 1.69% | 1.48% | 43.09 | 0.3514 | 1 | R$ 26.068,00 | R$ 99.505,00 | -R$ 73.437,00 | 1/0 |
| Disperso/QuentesTotal | historico_hipotese | 2 | 629 | 22.12% | 21.17% | 601.65 | 0.2151 | 1 | R$ 5.180,00 | R$ 19.901,00 | -R$ 14.721,00 | 0/0 |
| Disperso/QuentesTotal | historico_hipotese | 4 | 264 | 9.29% | 9.33% | 265.07 | 0.9743 | 1 | R$ 10.101,00 | R$ 39.802,00 | -R$ 29.701,00 | 1/0 |
| Disperso/QuentesTotal | historico_hipotese | 6 | 79 | 2.78% | 2.79% | 79.59 | 1 | 1 | R$ 15.106,00 | R$ 59.703,00 | -R$ 44.597,00 | 1/0 |
| Disperso/QuentesTotal | historico_hipotese | 10 | 48 | 1.69% | 1.48% | 43.09 | 0.3514 | 1 | R$ 25.669,00 | R$ 99.505,00 | -R$ 73.836,00 | 1/0 |
| Disperso/FriasTotal | historico_hipotese | 2 | 569 | 20.01% | 21.17% | 601.65 | 0.1357 | 1 | R$ 4.788,00 | R$ 19.901,00 | -R$ 15.113,00 | 0/0 |
| Disperso/FriasTotal | historico_hipotese | 4 | 261 | 9.18% | 9.33% | 265.07 | 0.8214 | 1 | R$ 9.891,00 | R$ 39.802,00 | -R$ 29.911,00 | 0/0 |
| Disperso/FriasTotal | historico_hipotese | 6 | 71 | 2.50% | 2.79% | 79.59 | 0.3626 | 1 | R$ 14.861,00 | R$ 59.703,00 | -R$ 44.842,00 | 0/0 |
| Disperso/FriasTotal | historico_hipotese | 10 | 45 | 1.58% | 1.48% | 43.09 | 0.6411 | 1 | R$ 25.158,00 | R$ 99.505,00 | -R$ 74.347,00 | 0/0 |
| Disperso/Atrasadas | historico_hipotese | 2 | 603 | 21.21% | 21.17% | 601.65 | 0.9634 | 1 | R$ 5.033,00 | R$ 19.901,00 | -R$ 14.868,00 | 0/0 |
| Disperso/Atrasadas | historico_hipotese | 4 | 260 | 9.15% | 9.33% | 265.07 | 0.7717 | 1 | R$ 10.178,00 | R$ 39.802,00 | -R$ 29.624,00 | 0/0 |
| Disperso/Atrasadas | historico_hipotese | 6 | 72 | 2.53% | 2.79% | 79.59 | 0.4258 | 1 | R$ 15.421,00 | R$ 59.703,00 | -R$ 44.282,00 | 0/0 |
| Disperso/Atrasadas | historico_hipotese | 10 | 36 | 1.27% | 1.48% | 43.09 | 0.3927 | 1 | R$ 25.501,00 | R$ 99.505,00 | -R$ 74.004,00 | 0/0 |
| Concentrado/Neutro | uniform_combinatorial | 2 | 393 | 13.82% | 14.45% | 409.97 | 0.3644 | — | R$ 5.187,00 | R$ 19.901,00 | -R$ 14.714,00 | 1/0 |
| Concentrado/Neutro | uniform_combinatorial | 4 | 373 | 13.12% | 13.38% | 379.22 | 0.7202 | — | R$ 10.472,00 | R$ 39.802,00 | -R$ 29.330,00 | 2/0 |
| Concentrado/Neutro | uniform_combinatorial | 6 | 344 | 12.10% | 12.76% | 360.3 | 0.2985 | — | R$ 15.484,00 | R$ 59.703,00 | -R$ 44.219,00 | 2/0 |
| Concentrado/Neutro | uniform_combinatorial | 10 | 334 | 11.75% | 11.87% | 335.93 | 0.8619 | — | R$ 25.823,00 | R$ 99.505,00 | -R$ 73.682,00 | 4/0 |
| Concentrado/Quentes50 | historico_hipotese | 2 | 432 | 15.20% | 14.45% | 409.97 | 0.2625 | 1 | R$ 5.397,00 | R$ 19.901,00 | -R$ 14.504,00 | 1/0 |
| Concentrado/Quentes50 | historico_hipotese | 4 | 397 | 13.96% | 13.38% | 379.22 | 0.3632 | 1 | R$ 10.465,00 | R$ 39.802,00 | -R$ 29.337,00 | 1/0 |
| Concentrado/Quentes50 | historico_hipotese | 6 | 378 | 13.30% | 12.76% | 360.3 | 0.3991 | 1 | R$ 16.051,00 | R$ 59.703,00 | -R$ 43.652,00 | 1/0 |
| Concentrado/Quentes50 | historico_hipotese | 10 | 350 | 12.31% | 11.87% | 335.93 | 0.4686 | 1 | R$ 26.691,00 | R$ 99.505,00 | -R$ 72.814,00 | 2/0 |
| Concentrado/Frias50 | historico_hipotese | 2 | 402 | 14.14% | 14.45% | 409.97 | 0.6695 | 1 | R$ 5.180,00 | R$ 19.901,00 | -R$ 14.721,00 | 0/0 |
| Concentrado/Frias50 | historico_hipotese | 4 | 364 | 12.80% | 13.38% | 379.22 | 0.393 | 1 | R$ 10.059,00 | R$ 39.802,00 | -R$ 29.743,00 | 0/0 |
| Concentrado/Frias50 | historico_hipotese | 6 | 353 | 12.42% | 12.76% | 360.3 | 0.5935 | 1 | R$ 15.211,00 | R$ 59.703,00 | -R$ 44.492,00 | 0/0 |
| Concentrado/Frias50 | historico_hipotese | 10 | 327 | 11.50% | 11.87% | 335.93 | 0.5621 | 1 | R$ 25.032,00 | R$ 99.505,00 | -R$ 74.473,00 | 0/0 |
| Concentrado/QuentesTotal | historico_hipotese | 2 | 432 | 15.20% | 14.45% | 409.97 | 0.2625 | 1 | R$ 5.026,00 | R$ 19.901,00 | -R$ 14.875,00 | 0/0 |
| Concentrado/QuentesTotal | historico_hipotese | 4 | 410 | 14.42% | 13.38% | 379.22 | 0.104 | 1 | R$ 10.269,00 | R$ 39.802,00 | -R$ 29.533,00 | 0/0 |
| Concentrado/QuentesTotal | historico_hipotese | 6 | 389 | 13.68% | 12.76% | 360.3 | 0.1439 | 1 | R$ 15.393,00 | R$ 59.703,00 | -R$ 44.310,00 | 0/0 |
| Concentrado/QuentesTotal | historico_hipotese | 10 | 363 | 12.77% | 11.87% | 335.93 | 0.1394 | 1 | R$ 25.319,00 | R$ 99.505,00 | -R$ 74.186,00 | 0/0 |
| Concentrado/FriasTotal | historico_hipotese | 2 | 355 | 12.49% | 14.45% | 409.97 | 0.002799 | 0.1651 | R$ 4.340,00 | R$ 19.901,00 | -R$ 15.561,00 | 0/0 |
| Concentrado/FriasTotal | historico_hipotese | 4 | 314 | 11.04% | 13.38% | 379.22 | 0.0001982 | 0.01189 | R$ 8.645,00 | R$ 39.802,00 | -R$ 31.157,00 | 0/0 |
| Concentrado/FriasTotal | historico_hipotese | 6 | 323 | 11.36% | 12.76% | 360.3 | 0.02454 | 1 | R$ 13.237,00 | R$ 59.703,00 | -R$ 46.466,00 | 0/0 |
| Concentrado/FriasTotal | historico_hipotese | 10 | 295 | 10.38% | 11.87% | 335.93 | 0.01266 | 0.7217 | R$ 22.183,00 | R$ 99.505,00 | -R$ 77.322,00 | 0/0 |
| Concentrado/Atrasadas | historico_hipotese | 2 | 416 | 14.63% | 14.45% | 409.97 | 0.7692 | 1 | R$ 4.998,00 | R$ 19.901,00 | -R$ 14.903,00 | 0/0 |
| Concentrado/Atrasadas | historico_hipotese | 4 | 376 | 13.23% | 13.38% | 379.22 | 0.8471 | 1 | R$ 9.870,00 | R$ 39.802,00 | -R$ 29.932,00 | 0/0 |
| Concentrado/Atrasadas | historico_hipotese | 6 | 352 | 12.38% | 12.76% | 360.3 | 0.5552 | 1 | R$ 14.658,00 | R$ 59.703,00 | -R$ 45.045,00 | 0/0 |
| Concentrado/Atrasadas | historico_hipotese | 10 | 329 | 11.57% | 11.87% | 335.93 | 0.6428 | 1 | R$ 24.752,00 | R$ 99.505,00 | -R$ 74.753,00 | 0/0 |
| Hibrido/Neutro | uniform_combinatorial | 2 | 562 | 19.77% | 19.50% | 558.28 | 0.7226 | — | R$ 5.236,00 | R$ 19.901,00 | -R$ 14.665,00 | 1/0 |
| Hibrido/Neutro | uniform_combinatorial | 4 | 345 | 12.14% | 12.47% | 356.77 | 0.6094 | — | R$ 10.129,00 | R$ 39.802,00 | -R$ 29.673,00 | 1/0 |
| Hibrido/Neutro | uniform_combinatorial | 6 | 308 | 10.83% | 10.70% | 306.09 | 0.8082 | — | R$ 15.162,00 | R$ 59.703,00 | -R$ 44.541,00 | 1/0 |
| Hibrido/Neutro | uniform_combinatorial | 10 | 241 | 8.48% | 8.99% | 258.99 | 0.3585 | — | R$ 25.340,00 | R$ 99.505,00 | -R$ 74.165,00 | 1/0 |
| Hibrido/Quentes50 | historico_hipotese | 2 | 588 | 20.68% | 19.50% | 558.28 | 0.1128 | 1 | R$ 5.453,00 | R$ 19.901,00 | -R$ 14.448,00 | 0/0 |
| Hibrido/Quentes50 | historico_hipotese | 4 | 373 | 13.12% | 12.47% | 356.77 | 0.2936 | 1 | R$ 11.011,00 | R$ 39.802,00 | -R$ 28.791,00 | 0/0 |
| Hibrido/Quentes50 | historico_hipotese | 6 | 314 | 11.04% | 10.70% | 306.09 | 0.544 | 1 | R$ 16.520,00 | R$ 59.703,00 | -R$ 43.183,00 | 0/0 |
| Hibrido/Quentes50 | historico_hipotese | 10 | 275 | 9.67% | 8.99% | 258.99 | 0.2009 | 1 | R$ 26.908,00 | R$ 99.505,00 | -R$ 72.597,00 | 3/0 |
| Hibrido/Frias50 | historico_hipotese | 2 | 555 | 19.52% | 19.50% | 558.28 | 0.9811 | 1 | R$ 5.222,00 | R$ 19.901,00 | -R$ 14.679,00 | 0/0 |
| Hibrido/Frias50 | historico_hipotese | 4 | 345 | 12.14% | 12.47% | 356.77 | 0.6094 | 1 | R$ 10.129,00 | R$ 39.802,00 | -R$ 29.673,00 | 1/0 |
| Hibrido/Frias50 | historico_hipotese | 6 | 315 | 11.08% | 10.70% | 306.09 | 0.5045 | 1 | R$ 15.218,00 | R$ 59.703,00 | -R$ 44.485,00 | 1/0 |
| Hibrido/Frias50 | historico_hipotese | 10 | 273 | 9.60% | 8.99% | 258.99 | 0.251 | 1 | R$ 25.354,00 | R$ 99.505,00 | -R$ 74.151,00 | 1/0 |
| Hibrido/QuentesTotal | historico_hipotese | 2 | 604 | 21.25% | 19.50% | 558.28 | 0.02035 | 1 | R$ 5.565,00 | R$ 19.901,00 | -R$ 14.336,00 | 0/0 |
| Hibrido/QuentesTotal | historico_hipotese | 4 | 388 | 13.65% | 12.47% | 356.77 | 0.06095 | 1 | R$ 10.738,00 | R$ 39.802,00 | -R$ 29.064,00 | 0/0 |
| Hibrido/QuentesTotal | historico_hipotese | 6 | 315 | 11.08% | 10.70% | 306.09 | 0.5045 | 1 | R$ 16.226,00 | R$ 59.703,00 | -R$ 43.477,00 | 0/0 |
| Hibrido/QuentesTotal | historico_hipotese | 10 | 279 | 9.81% | 8.99% | 258.99 | 0.1233 | 1 | R$ 27.384,00 | R$ 99.505,00 | -R$ 72.121,00 | 0/0 |
| Hibrido/FriasTotal | historico_hipotese | 2 | 520 | 18.29% | 19.50% | 558.28 | 0.1075 | 1 | R$ 4.662,00 | R$ 19.901,00 | -R$ 15.239,00 | 0/0 |
| Hibrido/FriasTotal | historico_hipotese | 4 | 303 | 10.66% | 12.47% | 356.77 | 0.003143 | 0.1823 | R$ 9.429,00 | R$ 39.802,00 | -R$ 30.373,00 | 0/0 |
| Hibrido/FriasTotal | historico_hipotese | 6 | 272 | 9.57% | 10.70% | 306.09 | 0.05212 | 1 | R$ 14.609,00 | R$ 59.703,00 | -R$ 45.094,00 | 0/0 |
| Hibrido/FriasTotal | historico_hipotese | 10 | 235 | 8.27% | 8.99% | 258.99 | 0.1895 | 1 | R$ 24.521,00 | R$ 99.505,00 | -R$ 74.984,00 | 0/0 |
| Hibrido/Atrasadas | historico_hipotese | 2 | 544 | 19.13% | 19.50% | 558.28 | 0.636 | 1 | R$ 4.879,00 | R$ 19.901,00 | -R$ 15.022,00 | 0/0 |
| Hibrido/Atrasadas | historico_hipotese | 4 | 355 | 12.49% | 12.47% | 356.77 | 0.9774 | 1 | R$ 10.024,00 | R$ 39.802,00 | -R$ 29.778,00 | 0/0 |
| Hibrido/Atrasadas | historico_hipotese | 6 | 305 | 10.73% | 10.70% | 306.09 | 0.9516 | 1 | R$ 15.057,00 | R$ 59.703,00 | -R$ 44.646,00 | 0/0 |
| Hibrido/Atrasadas | historico_hipotese | 10 | 268 | 9.43% | 8.99% | 258.99 | 0.4123 | 1 | R$ 25.214,00 | R$ 99.505,00 | -R$ 74.291,00 | 0/0 |

## Conclusão automática

1 de 60 hipóteses com p corrigido < alfa **nesta amostra retrospectiva** (já explorada; não é teste prospectivo). Isso não autoriza promoção (seção 10.4):
- Concentrado/FriasTotal m=4: recuperação 11.04% vs nulo 13.38% (ABAIXO do nulo; p corrigido 0.01189).
Saldos são negativos ou parciais; nenhum resultado simulado é promessa de retorno.
