# External Accounts Tracker

## Start here — weekly and monthly trade nowcasting

- [Weekly trade project README](weekly-trade/README.md): model, data, results and reproduction instructions.
- [TASK.md — historical data expansion](weekly-trade/TASK.md): research intern handoff and acceptance criteria.
- [Baseline charts and results](weekly-trade/reports/weekly-profile/README.md): versioned 26 November 2026.


Acompanhamento das contas externas brasileiras: conta corrente, comércio exterior, financiamento e comparação internacional.

## Notas

| Data de corte | Nota | Conteúdo |
|---|---|---|
| 28/12/2026 | [External outlook update](notes/2026-12-28-external-outlook.md) | November BCB data, a data-only revision to the 2026–27 exercise, and financing coverage. |
| 19/11/2026 | [Pipeline de IDP: 2027 versus 2028](notes/2026-11-19-fdi-project-pipeline.md) | Projetos estrangeiros, estágio de execução, calendário e distinção entre anúncios, capex e IDP. |
| 18/11/2026 | [Exercício de projeção para 2027](notes/2026-11-18-projection-exercise.md) | Fechamento de 2026 e cenário 2027: desaceleração das importações, Brent US$63, volumes de petróleo, serviços, renda e IDP; hipóteses editáveis e cálculo reproduzível. |
| 18/11/2026 | [Petróleo em volume e contas correntes de emergentes](notes/2026-11-18-oil-volumes-and-peers.md) | Produção e exportações físicas de petróleo em 2015–2025 e jan–set/2026; conta corrente de dez emergentes em 2019–2027, com projeções do FMI identificadas e séries em CSV. |
| 18/11/2026 | [Box: external outlook for 2027](notes/2026-11-18-external-outlook-box.md) | Rascunho em revisão para o Year Ahead: petróleo, volumes, geopolítica, conta corrente e financiamento; fontes fora do box. |
| 18/11/2026 | [2027: petróleo e geopolítica](notes/2026-11-18-2027-oil-geopolitics.md) | Premissa de Brent de US$89 para US$63, sensibilidade de receita e volume, Golfo, diesel, China e acesso a mercados; projeções públicas com data e horizonte. |
| 18/11/2026 | [Brasil: contas externas e agenda para 2027](notes/2026-11-18-catch-up.md) | Séries revisadas do BC, composição do financiamento, comércio e geopolítica, Europa, comparação internacional e hipótese de trabalho para 2027. |

## Atualização automática do BC

O [coletor mensal SGS](data/bcb/README.md) e a [workflow do GitHub Actions](.github/workflows/update-bcb.yml) permitem baixar dados do balanço de pagamentos desde 2015, agregar os anos completos e acompanhar o acumulado do ano corrente. A primeira execução precisa ser disparada no Actions; o Excel de cenário ainda não está conectado automaticamente aos CSVs.

## FX interventions and currency flows

The [FX interventions tracker](fx-interventions/README.md) records BCB intervention instruments (outright spot sales, spot-plus-reverse-swap and funding lines), event-study conventions, FX-flow research questions and the 19 November 2026 case. It contains an instrument guide, source inventory, dated notes and a reproducible analysis *scaffold*. The full historical event panel is not yet imported or independently revalidated. The project's current-account, trade and projection work remains separate.

## Organização da análise

1. **Conta corrente:** bens, serviços, renda primária e renda secundária; valores em dólares e em proporção do PIB.
2. **Financiamento:** investimento direto no país e no exterior, carteira e demais fluxos; distinguir registros contábeis de movimentação cambial.
3. **Comércio:** preços, volumes, produtos e parceiros; separar petróleo e derivados dos demais bens.
4. **Contexto internacional:** tarifas, acordos, regras de acesso a mercados e comparação entre países.
5. **Perspectivas:** hipóteses econômicas explícitas e identificação dos indicadores que poderiam confirmá-las ou contrariá-las.

## Convenções

- Cada nota registra sua data de corte, as competências dos dados e os links das fontes.
- Valores realizados, projeções de terceiros e exercícios de sensibilidade são identificados separadamente. Projeções de BC, FMI, bancos e outras instituições não constituem projeções próprias do projeto; data, horizonte e origem devem ser registrados.
- A balança comercial do BC e a balança aduaneira do MDIC seguem conceitos diferentes; a passagem entre elas exige ajustes.
- A conta capital estrita é distinta da conta financeira.
- Séries históricas podem ser revisadas. Uma atualização deve registrar a nova data de consulta e as mudanças relevantes, preservando a nota datada anterior.
- As notas são documentos de pesquisa apoiados em fontes públicas e em premissas explicitamente fornecidas pela autora. Quando a fonte original de uma premissa não foi recuperada, isso é indicado. A estrutura contém documentação em Markdown, séries e um exercício contábil de projeção com hipóteses editáveis. Ainda não inclui rotina automática de coleta nem modelo econométrico estimado.

## Exercício de projeção

A [nota de projeção](notes/2026-11-18-projection-exercise.md) apresenta o cenário, as hipóteses e suas sensibilidades. O modelo separa observações, fechamento estimado de 2026 e projeções condicionais de 2027. Somente o Brent US$89/US$63 é atribuído à premissa JPMorgan fornecida pela autora; os demais números são hipóteses próprias de trabalho.

Para reproduzir os resultados com Python, sem dependências externas ou consultas de rede:

```bash
python scripts/project_external_accounts.py
```

As entradas estão em `data/2026-11-18-projection-inputs.json`. O comando atualiza `data/2026-11-18-projection-results.json` e as [tabelas calculadas](notes/2026-11-18-projection-tables.md). A nota é uma fotografia datada: mudanças de dados ou hipóteses exigem revisar seu texto e registrar uma nova data de corte.

## Fontes principais

- [Banco Central do Brasil — Estatísticas do setor externo](https://www.bcb.gov.br/estatisticas/estatisticassetorexterno)
- [Banco Central do Brasil — Dados abertos](https://dadosabertos.bcb.gov.br/)
- [ANP — Dados estatísticos](https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-estatisticos/)
- [MDIC — Comex Stat](https://comexstat.mdic.gov.br/)
- [FGV/IBRE — Icomex](https://portalibre.fgv.br/icomex)
- [FMI — World Economic Outlook](https://data.imf.org/datasets/WEO)
- [BCE — Estatísticas](https://www.ecb.europa.eu/stats/html/index.en.html)
- [Eurostat](https://ec.europa.eu/eurostat/)

Os links específicos e as séries usadas em cada análise estão na própria nota.

## Weekly trade nowcast and import activity

The [weekly trade tracker](weekly-trade/README.md) preserves partial releases and implements an offline-reproducible nowcast pilot, backtesting and a category-allocation kernel. See its methodology and status for the data limitations and validation requirements.

## December projection update

Run `python scripts/update_external_projection_20261228.py` to regenerate the [updated tables](notes/2026-12-28-projection-tables.md) and results. The [outlook](notes/2026-12-28-external-outlook.md) documents the data-only revision and financing caveats. The November exercise remains available unchanged.
