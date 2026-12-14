-- 03. Onde a riqueza da RMC está concentrada (último ano, 2023).
--   SUM() OVER ()                       PIB total da RMC
--   SUM() OVER (ORDER BY ... ROWS ...)  participação acumulada, do maior para o menor
-- A população é a do Censo 2022 (não há estimativa oficial para 2023).
WITH rmc AS (
    SELECT m.cod, m.nome, p.pib, pop.populacao
    FROM pib p
    JOIN municipio m USING (cod)
    JOIN populacao pop ON pop.cod = p.cod AND pop.ano = 2022
    WHERE m.rmc = 1 AND p.ano = (SELECT MAX(ano) FROM pib)
)
SELECT
    ROW_NUMBER() OVER (ORDER BY pib DESC)                                  AS posicao,
    nome,
    pib,
    populacao,
    ROUND(100.0 * pib / SUM(pib) OVER (), 2)                               AS pct_pib_rmc,
    ROUND(100.0 * populacao / SUM(populacao) OVER (), 2)                   AS pct_pop_rmc,
    ROUND(100.0 * SUM(pib) OVER (ORDER BY pib DESC ROWS UNBOUNDED PRECEDING)
          / SUM(pib) OVER (), 2)                                           AS pct_pib_acumulado
FROM rmc
ORDER BY posicao;
