-- 02. Crescimento nominal ano a ano da RMC e do resto do estado, com média
-- móvel de 3 anos (o ano e os 2 anteriores) para suavizar os sobe e desce.
--   LAG()                 valor do ano anterior dentro de cada grupo
--   AVG() OVER (ROWS 2 PRECEDING) média móvel de 3 anos
-- Nominal: inclui a inflação. Comparar RMC com o resto do estado no mesmo ano
-- tira esse efeito, porque a inflação é a mesma para os dois.
WITH grupos AS (
    SELECT
        p.ano,
        CASE WHEN m.rmc = 1 THEN 'RMC' ELSE 'Resto do estado' END AS grupo,
        SUM(p.pib) AS pib
    FROM pib p
    JOIN municipio m USING (cod)
    GROUP BY p.ano, grupo
),
crescimento AS (
    SELECT
        ano, grupo, pib,
        100.0 * (pib / LAG(pib) OVER (PARTITION BY grupo ORDER BY ano) - 1) AS cresc
    FROM grupos
)
SELECT
    ano,
    grupo,
    pib,
    ROUND(cresc, 2) AS cresc_nominal_pct,
    -- a média só vale quando há 3 crescimentos (a partir de 2013)
    CASE WHEN COUNT(cresc) OVER (PARTITION BY grupo ORDER BY ano ROWS 2 PRECEDING) = 3
         THEN ROUND(AVG(cresc) OVER (PARTITION BY grupo ORDER BY ano ROWS 2 PRECEDING), 2)
    END             AS media_movel_3a_pct
FROM crescimento
ORDER BY grupo, ano;
