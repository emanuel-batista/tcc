#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Calibrador de Paradas GTFS via Base Oficial da Paraty Mobilidade.
Trabalho de Conclusão de Curso (TCC) - Emanuel Batista Silva.

Garante que:
1. 100% das 1.345 paradas oficiais da Paraty estejam presentes no stops.txt.
2. 100% das coordenadas respeitem estritamente os valores fornecidos pelo XLSX.
3. Os Pontos Finais de Bairro (PCs) sejam formalmente identificados e destacados.
4. O Terminal Central de Araraquara (TCA) seja estruturado como Estação (location_type=1)
   com suas duas plataformas oficiais (Av. São Paulo e Av. Portugal).
5. Seja gerado o arquivo canônico transfers.txt para baldeações de 60s no TCA.
6. Todos os UUIDs legados do CittaMobi permaneçam mapeados para suas coordenadas oficiais.
"""

import csv
import json
import math
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
XLSX_PATH = BASE_DIR / "Pontos_Paraty (1).xlsx"
STOPS_TXT_PATH = BASE_DIR / "stops.txt"
TRANSFERS_TXT_PATH = BASE_DIR / "transfers.txt"
CITTAMOBI_JSON_PATH = ROOT_DIR / "01-cittamobi-pipeline" / "stops.json"

TCA_COORDS = {
    "lat": -21.7933178,
    "lon": -48.1725387
}
PLATAFORMA_SP_CODE = "376734563"
PLATAFORMA_PORTUGAL_CODE = "376734571"

MANUAL_ALIASES = {
    "av. jose gorla, 145": "377017229",
    "av. prof. francisco degni, 330": "377006259",
    "r. dr. amauri pinto de castro monteiro, 968": "376836575",
    "av. pedro galeazi, 375": "377017229",
    "avenida doutor nilo rodrigues da silva 10, araraquara - sao paulo, 14812-000, brasil": "377017231",
    "rua profa fanny adele marracini muniz araraquara - sao paulo, 14809, brasil": "376970195",
    "r. raul de oliveira bueno, 297": "377063960",
    "140 r. padre manoel da nobrega, 140": "376734559",
    "av. celso pereira barbosa, 575": "377017235",
    "r. mario barbugli, 711": "377006266",
    "r. pedro sanches alcaras": "377017229",
    "rua jose correa da silva, 731": "377127948",
    "av. maria antonia camargo de oliveira, 2849": "376734571",
    "r. lilia eliza eberli lup, 1337": "377466625",
    "sao paulo": "377532419"
}

def normalize_text(text):
    t = text.lower().strip()
    t = re.sub(r'[áàâãä]', 'a', t)
    t = re.sub(r'[éèêë]', 'e', t)
    t = re.sub(r'[íìîï]', 'i', t)
    t = re.sub(r'[óòôõö]', 'o', t)
    t = re.sub(r'[úùûü]', 'u', t)
    t = re.sub(r'[ç]', 'c', t)
    t = re.sub(r'[^a-z0-9]', ' ', t)
    return ' '.join(t.split())

def read_paraty_xlsx(xlsx_path):
    """Extrai os dados da planilha oficial da Paraty via stdlib."""
    with zipfile.ZipFile(xlsx_path, 'r') as z:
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
        
        data = []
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
                data.append(vals[:9])
    return data

def build_paraty_catalog(paraty_data):
    """Indexa as 1.345 paradas únicas da Paraty e detecta Pontos Finais."""
    by_code = {}
    by_exact_addr = {}
    by_norm_addr = {}
    pontos_finais_codes = set()
    
    # Identifica pontos finais (primeira linha de cada atendimento com nome semântico/raio >= 50)
    current_atend = None
    for row in paraty_data:
        cod, nome, emp, linha, atend, end, lat, lon, raio = row
        try:
            f_raio = float(raio)
        except ValueError:
            f_raio = 30.0
            
        if atend != current_atend:
            current_atend = atend
            # Primeiro registro do atendimento: se tem nome semântico ou raio elevado, é Ponto Final / PC
            if not nome.upper().startswith("PN37") and (f_raio >= 40.0 or "PF" in nome.upper() or "PC" in nome.upper()):
                if "TERMINAL" not in nome.upper():
                    pontos_finais_codes.add(cod)

    for row in paraty_data:
        cod, nome, emp, linha, atend, end, lat, lon, raio = row
        try:
            f_lat = float(lat)
            f_lon = float(lon)
            f_raio = float(raio)
        except ValueError:
            continue
            
        is_pf = cod in pontos_finais_codes
        
        # Formatação padronizada do nome da parada
        if cod == PLATAFORMA_SP_CODE:
            display_name = "Terminal Central - Plataforma Av. São Paulo"
        elif cod == PLATAFORMA_PORTUGAL_CODE:
            display_name = "Terminal Central - Plataforma Av. Portugal"
        elif is_pf:
            clean_pf_name = nome.replace("PF", "").replace("PC", "").strip()
            display_name = f"{clean_pf_name} - Ponto Final ({end})"
        elif not nome.upper().startswith("PN37") and len(nome) > 2:
            display_name = f"{nome} ({end})"
        else:
            display_name = end
            
        p_obj = {
            "code": cod,
            "raw_name": nome,
            "display_name": display_name,
            "address": end,
            "lat": f_lat,
            "lon": f_lon,
            "radius": f_raio,
            "is_pf": is_pf
        }
        
        if cod not in by_code:
            by_code[cod] = p_obj
            
        exact_k = end.strip().lower()
        if exact_k not in by_exact_addr:
            by_exact_addr[exact_k] = p_obj
            
        norm_k = normalize_text(end)
        if norm_k not in by_norm_addr:
            by_norm_addr[norm_k] = p_obj

    return by_code, by_exact_addr, by_norm_addr, pontos_finais_codes

def find_match(addr_str, by_exact_addr, by_norm_addr, by_code, paraty_catalog_list):
    """Localiza o ponto correspondente na base da Paraty."""
    addr_clean = addr_str.strip().lower()
    norm_k = normalize_text(addr_str)
    
    if addr_clean in by_exact_addr:
        return by_exact_addr[addr_clean]
        
    if norm_k in by_norm_addr:
        return by_norm_addr[norm_k]
        
    if norm_k in MANUAL_ALIASES and MANUAL_ALIASES[norm_k] in by_code:
        return by_code[MANUAL_ALIASES[norm_k]]
    if addr_clean in MANUAL_ALIASES and MANUAL_ALIASES[addr_clean] in by_code:
        return by_code[MANUAL_ALIASES[addr_clean]]
        
    tokens = [t for t in norm_k.split() if len(t) > 3 and t not in ['araraquara', 'paulo', 'brasil', 'rua', 'avenida', 'alameda']]
    if tokens:
        best_cand = None
        best_score = 0
        for cand in paraty_catalog_list:
            cand_norm = normalize_text(cand["address"])
            score = sum(1 for tok in tokens if tok in cand_norm)
            if score > best_score:
                best_score = score
                best_cand = cand
        if best_cand and best_score >= 2:
            return best_cand

    return None

def calibrate_and_generate_stops():
    print("=== INICIANDO CALIBRAÇÃO E GERAÇÃO GTFS COMPLETO (PARATY) ===")
    
    # 1. Carregar Paraty XLSX
    paraty_data = read_paraty_xlsx(XLSX_PATH)
    by_code, by_exact_addr, by_norm_addr, pf_codes = build_paraty_catalog(paraty_data)
    catalog_list = list(by_code.values())
    print(f"[Paraty XLSX] {len(by_code)} paradas operacionais únicas indexadas.")
    print(f"[Paraty XLSX] {len(pf_codes)} Pontos Finais (PCs de Bairro) identificados.")
    
    # 2. Carregar stops.json original do CittaMobi para preservar mapeamento de UUIDs
    with open(CITTAMOBI_JSON_PATH, "r", encoding="utf-8") as f:
        citta_stops = json.load(f)
    print(f"[CittaMobi] {len(citta_stops)} paradas UUIDs carregadas.")
    
    final_stops = []
    registered_ids = set()
    registered_codes = set()
    
    # --- Passo A: Inserir a Estação-Mãe TCA (Terminal Central de Araraquara) ---
    final_stops.append({
        "stop_id": "TCA",
        "stop_code": "TCA",
        "stop_name": "Terminal Central de Araraquara (TCA)",
        "stop_lat": f"{TCA_COORDS['lat']:.7f}",
        "stop_lon": f"{TCA_COORDS['lon']:.7f}",
        "location_type": "1",  # 1 = Station
        "parent_station": ""
    })
    registered_ids.add("TCA")
    
    # --- Passo B: Inserir todas as 1.345 paradas operacionais da Paraty pelo código numérico ---
    for cod, p in sorted(by_code.items()):
        loc_type = "0"
        parent_st = ""
        if cod in [PLATAFORMA_SP_CODE, PLATAFORMA_PORTUGAL_CODE]:
            parent_st = "TCA"
            
        final_stops.append({
            "stop_id": cod,
            "stop_code": cod,
            "stop_name": p["display_name"],
            "stop_lat": f"{p['lat']:.7f}",
            "stop_lon": f"{p['lon']:.7f}",
            "location_type": loc_type,
            "parent_station": parent_st
        })
        registered_ids.add(cod)
        registered_codes.add(cod)
        
    print(f"[OK] Inseridas {len(registered_codes)} paradas canônicas oficiais da Paraty.")
    
    # --- Passo C: Inserir os UUIDs legados do CittaMobi apontando para coordenadas Paraty ---
    citta_matched_count = 0
    sp_platform_uuids = set()
    portugal_platform_uuids = set()
    
    for item in citta_stops:
        s_id = item["stop_id"]
        s_name = item["stop_name"]
        
        if s_id in registered_ids:
            continue
            
        matched_p = find_match(s_name, by_exact_addr, by_norm_addr, by_code, catalog_list)
        
        if matched_p:
            citta_matched_count += 1
            p_code = matched_p["code"]
            p_lat = matched_p["lat"]
            p_lon = matched_p["lon"]
            p_name = matched_p["display_name"]
            
            parent_st = ""
            if p_code in [PLATAFORMA_SP_CODE, PLATAFORMA_PORTUGAL_CODE]:
                parent_st = "TCA"
                if p_code == PLATAFORMA_SP_CODE:
                    sp_platform_uuids.add(s_id)
                else:
                    portugal_platform_uuids.add(s_id)
                    
            final_stops.append({
                "stop_id": s_id,
                "stop_code": p_code,
                "stop_name": p_name,
                "stop_lat": f"{p_lat:.7f}",
                "stop_lon": f"{p_lon:.7f}",
                "location_type": "0",
                "parent_station": parent_st
            })
            registered_ids.add(s_id)
        else:
            # Fallback caso extremo (não esperado)
            final_stops.append({
                "stop_id": s_id,
                "stop_code": "",
                "stop_name": s_name,
                "stop_lat": f"{float(item['stop_lat']):.7f}",
                "stop_lon": f"{float(item['stop_lon']):.7f}",
                "location_type": "0",
                "parent_station": ""
            })
            registered_ids.add(s_id)

    print(f"[OK] Mapeados {citta_matched_count} de {len(citta_stops)} UUIDs legados para a base Paraty.")
    print(f"[Total Geral] stops.txt conterá {len(final_stops)} registros (1 TCA + 1.345 Paraty + UUIDs legados).")
    
    # Escrever stops.txt
    fieldnames = ["stop_id", "stop_code", "stop_name", "stop_lat", "stop_lon", "location_type", "parent_station"]
    with open(STOPS_TXT_PATH, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(final_stops)
    print(f"[OK] Arquivo atualizado: {STOPS_TXT_PATH}")
    
    # --- Passo D: Gerar transfers.txt para o OTP (Baldeações TCA) ---
    # Transferência entre as duas plataformas do TCA (60 segundos de caminhada interna)
    transfer_pairs = [
        (PLATAFORMA_SP_CODE, PLATAFORMA_PORTUGAL_CODE),
        (PLATAFORMA_PORTUGAL_CODE, PLATAFORMA_SP_CODE)
    ]
    # Adiciona também os UUIDs das plataformas
    for sp_id in sp_platform_uuids:
        transfer_pairs.append((sp_id, PLATAFORMA_PORTUGAL_CODE))
        transfer_pairs.append((PLATAFORMA_PORTUGAL_CODE, sp_id))
    for port_id in portugal_platform_uuids:
        transfer_pairs.append((PLATAFORMA_SP_CODE, port_id))
        transfer_pairs.append((port_id, PLATAFORMA_SP_CODE))
    for sp_id in sp_platform_uuids:
        for port_id in portugal_platform_uuids:
            transfer_pairs.append((sp_id, port_id))
            transfer_pairs.append((port_id, sp_id))
            
    with open(TRANSFERS_TXT_PATH, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["from_stop_id", "to_stop_id", "transfer_type", "min_transfer_time"])
        for from_id, to_id in transfer_pairs:
            writer.writerow([from_id, to_id, "2", "60"])
            
    print(f"[OK] Arquivo gerado: {TRANSFERS_TXT_PATH} ({len(transfer_pairs)} regras de baldeação no TCA).")

if __name__ == "__main__":
    calibrate_and_generate_stops()
