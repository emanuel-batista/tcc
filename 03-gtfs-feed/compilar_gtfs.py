#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Compilador GTFS Automatizado para o Sistema de Transporte de Araraquara-SP.
Trabalho de Conclusão de Curso (TCC) - Emanuel Batista Silva.

Integração com a Base Oficial da Paraty Mobilidade:
1. Filtra paradas contaminadas de sentido oposto utilizando a topologia operacional do XLSX.
2. Determina a direção canônica (direction_id):
   - Inicia com "TERMINAL", "TCI" ou "CENTRO": Sentido IDA (0) (Terminal -> Bairro)
   - Caso contrário: Sentido VOLTA (1) (Bairro -> Terminal/Centro)
3. Faz casamento direcional, semântico e topológico com traçados completos e emendados (spliced).
4. Inclui transfers.txt para baldeações de 60s entre plataformas do TCA.
5. Empacota o feed GTFS canônico em araraquara-gtfs.zip e sincroniza com o 04-otp-engine/.
"""

import os
import re
import csv
import json
import shutil
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import defaultdict, Counter

# Configuração de caminhos
BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
CITTAMOBI_DIR = ROOT_DIR / "01-cittamobi-pipeline"
STOPS_DIR = CITTAMOBI_DIR / "stops"
STOPS_TXT_SRC = BASE_DIR / "stops.txt"
TRANSFERS_TXT_SRC = BASE_DIR / "transfers.txt"
SHAPES_TXT_SRC = ROOT_DIR / "shared_files" / "shapes" / "shapes.txt"
XLSX_PATH = BASE_DIR / "Pontos_Paraty (1).xlsx"
OTP_ENGINE_DIR = ROOT_DIR / "04-otp-engine"

# Caminhos de saída do GTFS
OUTPUT_AGENCY = BASE_DIR / "agency.txt"
OUTPUT_CALENDAR = BASE_DIR / "calendar.txt"
OUTPUT_ROUTES = BASE_DIR / "routes.txt"
OUTPUT_TRIPS = BASE_DIR / "trips.txt"
OUTPUT_STOP_TIMES = BASE_DIR / "stop_times.txt"
OUTPUT_SHAPES = BASE_DIR / "shapes.txt"
OUTPUT_ZIP = BASE_DIR / "araraquara-gtfs.zip"

# Mapeamento canônico entre códigos de linha Paraty/Cittamobi e route_ids da Novocard
LINE_TO_ROUTE_MAP = {
    "VC01": ["166"],
    "VC02": ["136"],
    "VC03": ["165"],
    "VC04": ["156"],
    "VC09": ["137"],
    "VC10": ["125"],
    "VC11": ["134"],
    "VC13": ["135", "139"],
    "VC14": ["151", "154"],
    "VC19": ["147"],
    "VC20": ["122"],
    "VP01": ["157"],
    "VP02": ["162"],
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
    "VP23": ["158"],
    "VP24": ["124"],
    "VP25": ["140"],
    "VP26": ["148"],
    "VP27": ["159"],
    "VP28": ["123"],
    "VP29": ["143"],
}

def load_geocoded_stops():
    """Carrega os IDs de paradas válidos e o mapa stop_id -> stop_code."""
    valid_stops = set()
    stop_id_to_code = {}
    if not STOPS_TXT_SRC.exists():
        print(f"[Erro] stops.txt não encontrado em {STOPS_TXT_SRC}. Rode calibrar_stops_paraty.py primeiro!")
        return valid_stops, stop_id_to_code

    with open(STOPS_TXT_SRC, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            s_id = row["stop_id"]
            valid_stops.add(s_id)
            if row.get("stop_code"):
                stop_id_to_code[s_id] = row["stop_code"]
    
    print(f"[stops.txt] {len(valid_stops)} paradas carregadas com sucesso.")
    return valid_stops, stop_id_to_code

def load_paraty_direction_catalog():
    """Lê a planilha da Paraty e mapeia paradas por linha e sentido operacional."""
    line_dir_stops = defaultdict(lambda: {0: set(), 1: set()})
    if not XLSX_PATH.exists():
        print(f"[Aviso] Planilha Paraty não encontrada em {XLSX_PATH}.")
        return line_dir_stops

    try:
        with zipfile.ZipFile(XLSX_PATH, 'r') as z:
            shared_strings = []
            if 'xl/sharedStrings.xml' in z.namelist():
                ss_root = ET.fromstring(z.read('xl/sharedStrings.xml'))
                ns = {'ns': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
                for si in ss_root.findall('ns:si', ns):
                    text = ''.join([t.text or '' for t in si.findall('.//ns:t', ns)])
                    shared_strings.append(text)
            
            sheet_root = ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
            ns = {'ns': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
            rows = sheet_root.findall('.//ns:row', ns)
            
            for r in rows[1:]:
                vals = []
                for c in r.findall('ns:c', ns):
                    t = c.attrib.get('t')
                    v_elem = c.find('ns:v', ns)
                    v = v_elem.text if v_elem is not None else ''
                    if t == 's' and v.isdigit():
                        val = shared_strings[int(v)]
                    else:
                        val = v
                    vals.append(val)
                if len(vals) >= 9:
                    cod, nome, emp, linha, atend, end, lat, lon, raio = vals[:9]
                    num_l = linha.split(" - ")[0].strip() if " - " in linha else linha.strip()
                    at_upper = atend.strip().upper()
                    d_id = 0 if (at_upper.startswith("TERMINAL") or at_upper.startswith("TCI") or at_upper.startswith("CENTRO")) else 1
                    line_dir_stops[num_l][d_id].add(cod)
                    
        print(f"[Paraty XLSX] {len(line_dir_stops)} linhas indexadas para controle direcional.")
    except Exception as e:
        print(f"[Erro] Falha ao processar XLSX Paraty: {e}")

    return line_dir_stops

def get_premium_route_color(route_short_name):
    """Retorna uma cor hexadecimal baseada no tipo da linha."""
    if route_short_name.startswith("VC"):
        return "16A085"  # Esmeralda escuro
    elif route_short_name.startswith("VP"):
        return "2980B9"  # Azul Safira
    elif route_short_name.startswith("COR"):
        return "8E44AD"  # Roxo Corujão
    return "2C3E50"      # Grafite escuro

def parse_direction_id(headsign):
    """
    Identifica o direction_id baseado na regra canônica da Paraty:
    - Se começa com 'TERMINAL', 'TCI' ou 'CENTRO': Sentido IDA (0) (Terminal -> Bairro)
    - Caso contrário: Sentido VOLTA (1) (Bairro -> Terminal/Centro)
    """
    h_upper = headsign.upper().strip()
    if h_upper.startswith("TERMINAL") or h_upper.startswith("TCI") or h_upper.startswith("CENTRO"):
        return 0
    return 1

def classify_shape_direction(sid):
    """Classifica a orientação direcional de um traçado (IDA=0, VOLTA=1, Indefinido=-1)."""
    s = sid.lower()
    s = re.sub(r'^shape_', '', s)
    s = re.sub(r'^[\d\._\-]+', '', s)
    s = re.sub(r'^sentido_', '', s)
    s = s.strip('_ -')
    
    if s.startswith("tci") or s.startswith("terminal"):
        return 0  # IDA
    if s.endswith("tci") or s.endswith("terminal"):
        return 1  # VOLTA
    if "_terminal" in s or "_tci" in s or "-terminal" in s or "-tci" in s:
        return 1
    if "terminal_" in s or "tci_" in s or "terminal-" in s or "tci-" in s:
        return 0
    return -1

def normalize_text(text):
    """Remove acentos e converte para minúsculas."""
    s = text.lower()
    for src, dst in [('á','a'), ('à','a'), ('â','a'), ('ã','a'), ('é','e'), ('ê','e'), ('í','i'), ('ó','o'), ('ô','o'), ('õ','o'), ('ú','u'), ('ç','c')]:
        s = s.replace(src, dst)
    return s

def load_available_shapes():
    """Carrega os shape_ids e contagem de pontos do arquivo shapes.txt."""
    unique_shape_ids = []
    shape_point_counts = Counter()
    if not SHAPES_TXT_SRC.exists():
        print(f"[Aviso] shapes.txt não encontrado em {SHAPES_TXT_SRC}. Trips serão criados sem formas geográficas.")
        return unique_shape_ids, shape_point_counts

    seen = set()
    with open(SHAPES_TXT_SRC, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            sid = row["shape_id"]
            shape_point_counts[sid] += 1
            if sid not in seen:
                seen.add(sid)
                unique_shape_ids.append(sid)
            
    print(f"[shapes.txt] {len(unique_shape_ids)} traçados geográficos únicos indexados.")
    return unique_shape_ids, shape_point_counts

def match_shape_id(num_linha, headsign, available_shapes, shape_point_counts=None, stops=None):
    """
    Associa o shape_id correspondente com altíssima fidelidade:
    1. Filtra estritamente traçados da mesma linha (Novocard route_id).
    2. Identifica variantes de itinerário (BV, Tipuanas, Vista do Horto, etc.) e utiliza traçados emendados.
    3. Respeita rigorosamente a orientação direcional (IDA vs VOLTA).
    """
    if not available_shapes:
        return ""

    dir_id = parse_direction_id(headsign)
    h_norm = normalize_text(headsign)
    words = set(re.findall(r'[a-z0-9]+', h_norm))

    target_routes = LINE_TO_ROUTE_MAP.get(num_linha, [])

    # Detecção de desvios físicos com base nas paradas servidas
    has_stop_dosualdo = False
    has_stop_darcy = False
    has_stop_horto = False
    if stops:
        for st in stops:
            s_name = normalize_text(st.get("stop_name", ""))
            if "dosualdo" in s_name:
                has_stop_dosualdo = True
            if "darcy" in s_name or "buona" in s_name:
                has_stop_darcy = True
            if any(k in s_name for k in ["horto", "albiero", "sigoli", "ianotti"]):
                has_stop_horto = True

    # 1. LINHA VP06 (VALLE VERDE - 161)
    if num_linha == "VP06" or "161" in target_routes:
        is_bv = ("bv" in words or "buona" in h_norm or has_stop_darcy)
        is_tip = ("tipuanas" in h_norm or "tipuana" in h_norm or has_stop_dosualdo)
        is_vh = ("vh" in words or "horto" in h_norm or has_stop_horto)

        if dir_id == 1:  # VOLTA (Valle Verde -> Terminal)
            if is_bv and is_vh and "shape_161_valle_verde_vh_bv_terminal" in available_shapes:
                return "shape_161_valle_verde_vh_bv_terminal"
            if is_bv and "shape_161_valle_verde_bv_terminal" in available_shapes:
                return "shape_161_valle_verde_bv_terminal"
            if is_tip and "shape_161_valle_verde_tipuanas_terminal" in available_shapes:
                return "shape_161_valle_verde_tipuanas_terminal"
            if is_vh and "shape_161_valle_verde_vh_terminal" in available_shapes:
                return "shape_161_valle_verde_vh_terminal"
            if "shape_161_valle_verde_via_roxo_terminal" in available_shapes:
                return "shape_161_valle_verde_via_roxo_terminal"
        else:  # IDA (Terminal -> Valle Verde)
            if is_bv and "shape_161_terminal_valle_verde_bv" in available_shapes:
                return "shape_161_terminal_valle_verde_bv"
            if is_tip and "shape_161_terminal_valle_verde_tipuanas" in available_shapes:
                return "shape_161_terminal_valle_verde_tipuanas"
            if "shape_161_terminal_valle_verde_-_via_roxo" in available_shapes:
                return "shape_161_terminal_valle_verde_-_via_roxo"

    # 2. LINHA VP01 (SELMI DEI - 157)
    if num_linha == "VP01" or "157" in target_routes:
        if "boa vista" in h_norm:
            if dir_id == 1 and "shape_157_selmi_dei_boa_vista_terminal" in available_shapes:
                return "shape_157_selmi_dei_boa_vista_terminal"
            if dir_id == 0 and "shape_157_terminal_boa_vista_selmi_dei" in available_shapes:
                return "shape_157_terminal_boa_vista_selmi_dei"
        elif "ibira" in h_norm:
            if dir_id == 0 and "shape_157_terminal_selmi_dei_ibiras" in available_shapes:
                return "shape_157_terminal_selmi_dei_ibiras"
        if dir_id == 1 and "shape_157_selm_dei_terminal" in available_shapes:
            return "shape_157_selm_dei_terminal"
        if dir_id == 0 and "shape_157_terminal_selmi_dei" in available_shapes:
            return "shape_157_terminal_selmi_dei"

    # 3. LINHAS VP16 / VP13 (PARQUE SÃO PAULO - 150)
    if num_linha in ["VP16", "VP13"]:
        if "jatoba" in h_norm and "shape_150_terminal_pq_sao_paulo_jatobas" in available_shapes:
            return "shape_150_terminal_pq_sao_paulo_jatobas"
        if ("basalto" in h_norm or " bs" in h_norm) and "shape_150_terminal_pq_sao_paulo_basalto" in available_shapes:
            return "shape_150_terminal_pq_sao_paulo_basalto"
        if dir_id == 0 and "shape_150_terminal_pq_sao_paulo" in available_shapes:
            return "shape_150_terminal_pq_sao_paulo"
        if dir_id == 1 and "shape_150_pq_sao_paulo_terminal" in available_shapes:
            return "shape_150_pq_sao_paulo_terminal"

    # 4. LINHAS VP03 / VP29 (INDAIÁ / IEDA - 143)
    if num_linha in ["VP03", "VP29"]:
        is_mc = ("monte carlo" in h_norm)
        is_sa = ("serra azul" in h_norm)
        is_ieda = ("ieda" in h_norm or "iedda" in h_norm)
        if is_mc:
            if dir_id == 1 and "shape_143_indaia_terminal_via_serra_azul_monte_carlo" in available_shapes:
                return "shape_143_indaia_terminal_via_serra_azul_monte_carlo"
            if dir_id == 0 and "shape_143_terminal_indaia_via_serra_azul_monte_carlo" in available_shapes:
                return "shape_143_terminal_indaia_via_serra_azul_monte_carlo"
        if is_sa:
            if dir_id == 1 and "shape_143_indaia_terminal_via_serra_azul" in available_shapes:
                return "shape_143_indaia_terminal_via_serra_azul"
            if dir_id == 0 and "shape_143_terminal_indaia_via_serra_azul" in available_shapes:
                return "shape_143_terminal_indaia_via_serra_azul"
        if is_ieda:
            if dir_id == 1 and "shape_143_ieda_terminal" in available_shapes:
                return "shape_143_ieda_terminal"
            if dir_id == 0 and "shape_143_terminal_ieda" in available_shapes:
                return "shape_143_terminal_ieda"
        if dir_id == 1 and "shape_143_indaia_terminal" in available_shapes:
            return "shape_143_indaia_terminal"
        if dir_id == 0 and "shape_143_terminal_indaia" in available_shapes:
            return "shape_143_terminal_indaia"

    # 5. LINHA VC02 (CAMPUS VILLE - 136)
    if num_linha == "VC02":
        if "ville" in h_norm or "villes" in h_norm:
            if dir_id == 1 and "shape_136_expresso_campus_terminal_via_campus_ville" in available_shapes:
                return "shape_136_expresso_campus_terminal_via_campus_ville"
            if dir_id == 0 and "shape_136_terminal_expresso_campus_via_campus_ville" in available_shapes:
                return "shape_136_terminal_expresso_campus_via_campus_ville"
        if dir_id == 1 and "shape_136_3_0_-_expresso_campus_-_terminal" in available_shapes:
            return "shape_136_3_0_-_expresso_campus_-_terminal"
        if dir_id == 0 and "shape_136_3_1_-_terminal_-_expresso_campus" in available_shapes:
            return "shape_136_3_1_-_terminal_-_expresso_campus"

    # 6. LINHA VC19 (VICTORIO DE SANTI / MARIA LUIZA - 147)
    if num_linha == "VC19":
        if "dumont" in h_norm or " du" in h_norm:
            if dir_id == 1 and "shape_147_victorio_desanti_terminal_via_dumont" in available_shapes:
                return "shape_147_victorio_desanti_terminal_via_dumont"
            if dir_id == 0 and "shape_147_terminal_victorio_desanti_via_dumont" in available_shapes:
                return "shape_147_terminal_victorio_desanti_via_dumont"
        if "chacara flora" in h_norm and dir_id == 1 and "shape_147_maria_luiza_terminal_via_chacara_flora" in available_shapes:
            return "shape_147_maria_luiza_terminal_via_chacara_flora"
        if dir_id == 1 and "shape_147_7_1_-_maria_luiza_-_vitorio_desanti" in available_shapes:
            return "shape_147_7_1_-_maria_luiza_-_vitorio_desanti"
        if dir_id == 0 and "shape_147_vitorio_desanti_maria_luiza" in available_shapes:
            return "shape_147_vitorio_desanti_maria_luiza"

    # 7. LINHA VP17 (BUENO DE ANDRADA - 126)
    if num_linha == "VP17":
        if "assentamento" in h_norm and "shape_126_terminal_bueno_via_assentamento" in available_shapes:
            return "shape_126_terminal_bueno_via_assentamento"
        if ("chacara flora" in h_norm or "ch flo" in h_norm) and "shape_126_terminal_bueno_de_andrada_via_chacara_flora" in available_shapes:
            return "shape_126_terminal_bueno_de_andrada_via_chacara_flora"
        if dir_id == 0 and "shape_126_terminal_bueno_de_andrada" in available_shapes:
            return "shape_126_terminal_bueno_de_andrada"
        if dir_id == 1 and "shape_126_bueno_de_andrada_terminal" in available_shapes:
            return "shape_126_bueno_de_andrada_terminal"

    # Seleção genérica ponderada para demais linhas
    route_candidates = []
    if target_routes:
        for rid in target_routes:
            for sid in available_shapes:
                if f"shape_{rid}_" in sid:
                    route_candidates.append(sid)

    candidates = route_candidates if route_candidates else list(available_shapes)
    tokens = [t for t in re.split(r'[^a-z0-9]', h_norm) if len(t) > 3 and t not in ["terminal", "sentido", "via", "linha", "unico", "centro"]]

    scored = []
    for cand in candidates:
        cand_lower = cand.lower()
        cand_dir = classify_shape_direction(cand)
        score = 0

        # Bônus de linha correta
        if any(f"shape_{rid}_" in cand for rid in target_routes):
            score += 50

        # Casamento de direção
        if dir_id == cand_dir:
            score += 30
        elif cand_dir == -1:
            score += 5
        else:
            score -= 25

        match_count = sum(1 for tok in tokens if tok in cand_lower)
        score += match_count * 15

        # Penaliza fragmentos minúsculos (< 50 pontos) se não forem solicitados explicitamente
        if shape_point_counts and shape_point_counts.get(cand, 0) < 50:
            if match_count == 0:
                score -= 30

        scored.append((score, cand))

    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[0][1] if scored and scored[0][0] > 0 else ""

def compile_gtfs():
    print("=== INICIANDO COMPILADOR GTFS DE ARARAQUARA-SP ===")
    
    # 1. Carregar paradas geocodificadas e mapeamento
    valid_stops, stop_id_to_code = load_geocoded_stops()
    if not valid_stops:
        return
        
    # 2. Carregar catálogo direcional Paraty XLSX
    line_dir_stops = load_paraty_direction_catalog()
    
    # 3. Carregar shapes e contagem de pontos
    unique_shape_ids, shape_point_counts = load_available_shapes()
    
    # 4. Gerar agency.txt
    print("\n[GTFS] Gerando agency.txt...")
    with open(OUTPUT_AGENCY, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["agency_id", "agency_name", "agency_url", "agency_timezone", "agency_lang", "agency_phone"])
        writer.writerow(["1", "Paraty Mobilidade Araraquara", "https://www.paratymobilidade.com.br/", "America/Sao_Paulo", "pt", "4007-2290"])
        
    # 5. Gerar calendar.txt
    print("[GTFS] Gerando calendar.txt...")
    with open(OUTPUT_CALENDAR, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["service_id", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "start_date", "end_date"])
        writer.writerow(["WEEKDAY", "1", "1", "1", "1", "1", "0", "0", "20260101", "20261231"])
        writer.writerow(["SATURDAY", "0", "0", "0", "0", "0", "1", "0", "20260101", "20261231"])
        writer.writerow(["SUNDAY", "0", "0", "0", "0", "0", "0", "1", "20260101", "20261231"])
        
    # 6. Processar os JSONs das rotas
    if not STOPS_DIR.exists():
        print(f"[Erro] Pasta stops/ não encontrada em {STOPS_DIR}.")
        return
        
    json_files = sorted(list(STOPS_DIR.glob("*.json")))
    print(f"\n[GTFS] Processando {len(json_files)} arquivos JSON de linhas...")
    
    routes = {}
    trips = []
    stop_times = []
    
    total_trips_count = 0
    total_stop_times_count = 0
    cleaned_stops_count = 0
    
    for idx_file, j_file in enumerate(json_files, 1):
        try:
            with open(j_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                
            line_id = data.get("line_id", j_file.stem)
            num_linha = data.get("num_linha", "").strip()
            headsign = data.get("headsign", "").strip()
            stops_raw = data.get("stops", [])
            
            if not num_linha or not stops_raw:
                continue
                
            # Determinar a direção canônica (IDA=0, VOLTA=1)
            direction_id = parse_direction_id(headsign)
            
            # Filtrar paradas contaminadas de sentido oposto
            opp_dir = 1 - direction_id
            opp_exclusive = set()
            if num_linha in line_dir_stops:
                has_both = len(line_dir_stops[num_linha][0]) >= 5 and len(line_dir_stops[num_linha][1]) >= 5
                if has_both:
                    opp_exclusive = line_dir_stops[num_linha][opp_dir] - line_dir_stops[num_linha][direction_id]
                    
            filtered_stops = []
            for st in stops_raw:
                s_id = st.get("stop_id")
                p_code = stop_id_to_code.get(s_id, s_id)
                if p_code in opp_exclusive:
                    cleaned_stops_count += 1
                    continue
                filtered_stops.append(st)
                
            stops_to_process = filtered_stops if len(filtered_stops) >= 2 else stops_raw
            
            # Mapear a rota (agrupada por num_linha)
            route_id = num_linha
            if route_id not in routes:
                routes[route_id] = {
                    "route_id": route_id,
                    "route_short_name": num_linha,
                    "route_long_name": headsign,
                    "route_color": get_premium_route_color(num_linha)
                }
                
            # Identificar número de viagens pelo primeiro ponto com horários
            schedule_times = []
            for st in stops_to_process:
                if st.get("schedule"):
                    schedule_times = st.get("schedule")
                    break
                    
            num_trips = len(schedule_times)
            if num_trips == 0:
                continue
                
            # Casar shape_id correspondente com validação topológica e desvios
            shape_id = match_shape_id(num_linha, headsign, unique_shape_ids, shape_point_counts, stops_to_process)
            
            # Gerar trips e stop_times
            for k in range(num_trips):
                trip_id = f"trip_{line_id}_{k}"
                service_id = "WEEKDAY"
                
                trips.append({
                    "route_id": route_id,
                    "service_id": service_id,
                    "trip_id": trip_id,
                    "trip_headsign": headsign,
                    "direction_id": direction_id,
                    "shape_id": shape_id
                })
                total_trips_count += 1
                
                stop_sequence = 1
                for stop_item in stops_to_process:
                    stop_id = stop_item.get("stop_id")
                    stop_schedule = stop_item.get("schedule", [])
                    
                    if stop_id not in valid_stops:
                        continue
                        
                    time_str = ""
                    if k < len(stop_schedule):
                        time_str = stop_schedule[k].strip()
                    elif stop_schedule:
                        time_str = stop_schedule[-1].strip()
                            
                    if not time_str or not re.match(r'^\d{2}:\d{2}$', time_str):
                        continue
                        
                    gtfs_time = f"{time_str}:00"
                    stop_times.append({
                        "trip_id": trip_id,
                        "arrival_time": gtfs_time,
                        "departure_time": gtfs_time,
                        "stop_id": stop_id,
                        "stop_sequence": stop_sequence
                    })
                    stop_sequence += 1
                    total_stop_times_count += 1
                    
        except Exception as e:
            print(f"  [Erro] Falha ao processar {j_file.name}: {e}")
            
    print(f"\n[Filtro Direcional] Removidas {cleaned_stops_count} ocorrências de paradas contaminadas de sentido oposto.")
    
    # 7. Escrever routes.txt
    print(f"[GTFS] Escrevendo routes.txt em {OUTPUT_ROUTES} ({len(routes)} linhas)...")
    with open(OUTPUT_ROUTES, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["route_id", "agency_id", "route_short_name", "route_long_name", "route_type", "route_color", "route_text_color"])
        writer.writeheader()
        for r_id, r_info in sorted(routes.items()):
            writer.writerow({
                "route_id": r_info["route_id"],
                "agency_id": "1",
                "route_short_name": r_info["route_short_name"],
                "route_long_name": r_info["route_long_name"],
                "route_type": "3",  # Bus
                "route_color": r_info["route_color"],
                "route_text_color": "FFFFFF"
            })
            
    # 8. Escrever trips.txt
    print(f"[GTFS] Escrevendo trips.txt em {OUTPUT_TRIPS} ({total_trips_count} viagens)...")
    with open(OUTPUT_TRIPS, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["route_id", "service_id", "trip_id", "trip_headsign", "direction_id", "shape_id"])
        writer.writeheader()
        writer.writerows(trips)
        
    # 9. Escrever stop_times.txt
    print(f"[GTFS] Escrevendo stop_times.txt em {OUTPUT_STOP_TIMES} ({total_stop_times_count} passagens)...")
    with open(OUTPUT_STOP_TIMES, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"])
        writer.writeheader()
        writer.writerows(stop_times)
        
    # 10. Copiar shapes.txt
    has_shapes = False
    if SHAPES_TXT_SRC.exists():
        try:
            with open(SHAPES_TXT_SRC, "r", encoding="utf-8") as f_src:
                content = f_src.read()
            with open(OUTPUT_SHAPES, "w", encoding="utf-8") as f_dst:
                f_dst.write(content)
            has_shapes = True
        except Exception as e:
            print(f"  [Erro] Falha ao copiar shapes.txt: {e}")
            
    # 11. Empacotar tudo no araraquara-gtfs.zip
    print(f"\n[GTFS] Compactando arquivos no ZIP consolidado: {OUTPUT_ZIP}...")
    gtfs_files = ["agency.txt", "calendar.txt", "routes.txt", "trips.txt", "stops.txt", "stop_times.txt", "transfers.txt"]
    if has_shapes:
        gtfs_files.append("shapes.txt")
        
    try:
        with zipfile.ZipFile(OUTPUT_ZIP, "w", zipfile.ZIP_DEFLATED) as z:
            for gf in gtfs_files:
                file_path = BASE_DIR / gf
                if file_path.exists():
                    z.write(file_path, gf)
                    print(f"  * {gf} adicionado ao ZIP.")
        print(f"\n[OK] Feed GTFS gerado e compactado em:")
        print(f"  -> '{OUTPUT_ZIP}'")
    except Exception as e:
        print(f"[Erro] Falha ao criar arquivo ZIP do GTFS: {e}")
        return

    # 12. Sincronizar automaticamente com o diretório do OpenTripPlanner (04-otp-engine)
    if OTP_ENGINE_DIR.exists():
        otp_gtfs_target = OTP_ENGINE_DIR / "araraquara-gtfs.zip"
        try:
            shutil.copy2(OUTPUT_ZIP, otp_gtfs_target)
            print(f"[OK] Feed GTFS sincronizado com 04-otp-engine:")
            print(f"  -> '{otp_gtfs_target}'")
        except Exception as e:
            print(f"[Aviso] Falha ao copiar GTFS para 04-otp-engine: {e}")

if __name__ == "__main__":
    compile_gtfs()
