# GDP of São Paulo state municipalities: where the wealth of the Campinas region is

[Português](README.md) | English

**Business question:** where is the wealth of the Campinas Metropolitan Region (RMC, 20 municipalities) concentrated, and which municipalities grew the most and climbed the São Paulo state GDP ranking?

**Result in 30 seconds:**

- In 2023, **Campinas and Paulínia produced 48.1% of the RMC's GDP**, with 39.3% of its residents.
- Paulínia alone has 20.3% of the region's GDP and 3.5% of its population, and accounted for 24.3% of the RMC's GDP increase since 2010.
- The RMC went from 8.66% to 9.59% of São Paulo state GDP, but there is no evidence that the typical municipality in the region grew faster than the rest of the state (one-sided permutation test, p = 0.408).

**[Open the dashboard](https://carvalhoo3.github.io/pib-municipios-sp-sql/painel.html)** (in Portuguese; ranking by year, municipality search and sector mix)

![Share of each municipality in the RMC's GDP and population](graficos/concentracao_rmc.png)

## SQL highlight

Nine SQLite queries in [`sql/`](sql/) answer the questions, using CTEs and window functions: `RANK`, `DENSE_RANK`, `NTILE`, `LAG`, `SUM() OVER` (running share), a 3-year moving average and `FIRST_VALUE`/`LAST_VALUE` over a named `WINDOW`. The Portuguese README shows three of them with their output.

## Statistics

Did RMC municipalities grow faster than the others? The median annual growth (nominal CAGR, 2010 to 2023) was 9.03% in the 20 RMC municipalities and 8.88% in the other 625. A permutation test with 20,000 random draws gave p = 0.408 (one-sided): a gap this size shows up by chance all the time, so there is no evidence that the typical RMC municipality grew faster. The test does not say where the region's gain came from; the data show that Paulínia alone accounted for 24.3% of the RMC's GDP increase since 2010.

## Data

- IBGE, [Municipal GDP, SIDRA table 5938](https://sidra.ibge.gov.br/tabela/5938), read through the [aggregates API v3](https://servicodados.ibge.gov.br/api/docs/agregados?versao=3); population from the 2010 and 2022 Censuses (tables 202 and 4709).
- License: federal open data, free reuse citing the source ([Decree 8,777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm), art. 2 III, art. 3 IV and art. 4).
- GDP from 2010 to 2023 at current prices (not adjusted for inflation); sector breakdown until 2021, the last year IBGE published it.

## How to run

```
python -m pip install -r requirements.txt
python -I analise.py
```

On the first run the script downloads the IBGE data into `dados/` (about 1.7 MB), checks it with 11 rules, builds the SQLite database and writes `resultados/`, `graficos/`, `painel.html` and the numbers in the Portuguese README.

Main caveats: values are nominal, so the analysis relies on ranking positions and shares of state GDP; GDP per capita is only computed for census years (2010 and 2022) and measures production in the territory, not residents' income.
