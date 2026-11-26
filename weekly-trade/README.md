# Brazil Weekly Trade Tracker (v0.4)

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
