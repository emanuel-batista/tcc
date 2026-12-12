import csv
import math
from pathlib import Path
from collections import Counter

csv_path = Path("respostas_questionario.csv")
with open(csv_path, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    rows = list(reader)

print(f"Total rows: {len(rows)}")

# Method to compute Wilson score interval
def wilson_score_interval(k, n, confidence=0.95):
    if n == 0:
        return 0, 0, 0
    # z for 95% = 1.959963984540054
    z = 1.959964
    p = k / n
    denom = 1 + (z**2) / n
    centre_adj_p = (p + (z**2) / (2 * n)) / denom
    rad = (z / denom) * math.sqrt((p * (1 - p) / n) + ((z**2) / (4 * n**2)))
    lower = max(0.0, centre_adj_p - rad)
    upper = min(1.0, centre_adj_p + rad)
    return p, lower, upper

print("\n--- Summary of Columns ---")
for col in rows[0].keys():
    print(f"COL: {col}")

# Check Col: "Em relação ao uso do Cittamobi, quais dos seguintes fatores incomodam você?"
col_incomodo = [k for k in rows[0].keys() if "fatores incomodam" in k][0]
incomodo_vals = [r[col_incomodo].strip() for r in rows if r[col_incomodo].strip()]
print(f"\nNon-empty incomodo rows: {len(incomodo_vals)}")

# Let's count individual factors
factors_counter = Counter()
for val in incomodo_vals:
    # Items separated by commas, but beware commas inside options
    # Let's see what unique tokens exist
    items = [x.strip() for x in val.split(",") if x.strip()]
    for item in items:
        factors_counter[item] += 1

print("\nRaw split by comma for incomodo:")
for k, v in factors_counter.most_common():
    print(f"  {k}: {v}")

# Check Col: "Em um aplicativo dedicado de ônibus, o que é mais prioritário para você em campo?"
col_prio = [k for k in rows[0].keys() if "mais prioritário" in k][0]
prio_vals = [r[col_prio].strip() for r in rows if r[col_prio].strip()]
print(f"\nNon-empty prioridade rows: {len(prio_vals)}")
prio_counter = Counter()
for val in prio_vals:
    items = [x.strip() for x in val.split(",") if x.strip()]
    for item in items:
        prio_counter[item] += 1

print("\nRaw split by comma for prioridades:")
for k, v in prio_counter.most_common():
    print(f"  {k}: {v}")
