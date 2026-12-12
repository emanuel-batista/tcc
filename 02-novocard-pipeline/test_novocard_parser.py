import os
import urllib.request
import urllib.parse
import re
import json
from html import unescape

# Configuração das pastas
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(BASE_DIR, ".."))
RAW_DIR = os.path.join(ROOT_DIR, "shared_files", "raw_html")
PARSED_DIR = os.path.join(ROOT_DIR, "shared_files", "parsed_data")

os.makedirs(RAW_DIR, exist_ok=True)
os.makedirs(PARSED_DIR, exist_ok=True)

test_lines = [
    {"id": "123", "name": "ASSENTAMENTO BELA VISTA"},
    {"id": "124", "name": "ATACADÃO"},
    {"id": "130", "name": "CORUJÃO LESTE"}
]

def fetch_line_html(line_id):
    url = "https://novocardararaquara.com.br/linhas_horarios.php"
    data = urllib.parse.urlencode({
        "linha": line_id,
        "procurar": "Procurar"
    }).encode("utf-8")
    
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
    )
    
    with urllib.request.urlopen(req, timeout=10) as response:
        return response.read().decode("iso-8859-1")

def parse_html_to_json(html_content, route_id, route_name):
    # Regex para obter as divs principais (resiliente à ordem dos atributos class/id)
    div_horarios_match = re.search(r'<div[^>]*id="divhorarios"[^>]*>([\s\S]*?)</div>', html_content)
    div_itinerario_match = re.search(r'<div[^>]*class="linhas_itinerario"[^>]*>([\s\S]*?)</div>', html_content)
    
    schedules = {}
    itineraries = []
    
    if div_horarios_match:
        content = div_horarios_match.group(1)
        paragraphs = re.findall(r'<p[\s\S]*?>([\s\S]*?)</p>', content)
        current_day_type = "UNKNOWN"
        
        for p in paragraphs:
            # Remover tags HTML internas e decodificar entidades HTML (&Uacute;, &Aacute;, &nbsp; etc)
            text = re.sub(r'<[^>]*>', '', p)
            text = unescape(text)
            text = re.sub(r'\s+', ' ', text).strip()
            if not text:
                continue
            
            # Identificar o tipo de dia operacional
            if "DIAS ÚTEIS" in text or "DIAS TEIS" in text:
                current_day_type = "WEEKDAY"
                schedules[current_day_type] = []
            elif "SÁBADOS" in text or "SABADOS" in text:
                current_day_type = "SATURDAY"
                schedules[current_day_type] = []
            elif "DOMINGO" in text or "FERIADO" in text:
                current_day_type = "SUNDAY"
                schedules[current_day_type] = []
            elif "LINHA SEM OPERAÇÃO" in text or "LINHASEM OPERAÇÃO" in text or "LINHASEM OPERAÇO" in text:
                if current_day_type == "UNKNOWN":
                    current_day_type = "WEEKDAY"
                schedules[current_day_type] = [{"direction": "SEM OPERAÇÃO", "times": []}]
            else:
                # Se contém horários (formato HH:MM)
                time_matches = re.findall(r'\d{2}:\d{2}', text)
                if time_matches:
                    # Encontrar a primeira correspondência de horário
                    first_time_match = re.search(r'\d{2}:\d{2}', text)
                    if first_time_match:
                        first_time_idx = first_time_match.start()
                        # Texto antes do primeiro horário representa a rota/direção
                        direction_text = text[:first_time_idx].strip()
                        # Remover pontuação residual do final da direção
                        direction_text = re.sub(r'[\/:-]$', '', direction_text).strip()
                        
                        if current_day_type == "UNKNOWN":
                            current_day_type = "WEEKDAY"
                        if current_day_type not in schedules:
                            schedules[current_day_type] = []
                            
                        schedules[current_day_type].append({
                            "direction": direction_text,
                            "times": time_matches
                        })
    
    if div_itinerario_match:
        content = div_itinerario_match.group(1)
        paragraphs = re.findall(r'<p[\s\S]*?>([\s\S]*?)</p>', content)
        for p in paragraphs:
            text = re.sub(r'<[^>]*>', '', p)
            text = unescape(text)
            text = re.sub(r'\s+', ' ', text).strip()
            if not text or text.upper() in ["ITINERÁRIO", "ITINERARIO"]:
                continue
            
            if ":" in text:
                parts = text.split(":", 1)
                direction = parts[0].strip()
                streets = [s.strip() for s in parts[1].split(",") if s.strip()]
                itineraries.append({
                    "direction": direction,
                    "streets": streets
                })
                
    return {
        "route_id": route_id,
        "route_name": route_name,
        "scraped_at": "2026-05-26T12:00:00Z", # data simulada
        "schedules": schedules,
        "itineraries": itineraries
    }

print("=== INICIANDO VALIDAÇÃO DE PARSING DO NOVOCARD ===")
for line in test_lines:
    print(f"\n[Linha {line['id']}] - {line['name']}")
    try:
        # 1. Fetch
        print(f"  -> Baixando dados brutos...")
        html = fetch_line_html(line["id"])
        
        # Salvar HTML bruto na pasta raw_html (Audit trail)
        raw_path = os.path.join(RAW_DIR, f"{line['id']}.html")
        with open(raw_path, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"  -> HTML bruto salvo em: shared_files/raw_html/{line['id']}.html (Auditoria)")
        
        # 2. Parse
        print(f"  -> Executando regras de parsing...")
        result = parse_html_to_json(html, line["id"], line["name"])
        
        # Salvar JSON estruturado
        parsed_path = os.path.join(PARSED_DIR, f"{line['id']}.json")
        with open(parsed_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        print(f"  -> JSON estruturado salvo em: shared_files/parsed_data/{line['id']}.json")
        
        # 3. Mostrar resumo
        print(f"  -> Resumo do parsing:")
        print(f"     Schedules types parsed: {list(result['schedules'].keys())}")
        for day, runs in result["schedules"].items():
            print(f"       * {day}: {len(runs)} direções encontradas.")
            for r in runs:
                print(f"         - Direção: '{r['direction']}' | Viagens: {len(r['times'])} {r['times'][:3]}...")
        print(f"     Itineraries parsed: {len(result['itineraries'])} direções de ruas encontradas.")
        
    except Exception as e:
        print(f"  [ERRO] Falha ao processar linha {line['id']}: {e}")

print("\n=== VALIDAÇÃO CONCLUÍDA ===")
