import csv
import math
from pathlib import Path
from collections import Counter

csv_path = Path("respostas_questionario.csv")
with open(csv_path, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    rows = list(reader)

def wilson(k, n, z=1.959964):
    if n == 0:
        return 0, 0, 0
    p = k / n
    denom = 1 + (z**2) / n
    center = (p + (z**2) / (2 * n)) / denom
    half_width = (z / denom) * math.sqrt((p * (1 - p) / n) + ((z**2) / (4 * n**2)))
    return p, max(0.0, center - half_width), min(1.0, center + half_width)

print("=== DETALHAMENTO DE TODAS AS VARIÁVEIS ===")

for col in rows[0].keys():
    vals = [r[col].strip() for r in rows if r[col].strip()]
    print(f"\n--- Coluna: {col} (Respostas válidas: {len(vals)}) ---")
    c = Counter(vals)
    for val, count in c.most_common():
        p, low, high = wilson(count, len(vals))
        print(f"  {val}: {count} ({p*100:.1f}%) [IC 95%: {low*100:.1f}% - {high*100:.1f}%]")

print("\n=== FATORES DE INCÔMODO NO CITTAMOBI (n=28) ===")
col_inc = [k for k in rows[0].keys() if "fatores incomodam" in k][0]
inc_rows = [r[col_inc].strip() for r in rows if r[col_inc].strip()]
inc_counter = Counter()
for r in inc_rows:
    for item in [x.strip() for x in r.split(",") if x.strip()]:
        inc_counter[item] += 1

n_inc = len(inc_rows) # 28
for item, count in inc_counter.most_common():
    p, low, high = wilson(count, n_inc)
    print(f"  {item}: {count}/{n_inc} ({p*100:.1f}%) [IC 95%: {low*100:.1f}% - {high*100:.1f}%]")

print("\n=== PRIORIDADES FUNCIONAIS NO APP DEDICADO (n=35) ===")
col_prio = [k for k in rows[0].keys() if "mais prioritário" in k][0]
prio_rows = [r[col_prio].strip() for r in rows if r[col_prio].strip()]
prio_counter = Counter()
for r in prio_rows:
    for item in [x.strip() for x in r.split(",") if x.strip()]:
        prio_counter[item] += 1

n_prio = len(prio_rows) # 35
for item, count in prio_counter.most_common():
    p, low, high = wilson(count, n_prio)
    print(f"  {item}: {count}/{n_prio} ({p*100:.1f}%) [IC 95%: {low*100:.1f}% - {high*100:.1f}%]")

# Also check confiabilidade das informações mostradas (Likert 1 to 5)
col_conf = [k for k in rows[0].keys() if "confiabilidade" in k][0]
conf_vals = [int(r[col_conf]) for r in rows if r[col_conf].strip()]
print(f"\n=== CONFIABILIDADE CITTAMOBI (n={len(conf_vals)}) ===")
print(f"  Média: {sum(conf_vals)/len(conf_vals):.2f}")
c_conf = Counter(conf_vals)
for val in sorted(c_conf.keys()):
    count = c_conf[val]
    p, low, high = wilson(count, len(conf_vals))
    print(f"  Nota {val}: {count}/{len(conf_vals)} ({p*100:.1f}%) [IC 95%: {low*100:.1f}% - {high*100:.1f}%]")
# Agrupamento: Avaliação Baixa (1-2), Média (3), Alta (4-5)
baixa = sum(c_conf[v] for v in [1, 2])
media = c_conf[3]
alta = sum(c_conf[v] for v in [4, 5])
for label, cnt in [("Baixa (Notas 1-2)", baixa), ("Neutra/Regular (Nota 3)", media), ("Boa/Alta (Notas 4-5)", alta)]:
    p, low, high = wilson(cnt, len(conf_vals))
    print(f"  {label}: {cnt}/{len(conf_vals)} ({p*100:.1f}%) [IC 95%: {low*100:.1f}% - {high*100:.1f}%]")
