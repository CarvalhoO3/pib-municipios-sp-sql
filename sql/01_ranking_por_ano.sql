-- 01. Ranking de todos os 645 municípios em cada ano (base do painel).
-- Funções de janela usadas:
--   RANK()       posição no estado; empates dividem a posição e pulam a seguinte
--   DENSE_RANK() posição dentro da RMC (só para os 20 municípios dela)
--   SUM() OVER   total do ano, para a participação de cada município
--   LAG()        PIB do ano anterior, para o crescimento ano a ano
-- O crescimento é NOMINAL (preços correntes): inclui a inflação do período.
WITH base AS (
    SELECT p.cod, m.nome, m.rmc, p.ano, p.pib
    FROM pib p
    JOIN municipio m USING (cod)
)
SELECT
    cod,
    nome,
    rmc,
    ano,
    pib,
    RANK() OVER (PARTITION BY ano ORDER BY pib DESC)                    AS posicao_sp,
    CASE WHEN rmc = 1
         THEN DENSE_RANK() OVER (PARTITION BY ano, rmc ORDER BY pib DESC)
    END                                                                 AS posicao_rmc,
    ROUND(100.0 * pib / SUM(pib) OVER (PARTITION BY ano), 4)            AS pct_do_estado,
    CASE WHEN rmc = 1
         THEN ROUND(100.0 * pib / SUM(pib) OVER (PARTITION BY ano, rmc), 2)
    END                                                                 AS pct_da_rmc,
    ROUND(100.0 * (pib / LAG(pib) OVER (PARTITION BY cod ORDER BY ano) - 1), 2)
                                                                        AS cresc_nominal_pct
FROM base
ORDER BY ano, posicao_sp;
