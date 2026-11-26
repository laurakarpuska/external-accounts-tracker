# Perfil semanal e surpresa das divulgações

Implementação: 26/11/2026. Código: [weekly_profile.py](weekly_profile.py). Resultados reproduzíveis: [relatório](reports/weekly-profile/README.md).

## Pergunta e mudança do modelo

O benchmark B0 extrapola o acumulado supondo que todos os dias úteis do mês têm o mesmo fluxo esperado. A extensão P aprende a distribuição dos fluxos dentro do mês. Assim, uma primeira parcial forte ou um fim de mês sazonalmente mais fraco não são automaticamente extrapolados ao mês inteiro.

O nível mensal é inferido a cada divulgação a partir do acumulado corrente. O modelo ainda não inclui um prior mensal independente, variáveis externas, sazonalidade por mês do ano, tendência entre meses ou um coeficiente estimado de persistência da surpresa. Com 23 meses descontínuos, esses parâmetros não seriam bem identificados.

## 1. Empilhar semanas comparáveis

Para cada mês completo, usamos os fluxos **individuais** de um mesmo snapshot e seus dias úteis. O gráfico descritivo apresenta:

\[
z_{m,w}=100\frac{Y_{m,w}/d_{m,w}}{F_m/D_m}.
\]

Um índice 110 significa média diária 10% acima da média daquele mês. Essa normalização usa o fechamento do mês e serve para estudar o perfil histórico; ela não é uma surpresa que seria conhecida durante o mês.

Para estimar o perfil, construímos a função acumulada de cada mês, normalizando pelo **somatório das semanas desse snapshot**. Isso assegura fechamento em 1 apesar de diferenças de arredondamento de até US$ 2 milhões em relação ao total reportado. O fechamento reportado continua sendo o alvo na avaliação.

Dentro de cada semana, supomos ritmo diário uniforme, pois não há observações diárias. Interpolamos a curva acumulada em 0%, 20%, 40%, 60%, 80% e 100% dos dias úteis. As cinco faixas são partes do calendário útil: não correspondem mecanicamente à primeira, segunda ou quinta semana. Esse alinhamento trata semanas de um dia e meses de quatro semanas sem confundir S5 com a última semana do mês.

## 2. Estimar e regularizar o perfil

Para cada fluxo X ou M, calculamos a média das participações nas cinco faixas entre os meses de treino. Cada mês tem o mesmo peso. O perfil é encolhido em direção a participações uniformes de 20%:

\[
q_b=(1-\lambda)\,0{,}2+\lambda\,\overline q_b,
\qquad \lambda=\frac{n}{n+12}.
\]

As participações somam 1 e geram uma função acumulada crescente, \(C(p)\). O número de faixas, o mínimo de 12 meses e a constante de encolhimento 12 foram fixados como escolhas parcimoniosas, sem busca de parâmetros nos meses de teste. Abaixo do mínimo, P usa o perfil plano e coincide com B0.

## 3. Transformar o perfil em nowcast

Com acumulado observado \(A_k\), dias transcorridos \(d_k\) e dias totais \(D\):

\[
\widehat F_k=\frac{A_k}{C(d_k/D)}.
\]

Nenhum fechamento do mês-alvo entra nessa conta. O denominador do mês corrente depende apenas do calendário útil e dos perfis de meses anteriores. Um perfil plano resulta exatamente em \(B0=A_kD/d_k\). No fechamento, a projeção coincide com o acumulado final; esse ponto não entra no cálculo de erro de previsão.

## 4. Dizer se a divulgação veio alta ou baixa

Depois da primeira semana, o modelo constrói a expectativa para o acréscimo seguinte:

\[
\widehat{\Delta A_k}=\widehat F_{k-1}\{C(d_k/D)-C(d_{k-1}/D)\}.
\]

O arquivo de novidades registra o acréscimo observado, o esperado, a diferença em US$ milhões e a diferença percentual. A revisão da projeção causada pela novidade é:

\[
\Delta\widehat F_k=\frac{\Delta A_k-\widehat{\Delta A_k}}{C(d_k/D)}.
\]

Se o perfil muda porque outro mês de treino ficou disponível, `release_news.csv` separa a atualização do perfil da notícia do acumulado: `total_forecast_revision = profile_revision + forecast_revision`. `forecast_before` é a projeção anterior recalculada sob o perfil novo; `previous_forecast_recorded` preserva a projeção efetivamente calculada na divulgação anterior.

A primeira semana não recebe surpresa relativa à semana anterior, pois ainda não há nível mensal independente. O sinal é acima/abaixo da expectativa condicional; não é um teste de significância estatística nem um percentil calibrado.

**Nos seeds atuais de novembro, as diferenças entre acumulados incluem possíveis revisões e arredondamentos.** Por isso o rótulo é notícia líquida entre divulgações. Datas anterior/atual e dias acumulados ficam registrados. Um intervalo que abrange duas semanas não vira uma semana fictícia. `weekly_surprises.csv`, por sua vez, usa fluxos individuais de um mesmo snapshot, mas continua sendo uma reconstrução histórica.

## 5. Protocolo de avaliação e informação disponível

- 23 meses completos e conciliados: 20 meses secundários ADVFN de 2015–2019, mais agosto, setembro e outubro de 2026 em snapshots oficiais consolidados; 113 semanas.
- Setembro de 2016 permanece excluído pela diferença de US$ 900 milhões em importações. A correção candidata não foi aplicada. Meses parciais de outras fontes não são artificialmente completados.
- Os primeiros 12 meses iniciam o treino. Os 11 meses posteriores produzem 43 previsões antes do fechamento, comuns a B0 e P. Em cada mês avaliado, o perfil usa somente meses anteriores.
- O treino é expansivo. Os meses de teste anteriores passam a integrar o treino dos meses seguintes. Há lacunas entre os meses, inclusive 2019–2026; não há interpolação de meses ausentes.
- Para as projeções a partir de divulgações datadas, um fechamento oficial só entra após sua primeira data disponível registrada. As fontes secundárias antigas não têm data original comprovada, portanto todo esse exercício permanece identificado como reconstrução.
- Os trajetos de novembro foram recalculados agora usando as parciais arquivadas; não são um registro de projeções que o modelo já tivesse emitido naquelas datas.
- As 43 previsões não são 43 observações independentes: pertencem a 11 meses. Os erros são agregados por corte semanal e também reportados por semana, sem intervalos de confiança fabricados.
- O calendário de novembro (19 dias úteis) continua provisório. As projeções atuais são condicionais a esse denominador e aos 13 dias transcorridos informados na parcial de 23/11.

## 6. Atualização e arquivos

O módulo lê os CSVs de histórico existentes e seleciona automaticamente os meses completos admitidos pela auditoria. Para acrescentar histórico, preservar o mesmo contrato: semanas individuais, dias úteis, total mensal reportado, identificador de snapshot/fonte e datas de publicação quando disponíveis. Atualizar os arquivos de cobertura após conciliação; não promover candidatos sem revisão. Um arquivo completo de outro ambiente pode ser convertido para esses contratos sem mudar o modelo.

```sh
python weekly-trade/weekly_profile.py --as-of 2026-11-26
python -m pip install -r weekly-trade/requirements-charts.txt
python weekly-trade/plot_weekly_profiles.py
python -m unittest discover -s weekly-trade/tests -v
```

`tracker.py run` também executa o perfil e salva o relatório em `output/weekly-profile/`. Para renderizar essa execução:

```sh
python weekly-trade/plot_weekly_profiles.py --input weekly-trade/output/weekly-profile/chart_data.json --out weekly-trade/output/weekly-profile
```

`summary.json` registra especificação, contagens, métricas, projeção atual e hashes SHA-256 das entradas. `predictions.csv` preserva cada previsão e seu tamanho de treino. `scores.csv` contém MAE, RMSE e viés por fluxo/horizonte. Os gráficos usam os mesmos números de `chart_data.json`; nenhuma observação faltante é preenchida.

Os próximos ganhos dependem de calendário verificado, mais meses completos e vintages originais para distinguir fluxo novo de revisão. O ganho inicial é uma evidência descritiva da amostra disponível, não uma validação definitiva de desempenho em produção.
