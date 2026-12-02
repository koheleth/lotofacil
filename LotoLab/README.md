# LotoLab

Laboratório local, reproduzível e auditável de **pesquisa e simulação** matemática da Lotofácil.
Não compra, não envia nem registra apostas reais. Sob sorteio uniforme, nenhuma escolha de dezenas muda a chance de
15 pontos (m/3.268.760) nem a receita média (R$ 0,90 por aposta de R$ 3,50 nas faixas fixas): **a perda esperada é
de ~74%**. O produto existe para medir isso com rigor — e para reconhecer quando não há vantagem.

Especificação mestra: [`CLAUDE.md`](CLAUDE.md) · Estado atual: [`docs/STATUS.md`](docs/STATUS.md)

## Início rápido
```bash
bash scripts/instalar.sh            # Windows: powershell -File scripts\instalar.ps1
python -m lotolab theory --tickets 0 2 4 10
python -m lotolab legacy-audit
python -m lotolab backtest --config configs/quick.yaml
streamlit run src/lotolab/ui/app.py
```
Todos os comandos: [`docs/USER_GUIDE.md`](docs/USER_GUIDE.md).

## O que tem
| Área | Conteúdo |
|---|---|
| Motor exato | bitmask, universo completo, hipergeométrica, cobertura 14+ por vizinhança, avaliação exata (≈1 s para 10 jogos) e Monte Carlo |
| Dados | importação XLSX/CSV, validação, quarentena, versões SQLite, ordem de extração preservada |
| Simulação | walk-forward 1001–3843 com fronteira temporal imposta, controles aleatório e de permutação, reprodução idêntica do estudo legado |
| Estatística | 20 hipóteses (M01–M16, M21, M23, M24, M29) contra nulo simulado, Holm/BH |
| Otimização | greedy, busca local, NSGA-II, Pareto/hipervolume, CP-SAT com certificado |
| Modelos | uniforme, janela, EWMA, Bayes, logística, gradient boosting; walk-forward aninhado; Champion–Challenger |
| Prospectivo | previsões simuladas imutáveis e avaliação posterior |
| Interface | Streamlit, 10 páginas, jobs com progresso e cancelamento |

## Resultados desta versão (retrospectivos)
- Reprodução do estudo anterior: **idêntica**.
- Nenhuma estratégia histórica supera o acaso após correção; a única significativa ficou **abaixo** do nulo.
- A frequência das dezenas nesta base não é perfeitamente uniforme (χ² = 56,2; 24 g.l.), sem dependência temporal;
  o efeito é pequeno, não gerou lucro e precisa de confirmação prospectiva e de fonte oficial.
- Nenhum modelo preditivo supera o campeão uniforme no Brier; o uniforme permanece campeão.
Relatórios completos em [`outputs/exemplos/`](outputs/exemplos/).

## Documentação
[`MATH`](docs/MATH.md) · [`DATA`](docs/DATA.md) · [`VALIDATION`](docs/VALIDATION.md) ·
[`DECISIONS`](docs/DECISIONS.md) · [`IMPLEMENTATION_PLAN`](docs/IMPLEMENTATION_PLAN.md) · [`CHANGELOG`](CHANGELOG.md)
