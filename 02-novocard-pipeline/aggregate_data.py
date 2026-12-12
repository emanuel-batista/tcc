import os
import json
import csv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(BASE_DIR, ".."))
PARSED_DIR = os.path.join(ROOT_DIR, "shared_files", "parsed_data")
OUTPUT_TRIPS_CSV = os.path.join(ROOT_DIR, "shared_files", "aggregated_trips.csv")
OUTPUT_ITIN_CSV = os.path.join(ROOT_DIR, "shared_files", "aggregated_itineraries.csv")

def aggregate():
    if not os.path.exists(PARSED_DIR):
        print(f"Diretório {PARSED_DIR} não existe ainda. Execute o n8n ou o script de teste primeiro!")
        return

    trips_rows = []
    itin_rows = []
    
    # Listar todos os JSONs na pasta de dados estruturados
    files = [f for f in os.listdir(PARSED_DIR) if f.endswith(".json")]
    print(f"Encontrados {len(files)} arquivos JSON estruturados. Consolidando...")
    
    for filename in files:
        filepath = os.path.join(PARSED_DIR, filename)
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
            
        route_id = data.get("route_id")
        route_name = data.get("route_name")
        
        # 1. Consolidar Viagens e Horários (trips)
        schedules = data.get("schedules", {})
        for service_id, directions in schedules.items():
            for d in directions:
                direction_name = d.get("direction", "DESCONHECIDO")
                times = d.get("times", [])
                for t in times:
                    trips_rows.append({
                        "route_id": route_id,
                        "route_name": route_name,
                        "service_id": service_id,
                        "direction": direction_name,
                        "departure_time": t
                    })
                    
        # 2. Consolidar Itinerários (ruas)
        itineraries = data.get("itineraries", [])
        for d in itineraries:
            direction_name = d.get("direction", "DESCONHECIDO")
            streets = d.get("streets", [])
            for seq, street in enumerate(streets, start=1):
                itin_rows.append({
                    "route_id": route_id,
                    "route_name": route_name,
                    "direction": direction_name,
                    "street_sequence": seq,
                    "street_name": street
                })
                
    # Escrever aggregated_trips.csv
    if trips_rows:
        with open(OUTPUT_TRIPS_CSV, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["route_id", "route_name", "service_id", "direction", "departure_time"])
            writer.writeheader()
            writer.writerows(trips_rows)
        print(f"Sucesso: {len(trips_rows)} horários de viagens salvos em: shared_files/aggregated_trips.csv")
    else:
        print("Nenhuma viagem encontrada para consolidar.")
        
    # Escrever aggregated_itineraries.csv
    if itin_rows:
        with open(OUTPUT_ITIN_CSV, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["route_id", "route_name", "direction", "street_sequence", "street_name"])
            writer.writeheader()
            writer.writerows(itin_rows)
        print(f"Sucesso: {len(itin_rows)} trechos de itinerários salvos em: shared_files/aggregated_itineraries.csv")
    else:
        print("Nenhum itinerário de rua encontrado para consolidar.")

if __name__ == "__main__":
    aggregate()
