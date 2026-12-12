import os
import re
import csv
import json
import math
import urllib.request
import urllib.error
import zipfile
import io
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import defaultdict

# Configurações de caminhos (dinâmico)
BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
RAW_HTML_DIR = ROOT_DIR / "shared_files" / "raw_html"
KML_CACHE_DIR = ROOT_DIR / "shared_files" / "kml"
OUTPUT_DIR = ROOT_DIR / "shared_files" / "shapes"

KML_CACHE_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_SHAPES_TXT = OUTPUT_DIR / "shapes.txt"
OUTPUT_SHAPES_GEOJSON = OUTPUT_DIR / "shapes.geojson"

# Regex para encontrar a URL ou ID do mapa no iframe
MAPS_URL_REGEX = re.compile(r'https://www\.google\.com/maps/d/(?:embed|viewer|u/\d+/embed)\?mid=([a-zA-Z0-9_-]+)')

def extract_mid_from_html(html_path):
    """Lê o arquivo HTML e busca o ID do Google My Maps (mid)"""
    try:
        content = html_path.read_text(encoding='utf-8')
        match = MAPS_URL_REGEX.search(content)
        if match:
            return match.group(1)
    except Exception as e:
        print(f"[Erro] Falha ao ler {html_path.name}: {e}")
    return None

def download_kml(mid, route_id=None):
    """Baixa o arquivo KML/KMZ do Google My Maps ou recupera do cache local."""
    if route_id:
        cache_file = KML_CACHE_DIR / f"{route_id}.kml"
        if cache_file.exists():
            try:
                text = cache_file.read_text(encoding='utf-8')
                if text.strip().startswith('<?xml') or '<kml' in text:
                    return text
            except Exception:
                pass

    url = f"https://www.google.com/maps/d/kml?mid={mid}&forcekml=1"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            data = response.read()
            kml_str = None
            if data.startswith(b'PK\x03\x04'):
                with zipfile.ZipFile(io.BytesIO(data)) as z:
                    kml_files = [f for f in z.namelist() if f.endswith('.kml')]
                    if kml_files:
                        kml_str = z.read(kml_files[0]).decode('utf-8', errors='ignore')
            else:
                kml_str = data.decode('utf-8', errors='ignore')

            if kml_str and route_id:
                cache_file = KML_CACHE_DIR / f"{route_id}.kml"
                cache_file.write_text(kml_str, encoding='utf-8')

            return kml_str
    except urllib.error.URLError as e:
        print(f"  [Erro] Falha de conexão ao baixar mapa mid={mid}: {e}")
        return None
    except Exception as e:
        print(f"  [Erro] Falha inesperada ao baixar mapa mid={mid}: {e}")
        return None

def parse_kml_shapes(kml_text):
    """
    Analisa o KML de forma agnóstica a namespaces XML.
    Retorna uma lista de rotas com coordenadas: [{'name': 'Ida', 'coords': [(lat, lon), ...]}]
    """
    if not kml_text:
        return []
    
    try:
        root = ET.fromstring(kml_text)
    except Exception as e:
        print(f"  [Erro] Falha ao interpretar XML do KML: {e}")
        return []

    shapes = []
    
    for placemark in root.iter():
        if placemark.tag.endswith('Placemark'):
            name = "Rota"
            for child in placemark:
                if child.tag.endswith('name'):
                    name = child.text.strip() if child.text else "Rota"
                    break
            
            for linestring in placemark.iter():
                if linestring.tag.endswith('LineString'):
                    for child in linestring:
                        if child.tag.endswith('coordinates'):
                            coord_text = child.text
                            if not coord_text:
                                continue
                            
                            points = []
                            tokens = coord_text.strip().split()
                            for token in tokens:
                                parts = token.split(',')
                                if len(parts) >= 2:
                                    try:
                                        lon = float(parts[0])
                                        lat = float(parts[1])
                                        points.append((lat, lon))
                                    except ValueError:
                                        continue
                            
                            if points:
                                shapes.append({
                                    'name': name,
                                    'coords': points
                                })
    return shapes

def sanitize_name(name):
    """Sanitiza o nome da rota para compor o shape_id"""
    s = name.lower()
    s = re.sub(r'[áàâã]', 'a', s)
    s = re.sub(r'[éèê]', 'e', s)
    s = re.sub(r'[íìî]', 'i', s)
    s = re.sub(r'[óòôõ]', 'o', s)
    s = re.sub(r'[úùû]', 'u', s)
    s = re.sub(r'ç', 'c', s)
    s = re.sub(r'[^a-z0-9_-]', '_', s)
    s = re.sub(r'_+', '_', s)
    return s.strip('_')

def haversine(p1, p2):
    """Calcula a distância em metros entre duas coordenadas (lat, lon)."""
    lat1, lon1 = p1
    lat2, lon2 = p2
    R = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
    return 2 * R * math.atan2(math.sqrt(a), math.sqrt(1 - a))

def find_closest_index(trunk_pts, pt):
    """Encontra o índice no tronco com menor distância para o ponto dado."""
    best_dist = float('inf')
    best_idx = 0
    for i, tp in enumerate(trunk_pts):
        d = haversine(pt, tp)
        if d < best_dist:
            best_dist = d
            best_idx = i
    return best_idx, best_dist

def splice_branch(trunk_pts, branch_pts, max_junction_dist=200.0):
    """
    Emenda um desvio/ramal (branch_pts) ao traçado tronco (trunk_pts) nos pontos de junção mais próximos.
    Garante conectividade contínua nas esquinas sem quebras geométricas ou 'teleporte'.
    """
    if not trunk_pts or not branch_pts:
        return list(trunk_pts)

    b_start = branch_pts[0]
    b_end = branch_pts[-1]

    idx_s, dist_s = find_closest_index(trunk_pts, b_start)
    idx_e, dist_e = find_closest_index(trunk_pts, b_end)

    if dist_s > max_junction_dist and dist_e > max_junction_dist:
        # Se nenhum ponto de junção está próximo do tronco, não emenda
        return list(trunk_pts)

    # Identifica a orientação de tráfego do ramal
    if idx_s <= idx_e:
        b_oriented = list(branch_pts)
        idx_enter = idx_s
        idx_exit = idx_e
    else:
        b_oriented = list(reversed(branch_pts))
        idx_enter = idx_e
        idx_exit = idx_s

    # Constrói o traçado contínuo:
    # 1. Tronco até o ponto de entrada no ramal
    # 2. Todos os vértices do ramal
    # 3. Tronco a partir do ponto de saída do ramal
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

def generate_spliced_variants(route_id, shapes_list):
    """
    Gera traçados completos e contínuos para viagens variantes de cada linha,
    emendando os ramais descolados ao tronco principal.
    """
    spliced = []
    by_name = {s['name']: s['coords'] for s in shapes_list}

    # Helper para buscar por substring ignorando acentos/maiúsculas
    def find_shape(keyword):
        kw = keyword.lower()
        for name, coords in by_name.items():
            if kw in name.lower():
                return coords
        return None

    # --- LINHA 161 (VALLE VERDE - VP06) ---
    if route_id == "161":
        trunk_ida = find_shape("Terminal / Valle Verde")
        trunk_volta = find_shape("Valle Verde via Roxo / Terminal")
        tip = find_shape("Via Tipuanas")
        bv = find_shape("Via Buona Vitta")
        vh = find_shape("Vista do Horto")

        # Ramal composto Buona Vitta: entra por Tipuanas, faz Buona Vitta e retorna por Tipuanas
        bv_full = None
        if tip and bv:
            bv_full = splice_branch(tip, bv, max_junction_dist=50.0)

        # 1. Tipuanas
        if tip:
            if trunk_volta:
                s = splice_branch(trunk_volta, tip)
                spliced.append({
                    'route_id': route_id,
                    'shape_id': 'shape_161_valle_verde_tipuanas_terminal',
                    'name': 'Valle Verde Tipuanas / Terminal (Spliced)',
                    'coords': s
                })
            if trunk_ida:
                s = splice_branch(trunk_ida, tip)
                spliced.append({
                    'route_id': route_id,
                    'shape_id': 'shape_161_terminal_valle_verde_tipuanas',
                    'name': 'Terminal / Valle Verde Tipuanas (Spliced)',
                    'coords': s
                })

        # 2. Buona Vitta (BV)
        if bv_full:
            if trunk_volta:
                s = splice_branch(trunk_volta, bv_full)
                spliced.append({
                    'route_id': route_id,
                    'shape_id': 'shape_161_valle_verde_bv_terminal',
                    'name': 'Valle Verde BV / Terminal (Spliced)',
                    'coords': s
                })
            if trunk_ida:
                s = splice_branch(trunk_ida, bv_full)
                spliced.append({
                    'route_id': route_id,
                    'shape_id': 'shape_161_terminal_valle_verde_bv',
                    'name': 'Terminal / Valle Verde BV (Spliced)',
                    'coords': s
                })

        # 3. Vista do Horto (VH)
        if vh and trunk_volta:
            s_vh = splice_branch(trunk_volta, vh, max_junction_dist=300.0)
            spliced.append({
                'route_id': route_id,
                'shape_id': 'shape_161_valle_verde_vh_terminal',
                'name': 'Valle Verde VH / Terminal (Spliced)',
                'coords': s_vh
            })

            # Variante que faz Vista do Horto E Buona Vitta em Volta
            if bv_full:
                s_vh_bv = splice_branch(s_vh, bv_full)
                spliced.append({
                    'route_id': route_id,
                    'shape_id': 'shape_161_valle_verde_vh_bv_terminal',
                    'name': 'Valle Verde VH BV / Terminal (Spliced)',
                    'coords': s_vh_bv
                })

    # --- LINHA 157 (SELMI DEI - VP01) ---
    elif route_id == "157":
        trunk_ida = find_shape("Terminal / Selmi Dei")
        trunk_volta = find_shape("Selm Dei / Terminal")
        bv_ida = find_shape("Terminal / Boa Vista")
        bv_volta = find_shape("Selmi Dei / Boa Vista")
        ibiras = find_shape("Ibir")

        if trunk_volta and bv_volta:
            s = splice_branch(trunk_volta, bv_volta)
            spliced.append({
                'route_id': route_id,
                'shape_id': 'shape_157_selmi_dei_boa_vista_terminal',
                'name': 'Selmi Dei Boa Vista / Terminal (Spliced)',
                'coords': s
            })
        if trunk_ida and bv_ida:
            s = splice_branch(trunk_ida, bv_ida)
            spliced.append({
                'route_id': route_id,
                'shape_id': 'shape_157_terminal_boa_vista_selmi_dei',
                'name': 'Terminal / Boa Vista / Selmi Dei (Spliced)',
                'coords': s
            })
        if trunk_ida and ibiras:
            s = splice_branch(trunk_ida, ibiras)
            spliced.append({
                'route_id': route_id,
                'shape_id': 'shape_157_terminal_selmi_dei_ibiras',
                'name': 'Terminal / Selmi Dei Ibiras (Spliced)',
                'coords': s
            })

    # --- LINHA 150 (PARQUE SÃO PAULO - VP16) ---
    elif route_id == "150":
        trunk_ida = find_shape("Terminal / Pq")
        trunk_volta = find_shape("Pq")
        jatobas = find_shape("Jatob")
        basalto = find_shape("BASALTO")

        if trunk_ida and jatobas:
            s = splice_branch(trunk_ida, jatobas)
            spliced.append({
                'route_id': route_id,
                'shape_id': 'shape_150_terminal_pq_sao_paulo_jatobas',
                'name': 'Terminal / Pq Sao Paulo Jatobas (Spliced)',
                'coords': s
            })
        if trunk_ida and basalto:
            s = splice_branch(trunk_ida, basalto)
            spliced.append({
                'route_id': route_id,
                'shape_id': 'shape_150_terminal_pq_sao_paulo_basalto',
                'name': 'Terminal / Pq Sao Paulo Basalto (Spliced)',
                'coords': s
            })

    # --- LINHA 136 (CAMPUS VILLE - VC02) ---
    elif route_id == "136":
        trunk_volta = find_shape("3.0") or find_shape("TERMINAL")
        trunk_ida = find_shape("3.1") or find_shape("EXPRESSO")
        cville = find_shape("Campus Ville")

        if trunk_volta and cville:
            s = splice_branch(trunk_volta, cville)
            spliced.append({
                'route_id': route_id,
                'shape_id': 'shape_136_expresso_campus_terminal_via_campus_ville',
                'name': 'Expresso Campus / Terminal via Campus Ville (Spliced)',
                'coords': s
            })
        if trunk_ida and cville:
            s = splice_branch(trunk_ida, cville)
            spliced.append({
                'route_id': route_id,
                'shape_id': 'shape_136_terminal_expresso_campus_via_campus_ville',
                'name': 'Terminal / Expresso Campus via Campus Ville (Spliced)',
                'coords': s
            })

    # --- LINHA 147 (VICTORIO DE SANTI - VC19) ---
    elif route_id == "147":
        trunk_ida = find_shape("VIT")
        trunk_volta = find_shape("7.1")
        dumont = find_shape("DUMONT")
        ch_flora = find_shape("Flora")

        if trunk_ida and dumont:
            s = splice_branch(trunk_ida, dumont)
            spliced.append({
                'route_id': route_id,
                'shape_id': 'shape_147_terminal_victorio_desanti_via_dumont',
                'name': 'Terminal / Victorio De Santi via Dumont (Spliced)',
                'coords': s
            })
        if trunk_volta and dumont:
            s = splice_branch(trunk_volta, dumont)
            spliced.append({
                'route_id': route_id,
                'shape_id': 'shape_147_victorio_desanti_terminal_via_dumont',
                'name': 'Victorio De Santi / Terminal via Dumont (Spliced)',
                'coords': s
            })
        if trunk_volta and ch_flora:
            s = splice_branch(trunk_volta, ch_flora)
            spliced.append({
                'route_id': route_id,
                'shape_id': 'shape_147_maria_luiza_terminal_via_chacara_flora',
                'name': 'Maria Luiza / Terminal via Chacara Flora (Spliced)',
                'coords': s
            })

    # --- LINHA 143 (INDAIÁ / IEDA - VP03) ---
    elif route_id == "143":
        t_sa_volta = find_shape("Indai") and find_shape("Serra Azul")
        t_sa_ida = find_shape("Terminal/Indai") and find_shape("Serra Azul")
        monte_carlo = find_shape("MONTE CARLO")

        if t_sa_volta and monte_carlo:
            s = splice_branch(t_sa_volta, monte_carlo)
            spliced.append({
                'route_id': route_id,
                'shape_id': 'shape_143_indaia_terminal_via_serra_azul_monte_carlo',
                'name': 'Indaia / Terminal via Serra Azul e Monte Carlo (Spliced)',
                'coords': s
            })
        if t_sa_ida and monte_carlo:
            s = splice_branch(t_sa_ida, monte_carlo)
            spliced.append({
                'route_id': route_id,
                'shape_id': 'shape_143_terminal_indaia_via_serra_azul_monte_carlo',
                'name': 'Terminal / Indaia via Serra Azul e Monte Carlo (Spliced)',
                'coords': s
            })

    return spliced

def run():
    html_files = sorted(list(RAW_HTML_DIR.glob("*.html")))
    print(f"Encontrados {len(html_files)} arquivos HTML em {RAW_HTML_DIR}...")
    
    all_shapes = []
    
    for i, html_file in enumerate(html_files, 1):
        route_id = html_file.stem
        print(f"\n[{i}/{len(html_files)}] Processando Linha ID: {route_id}")
        
        mid = extract_mid_from_html(html_file)
        if not mid:
            print(f"  [Aviso] Nenhum Google Maps mid encontrado no HTML da linha {route_id}.")
            continue
        
        kml_text = download_kml(mid, route_id=route_id)
        if not kml_text:
            continue
            
        shapes = parse_kml_shapes(kml_text)
        print(f"  -> Sucesso! {len(shapes)} traçados geográficos brutos extraídos.")
        
        # Registra formas brutas do KML
        for idx, s in enumerate(shapes):
            name_sanitized = sanitize_name(s['name'])
            shape_id = f"shape_{route_id}_{name_sanitized or idx}"
            all_shapes.append({
                'route_id': route_id,
                'shape_id': shape_id,
                'name': s['name'],
                'coords': s['coords']
            })

        # Gera e emenda formas variantes integradas contínuas
        spliced_variants = generate_spliced_variants(route_id, shapes)
        if spliced_variants:
            print(f"  -> {len(spliced_variants)} variantes emendadas (spliced) geradas com sucesso!")
            all_shapes.extend(spliced_variants)

    if not all_shapes:
        print("\n[Fim] Nenhum dado de traçado geográfico foi extraído.")
        return

    # 1. Gerando shapes.txt no padrão GTFS (compatível com OpenTripPlanner)
    print(f"\nEscrevendo GTFS shapes.txt em {OUTPUT_SHAPES_TXT}...")
    try:
        with open(OUTPUT_SHAPES_TXT, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['shape_id', 'shape_pt_lat', 'shape_pt_lon', 'shape_pt_sequence'])
            
            for s in all_shapes:
                shape_id = s['shape_id']
                for seq, (lat, lon) in enumerate(s['coords'], 1):
                    writer.writerow([shape_id, f"{lat:.7f}", f"{lon:.7f}", seq])
        print(f"[OK] shapes.txt gerado com sucesso! Total de traçados: {len(all_shapes)}")
    except Exception as e:
        print(f"[Erro] Falha ao escrever shapes.txt: {e}")

    # 2. Gerando shapes.geojson para depuração visual simplificada (QGIS, Leaflet, etc.)
    print(f"Escrevendo shapes.geojson em {OUTPUT_SHAPES_GEOJSON}...")
    geojson = {
        "type": "FeatureCollection",
        "features": []
    }
    for s in all_shapes:
        feature = {
            "type": "Feature",
            "properties": {
                "route_id": s['route_id'],
                "shape_id": s['shape_id'],
                "name": s['name'],
                "point_count": len(s['coords'])
            },
            "geometry": {
                "type": "LineString",
                "coordinates": [[lon, lat] for lat, lon in s['coords']]
            }
        }
        geojson["features"].append(feature)
        
    try:
        with open(OUTPUT_SHAPES_GEOJSON, 'w', encoding='utf-8') as f:
            json.dump(geojson, f, ensure_ascii=False, indent=2)
        print(f"[OK] shapes.geojson gerado com sucesso!")
    except Exception as e:
        print(f"[Erro] Falha ao escrever shapes.geojson: {e}")

if __name__ == "__main__":
    run()
