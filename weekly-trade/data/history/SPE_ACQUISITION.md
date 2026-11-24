# SPE historical acquisition — 2026-11-24

## Verified evidence and limits
- [May 2021 PanMacro](https://www.gov.br/gestao/pt-br/central-de-conteudo/publicacoes/boletins/boletim-macrofiscal/2021/panmacro_spe_maio2021.pdf), page 20, chart of 52-week totals/daily moving averages, displayed dates 2014-10-24 to 2021-05-14, SECEX/ME.
- [September 2025 PanMacro](https://www.gov.br/fazenda/pt-br/central-de-conteudo/publicacoes/conjuntura-economica/panorama-macroeconomico/2025/panmacro_spe_slides_-setembro2025.pdf), p.138, displayed dates 2019–September 2025, SECEX/MDIC.
- [April 2026 executive summary](https://www.gov.br/fazenda/pt-br/central-de-conteudo/publicacoes/conjuntura-economica/panorama-macroeconomico/2026/panmacro_spe_slides_-abril2026_sumario_executivo.pdf), p.19.
- [November 2026 English PanMacro](https://www.gov.br/fazenda/pt-br/central-de-conteudo/publicacoes/conjuntura-economica/panorama-macroeconomico/2026/panmacro_spe_slides_english_version_november_2026.pdf).
- [Publication catalogue](https://www.gov.br/fazenda/pt-br/central-de-conteudo/publicacoes/conjuntura-economica/mais-boletim-de-conjuntura) and [SPE library](https://www.gov.br/fazenda/pt-br/orgaos/spe/biblioteca-de-acompanhamento-economico-da-spe/biblioteca-de-acompanhamento-economico-da-spe/): no publicly linked underlying workbook located in inspected entries or searches for XLSX/PPTX. This is not proof there is no such workbook. Evidence is PDF indexed text; page screenshots returned cache misses. No chart values transcribed.
- [SECEX FAQ](https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/perguntas-frequentes-faq/6-como-acesso-os), updated 12 Aug 2026: no archive of old preliminary spreadsheets, no reprocessing at weekly granularity; public final data monthly. Do not request a new weekly microdata product as a precondition. Ask SPE whether it retained an existing historical file constructed from releases; availability, convention and revision policy unknown.
- Identification: rolling sum R_t=Σ_{j=0}^{51} z_{t-j}; differencing gives R_t−R_{t−1}=z_t−z_{t−52}. Even exact rolling sums do not uniquely determine weekly flows without starting conditions or independent constraints; chart digitization adds measurement error and daily-average denominators may vary. Do not use smoothed curves as weekly observations. Do not infer that the graph dates are the first release dates or that all underlying data are available.

## Contacts and request order
1. SPE, Subsecretaria de Política Macroeconômica: spe.macro@fazenda.gov.br; Coordenação-Geral de Projeções Econômicas: hugo.carcanholo@fazenda.gov.br. [Official directory](https://www.gov.br/fazenda/pt-br/composicao/quem-e-quem), checked 2026-11-24.
2. MDIC/SECEX, Departamento de Estatísticas e Estudos de Comércio Exterior: secex-diest@mdic.gov.br; Coordenação-Geral de Estatísticas de Comércio Exterior: cget@mdic.gov.br. [Official directory](https://www.gov.br/mdic/pt-br/acesso-a-informacao/institucional/quem-e-quem-principais-cargos-e-respectivos-ocupantes/).
3. If necessary request an existing record via [Fala.BR](https://falabr.cgu.gov.br/web/home), Ministry of Finance, then MDIC. No request submitted or correspondence sent. Do not imply institutional affiliation or ask for restricted data. Public aggregate information only.

## Draft email (not sent)
Subject: Série histórica semanal da balança comercial — Panorama Macroeconômico

Prezados,

Estamos desenvolvendo um acompanhamento de alta frequência da balança comercial brasileira. Identificamos no Panorama Macroeconômico da SPE (p. 138 de setembro de 2025 e p. 20 de maio de 2021) o gráfico de saldo acumulado em 52 semanas e de médias diárias móveis de exportações e importações, com histórico desde pelo menos 2014.

Vocês poderiam, por gentileza, indicar a fonte ou compartilhar, caso disponível para divulgação pública, a base original utilizada na elaboração do gráfico, preferencialmente em CSV ou Excel? O ideal seria obter os valores de exportações e importações em cada semana antes da transformação em média móvel, com as datas de referência e o número de dias úteis. A série desde 2014 até a data mais recente já seria de enorme ajuda.

Também seria importante entender se o histórico é formado pelas prévias arquivadas a cada divulgação, pelos fechamentos mensais desagregados em semanas ou por outra convenção, e se as observações anteriores são revisadas. Caso exista histórico das versões publicadas ou valores acumulados no mês a cada divulgação, gostaríamos de conhecer sua disponibilidade.

Não buscamos dados individualizados ou sujeitos a sigilo, apenas agregados já existentes.

Muito obrigada!

## LAI fallback (not submitted)
Solicito acesso, em formato eletrônico aberto (CSV ou XLSX, se existente), à base de dados já utilizada para elaborar os gráficos de balança comercial semanal do Panorama Macroeconômico da SPE, exemplificados na p. 20 de maio/2021 e p. 138 de setembro/2025. Solicito preferencialmente os valores de exportações e importações anteriores à transformação de 52 semanas, com datas de referência, dias úteis, unidades, metodologia de cálculo, fonte primária e política de revisão, no maior período existente. Se disponíveis, solicito também datas das publicações e vintages já arquivados. Caso os dados subjacentes não estejam preservados ou não possam ser compartilhados, solicito indicação dos arquivos ou fontes públicas utilizados e esclarecimento sobre a granularidade existente. Não solicito microdados sigilosos, novo processamento ou reconstrução de séries.

## Intake contract for eventual file
Keep original bytes in an access-controlled raw directory; hash before parsing, log received date, original source, permission to redistribute, unit, date convention, frequency, file/sheet, coverage, revision status. Do not commit restricted files. If source contains calendar weeks spanning month boundaries, retain original start/end; do not allocate across months pro rata. Prefer month-contained periods using official reporting calendar; allow distinct types: standalone period flow, MTD release, revised monthly close, rolling sum. Require exact dates of availability to promote to live model, never use receipt date as historical publication date. Match sum of periods against same-vintage monthly totals where available, reconcile business days to official calendar, preserve differences and no imputed gaps. Chart-only data remains reference evidence. If SPE file contains only rolling aggregates, request input file and keep frozen model.

## Independent fallback: ADVFN archived month-end tables
Public indexed monthly pages (e.g., https://br.advfn.com/indicadores/balanca-comercial/brasil/2015/01) preserve week-of-month exports, imports, daily averages, and reported business days. Recovered 103 rows in 21 distinct months in 2015–2019. Data files contain only numeric facts and per-row source URLs; no publication timestamp assigned, no automatic promotion. These are secondary historical snapshots, not independently certified official releases and not a continuous panel. Comparison to the latest Comex Stat can show revisions or changes of methodology, not necessarily errors. Some direct page requests were denied (403) or not available; do not bypass site access controls. Direct HTML not archived in this session; numeric rows transcribed from public indexed excerpts. For additional pages, use legitimately obtained saved HTML with the offline parser, or seek permission/source export for bulk access. Check redistribution rights before wider publication. Additional real-time news candidates are stored separately; contemporaneous dates are candidates until reviewed.
