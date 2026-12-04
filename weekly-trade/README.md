# Brazil Weekly Trade Tracker (v0.4)

## December 4, 2026 — November closure and dashboard (research branch)

- [November release and archived forecast evaluation](reports/releases/2026-12-04-november-close.json): observed X=US$35.036bn, M=US$27.372bn, S=US$7.664bn, at contemporary press precision. Recorded availability date 2026-12-04; verify against detailed official consolidated workbook before treating as final exact precision.
- [Open standalone HTML dashboard](reports/releases/2026-12-04-dashboard.html) (view via GitHub Pages or download/open HTML): November actual versus the previously archived P and B0 forecasts and two explicitly non-model December benchmarks.
- P as archived for November 23: X=34.324, M=24.998, balance=9.326 (US$bn). P signed errors (forecast − actual): X=−0.712, M=−2.374, S=+1.662. B0 signed errors X=−0.401, M=−1.942, S=+1.542.
- **No December weekly nowcast yet.** P requires an actual December partial release. Carry-November and prior-year November-to-December growth are descriptive benchmarks, not P. Latest reconstructed-profile backtest remains the November 26, 2026 baseline; no new profile backtest or test-suite run is claimed.
- **Important:** November's closing monthly X/M is added to `data/monthly_seed.csv`, **not** to the weekly training sample. No weekly breakdown from the same verified consolidated snapshot has been added. November P vintage (23 November) remains frozen and is not re-estimated with November closure information. December benchmark values are preliminary; review comparators for data revisions.


## Start here — project handoff (1 December 2026)

**Objective:** forecast monthly Brazilian customs exports (X), imports (M) and trade balance (X−M) after each weekly SECEX release. This is distinct from BCB balance-of-payments trade.

**Research intern:** start with [TASK.md](TASK.md). The priority is historical data expansion and validation, not model redesign.

| Component | Location |
|---|---|
| Main CLI and live pilot | [tracker.py](tracker.py) |
| Weekly profile model P | [weekly_profile.py](weekly_profile.py) |
| Benchmark and methodology | [METHODOLOGY.md](METHODOLOGY.md), [WEEKLY_PROFILE.md](WEEKLY_PROFILE.md) |
| Historical acquisition and audit | [backfill.py](backfill.py), [advfn_archive.py](advfn_archive.py) |
| Historical data inventory | [data/history/README.md](data/history/README.md) |
| SPE acquisition lead | [SPE_ACQUISITION.md](data/history/SPE_ACQUISITION.md) |
| Baseline figures, predictions and scores | [reports/weekly-profile/README.md](reports/weekly-profile/README.md) |
| Source inventory | [SOURCES.md](SOURCES.md) |

### Model and status

B0 extrapolates the accumulated flow A using elapsed business days d and total business days D: forecast = A × D/d. P replaces d/D with a regularized cumulative share learned from earlier complete months. Estimate X and M separately. The profile uses five equal business-day-progress bins and shrinkage toward a uniform profile. The H alternative is retained in the tracker; see methodology.

The 26 November baseline uses 23 reconciled months (113 weeks), with 12 initial training months and 43 pre-close forecasts across 11 test months. Reconstructed MAE (US$ million): X 1550.54 → 1514.47; M 911.18 → 867.04; balance 1311.52 → 1288.21 (B0 → P). Gains are modest and not uniform across horizons. These are not genuine real-time vintage results.

Last archived partial in that report: 23 November 2026; P forecasts X 34.32, M 25.00 and balance 9.33 (US$ billion), conditional on a provisional 19-business-day calendar. Do not treat these as updated December 1 forecasts.

**Main blocker:** limited, discontinuous history and few verified original release vintages. Secondary month-end snapshots may train reconstructed profiles but cannot establish what was known at each historical release. Online collection and calendar verification remain open; no fresh execution was performed during this documentation review.


## Perfil semanal implementado — 26/11/2026

O nowcaster agora empilha os fluxos semanais de **23 meses completos (113 semanas)**, ajusta pelo número de dias úteis e estima um perfil ao longo do mês. O fechamento projetado é o acumulado observado dividido pela parcela esperada do mês já transcorrido. O teste cronológico usa 12 meses iniciais de treino e 43 projeções em 11 meses seguintes; o histórico é reconstruído, não um arquivo de vintages semanais em tempo real.

**[Gráficos e resultados](reports/weekly-profile/README.md)** · [Metodologia do perfil](WEEKLY_PROFILE.md) · [Código](weekly_profile.py)

![Histórico e projeções semanais de exportações e importações](reports/weekly-profile/history_projection.png)

```sh
python weekly-trade/weekly_profile.py --as-of 2026-11-26
python -m pip install -r weekly-trade/requirements-charts.txt
python weekly-trade/plot_weekly_profiles.py
```

O núcleo numérico continua sem dependências externas; somente as figuras PNG/SVG usam Matplotlib. O comando habitual `tracker.py run` também produz o perfil em `output/weekly-profile/` e acrescenta `exports_profile`, `imports_profile` e `balance_profile` ao arquivo principal de nowcasts. B0 e H ficam disponíveis para comparação. A captura agendada recalcula o perfil com os dados arquivados e disponibiliza as figuras no artefato da execução.

Os arquivos em `reports/weekly-profile/` são o retrato versionado de 26/11/2026, com última parcial na base em 23/11/2026. Não representam uma nova coleta online nesta data.

Objetivo: converter as divulgações parciais do MDIC em (i) nowcast do mês fechado de exportações/importações/saldo e (ii) indicadores de demanda por categoria de uso. O primeiro produto tem um piloto operacional offline; o segundo tem núcleo de alocação implementado, mas depende de validar os arquivos e a ponte de classificações. Não confundir estimativas com observações.

## Quick start (Python 3.11+; Windows/macOS/Linux; sem bibliotecas externas)
A partir da raiz do repositório:
```sh
python weekly-trade/tracker.py run --as-of 2026-11-24
python -m unittest discover -s weekly-trade/tests -v
```
Saídas em `weekly-trade/output/`: nowcasts.csv (por vintage), backtest.csv, scores.csv, trade.svg (mensal realizado + nowcast, US$ bi). O exemplo usa as fontes datadas em data/; não depende de internet. Para escolher outro diretório de dados/saídas, use --data-dir e --output-dir antes do subcomando.

```sh
python weekly-trade/tracker.py capture
python weekly-trade/tracker.py pull-monthly --start 2015-01 --end 2026-10
python weekly-trade/tracker.py run
```
capture tenta arquivar HTML, Tabela_Resumo.xlsx, Setores_Produtos.xlsx e Nota.pdf; mantém hashes SHA-256 e registra ausências sem destruir capturas anteriores. pull-monthly consulta Comex Stat por fluxo; grava respostas brutas com data de recuperação e acrescenta vintage mensal. Ambos dependem de acesso à rede; endpoints e parser de produção ainda precisam de teste ponta a ponta. Não desabilitar TLS. Se a rede estiver bloqueada, os comandos offline continuam funcionando.
A workflow GitHub Actions roda testes em três sistemas e captura em dias úteis após a divulgação, além de permitir execução manual. A coleta não pressupõe que toda segunda-feira haja divulgação. Arquivos brutos imutáveis são guardados em data/raw; para volume maior, manter os mesmos caminhos relativos em armazenamento de objetos e versionar manifestos. Nunca fazer commit de credenciais.

## Dados
- data/weekly_seed.csv: quatro vintages históricos conferidos manualmente nas fontes públicas (precisão original, não reconstruídos por diferenças); inclui outubro e novembro/2026.
- data/monthly_seed.csv: fechamentos publicados de setembro/outubro de 2026, com valores aproximados à precisão publicada.
- data/calendar.csv: dias úteis totais do piloto, com status e fonte; estender com calendário oficial antes de novos nowcasts. Ausência não é imputada.
- data/raw: arquivos capturados por conteúdo, com manifestos por data/hash; data/weekly_captured.csv e data/monthly_captured.csv: registros normalizados adicionados pelo coletor. A série não sobrescreve vintages. `run` seleciona a maior precisão por data e deixa versões no arquivo bruto. Não editar registros antigos silenciosamente.
- data/weekly_seed.csv e data/monthly_seed.csv são suficientes para rodar o piloto, mas não para estimar um modelo econométrico validado.
- Recuperação histórica: `python weekly-trade/tracker.py parse-news --url URL --total-days N --elapsed-days N`. Use apenas artigos oficiais datados e calendário verificado. Arquiva o HTML e extrai os acumulados; falha se a redação for incompatível; não inventa parciais. Ver SOURCES.md.
- Categoria econômica: `python weekly-trade/tracker.py allocate --weekly FILE --weights FILE --month YYYY-MM --as-of YYYY-MM-DD --out FILE`. Contratos e tratamento do residual em METHODOLOGY.md. As planilhas semanais precisam ser normalizadas e conciliadas antes desse comando; o arquivo real ainda não foi inspecionado no ambiente de execução.

## Status / critérios de promoção
1. Piloto: arquivo de quatro vintages, dois fechamentos, modelo benchmark e correção histórica com fallback, backtest, figura e testes unitários.
2. Pendente: primeira execução online; preencher calendário oficial, ampliar backfill datado (ideal 2015–2026), testar precisão de parsing, registrar cobertura e medir erros por horizonte. Não promover modelo antes de comparação fora da amostra.
3. Pendente: ponte ISIC×CUCI→CGCE usando composição histórica NCM, revisão de cobertura, agregados mensais e preços/quantum, validação contra PIM/PMS/PMC e FBCF. As categorias semanais alocadas são estimadas, não CGCE oficial.
4. Pendente: intervalos calibrados fora da amostra e dessazonalização em tempo real. Não fabricar banda de confiança com quatro observações.

Fontes: [SOURCES.md](SOURCES.md). Metodologia: [METHODOLOGY.md](METHODOLOGY.md).

## Historical backfill (v0.2)
See [history README](data/history/README.md): 85 weekly-flow rows in 22 snapshots for 2025–Oct 2026, plus 7 dated/undated historical article candidates, and monthly release vintages. These are a separate layer, not automatically used for a real-time backtest. Run `python weekly-trade/backfill.py audit` offline; `python weekly-trade/backfill.py crawl --start 2023 --end 2026 --limit 100` to extend online. Full historical recovery and calendar verification remain pending.

## Historical backfill (v0.3)
The [SPE acquisition register](data/history/SPE_ACQUISITION.md) identifies the source chart since 2014 and documents requests for the original workbook, pending actual contact. Independent fallback: 103 additional weekly rows in 21 month-end tables for 2015–2019 (secondary, date of snapshot unknown), available in [history](data/history/README.md). Offline validation: `python weekly-trade/advfn_archive.py audit`. As of v0.4, reconciled complete months enter the explicitly reconstructed profile model; they remain excluded from the genuine-vintage backtest.
