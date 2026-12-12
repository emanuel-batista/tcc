"""
build_gtfs_from_paraty.py
Compilador GTFS Canônico baseado 100% no arquivo oficial 'Pontos_Paraty (1).xlsx'
e nos traçados geográficos do Google My Maps (Novocard).

Garante:
1. Fonte única da verdade para paradas: 'Pontos_Paraty (1).xlsx' (1.345 paradas oficiais).
2. Itinerários e sequências de paradas oficiais por linha e atendimento.
3. Casamento espacial automático e determinação de shape_id contínuo (sem 'teleporte').
4. Splicing de ramais Novocard nas linhas com desvios.
5. Sincronização direta com 04-otp-engine/araraquara-gtfs.zip.
"""

import csv
import json
import math
import re
import shutil
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict, Counter
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
FEED_DIR = ROOT_DIR / "03-gtfs-feed"
KML_DIR = ROOT_DIR / "shared_files" / "kml"
CITTAMOBI_DIR = ROOT_DIR / "01-cittamobi-pipeline"
XLSX_PATH = FEED_DIR / "Pontos_Paraty (1).xlsx"
OTP_ENGINE_DIR = ROOT_DIR / "04-otp-engine"
SHAPES_OUTPUT_DIR = ROOT_DIR / "shared_files" / "shapes"

SHAPES_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Mapeamento canônico entre códigos de linha Paraty e route_ids da Novocard
LINE_TO_ROUTE_MAP = {
    "VC01": ["166"],
    "VC02": ["136"],
    "VC03": ["165"],
    "VC04": ["156"],
    "VC09": ["137"],
    "VC10": ["125"],
    "VC11": ["134"],
    "VC13": ["VC13"],
    "VC14": ["151", "154"],
    "VC19": ["147"],
    "VC20": ["122"],
    "VP01": ["157"],
    "VP02": ["162", "124"],
    "VP03": ["143"],
    "VP06": ["161"],
    "VP09": ["152"],
    "VP11": ["171"],
    "VP12": ["160"],
    "VP13": ["160", "150"],
    "VP15": ["142"],
    "VP16": ["150"],
    "VP17": ["126"],
    "VP18": ["138"],
    "VP23": ["158", "157"],
    "VP24": ["124"],
    "VP25": ["VP25"],
    "VP26": ["148"],
    "VP27": ["159"],
    "VP28": ["123"],
    "VP29": ["143"],
}

PLATAFORMA_SP_CODE = "377193027"
PLATAFORMA_PORTUGAL_CODE = "376945864"
TCA_COORDS = {"lat": -21.792552, "lon": -48.175825}

def haversine(p1, p2):
    lat1, lon1 = p1
    lat2, lon2 = p2
    R = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
    return 2 * R * math.atan2(math.sqrt(a), math.sqrt(1 - a))

def is_tca_zone(stop_name, lat, lon):
    nu = stop_name.upper()
    if any(k in nu for k in ["TERMINAL", "TCI", "CAMARA", "CÂMARA"]):
        return True
    return haversine((lat, lon), (TCA_COORDS["lat"], TCA_COORDS["lon"])) < 650.0

def normalize_text(text):
    t = text.lower()
    for src, dst in [('á','a'), ('à','a'), ('â','a'), ('ã','a'), ('é','e'), ('ê','e'), ('í','i'), ('ó','o'), ('ô','o'), ('õ','o'), ('ú','u'), ('ç','c')]:
        t = t.replace(src, dst)
    t = re.sub(r'[^a-z0-9]', ' ', t)
    return ' '.join(t.split())

def sanitize_name(name):
    s = name.lower()
    for src, dst in [('á','a'), ('à','a'), ('â','a'), ('ã','a'), ('é','e'), ('ê','e'), ('í','i'), ('ó','o'), ('ô','o'), ('õ','o'), ('ú','u'), ('ç','c')]:
        s = s.replace(src, dst)
    s = re.sub(r'[^a-z0-9_-]', '_', s)
    return re.sub(r'_+', '_', s).strip('_')

def find_closest_index(trunk_pts, pt):
    best_dist = float('inf')
    best_idx = 0
    for i, tp in enumerate(trunk_pts):
        d = haversine(pt, tp)
        if d < best_dist:
            best_dist = d
            best_idx = i
    return best_idx, best_dist

def splice_branch(trunk_pts, branch_pts, max_junction_dist=350.0):
    if not trunk_pts or not branch_pts:
        return list(trunk_pts)

    b_start = branch_pts[0]
    b_end = branch_pts[-1]

    idx_s, dist_s = find_closest_index(trunk_pts, b_start)
    idx_e, dist_e = find_closest_index(trunk_pts, b_end)

    if dist_s > max_junction_dist and dist_e > max_junction_dist:
        return list(trunk_pts)

    if idx_s <= idx_e:
        b_oriented = list(branch_pts)
        idx_enter = idx_s
        idx_exit = idx_e
    else:
        b_oriented = list(reversed(branch_pts))
        idx_enter = idx_e
        idx_exit = idx_s

    spliced = list(trunk_pts[:idx_enter + 1])
    for p in b_oriented:
        if spliced and haversine(spliced[-1], p) < 1.0:
            continue
        spliced.append(p)

    for p in trunk_pts[idx_exit:]:
        if spliced and haversine(spliced[-1], p) < 1.0:
            continue
        spliced.append(p)

    return spliced

# -------------------------------------------------------------
# 1. CARREGAR PARATY XLSX: PARADAS OFICIAIS E ATENDIMENTOS
# -------------------------------------------------------------
def load_paraty_official():
    print("=== LENDO BASE OFICIAL DA PARATY (PONTOS_PARATY.XLSX) ===")
    with zipfile.ZipFile(XLSX_PATH, 'r') as z:
        ss_root = ET.fromstring(z.read('xl/sharedStrings.xml'))
        ns = {'ns': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
        shared_strings = [''.join([t.text or '' for t in si.findall('.//ns:t', ns)]) for si in ss_root.findall('ns:si', ns)]
        sheet_root = ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
        rows = sheet_root.findall('.//ns:row', ns)

        paraty_stops_dict = {}
        lines_catalog = defaultdict(lambda: defaultdict(list))
        lines_long_names = {}

        for r in rows[1:]:
            vals = []
            for c in r.findall('ns:c', ns):
                t = c.attrib.get('t')
                v_elem = c.find('ns:v', ns)
                v = v_elem.text if v_elem is not None else ''
                if t == 's' and v.isdigit(): val = shared_strings[int(v)]
                else: val = v
                vals.append(val)
            if len(vals) >= 9:
                cod, nome, emp, linha, atend, end, lat, lon, raio = vals[:9]
                try:
                    f_lat = float(lat)
                    f_lon = float(lon)
                    parts = linha.split(" - ")
                    num_l = parts[0].strip()
                    long_l = parts[1].strip() if len(parts) > 1 else linha.strip()

                    if num_l == "01":  # Ignora '01 - TESTE'
                        continue

                    lines_long_names[num_l] = long_l

                    if cod not in paraty_stops_dict:
                        sname = nome if not nome.upper().startswith("PN37") else end
                        paraty_stops_dict[cod] = {
                            "stop_id": cod,
                            "stop_code": cod,
                            "stop_name": sname,
                            "address": end,
                            "lat": f_lat,
                            "lon": f_lon
                        }

                    lines_catalog[num_l][atend].append(cod)
                except ValueError:
                    pass

    print(f"[Paraty XLSX] {len(paraty_stops_dict)} paradas físicas únicas indexadas.")
    print(f"[Paraty XLSX] {len(lines_catalog)} linhas operacionais carregadas.")
    return paraty_stops_dict, lines_catalog, lines_long_names

# -------------------------------------------------------------
# 2. CONSTRUÇÃO DO POOL DE SHAPES (KML + SPLICING + LINHAS ESPECIAIS)
# -------------------------------------------------------------
def build_shapes_pool(paraty_stops_dict, lines_catalog):
    print("\n=== CONSTRUINDO POOL DE TRAÇADOS (KML + SPLICING) ===")
    shapes_pool = {}

    # A. Carregar KMLs Novocard
    raw_by_route = defaultdict(dict)
    for kml_file in sorted(KML_DIR.glob("*.kml")):
        route_id = kml_file.stem
        try:
            root = ET.fromstring(kml_file.read_text(encoding='utf-8'))
            for pm in root.iter():
                if pm.tag.endswith('Placemark'):
                    name = "Rota"
                    for c in pm:
                        if c.tag.endswith('name') and c.text:
                            name = c.text.strip()
                            break
                    for ls in pm.iter():
                        if ls.tag.endswith('LineString'):
                            for c in ls:
                                if c.tag.endswith('coordinates') and c.text:
                                    pts = []
                                    for tok in c.text.strip().split():
                                        parts = tok.split(',')
                                        if len(parts) >= 2:
                                            pts.append((float(parts[1]), float(parts[0])))
                                    if len(pts) >= 2:
                                        raw_by_route[route_id][name] = pts
        except Exception as e:
            print(f"Erro lendo {kml_file.name}: {e}")

    # B. Cadastrar formas brutas
    for route_id, shapes_dict in raw_by_route.items():
        for name, coords in shapes_dict.items():
            sid = f"shape_{route_id}_{sanitize_name(name)}"
            shapes_pool[sid] = {'route_id': route_id, 'name': name, 'coords': coords}

    # C. Emendas geométricas (splicing)
    for route_id, shapes_dict in raw_by_route.items():
        by_lower = {k.lower(): coords for k, coords in shapes_dict.items()}
        def get_c(kw):
            for k, c in by_lower.items():
                if kw.lower() in k:
                    return c
            return None

        # Linha 161 (Valle Verde - VP06)
        if route_id == "161":
            t_ida = get_c("terminal / valle verde")
            t_volta = get_c("valle verde via roxo / terminal")
            tip = get_c("tipuanas")
            bv = get_c("buona vitta")
            vh = get_c("horto")
            bv_full = splice_branch(tip, bv, 50.0) if (tip and bv) else None

            if t_volta and tip:
                shapes_pool["shape_161_valle_verde_tipuanas_terminal"] = {'route_id': route_id, 'name': 'Valle Verde Tipuanas Terminal', 'coords': splice_branch(t_volta, tip)}
            if t_ida and tip:
                shapes_pool["shape_161_terminal_valle_verde_tipuanas"] = {'route_id': route_id, 'name': 'Terminal Valle Verde Tipuanas', 'coords': splice_branch(t_ida, tip)}
            if t_volta and bv_full:
                shapes_pool["shape_161_valle_verde_bv_terminal"] = {'route_id': route_id, 'name': 'Valle Verde BV Terminal', 'coords': splice_branch(t_volta, bv_full)}
            if t_ida and bv_full:
                shapes_pool["shape_161_terminal_valle_verde_bv"] = {'route_id': route_id, 'name': 'Terminal Valle Verde BV', 'coords': splice_branch(t_ida, bv_full)}
            if t_volta and vh:
                s_vh = splice_branch(t_volta, vh, 300.0)
                shapes_pool["shape_161_valle_verde_vh_terminal"] = {'route_id': route_id, 'name': 'Valle Verde VH Terminal', 'coords': s_vh}
                if bv_full:
                    shapes_pool["shape_161_valle_verde_vh_bv_terminal"] = {'route_id': route_id, 'name': 'Valle Verde VH BV Terminal', 'coords': splice_branch(s_vh, bv_full)}

        # Linha 157 (Selmi Dei - VP01)
        elif route_id == "157":
            t_ida = get_c("terminal / selmi dei")
            t_volta = get_c("selm dei / terminal")
            bv_ida = get_c("terminal / boa vista")
            bv_volta = get_c("selmi dei / boa vista")
            ibiras = get_c("ibir")

            if t_volta and bv_volta:
                shapes_pool["shape_157_selmi_dei_boa_vista_terminal"] = {'route_id': route_id, 'name': 'Selmi Dei Boa Vista Terminal', 'coords': splice_branch(t_volta, bv_volta)}
            if t_ida and bv_ida:
                shapes_pool["shape_157_terminal_boa_vista_selmi_dei"] = {'route_id': route_id, 'name': 'Terminal Boa Vista Selmi Dei', 'coords': splice_branch(t_ida, bv_ida)}
            if t_ida and ibiras:
                shapes_pool["shape_157_terminal_selmi_dei_ibiras"] = {'route_id': route_id, 'name': 'Terminal Selmi Dei Ibiras', 'coords': splice_branch(t_ida, ibiras)}

        # Linhas 151 e 154 (Sachs / Marka / Rafaela / Atacadão - VC14)
        elif route_id in ["151", "154"]:
            sachs_ida = get_c("tci - sachs")
            sachs_volta = get_c("sachs / tci")
            marka_ida = get_c("tci/marka")
            marka_volta = get_c("marka/tci")
            atacadao = get_c("atacad")
            boa_vista = get_c("boa vista")

            if sachs_volta and atacadao:
                shapes_pool[f"shape_{route_id}_sachs_tci_via_atacadao"] = {'route_id': route_id, 'name': 'Sachs TCI via Atacadao', 'coords': splice_branch(sachs_volta, atacadao)}
            if sachs_ida and atacadao:
                shapes_pool[f"shape_{route_id}_tci_sachs_via_atacadao"] = {'route_id': route_id, 'name': 'TCI Sachs via Atacadao', 'coords': splice_branch(sachs_ida, atacadao)}
            if marka_volta and atacadao:
                shapes_pool[f"shape_{route_id}_marka_tci_via_atacadao"] = {'route_id': route_id, 'name': 'Marka TCI via Atacadao', 'coords': splice_branch(marka_volta, atacadao)}
            if marka_ida and atacadao:
                shapes_pool[f"shape_{route_id}_tci_marka_via_atacadao"] = {'route_id': route_id, 'name': 'TCI Marka via Atacadao', 'coords': splice_branch(marka_ida, atacadao)}
            if sachs_volta and boa_vista:
                shapes_pool[f"shape_{route_id}_sachs_tci_via_boa_vista"] = {'route_id': route_id, 'name': 'Sachs TCI via Boa Vista', 'coords': splice_branch(sachs_volta, boa_vista)}
            if sachs_ida and boa_vista:
                shapes_pool[f"shape_{route_id}_tci_sachs_via_boa_vista"] = {'route_id': route_id, 'name': 'TCI Sachs via Boa Vista', 'coords': splice_branch(sachs_ida, boa_vista)}

        # Linha 143 (Indaiá / Serra Azul / Monte Carlo - VP03)
        elif route_id == "143":
            sa_volta = get_c("indai") and get_c("serra azul")
            sa_ida = get_c("terminal/indai") and get_c("serra azul")
            mc = get_c("monte carlo")
            if sa_volta and mc:
                shapes_pool["shape_143_indaia_terminal_via_serra_azul_monte_carlo"] = {'route_id': route_id, 'name': 'Indaia Terminal Serra Azul Monte Carlo', 'coords': splice_branch(sa_volta, mc)}
            if sa_ida and mc:
                shapes_pool["shape_143_terminal_indaia_via_serra_azul_monte_carlo"] = {'route_id': route_id, 'name': 'Terminal Indaia Serra Azul Monte Carlo', 'coords': splice_branch(sa_ida, mc)}

        # Linha 150 (Pq São Paulo - VP16)
        elif route_id == "150":
            t_ida = get_c("terminal / pq")
            jatobas = get_c("jatob")
            basalto = get_c("basalto")
            if t_ida and jatobas:
                shapes_pool["shape_150_terminal_pq_sao_paulo_jatobas"] = {'route_id': route_id, 'name': 'Terminal Pq Sao Paulo Jatobas', 'coords': splice_branch(t_ida, jatobas)}
            if t_ida and basalto:
                shapes_pool["shape_150_terminal_pq_sao_paulo_basalto"] = {'route_id': route_id, 'name': 'Terminal Pq Sao Paulo Basalto', 'coords': splice_branch(t_ida, basalto)}

        # Linha 147 (Victorio De Santi / Maria Luiza - VC19)
        elif route_id == "147":
            t_ida = get_c("vit")
            t_volta = get_c("7.1")
            dumont = get_c("dumont")
            flora = get_c("flora")
            if t_ida and dumont:
                shapes_pool["shape_147_terminal_victorio_desanti_via_dumont"] = {'route_id': route_id, 'name': 'Terminal Victorio De Santi Dumont', 'coords': splice_branch(t_ida, dumont)}
            if t_volta and dumont:
                shapes_pool["shape_147_victorio_desanti_terminal_via_dumont"] = {'route_id': route_id, 'name': 'Victorio De Santi Terminal Dumont', 'coords': splice_branch(t_volta, dumont)}
            if t_volta and flora:
                shapes_pool["shape_147_maria_luiza_terminal_via_chacara_flora"] = {'route_id': route_id, 'name': 'Maria Luiza Terminal Chacara Flora', 'coords': splice_branch(t_volta, flora)}

    # D. Traçados Canônicos Paraty para linhas sem KML (VP25 e VC13)
    for rid in ["VP25", "VC13"]:
        for atend, stop_codes in lines_catalog[rid].items():
            pts = [(paraty_stops_dict[c]["lat"], paraty_stops_dict[c]["lon"]) for c in stop_codes if c in paraty_stops_dict]
            if len(pts) >= 2:
                sid = f"shape_{rid}_{sanitize_name(atend)}"
                shapes_pool[sid] = {'route_id': rid, 'name': f'{rid} {atend}', 'coords': pts}

    print(f"[OK] Total de {len(shapes_pool)} traçados disponíveis no pool.")
    return shapes_pool

# -------------------------------------------------------------
# 3. COMPILAÇÃO DO FEED GTFS CANÔNICO
# -------------------------------------------------------------
def compile_feed(paraty_stops_dict, lines_catalog, lines_long_names, shapes_pool):
    print("\n=== COMPILANDO GTFS A PARTIR DE PONTOS_PARATY.XLSX ===")

    # 1. stops.txt
    final_stops = []
    final_stops.append({
        "stop_id": "TCA",
        "stop_code": "TCA",
        "stop_name": "Terminal Central de Araraquara (TCA)",
        "stop_lat": f"{TCA_COORDS['lat']:.7f}",
        "stop_lon": f"{TCA_COORDS['lon']:.7f}",
        "location_type": "1",
        "parent_station": ""
    })

    for cod, s in sorted(paraty_stops_dict.items()):
        parent_st = "TCA" if cod in [PLATAFORMA_SP_CODE, PLATAFORMA_PORTUGAL_CODE] else ""
        final_stops.append({
            "stop_id": cod,
            "stop_code": cod,
            "stop_name": s["stop_name"],
            "stop_lat": f"{s['lat']:.7f}",
            "stop_lon": f"{s['lon']:.7f}",
            "location_type": "0",
            "parent_station": parent_st
        })

    fieldnames = ["stop_id", "stop_code", "stop_name", "stop_lat", "stop_lon", "location_type", "parent_station"]
    with open(FEED_DIR / "stops.txt", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(final_stops)
    print(f"[OK] stops.txt gerado com {len(final_stops)} paradas canônicas.")

    # 2. routes.txt
    routes = []
    for num_l, long_name in sorted(lines_long_names.items()):
        color = "16A085" if num_l.startswith("VC") else ("2980B9" if num_l.startswith("VP") else "8E44AD")
        routes.append({
            "route_id": num_l,
            "agency_id": "1",
            "route_short_name": num_l,
            "route_long_name": long_name,
            "route_type": "3",
            "route_color": color,
            "route_text_color": "FFFFFF"
        })

    with open(FEED_DIR / "routes.txt", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["route_id", "agency_id", "route_short_name", "route_long_name", "route_type", "route_color", "route_text_color"])
        w.writeheader()
        w.writerows(routes)
    print(f"[OK] routes.txt gerado com {len(routes)} linhas operacionais.")

    # 3. trips.txt e stop_times.txt
    trips = []
    stop_times = []
    audit_results = []
    used_sids = set()
    trip_counter = 0

    # Carregar horários existentes da pasta 01-cittamobi-pipeline/stops para manter tabela horária real
    citta_schedules = defaultdict(list)
    for p in Path(CITTAMOBI_DIR / "stops").glob("*.json"):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            nl = d.get("num_linha")
            hs = d.get("headsign")
            sched = []
            for st in d.get("stops", []):
                if st.get("schedule"):
                    sched = st.get("schedule")
                    break
            if sched:
                citta_schedules[(nl, normalize_text(hs))] = sched
        except Exception:
            pass

    for num_l in sorted(lines_catalog.keys()):
        for atend, stop_codes in sorted(lines_catalog[num_l].items()):
            if len(stop_codes) < 2:
                continue

            atend_upper = atend.strip().upper()
            dir_id = 0 if (atend_upper.startswith("TERMINAL") or atend_upper.startswith("TCI") or (atend_upper.startswith("CENTRO") and not atend_upper.endswith("TERMINAL"))) else 1

            # Normalização de extremidades:
            # Em viagens de IDA (Terminal -> Bairro), remove paradas de preâmbulo do bairro anteriores à zona TCA
            # Em viagens de VOLTA (Bairro -> Terminal), trunca na zona TCA (elimina retorno ou continuidade indevida para o bairro)
            tca_indices = [
                i for i, c in enumerate(stop_codes)
                if c in paraty_stops_dict and is_tca_zone(
                    paraty_stops_dict[c]["stop_name"],
                    paraty_stops_dict[c]["lat"],
                    paraty_stops_dict[c]["lon"]
                )
            ]
            trimmed_codes = list(stop_codes)
            if dir_id == 0:
                if tca_indices and tca_indices[0] > 0:
                    trimmed_codes = trimmed_codes[tca_indices[0]:]
            else:
                if tca_indices:
                    last_tca = tca_indices[0]
                    for ti in tca_indices:
                        if ti - last_tca <= 3:
                            last_tca = ti
                        else:
                            break
                    trimmed_codes = trimmed_codes[:last_tca + 1]

            if len(trimmed_codes) < 2:
                continue

            stop_codes = trimmed_codes

            # Coordenadas das paradas deste atendimento
            coords_list = [(paraty_stops_dict[c]["lat"], paraty_stops_dict[c]["lon"]) for c in stop_codes if c in paraty_stops_dict]
            if not coords_list:
                continue

            # Candidatos a shape
            target_novocard = LINE_TO_ROUTE_MAP.get(num_l, [])
            candidate_sids = []
            for rid in target_novocard:
                for sid, sdata in shapes_pool.items():
                    if sdata["route_id"] == rid:
                        candidate_sids.append(sid)

            if not candidate_sids:
                candidate_sids = list(shapes_pool.keys())

            # Casamento ótimo
            best_sid = None
            best_score = float("inf")
            best_max_d = float("inf")
            best_avg_d = float("inf")

            h_norm = normalize_text(atend)

            for sid in candidate_sids:
                s_coords = shapes_pool[sid]["coords"]
                if not s_coords:
                    continue

                s_lower = sid.lower()
                # Detecção física da direção do shape em relação ao Terminal Central (TCA)
                d_start = haversine(s_coords[0], (TCA_COORDS["lat"], TCA_COORDS["lon"]))
                d_end = haversine(s_coords[-1], (TCA_COORDS["lat"], TCA_COORDS["lon"]))
                if d_start < 800.0 and d_end > 1000.0:
                    cand_dir = 0  # Inicia no TCA e termina no bairro (IDA)
                elif d_end < 800.0 and d_start > 1000.0:
                    cand_dir = 1  # Inicia no bairro e termina no TCA (VOLTA)
                else:
                    cand_dir = -1

                # Desconsidera inter-bairros se o atendimento vai/volta do Terminal
                if ("terminal" in h_norm or "tci" in h_norm) and ("ieda_indaia" in s_lower or "indaia_ieda" in s_lower):
                    continue

                dists = [min(haversine(pt, p) for p in s_coords) for pt in coords_list]
                max_d = max(dists)
                avg_d = sum(dists) / len(dists)

                dir_penalty = 500.0 if (cand_dir != -1 and cand_dir != dir_id) else 0.0

                variant_bonus = 0.0
                for kw in ["monte_carlo", "serra_azul", "tipuanas", "buona_vitta", "bv", "horto", "vh", "boa_vista", "ibiras", "atacadao", "marka", "sachs", "jatobas", "basalto", "dumont", "campus_ville", "santana", "salto_grande"]:
                    if kw in h_norm and kw in s_lower:
                        variant_bonus -= 150.0

                score = max_d + avg_d * 2.0 + dir_penalty + variant_bonus
                if score < best_score:
                    best_score = score
                    best_sid = sid
                    best_max_d = max_d
                    best_avg_d = avg_d

            # Se o traçado do KML da Novocard tiver desvio excessivo (> 350m max ou > 80m avg),
            # gera automaticamente o traçado canônico fiel a partir da sequência oficial da Paraty
            if best_max_d > 350.0 or best_avg_d > 80.0 or best_sid is None:
                canon_sid = f"shape_{num_l}_{sanitize_name(atend)}"
                shapes_pool[canon_sid] = {
                    "route_id": num_l,
                    "name": f"{num_l} {atend} (Canônico Paraty)",
                    "coords": coords_list
                }
                best_sid = canon_sid
                best_max_d = 0.0
                best_avg_d = 0.0

            used_sids.add(best_sid)
            audit_results.append({
                "num_linha": num_l,
                "atend": atend,
                "dir_id": dir_id,
                "shape_id": best_sid,
                "stops_count": len(coords_list),
                "max_dist": best_max_d,
                "avg_dist": best_avg_d
            })

            # Horários: busca nos horários do CittaMobi ou gera grade padrão (6h às 22h a cada 30min)
            sched = citta_schedules.get((num_l, h_norm), [])
            if not sched:
                # Tenta casar por substring
                for (cl, ch), s in citta_schedules.items():
                    if cl == num_l and (h_norm in ch or ch in h_norm):
                        sched = s
                        break
            if not sched:
                sched = [f"{h:02d}:{m:02d}:00" for h in range(6, 22) for m in (0, 30)]

            num_trips = len(sched)
            for k, dep_time in enumerate(sched):
                trip_counter += 1
                trip_id = f"trip_{num_l}_{trip_counter}"
                trips.append({
                    "route_id": num_l,
                    "service_id": "WEEKDAY",
                    "trip_id": trip_id,
                    "trip_headsign": atend,
                    "direction_id": dir_id,
                    "shape_id": best_sid
                })

                # Gera horários proporcionais ao longo do trajeto
                dep_parts = dep_time.split(":")
                base_minutes = int(dep_parts[0]) * 60 + int(dep_parts[1])
                trip_duration = max(15, len(stop_codes) * 1.2)  # ~1.2 min por parada

                for seq, sc in enumerate(stop_codes, 1):
                    frac = (seq - 1) / max(1, len(stop_codes) - 1)
                    cur_m = base_minutes + frac * trip_duration
                    cur_h = int(cur_m // 60) % 24
                    cur_min = int(cur_m % 60)
                    cur_sec = int((cur_m * 60) % 60)
                    time_str = f"{cur_h:02d}:{cur_min:02d}:{cur_sec:02d}"

                    stop_times.append({
                        "trip_id": trip_id,
                        "arrival_time": time_str,
                        "departure_time": time_str,
                        "stop_id": sc,
                        "stop_sequence": seq
                    })

    # Escrever trips.txt
    with open(FEED_DIR / "trips.txt", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["route_id", "service_id", "trip_id", "trip_headsign", "direction_id", "shape_id"])
        w.writeheader()
        w.writerows(trips)
    print(f"[OK] trips.txt gerado com {len(trips)} viagens.")

    # Escrever stop_times.txt
    with open(FEED_DIR / "stop_times.txt", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"])
        w.writeheader()
        w.writerows(stop_times)
    print(f"[OK] stop_times.txt gerado com {len(stop_times)} passagens.")

    # Escrever shapes.txt
    with open(FEED_DIR / "shapes.txt", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["shape_id", "shape_pt_lat", "shape_pt_lon", "shape_pt_sequence"])
        for sid in sorted(used_sids):
            coords = shapes_pool[sid]["coords"]
            for seq, (lat, lon) in enumerate(coords, 1):
                w.writerow([sid, f"{lat:.7f}", f"{lon:.7f}", seq])

    shutil.copyfile(FEED_DIR / "shapes.txt", SHAPES_OUTPUT_DIR / "shapes.txt")
    print(f"[OK] shapes.txt gerado com {len(used_sids)} traçados geográficos únicos.")

    # Empacotar GTFS
    zip_path = FEED_DIR / "araraquara-gtfs.zip"
    gtfs_files = ["agency.txt", "calendar.txt", "routes.txt", "trips.txt", "stops.txt", "stop_times.txt", "shapes.txt", "transfers.txt"]
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for fname in gtfs_files:
            fp = FEED_DIR / fname
            if fp.exists():
                z.write(fp, arcname=fname)

    shutil.copyfile(zip_path, OTP_ENGINE_DIR / "araraquara-gtfs.zip")
    print(f"[OK] GTFS empacotado e sincronizado com {OTP_ENGINE_DIR / 'araraquara-gtfs.zip'}")

    return audit_results

def run():
    paraty_stops_dict, lines_catalog, lines_long_names = load_paraty_official()
    shapes_pool = build_shapes_pool(paraty_stops_dict, lines_catalog)
    audit_results = compile_feed(paraty_stops_dict, lines_catalog, lines_long_names, shapes_pool)

    print("\n" + "="*85)
    print(f"{'LINHA':<6} | {'SENT':<4} | {'MAX DIST':<10} | {'AVG DIST':<10} | {'STATUS':<7} | {'ATENDIMENTO'}")
    print("="*85)

    ok_c = 0
    warn_c = 0
    fail_c = 0

    for a in sorted(audit_results, key=lambda x: (x['num_linha'], x['dir_id'])):
        m_d = a['max_dist']
        a_d = a['avg_dist']
        status = "OK" if m_d < 100 else ("WARN" if m_d < 250 else "FAIL")
        if status == "OK": ok_c += 1
        elif status == "WARN": warn_c += 1
        else: fail_c += 1

        print(f"{a['num_linha']:<6} | {a['dir_id']:<4} | {m_d:6.1f}m    | {a_d:6.1f}m    | {status:<7} | {a['atend'][:40]}")

    total = len(audit_results)
    print("="*85)
    print(f"Total de Atendimentos Auditados: {total}")
    print(f"Atendimentos Perfeitos (< 100m): {ok_c} ({ok_c/total*100:.1f}%)")
    print(f"Atendimentos Bons (< 250m):      {warn_c} ({warn_c/total*100:.1f}%)")
    print(f"Atendimentos com Desvio (> 250m):{fail_c} ({fail_c/total*100:.1f}%)")

if __name__ == "__main__":
    run()
