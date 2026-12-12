#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Gera gráfico de barras horizontais duplo em alta resolução (300 DPI):
- Painel Esquerdo: Fatores de incômodo relatados no Cittamobi (n=28)
- Painel Direito: Prioridades funcionais no aplicativo dedicado (n=35)

Padrão visual idêntico aos Gráficos 1 e 2 do TCC:
- Cores: Cittamobi (#E67E22) e Aplicativo Dedicado / TCC Maps (#16A085)
- Tipografia: DejaVu Sans / Arial, 300 DPI
- Anotações precisas com percentual (%) e contagem absoluta (k/n)
"""

import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
mpl_cache = BASE_DIR / ".matplotlib_cache"
mpl_cache.mkdir(parents=True, exist_ok=True)
os.environ["MPLCONFIGDIR"] = str(mpl_cache)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np

OUTPUT_PNG = BASE_DIR / "grafico_survey_fatores_e_prioridades.png"

# Configuração global de tipografia e bordas
plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "Liberation Sans"]
plt.rcParams["axes.edgecolor"] = "#333333"
plt.rcParams["axes.linewidth"] = 0.8
plt.rcParams["xtick.color"] = "#222222"
plt.rcParams["ytick.color"] = "#222222"

# Dados Painel Esquerdo (Cittamobi, n=28)
labels_inc = [
    "Falta de eficácia nos horários",
    "Nada incomoda no aplicativo",
    "Consumo de dados / lentidão na rua",
    "Dificuldade c/ paradas e itinerários",
    "Cobrança p/ remover publicidade",
    "Excesso de anúncios e pop-ups",
]
counts_inc = [1, 1, 13, 14, 14, 21]
n_inc = 28
pcts_inc = [(c / n_inc) * 100 for c in counts_inc]

# Dados Painel Direito (App Dedicado, n=35)
labels_prio = [
    "Baixo consumo de internet móvel",
    "Interface limpa e sem anúncios",
    "Rota precisa (caminhada + ônibus)",
    "Abrir direto no mapa (< 3s, s/ login)",
]
counts_prio = [4, 21, 23, 24]
n_prio = 35
pcts_prio = [(c / n_prio) * 100 for c in counts_prio]

# Criar figura com 2 subplots lado a lado
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5.8), dpi=300)

cor_cittamobi = "#E67E22"  # Laranja Cittamobi (Gráficos 1 e 2)
cor_tcc = "#16A085"        # Verde-água TCC Maps (Gráficos 1 e 2)

# Ajuste harmonioso da espessura das barras
y1 = np.arange(len(labels_inc))
bars1 = ax1.barh(
    y1,
    pcts_inc,
    height=0.62,
    color=cor_cittamobi,
    edgecolor="#222222",
    linewidth=0.7,
    zorder=3
)

for bar, count, pct in zip(bars1, counts_inc, pcts_inc):
    width = bar.get_width()
    ax1.annotate(
        f"{pct:.1f}% ({count}/{n_inc})",
        xy=(width, bar.get_y() + bar.get_height() / 2),
        xytext=(6, 0),
        textcoords="offset points",
        ha="left",
        va="center",
        fontsize=9,
        fontweight="bold",
        color="#222222"
    )

ax1.set_yticks(y1)
ax1.set_yticklabels(labels_inc, fontsize=9.5)
ax1.set_xlabel("Frequência Relativa (%)", fontsize=10, fontweight="bold", labelpad=8)
ax1.set_title(
    f"(A) Fatores de Incômodo no Cittamobi (n = {n_inc})",
    fontsize=11,
    fontweight="bold",
    pad=12,
    color="#A04000"
)
ax1.set_xlim(0, 95)
ax1.xaxis.set_major_formatter(mtick.PercentFormatter(100, decimals=0))
ax1.grid(axis="x", linestyle="--", alpha=0.5, zorder=0)
ax1.set_ylim(-0.6, len(labels_inc) - 0.4)

# Painel Direito
y2 = np.arange(len(labels_prio))
bars2 = ax2.barh(
    y2,
    pcts_prio,
    height=0.55,
    color=cor_tcc,
    edgecolor="#222222",
    linewidth=0.7,
    zorder=3
)

for bar, count, pct in zip(bars2, counts_prio, pcts_prio):
    width = bar.get_width()
    ax2.annotate(
        f"{pct:.1f}% ({count}/{n_prio})",
        xy=(width, bar.get_y() + bar.get_height() / 2),
        xytext=(6, 0),
        textcoords="offset points",
        ha="left",
        va="center",
        fontsize=9,
        fontweight="bold",
        color="#222222"
    )

ax2.set_yticks(y2)
ax2.set_yticklabels(labels_prio, fontsize=9.5)
ax2.set_xlabel("Frequência Relativa (%)", fontsize=10, fontweight="bold", labelpad=8)
ax2.set_title(
    f"(B) Prioridades Funcionais no Aplicativo Dedicado (n = {n_prio})",
    fontsize=11,
    fontweight="bold",
    pad=12,
    color="#0E6655"
)
ax2.set_xlim(0, 95)
ax2.xaxis.set_major_formatter(mtick.PercentFormatter(100, decimals=0))
ax2.grid(axis="x", linestyle="--", alpha=0.5, zorder=0)
ax2.set_ylim(-0.6, len(labels_prio) - 0.4)

fig.suptitle(
    "Diagnóstico da Pesquisa de Campo com Usuários de Transporte Coletivo de Araraquara",
    fontsize=12.5,
    fontweight="bold",
    y=0.98,
    color="#111111"
)

plt.tight_layout(rect=[0, 0, 1, 0.94])
fig.savefig(OUTPUT_PNG, dpi=300, bbox_inches="tight")
plt.close(fig)

print(f"[OK] Gráfico atualizado com sucesso em: {OUTPUT_PNG.resolve()}")
