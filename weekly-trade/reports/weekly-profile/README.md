# Trade nowcaster — histórico, perfil semanal e projeções

**Execução: 26/11/2026. Última divulgação já registrada na base: 23/11/2026.** Foram usados os arquivos existentes no projeto; esta execução não realizou uma nova coleta online. Unidades: US$ bilhões FOB, salvo indicação contrária.

## Histórico e projeção semana a semana

![Histórico e projeções](history_projection.png)

Cada bloco mostra um mês observado: linha colorida = projeção pelo perfil semanal, tracejado cinza = B0 (extrapolação da média diária constante), ponto preto = fechamento reportado. São 11 meses de avaliação mais novembro em aberto. Os meses são descontínuos e não há linhas ligando meses ausentes. Os trajetos foram reconstruídos; não constituem previsões originalmente publicadas em cada semana.

Detalhes por mês: [exportações](exports_monthly.png) e [importações](imports_monthly.png). Versões vetoriais: [panorama](history_projection.svg), [X](exports_monthly.svg), [M](imports_monthly.svg).

## Como o padrão semanal entra na conta

![Semanas empilhadas](stacked_weeks.png)

Os 23 meses completos fornecem 113 semanas. As curvas finas mostram a média diária semanal relativa à média do próprio mês; a linha espessa é o perfil regularizado. O eixo horizontal é a parcela dos dias úteis transcorridos, alinhando semanas de tamanhos diferentes. A normalização das curvas históricas usa o fechamento: é descritiva. O nowcast do mês-alvo usa apenas o acumulado já observado e um perfil estimado em meses anteriores.

Com a amostra atual, o último quinto dos dias úteis tem intensidade estimada de **96,78 em X e 94,97 em M**, contra média mensal 100. Esse padrão reduz a extrapolação de um acumulado observado antes do fim do mês. Ele é uma média regularizada, não uma regra que todos os meses obedeçam. O modelo supõe ritmo diário constante dentro de cada semana observada.

## Projeção corrente

| Novembro/2026, parcial de 23/11 | B0 | Perfil semanal P | P menos B0 |
|---|---:|---:|---:|
| Exportações | 34,64 | **34,32** | −0,31 |
| Importações | 25,43 | **25,00** | −0,43 |
| Saldo comercial | 9,21 | **9,33** | +0,12 |

O denominador é **13 dias transcorridos de 19 dias úteis totais**, ainda provisório no cadastro. Os resultados são condicionais a esse calendário. Novembro ainda não tem realizado no relatório.

### A divulgação veio alta ou baixa?

| Acréscimo entre 16/11 e 23/11 | Esperado pelo perfil e parcial anterior | Acréscimo registrado | Diferença |
|---|---:|---:|---:|
| Exportações | 6,66 | 8,50 | **+27,5%** |
| Importações | 5,34 | 5,40 | **+1,2%** |

A novidade de X aumenta a projeção mensal de 31,67 para 34,32; a de M, de 24,91 para 25,00. Trata-se de notícia líquida do acumulado, **incluindo possíveis revisões e arredondamentos**: as duas primeiras parciais vêm de notícias arredondadas e a terceira, do HTML oficial registrado. A diferença não deve ser interpretada como fluxo isolado da terceira semana perfeitamente identificado. Não há surpresa atribuída à primeira semana sem um prior mensal independente.

## Comparação fora da amostra reconstruída

Treino inicial de 12 meses e janela expansiva, sempre usando somente meses anteriores ao alvo. Os 11 meses de teste geram 43 cortes de projeção, excluindo a observação de fechamento. B0 e P são comparados nas mesmas observações.

| Fluxo | MAE B0, US$ mi | MAE P, US$ mi | Variação do MAE | RMSE B0, US$ mi | RMSE P, US$ mi |
|---|---:|---:|---:|---:|---:|
| X | 1.550,54 | 1.514,47 | **−2,33%** | 2.492,47 | 2.429,81 |
| M | 911,18 | 867,04 | **−4,84%** | 1.429,72 | 1.394,38 |
| Saldo | 1.311,52 | 1.288,21 | **−1,78%** | 2.446,26 | 2.406,08 |

Os ganhos são modestos e variam por horizonte. O MAE de X piora ligeiramente na segunda semana (1.620,21 → 1.631,70), enquanto melhora nas demais; o RMSE de X e M piora na quarta semana. Assim, o novo perfil não domina B0 em todas as comparações. As 43 projeções são dependentes dentro dos 11 meses, e os snapshots não reproduzem as vintages originalmente disponíveis em cada divulgação. A amostra não sustenta uma conclusão de ganho estável em produção.

## Rastreabilidade e reprodução

- [Metodologia completa](../../WEEKLY_PROFILE.md): fórmulas, encolhimento, calendário, revisão do perfil e contratos de dados.
- [summary.json](summary.json): especificação, contagens, métricas, projeção atual e hashes das entradas.
- [predictions.csv](predictions.csv): os 43 cortes históricos e seus tamanhos de treino.
- [scores.csv](scores.csv): MAE, RMSE e viés agregados e por semana.
- [live_nowcasts.csv](live_nowcasts.csv): projeções recalculadas a partir das parciais datadas.
- [release_news.csv](release_news.csv): expectativa, novidade do acumulado e revisão da projeção.
- [weekly_surprises.csv](weekly_surprises.csv): surpresa nos fluxos individuais reconstruídos.
- [stacked_weeks.csv](stacked_weeks.csv) e [profile_bins.csv](profile_bins.csv): dados do empilhamento e parâmetros estimados.
- [chart_data.json](chart_data.json): mesmos números usados pelas figuras.

```sh
python weekly-trade/weekly_profile.py --as-of 2026-11-26
python -m pip install -r weekly-trade/requirements-charts.txt
python weekly-trade/plot_weekly_profiles.py
python -m unittest discover -s weekly-trade/tests -v
```

Este README descreve o retrato versionado de 26/11/2026; ao gerar outro corte, consultar a data e os valores produzidos em `summary.json`.
