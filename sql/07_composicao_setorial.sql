-- 07. Composição do valor adicionado (agro, indústria, serviços e
-- administração pública) em 2010 e 2021, último ano com abertura por setor.
-- Cada município, mais duas linhas de total: RMC e estado de SP.
--   SUM() OVER (PARTITION BY ...) soma os 4 setores de cada linha para a parte de cada um
WITH linhas AS (
    SELECT m.cod, m.nome, m.rmc, p.ano,
           p.va_agro, p.va_industria, p.va_servicos, p.va_adm_publica
    FROM pib p
    JOIN municipio m USING (cod)
    WHERE p.ano IN (2010, 2021)
    UNION ALL
    SELECT 'RMC', 'Região Metropolitana de Campinas', 1, p.ano,
           SUM(p.va_agro), SUM(p.va_industria), SUM(p.va_servicos), SUM(p.va_adm_publica)
    FROM pib p JOIN municipio m USING (cod)
    WHERE p.ano IN (2010, 2021) AND m.rmc = 1
    GROUP BY p.ano
    UNION ALL
    SELECT 'SP', 'Estado de São Paulo', 0, p.ano,
           SUM(p.va_agro), SUM(p.va_industria), SUM(p.va_servicos), SUM(p.va_adm_publica)
    FROM pib p
    WHERE p.ano IN (2010, 2021)
    GROUP BY p.ano
),
longo AS (
    SELECT cod, nome, rmc, ano, 'Agropecuária' AS setor, va_agro AS va FROM linhas
    UNION ALL SELECT cod, nome, rmc, ano, 'Indústria', va_industria FROM linhas
    UNION ALL SELECT cod, nome, rmc, ano, 'Serviços', va_servicos FROM linhas
    UNION ALL SELECT cod, nome, rmc, ano, 'Administração pública', va_adm_publica FROM linhas
)
SELECT
    cod, nome, rmc, ano, setor, va,
    ROUND(100.0 * va / SUM(va) OVER (PARTITION BY cod, ano), 2) AS pct_do_va
FROM longo
ORDER BY cod, ano, setor;
