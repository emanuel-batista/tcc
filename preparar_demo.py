#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script utilitário para preparar o ambiente de demonstração isolado (Sandbox).
Este script simplifica a base de dados do projeto para fins de apresentação rápida ao vivo,
mantendo apenas 1 linha para cada pipeline e 1 parada pendente no geocodificador.

Pós-apresentação, descarte todas as alterações usando:
    git restore .
    git clean -fd
"""

import os
import sys
import json
import shutil
from pathlib import Path

# Definindo caminhos
BASE_DIR = Path(__file__).resolve().parent
CITTAMOBI_DIR = BASE_DIR / "01-cittamobi-pipeline"
CITTAMOBI_STOPS = CITTAMOBI_DIR / "stops"
CITTAMOBI_CACHE = CITTAMOBI_DIR / "stops_geocoded.json"
CITTAMOBI_PROGRESS = CITTAMOBI_DIR / "progress.json"

SHARED_DIR = BASE_DIR / "shared_files"
SHARED_RAW = SHARED_DIR / "raw_html"
SHARED_PARSED = SHARED_DIR / "parsed_data"
SHARED_SHAPES = SHARED_DIR / "shapes"

GTFS_DIR = BASE_DIR / "03-gtfs-feed"

def main():
    print("=" * 70)
    print("   PREPARANDO AMBIENTE DE DEMONSTRAÇÃO DO TCC (MODO SANDBOX)   ")
    print("=" * 70)
    print("\n[Aviso] Este script irá limpar os arquivos locais gerados para configurar")
    print("o ambiente demo. Como todos os seus dados reais de 166 linhas estão salvos")
    print("no Git, você poderá restaurá-los facilmente pós-apresentação com:")
    print("    git restore .")
    print("    git clean -fd\n")
    
    # Suporte a flag para pular prompt
    skip_prompt = "-y" in sys.argv or "--yes" in sys.argv
    
    if not skip_prompt:
        try:
            confirm = input("Deseja continuar? (s/N): ").strip().lower()
            if confirm != 's':
                print("\nCancelado pelo usuário.")
                return
        except EOFError:
            print("\nPrompt interativo indisponível. Para executar sem confirmação, use a flag -y.")
            return


    # --- 1. PRESERVAR DADOS DEMO EM MEMÓRIA ---
    print("\n[1/4] Preservando arquivos de amostra em memória RAM...")
    
    # Linha VC04 do Cittamobi (stops/0b900d08a2c4.json)
    vc04_json_path = CITTAMOBI_STOPS / "0b900d08a2c4.json"
    if not vc04_json_path.exists():
        print(f"[Erro Crítico] Arquivo de rota VC04 não encontrado em {vc04_json_path}")
        print("Certifique-se de que a pasta '01-cittamobi-pipeline/stops' contém os arquivos.")
        return
        
    try:
        with open(vc04_json_path, "r", encoding="utf-8") as f:
            vc04_data = json.load(f)
        print("  -> Rota VC04 carregada com sucesso.")
    except Exception as e:
        print(f"[Erro] Falha ao carregar Rota VC04: {e}")
        return

    # Cache de Geocodificação (stops_geocoded.json)
    if not CITTAMOBI_CACHE.exists():
        print(f"[Erro Crítico] Cache {CITTAMOBI_CACHE} não encontrado.")
        return
        
    try:
        with open(CITTAMOBI_CACHE, "r", encoding="utf-8") as f:
            real_cache = json.load(f)
        print("  -> Cache de geocodificação original carregado.")
    except Exception as e:
        print(f"[Erro] Falha ao carregar cache original: {e}")
        return

    # Progresso original (progress.json)
    if not CITTAMOBI_PROGRESS.exists():
        print(f"[Erro Crítico] Progresso {CITTAMOBI_PROGRESS} não encontrado.")
        return
        
    try:
        with open(CITTAMOBI_PROGRESS, "r", encoding="utf-8") as f:
            real_progress = json.load(f)
        print("  -> Progresso original carregado.")
    except Exception as e:
        print(f"[Erro] Falha ao carregar progresso original: {e}")
        return

    # Linha 122 do Novocard (raw_html/122.html e parsed_data/122.json)
    html_122_path = SHARED_RAW / "122.html"
    json_122_path = SHARED_PARSED / "122.json"
    
    if not html_122_path.exists() or not json_122_path.exists():
        print(f"[Erro Crítico] Arquivos da Linha 122 Novocard não encontrados em shared_files.")
        return
        
    try:
        html_122_content = html_122_path.read_text(encoding="utf-8")
        with open(json_122_path, "r", encoding="utf-8") as f:
            json_122_content = json.load(f)
        print("  -> Arquivos da linha 122 (Novocard) carregados com sucesso.")
    except Exception as e:
        print(f"[Erro] Falha ao carregar arquivos da linha 122: {e}")
        return

    # --- 2. LIMPEZA COMPLETA DE PASTAS DE TRABALHO ---
    print("\n[2/4] Limpando pastas de dados ativas (eliminando ruídos)...")
    
    # Limpa Cittamobi stops
    if CITTAMOBI_STOPS.exists():
        shutil.rmtree(CITTAMOBI_STOPS)
    CITTAMOBI_STOPS.mkdir(parents=True, exist_ok=True)
    
    # Limpa temp_logs se existirem
    temp_logs_dir = CITTAMOBI_DIR / "temp_logs"
    if temp_logs_dir.exists():
        shutil.rmtree(temp_logs_dir)
        
    # Limpa Cittamobi outputs
    for out in ["stops.json", "progress.json", "stops_geocoded.json", "qualidade_paradas_tcc.png", "relatorio_qualidade.md"]:
        p = CITTAMOBI_DIR / out
        if p.exists():
            p.unlink()

    # Limpa Novocard/n8n raw_html e parsed_data
    if SHARED_RAW.exists():
        shutil.rmtree(SHARED_RAW)
    SHARED_RAW.mkdir(parents=True, exist_ok=True)
    
    if SHARED_PARSED.exists():
        shutil.rmtree(SHARED_PARSED)
    SHARED_PARSED.mkdir(parents=True, exist_ok=True)
    
    # Limpa shapes
    if SHARED_SHAPES.exists():
        shutil.rmtree(SHARED_SHAPES)
    SHARED_SHAPES.mkdir(parents=True, exist_ok=True)

    # Limpa CSVs normalizados e gráficos em shared_files
    for out in ["aggregated_trips.csv", "aggregated_itineraries.csv", "normalized_trips.csv", "normalized_itineraries.csv", "qualidade_scraper_tcc.png"]:
        p = SHARED_DIR / out
        if p.exists():
            p.unlink()

    # Limpa GTFS compilados na pasta 03-gtfs-feed
    for out in ["agency.txt", "calendar.txt", "routes.txt", "trips.txt", "stop_times.txt", "stops.txt", "shapes.txt", "araraquara-gtfs.zip"]:
        p = GTFS_DIR / out
        if p.exists():
            p.unlink()

    print("  -> Limpeza realizada com sucesso.")

    # --- 3. REESCREVER ARQUIVOS SIMPLIFICADOS PARA DEMONSTRAÇÃO ---
    print("\n[3/4] Instalando amostras demo e configurando caches de teste...")
    
    # Escrever Rota VC04
    try:
        with open(vc04_json_path, "w", encoding="utf-8") as f:
            json.dump(vc04_data, f, ensure_ascii=False, indent=2)
        print("  -> Linha demo VC04 salva em '01-cittamobi-pipeline/stops/'.")
    except Exception as e:
        print(f"[Erro] Falha ao gravar Rota VC04: {e}")
        return

    # Escrever progress.json simplificado deixando apenas a rota VC04 (0b900d08a2c4) pendente
    try:
        demo_downloaded = [line for line in real_progress.get("downloaded", []) if line != "0b900d08a2c4"]
        progress_demo = {
            "downloaded": demo_downloaded,
            "sem_pdf": real_progress.get("sem_pdf", [])
        }
        with open(CITTAMOBI_PROGRESS, "w", encoding="utf-8") as f:
            json.dump(progress_demo, f, ensure_ascii=False, indent=2)
        print("  -> progress.json configurado (apenas a rota VC04 pendente para download).")
    except Exception as e:
        print(f"[Erro] Falha ao gravar progress.json: {e}")

    # Montar cache stops_geocoded.json deixando exatamente 1 parada PENDENTE
    try:
        demo_cache = {}
        stops_list = vc04_data.get("stops", [])
        
        # Escolhemos a primeira parada para ficar pendente:
        # "Avenida São Paulo 66, Araraquara - São Paulo, 14801-060, Brasil"
        pending_stop = stops_list[0]["stop_name"]
        
        for stop in stops_list:
            name = stop["stop_name"]
            if name == pending_stop:
                # Omitimos do cache para forçar a consulta dinâmica via Selenium no Maps
                continue
            if name in real_cache:
                demo_cache[name] = real_cache[name]
            else:
                # Caso por alguma razão não esteja no cache, colocamos coordenadas padrão aproximadas de Araraquara
                demo_cache[name] = {
                    "lat": -21.79,
                    "lon": -48.17,
                    "status": "success",
                    "timestamp": 1716800000.0
                }
                
        with open(CITTAMOBI_CACHE, "w", encoding="utf-8") as f:
            json.dump(demo_cache, f, ensure_ascii=False, indent=2)
            
        print(f"  -> Cache stops_geocoded.json configurado.")
        print(f"     * Total de paradas da VC04: {len(stops_list)}")
        print(f"     * Pré-resolvidas no cache: {len(demo_cache)}")
        print(f"     * Pendente de busca (Live Demo): '{pending_stop}'")
    except Exception as e:
        print(f"[Erro] Falha ao configurar cache demo: {e}")

    # Escrever linha 122 Novocard
    try:
        html_122_path.write_text(html_122_content, encoding="utf-8")
        with open(json_122_path, "w", encoding="utf-8") as f:
            json.dump(json_122_content, f, ensure_ascii=False, indent=2)
        print("  -> Arquivos demo da linha 122 salvos em 'shared_files/'.")
    except Exception as e:
        print(f"[Erro] Falha ao escrever linha 122 demo: {e}")
        return

    # --- 4. CONCLUSÃO ---
    print("\n[4/4] Processo de isolamento concluído com sucesso!")
    print("=" * 70)
    print("           SEU PROJETO ESTÁ PRONTO PARA A APRESENTAÇÃO AO VIVO!          ")
    print("=" * 70)
    print("\nEtapas sugeridas para demonstrar ao seu professor:")
    print("1. [Cittamobi Geocoder]: execute 'python 01-cittamobi-pipeline/main.py'")
    print("   -> Mostrará o Selenium abrindo o Maps, buscando apenas 1 parada restante")
    print("      e compilando stops.json / stops.txt instantaneamente.")
    print("2. [DQA Cittamobi Plot]: execute 'python 01-cittamobi-pipeline/analise_qualidade.py'")
    print("   -> Gerará o gráfico científico composto em 1 segundo.")
    print("3. [Novocard Agregador]: execute 'python 02-novocard-pipeline/aggregate_data.py'")
    print("   -> Consolidará apenas a rota 122.")
    print("4. [Monotonicidade & DQA]: execute 'python 02-novocard-pipeline/normalizar_dados.py'")
    print("   -> Rodará o algoritmo de monotonicidade e gerará o gráfico de Wang & Strong.")
    print("5. [Download My Maps Shapes]: execute 'python 02-novocard-pipeline/baixar_mapas.py'")
    print("   -> Baixará o traçado KML da linha 122 em RAM, extrairá os pontos e criará shapes.txt.")
    print("6. [Compilador GTFS]: execute 'python 03-gtfs-feed/compilar_gtfs.py'")
    print("   -> Unificará as paradas geocodificadas e shapes em um ZIP final de demonstração.")
    print("\n" + "#" * 70)
    print("IMPORTANTE: Após o fim da apresentação, para restaurar os seus dados originais,")
    print("abra o terminal na raiz e execute:")
    print("    git restore .")
    print("    git clean -fd")
    print("#" * 70 + "\n")

if __name__ == "__main__":
    main()
