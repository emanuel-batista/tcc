#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script de Normalização de Dados e Data Quality Assessment (DQA) para o Scraper Novocard.
Versão: Puramente biblioteca padrão (sem dependência de pandas).

Este script higieniza e padroniza as tabelas consolidadas de viagens (aggregated_trips.csv)
e itinerários (aggregated_itineraries.csv), calculando estatísticas científicas de "Antes" e "Depois"
para fundamentação teórica de qualidade de dados no TCC.
"""

import os
import re
import csv
import html

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(BASE_DIR, ".."))
SHARED_DIR = os.path.join(ROOT_DIR, "shared_files")
TRIPS_PATH = os.path.join(SHARED_DIR, "aggregated_trips.csv")
ITIN_PATH = os.path.join(SHARED_DIR, "aggregated_itineraries.csv")

NORMALIZED_TRIPS_PATH = os.path.join(SHARED_DIR, "normalized_trips.csv")
NORMALIZED_ITIN_PATH = os.path.join(SHARED_DIR, "normalized_itineraries.csv")

def check_html_entities_str(val):
    """Detecta se uma string contém entidades HTML ou non-breaking spaces."""
    if not isinstance(val, str) or not val:
        return False
    pattern = re.compile(r'&[a-zA-Z0-9#]+;')
    return bool(pattern.search(val) or '\xa0' in val)

def clean_text(val):
    """
    Decodifica entidades HTML, limpa espaços em branco extras, 
    non-breaking spaces e caracteres de pontuação residuais ao final.
    """
    if not isinstance(val, str) or not val:
        return ""
    
    # 1. Decodificar entidades HTML (ex: &Aacute; -> Á)
    decoded = html.unescape(val)
    
    # 2. Substituir non-breaking spaces (\xa0 ou &nbsp;) e tabulações por espaço normal
    decoded = decoded.replace('\xa0', ' ').replace('\t', ' ')
    
    # 3. Remover espaços extras múltiplos
    cleaned = re.sub(r'\s+', ' ', decoded).strip()
    
    # 4. Remover caracteres residuais de pontuação/separação ao final (como hifens, barras, pontos finais)
    cleaned = re.sub(r'[\/:\-\.]$', '', cleaned).strip()
    
    return cleaned

def parse_time_to_minutes(time_str):
    """Converte um horário HH:MM em minutos a partir da meia-noite."""
    if not isinstance(time_str, str) or not re.match(r'^\d{2}:\d{2}$', time_str):
        return -1
    parts = time_str.split(':')
    return int(parts[0]) * 60 + int(parts[1])

def process_normalization():
    print("=== INICIANDO PIPELINE DE NORMALIZAÇÃO DE DADOS & DQA ===")
    
    if not os.path.exists(TRIPS_PATH) or not os.path.exists(ITIN_PATH):
        print("[Erro] Arquivos CSV consolidados originais não encontrados em 'shared_files/'.")
        return
        
    # --- LEITURA DOS ARQUIVOS ---
    trips_raw = []
    with open(TRIPS_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            trips_raw.append(dict(row))
            
    itin_raw = []
    with open(ITIN_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            itin_raw.append(dict(row))
            
    # --- 1. DQA INICIAL (ANTES DA NORMALIZAÇÃO) ---
    total_trips_raw = len(trips_raw)
    total_itin_raw = len(itin_raw)
    
    missing_dir_trips_raw = sum(1 for r in trips_raw if not r.get('direction'))
    missing_dir_itin_raw = sum(1 for r in itin_raw if not r.get('direction'))
    
    html_trips_raw = sum(1 for r in trips_raw if 
                         check_html_entities_str(r.get('route_name')) or 
                         check_html_entities_str(r.get('service_id')) or 
                         check_html_entities_str(r.get('direction')))
                         
    html_itin_raw = sum(1 for r in itin_raw if 
                        check_html_entities_str(r.get('route_name')) or 
                        check_html_entities_str(r.get('direction')) or 
                        check_html_entities_str(r.get('street_name')))
                        
    time_format_errors = sum(1 for r in trips_raw if 
                             not r.get('departure_time') or 
                             not re.match(r'^\d{2}:\d{2}$', str(r.get('departure_time'))))
                             
    print(f"\n[DQA INICIAL - ANTES]")
    print(f"  * Total de viagens (linhas): {total_trips_raw}")
    print(f"  * Total de trechos de itinerários (linhas): {total_itin_raw}")
    print(f"  * Direções ausentes em viagens: {missing_dir_trips_raw} ({missing_dir_trips_raw/total_trips_raw*100:.2f}%)" if total_trips_raw else "0")
    print(f"  * Direções ausentes em itinerários: {missing_dir_itin_raw} ({missing_dir_itin_raw/total_itin_raw*100:.2f}%)" if total_itin_raw else "0")
    print(f"  * Registros contendo entidades HTML em viagens: {html_trips_raw}")
    print(f"  * Registros contendo entidades HTML em itinerários: {html_itin_raw}")
    print(f"  * Erros de formatação de horários: {time_format_errors}")
    
    # --- 2. EXECUÇÃO DA NORMALIZAÇÃO ---
    
    # Copiar e limpar dados básicos
    trips_clean = []
    for r in trips_raw:
        row = r.copy()
        row['route_name'] = clean_text(row.get('route_name', ''))
        row['direction'] = clean_text(row.get('direction', ''))
        # Mapeamento do service_id
        sid = str(row.get('service_id', '')).strip().upper()
        if sid == 'UNKNOWN' or not sid:
            row['service_id'] = 'WEEKDAY'
        elif sid == 'SUNDAY':
            row['service_id'] = 'SUNDAY'
        elif sid == 'SATURDAY':
            row['service_id'] = 'SATURDAY'
        else:
            row['service_id'] = sid
        row['departure_time'] = str(row.get('departure_time', '')).strip()
        trips_clean.append(row)
        
    itin_clean = []
    for r in itin_raw:
        row = r.copy()
        row['route_name'] = clean_text(row.get('route_name', ''))
        row['direction'] = clean_text(row.get('direction', ''))
        row['street_name'] = clean_text(row.get('street_name', ''))
        itin_clean.append(row)
        
    # Extrair os itinerários mapeados por rota
    route_itineraries = {}
    for r in itin_clean:
        r_id = r.get('route_id')
        d_val = r.get('direction')
        if r_id and d_val:
            if r_id not in route_itineraries:
                route_itineraries[r_id] = []
            if d_val not in route_itineraries[r_id]:
                route_itineraries[r_id].append(d_val)
                
    # Imputação de Direções Vazias em Viagens
    print("\n[Normalização] Executando algoritmo de imputação de direções...")
    
    # Agrupar viagens por (route_id, service_id) mantendo a ordem original
    groups = {}
    for r in trips_clean:
        key = (r['route_id'], r['service_id'])
        if key not in groups:
            groups[key] = []
        groups[key].append(r)
        
    imputed_count = 0
    trips_final = []
    
    for (route_id, service_id), group_rows in groups.items():
        # Identificar blocos de horários consecutivos baseados na ordem de inserção
        blocks = []
        current_block = []
        prev_time_val = -1
        
        for row in group_rows:
            t_str = row['departure_time']
            t_val = parse_time_to_minutes(t_str)
            dir_val = row['direction']
            
            if current_block:
                last_row = current_block[-1]
                # Quebra de bloco se:
                # 1. Há direção explícita diferente no registro atual
                # 2. O horário diminuiu em relação ao anterior (nova coluna de horários)
                if (dir_val != "" and dir_val != last_row['direction']) or (t_val <= prev_time_val and t_val != -1):
                    blocks.append(current_block)
                    current_block = []
                    prev_time_val = -1
                    
            current_block.append(row)
            if t_val != -1:
                prev_time_val = t_val
                
        if current_block:
            blocks.append(current_block)
            
        # Obter direções limpas dos itinerários
        itin_dirs = route_itineraries.get(route_id, [])
        
        # Filtrar blocos válidos (ignorar SEM OPERAÇÃO)
        valid_blocks = [b for b in blocks if b[0]['direction'] != 'SEM OPERAÇÃO']
        
        for b_idx, block in enumerate(blocks):
            if block[0]['direction'] == 'SEM OPERAÇÃO':
                for r in block:
                    trips_final.append(r)
                continue
                
            first_row = block[0]
            current_dir = first_row['direction']
            
            if not current_dir:
                # Tentar associar
                if len(valid_blocks) == 2 and len(itin_dirs) == 2:
                    v_idx = valid_blocks.index(block)
                    assigned_dir = itin_dirs[v_idx]
                    imputed_dir = f"{assigned_dir} (Imputado)"
                else:
                    v_idx = valid_blocks.index(block) if block in valid_blocks else b_idx
                    sentido = "IDA" if v_idx % 2 == 0 else "VOLTA"
                    imputed_dir = f"{sentido} (Estimado)"
                    
                for r in block:
                    r['direction'] = imputed_dir
                    imputed_count += 1
                    
            for r in block:
                trips_final.append(r)
                
    # --- 3. DQA FINAL (DEPOIS DA NORMALIZAÇÃO) ---
    total_trips_final = len(trips_final)
    total_itin_final = len(itin_clean)
    
    missing_dir_trips_final = sum(1 for r in trips_final if not r.get('direction'))
    missing_dir_itin_final = sum(1 for r in itin_clean if not r.get('direction'))
    
    html_trips_final = sum(1 for r in trips_final if 
                           check_html_entities_str(r.get('route_name')) or 
                           check_html_entities_str(r.get('service_id')) or 
                           check_html_entities_str(r.get('direction')))
                           
    html_itin_final = sum(1 for r in itin_clean if 
                          check_html_entities_str(r.get('route_name')) or 
                          check_html_entities_str(r.get('direction')) or 
                          check_html_entities_str(r.get('street_name')))
                          
    time_format_errors_final = sum(1 for r in trips_final if 
                                   not r.get('departure_time') or 
                                   not re.match(r'^\d{2}:\d{2}$', str(r.get('departure_time'))))
                                   
    print(f"\n[DQA FINAL - DEPOIS]")
    print(f"  * Total de viagens (linhas): {total_trips_final}")
    print(f"  * Total de trechos de itinerários (linhas): {total_itin_final}")
    print(f"  * Direções ausentes em viagens: {missing_dir_trips_final} ({missing_dir_trips_final/total_trips_final*100:.2f}%)" if total_trips_final else "0")
    print(f"  * Direções ausentes em itinerários: {missing_dir_itin_final} ({missing_dir_itin_final/total_itin_final*100:.2f}%)" if total_itin_final else "0")
    print(f"  * Registros contendo entidades HTML em viagens: {html_trips_final}")
    print(f"  * Registros contendo entidades HTML em itinerários: {html_itin_final}")
    print(f"  * Erros de formatação de horários: {time_format_errors_final}")
    print(f"  * Direções de viagens imputadas com sucesso: {imputed_count}")
    
    # --- 4. EXPORTAÇÃO DOS ARQUIVOS LIMPOS ---
    with open(NORMALIZED_TRIPS_PATH, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["route_id", "route_name", "service_id", "direction", "departure_time"])
        writer.writeheader()
        writer.writerows(trips_final)
        
    with open(NORMALIZED_ITIN_PATH, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["route_id", "route_name", "direction", "street_sequence", "street_name"])
        writer.writeheader()
        writer.writerows(itin_clean)
        
    print(f"\n[OK] Arquivos normalizados salvos com sucesso em:")
    print(f"  -> '{NORMALIZED_TRIPS_PATH}'")
    print(f"  -> '{NORMALIZED_ITIN_PATH}'")
    
    # --- 5. PLOTAGEM DE GRÁFICOS CIENTÍFICOS ---
    try:
        print("\n[Gráficos] Gerando relatórios gráficos de qualidade...")
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        
        fig, axes = plt.subplots(1, 3, figsize=(18, 6), dpi=300)
        fig.suptitle('Garantia de Qualidade de Dados (DQA) - Web Scraping n8n & Normalização', fontsize=15, fontweight='bold', y=0.98)
        
        # Gráfico A: Completude do Sentido das Viagens (Antes vs Depois)
        ax1 = axes[0]
        categories_comp = ['Antes (Bruto)', 'Depois (Normalizado)']
        pct_comp = [
            ((total_trips_raw - missing_dir_trips_raw) / total_trips_raw * 100) if total_trips_raw else 0,
            ((total_trips_final - missing_dir_trips_final) / total_trips_final * 100) if total_trips_final else 0
        ]
        bars1 = ax1.bar(categories_comp, pct_comp, color=['#e74c3c', '#2ecc71'], edgecolor='black', alpha=0.8, width=0.5)
        ax1.set_title('A. Completude da Direção de Viagens\n(Percentual de Campos Preenchidos)', fontsize=11, fontweight='bold')
        ax1.set_ylabel('Percentual (%)', fontsize=10)
        ax1.set_ylim(0, 115)
        ax1.grid(axis='y', linestyle='--', alpha=0.5)
        for bar in bars1:
            h = bar.get_height()
            ax1.annotate(f'{h:.2f}%',
                        xy=(bar.get_x() + bar.get_width() / 2, h),
                        xytext=(0, 3),
                        textcoords="offset points",
                        ha='center', va='bottom', fontsize=9, fontweight='bold')
                        
        # Gráfico B: Codificação Sintática (Entidades HTML Resolvidas)
        ax2 = axes[1]
        labels_sint = ['Viagens\n(Antes)', 'Viagens\n(Depois)', 'Itinerários\n(Antes)', 'Itinerários\n(Depois)']
        values_sint = [html_trips_raw, html_trips_final, html_itin_raw, html_itin_final]
        bars2 = ax2.bar(labels_sint, values_sint, color=['#c0392b', '#27ae60', '#d35400', '#2ecc71'], edgecolor='black', alpha=0.85)
        ax2.set_title('B. Conformidade Sintática\n(Total de Registros com Entidades HTML)', fontsize=11, fontweight='bold')
        ax2.set_ylabel('Quantidade de Erros', fontsize=10)
        ax2.grid(axis='y', linestyle='--', alpha=0.5)
        max_val = max(values_sint) if values_sint else 1
        ax2.set_ylim(0, max_val * 1.15)
        for bar in bars2:
            h = bar.get_height()
            ax2.annotate(f'{h}',
                        xy=(bar.get_x() + bar.get_width() / 2, h),
                        xytext=(0, 3),
                        textcoords="offset points",
                        ha='center', va='bottom', fontsize=9, fontweight='bold')
                        
        # Gráfico C: Distribuição do Calendário Operacional
        ax3 = axes[2]
        service_counts = {}
        for r in trips_final:
            sid = r['service_id']
            service_counts[sid] = service_counts.get(sid, 0) + 1
            
        labels_c = list(service_counts.keys())
        sizes_c = list(service_counts.values())
        
        label_map = {'WEEKDAY': 'Dias Úteis', 'SUNDAY': 'Domingos/Feriados', 'SATURDAY': 'Sábados'}
        labels_c_pt = [label_map.get(l, l) for l in labels_c]
        
        colors_c = ['#3498db', '#e67e22', '#f1c40f']
        wedges, texts, autotexts = ax3.pie(sizes_c, labels=labels_c_pt, autopct='%1.1f%%',
                                          startangle=140, colors=colors_c[:len(labels_c)],
                                          wedgeprops=dict(width=0.4, edgecolor='black', alpha=0.8))
        plt.setp(autotexts, size=9, weight="bold")
        plt.setp(texts, size=9)
        ax3.set_title('C. Distribuição de Viagens por\nCalendário Operacional (Pós-Limpeza)', fontsize=11, fontweight='bold')
        
        plt.tight_layout()
        chart_path = os.path.join(SHARED_DIR, "qualidade_scraper_tcc.png")
        plt.savefig(chart_path, dpi=300)
        plt.close()
        print(f"  -> Gráfico de qualidade gerado com sucesso em '{chart_path}'!")
    except Exception as e:
        print(f"  [Aviso] Falha ao plotar gráfico de qualidade: {e}")
        
if __name__ == "__main__":
    process_normalization()
