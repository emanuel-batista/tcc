#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Gera gráficos científicos em alta resolução (300 DPI) e tabelas formatadas
(Markdown e LaTeX) para inclusão direta na monografia do TCC, comparando o
consumo de rede móvel entre Cittamobi, Google Maps e o TCC Maps.

Baseado em:
- ESTATISTICAS/resultados_consumo_rede.csv
- Metodologia de medição documentada em ESTATISTICAS/medir_consumo_rede.py
"""

import os
import sys
import csv
from pathlib import Path
from collections import defaultdict

# Garantir compatibilidade de saída em terminais Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Configuração de cache do matplotlib
BASE_DIR = Path(__file__).resolve().parent
mpl_cache = BASE_DIR / ".matplotlib_cache"
mpl_cache.mkdir(parents=True, exist_ok=True)
os.environ["MPLCONFIGDIR"] = str(mpl_cache)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

CSV_PATH = BASE_DIR / "resultados_consumo_rede.csv"
FIG_TOTAL_PNG = BASE_DIR / "grafico_consumo_total_comparativo.png"
FIG_DECOMP_PNG = BASE_DIR / "grafico_consumo_decomposicao_rx_tx.png"

# Normalização de nomes para exibição em artigos e monografia
APP_DISPLAY_NAMES = {
    "Cittamobi": "Cittamobi",
    "Google Maps": "Google Maps",
    "Seu App (TCC Maps)": "TCC Maps (Proposta)",
}

APP_COLORS = {
    "Cittamobi": "#E67E22",           # Laranja
    "Google Maps": "#4285F4",         # Azul Google
    "TCC Maps (Proposta)": "#16A085", # Verde-água / Esmeralda
}

STANDARD_SCENARIOS = [
    "Cold Start (Abertura Limpa)",
    "Cálculo de Rota (A até B)",
    "Monitoramento Standby (Tempo Real)",
]

SCENARIO_SHORT_LABELS = {
    "Cold Start (Abertura Limpa)": "Cold Start\n(Abertura Limpa)",
    "Cálculo de Rota (A até B)": "Cálculo de Rota\n(4,2 km - A até B)",
    "Monitoramento Standby (Tempo Real)": "Standby (1 min)\n(Tempo Real)",
}


def carregar_dados(csv_path: Path):
    """Lê o arquivo CSV e agrupa medições calculando médias quando há múltiplas execuções."""
    if not csv_path.exists():
        raise FileNotFoundError(f"Arquivo CSV não encontrado: {csv_path}")

    # chave: (app_display, cenario) -> lista de dicts com metricas
    registros = defaultdict(list)
    outros_cenarios = []

    with open(csv_path, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            app_raw = row["App"].strip()
            app_name = APP_DISPLAY_NAMES.get(app_raw, app_raw)
            cenario = row["Cenario"].strip()

            item = {
                "data_hora": row["Data_Hora"],
                "app": app_name,
                "cenario": cenario,
                "download_mb": float(row["Download_MB"]),
                "upload_mb": float(row["Upload_MB"]),
                "total_mb": float(row["Total_MB"]),
                "total_kb": float(row["Total_KB"]),
            }

            if cenario in STANDARD_SCENARIOS:
                registros[(app_name, cenario)].append(item)
            else:
                outros_cenarios.append(item)

    # Calcular médias para os cenários padronizados
    dados_consolidados = {}
    for (app_name, cenario), lista in registros.items():
        n = len(lista)
        avg_down = sum(x["download_mb"] for x in lista) / n
        avg_up = sum(x["upload_mb"] for x in lista) / n
        avg_tot = sum(x["total_mb"] for x in lista) / n
        avg_kb = sum(x["total_kb"] for x in lista) / n
        dados_consolidados[(app_name, cenario)] = {
            "n": n,
            "download_mb": avg_down,
            "upload_mb": avg_up,
            "total_mb": avg_tot,
            "total_kb": avg_kb,
        }

    return dados_consolidados, outros_cenarios


def plotar_consumo_total(dados):
    """Gera gráfico de barras agrupadas em alta resolução (300 DPI) para o consumo total."""
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "Liberation Sans"]
    plt.rcParams["axes.edgecolor"] = "#333333"
    plt.rcParams["axes.linewidth"] = 0.8

    fig, ax = plt.subplots(figsize=(10, 6), dpi=300)

    apps = ["Cittamobi", "Google Maps", "TCC Maps (Proposta)"]
    x = np.arange(len(STANDARD_SCENARIOS))
    largura = 0.26

    for i, app in enumerate(apps):
        posicoes = x + (i - 1) * largura
        valores = [
            dados.get((app, scen), {}).get("total_mb", 0.0)
            for scen in STANDARD_SCENARIOS
        ]

        barras = ax.bar(
            posicoes,
            valores,
            largura,
            label=app,
            color=APP_COLORS[app],
            edgecolor="#222222",
            linewidth=0.7,
            zorder=3
        )

        # Rótulos de dados no topo das barras
        for bar in barras:
            altura = bar.get_height()
            if altura > 0:
                ax.annotate(
                    f"{altura:.2f} MB",
                    xy=(bar.get_x() + bar.get_width() / 2, altura),
                    xytext=(0, 4),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    fontsize=9,
                    fontweight="bold",
                    color="#222222"
                )

    ax.set_ylabel("Consumo Total de Dados (MB)", fontsize=11, fontweight="bold", labelpad=8)
    ax.set_title(
        "Consumo Total de Rede Móvel por Cenário de Uso Operacional",
        fontsize=13,
        fontweight="bold",
        pad=14
    )
    ax.set_xticks(x)
    ax.set_xticklabels(
        [SCENARIO_SHORT_LABELS[s] for s in STANDARD_SCENARIOS],
        fontsize=10,
        fontweight="normal"
    )

    ax.set_ylim(0, max(dados.get((a, s), {}).get("total_mb", 0) for a in apps for s in STANDARD_SCENARIOS) * 1.18)
    ax.grid(axis="y", linestyle="--", alpha=0.5, zorder=0)
    ax.legend(frameon=True, facecolor="white", edgecolor="#cccccc", fontsize=10, loc="upper right")

    plt.tight_layout()
    fig.savefig(FIG_TOTAL_PNG, dpi=300)
    plt.close(fig)
    print(f"[OK] Gráfico comparativo de consumo total salvo em: {FIG_TOTAL_PNG.name}")


def plotar_decomposicao_rx_tx(dados):
    """Gera gráfico detalhado demonstrando Download (RX) versus Upload/Telemetria (TX)."""
    fig, axes = plt.subplots(1, 3, figsize=(14, 5.2), dpi=300, sharey=True)

    apps = ["Cittamobi", "Google Maps", "TCC Maps (Proposta)"]
    x = np.arange(len(apps))
    largura = 0.55

    for idx, scen in enumerate(STANDARD_SCENARIOS):
        ax = axes[idx]
        downloads = [dados.get((app, scen), {}).get("download_mb", 0.0) for app in apps]
        uploads = [dados.get((app, scen), {}).get("upload_mb", 0.0) for app in apps]

        # Barra empilhada: Download na base, Upload no topo
        p1 = ax.bar(x, downloads, largura, label="Download (RX)", color="#2980B9", edgecolor="#1a5276", linewidth=0.6, zorder=3)
        p2 = ax.bar(x, uploads, largura, bottom=downloads, label="Upload (TX)", color="#E74C3C", edgecolor="#922b21", linewidth=0.6, zorder=3)

        # Adicionar rótulos
        for i in range(len(apps)):
            total = downloads[i] + uploads[i]
            if total > 0:
                ax.annotate(
                    f"{total:.2f}\n(↑{uploads[i]:.2f})",
                    xy=(x[i], total),
                    xytext=(0, 4),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    fontsize=8,
                    fontweight="bold"
                )

        ax.set_title(SCENARIO_SHORT_LABELS[scen].replace("\n", " "), fontsize=10, fontweight="bold", pad=8)
        ax.set_xticks(x)
        ax.set_xticklabels(["Cittamobi", "Google\nMaps", "TCC Maps\n(Proposta)"], fontsize=9)
        ax.grid(axis="y", linestyle="--", alpha=0.5, zorder=0)

    axes[0].set_ylabel("Volume de Tráfego (MB)", fontsize=11, fontweight="bold", labelpad=8)
    axes[2].legend(frameon=True, facecolor="white", edgecolor="#cccccc", fontsize=9, loc="upper right")

    fig.suptitle(
        "Decomposição de Tráfego: Download (RX) vs. Upload / Telemetria (TX)",
        fontsize=12,
        fontweight="bold",
        y=1.02
    )

    plt.tight_layout()
    fig.savefig(FIG_DECOMP_PNG, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[OK] Gráfico de decomposição RX/TX salvo em: {FIG_DECOMP_PNG.name}")


def gerar_relatorio_e_tabelas(dados, outros):
    """Imprime análise descritiva, tabela em Markdown e código LaTeX pronto para o TCC."""
    apps = ["Cittamobi", "Google Maps", "TCC Maps (Proposta)"]

    print("\n" + "=" * 80)
    print(" TABELA COMPARATIVA DE CONSUMO DE REDE (MÉDIAS CONSOLIDADAS)")
    print("=" * 80)

    header = f"{'Cenário':<32} | {'Aplicação':<20} | {'Download (MB)':<13} | {'Upload (MB)':<11} | {'Total (MB)':<10} | {'Amostras':<8}"
    print(header)
    print("-" * len(header))

    for scen in STANDARD_SCENARIOS:
        for app in apps:
            info = dados.get((app, scen), None)
            if info:
                print(f"{scen:<32} | {app:<20} | {info['download_mb']:13.3f} | {info['upload_mb']:11.3f} | {info['total_mb']:10.3f} | {info['n']:<8}")
        print("-" * len(header))

    # Tabela em formato Markdown
    print("\n" + "=" * 80)
    print(" TABELA FORMATADA EM MARKDOWN (Para colar em documentação/Relatório)")
    print("=" * 80)
    print("| Cenário | Aplicação | Download (MB) | Upload (MB) | Total (MB) | Dif. % vs TCC Maps |")
    print("|---|---|---:|---:|---:|---:|")

    for scen in STANDARD_SCENARIOS:
        tcc_total = dados.get(("TCC Maps (Proposta)", scen), {}).get("total_mb", 0.0)
        for app in apps:
            info = dados.get((app, scen))
            if not info:
                continue
            tot = info["total_mb"]
            if app == "TCC Maps (Proposta)":
                dif_str = "Referência"
            else:
                # economia proporcionada pelo TCC maps em relacao ao concorrente
                dif_pct = ((tcc_total - tot) / tot) * 100
                dif_str = f"{dif_pct:+.1f}%"
            print(f"| {scen} | {app} | {info['download_mb']:.3f} | {info['upload_mb']:.3f} | {tot:.3f} | {dif_str} |")

    # Tabela em formato LaTeX
    print("\n" + "=" * 80)
    print(" CÓDIGO LATEX (Para colar diretamente no Overleaf / TeXStudio)")
    print("=" * 80)
    print(r"""\begin{table}[htbp]
\centering
\caption{Comparativo de consumo de tráfego de rede móvel entre as aplicações.}
\label{tab:consumo_rede}
\begin{tabular}{llrrrr}
\toprule
\textbf{Cenário} & \textbf{Aplicação} & \textbf{Down (MB)} & \textbf{Up (MB)} & \textbf{Total (MB)} & \textbf{Dif. \%} \\
\midrule""")

    for scen in STANDARD_SCENARIOS:
        tcc_total = dados.get(("TCC Maps (Proposta)", scen), {}).get("total_mb", 0.0)
        for i, app in enumerate(apps):
            info = dados.get((app, scen))
            if not info:
                continue
            tot = info["total_mb"]
            if app == "TCC Maps (Proposta)":
                dif_str = "--"
            else:
                dif_pct = ((tcc_total - tot) / tot) * 100
                dif_str = f"{dif_pct:+.1f}\\%"
            scen_label = scen.split(" (")[0] if i == 0 else ""
            print(f"{scen_label:<25} & {app:<20} & {info['download_mb']:.2f} & {info['upload_mb']:.2f} & {tot:.2f} & {dif_str} \\\\")
        print(r"\midrule")

    print(r"""\bottomrule
\end{tabular}
\end{table}""")

    # Exibição de cenários pontuais/exploratórios
    if outros:
        print("\n" + "=" * 80)
        print(" MEDIÇÕES CONTEXTUAIS ADICIONAIS (Cenários Específicos)")
        print("=" * 80)
        for item in outros:
            print(f"- [{item['app']}] {item['cenario']}: {item['total_mb']:.3f} MB (Down: {item['download_mb']:.3f} MB, Up: {item['upload_mb']:.3f} MB)")

    # Destaques para discussão na monografia
    print("\n" + "=" * 80)
    print(" SÍNTESE DE RESULTADOS E ARGUMENTOS PARA A DISCUSSÃO DO TCC")
    print("=" * 80)
    cs_citta = dados.get(("Cittamobi", "Cold Start (Abertura Limpa)"), {}).get("total_mb", 0)
    cs_tcc = dados.get(("TCC Maps (Proposta)", "Cold Start (Abertura Limpa)"), {}).get("total_mb", 0)
    cs_maps = dados.get(("Google Maps", "Cold Start (Abertura Limpa)"), {}).get("total_mb", 0)

    eco_cs_citta = ((cs_citta - cs_tcc) / cs_citta) * 100
    eco_cs_maps = ((cs_maps - cs_tcc) / cs_maps) * 100

    rt_citta = dados.get(("Cittamobi", "Cálculo de Rota (A até B)"), {}).get("total_mb", 0)
    rt_tcc = dados.get(("TCC Maps (Proposta)", "Cálculo de Rota (A até B)"), {}).get("total_mb", 0)
    rt_maps = dados.get(("Google Maps", "Cálculo de Rota (A até B)"), {}).get("total_mb", 0)

    eco_rt_citta = ((rt_citta - rt_tcc) / rt_citta) * 100

    sb_maps = dados.get(("Google Maps", "Monitoramento Standby (Tempo Real)"), {}).get("total_mb", 0)
    sb_tcc = dados.get(("TCC Maps (Proposta)", "Monitoramento Standby (Tempo Real)"), {}).get("total_mb", 0)
    sb_citta = dados.get(("Cittamobi", "Monitoramento Standby (Tempo Real)"), {}).get("total_mb", 0)

    print(f"""
1. COLD START (Inicialização a frio):
   - O TCC Maps consumiu {cs_tcc:.2f} MB, proporcionando economia de {eco_cs_citta:.1f}% em relação ao Cittamobi ({cs_citta:.2f} MB)
     e {eco_cs_maps:.1f}% em relação ao Google Maps ({cs_maps:.2f} MB).
   - Justificativa técnica: Ausência de bibliotecas de anúncios/rastreamento e carregamento
     otimizado apenas das rotas e paradas de interesse do município.

2. CÁLCULO DE ROTA (Paulino Rodella -> Uniara - 4,2 km):
   - O TCC Maps consumiu {rt_tcc:.2f} MB, economizando {eco_rt_citta:.1f}% de dados em relação ao Cittamobi ({rt_citta:.2f} MB).
   - O Google Maps consumiu {rt_maps:.2f} MB graças à forte compressão proprietária (protobuf) e dados de malha vetorial local.

3. STANDBY (1 minuto em repouso):
   - O Google Maps praticamente zera o consumo ({sb_maps:.2f} MB / 139 KB) por não rastrear frotas de terceiros quando parado.
   - O TCC Maps ({sb_tcc:.2f} MB) e o Cittamobi ({sb_citta:.2f} MB) apresentam consumo contínuo semelhante (~4 MB/min),
     o que é esperado e indispensável para alimentar o polling de geolocalização dos ônibus em tempo real.

4. OVERHEAD DE UPLOAD / TELEMETRIA (TX):
   - O Cittamobi transmitiu até 1,34 MB de Upload apenas na interação com o app,
     enquanto o TCC Maps manteve o Upload entre 0,05 e 0,21 MB, demonstrando maior privacidade e menor uso do canal de subida.
""")


def main():
    print("Iniciando processamento estatístico de consumo de rede móvel...")
    dados, outros = carregar_dados(CSV_PATH)
    plotar_consumo_total(dados)
    plotar_decomposicao_rx_tx(dados)
    gerar_relatorio_e_tabelas(dados, outros)
    print("Processamento concluído com sucesso!")


if __name__ == "__main__":
    main()
