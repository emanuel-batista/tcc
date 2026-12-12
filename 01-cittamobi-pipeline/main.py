#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Módulo de Geocodificação Oficial e Auditoria de Paradas via Google Geocoding API.

Funcionalidades:
- Integração direta com a API oficial do Google Geocoding (sem dependência de Selenium/Navegador)
- Leitura automática da chave GEOCODING_KEY do arquivo .env na raiz do projeto
- Extração de coordenadas pontuais (location.lat/lng) e tipos de precisão (ROOFTOP, GEOMETRIC_CENTER, etc.)
- Cálculo de divergência geodésica em metros (Haversine) contra o centróide do viewport
- Cache incremental com proteção de cota (zero requisições desperdiçadas) e backup automático
- Exportação nos formatos JSON e GTFS stops.txt
"""

import os
import sys
import json
import math
import time
import shutil
import urllib.parse
import urllib.request
import argparse
from pathlib import Path

# Caminhos do projeto (suporta execução de qualquer pasta)
BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
ENV_FILE = ROOT_DIR / ".env"
STOPS_DIR = BASE_DIR / "stops"
CACHE_FILE = BASE_DIR / "stops_geocoded.json"
OUTPUT_JSON = BASE_DIR / "stops.json"
OUTPUT_GTFS = ROOT_DIR / "03-gtfs-feed" / "stops.txt"


def load_env_key():
    """Carrega a chave GEOCODING_KEY do arquivo .env na raiz do projeto ou do ambiente."""
    # 1. Variável de ambiente direta
    key = os.environ.get("GEOCODING_KEY")
    if key and key.strip():
        return key.strip().strip('"').strip("'")

    # 2. Arquivo .env na raiz ou na pasta local
    env_paths = [ENV_FILE, BASE_DIR / ".env"]
    for p in env_paths:
        if p.exists():
            try:
                with open(p, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if not line or line.startswith("#"):
                            continue
                        if line.startswith("GEOCODING_KEY="):
                            val = line.split("=", 1)[1].strip()
                            return val.strip('"').strip("'")
            except Exception as e:
                print(f"  [Aviso] Falha ao ler '{p}': {e}")

    return None


def calculate_haversine_distance(lat1, lon1, lat2, lon2):
    """Calcula a distância geodésica em metros entre dois pares (lat, lon) usando a fórmula de Haversine."""
    if None in (lat1, lon1, lat2, lon2):
        return None
    R = 6371000.0  # Raio médio da Terra em metros
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = math.sin(delta_phi / 2.0) ** 2 + \
        math.cos(phi1) * math.cos(phi2) * (math.sin(delta_lambda / 2.0) ** 2)
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(R * c, 2)


def load_unique_stops():
    """Lê todas as paradas únicas dos arquivos de rotas gerados no diretório stops/"""
    unique_stops = {}  # stop_name -> { "stop_ids": set(), "lat": None, "lon": None, "status": "pending" }
    
    if not STOPS_DIR.exists():
        print(f"[Erro] Diretório {STOPS_DIR} não encontrado.")
        return unique_stops

    json_files = list(STOPS_DIR.glob("*.json"))
    print(f"Lendo {len(json_files)} arquivos de rotas em '{STOPS_DIR}'...")

    for json_file in json_files:
        try:
            with open(json_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            for stop in data.get("stops", []):
                s_id = stop.get("stop_id")
                s_name = stop.get("stop_name")
                
                if not s_name:
                    continue
                
                s_name = s_name.strip()
                if s_name not in unique_stops:
                    unique_stops[s_name] = {
                        "stop_ids": set(),
                        "lat": None,
                        "lon": None,
                        "status": "pending"
                    }
                unique_stops[s_name]["stop_ids"].add(s_id)
        except Exception as e:
            print(f"  [Erro] Falha ao ler {json_file.name}: {e}")

    print(f"Total de {len(unique_stops)} paradas textuais únicas identificadas.")
    return unique_stops


def backup_cache():
    """Cria uma cópia de segurança do cache atual com timestamp para proteção contra perda de dados."""
    if CACHE_FILE.exists():
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        backup_file = BASE_DIR / f"stops_geocoded_backup_{timestamp}.json"
        try:
            shutil.copy2(CACHE_FILE, backup_file)
            print(f"[Backup] Cache salvo com sucesso em '{backup_file.name}'.")
            return backup_file
        except Exception as e:
            print(f"  [Erro] Falha ao criar backup do cache: {e}")
    return None


def load_cache():
    """Carrega o progresso de geocodificação anterior de stops_geocoded.json"""
    if CACHE_FILE.exists():
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                print(f"Carregando cache de geocodificação de '{CACHE_FILE}'...")
                return json.load(f)
        except Exception as e:
            print(f"  [Erro] Falha ao ler o cache: {e}")
    return {}


def save_cache(cache):
    """Salva o progresso de geocodificação atual em stops_geocoded.json"""
    try:
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"  [Erro] Falha ao salvar o cache: {e}")


def query_google_geocoding_api(stop_name, api_key):
    """
    Executa consulta na API oficial Google Maps Geocoding.
    Retorna dicionário estruturado com coordenadas precisas, tipo de precisão e divergência.
    """
    endpoint = "https://maps.googleapis.com/maps/api/geocode/json"
    params = {
        "address": stop_name,
        "key": api_key,
        "region": "br",
        "language": "pt-BR"
    }
    url = f"{endpoint}?{urllib.parse.urlencode(params)}"
    
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "TCC-Araraquara-GTFS-Pipeline/1.0"}
    )
    
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        return {
            "status": "network_error",
            "error": f"Erro de conexão com a API: {e}"
        }

    status = data.get("status")
    
    # 1. Sucesso na busca
    if status == "OK" and data.get("results"):
        result = data["results"][0]
        geom = result.get("geometry", {})
        loc = geom.get("location", {})
        
        pin_lat = loc.get("lat")
        pin_lon = loc.get("lng")
        loc_type = geom.get("location_type", "UNKNOWN")  # ROOFTOP, RANGE_INTERPOLATED, GEOMETRIC_CENTER, APPROXIMATE
        
        # Centróide do viewport fornecido pela API
        vp = geom.get("viewport", {})
        vp_lat, vp_lon = None, None
        if "northeast" in vp and "southwest" in vp:
            vp_lat = (vp["northeast"]["lat"] + vp["southwest"]["lat"]) / 2.0
            vp_lon = (vp["northeast"]["lng"] + vp["southwest"]["lng"]) / 2.0
            
        div_m = None
        if pin_lat is not None and vp_lat is not None:
            div_m = calculate_haversine_distance(pin_lat, pin_lon, vp_lat, vp_lon)
            
        return {
            "status": "success",
            "lat": pin_lat,
            "lon": pin_lon,
            "location_type": loc_type,
            "source": f"api_{loc_type.lower()}",
            "pin_lat": pin_lat,
            "pin_lon": pin_lon,
            "viewport_lat": vp_lat,
            "viewport_lon": vp_lon,
            "divergence_meters": div_m,
            "has_divergence": (div_m is not None and div_m > 5.0),
            "formatted_address": result.get("formatted_address"),
            "place_id": result.get("place_id")
        }
        
    # 2. Nenhum resultado para o endereço
    elif status == "ZERO_RESULTS":
        return {
            "status": "failed",
            "api_status": "ZERO_RESULTS",
            "error": "Endereço não localizado pelo Google Geocoding."
        }
        
    # 3. Erros Críticos de Autenticação ou Cota (Parar Imediatamente)
    elif status in ("OVER_QUERY_LIMIT", "REQUEST_DENIED", "INVALID_REQUEST"):
        error_msg = data.get("error_message", status)
        return {
            "status": "critical_error",
            "api_status": status,
            "error": error_msg
        }
        
    # 4. Outros status da API
    else:
        return {
            "status": "failed",
            "api_status": status,
            "error": data.get("error_message", status)
        }


def geocode_stops(clear_cache_flag=False, reprocess_failed=False, limit=None, run_plot=False, delay_between_calls=0.15):
    # 1. Carrega a chave de API do .env
    api_key = load_env_key()
    if not api_key:
        print("\n" + "="*70)
        print("❌ [ERRO CRÍTICO] Chave de API do Google Geocoding não encontrada!")
        print("Certifique-se de que a variável GEOCODING_KEY está configurada no arquivo:")
        print(f"   {ENV_FILE}")
        print("Exemplo: GEOCODING_KEY=\"AIzaSy...\"")
        print("="*70 + "\n")
        sys.exit(1)

    print(f"[Autenticação] Chave GEOCODING_KEY carregada com sucesso (Tamanho: {len(api_key)} caracteres).")

    # 2. Carrega paradas e cache
    unique_stops = load_unique_stops()
    if not unique_stops:
        print("Nenhuma parada para processar.")
        return

    # Tratamento de Cache
    if clear_cache_flag:
        print("\n[Ação] Limpeza de cache solicitada (--clear-cache).")
        backup_cache()
        cache = {}
        save_cache(cache)
        print("[OK] Cache reiniciado com sucesso após backup.")
    else:
        cache = load_cache()
    
    # Aplica o cache às paradas carregadas
    already_done = 0
    already_failed = 0

    for s_name, data in unique_stops.items():
        if s_name in cache:
            cached_item = cache[s_name]
            data["lat"] = cached_item.get("lat")
            data["lon"] = cached_item.get("lon")
            data["status"] = cached_item.get("status", "success")
            
            if reprocess_failed and data["status"] == "failed":
                data["status"] = "pending"
                continue

            if data["status"] == "success":
                already_done += 1
            elif data["status"] == "failed":
                already_failed += 1

    print(f"Progresso restaurado: {already_done} paradas já geocodificadas, {already_failed} marcadas como falhas.")
    
    pending_stops = [name for name, data in unique_stops.items() if data["status"] == "pending"]
    
    if limit and limit > 0:
        print(f"[Limite de Cota] Processando apenas as primeiras {limit} paradas pendentes.")
        pending_stops = pending_stops[:limit]

    print(f"Total de requisições de API a realizar: {len(pending_stops)} (Cota necessária: {len(pending_stops)}/1000)")
    
    if not pending_stops:
        print("Todas as paradas selecionadas já foram processadas!")
        generate_final_outputs(unique_stops)
        if run_plot:
            trigger_plot()
        return

    # 3. Execução das Consultas via API Oficial
    print("\nIniciando geocodificação via Google Geocoding API...")
    success_count = 0
    fail_count = 0
    
    for i, stop_name in enumerate(pending_stops, 1):
        print(f"[{i}/{len(pending_stops)}] Geocodificando: {stop_name}")
        
        res = query_google_geocoding_api(stop_name, api_key)
        
        # Se ocorrer erro crítico de autenticação ou estouro de cota, aborta imediatamente
        if res.get("status") == "critical_error":
            print("\n" + "!"*70)
            print(f"🚨 [ABORTADO] Erro crítico da Google API: {res.get('api_status')}")
            print(f"Mensagem: {res.get('error')}")
            print("Execução interrompida imediatamente para proteger sua cota.")
            print("!"*70 + "\n")
            save_cache(cache)
            sys.exit(1)
            
        if res.get("status") == "success":
            lat = res["lat"]
            lon = res["lon"]
            loc_type = res["location_type"]
            div_m = res["divergence_meters"]
            
            div_str = f" | Div. Viewport: {div_m:.1f}m" if div_m is not None else ""
            print(f"  -> [SUCESSO - {loc_type}] Lat={lat}, Lon={lon}{div_str}")
            
            unique_stops[stop_name]["lat"] = lat
            unique_stops[stop_name]["lon"] = lon
            unique_stops[stop_name]["status"] = "success"
            
            cache[stop_name] = {
                "lat": lat,
                "lon": lon,
                "status": "success",
                "source": res["source"],
                "location_type": loc_type,
                "pin_lat": res["pin_lat"],
                "pin_lon": res["pin_lon"],
                "viewport_lat": res["viewport_lat"],
                "viewport_lon": res["viewport_lon"],
                "divergence_meters": div_m,
                "has_divergence": res["has_divergence"],
                "formatted_address": res["formatted_address"],
                "place_id": res["place_id"],
                "timestamp": time.time()
            }
            success_count += 1
        else:
            err = res.get("error", "Falha de geocodificação")
            print(f"  -> [FALHA] {err}")
            
            unique_stops[stop_name]["status"] = "failed"
            cache[stop_name] = {
                "lat": None,
                "lon": None,
                "status": "failed",
                "error": err,
                "timestamp": time.time()
            }
            fail_count += 1

        # Salva o progresso a cada parada (garante 100% de persistência mesmo em interrupções)
        save_cache(cache)
        
        # Pequeno intervalo para respeitar taxa da API
        if delay_between_calls > 0:
            time.sleep(delay_between_calls)

    print(f"\n[Concluído] {success_count} paradas obtidas com sucesso, {fail_count} falhas.")

    # 4. Gera saídas finais após a conclusão
    generate_final_outputs(unique_stops)
    if run_plot:
        trigger_plot()


def generate_final_outputs(unique_stops):
    """Gera as saídas estruturadas em formato JSON e GTFS stops.txt de acordo com o padrão"""
    print("\nGerando saídas finais...")
    
    stops_list = []
    for s_name, data in unique_stops.items():
        if data["status"] == "success" and data["lat"] is not None and data["lon"] is not None:
            for s_id in data["stop_ids"]:
                stops_list.append({
                    "stop_id": s_id,
                    "stop_name": s_name,
                    "stop_lat": data["lat"],
                    "stop_lon": data["lon"]
                })

    stops_list.sort(key=lambda x: x["stop_name"])

    # Salva stops.json
    try:
        with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
            json.dump(stops_list, f, ensure_ascii=False, indent=2)
        print(f"[OK] Saída JSON salva em '{OUTPUT_JSON}' ({len(stops_list)} registros).")
    except Exception as e:
        print(f"[Erro] Falha ao salvar '{OUTPUT_JSON}': {e}")

    # Salva stops.txt (Padrão GTFS)
    try:
        OUTPUT_GTFS.parent.mkdir(parents=True, exist_ok=True)
        with open(OUTPUT_GTFS, "w", encoding="utf-8", newline="") as f:
            f.write("stop_id,stop_name,stop_lat,stop_lon\n")
            for item in stops_list:
                name_escaped = f'"{item["stop_name"]}"' if ',' in item["stop_name"] else item["stop_name"]
                f.write(f"{item['stop_id']},{name_escaped},{item['stop_lat']},{item['stop_lon']}\n")
        print(f"[OK] Arquivo GTFS salvo em '{OUTPUT_GTFS}' ({len(stops_list)} linhas).")
    except Exception as e:
        print(f"[Erro] Falha ao salvar '{OUTPUT_GTFS}': {e}")


def trigger_plot():
    """Chama o módulo de geração de gráficos de divergência."""
    try:
        from gerar_grafico_divergencias import gerar_grafico_e_relatorio
        print("\nDisparando geração automática de gráficos de divergência...")
        gerar_grafico_e_relatorio()
    except ImportError:
        print("[Aviso] Módulo 'gerar_grafico_divergencias.py' não encontrado para geração automática.")
    except Exception as e:
        print(f"[Erro] Falha ao gerar gráficos: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Geocodificador Oficial de Paradas via Google Maps Geocoding API"
    )
    parser.add_argument(
        "--clear-cache",
        action="store_true",
        help="Cria backup automático do cache atual e reinicia o processamento de todas as paradas do zero via API."
    )
    parser.add_argument(
        "--reprocess-failed",
        action="store_true",
        help="Tenta consultar novamente apenas as paradas que constam como falhas no cache."
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limita a quantidade de paradas a processar nesta execução (útil para controle estrito de cota)."
    )
    parser.add_argument(
        "--plot",
        action="store_true",
        help="Gera automaticamente os gráficos de divergência e qualidade ao término da execução."
    )
    
    args = parser.parse_args()
    geocode_stops(
        clear_cache_flag=args.clear_cache,
        reprocess_failed=args.reprocess_failed,
        limit=args.limit,
        run_plot=args.plot
    )


if __name__ == "__main__":
    main()
