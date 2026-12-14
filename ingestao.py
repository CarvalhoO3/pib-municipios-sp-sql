"""
Ingestão: baixa o PIB dos Municípios e a população do IBGE, confere os dados
e monta o banco SQLite (dados/pib.sqlite).

Camadas:
1. bruto: as respostas da API do IBGE ficam guardadas como JSON em dados/
   (se o arquivo já existe, não baixa de novo; apague dados/ para baixar tudo).
2. banco: tabelas limpas no SQLite (municipio, pib, populacao, total_uf).
3. conferência: cada regra vira uma linha em resultados/validacao.csv. Se uma
   regra falhar, o script para antes de fazer qualquer conta.

Pode rodar sozinho (python -I ingestao.py) ou pelo analise.py.
"""
import json
import sqlite3
import sys
import time
import unicodedata
from pathlib import Path

import pandas as pd
import requests

sys.stdout.reconfigure(encoding="utf-8")

PASTA = Path(__file__).resolve().parent
DADOS = PASTA / "dados"
RESULTADOS = PASTA / "resultados"
BANCO = DADOS / "pib.sqlite"

API = "https://servicodados.ibge.gov.br/api/v3/agregados"
ANOS = list(range(2010, 2024))  # 2023 é o último ano publicado (dez/2025)
LOCAIS = "N6[N3[35]]|N3[35]"    # os 645 municípios de SP e o total do estado

# variável da tabela 5938 -> coluna no banco (valores em mil reais, preços correntes)
VARIAVEIS_PIB = {
    "37": "pib",
    "543": "impostos",
    "498": "va_total",
    "513": "va_agro",
    "517": "va_industria",
    "6575": "va_servicos",     # serviços, exceto administração pública
    "525": "va_adm_publica",   # administração, defesa, educação, saúde públicas e seguridade
}

FONTES = {
    "pib_5938.json": f"{API}/5938/periodos/{'|'.join(map(str, ANOS))}/variaveis/"
                     f"{'|'.join(VARIAVEIS_PIB)}?localidades={LOCAIS}",
    # Censo 2010 (tabela 202) e Censo 2022 (tabela 4709): população residente
    "pop_censo_2010.json": f"{API}/202/periodos/2010/variaveis/93?localidades={LOCAIS}",
    "pop_censo_2022.json": f"{API}/4709/periodos/2022/variaveis/93?localidades={LOCAIS}",
    # composição oficial dos recortes metropolitanos (IBGE, situação em 2025)
    "Composicao_RM_2025.xlsx": "https://geoftp.ibge.gov.br/organizacao_do_territorio/"
                               "estrutura_territorial/municipios_por_regioes_metropolitanas/"
                               "Situacao_2020a2029/Composicao_RM_2025.xlsx",
}
COD_RMC = 5101          # "Região Metropolitana de Campinas" na planilha do IBGE
SEM_VALOR = {"-", "..", "...", "X", ""}  # marcas do IBGE para "não se aplica" ou "sem dado"


def baixar(nome, url, tentativas=4):
    destino = DADOS / nome
    if destino.exists() and destino.stat().st_size > 0:
        print(f"  {nome}: já baixado ({destino.stat().st_size // 1024} KB)")
        return destino
    for n in range(1, tentativas + 1):
        try:
            r = requests.get(url, timeout=180)
            r.raise_for_status()
            destino.write_bytes(r.content)
            print(f"  {nome}: baixado ({len(r.content) // 1024} KB)")
            return destino
        except requests.RequestException as erro:
            print(f"  {nome}: tentativa {n} falhou ({erro})")
            time.sleep(5 * n)
    raise SystemExit(f"Não consegui baixar {nome} de {url}")


def valor(texto):
    return None if texto in SEM_VALOR or texto is None else float(texto)


def ler_series(arquivo):
    """JSON da API v3 -> linhas (variavel, codigo, nome, ano, valor)."""
    linhas = []
    for var in json.loads(arquivo.read_text(encoding="utf-8")):
        for resultado in var["resultados"]:
            for s in resultado["series"]:
                loc = s["localidade"]
                for ano, v in s["serie"].items():
                    linhas.append((var["id"], loc["id"], loc["nivel"]["id"], loc["nome"], int(ano), valor(v)))
    return pd.DataFrame(linhas, columns=["variavel", "cod", "nivel", "nome", "ano", "valor"])


def sem_acento(texto):
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().upper().strip()


def montar_tabelas():
    bruto = ler_series(DADOS / "pib_5938.json")
    bruto["coluna"] = bruto["variavel"].map(VARIAVEIS_PIB)
    # unstack (e não pivot_table) para não cruzar código com nível e manter os vazios
    largo = bruto.set_index(["cod", "nivel", "ano", "coluna"])["valor"].unstack().reset_index()
    largo = largo.reindex(columns=["cod", "nivel", "ano", *VARIAVEIS_PIB.values()])
    pib = largo[largo["nivel"] == "N6"].drop(columns="nivel")
    total_uf = largo[largo["nivel"] == "N3"].drop(columns=["nivel", "cod"])

    # nome do município: a API escreve "Campinas - SP" ou "Campinas (SP)"
    nomes = (bruto[bruto["nivel"] == "N6"].drop_duplicates("cod")[["cod", "nome"]]
             .assign(nome=lambda d: d["nome"].str.replace(r"\s*(-\s*SP|\(SP\))$", "", regex=True)))

    rm = pd.read_excel(DADOS / "Composicao_RM_2025.xlsx", sheet_name=0, dtype={"COD_MUN": str})
    rmc = rm[rm["COD_CATMETROPOL"] == COD_RMC][["COD_MUN", "NOME_MUN", "LEG", "DATA"]]
    municipio = nomes.assign(rmc=nomes["cod"].isin(rmc["COD_MUN"]).astype(int))

    pops = []
    for ano in (2010, 2022):
        p = ler_series(DADOS / f"pop_censo_{ano}.json")
        pops.append(p[["cod", "nivel", "ano", "valor"]].rename(columns={"valor": "populacao"}))
    pop = pd.concat(pops)
    return municipio, pib, total_uf, pop, rmc


def conferir(municipio, pib, total_uf, pop, rmc):
    """Regras de qualidade. Cada uma devolve (regra, resultado, ok)."""
    regras = []

    def regra(nome, detalhe, ok):
        regras.append({"regra": nome, "resultado": detalhe, "ok": bool(ok)})

    por_ano = pib.groupby("ano")["cod"].nunique()
    regra("645 municípios de SP em todos os anos", f"de {por_ano.min()} a {por_ano.max()} por ano",
          (por_ano == 645).all())
    regra("sem linha repetida (município, ano)", f"{pib.duplicated(['cod', 'ano']).sum()} repetidas",
          not pib.duplicated(["cod", "ano"]).any())
    regra("PIB preenchido em todos os municípios e anos", f"{pib['pib'].isna().sum()} vazios",
          pib["pib"].notna().all())
    regra("PIB maior que zero", f"{(pib['pib'] <= 0).sum()} com zero ou negativo", (pib["pib"] > 0).all())

    com_setor = pib.dropna(subset=["va_total"])
    anos_setor = sorted(com_setor["ano"].unique())
    regra("valor adicionado por setor existe até 2021", f"anos com setor: {anos_setor[0]} a {anos_setor[-1]}",
          anos_setor == list(range(2010, 2022)))
    # tolerância de 2 mil reais: o IBGE arredonda cada parcela a mil reais
    dif_pib = (com_setor["va_total"] + com_setor["impostos"] - com_setor["pib"]).abs()
    regra("valor adicionado + impostos = PIB", f"maior diferença: {dif_pib.max():.0f} mil R$", dif_pib.max() <= 2)
    soma_setores = com_setor[["va_agro", "va_industria", "va_servicos", "va_adm_publica"]].sum(axis=1)
    dif_va = (soma_setores - com_setor["va_total"]).abs()
    regra("4 setores somam o valor adicionado total", f"maior diferença: {dif_va.max():.0f} mil R$", dif_va.max() <= 4)

    soma_mun = pib.groupby("ano")["pib"].sum()
    dif_uf = (soma_mun - total_uf.set_index("ano")["pib"]).abs()
    regra("soma dos municípios = PIB do estado (cada ano)", f"maior diferença: {dif_uf.max():.0f} mil R$",
          dif_uf.max() <= 1000)

    regra("20 municípios na RM de Campinas (IBGE 2025)", f"{len(rmc)} na planilha, {municipio['rmc'].sum()} achados na base",
          len(rmc) == 20 and municipio["rmc"].sum() == 20)

    for ano in (2010, 2022):
        p = pop[(pop["ano"] == ano) & (pop["nivel"] == "N6")]
        uf = pop[(pop["ano"] == ano) & (pop["nivel"] == "N3")]["populacao"].iloc[0]
        regra(f"população do Censo {ano} para os 645 municípios",
              f"{p['populacao'].notna().sum()} com valor; soma {p['populacao'].sum():,.0f} x estado {uf:,.0f}"
              .replace(",", "."),
              p["populacao"].notna().sum() == 645 and p["populacao"].sum() == uf)

    # informativo: empates exatos de PIB no mesmo ano (RANK dá a mesma posição aos dois)
    empates = pib[pib.duplicated(["ano", "pib"], keep=False)].merge(municipio, on="cod")
    regra("empates de PIB no mesmo ano (informativo)",
          f"{empates.groupby(['ano', 'pib']).ngroups} empates, {int(empates['rmc'].sum())} na RMC", True)

    tabela = pd.DataFrame(regras)
    RESULTADOS.mkdir(exist_ok=True)
    tabela.to_csv(RESULTADOS / "validacao.csv", index=False, encoding="utf-8-sig")
    print("\nConferência dos dados")
    for r in regras:
        print(f"  [{'ok' if r['ok'] else 'FALHOU'}] {r['regra']}: {r['resultado']}")
    if not tabela["ok"].all():
        raise SystemExit("Alguma regra falhou: confira os dados antes de seguir.")
    return tabela


def carregar_banco(municipio, pib, total_uf, pop):
    BANCO.unlink(missing_ok=True)
    con = sqlite3.connect(BANCO)
    con.executescript("""
        CREATE TABLE municipio (cod TEXT PRIMARY KEY, nome TEXT NOT NULL, rmc INTEGER NOT NULL);
        CREATE TABLE pib (
            cod TEXT NOT NULL REFERENCES municipio(cod), ano INTEGER NOT NULL,
            pib REAL NOT NULL, impostos REAL, va_total REAL, va_agro REAL,
            va_industria REAL, va_servicos REAL, va_adm_publica REAL,
            PRIMARY KEY (cod, ano));
        CREATE TABLE total_uf (ano INTEGER PRIMARY KEY, pib REAL NOT NULL);
        CREATE TABLE populacao (cod TEXT NOT NULL REFERENCES municipio(cod), ano INTEGER NOT NULL,
            populacao INTEGER NOT NULL, PRIMARY KEY (cod, ano));
    """)
    municipio[["cod", "nome", "rmc"]].to_sql("municipio", con, if_exists="append", index=False)
    pib.to_sql("pib", con, if_exists="append", index=False)
    total_uf[["ano", "pib"]].to_sql("total_uf", con, if_exists="append", index=False)
    (pop[pop["nivel"] == "N6"][["cod", "ano", "populacao"]].astype({"populacao": int})
     .to_sql("populacao", con, if_exists="append", index=False))
    con.commit()
    print(f"\nBanco montado: {BANCO.name} ({len(municipio)} municípios, {len(pib)} linhas de PIB)")
    return con


def ingerir():
    DADOS.mkdir(exist_ok=True)
    print("Download (camada bruta em dados/)")
    for nome, url in FONTES.items():
        baixar(nome, url)
    municipio, pib, total_uf, pop, rmc = montar_tabelas()
    conferir(municipio, pib, total_uf, pop, rmc)
    return carregar_banco(municipio, pib, total_uf, pop)


if __name__ == "__main__":
    ingerir().close()
