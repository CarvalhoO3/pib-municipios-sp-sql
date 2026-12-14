-- 05. Quantos municípios da RMC caem em cada quartil de PIB per capita do
-- estado (Censo 2022). Mesmo NTILE(4) da consulta 04, agregado.
WITH pc AS (
    SELECT
        m.rmc,
        NTILE(4) OVER (ORDER BY p.pib * 1000.0 / pop.populacao DESC) AS quartil
    FROM pib p
    JOIN municipio m USING (cod)
    JOIN populacao pop ON pop.cod = p.cod AND pop.ano = p.ano
    WHERE p.ano = 2022
)
SELECT
    quartil,
    COUNT(*)                                        AS municipios_sp,
    SUM(rmc)                                        AS municipios_rmc,
    ROUND(100.0 * SUM(rmc) / SUM(SUM(rmc)) OVER (), 1) AS pct_da_rmc
FROM pc
GROUP BY quartil
ORDER BY quartil;
