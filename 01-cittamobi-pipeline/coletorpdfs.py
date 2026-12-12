import time
import json
import random
import hashlib
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.common.exceptions import TimeoutException
from bs4 import BeautifulSoup

BASE_DIR = Path(__file__).resolve().parent
STOPS_DIR = BASE_DIR / "stops"
PROGRESS_FILE = BASE_DIR / "progress.json"


def rnd_wait(min_s=1, max_s=5):
    # Evasão de Detecção (Stealth Wait / Esperas Probabilísticas):
    # Introduz atrasos estocásticos baseados em uma distribuição uniforme para mimetizar a velocidade de
    # interação humana. Mitiga assinaturas de comportamento robótico e evita bloqueios por WAFs ou Rate Limiters.
    time.sleep(random.uniform(min_s, max_s))


def load_progress():
    # Checkpointing Idempotente para Tolerância a Falhas:
    # A persistência do estado de progresso garante tolerância a falhas na camada de extração do pipeline ETL.
    # Evita redundância de requisições e processamentos em caso de interrupções abruptas da execução.
    if PROGRESS_FILE.exists():
        with open(PROGRESS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"downloaded": [], "sem_pdf": []}


def save_progress(progress):
    with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
        json.dump(progress, f, ensure_ascii=False, indent=2)


def build_driver():
    STOPS_DIR.mkdir(exist_ok=True)
    options = webdriver.ChromeOptions()
    options.add_experimental_option("prefs", {
        "download.default_directory": str(STOPS_DIR.resolve()),
        "download.prompt_for_download": False,
        "plugins.always_open_pdf_externally": True,
    })
    return webdriver.Chrome(options=options)


def wait_for_download(before: set, timeout=30):
    """Aguarda um novo arquivo aparecer em STOPS_DIR (sem .crdownload)."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        current = {f for f in STOPS_DIR.iterdir() if not f.suffix == ".crdownload"}
        new_files = current - before
        if new_files:
            return new_files.pop()
        time.sleep(0.5)
    return None


def parse_and_save_line(driver, line_id):
    """Realiza o parse do HTML da linha usando BeautifulSoup4 e salva em formato JSON."""
    # [Rigor Acadêmico] Camada de Sanitização, Parsing e Normalização Estrutural:
    # Realiza o parsing declarativo do DOM dinâmico capturado. Ao mapear elementos da interface (HTML)
    # para um esquema estruturado (JSON), desvincula o layout visual da lógica de negócios do transporte.
    try:
        html_content = driver.page_source
        soup = BeautifulSoup(html_content, "html.parser")
        
        # Extrai metadados da linha
        num_linha_el = soup.find(id="num-linha")
        num_linha = num_linha_el.get_text(strip=True) if num_linha_el else ""
        
        headsign_el = soup.find(id="headsign-linha")
        headsign = headsign_el.get_text(strip=True) if headsign_el else ""
        
        operador_el = soup.find(id="operador-linha")
        operador = operador_el.get_text(strip=True) if operador_el else ""
        
        stops = []
        stop_cards = soup.find_all("div", class_="stop-card")
        
        # Se não achar por classe div, busca por qualquer elemento com data-stop-id
        if not stop_cards:
            stop_cards = soup.find_all(attrs={"data-stop-id": True})
            
        for card in stop_cards:
            stop_id = card.get("data-stop-id")
            name_el = card.find(class_="stop-name")
            stop_name = name_el.get_text(strip=True) if name_el else ""
            
            clock_lines = card.find_all(class_="clock-line")
            times = []
            for clock in clock_lines:
                time_val = clock.get("data-time")
                if time_val:
                    times.append(time_val.strip())
                else:
                    text_partida = clock.find(class_="text-partida")
                    if text_partida:
                        times.append(text_partida.get_text(strip=True))
            
            # Fallback caso a classe mude
            if not times:
                partidas = card.find_all(class_="text-partida")
                times = [p.get_text(strip=True) for p in partidas if p.get_text(strip=True)]
                
            stops.append({
                "stop_id": stop_id,
                "stop_name": stop_name,
                "schedule": times
            })
            
        if not stops:
            return False
            
        line_data = {
            "line_id": line_id,
            "num_linha": num_linha,
            "headsign": headsign,
            "operador": operador,
            "stops": stops
        }
        
        # Salva o arquivo JSON específico da linha
        file_path = STOPS_DIR / f"{line_id}.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(line_data, f, ensure_ascii=False, indent=2)
            
        print(f"    [OK] Sucesso: {len(stops)} paradas extraídas e salvas em {file_path}")
        return True
    except Exception as e:
        print(f"    [Erro no parser] Falha ao ler/salvar a linha: {e}")
        return False


def select_city(driver, wait):
    driver.get("https://linhas.cittamobi.com.br/")

    try:
        btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".feedback-container__btn")))
        rnd_wait()
        btn.click()
    except TimeoutException:
        print("Botão feedback-container__btn não encontrado ou não clicável, prosseguindo...")

    if "araraq" in driver.current_url.lower():
        print("Cidade Araraquara já selecionada via URL, pulando a busca...")
        return

    search_input = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".search-bar__input")))
    rnd_wait()
    search_input.send_keys("arar")

    city_btn = wait.until(EC.element_to_be_clickable(
        (By.XPATH, "//button[contains(@class,'btnCity')]//p[contains(text(),'Araraquara')]/..")
    ))
    rnd_wait()
    city_btn.click()
    rnd_wait(2, 5)


def smooth_scroll_to_bottom(driver, step=250):
    """Rola a página até o fim em incrementos para simular comportamento humano."""
    # [Rigor Acadêmico] Emulação de Rolagem Contínua (Smooth Scroll):
    # Simula o perfil dinâmico de rolagem humana com pausas síncronas. Força o acionamento de eventos de
    # scroll pelo interpretador JS da página para renderizar dinamicamente nós sob demanda (Lazy Loading).
    current = driver.execute_script("return window.scrollY;")
    total = driver.execute_script("return document.body.scrollHeight;")
    while current < total:
        current = min(current + step, total)
        driver.execute_script(f"window.scrollTo(0, {current});")
        time.sleep(random.uniform(0.05, 0.15))


def get_line_id(ver_mais_el):
    try:
        card = ver_mais_el.find_element(By.XPATH, "./ancestor::div[@id='card']")
        full_text = card.text.strip()
        return hashlib.md5(full_text.encode("utf-8")).hexdigest()[:12]
    except Exception:
        return None


def run():
    progress = load_progress()
    downloaded = set(progress.get("downloaded", []))
    sem_pdf = set(progress.get("sem_pdf", []))

    driver = build_driver()
    wait = WebDriverWait(driver, 15)
    actions = ActionChains(driver)
    main_tab = driver.current_window_handle

    select_city(driver, wait)

    # fecha o banner fixo de "Baixe o app" se estiver visível
    try:
        WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, ".banner-fixed-bottom__close"))
        ).click()
        rnd_wait(0.5, 1)
    except Exception:
        pass

    total_processado = 0
    # rastreia quantas linhas foram carregadas na página (para detectar reset após Voltar)
    linhas_carregadas = 0

    while True:
        ver_mais_list = driver.find_elements(By.CSS_SELECTOR, "label.txt-veja-mais")
        visiveis = len(ver_mais_list)
        print(f"  [{visiveis} linhas visíveis | {len(downloaded)} baixadas]")

        # se a página resetou para menos linhas do que já havíamos carregado,
        # recarrega clicando em "carregar mais" até voltar ao estado anterior
        # [Rigor Acadêmico] Resiliência de Estado e Mitigação de Efeitos Colaterais em SPAs:
        # Corrige a perda de estado do DOM virtual provocada pela navegação retroativa (driver.back() em SPA).
        # Implementa um loop corretivo síncrono que restaura a listagem até o limite previamente processado.
        while visiveis < linhas_carregadas:
            print(f"  Página resetou ({visiveis} < {linhas_carregadas}), recarregando...")
            smooth_scroll_to_bottom(driver)
            rnd_wait(1, 2)
            try:
                load_more = WebDriverWait(driver, 8).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, ".btn-carregar-mais"))
                )
                driver.execute_script("arguments[0].click();", load_more)
                rnd_wait(2, 4)
                ver_mais_list = driver.find_elements(By.CSS_SELECTOR, "label.txt-veja-mais")
                visiveis = len(ver_mais_list)
            except Exception:
                break

        linhas_carregadas = visiveis

        # procura a primeira linha ainda não processada no lote atual
        found = False
        for ver_mais in ver_mais_list:
            line_id = get_line_id(ver_mais) or f"linha_{total_processado}"

            if line_id in downloaded or line_id in sem_pdf:
                continue

            found = True
            total_processado += 1
            print(f"[{total_processado}] Processando: {line_id}")

            try:
                actions.move_to_element(ver_mais).perform()
                rnd_wait(0.5, 1.5)
            except Exception:
                pass

            try:
                # clica em "Ver mais" (JS click ignora elementos sobrepostos)
                driver.execute_script("arguments[0].click();", ver_mais)
                
                # Aguarda o carregamento do elemento chave da página da linha
                WebDriverWait(driver, 12).until(
                    EC.presence_of_element_located((By.ID, "num-linha"))
                )
                rnd_wait(1, 2.5)
                
                # Executa o parser e salva os dados
                success = parse_and_save_line(driver, line_id)
                if success:
                    downloaded.add(line_id)
                    progress["downloaded"] = list(downloaded)
                    save_progress(progress)
                else:
                    print(f"    [Aviso] Dados vazios ou falha de extração para a linha {line_id}. Adicionando a sem_pdf.")
                    sem_pdf.add(line_id)
                    progress["sem_pdf"] = list(sem_pdf)
                    save_progress(progress)
            except Exception as e:
                print(f"    [Erro] Falha ao processar a linha {line_id}: {e}")
                sem_pdf.add(line_id)
                progress["sem_pdf"] = list(sem_pdf)
                save_progress(progress)
            finally:
                # Retorna para a listagem
                print("    Voltando para a listagem principal...")
                driver.back()
                # [Rigor Acadêmico] Sincronização Assíncrona e Espera Explícita (Explicit Wait):
                # Utiliza uma barreira de sincronização baseada em condições esperadas (presence_of_element_located)
                # combinada com esperas estocásticas, prevenindo condições de corrida (Race Conditions) ao re-ancorar o driver.
                try:
                    WebDriverWait(driver, 12).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "label.txt-veja-mais"))
                    )
                except Exception:
                    pass
                rnd_wait(2, 4.5)
            
            break

        if not found:
            # todas as linhas visíveis já foram processadas — rola até o fim e tenta carregar mais
            smooth_scroll_to_bottom(driver)
            rnd_wait(1, 2)
            try:
                load_more = WebDriverWait(driver, 8).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, ".btn-carregar-mais"))
                )
                rnd_wait()
                driver.execute_script("arguments[0].click();", load_more)
                # aguarda novas linhas aparecerem de fato
                WebDriverWait(driver, 10).until(
                    lambda d: len(d.find_elements(By.CSS_SELECTOR, "label.txt-veja-mais")) > visiveis
                )
                linhas_carregadas = len(driver.find_elements(By.CSS_SELECTOR, "label.txt-veja-mais"))
                print(f"  Carregadas mais linhas. Total visível: {linhas_carregadas}")
            except Exception:
                print(f"Sem mais linhas para carregar. Total baixado: {len(downloaded)} | Sem PDF: {len(sem_pdf)}")
                break

    print("Concluído!")
    driver.quit()


run()
