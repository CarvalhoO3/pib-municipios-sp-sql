# From the IBGE API to a SQLite database: GDP of São Paulo's 645 municipalities and Paulínia's weight in the Campinas region

[Português](README.md) | English

In 2023, Campinas and Paulínia produced 48.1% of the GDP of the 20 municipalities in the Campinas Metropolitan Region (RMC), home to 39.3% of its residents. Paulínia, with 3.5% of the population, accounts for 20.3% of the region's GDP and for 24.3% of its increase since 2010. Over the same period the RMC went from 8.66% to 9.59% of São Paulo state GDP.

The numbers come from a pipeline I built from scratch: it downloads the IBGE table, checks it against 11 rules, loads a SQLite database with keys and answers the questions with 9 SQL queries. The full ranking, with year and region filters, municipality search and sector mix, is in the [dashboard](https://carvalhoo3.github.io/pib-municipios-sp-sql/painel.html) (in Portuguese).

![Share of each municipality in the RMC's GDP and population](graficos/concentracao_rmc.png)

## Ingestion

[`ingestao.py`](ingestao.py) reads the [IBGE aggregates API v3](https://servicodados.ibge.gov.br/api/docs/agregados?versao=3) and stores each response as raw JSON in `dados/` (outside Git), skipping files already downloaded and retrying up to 4 times. Sources: [Municipal GDP, SIDRA table 5938](https://sidra.ibge.gov.br/tabela/5938), 2010 to 2023 at current prices; population from the 2010 and 2022 Censuses (tables 202 and 4709); RMC membership from IBGE's official metropolitan composition spreadsheet.

License: federal open data, free reuse citing the source ([Decree 8,777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm), art. 2 III, art. 3 IV and art. 4). Source: IBGE.

## Checks before loading

Each rule becomes a row in [`resultados/validacao.csv`](resultados/validacao.csv), and the script stops if any fails: 645 municipalities every year, no duplicates, GDP filled and positive, value added plus taxes equal to GDP, sectors summing to value added, municipalities summing to the state total, all 20 RMC municipalities found, and census population matching the state total. The checks caught a bug of mine in the first version: the wide table crossed code with territorial level and created an empty 646th "municipality". The 645 rule stopped the script before any calculation.

## Modeling

Four tables with primary keys: `municipio`, `pib` (municipality, year), `populacao` (census years only, so counts are never mixed with projections) and `total_uf`, kept apart so the municipal sum can be checked against it.

## Queries

Nine SQLite queries in [`sql/`](sql/) use CTEs and window functions: `SUM() OVER` for running shares, `RANK` plus `FIRST_VALUE`/`LAST_VALUE` over a named `WINDOW` for ranking changes, `LAG` with a 3-year moving average, and `NTILE(4)` for per capita quartiles. The Portuguese README shows three of them with their output.

## Did the RMC grow faster than the rest of the state?

The median nominal CAGR (2010 to 2023) was 9.03% in the 20 RMC municipalities and 8.88% in the other 625. A permutation test with 20,000 random draws gave a one-sided p = 0.408: a gap this size shows up often in random groups, so the data do not show that the typical RMC municipality grew faster. A bootstrap with 20,000 resamples of each group gives a 95% interval for the difference in medians of -1.43 to 1.35 percentage points a year, which includes zero.

## Where these numbers mislead

Values are nominal, so the analysis relies on ranking positions and shares of state GDP. The sector breakdown stops in 2021. GDP per capita (census years only) measures production in the territory, not residents' income.

## Run

```
python -m pip install -r requirements.txt
python -I analise.py
```

The script downloads the data into `dados/` on the first run and writes `resultados/`, `graficos/`, `painel.html` and the marked numbers in the Portuguese README.
