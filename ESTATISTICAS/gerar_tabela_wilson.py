import csv
import math
from pathlib import Path
from collections import Counter

csv_path = Path("respostas_questionario.csv")
with open(csv_path, "r", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

def wilson(k, n, z=1.959964):
    if n == 0:
        return 0, 0, 0
    p = k / n
    denom = 1 + (z**2) / n
    center = (p + (z**2) / (2 * n)) / denom
    half = (z / denom) * math.sqrt((p * (1 - p) / n) + ((z**2) / (4 * n**2)))
    return p, max(0.0, center - half), min(1.0, center + half)

# Prepare all sections
print("=== INDICADORES CONSOLIDADOS ===")
# 1. Perfil Geral
n_total = len(rows) # 35
# Frequencia
freq_c = Counter(r["Você utiliza o transporte público coletivo em Araraquara?  "].strip() for r in rows)
# Motivo
mot_c = Counter(r["Qual o principal motivo do deslocamento? "].strip() for r in rows)
# Canal
canal_c = Counter(r[" Como você costuma consultar os horários e itinerários das linhas?  "].strip() for r in rows)
# Migracao Google Maps
mapas_c = Counter(r["Se os horários das linhas de Araraquara estivessem disponíveis diretamente em aplicativos de navegação como Google Maps ou Apple Mapas, você preferiria usá-los?  "].strip() for r in rows)

# 2. Cittamobi n=28
citta_rows = [r for r in rows if r["Se utiliza ou já utilizou o Cittamobi, qual a confiabilidade das informações mostradas?"].strip()]
n_citta = len(citta_rows) # 28
conf_c = Counter(int(r["Se utiliza ou já utilizou o Cittamobi, qual a confiabilidade das informações mostradas?"].strip()) for r in citta_rows)

inc_items = []
for r in citta_rows:
    raw = r["Em relação ao uso do Cittamobi, quais dos seguintes fatores incomodam você?"].strip()
    for it in [x.strip() for x in raw.split(",") if x.strip()]:
        inc_items.append(it)
inc_c = Counter(inc_items)

# 3. Prioridades n=35
prio_items = []
for r in rows:
    raw = r["Em um aplicativo dedicado de ônibus, o que é mais prioritário para você em campo?"].strip()
    for it in [x.strip() for x in raw.split(",") if x.strip()]:
        prio_items.append(it)
prio_c = Counter(prio_items)

table_data = []

def add_row(categoria, variavel, k, n):
    p, low, high = wilson(k, n)
    table_data.append({
        "categoria": categoria,
        "variavel": variavel,
        "k": k,
        "n": n,
        "pct": p * 100,
        "low": low * 100,
        "high": high * 100
    })

# Popular tabela
# Categoria 1: Perfil de Uso e Consulta (n=35)
add_row("Perfil e Deslocamento (N=35)", "Uso diário / semanal do transporte coletivo", freq_c["Sim, diariamente/semanalmente"], n_total)
add_row("Perfil e Deslocamento (N=35)", "Uso esporádico do transporte coletivo", freq_c["Sim, esporadicamente"], n_total)
add_row("Perfil e Deslocamento (N=35)", "Motivo: Estudo", mot_c["Estudo"], n_total)
add_row("Perfil e Deslocamento (N=35)", "Motivo: Trabalho", mot_c["Trabalho"], n_total)
add_row("Perfil e Deslocamento (N=35)", "Motivo: Trabalho, estudo e outras necessidades", mot_c["Trabalho, estudo e outras necessidades eventuais"], n_total)
add_row("Perfil e Deslocamento (N=35)", "Consulta via Site da Novocard", canal_c["Site da Novocard"], n_total)
add_row("Perfil e Deslocamento (N=35)", "Consulta via Aplicativo Cittamobi", canal_c["Aplicativo Cittamobi"], n_total)
add_row("Perfil e Deslocamento (N=35)", "Não consulta / Pergunta no ponto/terminal", canal_c["Não consulto / pergunto no ponto ou terminal"], n_total)
add_row("Perfil e Deslocamento (N=35)", "Consulta via Moovit", canal_c["moovit"], n_total)

# Categoria 2: Aderência a Plataformas de Mapas (n=35)
add_row("Aderência a Navegadores (N=35)", "Preferiria horários no Google Maps / Apple Mapas", mapas_c["Sim, preferiria"], n_total)
add_row("Aderência a Navegadores (N=35)", "Indiferente quanto à plataforma", mapas_c["Indiferente"], n_total)
add_row("Aderência a Navegadores (N=35)", "Prefere aplicativo exclusivo", mapas_c["Não, prefiro um aplicativo exclusivo"], n_total)

# Categoria 3: Avaliação Cittamobi (n=28)
add_row("Avaliação Cittamobi (n=28)", "Confiabilidade Baixa (Notas 1 ou 2 de 5)", conf_c[1] + conf_c[2], n_citta)
add_row("Avaliação Cittamobi (n=28)", "Confiabilidade Regular/Neutra (Nota 3 de 5)", conf_c[3], n_citta)
add_row("Avaliação Cittamobi (n=28)", "Confiabilidade Boa/Alta (Nota 4 de 5)", conf_c[4], n_citta)
add_row("Avaliação Cittamobi (n=28)", "Confiabilidade Excelente (Nota 5 de 5)", conf_c[5], n_citta)

# Categoria 4: Fatores de Incômodo Cittamobi (n=28)
add_row("Incômodo Cittamobi (n=28)", "Excesso de anúncios e pop-ups na navegação", inc_c["Excesso de anúncios e pop-ups durante a navegação"], n_citta)
add_row("Incômodo Cittamobi (n=28)", "Cobrança de assinatura para remover anúncios", inc_c["Cobrança de assinatura para remover publicidade"], n_citta)
add_row("Incômodo Cittamobi (n=28)", "Dificuldade para achar paradas e rotas no mapa", inc_c["Dificuldade para encontrar paradas e itinerários no mapa"], n_citta)
add_row("Incômodo Cittamobi (n=28)", "Consumo de dados móveis / lentidão na rua", inc_c["Consumo de dados móveis / lentidão para abrir na rua"], n_citta)
add_row("Incômodo Cittamobi (n=28)", "Outros: Nada me incomoda", inc_c["Nada me incomoda no aplicativo"], n_citta)
add_row("Incômodo Cittamobi (n=28)", "Outros: Falta de eficácia nos horários", inc_c["Falta de eficácia nos horários dos ônibus"], n_citta)

# Categoria 5: Prioridades App Dedicado (n=35)
add_row("Prioridades App Dedicado (N=35)", "Abrir direto no mapa sem login (< 3 segundos)", prio_c["Abrir direto no mapa sem login em menos de 3 segundos"], n_total)
add_row("Prioridades App Dedicado (N=35)", "Rota precisa combinando caminhada + ônibus", prio_c["Rota precisa combinando caminhada + ônibus"], n_total)
add_row("Prioridades App Dedicado (N=35)", "Interface limpa e sem anúncios", prio_c["Interface limpa e sem anúncios"], n_total)
add_row("Prioridades App Dedicado (N=35)", "Baixo consumo de internet móvel", prio_c["Baixo consumo de internet móvel"], n_total)

print("\n--- TABELA EM FORMATO TEXTO ---")
for r in table_data:
    print(f"{r['categoria']:<32} | {r['variavel']:<45} | {r['k']:>2}/{r['n']:<2} | {r['pct']:>5.1f}% | [{r['low']:>4.1f}% - {r['high']:>4.1f}%]")
