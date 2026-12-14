-- 00. Visão geral por ano: PIB do estado de SP, da Região Metropolitana de
-- Campinas (RMC) e o peso da RMC no estado.
-- Valores em mil reais, a preços correntes (nominais, sem tirar a inflação).
-- A RMC usa a composição atual (20 municípios) em todos os anos.
WITH por_ano AS (
    SELECT
        p.ano,
        SUM(p.pib)                                   AS pib_sp,
        SUM(CASE WHEN m.rmc = 1 THEN p.pib END)      AS pib_rmc,
        SUM(CASE WHEN m.cod = '3509502' THEN p.pib END) AS pib_campinas
    FROM pib p
    JOIN municipio m USING (cod)
    GROUP BY p.ano
)
SELECT
    ano,
    pib_sp,
    pib_rmc,
    pib_campinas,
    ROUND(100.0 * pib_rmc / pib_sp, 2)       AS pct_rmc_no_estado,
    ROUND(100.0 * pib_campinas / pib_rmc, 2) AS pct_campinas_na_rmc
FROM por_ano
ORDER BY ano;
