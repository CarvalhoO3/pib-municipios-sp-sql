-- 06. Crescimento acumulado de 2010 ao último ano (2023) e mudança de posição
-- no ranking do estado, para os 645 municípios.
--   CAGR nominal = (PIB final / PIB inicial) ^ (1 / anos) - 1   (taxa média ao ano)
--   FIRST_VALUE / LAST_VALUE com janela inteira pegam o PIB do primeiro e do último ano
--   RANK() dá a posição em cada ano; a diferença mostra quem subiu
-- Como o CAGR é nominal, a coluna "variacao_participacao_pp" ajuda: ela compara
-- com o próprio estado e não depende da inflação.
WITH posicoes AS (
    SELECT
        p.cod, m.nome, m.rmc, p.ano, p.pib,
        RANK() OVER (PARTITION BY p.ano ORDER BY p.pib DESC)    AS posicao,
        100.0 * p.pib / SUM(p.pib) OVER (PARTITION BY p.ano)   AS pct_estado
    FROM pib p
    JOIN municipio m USING (cod)
),
pontas AS (
    SELECT DISTINCT
        cod, nome, rmc,
        FIRST_VALUE(pib)        OVER janela AS pib_inicio,
        LAST_VALUE(pib)         OVER janela AS pib_fim,
        FIRST_VALUE(posicao)    OVER janela AS posicao_inicio,
        LAST_VALUE(posicao)     OVER janela AS posicao_fim,
        FIRST_VALUE(pct_estado) OVER janela AS pct_inicio,
        LAST_VALUE(pct_estado)  OVER janela AS pct_fim,
        MAX(ano) OVER janela - MIN(ano) OVER janela AS anos
    FROM posicoes
    WINDOW janela AS (PARTITION BY cod ORDER BY ano
                      ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING)
)
SELECT
    cod,
    nome,
    rmc,
    pib_inicio,
    pib_fim,
    ROUND(100.0 * (POWER(pib_fim / pib_inicio, 1.0 / anos) - 1), 2) AS cagr_nominal_pct,
    posicao_inicio,
    posicao_fim,
    posicao_inicio - posicao_fim                                     AS subiu_posicoes,
    ROUND(pct_fim - pct_inicio, 3)                                   AS variacao_participacao_pp
FROM pontas
ORDER BY posicao_fim;
