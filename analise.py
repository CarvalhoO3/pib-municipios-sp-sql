"""
PIB dos municípios de SP: onde a riqueza da Região Metropolitana de Campinas
está concentrada e quem mais cresceu e subiu no ranking do estado.

O que faz:
1. ingestao.py baixa os dados do IBGE (API SIDRA), confere 11 regras de
   qualidade e monta o banco SQLite dados/pib.sqlite.
2. Roda as consultas da pasta sql/ (funções de janela) e salva cada resultado
   em resultados/.
3. Faz um teste estatístico (permutação) e os gráficos em graficos/.
4. Escreve resultados/numeros.json, resultados/conclusoes.md, painel.html,
   atualiza os trechos marcados do README.md e gera linkedin-imagem.png.

Como rodar:  python -I analise.py
"""
import html
import json
import re
import sys
from pathlib import Path
from string import Template

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# com "python -I" a pasta do script não entra no caminho de importação; o ingestao.py mora aqui
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ingestao import RESULTADOS, ingerir  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")

PASTA = Path(__file__).resolve().parent
SQL = PASTA / "sql"
GRAFICOS = PASTA / "graficos"

# identidade deste projeto (a mesma do painel_modelo.html)
PAPEL = "#EEF2F1"
TINTA = "#0B2733"
GRAFITE = "#43575E"
COBALTO = "#0D6B78"  # petróleo: municípios da RMC
MARCA_TEXTO = "#E0663A"  # coral: Campinas e Paulínia
CINZA = "#7E8D93"
CINZA_CLARO = "#BFCBC8"
# setores: ordem fixa, paleta conferida com o validador da skill dataviz
SETORES = ["Agropecuária", "Indústria", "Serviços", "Administração pública"]
CORES_SETOR = ["#437A32", "#0D6B78", "#A85E22", "#7A5AA6"]

plt.rcParams.update({
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#b0b8c1",
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.titlepad": 12,
    "text.color": TINTA,
    "axes.labelcolor": GRAFITE,
    "xtick.color": GRAFITE,
    "ytick.color": GRAFITE,
})


# ---------- formatação no padrão brasileiro ----------

def br(valor, casas=1):
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def bilhoes(mil_reais, casas=1):
    """PIB vem em mil reais; 1 bilhão = 1.000.000 mil reais."""
    return "R$ " + br(mil_reais / 1e6, casas) + " bi"


def reais(valor):
    return "R$ " + br(valor, 0)


def sinal(valor):
    return ("+" if valor > 0 else "") + str(int(valor))


# ---------- 1. consultas ----------

def rodar_consultas(con):
    RESULTADOS.mkdir(exist_ok=True)
    r = {}
    for arquivo in sorted(SQL.glob("*.sql")):
        df = pd.read_sql_query(arquivo.read_text(encoding="utf-8"), con)
        df.to_csv(RESULTADOS / f"{arquivo.stem}.csv", index=False, encoding="utf-8-sig")
        r[arquivo.stem] = df
        print(f"  {arquivo.name}: {len(df)} linhas")
    return r


# ---------- 2. estatística ----------

def teste_permutacao(cagr, rmc, repeticoes=20_000, semente=42):
    """Os municípios da RMC cresceram mais que os outros do estado?
    Diferença de medianas do CAGR nominal (RMC menos resto). O teste embaralha
    o rótulo "RMC" entre os 645 municípios e conta quantas vezes um grupo
    sorteado de 20 dá diferença igual ou maior que a real (teste unilateral)."""
    gerador = np.random.default_rng(semente)
    valores = cagr.to_numpy()
    marca = rmc.to_numpy().astype(bool)
    real = np.median(valores[marca]) - np.median(valores[~marca])
    n = marca.sum()
    iguais_ou_maiores = 0
    for _ in range(repeticoes):
        sorteio = np.zeros(len(valores), dtype=bool)
        sorteio[gerador.choice(len(valores), n, replace=False)] = True
        dif = np.median(valores[sorteio]) - np.median(valores[~sorteio])
        iguais_ou_maiores += dif >= real
    p = (iguais_ou_maiores + 1) / (repeticoes + 1)
    # Intervalo de 95% da diferença de medianas: bootstrap, reamostrando cada grupo separadamente.
    rmc_v, resto_v = valores[marca], valores[~marca]
    boot = np.array([
        np.median(gerador.choice(rmc_v, len(rmc_v))) - np.median(gerador.choice(resto_v, len(resto_v)))
        for _ in range(repeticoes)
    ])
    ic_inf, ic_sup = np.percentile(boot, [2.5, 97.5])
    resultado = pd.DataFrame([{
        "mediana_cagr_rmc": round(float(np.median(valores[marca])), 2),
        "mediana_cagr_resto": round(float(np.median(valores[~marca])), 2),
        "diferenca_pp": round(float(real), 2),
        "repeticoes": repeticoes,
        "p_valor": round(float(p), 4),
        "ic95_inf_pp": round(float(ic_inf), 2),
        "ic95_sup_pp": round(float(ic_sup), 2),
    }])
    resultado.to_csv(RESULTADOS / "teste_permutacao.csv", index=False, encoding="utf-8-sig")
    print("\nTeste de permutação (CAGR nominal, RMC x resto do estado)")
    print(resultado.to_string(index=False))
    return resultado.iloc[0]


# ---------- 3. gráficos ----------

def salvar(fig, nome):
    fig.tight_layout()
    fig.savefig(GRAFICOS / nome, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def grafico_concentracao(conc):
    """PIB da RMC por município, com a parte da população ao lado."""
    df = conc.iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 7.4))
    y = np.arange(len(df))
    cores = [MARCA_TEXTO if p <= 2 else COBALTO for p in df["posicao"]]
    ax.barh(y + 0.19, df["pct_pib_rmc"], height=0.38, color=cores, label="parte do PIB da RMC (2023)")
    ax.barh(y - 0.19, df["pct_pop_rmc"], height=0.38, color=CINZA_CLARO, label="parte da população (Censo 2022)")
    for yi, (pib, pop) in enumerate(zip(df["pct_pib_rmc"], df["pct_pop_rmc"])):
        ax.text(pib + 0.4, yi + 0.19, f"{br(pib)}%", va="center", fontsize=8.5, fontweight="bold")
        ax.text(pop + 0.4, yi - 0.19, f"{br(pop)}%", va="center", fontsize=8, color=GRAFITE)
    ax.set_yticks(y)
    ax.set_yticklabels(df["nome"])
    ax.set_xlim(0, max(df["pct_pib_rmc"].max(), df["pct_pop_rmc"].max()) * 1.15)
    ax.xaxis.set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.legend(loc="lower right", frameon=False, fontsize=9.5)
    top2 = conc.iloc[1]["pct_pib_acumulado"]
    ax.set_title(f"Campinas e Paulínia geram {br(top2)}% do PIB da Região Metropolitana de Campinas\n"
                 "Parte de cada município no PIB e na população da RMC")
    salvar(fig, "concentracao_rmc.png")


def grafico_participacao(geral):
    fig, ax = plt.subplots(figsize=(10, 3.8))
    ax.plot(geral["ano"], geral["pct_rmc_no_estado"], color=COBALTO, linewidth=2, marker="o", markersize=5)
    for ano, v in zip(geral["ano"], geral["pct_rmc_no_estado"]):
        if ano in (geral["ano"].min(), geral["ano"].max()) or v == geral["pct_rmc_no_estado"].max():
            ax.annotate(f"{br(v, 2)}%", (ano, v), textcoords="offset points", xytext=(0, 8),
                        ha="center", fontsize=9, fontweight="bold")
    ax.set_xticks(geral["ano"])
    ax.set_ylim(geral["pct_rmc_no_estado"].min() - 0.6, geral["pct_rmc_no_estado"].max() + 0.6)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: br(v) + "%"))
    ax.grid(axis="y", color="#e6e9ed")
    ax.set_axisbelow(True)
    ax.set_title("Parte da RMC no PIB do estado de São Paulo (20 municípios, preços correntes)")
    salvar(fig, "participacao_rmc_no_estado.png")


def grafico_posicoes(cagr):
    """Posição no ranking do estado em 2010 e 2023, municípios da RMC."""
    df = cagr[cagr["rmc"] == 1].sort_values("posicao_fim")
    fig, ax = plt.subplots(figsize=(10, 7.4))
    y = np.arange(len(df))[::-1]
    for yi, (_, l) in zip(y, df.iterrows()):
        subiu = l["subiu_posicoes"] > 0
        cor = COBALTO if subiu else CINZA
        ax.plot([l["posicao_inicio"], l["posicao_fim"]], [yi, yi], color=cor, linewidth=2)
        ax.scatter([l["posicao_inicio"]], [yi], color="white", edgecolor=cor, s=36, zorder=3, linewidth=1.5)
        ax.scatter([l["posicao_fim"]], [yi], color=cor, s=40, zorder=3)
        # rótulo numa coluna fixa à direita, para não cobrir os pontos
        ax.text(1.02, yi, f"{int(l['posicao_inicio'])}º → {int(l['posicao_fim'])}º  ({sinal(l['subiu_posicoes'])})",
                transform=ax.get_yaxis_transform(), va="center", fontsize=8.5,
                color=TINTA if subiu else GRAFITE, fontweight="bold" if subiu else "normal")
    ax.set_yticks(y)
    ax.set_yticklabels(df["nome"])
    ax.set_xscale("log")
    ax.invert_xaxis()
    ticks = [1, 5, 10, 25, 50, 100, 200, 300]
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{t}º" for t in ticks])
    ax.set_xlim(330, 0.8)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color="#e6e9ed")
    ax.set_axisbelow(True)
    ax.set_xlabel("Posição no ranking de PIB dos 645 municípios de SP (escala log; 1º à direita)")
    ax.set_title("De 2010 (círculo vazio) a 2023 (círculo cheio): quem subiu no ranking do estado")
    salvar(fig, "posicoes_rmc.png")


def grafico_composicao(comp):
    """Composição do valor adicionado em 2021: maiores da RMC, RMC e estado."""
    df = comp[comp["ano"] == 2021].pivot_table(index=["cod", "nome"], columns="setor", values="pct_do_va").reset_index()
    rmc_cods = comp[(comp["rmc"] == 1) & (~comp["cod"].isin(["RMC", "SP"]))]["cod"].unique()
    linhas = (df[df["cod"].isin(rmc_cods)].merge(
        comp[(comp["ano"] == 2021) & (comp["setor"] == "Serviços")][["cod", "va"]], on="cod")
        .sort_values("va", ascending=False).head(10))
    totais = df[df["cod"].isin(["RMC", "SP"])].set_index("cod").loc[["RMC", "SP"]].reset_index()
    tabela = pd.concat([totais, linhas.drop(columns="va")])
    tabela["nome"] = tabela["nome"].replace({"Região Metropolitana de Campinas": "RMC (20 municípios)",
                                             "Estado de São Paulo": "Estado de SP"})
    fig, ax = plt.subplots(figsize=(10, 6.4))
    y = np.arange(len(tabela))[::-1]
    esquerda = np.zeros(len(tabela))
    for setor, cor in zip(SETORES, CORES_SETOR):
        v = tabela[setor].to_numpy()
        ax.barh(y, v, left=esquerda, color=cor, height=0.68, label=setor, edgecolor="white", linewidth=1.5)
        for yi, (e, vi) in enumerate(zip(esquerda, v)):
            if vi >= 7:
                ax.text(e + vi / 2, y[yi], f"{br(vi, 0)}%", ha="center", va="center", fontsize=8.5, color="white",
                        fontweight="bold")
        esquerda += v
    ax.set_yticks(y)
    ax.set_yticklabels(tabela["nome"])
    for rotulo in ax.get_yticklabels()[:2]:
        rotulo.set_fontweight("bold")
    ax.set_xlim(0, 100)
    ax.xaxis.set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.legend(ncol=4, loc="upper left", bbox_to_anchor=(0, -0.01), frameon=False, fontsize=9.5)
    ax.set_title("Do que é feito o valor adicionado (2021, último ano com setores)\n"
                 "Estado, RMC e os 10 maiores municípios da região")
    salvar(fig, "composicao_setorial.png")


def grafico_media_movel(mm):
    fig, ax = plt.subplots(figsize=(10, 4))
    for grupo, cor in (("RMC", COBALTO), ("Resto do estado", CINZA)):
        d = mm[(mm["grupo"] == grupo) & mm["media_movel_3a_pct"].notna()]
        ax.plot(d["ano"], d["media_movel_3a_pct"], color=cor, linewidth=2, marker="o", markersize=4.5)
        ultimo = d.iloc[-1]
        ax.text(ultimo["ano"] + 0.15, ultimo["media_movel_3a_pct"], f" {grupo}", va="center", color=cor,
                fontsize=10, fontweight="bold")
    anos = mm[mm["media_movel_3a_pct"].notna()]["ano"].unique()
    ax.set_xticks(anos)
    ax.set_xlim(anos.min() - 0.3, anos.max() + 1.9)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: br(v, 0) + "%"))
    ax.grid(axis="y", color="#e6e9ed")
    ax.set_axisbelow(True)
    ax.set_title("Crescimento nominal do PIB, média móvel de 3 anos")
    salvar(fig, "crescimento_media_movel.png")


def imagem_linkedin(t, conc):
    """Imagem 1080x1350 para o post: número grande, o gráfico que prova e a assinatura."""
    fig = plt.figure(figsize=(7.2, 9), dpi=150, facecolor=PAPEL)
    fig.text(0.07, 0.94, "PIB DOS MUNICÍPIOS · IBGE · 2023", fontsize=11, color=GRAFITE, fontweight="bold")
    fig.text(0.07, 0.80, f"{t['top2_pct']}%", fontsize=74, fontweight="bold", color=TINTA)
    fig.text(0.07, 0.725, "do PIB da Região Metropolitana de Campinas\nsai de 2 dos seus 20 municípios:",
             fontsize=15, color=TINTA, linespacing=1.35)
    fig.text(0.07, 0.685, f"Campinas ({t['campinas_pct']}%) e Paulínia ({t['paulinia_pct']}%).",
             fontsize=15, color=TINTA, fontweight="bold")
    ax = fig.add_axes([0.30, 0.12, 0.62, 0.48], facecolor=PAPEL)
    df = conc.head(10).iloc[::-1]
    y = np.arange(len(df))
    cores = [MARCA_TEXTO if p <= 2 else COBALTO for p in df["posicao"]]
    ax.barh(y + 0.2, df["pct_pib_rmc"], height=0.4, color=cores)
    ax.barh(y - 0.2, df["pct_pop_rmc"], height=0.4, color=CINZA_CLARO)
    for yi, (pib, pop) in enumerate(zip(df["pct_pib_rmc"], df["pct_pop_rmc"])):
        ax.text(pib + 0.6, yi + 0.2, f"{br(pib)}%", va="center", fontsize=10, fontweight="bold", color=TINTA)
        ax.text(pop + 0.6, yi - 0.2, f"{br(pop)}%", va="center", fontsize=9, color=GRAFITE)
    ax.set_yticks(y)
    ax.set_yticklabels(df["nome"], fontsize=11.5)
    ax.set_xlim(0, df[["pct_pib_rmc", "pct_pop_rmc"]].max().max() * 1.2)
    ax.xaxis.set_visible(False)
    for lado in ("bottom", "left"):
        ax.spines[lado].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.text(0.07, 0.645, "■ parte do PIB da RMC (os 2 maiores em coral)", fontsize=10.5, color=COBALTO)
    fig.text(0.07, 0.62, "■ parte da população (Censo 2022)", fontsize=10.5, color=GRAFITE)
    fig.text(0.07, 0.07, "Luan Carvalho · github.com/CarvalhoO3/pib-municipios-sp-sql", fontsize=11.5,
             color=TINTA, fontweight="bold")
    fig.text(0.07, 0.045, "SQL com funções de janela (SQLite) · Python · dados do IBGE", fontsize=10, color=GRAFITE)
    fig.savefig(PASTA / "linkedin-imagem.png", dpi=150, facecolor=fig.get_facecolor())
    plt.close(fig)


# ---------- 4. números e conclusões ----------

def calcular_numeros(r, teste):
    geral = r["00_visao_geral"]
    conc = r["03_concentracao_rmc"]
    pc = r["04_per_capita_quartis"]
    quart = r["05_quartis_resumo"]
    cagr = r["06_cagr_e_mudanca_de_posicao"]
    comp = r["07_composicao_setorial"]
    puxou = r["08_quem_puxou_o_crescimento"]
    mm = r["02_rmc_x_estado_media_movel"]
    rank = r["01_ranking_por_ano"]

    ini, fim = geral.iloc[0], geral.iloc[-1]
    cps = conc.set_index("nome")
    pc22 = pc[pc["ano"] == 2022].set_index("nome")
    rmc_cagr = cagr[cagr["rmc"] == 1]
    sobe = rmc_cagr.sort_values(["subiu_posicoes", "posicao_fim"], ascending=[False, True])
    grande_sobe = rmc_cagr[rmc_cagr["posicao_fim"] <= 50].sort_values("subiu_posicoes", ascending=False).iloc[0]
    desce = rmc_cagr.sort_values("subiu_posicoes").iloc[0]
    estado_sobe = cagr[cagr["posicao_fim"] <= 100].sort_values("subiu_posicoes", ascending=False).iloc[0]
    puxa = puxou.set_index("nome")

    def setor(cod, nome_setor, ano=2021):
        linha = comp[(comp["cod"] == cod) & (comp["ano"] == ano) & (comp["setor"] == nome_setor)]
        return linha["pct_do_va"].iloc[0]

    grupos = mm.pivot_table(index="ano", columns="grupo", values="pib")
    anos = grupos.index.max() - grupos.index.min()
    cagr_grupo = ((grupos.iloc[-1] / grupos.iloc[0]) ** (1 / anos) - 1) * 100
    paulinia_23 = rank[(rank["nome"] == "Paulínia") & (rank["ano"] == fim["ano"])].iloc[0]
    quartil1 = quart[quart["quartil"] == 1].iloc[0]

    t = {
        "ano_ini": int(ini["ano"]),
        "ano_fim": int(fim["ano"]),
        "ano_setor": 2021,
        "pib_sp": bilhoes(fim["pib_sp"], 0),
        "pib_rmc": bilhoes(fim["pib_rmc"], 1),
        "pib_campinas": bilhoes(fim["pib_campinas"], 1),
        "pct_rmc_sp_ini": br(ini["pct_rmc_no_estado"], 2),
        "pct_rmc_sp_fim": br(fim["pct_rmc_no_estado"], 2),
        "pct_rmc_sp_max": br(geral["pct_rmc_no_estado"].max(), 2),
        "ano_rmc_sp_max": int(geral.loc[geral["pct_rmc_no_estado"].idxmax(), "ano"]),
        "cagr_rmc": br(cagr_grupo["RMC"], 2),
        "cagr_resto": br(cagr_grupo["Resto do estado"], 2),
        "top2_pct": br(conc.iloc[1]["pct_pib_acumulado"]),
        "top2_pop_pct": br(cps.loc["Campinas", "pct_pop_rmc"] + cps.loc["Paulínia", "pct_pop_rmc"]),
        "campinas_pct": br(cps.loc["Campinas", "pct_pib_rmc"]),
        "campinas_pop_pct": br(cps.loc["Campinas", "pct_pop_rmc"]),
        "paulinia_pct": br(cps.loc["Paulínia", "pct_pib_rmc"]),
        "paulinia_pop_pct": br(cps.loc["Paulínia", "pct_pop_rmc"]),
        "top6_pct": br(conc.iloc[5]["pct_pib_acumulado"]),
        "campinas_pct_2010": br(puxa.loc["Campinas", "pct_pib_rmc_2010"]),
        "paulinia_pct_2010": br(puxa.loc["Paulínia", "pct_pib_rmc_2010"]),
        "paulinia_aumento_pct": br(puxa.loc["Paulínia", "pct_do_aumento_rmc"]),
        "campinas_aumento_pct": br(puxa.loc["Campinas", "pct_do_aumento_rmc"]),
        "paulinia_pc": reais(pc22.loc["Paulínia", "pib_per_capita"]),
        "paulinia_pc_pos": int(pc22.loc["Paulínia", "posicao_sp"]),
        "campinas_pc": reais(pc22.loc["Campinas", "pib_per_capita"]),
        "campinas_pc_pos": int(pc22.loc["Campinas", "posicao_sp"]),
        "quartil1_rmc": int(quartil1["municipios_rmc"]),
        "quartil1_sp": int(quartil1["municipios_sp"]),
        "paulinia_cresc_2023": br(paulinia_23["cresc_nominal_pct"]),
        "sobe_nome": sobe.iloc[0]["nome"],
        "sobe_ini": int(sobe.iloc[0]["posicao_inicio"]),
        "sobe_fim": int(sobe.iloc[0]["posicao_fim"]),
        "sobe_pos": int(sobe.iloc[0]["subiu_posicoes"]),
        "sobe2_nome": sobe.iloc[1]["nome"],
        "sobe2_pos": int(sobe.iloc[1]["subiu_posicoes"]),
        "grande_nome": grande_sobe["nome"],
        "grande_ini": int(grande_sobe["posicao_inicio"]),
        "grande_fim": int(grande_sobe["posicao_fim"]),
        "grande_pos": int(grande_sobe["subiu_posicoes"]),
        "grande_cagr": br(grande_sobe["cagr_nominal_pct"], 2),
        "paulinia_ini": int(cagr.set_index("nome").loc["Paulínia", "posicao_inicio"]),
        "paulinia_fim": int(cagr.set_index("nome").loc["Paulínia", "posicao_fim"]),
        "paulinia_cagr": br(cagr.set_index("nome").loc["Paulínia", "cagr_nominal_pct"], 2),
        "campinas_pos": int(cagr.set_index("nome").loc["Campinas", "posicao_fim"]),
        "desce_nome": desce["nome"],
        "desce_ini": int(desce["posicao_inicio"]),
        "desce_fim": int(desce["posicao_fim"]),
        "desce_pos": int(-desce["subiu_posicoes"]),
        "estado_sobe_nome": estado_sobe["nome"],
        "estado_sobe_ini": int(estado_sobe["posicao_inicio"]),
        "estado_sobe_fim": int(estado_sobe["posicao_fim"]),
        "industria_rmc": br(setor("RMC", "Indústria")),
        "industria_sp": br(setor("SP", "Indústria")),
        "industria_rmc_2010": br(setor("RMC", "Indústria", 2010)),
        "industria_paulinia": br(setor("3536505", "Indústria")),
        "servicos_campinas": br(setor("3509502", "Serviços")),
        "mediana_cagr_rmc": br(teste["mediana_cagr_rmc"], 2),
        "mediana_cagr_resto": br(teste["mediana_cagr_resto"], 2),
        "dif_cagr": br(teste["diferenca_pp"], 2),
        "p_valor": br(teste["p_valor"], 3),
        "ic95_inf": br(teste["ic95_inf_pp"], 2),
        "ic95_sup": br(teste["ic95_sup_pp"], 2),
        "repeticoes": br(teste["repeticoes"], 0),
    }
    significativo = teste["p_valor"] < 0.05

    conclusoes = [
        f"Em {t['ano_fim']}, Campinas e Paulínia geraram {t['top2_pct']}% do PIB da Região "
        f"Metropolitana de Campinas ({t['pib_rmc']}), com {t['top2_pop_pct']}% dos moradores. Paulínia sozinha tem "
        f"{t['paulinia_pct']}% do PIB e {t['paulinia_pop_pct']}% da população; os 6 maiores municípios somam "
        f"{t['top6_pct']}%.",
        f"Os 20 municípios da RMC passaram de {t['pct_rmc_sp_ini']}% do PIB paulista em "
        f"{t['ano_ini']} para {t['pct_rmc_sp_fim']}% em {t['ano_fim']} (pico de {t['pct_rmc_sp_max']}% em "
        f"{t['ano_rmc_sp_max']}). O PIB da região cresceu {t['cagr_rmc']}% ao ano, contra {t['cagr_resto']}% no "
        f"resto do estado (valores nominais).",
        f"Paulínia respondeu por {t['paulinia_aumento_pct']}% do aumento do PIB da RMC desde "
        f"{t['ano_ini']}, quase o mesmo que Campinas ({t['campinas_aumento_pct']}%), e sua parte no PIB da região "
        f"foi de {t['paulinia_pct_2010']}% para {t['paulinia_pct']}%. A de Campinas caiu de {t['campinas_pct_2010']}% "
        f"para {t['campinas_pct']}%. Em {t['ano_fim']}, o PIB nominal "
        f"de Paulínia caiu {t['paulinia_cresc_2023'].lstrip('-')}%.",
        f"No ranking do estado, Paulínia subiu do {t['paulinia_ini']}º para o {t['paulinia_fim']}º lugar e "
        f"{t['grande_nome']} do {t['grande_ini']}º para o {t['grande_fim']}º. O maior salto da RMC foi de "
        f"{t['sobe_nome']} (+{t['sobe_pos']} posições, do {t['sobe_ini']}º para o {t['sobe_fim']}º); a maior queda da RMC, "
        f"de {t['desce_nome']} ({t['desce_ini']}º para {t['desce_fim']}º). Campinas manteve o {t['campinas_pos']}º lugar.",
        f"No Censo 2022, {t['quartil1_rmc']} dos 20 municípios da RMC estão no quartil de maior "
        f"PIB per capita do estado. Paulínia tem o {t['paulinia_pc_pos']}º maior do estado ({t['paulinia_pc']} por "
        f"habitante); Campinas fica em {t['campinas_pc_pos']}º ({t['campinas_pc']}). O PIB per capita mede o que é "
        f"produzido no território; a renda de quem mora lá pode ser bem diferente.",
        f"Em {t['ano_setor']}, a indústria era {t['industria_rmc']}% do valor adicionado da RMC, contra "
        f"{t['industria_sp']}% no estado. Em Paulínia chegava a {t['industria_paulinia']}%; em Campinas, serviços eram "
        f"{t['servicos_campinas']}%.",
        f"A mediana do crescimento anual (CAGR nominal {t['ano_ini']}-{t['ano_fim']}) foi "
        f"{t['mediana_cagr_rmc']}% nos municípios da RMC e {t['mediana_cagr_resto']}% no resto do estado. Num teste "
        f"de permutação com {t['repeticoes']} sorteios, o p-valor foi {t['p_valor']} (intervalo de 95% da diferença, por bootstrap: "
        f"{t['ic95_inf']} a {t['ic95_sup']} ponto percentual): "
        + ("uma diferença assim dificilmente sairia do acaso." if significativo else
           "não há evidência de que o município típico da RMC tenha crescido mais que o do resto do estado (teste unilateral)."),
    ]
    return t, conclusoes


# ---------- 5. painel, README ----------

def dados_painel(r, t):
    rank = r["01_ranking_por_ano"]
    anos = sorted(rank["ano"].unique().tolist())
    pc = r["04_per_capita_quartis"]
    comp = r["07_composicao_setorial"]
    municipios = []
    for cod, d in rank.sort_values("ano").groupby("cod", sort=False):
        pcm = pc[pc["cod"] == cod].set_index("ano")
        municipios.append({
            "c": cod, "n": d["nome"].iloc[0], "r": int(d["rmc"].iloc[0]),
            "p": [int(v) for v in d["pib"]],
            "o": [int(v) for v in d["posicao_sp"]],
            "s": [round(float(v), 3) for v in d["pct_do_estado"]],
            "g": [None if pd.isna(v) else round(float(v), 1) for v in d["cresc_nominal_pct"]],
            "pc": {str(a): int(pcm.loc[a, "pib_per_capita"]) for a in pcm.index},
            "pq": {str(a): int(pcm.loc[a, "quartil_sp"]) for a in pcm.index},
        })
    municipios.sort(key=lambda m: m["o"][-1])
    setores = {}
    for (cod, ano), d in comp.groupby(["cod", "ano"]):
        d = d.set_index("setor")
        setores.setdefault(cod, {})[str(ano)] = [round(float(d.loc[s, "pct_do_va"]), 1) for s in SETORES]
    mm = r["02_rmc_x_estado_media_movel"]
    return {
        "anos": anos,
        "municipios": municipios,
        "setores": setores,
        "nomesSetores": SETORES,
        "coresSetores": CORES_SETOR,
        "concentracao": r["03_concentracao_rmc"].to_dict("records"),
        "participacao": r["00_visao_geral"][["ano", "pct_rmc_no_estado"]].to_dict("records"),
        "mediaMovel": [{"ano": int(l.ano), "grupo": l.grupo,
                        "cresc": None if pd.isna(l.cresc_nominal_pct) else float(l.cresc_nominal_pct),
                        "mm": None if pd.isna(l.media_movel_3a_pct) else float(l.media_movel_3a_pct)}
                       for l in mm.itertuples()],
    }


def regua_html(conc, ano_fim):
    """Assinatura do painel: duas faixas com os 20 municípios na mesma ordem,
    uma pela parte do PIB e outra pela parte dos moradores. Sai pronta no HTML
    (funciona sem JavaScript); o JS só liga as dicas."""
    pib_total = conc["pib"].sum()
    pop_total = conc["populacao"].sum()
    faixas = [(f"PIB {ano_fim}", bilhoes(pib_total), "pct_pib_rmc"),
              ("Moradores, Censo 2022", br(pop_total / 1e6, 2) + " milhões", "pct_pop_rmc")]
    partes = []
    for titulo, total, coluna in faixas:
        spans = []
        # para leitor de tela: a faixa inteira vira uma frase com os 3 maiores
        resumo = html.escape(f"{titulo}: " + "; ".join(
            f"{l['nome']} {br(l[coluna])}%" for _, l in conc.nlargest(3, coluna).iterrows()) + "; outros 17 municípios no resto")
        for _, l in conc.iterrows():
            pct = l[coluna]
            nome = html.escape(l["nome"])
            rotulo = f"<b>{nome} {br(pct)}%</b>" if pct >= 12 else ""
            linha1 = f"PIB {ano_fim}: {br(l['pct_pib_rmc'])}% da RMC ({bilhoes(l['pib'])})"
            linha2 = f"Moradores: {br(l['pct_pop_rmc'])}% da RMC ({br(l['populacao'], 0)})"
            spans.append(
                f'<span class="{"top" if l["posicao"] <= 2 else ""}" style="flex: {pct}" '
                f'data-nome="{nome}" '
                f'data-linha1="{html.escape(linha1)}" data-linha2="{html.escape(linha2)}">{rotulo}</span>')
        partes.append(f'<div class="tira-linha"><p class="tira-rotulo">{titulo} <span>{total}, 100%</span></p>'
                      f'<div class="tira" role="img" aria-label="{resumo}">{"".join(spans)}</div></div>')
    return "\n      ".join(partes)


def destaques(t):
    """Os 3 números do cartão do portfólio (lidos por portfolio-site/projetos.py)."""
    lista = [
        {"numero": f"{t['top2_pct']}%",
         "texto": f"do PIB da região de Campinas em {t['ano_fim']} vem de Campinas e Paulínia"},
        {"numero": f"{t['paulinia_pct']}%",
         "texto": f"do PIB da região sai de Paulínia, que tem {t['paulinia_pop_pct']}% dos moradores"},
        {"numero": f"{t['grande_ini']}º → {t['grande_fim']}º",
         "texto": f"Indaiatuba no ranking do PIB paulista, de {t['ano_ini']} a {t['ano_fim']}"},
    ]
    for d in lista:
        assert len(d["texto"]) <= 75, d["texto"]
    return lista


def gerar_painel(t, conclusoes, r):
    valores = {chave: html.escape(str(valor)) for chave, valor in t.items()}
    valores["regua_html"] = regua_html(r["03_concentracao_rmc"], t["ano_fim"])
    for n, c in enumerate(conclusoes, start=1):
        valores[f"achado{n}"] = html.escape(c)
    valores["dados_json"] = json.dumps(dados_painel(r, t), ensure_ascii=False,
                                       separators=(",", ":")).replace("</", "<\\/")
    modelo = Template((PASTA / "painel_modelo.html").read_text(encoding="utf-8"))
    (PASTA / "painel.html").write_text(modelo.substitute(valores), encoding="utf-8")


def tabela_md(df, colunas, formatos):
    cab = "| " + " | ".join(colunas.values()) + " |\n"
    cab += "|" + "|".join("---:" if c in formatos else "---" for c in colunas) + "|\n"
    for _, l in df.iterrows():
        cab += "| " + " | ".join(formatos[c](l[c]) if c in formatos else str(l[c]) for c in colunas) + " |\n"
    return cab


def atualizar_readme(t, conclusoes, r):
    readme = PASTA / "README.md"
    texto = readme.read_text(encoding="utf-8")
    pct2 = lambda v: br(v, 2) + "%"
    conc = r["03_concentracao_rmc"].head(6)
    cagr = (r["06_cagr_e_mudanca_de_posicao"].query("rmc == 1")
            .sort_values("subiu_posicoes", ascending=False).head(6))
    mm = r["02_rmc_x_estado_media_movel"].query("grupo == 'RMC' and ano >= 2019")
    blocos = {
        "CONCLUSOES": "\n".join(f"{i}. {c}" for i, c in enumerate(conclusoes, start=1)),
        "RESULTADO_03": tabela_md(conc, {"posicao": "Posição", "nome": "Município", "pct_pib_rmc": "% do PIB da RMC",
                                         "pct_pop_rmc": "% da população", "pct_pib_acumulado": "% acumulado"},
                                  {"posicao": str, "pct_pib_rmc": pct2, "pct_pop_rmc": pct2, "pct_pib_acumulado": pct2}),
        "RESULTADO_06": tabela_md(cagr, {"nome": "Município", "posicao_inicio": "Posição 2010",
                                         "posicao_fim": "Posição 2023", "subiu_posicoes": "Subiu",
                                         "cagr_nominal_pct": "CAGR nominal"},
                                  {"posicao_inicio": lambda v: f"{int(v)}º", "posicao_fim": lambda v: f"{int(v)}º",
                                   "subiu_posicoes": lambda v: sinal(v), "cagr_nominal_pct": pct2}),
        "RESULTADO_02": tabela_md(mm, {"ano": "Ano", "cresc_nominal_pct": "Crescimento no ano",
                                       "media_movel_3a_pct": "Média móvel 3 anos"},
                                  {"ano": str, "cresc_nominal_pct": pct2, "media_movel_3a_pct": pct2}),
    }
    for nome, conteudo in blocos.items():
        padrao = re.compile(rf"(<!-- {nome}:INICIO -->\n)(?:.*?\n)?(<!-- {nome}:FIM -->)", re.S)
        if not padrao.search(texto):
            raise SystemExit(f"README sem o marcador {nome}")
        texto = padrao.sub(lambda m: m.group(1) + "\n" + conteudo.rstrip("\n") + "\n\n" + m.group(2), texto)
    # números soltos no texto do README: <!--n:chave-->valor<!--/n-->
    texto = re.sub(r"<!--n:(\w+)-->.*?<!--/n-->", lambda m: f"<!--n:{m.group(1)}-->{t[m.group(1)]}<!--/n-->", texto)
    readme.write_text(texto, encoding="utf-8")


def main():
    GRAFICOS.mkdir(exist_ok=True)
    con = ingerir()
    print("\nConsultas SQL")
    r = rodar_consultas(con)
    con.close()

    cagr = r["06_cagr_e_mudanca_de_posicao"]
    teste = teste_permutacao(cagr["cagr_nominal_pct"], cagr["rmc"])

    grafico_concentracao(r["03_concentracao_rmc"])
    grafico_participacao(r["00_visao_geral"])
    grafico_posicoes(cagr)
    grafico_composicao(r["07_composicao_setorial"])
    grafico_media_movel(r["02_rmc_x_estado_media_movel"])

    t, conclusoes = calcular_numeros(r, teste)
    (RESULTADOS / "numeros.json").write_text(
        json.dumps({"texto": t, "conclusoes": conclusoes, "destaques": destaques(t)},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    (RESULTADOS / "conclusoes.md").write_text(
        "\n".join(f"{i}. {c}" for i, c in enumerate(conclusoes, start=1)) + "\n", encoding="utf-8")
    gerar_painel(t, conclusoes, r)
    atualizar_readme(t, conclusoes, r)
    imagem_linkedin(t, r["03_concentracao_rmc"])

    print("\nConclusões")
    for i, c in enumerate(conclusoes, start=1):
        print(f"  {i}. {c}")
    print("\nPronto: graficos/, resultados/, painel.html, README.md e linkedin-imagem.png atualizados.")


if __name__ == "__main__":
    main()
