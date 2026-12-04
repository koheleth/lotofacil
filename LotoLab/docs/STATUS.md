# STATUS — LotoLab (atualizado em 02/12/2026)

Para retomar em outra sessão: "Leia CLAUDE.md e docs/STATUS.md, confira o estado real do repositório e continue da
primeira fase incompleta. Execute testes antes de declarar a fase aprovada."

## Ambiente
Linux x86_64, 4 CPUs, Python 3.13.18, numpy 2.5.5, scipy 1.18.1, pandas 3.0.5, pymoo 0.6.2, ortools 9.15,
scikit-learn 1.9.1, streamlit 1.68.0 (versões exatas em `requirements.lock` e em cada `manifest.json`).

## Fases
| Fase | Estado | Evidência |
|---|---|---|
| 0 Bootstrap | ✅ concluída | venv + lockfile, configs validadas por pydantic, docs, scripts de instalação |
| 1 Motor matemático | ✅ concluída | `tests/unit/*` (invariantes §14.1), `tests/integration/test_dados_reais.py` (fixtures §2.1), `theory` |
| 2 Simulador | ✅ concluída | `legacy-audit` idêntico; `tests/leakage/*`; backtest 1001–3843 (216.068 avaliações, 100 réplicas de controle) |
| 3 Estatística | ✅ concluída | 20 hipóteses com 500 históricos nulos; teste de validação do χ² por simulação |
| 4 Otimização | ✅ concluída | `optimize` m = 2/4/6/10, finalistas exatos, CP-SAT certificado, benchmark |
| 5 Modelos | ✅ concluída (escopo scikit-learn) | nested 1001–3843 (5 famílias, 143 refits), teste de vazamento do nested |
| 6 Adaptativo | ✅ concluída | Champion–Challenger com decisões no banco; prospectivo imutável (testes de gatilho/idempotência) |
| 7 Integração oficial | ⛔ bloqueada/parcial | sem fonte oficial verificável de rateios/regras; importação manual funciona; API FastAPI não feita |
| 8 Release | 🟡 parcial | README, guia, changelog, scripts; instalação limpa em outra máquina **não** testada |

## Comandos executados nesta sessão (todos com sucesso)
`import`, `validate-data`, `theory`, `legacy-audit` (20 s), `backtest --start 1001 --end 3843` (34 s),
`stats --reps 500` (1m39s), `optimize` (4m34s), `models --start 1001 --end 3843` (10m51s), `benchmark`,
`prospective-register` (concurso 3844, forecast 1, hash 33255f97a44d4002, 12:11:46 UTC — banco local),
`pytest -q` (86 passed), `ruff check` (limpo), interface conferida com Playwright.

## Resultados reais (resumo; detalhes em `outputs/exemplos/`)
- Legado: reprodução **idêntica** (44 modelos, 125.092 linhas, JSON e controle).
- Teoria: E[receita fixa] = R$ 0,8982993551 por jogo (25,6657%); P(15) = m/D para qualquer estrutura.
- Backtest: todas as políticas perdem ≈ 74%; 1/60 hipóteses passa em Holm (Concentrado/FriasTotal m=4), **abaixo** do nulo.
- Estatística: rejeitam o nulo após Holm H01 (uniformidade marginal, χ²=56,2), H07/H09 (pares/trios — explicados
  pelas marginais, H19 p=0,81) e H17 (entropia, mesma causa). Sem dependência temporal (H03–H06, H11–H16, H20 em Holm).
- Otimização: CP-SAT certifica cobertura 14+ ótima global (151m); trade-off recuperação × receita zero mapeado.
- Modelos: campeão permanece **uniforme**; ewma e freq_janela rejeitados (piores); bayes e logística em observação.
  Motor B (secundário): bayes 21,42% de recuperação vs 19,50% nulo (p bruto 0,011) — coerente com o viés marginal
  retrospectivo; não é critério de promoção.
- Benchmark: avaliação exata de 10 jogos em 0,97–1,06 s (≈3,1–3,4 M sorteios/s), MC concorda com o exato (|z| < 1).

## Adicionado depois da primeira entrega
- `financeiro/rateio.py` + `import-payouts` + `popularity`: índice de popularidade, importação manual de rateios e
  modelo Poisson do efeito no rateio de 14/15. **Sem rateios importados, só o índice heurístico existe.**
- Protocolos prospectivos congelados (`configs/prospective.yaml`): P1 (controle nulo, 2 jogos) e **P2 (15 mais
  frequentes nos 500 concursos anteriores, 1 jogo)**. Ambos registrados para o concurso 3844 no banco local
  (P2: forecast 2, 14:21:40 UTC). Poder: detectar +1 p.p. exige ≈ 35.000 concursos (α = 0,0125 por checkpoint);
  no checkpoint de 5.000 o menor efeito detectável é ≈ 2,6 p.p.

## Pendências / próximos passos
1. Fase 7: localizar documentação oficial da Caixa (sorteios, rateios, preços, vigências) e implementar
   `data/caixa.py` com cache, timeout e conferência — sem inventar endpoint. Conferir a data do concurso 3082.
2. Validação prospectiva: importar o concurso 3844 quando publicado e rodar `prospective-evaluate --contest 3844`;
   pré-registrar o teste confirmatório da hipótese de viés marginal (H01) em concursos futuros.
3. Opcionais: XGBoost/LightGBM, redes neurais, FastAPI, NSGA-III, Optuna aninhado.
4. Testar instalação limpa (`scripts/instalar.sh`/`.ps1`) em Windows/macOS.
