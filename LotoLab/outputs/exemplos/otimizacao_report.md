# Otimização combinatória — motor uniforme (exato nos finalistas)

> Sob uniformidade, **P(15) = m/D e E[receita fixa] = m·R$ 0,898** são invariantes: nenhuma combinação muda a média. A otimização troca cobertura 14+, chance de recuperar o custo e chance de receita zero entre si. Não apostar: custo R$ 0,00. Simulação apenas.

## m = 2 (custo R$ 7,00)

Candidatos avaliados por MC (CRN, 50000 sorteios): 14; hipervolume da fronteira exata (normalizado; ref. [0.0, 0.0, 1.0]): 0.044811. CP-SAT (cobertura 14+, pool 400): **OTIMO_GLOBAL_CERTIFICADO_PELO_LIMITE_151m**, cobertura 302 de 302. Tempos: greedy_local_s 2.5, nsga2_s 9.5, exato_finalistas_s 3.0, cpsat_s 10.2, total_s 25.5

| origem | Pareto | cobertura 14+ | efic. | P(recupera) | P(≥50%) | P(receita 0) | P(lucro) | E[receita] | MC busca ± ep | MC novo | dist. mín. |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline:Legado-Disperso | ✓ | 302 | 1.000 | 21.169% | 21.169% | 78.831% | 3.630% | R$ 1,80 | 21.16% ± 0.18% | 20.39% | 10 |
| nsga2 |  | 302 | 1.000 | 21.169% | 21.169% | 78.831% | 3.630% | R$ 1,80 | 22.01% ± 0.19% | 21.15% | 9 |
| baseline:Aleatorio |  | 302 | 1.000 | 20.174% | 20.174% | 79.826% | 4.347% | R$ 1,80 | 20.20% ± 0.18% | 20.15% | 6 |
| baseline:Legado-Hibrido |  | 302 | 1.000 | 19.503% | 19.503% | 80.497% | 4.671% | R$ 1,80 | 19.35% ± 0.18% | 19.07% | 5 |
| baseline:Ciclico5 |  | 302 | 1.000 | 19.503% | 19.503% | 80.497% | 4.671% | R$ 1,80 | 19.52% ± 0.18% | 19.52% | 5 |
| baseline:Nucleo12 |  | 302 | 1.000 | 17.616% | 17.616% | 82.384% | 5.385% | R$ 1,80 | 17.52% ± 0.17% | 17.95% | 3 |
| baseline:Legado-Concentrado |  | 277 | 0.917 | 14.447% | 14.447% | 85.553% | 6.730% | R$ 1,80 | 14.37% ± 0.16% | 14.69% | 1 |

## m = 4 (custo R$ 14,00)

Candidatos avaliados por MC (CRN, 50000 sorteios): 74; hipervolume da fronteira exata (normalizado; ref. [0.0, 0.0, 1.0]): 0.050021. CP-SAT (cobertura 14+, pool 400): **OTIMO_GLOBAL_CERTIFICADO_PELO_LIMITE_151m**, cobertura 604 de 604. Tempos: greedy_local_s 8.8, nsga2_s 14.2, exato_finalistas_s 7.5, cpsat_s 22.6, total_s 53.4

| origem | Pareto | cobertura 14+ | efic. | P(recupera) | P(≥50%) | P(receita 0) | P(lucro) | E[receita] | MC busca ± ep | MC novo | dist. mín. |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline:Legado-Concentrado | ✓ | 487 | 0.806 | 13.375% | 17.663% | 82.337% | 6.944% | R$ 3,59 | 13.39% ± 0.15% | 12.73% | 1 |
| baseline:Nucleo12 | ✓ | 604 | 1.000 | 12.875% | 26.504% | 73.496% | 5.333% | R$ 3,59 | 12.75% ± 0.15% | 12.61% | 3 |
| baseline:Legado-Hibrido | ✓ | 579 | 0.959 | 12.470% | 29.406% | 70.594% | 5.053% | R$ 3,59 | 12.46% ± 0.15% | 12.68% | 1 |
| nsga2 | ✓ | 596 | 0.987 | 12.470% | 30.700% | 69.300% | 4.929% | R$ 3,59 | 13.02% ± 0.15% | 13.00% | 2 |
| nsga2 | ✓ | 604 | 1.000 | 12.387% | 31.110% | 68.890% | 4.650% | R$ 3,59 | 13.01% ± 0.15% | 12.02% | 3 |
| nsga2 | ✓ | 600 | 0.993 | 12.215% | 31.980% | 68.020% | 4.386% | R$ 3,59 | 12.71% ± 0.15% | 11.96% | 2 |
| nsga2 | ✓ | 604 | 1.000 | 11.837% | 33.270% | 66.730% | 3.745% | R$ 3,59 | 12.47% ± 0.15% | 12.13% | 4 |
| nsga2 | ✓ | 604 | 1.000 | 11.270% | 35.510% | 64.490% | 2.776% | R$ 3,59 | 11.94% ± 0.15% | 11.46% | 4 |
| nsga2 | ✓ | 604 | 1.000 | 11.051% | 36.225% | 63.775% | 2.453% | R$ 3,59 | 11.67% ± 0.14% | 11.01% | 4 |
| baseline:Aleatorio | ✓ | 604 | 1.000 | 10.764% | 37.194% | 62.806% | 2.004% | R$ 3,59 | 10.53% ± 0.14% | 11.01% | 5 |
| nsga2 | ✓ | 604 | 1.000 | 10.464% | 37.995% | 62.005% | 1.620% | R$ 3,59 | 11.19% ± 0.14% | 10.48% | 6 |
| nsga2 | ✓ | 604 | 1.000 | 9.490% | 39.593% | 60.407% | 1.065% | R$ 3,59 | 9.85% ± 0.13% | 9.66% | 6 |
| baseline:Legado-Disperso | ✓ | 604 | 1.000 | 9.335% | 39.747% | 60.253% | 1.065% | R$ 3,59 | 9.18% ± 0.13% | 8.88% | 6 |
| baseline:Ciclico5 |  | 604 | 1.000 | 10.385% | 37.340% | 62.660% | 2.138% | R$ 3,59 | 10.09% ± 0.13% | 10.30% | 5 |

## m = 6 (custo R$ 21,00)

Candidatos avaliados por MC (CRN, 50000 sorteios): 75; hipervolume da fronteira exata (normalizado; ref. [0.0, 0.0, 1.0]): 0.052700. CP-SAT (cobertura 14+, pool 400): **OTIMO_GLOBAL_CERTIFICADO_PELO_LIMITE_151m**, cobertura 906 de 906. Tempos: greedy_local_s 19.3, nsga2_s 19.5, exato_finalistas_s 9.8, cpsat_s 22.4, total_s 71.4

| origem | Pareto | cobertura 14+ | efic. | P(recupera) | P(≥50%) | P(receita 0) | P(lucro) | E[receita] | MC busca ± ep | MC novo | dist. mín. |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline:Legado-Concentrado | ✓ | 641 | 0.708 | 12.763% | 17.356% | 81.725% | 6.638% | R$ 5,39 | 12.81% ± 0.15% | 13.09% | 1 |
| nsga2 | ✓ | 790 | 0.872 | 11.024% | 18.209% | 69.769% | 6.499% | R$ 5,39 | 11.05% ± 0.14% | 11.33% | 1 |
| nsga2 | ✓ | 826 | 0.912 | 11.003% | 17.382% | 72.146% | 5.764% | R$ 5,39 | 10.94% ± 0.14% | 11.04% | 1 |
| baseline:Nucleo12 | ✓ | 851 | 0.939 | 10.909% | 17.478% | 70.453% | 6.237% | R$ 5,39 | 10.87% ± 0.14% | 10.56% | 1 |
| baseline:Legado-Hibrido | ✓ | 831 | 0.917 | 10.700% | 20.324% | 66.047% | 5.193% | R$ 5,39 | 10.61% ± 0.14% | 10.75% | 1 |
| local:0 | ✓ | 873 | 0.964 | 10.313% | 18.600% | 65.204% | 5.616% | R$ 5,39 | 10.59% ± 0.14% | 10.59% | 1 |
| nsga2 | ✓ | 898 | 0.991 | 9.716% | 18.457% | 63.343% | 5.199% | R$ 5,39 | 10.00% ± 0.13% | 9.42% | 2 |
| nsga2 | ✓ | 906 | 1.000 | 9.133% | 18.755% | 60.810% | 4.531% | R$ 5,39 | 9.33% ± 0.13% | 9.18% | 3 |
| nsga2 | ✓ | 906 | 1.000 | 6.311% | 18.737% | 52.408% | 2.362% | R$ 5,39 | 6.56% ± 0.11% | 6.23% | 4 |
| baseline:Aleatorio | ✓ | 906 | 1.000 | 4.780% | 18.463% | 49.079% | 1.532% | R$ 5,39 | 4.69% ± 0.09% | 4.70% | 4 |
| nsga2 | ✓ | 906 | 1.000 | 4.357% | 17.996% | 47.982% | 1.359% | R$ 5,39 | 4.60% ± 0.09% | 4.41% | 4 |
| baseline:Legado-Disperso | ✓ | 906 | 1.000 | 2.792% | 17.280% | 44.969% | 0.958% | R$ 5,39 | 2.93% ± 0.08% | 2.61% | 6 |
| nsga2 | ✓ | 906 | 1.000 | 2.400% | 16.945% | 44.175% | 0.919% | R$ 5,39 | 2.34% ± 0.07% | 2.38% | 6 |

## m = 10 (custo R$ 35,00)

Candidatos avaliados por MC (CRN, 50000 sorteios): 75; hipervolume da fronteira exata (normalizado; ref. [0.0, 0.0, 1.0]): 0.058146. CP-SAT (cobertura 14+, pool 400): **OTIMO_GLOBAL_CERTIFICADO_PELO_LIMITE_151m**, cobertura 1510 de 1510. Tempos: greedy_local_s 50.8, nsga2_s 31.6, exato_finalistas_s 16.1, cpsat_s 23.3, total_s 122.3

| origem | Pareto | cobertura 14+ | efic. | P(recupera) | P(≥50%) | P(receita 0) | P(lucro) | E[receita] | MC busca ± ep | MC novo | dist. mín. |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline:Legado-Concentrado | ✓ | 781 | 0.517 | 11.875% | 18.306% | 81.694% | 4.158% | R$ 8,98 | 12.05% ± 0.15% | 11.79% | 1 |
| baseline:Nucleo12 | ✓ | 1319 | 0.874 | 10.586% | 16.721% | 65.819% | 6.572% | R$ 8,98 | 10.69% ± 0.14% | 10.41% | 1 |
| nsga2 | ✓ | 1365 | 0.904 | 9.860% | 17.111% | 62.751% | 6.285% | R$ 8,98 | 10.08% ± 0.13% | 9.54% | 1 |
| baseline:Legado-Hibrido | ✓ | 1327 | 0.879 | 8.986% | 18.977% | 59.876% | 5.739% | R$ 8,98 | 9.13% ± 0.13% | 9.01% | 1 |
| local:0 | ✓ | 1441 | 0.954 | 7.819% | 17.547% | 52.930% | 5.266% | R$ 8,98 | 7.93% ± 0.12% | 8.26% | 1 |
| nsga2 | ✓ | 1465 | 0.970 | 7.469% | 16.553% | 50.460% | 4.952% | R$ 8,98 | 7.56% ± 0.12% | 7.69% | 1 |
| nsga2 | ✓ | 1401 | 0.928 | 7.202% | 15.892% | 49.248% | 4.998% | R$ 8,98 | 7.49% ± 0.12% | 7.25% | 1 |
| nsga2 | ✓ | 1510 | 1.000 | 4.703% | 16.287% | 39.023% | 2.493% | R$ 8,98 | 4.72% ± 0.09% | 5.01% | 3 |
| nsga2 | ✓ | 1502 | 0.995 | 4.628% | 14.692% | 36.625% | 2.441% | R$ 8,98 | 4.94% ± 0.10% | 4.61% | 2 |
| baseline:Aleatorio | ✓ | 1510 | 1.000 | 2.562% | 14.629% | 31.799% | 1.068% | R$ 8,98 | 2.66% ± 0.07% | 2.72% | 3 |
| nsga2 | ✓ | 1485 | 0.983 | 2.136% | 12.950% | 28.432% | 0.706% | R$ 8,98 | 2.17% ± 0.07% | 1.94% | 1 |
| nsga2 | ✓ | 1510 | 1.000 | 1.533% | 10.772% | 24.262% | 0.395% | R$ 8,98 | 1.64% ± 0.06% | 1.64% | 5 |
| baseline:Legado-Disperso | ✓ | 1510 | 1.000 | 1.483% | 10.451% | 23.816% | 0.333% | R$ 8,98 | 1.55% ± 0.06% | 1.59% | 6 |

