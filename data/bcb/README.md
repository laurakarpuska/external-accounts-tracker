# Atualização automática do Banco Central

O script [`scripts/update_bcb.py`](../../scripts/update_bcb.py) consulta a **API pública SGS do Banco Central**, sem credenciais. Coleta mensalmente desde 2015: exportações/importações de bens (BP), saldo de bens, serviços, renda primária/secundária, conta corrente e investimento direto no país. Também captura os percentuais de conta corrente e IDP sobre PIB em 12 meses publicados pelo BC.

## Rodar

```bash
python scripts/update_bcb.py
python -m unittest discover -s tests -p 'test_update_bcb.py' -v
```

Saídas automáticas (após primeira execução com acesso à API):
- `data/bcb/monthly.csv`: observações mensais, US$ bilhões para fluxos, percentuais BCB de 12 meses para razões.
- `data/bcb/annual.csv`: apenas anos **com 12 meses completos** em todas as séries de fluxo.
- `data/bcb/ytd.csv`: janeiro até o último mês consecutivo completo de cada ano, **não anualizado**.
- `data/bcb/metadata.json`: códigos SGS, unidade e data da coleta.

A workflow [`update-bcb.yml`](../../.github/workflows/update-bcb.yml) está programada para dias úteis e pode ser disparada em **Actions → Update BCB external accounts → Run workflow**. A execução faz commit dos CSVs quando houver mudança; não altera as premissas do modelo nem os arquivos históricos de notas. Requer GitHub Actions habilitado e permissão de escrita para o token do workflow.

**Conceitos:** SGS mensal de BP6; fluxos originalmente em US$ milhões são divididos por 1.000. As séries SGS de razão sobre PIB são percentuais de 12 meses e **não são somadas**. Os saldos anual e YTD são somas dos fluxos mensais, validados contra identidades contábeis. Revisões históricas do BC serão refletidas nos próximos commits; o Git preserva o histórico de versões.

**Limite desta primeira etapa:** o coletor e a workflow foram adicionados, mas a API ainda precisa ser executada para povoar a série histórica no repositório. O arquivo Excel anterior permanece um protótipo independente e ainda não consome automaticamente esses CSVs. Próxima integração: regenerar a planilha a partir de `monthly.csv`, `annual.csv` e `ytd.csv`, preservando um arquivo separado de hipóteses editáveis.
