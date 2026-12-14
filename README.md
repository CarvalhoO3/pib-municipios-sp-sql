# PIB dos municípios de SP: onde está a riqueza da região de Campinas

Português | [English](README.en.md)

**Pergunta de negócio:** onde a riqueza da Região Metropolitana de Campinas (RMC) está concentrada, e quais municípios mais cresceram e subiram no ranking do estado de São Paulo?

**Resultado em 30 segundos:**

- Em <!--n:ano_fim-->2023<!--/n-->, **Campinas e Paulínia geraram <!--n:top2_pct-->48,1<!--/n-->% do PIB dos 20 municípios da RMC**, com <!--n:top2_pop_pct-->39,3<!--/n-->% dos moradores.
- Paulínia sozinha tem <!--n:paulinia_pct-->20,3<!--/n-->% do PIB da região e <!--n:paulinia_pop_pct-->3,5<!--/n-->% da população; respondeu por <!--n:paulinia_aumento_pct-->24,3<!--/n-->% do aumento do PIB da RMC desde 2010.
- A RMC passou de <!--n:pct_rmc_sp_ini-->8,66<!--/n-->% para <!--n:pct_rmc_sp_fim-->9,59<!--/n-->% do PIB paulista, mas não há evidência de que o município típico da região tenha crescido mais que o resto do estado (teste de permutação unilateral, p = <!--n:p_valor-->0,408<!--/n-->).

**[Ver o painel interativo](https://carvalhoo3.github.io/pib-municipios-sp-sql/painel.html)** (ranking com filtro de ano e região, busca por município e composição por setor)

![Parte de cada município no PIB e na população da RMC](graficos/concentracao_rmc.png)

Projeto de portfólio com foco em **SQL avançado**: as perguntas são respondidas por 9 consultas em SQLite com funções de janela (`RANK`, `DENSE_RANK`, `LAG`, `NTILE`, `SUM() OVER`, média móvel, `FIRST_VALUE`/`LAST_VALUE`), alimentadas por uma ingestão da API do IBGE com 11 regras de conferência.

## O que a análise mostrou

<!-- CONCLUSOES:INICIO -->

1. Concentração: em 2023, Campinas e Paulínia geraram 48,1% do PIB da Região Metropolitana de Campinas (R$ 330,3 bi), com 39,3% dos moradores. Paulínia sozinha tem 20,3% do PIB e 3,5% da população; os 6 maiores municípios somam 74,5%.
2. Peso no estado: os 20 municípios da RMC passaram de 8,66% do PIB paulista em 2010 para 9,59% em 2023 (pico de 9,90% em 2022). O PIB da região cresceu 8,66% ao ano, contra 7,73% no resto do estado (valores nominais).
3. Quem puxou: Paulínia respondeu por 24,3% do aumento do PIB da RMC desde 2010, quase o mesmo que Campinas (24,6%), e sua parte no PIB da região foi de 12,6% para 20,3%. A de Campinas caiu de 34,1% para 27,8%. Depender de poucos setores tem outro lado: em 2023, o PIB nominal de Paulínia caiu 4,9%.
4. Ranking do estado: Paulínia subiu do 12º para o 7º lugar e Indaiatuba do 25º para o 16º. O maior salto da RMC foi de Santo Antônio de Posse (+44 posições, do 213º para o 169º); a maior queda da RMC, de Morungaba (240º para 287º). Campinas manteve o 4º lugar.
5. Riqueza por morador: no Censo 2022, 14 dos 20 municípios da RMC estão no quartil de maior PIB per capita do estado. Paulínia tem o 2º maior do estado (R$ 637.765 por habitante); Campinas fica em 98º (R$ 70.802). O PIB per capita mede o que é produzido no território; a renda de quem mora lá pode ser bem diferente.
6. Setores (2021): a indústria é 35,9% do valor adicionado da RMC, contra 23,1% no estado. Em Paulínia chega a 60,6%; em Campinas, serviços são 72,1%.
7. Teste estatístico: a mediana do crescimento anual (CAGR nominal 2010-2023) foi 9,03% nos municípios da RMC e 8,88% no resto do estado. Num teste de permutação com 20.000 sorteios, o p-valor foi 0,408: não há evidência de que o município típico da RMC tenha crescido mais que o do resto do estado (teste unilateral).

<!-- CONCLUSOES:FIM -->

## SQL em destaque

Três consultas da pasta [`sql/`](sql/), com CTE (`WITH`) e funções de janela (`SUM() OVER`, `RANK`, `FIRST_VALUE`, `LAG`, média móvel). Todas rodam no `analise.py`; as tabelas abaixo são o resultado que ele gera.

### 1. Concentração: participação acumulada com `SUM() OVER`

[`sql/03_concentracao_rmc.sql`](sql/03_concentracao_rmc.sql). A CTE junta PIB e população; a janela ordenada soma a participação do maior para o menor município.

```sql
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
```

Resultado (6 primeiros de 20):

<!-- RESULTADO_03:INICIO -->

| Posição | Município | % do PIB da RMC | % da população | % acumulado |
|---:|---|---:|---:|---:|
| 1 | Campinas | 27,84% | 35,83% | 27,84% |
| 2 | Paulínia | 20,31% | 3,48% | 48,15% |
| 3 | Indaiatuba | 8,56% | 8,05% | 56,71% |
| 4 | Hortolândia | 6,71% | 7,44% | 63,42% |
| 5 | Sumaré | 5,76% | 8,79% | 69,18% |
| 6 | Americana | 5,33% | 7,46% | 74,51% |

<!-- RESULTADO_03:FIM -->

### 2. Quem subiu no ranking: `RANK()`, `FIRST_VALUE`, `LAST_VALUE` e CAGR

[`sql/06_cagr_e_mudanca_de_posicao.sql`](sql/06_cagr_e_mudanca_de_posicao.sql). A posição de cada ano sai de `RANK()`; uma janela nomeada pega a primeira e a última posição de cada município.

```sql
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
    cod, nome, rmc, pib_inicio, pib_fim,
    ROUND(100.0 * (POWER(pib_fim / pib_inicio, 1.0 / anos) - 1), 2) AS cagr_nominal_pct,
    posicao_inicio, posicao_fim,
    posicao_inicio - posicao_fim                                     AS subiu_posicoes,
    ROUND(pct_fim - pct_inicio, 3)                                   AS variacao_participacao_pp
FROM pontas
ORDER BY posicao_fim;
```

Resultado (os 6 municípios da RMC que mais subiram):

<!-- RESULTADO_06:INICIO -->

| Município | Posição 2010 | Posição 2023 | Subiu | CAGR nominal |
|---|---:|---:|---:|---:|
| Santo Antônio de Posse | 213º | 169º | +44 | 13,29% |
| Holambra | 225º | 189º | +36 | 12,70% |
| Artur Nogueira | 182º | 166º | +16 | 10,77% |
| Nova Odessa | 96º | 84º | +12 | 10,14% |
| Indaiatuba | 25º | 16º | +9 | 10,57% |
| Jaguariúna | 47º | 41º | +6 | 10,30% |

<!-- RESULTADO_06:FIM -->

### 3. Crescimento com `LAG` e média móvel de 3 anos

[`sql/02_rmc_x_estado_media_movel.sql`](sql/02_rmc_x_estado_media_movel.sql).

```sql
crescimento AS (
    SELECT ano, grupo, pib,
           100.0 * (pib / LAG(pib) OVER (PARTITION BY grupo ORDER BY ano) - 1) AS cresc
    FROM grupos
)
SELECT ano, grupo, pib,
       ROUND(cresc, 2) AS cresc_nominal_pct,
       CASE WHEN COUNT(cresc) OVER (PARTITION BY grupo ORDER BY ano ROWS 2 PRECEDING) = 3
            THEN ROUND(AVG(cresc) OVER (PARTITION BY grupo ORDER BY ano ROWS 2 PRECEDING), 2)
       END AS media_movel_3a_pct
FROM crescimento
```

Resultado da RMC nos últimos anos:

<!-- RESULTADO_02:INICIO -->

| Ano | Crescimento no ano | Média móvel 3 anos |
|---:|---:|---:|
| 2019 | 7,76% | 5,20% |
| 2020 | 3,01% | 4,72% |
| 2021 | 19,16% | 9,98% |
| 2022 | 16,17% | 12,78% |
| 2023 | 6,56% | 13,97% |

<!-- RESULTADO_02:FIM -->

### Todas as consultas

| Arquivo | O que responde | Funções de janela |
|---|---|---|
| `00_visao_geral.sql` | PIB do estado, da RMC e de Campinas por ano | (agregação condicional) |
| `01_ranking_por_ano.sql` | posição e participação dos 645 municípios em cada ano (base do painel) | `RANK`, `DENSE_RANK`, `SUM() OVER`, `LAG` |
| `02_rmc_x_estado_media_movel.sql` | crescimento ano a ano da RMC e do resto do estado | `LAG`, `AVG() OVER (ROWS 2 PRECEDING)` |
| `03_concentracao_rmc.sql` | parte de cada município no PIB e na população da RMC | `ROW_NUMBER`, `SUM() OVER` acumulado |
| `04_per_capita_quartis.sql` | PIB por morador em 2010 e 2022 e quartil no estado | `RANK`, `NTILE(4)` |
| `05_quartis_resumo.sql` | quantos municípios da RMC caem em cada quartil | `NTILE(4)`, `SUM(SUM()) OVER` |
| `06_cagr_e_mudanca_de_posicao.sql` | crescimento acumulado (CAGR) e posições ganhas | `RANK`, `FIRST_VALUE`, `LAST_VALUE`, `WINDOW` |
| `07_composicao_setorial.sql` | agro, indústria, serviços e administração pública | `SUM() OVER (PARTITION BY)` |
| `08_quem_puxou_o_crescimento.sql` | quanto do aumento do PIB da RMC veio de cada município | `LAG(pib, 13)`, `SUM() OVER` |

## Dados

- **Fonte:** IBGE, [PIB dos Municípios, tabela 5938 do SIDRA](https://sidra.ibge.gov.br/tabela/5938) (PIB, impostos e valor adicionado por setor, a preços correntes), lida pela [API de agregados v3](https://servicodados.ibge.gov.br/api/docs/agregados?versao=3).
- **População:** Censo 2010 ([tabela 202](https://sidra.ibge.gov.br/tabela/202)) e Censo 2022 ([tabela 4709](https://sidra.ibge.gov.br/tabela/4709)).
- **Região Metropolitana de Campinas:** 20 municípios, conforme a [planilha oficial de composição dos recortes metropolitanos do IBGE](https://geoftp.ibge.gov.br/organizacao_do_territorio/estrutura_territorial/municipios_por_regioes_metropolitanas/Situacao_2020a2029/) (`Composicao_RM_2025.xlsx`): Lei Complementar estadual 870/2000, mais Morungaba pela LC 1.234/2014.
- **Licença:** dados abertos federais. O [Decreto 8.777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm) define dados abertos como dados sob licença aberta "limitando-se a creditar a autoria ou a fonte" (art. 2º, III), prevê "permissão irrestrita de reuso" (art. 3º, IV) e diz que os dados do Poder Executivo federal "são de livre utilização" (art. 4º). O próprio IBGE cita o decreto no seu [Plano de Dados Abertos](https://www.ibge.gov.br/np_download/novoportal/documentos_institucionais/Plano_de_Dados_Abertos_IBGE_2020_2022_1arevisao.pdf). A [página da pesquisa](https://www.ibge.gov.br/estatisticas/economicas/contas-nacionais/9088-produto-interno-bruto-dos-municipios.html) não nomeia outra licença. Fonte citada: IBGE.
- **Período:** PIB de 2010 a 2023 (último ano publicado, em dez/2025). Valor adicionado por setor de 2010 a 2021: para 2022 e 2023 o IBGE divulgou só o PIB total, e a [nota técnica 01/2026](https://biblioteca.ibge.gov.br/visualizacao/livros/liv102283.pdf) avisa que a abertura por setor só volta com a nova série das Contas Nacionais.
- **Recorte:** os 645 municípios do estado de São Paulo, com destaque para os 20 da RMC.

A base baixada fica em `dados/` (fora do Git). Ficam no repositório só os resultados agregados.

## Engenharia de dados: como o pipeline funciona

```
API do IBGE ──> dados/*.json (camada bruta, guardada)
            ──> 11 regras de conferência ──> resultados/validacao.csv (para se alguma falhar)
            ──> dados/pib.sqlite (tabelas municipio, pib, populacao, total_uf, com chave primária)
            ──> 9 consultas em sql/ ──> resultados/*.csv
            ──> gráficos, numeros.json, painel.html e os trechos marcados deste README
```

- [`ingestao.py`](ingestao.py): baixa com novas tentativas, não baixa de novo o que já está em `dados/`, transforma o JSON da API em tabelas e confere antes de gravar. Regras (mais uma linha informativa sobre empates): 645 municípios em todos os anos, sem linha repetida, PIB preenchido e positivo, valor adicionado mais impostos igual ao PIB, os 4 setores somando o valor adicionado, a soma dos municípios igual ao PIB do estado, 20 municípios da RMC encontrados e a população dos Censos somando o total do estado.
- A conferência pegou um erro meu na primeira versão: a tabela larga cruzava código com nível territorial e criava um 646º "município" vazio. A regra dos 645 parou o script antes de qualquer conta.
- [`analise.py`](analise.py): roda as consultas, o teste estatístico, os gráficos e gera o painel a partir de [`painel_modelo.html`](painel_modelo.html). Os números do texto deste README entre marcadores também são reescritos pelo script, então README, painel e `resultados/numeros.json` não ficam diferentes.

## Estatística

Os municípios da RMC cresceram mais que os outros? Comparei a mediana do crescimento anual (CAGR nominal de 2010 a 2023) dos 20 da RMC com a dos outros 625: <!--n:mediana_cagr_rmc-->9,03<!--/n-->% contra <!--n:mediana_cagr_resto-->8,88<!--/n-->%. Num **teste de permutação** (sorteei <!--n:repeticoes-->20.000<!--/n--> vezes 20 municípios quaisquer e vi quantas vezes a diferença foi igual ou maior), o p-valor foi <!--n:p_valor-->0,408<!--/n-->. Em palavras simples: uma diferença desse tamanho aparece o tempo todo por acaso, então não há evidência de que o município típico da RMC tenha crescido mais que o resto do estado (teste unilateral, p = <!--n:p_valor-->0,408<!--/n-->). O teste não diz de onde veio o ganho da região; o que os dados mostram é que Paulínia sozinha respondeu por <!--n:paulinia_aumento_pct-->24,3<!--/n-->% do aumento do PIB da RMC desde 2010. Resultado em `resultados/teste_permutacao.csv`.

## Cuidados nas contas

- **Valores nominais.** O PIB está a preços correntes, sem descontar a inflação, e o CAGR também. Por isso a análise se apoia em **posição no ranking** e **participação no PIB do estado**, que comparam municípios no mesmo ano e não dependem de deflator.
- **Composição fixa da RMC.** Os 20 municípios atuais valem para todos os anos, inclusive Morungaba antes de entrar em 2014, para a série ser comparável.
- **PIB por morador só em ano de Censo.** A tabela de estimativas de população do IBGE (6579) não tem 2022 nem 2023, e as estimativas dos outros anos são projeções. Para não misturar contagem com projeção, o PIB por morador usa só 2010 e 2022, anos de Censo. Na concentração de 2023, a população é a do Censo 2022.
- **PIB por morador e renda são medidas diferentes.** O PIB por morador mede o que é produzido no território. Paulínia tem pouca gente e muita indústria, por isso aparece no topo; quem trabalha lá pode morar em outro município.
- **Empates.** `RANK()` dá a mesma posição a valores iguais e pula a seguinte. Houve 3 empates exatos de PIB (em mil reais) entre municípios pequenos, em 2014 e 2015, nenhum na RMC; a conferência registra isso em `resultados/validacao.csv`.

## O que eu faria com isso (recomendação de negócio)

1. **Para vender a empresas ou escolher onde abrir operação na região, olhar além de Campinas.** Paulínia, Jaguariúna e Vinhedo estão entre os maiores PIBs por morador do estado, e <!--n:quartil1_rmc-->14<!--/n--> dos 20 municípios da RMC estão no quartil mais rico. A lista de cidades-alvo deveria ter esses municípios ao lado de Campinas.
2. **Acompanhar a composição da economia, e não só o total.** Com <!--n:industria_paulinia-->60,6<!--/n-->% do valor adicionado na indústria, Paulínia oscila junto com ela (o PIB nominal variou <!--n:paulinia_cresc_2023-->-4,9<!--/n-->% em 2023). Um painel regional deveria mostrar o total da RMC com e sem Paulínia.
3. **Comparar municípios por posição e participação no estado.** Esses números não dependem da inflação e mostram quem ganhou espaço de verdade, como Indaiatuba (do <!--n:grande_ini-->25<!--/n-->º para o <!--n:grande_fim-->16<!--/n-->º lugar).

## Como rodar

Precisa de Python 3.10 ou mais novo:

```
python -m pip install -r requirements.txt
python -I analise.py
```

O script baixa os dados do IBGE para `dados/` na primeira vez (cerca de 1,7 MB), confere, monta o banco e gera `resultados/`, `graficos/`, `painel.html` e os números deste README. Para baixar tudo de novo, apague a pasta `dados/`. O `-I` faz o Python ignorar pacotes instalados só para o seu usuário; se aparecer "No module named pandas", use um ambiente virtual.

Para só montar e conferir o banco: `python -I ingestao.py`.

## Ferramentas

SQL (SQLite, funções de janela), Python (pandas, numpy, requests, matplotlib), API do IBGE, HTML/CSS/JavaScript (painel sem biblioteca de gráficos).
