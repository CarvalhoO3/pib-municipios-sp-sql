# Da API do IBGE a um banco SQLite: o PIB dos 645 municípios paulistas e o peso de Paulínia na região de Campinas

Português | [English](README.en.md)

A pergunta que eu quis responder: o PIB da região de Campinas cresce espalhado pelos 20 municípios ou depende de poucos? Depende de poucos.

Em <!--n:ano_fim-->2023<!--/n-->, Campinas e Paulínia geraram <!--n:top2_pct-->48,1<!--/n-->% do PIB dos 20 municípios da Região Metropolitana de Campinas (RMC), onde moram <!--n:top2_pop_pct-->39,3<!--/n-->% dos habitantes. Paulínia, com <!--n:paulinia_pop_pct-->3,5<!--/n-->% da população, responde sozinha por <!--n:paulinia_pct-->20,3<!--/n-->% do PIB da região e por <!--n:paulinia_aumento_pct-->24,3<!--/n-->% de tudo que ele aumentou desde 2010. No mesmo período a RMC foi de <!--n:pct_rmc_sp_ini-->8,66<!--/n-->% para <!--n:pct_rmc_sp_fim-->9,59<!--/n-->% do PIB paulista.

Quando a comparação é feita município a município, a região deixa de se destacar. A mediana do crescimento anual nos 20 municípios da RMC ficou <!--n:dif_cagr-->0,15<!--/n--> ponto acima da do resto do estado, com intervalo de 95% de <!--n:ic95_inf-->-1,43<!--/n--> a <!--n:ic95_sup-->1,35<!--/n--> ponto e p = <!--n:p_valor-->0,408<!--/n--> num teste de permutação unilateral. Campinas respondeu por <!--n:campinas_aumento_pct-->24,6<!--/n-->% do aumento desde 2010, quase o mesmo que Paulínia.

Os números saem de um pipeline que eu montei do zero: baixa a tabela do IBGE, confere com 11 regras, grava num banco SQLite com chaves e responde as perguntas com 9 consultas em SQL. O ranking de todos os municípios, com filtro por ano e região, busca por nome e composição por setor, está no [painel](https://carvalhoo3.github.io/pib-municipios-sp-sql/painel.html).

![Parte de cada município no PIB e na população da RMC](graficos/concentracao_rmc.png)

## Ingestão

O [`ingestao.py`](ingestao.py) lê a [API de agregados v3 do IBGE](https://servicodados.ibge.gov.br/api/docs/agregados?versao=3) e guarda cada resposta como JSON em `dados/`, que fica fora do Git. Se o arquivo já existe, ele não baixa de novo; se a API falha, tenta até 4 vezes. Assim, uma segunda rodada trabalha sobre a mesma camada bruta e o resultado não muda porque a API mudou no meio do caminho.

Fontes, todas do IBGE:

- PIB, impostos e valor adicionado por setor, a preços correntes: [PIB dos Municípios, tabela 5938 do SIDRA](https://sidra.ibge.gov.br/tabela/5938), de 2010 a 2023 (o último ano publicado, em dez/2025).
- População: Censo 2010 ([tabela 202](https://sidra.ibge.gov.br/tabela/202)) e Censo 2022 ([tabela 4709](https://sidra.ibge.gov.br/tabela/4709)).
- Quem faz parte da RMC: a [planilha oficial de composição dos recortes metropolitanos](https://geoftp.ibge.gov.br/organizacao_do_territorio/estrutura_territorial/municipios_por_regioes_metropolitanas/Situacao_2020a2029/) (`Composicao_RM_2025.xlsx`), que lista 20 municípios: os da Lei Complementar estadual 870/2000 e Morungaba, que entrou pela LC 1.234/2014.

Licença: dados abertos federais. O [Decreto 8.777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm) define dados abertos como dados sob licença aberta "limitando-se a creditar a autoria ou a fonte" (art. 2º, III), prevê "permissão irrestrita de reuso" (art. 3º, IV) e diz que os dados do Poder Executivo federal "são de livre utilização" (art. 4º). O IBGE cita o decreto no seu [Plano de Dados Abertos](https://www.ibge.gov.br/np_download/novoportal/documentos_institucionais/Plano_de_Dados_Abertos_IBGE_2020_2022_1arevisao.pdf), e a [página da pesquisa](https://www.ibge.gov.br/estatisticas/economicas/contas-nacionais/9088-produto-interno-bruto-dos-municipios.html) não nomeia outra licença. Fonte citada: IBGE. No repositório ficam só os resultados agregados.

## Conferências antes de gravar

Cada regra vira uma linha em [`resultados/validacao.csv`](resultados/validacao.csv), e se uma falhar o script para antes de fazer qualquer conta. Na última rodada todas passaram:

| Regra | Resultado |
|---|---|
| 645 municípios de SP em todos os anos | de 645 a 645 por ano |
| sem linha repetida (município, ano) | 0 repetidas |
| PIB preenchido / maior que zero | 0 vazios, 0 com zero ou negativo |
| valor adicionado por setor existe até 2021 | anos com setor: 2010 a 2021 |
| valor adicionado + impostos = PIB | maior diferença: 1 mil R$ |
| 4 setores somam o valor adicionado total | maior diferença: 2 mil R$ |
| soma dos municípios = PIB do estado, ano a ano | maior diferença: 22 mil R$ |
| 20 municípios da RMC achados na base | 20 na planilha, 20 achados |
| população dos Censos 2010 e 2022 soma o total do estado | 41.262.199 e 44.411.238, iguais ao estado |
| empates de PIB no mesmo ano (só informativo) | 3 empates, 0 na RMC |

Diferenças de 1 a 22 mil reais cabem no arredondamento, já que o IBGE publica cada valor em mil reais.

A conferência pegou um erro meu na primeira versão: a tabela larga cruzava código com nível territorial e criava um 646º "município" vazio. A regra dos 645 parou o script antes de qualquer conta.

## Modelagem

O banco `dados/pib.sqlite` tem quatro tabelas:

```sql
CREATE TABLE municipio (cod TEXT PRIMARY KEY, nome TEXT NOT NULL, rmc INTEGER NOT NULL);
CREATE TABLE pib (
    cod TEXT NOT NULL REFERENCES municipio(cod), ano INTEGER NOT NULL,
    pib REAL NOT NULL, impostos REAL, va_total REAL, va_agro REAL,
    va_industria REAL, va_servicos REAL, va_adm_publica REAL,
    PRIMARY KEY (cod, ano));
CREATE TABLE total_uf (ano INTEGER PRIMARY KEY, pib REAL NOT NULL);
CREATE TABLE populacao (cod TEXT NOT NULL REFERENCES municipio(cod), ano INTEGER NOT NULL,
    populacao INTEGER NOT NULL, PRIMARY KEY (cod, ano));
```

Separei o total do estado (`total_uf`) dos municípios para poder conferir uma soma contra a outra. A marca da RMC é uma coluna em `municipio` com a composição de hoje, aplicada a todos os anos, para a série ficar comparável (Morungaba conta como RMC também antes de 2014). A população só existe nos dois anos de Censo, e foi de propósito: a tabela de estimativas do IBGE (6579) não tem 2022 nem 2023, e nos outros anos traz projeções. Não quis misturar contagem com projeção.

## As consultas

São 9 arquivos em [`sql/`](sql/), todos executados pelo [`analise.py`](analise.py). As tabelas de resultado abaixo são reescritas pelo script a cada rodada.

### Quanto cada município pesa na região

[`sql/03_concentracao_rmc.sql`](sql/03_concentracao_rmc.sql). A CTE junta PIB de 2023 e população de 2022; `SUM() OVER ()` dá o total da região sem `GROUP BY`, e a mesma soma com `ORDER BY` vira a participação acumulada.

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

Os 6 primeiros de 20:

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

### Quem subiu no ranking do estado

[`sql/06_cagr_e_mudanca_de_posicao.sql`](sql/06_cagr_e_mudanca_de_posicao.sql). Duas CTEs: a primeira calcula a posição de cada município em cada ano com `RANK()`; a segunda usa uma janela nomeada para pegar a primeira e a última posição. Sem o `ROWS BETWEEN ... UNBOUNDED FOLLOWING`, o `LAST_VALUE` devolveria a linha atual, porque a moldura padrão para na linha corrente.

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

Os 6 municípios da RMC que mais subiram:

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

### Crescimento ano a ano e média móvel

[`sql/02_rmc_x_estado_media_movel.sql`](sql/02_rmc_x_estado_media_movel.sql). `LAG` traz o PIB do ano anterior dentro de cada grupo e `AVG() OVER (ROWS 2 PRECEDING)` faz a média de 3 anos. O `CASE` com `COUNT` impede que 2011 e 2012 mostrem uma "média" de um ou dois valores.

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

A RMC nos últimos anos:

<!-- RESULTADO_02:INICIO -->

| Ano | Crescimento no ano | Média móvel 3 anos |
|---:|---:|---:|
| 2019 | 7,76% | 5,20% |
| 2020 | 3,01% | 4,72% |
| 2021 | 19,16% | 9,98% |
| 2022 | 16,17% | 12,78% |
| 2023 | 6,56% | 13,97% |

<!-- RESULTADO_02:FIM -->

As outras seis consultas: `00_visao_geral` (PIB do estado, da RMC e de Campinas por ano), `01_ranking_por_ano` (posição dos 645 em cada ano, com `RANK`, `DENSE_RANK` e `LAG`; é a base do painel), `04_per_capita_quartis` e `05_quartis_resumo` (PIB por morador nos anos de Censo e quartil no estado com `NTILE(4)`), `07_composicao_setorial` (agro, indústria, serviços e administração pública) e `08_quem_puxou_o_crescimento` (quanto do aumento da RMC veio de cada município, com `LAG(pib, 13)`).

## O que as consultas responderam

O bloco abaixo é escrito pelo `analise.py` a partir de `resultados/numeros.json`.

<!-- CONCLUSOES:INICIO -->

1. Em 2023, Campinas e Paulínia geraram 48,1% do PIB da Região Metropolitana de Campinas (R$ 330,3 bi), com 39,3% dos moradores. Paulínia sozinha tem 20,3% do PIB e 3,5% da população; os 6 maiores municípios somam 74,5%.
2. Os 20 municípios da RMC passaram de 8,66% do PIB paulista em 2010 para 9,59% em 2023 (pico de 9,90% em 2022). O PIB da região cresceu 8,66% ao ano, contra 7,73% no resto do estado (valores nominais).
3. Paulínia respondeu por 24,3% do aumento do PIB da RMC desde 2010, quase o mesmo que Campinas (24,6%), e sua parte no PIB da região foi de 12,6% para 20,3%. A de Campinas caiu de 34,1% para 27,8%. Em 2023, o PIB nominal de Paulínia caiu 4,9%.
4. No ranking do estado, Paulínia subiu do 12º para o 7º lugar e Indaiatuba do 25º para o 16º. O maior salto da RMC foi de Santo Antônio de Posse (+44 posições, do 213º para o 169º); a maior queda da RMC, de Morungaba (240º para 287º). Campinas manteve o 4º lugar.
5. No Censo 2022, 14 dos 20 municípios da RMC estão no quartil de maior PIB per capita do estado. Paulínia tem o 2º maior do estado (R$ 637.765 por habitante); Campinas fica em 98º (R$ 70.802). O PIB per capita mede o que é produzido no território; a renda de quem mora lá pode ser bem diferente.
6. Em 2021, a indústria era 35,9% do valor adicionado da RMC, contra 23,1% no estado. Em Paulínia chegava a 60,6%; em Campinas, serviços eram 72,1%.
7. A mediana do crescimento anual (CAGR nominal 2010-2023) foi 9,03% nos municípios da RMC e 8,88% no resto do estado. Num teste de permutação com 20.000 sorteios, o p-valor foi 0,408 (intervalo de 95% da diferença, por bootstrap: -1,43 a 1,35 ponto percentual): não há evidência de que o município típico da RMC tenha crescido mais que o do resto do estado (teste unilateral).

<!-- CONCLUSOES:FIM -->

## A RMC cresceu mais que o resto do estado?

O PIB somado da região cresceu <!--n:cagr_rmc-->8,66<!--/n-->% ao ano, contra <!--n:cagr_resto-->7,73<!--/n-->% no resto do estado. Só que boa parte disso vem de Paulínia, então eu quis saber se o município típico da RMC também cresceu mais. Comparei a mediana do CAGR nominal de 2010 a 2023 dos 20 municípios da RMC (<!--n:mediana_cagr_rmc-->9,03<!--/n-->%) com a dos outros 625 (<!--n:mediana_cagr_resto-->8,88<!--/n-->%), uma diferença de <!--n:dif_cagr-->0,15<!--/n--> ponto.

Para ver se essa diferença sai do acaso, escolhi um teste de permutação em vez de um teste t, porque um dos grupos tem só 20 municípios e eu não queria supor que o crescimento segue uma distribuição normal. Sorteei <!--n:repeticoes-->20.000<!--/n--> vezes 20 municípios quaisquer entre os 645, chamei esse grupo de "RMC" e contei em quantos sorteios a diferença das medianas ficou igual ou maior que a real. O p-valor unilateral foi <!--n:p_valor-->0,408<!--/n-->. Uma diferença desse tamanho aparece com frequência em grupos sorteados, então os dados não mostram que o município típico da RMC cresceu mais. Para ter a ordem de grandeza, reamostrei cada grupo <!--n:repeticoes-->20.000<!--/n--> vezes (bootstrap): o intervalo de 95% da diferença das medianas vai de <!--n:ic95_inf-->-1,43<!--/n--> a <!--n:ic95_sup-->1,35<!--/n--> ponto percentual ao ano e inclui o zero. A mediana também evita que um caso como Paulínia, com CAGR de <!--n:paulinia_cagr-->12,72<!--/n-->%, decida a comparação sozinho. O resultado está em [`resultados/teste_permutacao.csv`](resultados/teste_permutacao.csv).

## Onde estes números enganam

- O PIB está a preços correntes e o CAGR também, sem descontar a inflação. Por isso eu me apoiei em posição no ranking e participação no PIB do estado, que comparam municípios no mesmo ano.
- A abertura por setor vai só até 2021. Para 2022 e 2023 o IBGE divulgou o PIB total, e a [nota técnica 01/2026](https://biblioteca.ibge.gov.br/visualizacao/livros/liv102283.pdf) avisa que os setores só voltam com a nova série das Contas Nacionais. A indústria era <!--n:industria_paulinia-->60,6<!--/n-->% do valor adicionado de Paulínia em 2021, e a queda de <!--n:paulinia_cresc_2023-->-4,9<!--/n-->% no PIB nominal dela em 2023 não dá para abrir por setor.
- PIB por morador mede o que é produzido no território. Paulínia tem pouca gente e muita indústria, e quem trabalha lá pode morar em outro município. Ter o <!--n:paulinia_pc_pos-->2<!--/n-->º maior PIB per capita do estado diz pouco sobre a renda de quem mora na cidade.
- Na concentração de 2023 a população é a do Censo 2022, a contagem mais próxima.
- `RANK()` dá a mesma posição a valores iguais e pula a seguinte. A conferência achou 3 empates exatos de PIB entre municípios pequenos, nenhum na RMC.

## Próxima versão do pipeline

- Crescimento real. Hoje a tabela 5938 entra só a preços correntes. Eu passaria o PIB por um deflator (o implícito do PIB estadual, das Contas Regionais) e rodaria o teste de permutação de novo para ver se a conclusão sobre o município típico se mantém.
- Transformar as 11 regras de conferência em testes automáticos que rodem a cada mudança no código. Hoje elas só valem quando alguém roda o `analise.py`.
- Quando o IBGE publicar 2024 e a nova série com setores, basta apagar `dados/` e rodar de novo. Quero conferir se a queda de Paulínia em 2023 continua e de qual setor ela veio.

## Rodar

```
python -m pip install -r requirements.txt
python -I analise.py
```

Na primeira vez o script baixa os dados para `dados/`; para baixar de novo, apague a pasta. Ele gera `resultados/`, `graficos/`, `painel.html` (a partir de `painel_modelo.html`) e reescreve as tabelas, as conclusões e os números marcados deste README, para o texto não ficar diferente de `resultados/numeros.json`. Para só montar e conferir o banco: `python -I ingestao.py`.

Feito com SQLite, Python (pandas, numpy, requests, matplotlib) e HTML/CSS/JavaScript sem biblioteca de gráficos. O código está sob a [licença MIT](LICENSE); os dados são do IBGE, com a licença descrita em "Ingestão".
