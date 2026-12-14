-- 04. PIB per capita nos dois anos de Censo (2010 e 2022), quando a população
-- é contada e não estimada, para os 645 municípios.
--   RANK()   posição no estado em cada ano
--   NTILE(4) quartil do estado (1 = os 25% de maior PIB per capita)
-- PIB em mil reais, então per capita em reais = pib * 1000 / população.
WITH pc AS (
    SELECT
        m.cod, m.nome, m.rmc, p.ano,
        p.pib * 1000.0 / pop.populacao AS pib_per_capita,
        pop.populacao
    FROM pib p
    JOIN municipio m USING (cod)
    JOIN populacao pop ON pop.cod = p.cod AND pop.ano = p.ano
    WHERE p.ano IN (2010, 2022)
)
SELECT
    cod,
    nome,
    rmc,
    ano,
    populacao,
    ROUND(pib_per_capita, 0)                                           AS pib_per_capita,
    RANK()   OVER (PARTITION BY ano ORDER BY pib_per_capita DESC)      AS posicao_sp,
    NTILE(4) OVER (PARTITION BY ano ORDER BY pib_per_capita DESC)      AS quartil_sp
FROM pc
ORDER BY ano, posicao_sp;
