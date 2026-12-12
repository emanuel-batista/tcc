# notas para agente:
# o tempo standby foi de 1 minuto para todos os apps, sem mexer no app, apenas abrindo. 
# os dados de consumo foram coletados durante esse período de standby.
# o cold start foi feito limpando os dados do app e abrindo-o pela primeira vez, sem cache e sem dados. 
# além disso, era aceito as permissões de localização e notificações, caso o app pedisse e aguardava 10 segundos após a abertura.
# o cálculo de rota foi feito da Avenida Paulino Rodella, 1234 até a Uniara Unidade II, sendo esta localizada em: RUa Carlos Gomes, 1217; (4.2 km).
# pelo maps google se digitou na barra de pesquisa o endereço de destino e clicou-se em "Iniciar" para que o app calculasse a rota, mas não se iniciava a navegação, bem como no cittamobi.

# no cenário "Cálculo de rota com parada de ônibus em GYN" abriu-se o aplicativo, digitou-se o ponto de início "Rua R-5, 03 - Vila Itatiaia - Goiania", clicou-se em rotas e ele carregou a rota até a Avenida Paulino Rodella, 1234 em Araraquara para que ele abrisse o painel de rotas
# depois, inverteu-se o ponto de início e destino, e definiu-se como destino o Parque Mutirama, em Goiânia e clicou-se em rotas. ele primeiro abriu a rota de carro então clicou-se no ícone de transporte público para que finalmente carregasse
# Distância desses dois pontos é de 8.2km
import subprocess
import re
import sys
import os
import csv
from datetime import datetime

ADB_PATH = r"C:\platform-tools\adb.exe"
CSV_OUTPUT = os.path.join(os.path.dirname(__file__), "resultados_consumo_rede.csv")

APPS = {
    "1": {"nome": "Cittamobi", "package": "br.com.cittabus", "uid": "10379"},
    "2": {"nome": "Google Maps", "package": "com.google.android.apps.maps", "uid": "10254"},
    "3": {"nome": "Seu App (TCC Maps)", "package": "com.emanuelsilva.tccmaps", "uid": "10518"},
}

SCENARIOS = {
    "1": "Cold Start (Abertura Limpa)",
    "2": "Cálculo de Rota (A até B)",
    "3": "Monitoramento Standby (Tempo Real)",
}

def get_uid_traffic(uid: str):
    """Obtém (rx_bytes, tx_bytes) para o UID a partir do dumpsys netstats."""
    try:
        res = subprocess.run([ADB_PATH, "shell", "dumpsys", "netstats"], capture_output=True, text=True, check=True)
        match = re.search(rf"^\s*{uid}\s+(\d+)\s+\d+\s+(\d+)\s+\d+", res.stdout, re.MULTILINE)
        if match:
            return int(match.group(1)), int(match.group(2))
        return 0, 0
    except Exception as e:
        print(f"Erro ao consultar ADB: {e}")
        return None, None

def clear_app_cache(package: str):
    print(f"Limpando dados do pacote {package} via ADB...")
    subprocess.run([ADB_PATH, "shell", "pm", "clear", package], capture_output=True)

def main():
    print("=" * 60)
    print("      MEDIDOR DE CONSUMO DE REDE MÓVEL (TCC)")
    print("=" * 60)

    # 1. Selecionar o aplicativo
    print("\nEscolha o aplicativo a ser medido:")
    for k, v in APPS.items():
        print(f" [{k}] {v['nome']} (UID: {v['uid']})")
    
    app_choice = input("Opção (1-3): ").strip()
    if app_choice not in APPS:
        print("Opção inválida.")
        return
    app = APPS[app_choice]

    # 2. Selecionar o cenário
    print("\nEscolha o cenário de teste:")
    for k, v in SCENARIOS.items():
        print(f" [{k}] {v}")
    print(" [4] Outro (digitar nome personalizado)")
    
    scen_choice = input("Opção (1-4): ").strip()
    if scen_choice in SCENARIOS:
        scenario = SCENARIOS[scen_choice]
    elif scen_choice == "4":
        scenario = input("Digite o nome do cenário: ").strip()
    else:
        scenario = "Cenário não especificado"

    # 3. Limpeza de cache (Cold Start)
    limpar = input(f"\nDeseja resetar/limpar os dados de {app['nome']} antes de iniciar? (s/n): ").strip().lower()
    if limpar == 's':
        clear_app_cache(app["package"])
        print("Dados limpos com sucesso!")

    # 4. Snapshot Inicial
    print("\nCapturando tráfego inicial...")
    rx_start, tx_start = get_uid_traffic(app["uid"])
    if rx_start is None:
        print("Falha ao obter tráfego inicial. Verifique a conexão com o celular.")
        return

    print("\n" + "#" * 60)
    print(f"🟢 MEDIÇÃO INICIADA: {app['nome']} | Cenário: {scenario}")
    print("Execute a ação desejada no celular agora.")
    print("#" * 60)
    
    input("\n>>> Quando terminar o teste no celular, pressione [ENTER] para finalizar a medição... <<<")

    # 5. Snapshot Final
    print("Capturando tráfego final...")
    rx_end, tx_end = get_uid_traffic(app["uid"])

    # 6. Cálculo dos deltas
    delta_rx = rx_end - rx_start
    delta_tx = tx_end - tx_start
    delta_total = delta_rx + delta_tx

    rx_mb = delta_rx / (1024 * 1024)
    tx_mb = delta_tx / (1024 * 1024)
    total_mb = delta_total / (1024 * 1024)
    rx_kb = delta_rx / 1024
    tx_kb = delta_tx / 1024
    total_kb = delta_total / 1024

    print("\n" + "=" * 60)
    print("                   RESULTADO DO TESTE")
    print("=" * 60)
    print(f"Aplicativo: {app['nome']}")
    print(f"Cenário   : {scenario}")
    print("-" * 60)
    print(f"Download (RX) : {rx_mb:8.3f} MB  ({rx_kb:10.2f} KB)")
    print(f"Upload   (TX) : {tx_mb:8.3f} MB  ({tx_kb:10.2f} KB)")
    print(f"TOTAL CONSUMIDO: {total_mb:8.3f} MB  ({total_kb:10.2f} KB)")
    print("=" * 60)

    # 7. Salvar em CSV
    salvar = input("\nDeseja salvar este resultado na planilha de histórico? (S/n): ").strip().lower()
    if salvar != 'n':
        file_exists = os.path.exists(CSV_OUTPUT)
        with open(CSV_OUTPUT, mode='a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow(["Data_Hora", "App", "Pacote", "UID", "Cenario", "Download_MB", "Upload_MB", "Total_MB", "Total_KB"])
            writer.writerow([
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                app['nome'],
                app['package'],
                app['uid'],
                scenario,
                f"{rx_mb:.4f}",
                f"{tx_mb:.4f}",
                f"{total_mb:.4f}",
                f"{total_kb:.2f}"
            ])
        print(f"✓ Resultado salvo com sucesso em: {CSV_OUTPUT}")

if __name__ == "__main__":
    main()

