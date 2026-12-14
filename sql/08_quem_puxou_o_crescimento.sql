-- 08. Quem puxou o crescimento da RMC de 2010 a 2023: quanto do aumento do
-- PIB da região veio de cada município (em reais nominais).
--   LAG(..., 13) pega o valor 13 anos antes, na mesma linha do município
--   SUM() OVER () soma o aumento da região inteira
WITH rmc AS (
    SELECT m.nome, p.ano, p.pib,
           LAG(p.pib, 13) OVER (PARTITION BY p.cod ORDER BY p.ano) AS pib_2010
    FROM pib p
    JOIN municipio m USING (cod)
    WHERE m.rmc = 1
),
aumento AS (
    SELECT nome, pib_2010, pib AS pib_2023, pib - pib_2010 AS aumento
    FROM rmc
    WHERE ano = 2023
)
SELECT
    nome,
    pib_2010,
    pib_2023,
    aumento,
    ROUND(100.0 * aumento / SUM(aumento) OVER (), 2)         AS pct_do_aumento_rmc,
    ROUND(100.0 * pib_2010 / SUM(pib_2010) OVER (), 2)       AS pct_pib_rmc_2010,
    ROUND(100.0 * pib_2023 / SUM(pib_2023) OVER (), 2)       AS pct_pib_rmc_2023
FROM aumento
ORDER BY aumento DESC;
