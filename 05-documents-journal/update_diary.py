import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DIARY_PATH = BASE_DIR / "diario_tcc.ipynb"

def generate_diary_notebook():
    cells = [
        {
            "cell_type": "markdown",
            "id": "intro_header",
            "metadata": {},
            "source": [
                "# Diário de Pesquisa: TCC de Emanuel Batista Silva\n",
                "## Tema: Democratização da Mobilidade Urbana: Uma Abordagem Sociotécnica para a Padronização de Dados de Transporte Público em Araraquara através do Padrão GTFS\n",
                "### Orientador: Prof. Dr. André Luiz da Silva\n",
                "### Curso de Bacharelado em Sistemas de Informação / Engenharia de Computação — Uniara\n",
                "\n",
                "---\n",
                "\n",
                "### 1. Introdução e Alinhamento Sociotécnico\n",
                "Este diário de pesquisa registra as decisões metodológicas, desafios computacionais e a implementação do pipeline completo de engenharia de dados desenvolvido para estruturar o primeiro feed de dados abertos no padrão internacional **GTFS (General Transit Feed Specification)** para o sistema de transporte público de **Araraquara-SP**.\n",
                "\n",
                "Sob a fundamentação teórica sociotécnica e o conceito de *O Direito à Cidade* de **Henri Lefebvre**, esta pesquisa busca romper a **pobreza informacional** decorrente do monopólio do aplicativo proprietário **CittaMobi** (operado pelo Consórcio Araraquara de Transporte - CAT). Demonstramos de maneira empírica que dados de utilidade pública tornam-se efetivamente democráticos apenas quando são abertos, auditáveis, interoperáveis e independentes de silos corporativos que monetizam a informação por meio de anúncios e barreiras digitais.\n",
                "\n",
                "Além da validação operacional no roteador multimodal **OpenTripPlanner (OTP)**, a estruturação deste feed GTFS realiza a **datificação viária** necessária para alimentar os modelos espaciais da **Sintaxe Espacial**, permitindo o cálculo dos indicadores de **Integração Angular Normalizada (NAIN)** e **Escolha Angular Normalizada (NACH)**."
            ]
        },
        {
            "cell_type": "markdown",
            "id": "fase1_scraping_cittamobi",
            "metadata": {},
            "source": [
                "## Fase 1: Bloqueio da CittaMobi e Transição para Raspagem Dinâmica HTML\n",
                "\n",
                "### 1.1 O Bloqueio Original dos Arquivos PDF\n",
                "O plano inicial de coleta de itinerários e paradas dependia do download de arquivos PDF oficiais disponibilizados no front-end do portal da CittaMobi. Contudo, durante o desenvolvimento, a concessionária removeu repentinamente o botão \"Baixe o itinerário\" de todas as telas de linhas de ônibus, bloqueando o acesso público aos documentos e reforçando o confinamento dos dados dentro do aplicativo proprietário.\n",
                "\n",
                "### 1.2 Diagnóstico e Engenharia Reversa do DOM\n",
                "Diante do bloqueio, capturamos o HTML bruto de teste (`pagina_linha.html`) e inspecionamos os nós do DOM e as requisições assíncronas do portal. Identificamos que a estrutura completa das linhas — incluindo identificadores de parada (`stop_id`), nomes de logradouros (`stop_name`), horários programados e letreiros — permanecia injetada no corpo da página dinâmica.\n",
                "\n",
                "### 1.3 Solução de Contorno Implementada (`coletorpdfs.py`)\n",
                "Para recuperar a autonomia da coleta sem depender de PDFs, reestruturamos o coletor com as seguintes inovações:\n",
                "1. **Navegação Stealth Dinâmica (Selenium & ChromeDriver)**: Configuração de navegador emulando ações humanas com esperas explícitas (`WebDriverWait`) e cabeçalhos customizados para evitar bloqueios.\n",
                "2. **Algoritmo de Rolagem Progressiva (`smooth_scroll_to_bottom`)**: Ao clicar em uma linha e retornar à tela inicial, o DOM virtualizado perdia o contexto da lista. Desenvolvemos um algoritmo de rolagem suave em degraus que força o recarregamento progressivo das rotas na interface.\n",
                "3. **Parsing Estruturado com BeautifulSoup4**: Extração limpa dos metadados da linha (número, sentido, operadora Paraty) e do array sequencial de pontos de parada e horários.\n",
                "4. **Persistência Incremental e Tolerância a Falhas (`progress.json`)**: Cada linha coletada é salva atomicamente como um arquivo JSON individual no diretório `stops/` (ex: `stops/0b900d08a2c4.json`), com registro de progresso em `progress.json`, garantindo retomada imediata em caso de oscilações de rede.\n",
                "5. **Ambiente Sandbox para Demonstração (`preparar_demo.py`)**: Criação de um script dedicado para simulação ao vivo de coleta perante a banca examinadora do TCC.\n",
                "\n",
                "**Resultado Alcançado**: **100% de sucesso na extração** de todas as **166 rotas urbanas** cadastradas em Araraquara, gerando a base primária de dados textuais do município."
            ]
        },
        {
            "cell_type": "markdown",
            "id": "fase2_geocoding_google_api",
            "metadata": {},
            "source": [
                "## Fase 2: Geocodificação Oficial via Google Maps Geocoding API\n",
                "\n",
                "Com a base de 166 JSONs estruturados, o próximo desafio foi transformar endereços textuais e nomes descritivos em coordenadas cartográficas decimais de alta precisão (`latitude`, `longitude`) no padrão WGS-84.\n",
                "\n",
                "### 2.1 Deduplicação Espacial Estrita\n",
                "A agregação das paradas de todas as linhas resultava em milhares de referências redundantes. Implementamos uma rotina de normalização e deduplicação semântica que isolou exatamente **914 paradas físicas únicas** no território de Araraquara.\n",
                "\n",
                "### 2.2 Transição: Do Web Scraping para a Google Geocoding API Oficial\n",
                "Inicialmente, avaliamos automatizar buscas no Google Maps via Selenium. Contudo, restrições severas de rate limit, testes de CAPTCHA e instabilidade na captura de coordenadas nos levaram a adotar a **Google Maps Geocoding API oficial autenticada** (`main.py`):\n",
                "- **Segurança de Credenciais**: A chave `GEOCODING_KEY` é gerenciada via variáveis de ambiente (`.env`), isolada do controle de versão pelo `.gitignore`.\n",
                "- **Gestão Estrita de Cota**: A API gratuita disponibiliza 1.000 requisições mensais. Para as 914 paradas únicas, o consumo operou com **margem de segurança de 8.6%**.\n",
                "- **Persistência Atômica em Cache (`stops_geocoded.json`)**: Cada resposta HTTP é gravada instantaneamente em disco, prevenindo requisições duplicadas em execuções subsequentes.\n",
                "- **Circuito de Proteção (Fail-Fast)**: Interrupção imediata da execução caso sejam retornados status de limite de cota (`OVER_QUERY_LIMIT`) ou negação de acesso (`REQUEST_DENIED`).\n",
                "- **Ferramental de Manutenção**: Suporte a parâmetros de linha de comando como `--clear-cache` (com geração automática de backup carimbado `stops_geocoded_backup_<data>.json`), `--reprocess-failed` e `--limit`.\n",
                "\n",
                "### 2.3 Metadados de Precisão Cartográfica (`location_type`)\n",
                "A API oficial fornece o nível formal de acurácia de cada coordenada retornada:\n",
                "- **`ROOFTOP`**: Coordenada exata no lote/imóvel (precisão submétrica máxima);\n",
                "- **`RANGE_INTERPOLATED`**: Interpolação linear entre numerações conhecidas na via;\n",
                "- **`GEOMETRIC_CENTER`**: Centro geométrico da via ou cruzamento (típico de paradas S/N);\n",
                "- **`APPROXIMATE`**: Centróide de bairro ou delimitação macro.\n",
                "\n",
                "**Entregáveis Gerados**: `stops_geocoded.json` (cache enriquecido com metadados), `stops.json` (mapeamento consolidado) e `stops.txt` (especificação GTFS de paradas)."
            ]
        },
        {
            "cell_type": "markdown",
            "id": "fase3_dqa_e_auditoria_espacial",
            "metadata": {},
            "source": [
                "## Fase 3: Garantia de Qualidade de Dados (QA/QC) e Auditoria Geoespacial\n",
                "\n",
                "Como exigência metodológica do TCC, estabelecemos um pipeline rigoroso de **Data Quality Assessment (DQA)** para auditar e validar espacialmente as 914 paradas geocodificadas (`analise_qualidade.py` e `gerar_grafico_divergencias.py`).\n",
                "\n",
                "### 3.1 Diagnóstico Empírico da Base de Araraquara (914 Paradas Únicas)\n",
                "A avaliação automatizada dos metadados oficiais retornou a seguinte distribuição de precisão:\n",
                "- **53.83% (492 paradas)** em precisão submétrica máxima **`ROOFTOP`**;\n",
                "- **9.41% (86 paradas)** em interpolação linear **`RANGE_INTERPOLATED`**;\n",
                "- **29.98% (274 paradas)** em centróide de rua **`GEOMETRIC_CENTER`**;\n",
                "- **2.30% (21 paradas)** em aproximação macro **`APPROXIMATE`**;\n",
                "- **4.49% (41 paradas)** classificadas como outliers fora da Bounding Box do município.\n",
                "\n",
                "### 3.2 Validação Cruzada: Semântica do Endereço vs Precisão Espacial\n",
                "Comprovamos estatisticamente a correlação entre a completude do cadastro textual e a acurácia cartográfica:\n",
                "- **638 endereços com número de porta**: **485 (76.0%)** foram resolvidos como `ROOFTOP`;\n",
                "- **271 endereços sem número (S/N)**: **253 (93.4%)** foram direcionados para `GEOMETRIC_CENTER` ou `APPROXIMATE`, comprovando o comportamento de fallback da base do Google.\n",
                "\n",
                "### 3.3 Auditoria de Divergência e Dispersão Espacial (Viewport Analysis)\n",
                "Calculamos a distância geodésica de **Haversine** entre a coordenada pontual (`location`) e os limites da caixa delimitadora (`viewport`) retornada pela API:\n",
                "- **Mediana de Dispersão (P50)**: **7.05 metros** (comprovando altíssima concentração espacial na malha urbana);\n",
                "- **Percentil 90 (P90)**: **80.63 metros**;\n",
                "- **Validação de Bounding Box de Araraquara**: Latitude $[-21.90, -21.65]$ e Longitude $[-48.30, -48.05]$, com detecção automática de colisões de centróides.\n",
                "\n",
                "### 3.4 Relatórios e Figuras Científicas Produzidas\n",
                "- **`qualidade_paradas_tcc.png`**: Painel científico em alta resolução (300 DPI) com 4 quadrantes (Perfilamento Semântico, Hierarquia da API, Matriz de Confusão e Mapa Cartográfico de Dispersão);\n",
                "- **`grafico_divergencias_geocoding.png`**: Boxplots e histogramas de dispersão métrica por `location_type`;\n",
                "- **`relatorio_qualidade.md`** e **`relatorio_divergencias.md`**: Relatórios metodológicos descritivos estruturados para integração direta no texto final da monografia."
            ]
        },
        {
            "cell_type": "markdown",
            "id": "fase4_n8n_e_normalizacao_novocard",
            "metadata": {},
            "source": [
                "## Fase 4: Automação via n8n & Pipeline de Normalização de Viagens (Novocard)\n",
                "\n",
                "Para compor as tabelas de horários de partida (`trips.txt`) e itinerários de ruas do padrão GTFS, foi necessário integrar uma segunda fonte de dados: o portal da **NovoCard Araraquara**.\n",
                "\n",
                "### 4.1 Infraestrutura Local Dockerizada e Trilha de Auditoria (Audit Trail)\n",
                "- **Orquestração via Docker Compose (`docker-compose.yml`)**: Execução do n8n em contêiner com persistência no volume `tcc-codes_n8n_data` e compartilhamento do Data Lake local `./shared_files`.\n",
                "- **Workflow Automatizado (`novocard_scraper_workflow.json`)**: Fluxo com requisições sequenciais com delay de 2s (anti-ban) e parser JavaScript com expressões regulares para capturar `<div id=\"divhorarios\">` e `<div class=\"linhas_itinerario\">`.\n",
                "- **Garantia de Reprodutibilidade e Auditoria**: O fluxo salva o HTML original de cada rota em `shared_files/raw_html/{route_id}.html` antes de processá-lo, assegurando a integridade e auditabilidade exigidas pela banca acadêmica.\n",
                "- **Consolidação Bruta (`aggregate_data.py`)**: Script Python que unifica os JSONs em `aggregated_trips.csv` e `aggregated_itineraries.csv`.\n",
                "\n",
                "### 4.2 O Desafio de DQA e o Algoritmo de Quebra de Monotonicidade (`normalizar_dados.py`)\n",
                "A extração inicial revelou que **25.87%** dos horários coletados não continham a indicação de sentido (Ida/Volta), pois as tabelas web do portal exibiam horários em colunas paralelas sem amarração linear, além de conterem entidades HTML corrompidas (`&Uacute;`).\n",
                "\n",
                "Para resolver essa inconsistência de forma científica, implementamos o script **`normalizar_dados.py`**:\n",
                "1. **Decodificação Sintática Total**: Sanitização de entidades HTML e espaços não-separáveis via `html.unescape()` e Regex.\n",
                "2. **Padronização de Calendários (`service_id`)**: Conversão inteligente para `WEEKDAY`, `SATURDAY` e `SUNDAY`.\n",
                "3. **Algoritmo de Imputação por Quebra de Monotonicidade Cronológica**: Agrupamos os horários por `(route_id, service_id)` e convertemos os horários para minutos a partir da meia-noite. Quando o horário da linha retrocede no tempo ($t_i \\leq t_{i-1}$), o algoritmo detecta matematicamente a mudança de sentido/bloco de viagem e auto-imputa o sentido correto cruzando com os itinerários de ruas mapeados.\n",
                "\n",
                "### 4.3 Resultados de DQA (Framework de Wang & Strong, 1996)\n",
                "- **Redução drástica de omissões**: O índice de campos nulos em `direction` despencou de **25.87% para apenas 1.16%** de forma 100% automatizada;\n",
                "- **Zero Ruído Sintático**: 100% dos textos higienizados;\n",
                "- **Produtos Gerados**: `normalized_trips.csv`, `normalized_itineraries.csv`, gráfico científico `qualidade_scraper_tcc.png` e relatório `relatorio_qualidade_scraper.md`."
            ]
        },
        {
            "cell_type": "markdown",
            "id": "fase5_extracao_shapes_kml",
            "metadata": {},
            "source": [
                "## Fase 5: Extração e Processamento dos Traçados Geográficos (Shapes)\n",
                "\n",
                "Para validar a rede no **OpenTripPlanner** e calcular os indicadores da **Sintaxe Espacial**, é essencial dispor das trajetórias físicas exatas das vias percorridas pelos ônibus (geometrias lineares das rotas), e não apenas das paradas pontuais.\n",
                "\n",
                "### 5.1 O Pipeline de Extração Autônomo (`baixar_mapas.py`)\n",
                "Desenvolvemos um extrator Python sem dependências externas pesadas que processa as geometrias do Google My Maps:\n",
                "1. **Varredura e Extração de Metadados (`mid`)**: Varre os arquivos em `shared_files/raw_html/`, localiza via Regex a tag `iframe` do My Maps e extrai o identificador único do mapa (`mid`).\n",
                "2. **Download e Descompactação na Memória RAM**: Acessa a URL de exportação `/kml?mid={mid}&forcekml=1`. Como o Google frequentemente serve o arquivo em formato compactado `.kmz` (iniciado pelos bytes mágicos `PK\\x03\\x04`), o script descompacta o arquivo dinamicamente na memória usando a biblioteca nativa `zipfile`, sem necessidade de arquivos temporários em disco.\n",
                "3. **Parsing Agnóstico de XML Geográfico**: Utiliza `xml.etree.ElementTree` para iterar recursivamente sobre as tags XML ignorando namespaces, filtrando exclusivamente feições do tipo `<LineString>` e convertendo a string de `<coordinates>` em tuplas decimais `(latitude, longitude)`.\n",
                "4. **Sanitização de Identificadores**: Criação de slugs sanitizados para compor o `shape_id` oficial de cada sentido da rota.\n",
                "\n",
                "### 5.2 Entregáveis Cartográficos Gerados\n",
                "- **`shapes.txt` (Padrão Oficial GTFS)**: Mapeamento tabular ordenado (`shape_id,shape_pt_lat,shape_pt_lon,shape_pt_sequence`) contendo mais de **18.000 pontos cartográficos sequenciais**, integrado diretamente ao pacote GTFS.\n",
                "- **`shapes.geojson` (Formato Cartográfico Universal)**: Coleção de feições (*FeatureCollection*) unificada para visualização vetorial, auditoria e sobreposição cartográfica no QGIS, Leaflet e Mapbox."
            ]
        },
        {
            "cell_type": "markdown",
            "id": "fase6_compilacao_gtfs_unificado",
            "metadata": {},
            "source": [
                "## Fase 6: Compilação Consolidada do Feed GTFS e Reorganização Modular\n",
                "\n",
                "A etapa culminante da engenharia de dados é a sintetização de todas as camadas (paradas geocodificadas, viagens normalizadas, horários e traçados físicos) no pacote oficial consolidado no padrão **GTFS (General Transit Feed Specification)**.\n",
                "\n",
                "### 6.1 Reorganização Não-Destrutiva do Workspace\n",
                "Para garantir máxima clareza e manutenibilidade acadêmica perante a banca examinadora, estruturamos o repositório em 5 módulos lógicos:\n",
                "- `01-cittamobi-pipeline/`: Coleta CittaMobi, geocodificação Google API, auditorias de divergência e DQA espacial;\n",
                "- `02-novocard-pipeline/`: Scraper Novocard, DQA de viagens, algoritmo de monotonicidade e download de shapes;\n",
                "- `03-gtfs-feed/`: Compilador GTFS e arquivos tabulares canônicos empacotados;\n",
                "- `04-otp-engine/`: Ambiente de roteamento multimodal OpenTripPlanner 2.x e grafos OSM;\n",
                "- `05-documents-journal/`: Relatórios metodológicos e diário de pesquisa Jupyter.\n",
                "\n",
                "### 6.2 O Compilador GTFS (`compilar_gtfs.py`)\n",
                "O script `03-gtfs-feed/compilar_gtfs.py` lê os 166 JSONs de rotas, as 914 paradas de `stops.txt`, as viagens normalizadas e os traçados para produzir os 7 arquivos do padrão GTFS:\n",
                "1. **`agency.txt`**: Cadastra a agência Paraty Mobilidade com contatos e fuso horário oficial (`America/Sao_Paulo`);\n",
                "2. **`calendar.txt`**: Estrutura os calendários de operação para Dias Úteis (`WEEKDAY`), Sábados (`SATURDAY`) e Domingos/Feriados (`SUNDAY`);\n",
                "3. **`routes.txt`**: Agrupa e normaliza as linhas pelo código curto (`num_linha`), atribuindo paleta de cores diferenciada por categoria de serviço;\n",
                "4. **`trips.txt`**: Mapeia **1.675 viagens operacionais únicas**, associando `route_id`, `service_id`, `shape_id` e sentido com heurísticas de regex no letreiro;\n",
                "5. **`stop_times.txt`**: Gera **49.542 passagens cronometradas** conectando as viagens às paradas físicas em ordem sequencial no formato `HH:MM:00`;\n",
                "6. **`stops.txt`**: Consolida as 914 paradas de Araraquara com nomes, identificadores e coordenadas de alta acurácia;\n",
                "7. **`shapes.txt`**: Incorpora os >18.000 pontos de traçado físico das vias.\n",
                "\n",
                "**Compactação Final**: Compilação e empacotamento automático do arquivo final **`araraquara-gtfs.zip`**."
            ]
        },
        {
            "cell_type": "markdown",
            "id": "fase7_otp_engine_validacao",
            "metadata": {},
            "source": [
                "## Fase 7: Ambiente de Roteamento e Validação no OpenTripPlanner (OTP 2.x)\n",
                "\n",
                "Para comprovar a validade sintática e a consistência operacional do feed GTFS gerado, estruturamos uma infraestrutura local de roteamento com o **OpenTripPlanner (OTP 2.x)** no diretório `04-otp-engine/`.\n",
                "\n",
                "### 7.1 Construção do Grafo Multimodal e Automação (`build-otp.bat`)\n",
                "- **`build-otp.bat`**: Script em lote resiliente que automatiza o pipeline completo de inicialização: validação de dependências Java 17+, cópia do feed GTFS consolidado (`araraquara-gtfs.zip`), detecção do mapa vetorial OpenStreetMap (`araraquara.osm.pbf`), detecção dinâmica do motor JAR OTP (`otp-*.jar`), compilação interativa do grafo (`--build --save`) e subida do servidor (`--load`).\n",
                "- **`otp-config.json`**: Arquivo de configuração de funcionalidades do OTP 2.x que ativa explicitamente as APIs experimentais do roteador: `SandboxAPILegacyGraphQLApi` e `SandboxAPITransmodelApi`.\n",
                "- **`router-config.json`**: Configuração dos parâmetros de roteamento para pedestres e transporte público, velocidades médias de caminhada e tempos de transferência segura entre conexões.\n",
                "\n",
                "### 7.2 Métricas de Compilação do Grafo Viário e de Trânsito (`graph.obj`)\n",
                "A compilação do grafo unindo a malha viária real de Araraquara e o feed GTFS compilado obteve sucesso integral, gerando:\n",
                "- **Vértices e Arestas da Rede**: 22.463 vértices viários ($|V|$) e 63.789 arestas viárias ($|E|$);\n",
                "- **Paradas e Padrões Conectados**: 1.324 paradas físicas integradas à malha e 138 padrões operacionais de rotas (*trip patterns*);\n",
                "- **Matriz de Transferência Intermodal**: 21.631 arestas de conexão e transferência direta entre paradas geradas automaticamente pelo OTP a partir da malha viária;\n",
                "- **Artefato Serializado**: `graph.obj` com 7,8 MB, permitindo inicialização instantânea do servidor sem necessidade de recompilação diária.\n",
                "\n",
                "### 7.3 Validação Operacional Multimodal (Leaflet UI & GraphQL API)\n",
                "Com o servidor inicializado em `http://localhost:8080`, comprovamos a plena operabilidade da solução por três vias:\n",
                "1. **Interface Web Interativa (Leaflet)**: Acesso visual a paradas, geometrias de shapes e itinerários no mapa da cidade com planejador de viagens ponto a ponto;\n",
                "2. **API GraphQL**: Endpoint `http://localhost:8080/otp/routers/default/index/graphql`, viabilizando consultas ricas a linhas, operadoras e tempos de viagem;\n",
                "3. **API REST / GTFS Index**: Endpoints `.../index/routes` e `.../index/stops` retornando de imediato as linhas operadas pela Paraty Mobilidade (ex: VP12, VP11, VC14), confirmando a integridade e interoperabilidade de 100% da rede."
            ]
        },
        {
            "cell_type": "markdown",
            "id": "fase8_datificacao_sintaxe_espacial_conclusao",
            "metadata": {},
            "source": [
                "## Fase 8: Datificação para a Sintaxe Espacial e Conclusão Sociotécnica\n",
                "\n",
                "### 8.1 A Datificação para a Sintaxe Espacial (NAIN & NACH)\n",
                "A padronização dos dados em formato GTFS realizada neste projeto é um passo metodológico crítico para a análise avançada da acessibilidade urbana e centralidade das rotas de Araraquara por meio da **Sintaxe Espacial** (Teoria da Lógica Social do Espaço de Bill Hillier).\n",
                "\n",
                "O feed GTFS compilado e os traçados espaciais unificados atuam como a base empírica estruturada de **datificação** para os softwares de análise morfológica (QGIS e Depthmap), permitindo o cálculo com rigor matemático dos seguintes indicadores viários:\n",
                "- **NAIN (Normalized Angular Integration / Integração Angular Normalizada)**: Mede a acessibilidade global de cada via da malha, refletindo o potencial de atração de fluxos (movimento de destino, *to-movement potential*). A modelagem GTFS indica a facilidade relativa de alcançar paradas e serviços a partir de diferentes regiões de Araraquara, evidenciando barreiras espaciais e bolsões de isolamento urbano.\n",
                "- **NACH (Normalized Angular Choice / Escolha Angular Normalizada)**: Quantifica a centralidade de atravessamento das vias (*through-movement potential*), indicando a probabilidade de um segmento viário ser escolhido como caminho mais eficiente. A presença dos shapes geográficos precisos permite correlacionar o fluxo planejado das linhas de ônibus com as centralidades estruturais da rede urbana de Araraquara.\n",
                "\n",
                "### 8.2 Comparação Sociotécnica: Silos Fechados vs Ecossistema Aberto\n",
                "\n",
                "| Dimensão Analisada | Modelo Proprietário (CittaMobi / CAT) | Ecossistema Aberto Desenvolvido (GTFS / OTP) | Impacto no Direito à Cidade |\n",
                "| :--- | :--- | :--- | :--- |\n",
                "| **Acesso ao Dado** | Opaco. Informação confinada em banco proprietário. Remoção de itinerários públicos em PDF. | Totalmente aberto, auditável e transparente (`araraquara-gtfs.zip`). | **Democratização**: A prefeitura e a sociedade civil recuperam o controle e a auditabilidade do serviço público. |\n",
                "| **Monetização e Barreiras** | Mercantilizado. Anúncios invasivos no app e cobrança de assinaturas para removê-los. | Gratuito e agnóstico. Consumível em qualquer plataforma ou aplicativo escolhido pelo usuário. | **Inclusão Digital**: Cidadãos vulneráveis acessam informações de mobilidade sem pedágios digitais ou financeiros. |\n",
                "| **Interoperabilidade** | Nula localmente. Silo fechado impossibilitando integração com pesquisas e ferramentas abertas. | Altíssima. Compatível com OTP, Google Maps, QGIS (Sintaxe Espacial) e roteadores globais. | **Inovação Aberta**: Pesquisadores e desenvolvedores locais podem criar soluções para a cidade. |\n",
                "| **Carga Cognitiva (UX)** | Poluída. Poluição visual e anúncios dificultam a consulta rápida em deslocamento físico. | Foco na Usabilidade. Interface limpa, minimalista e acessível via queries GraphQL no OTP. | **Dignidade do Usuário**: Facilita a tomada de decisão rápida e segura nos pontos de embarque e terminais. |\n",
                "\n",
                "---\n",
                "\n",
                "### 8.3 Considerações Finais do Diário de Pesquisa\n",
                "O desenvolvimento deste pipeline comprova que a engenharia de dados, quando aliada ao compromisso social e acadêmico, é capaz de transformar um cenário de **pobreza informacional** em uma infraestrutura pública de dados abertos. Ao devolver à população de Araraquara o acesso transparente aos dados de transporte, esta pesquisa consolida a transição técnica e política necessária para o pleno exercício do **Direito à Cidade**."
            ]
        },
        {
            "cell_type": "markdown",
            "id": "registro_2026_09_09_aplicativo_localizacao",
            "metadata": {},
            "source": [
                "## 09/09/2026 — Desenvolvimento do aplicativo e auditoria da localização das paradas\n",
                "\n",
                "Nesta data, foi desenvolvido o aplicativo mobile para consulta das informações de transporte público e visualização das paradas, ampliando a aplicação prática do pipeline GTFS produzido nesta pesquisa.\n",
                "\n",
                "Durante a validação do aplicativo, foram identificados erros na localização de algumas paradas. A análise realizada indica que essas divergências não decorrem do aplicativo, mas de dados incorretos fornecidos pelo CittaMobi, especialmente dos endereços utilizados como entrada para a API de coordenadas do Google. Quando o endereço textual é inserido incorretamente, a API retorna uma coordenada correspondente ao endereço informado, e não necessariamente à localização real da parada.\n",
                "\n",
                "Um caso representativo é o ponto exibido abaixo, que aparece no aplicativo associado ao endereço **Rua Felipe Arias 199, Araraquara - São Paulo, 14801-573, Brasil**. Em pesquisa realizada pelo próprio autor na mesma data, utilizando o Google Maps, foi verificado que a localização correta desse ponto é **# 1551 R. Mahiba Barcha**. Portanto, a divergência observada resulta do endereço incorreto fornecido pelo CittaMobi e repassado à API de geocodificação do Google.\n",
                "\n",
                "![Evidência da divergência entre o endereço exibido e a localização verificada no Google Maps](../temp/image.png)\n",
                "\n",
                "Este registro reforça a importância da auditoria manual e da validação cruzada das coordenadas, mesmo quando a geocodificação é realizada por uma API oficial. A qualidade da coordenada permanece condicionada à qualidade do dado textual fornecido como entrada."
            ]
        },
        {
            "cell_type": "markdown",
            "id": "registro_2026_09_23_base_paraty_ouvidoria",
            "metadata": {},
            "source": [
                "## 23/09/2026 — Obtenção da Base Cadastral Oficial de Paradas via Ouvidoria da Paraty Mobilidade\n",
                "\n",
                "Em continuidade à investigação iniciada em 09/09/2026 a respeito das inconsistências nas coordenadas das paradas — causadas por endereços imprecisos ou incompletos na base do CittaMobi —, o autor estabeleceu contato formal por e-mail com a **Ouvidoria da Paraty Mobilidade**, concessionária responsável pela operação do transporte coletivo em Araraquara.\n",
                "\n",
                "Nesta data (23/09/2026), em resposta à solicitação, a Ouvidoria disponibilizou diretamente o arquivo oficial em planilha eletrônica intitulado `Pontos_Paraty (1).xlsx`, contendo o cadastro operacional geoespacial dos pontos de parada da empresa no município.\n",
                "\n",
                "### Diagnóstico da Base Fornecida\n",
                "A análise computacional da planilha revelou um conjunto de dados de altíssimo valor técnico:\n",
                "1. **Volume de Dados**: 6.409 registros totais, compreendendo **1.345 pontos de parada únicos**;\n",
                "2. **Atributos de Campo**: Cada ponto conta com o código identificador operacional interno (`Código`), nome oficial do ponto (`Nome`), endereço formal (`Endereço`), raio de tolerância do ponto (`Raio`) e as coordenadas geográficas exatas (`Latitude`, `Longitude`) aferidas em solo pela operadora;\n",
                "3. **Topologia e Sequenciamento de Linhas**: Os registros englobam **31 linhas** e **227 variantes de atendimento** (`Atendimento`), dispostos na ordem sequencial exata de passagem do ônibus (com distâncias consecutivas coerentes de ~200 a 350 metros);\n",
                "4. **Escopo do Arquivo**: O arquivo constitui uma base cadastral espacial e topológica (pontos e percursos), não contendo matrizes horárias de partidas (*schedules*) nem calendário operacional de viagens (*trips/calendar*).\n",
                "\n",
                "### Diretrizes Metodológicas para a Pesquisa e Integração Tecnológica\n",
                "- **Preservação do Trabalho de Coleta e Geocodificação (TCC)**: A obtenção do arquivo não invalida o esforço prévio de engenharia de dados. Os dados de horários raspados via CittaMobi e Novocard (n8n) permanecem indispensáveis para a estruturação das viagens no GTFS (`trips.txt`, `stop_times.txt`, `calendar.txt`). Além disso, a geocodificação realizada via Google Maps Geocoding API é preservada como registro formal do processo investigativo diante da opacidade inicial do sistema.\n",
                "- **Validação Empírica contra Ground Truth (DQA)**: O arquivo da concessionária atua metodologicamente como verdade de solo (*Ground Truth*), permitindo conduzir um estudo formal de acurácia de geocodificadores comerciais em dados de transporte público. Em cruzamento preliminar, 898 das 914 paradas únicas do CittaMobi tiveram correspondência exata, revelando uma divergência mediana de **146,6 metros** na Google API e **136 paradas (15,1%)** com erro superior a 500 metros em decorrência de centroides aproximados.\n",
                "- **Calibração do OpenTripPlanner (OTP) e Aplicativo Mobile**: A incorporação das coordenadas reais da Paraty no arquivo `stops.txt` do GTFS — preservando a integridade dos identificadores de paradas já existentes — elimina distorções cartográficas, melhora a amarração do grafo multimodal no OTP (`graph.obj`) e assegura que os itinerários e paradas exibidos no aplicativo mobile reflitam a exata infraestrutura física das vias de Araraquara."
            ]
        },
        {
            "cell_type": "markdown",
            "id": "registro_2026_09_28_normalizacao_pfaedle",
            "metadata": {},
            "source": [
                "## 28/09/2026 — Normalização e Snap to Roads dos Traçados Geográficos (Map Matching via pfaedle)\n",
                "\n",
                "Com a base operante no OpenTripPlanner, detectamos que o motor de roteamento e o aplicativo mobile exibiam as geometrias dos ônibus (shapes) passando por cima de lotes e quadras. Isso ocorreu porque o algoritmo inicial produzia linhas retas aproximadas entre as coordenadas, ignorando a verdadeira topologia da malha viária (ruas e curvas).\n",
                "\n",
                "Para solucionar este problema de geometria espacial com máxima acurácia cartográfica, utilizamos a ferramenta Open Source **`pfaedle`**, desenvolvida especificamente para realizar o processo de **Map Matching** (também conhecido como *Snap to Roads*) em arquivos GTFS, utilizando os grafos viários do OpenStreetMap (OSM).\n",
                "\n",
                "### Adoção de Solução Híbrida/Offline vs APIs na Nuvem\n",
                "A princípio, cogitou-se a integração de APIs de Map Matching em tempo real (como *Google Maps Snap to Roads* ou *OSRM Match API*) diretamente no aplicativo mobile. Tal abordagem foi metodologicamente descartada devido à ineficiência técnica (latência na renderização cliente) e às estritas limitações financeiras (cobrança após limites de 100 coordenadas por requisição).\n",
                "\n",
                "O `pfaedle` apresentou-se como a ferramenta definitiva para o cenário de Araraquara por aplicar o algoritmo diretamente e de maneira offline no nível dos dados puros. A ferramenta agiu lendo nosso `araraquara-gtfs.zip` imperfeito e nosso mapa base `araraquara.osm.pbf`. Utilizando os traços originais como uma \"referência forte\", aplicou um modelo HMM (Hidden Markov Model) para recalcular cada rota encostando precisamente o trajeto físico nas ruas reais do mapa.\n",
                "\n",
                "**Resultados Finais**: O processamento pelo `pfaedle` e a consequente reconstrução do grafo do OTP (`graph.obj`) sanaram 100% das distorções cartográficas de trajeto. O pipeline de engenharia de dados encontra-se, assim, consolidado e operacionalmente perfeito, exibindo rotas fiéis à geometria de ruas de Araraquara tanto para o motor de roteamento (OpenTripPlanner) quanto para o consumidor final (App Mobile)."
            ]
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "id": "sandbox_verification",
            "metadata": {
                "vscode": {
                    "languageId": "python"
                }
            },
            "outputs": [],
            "source": [
                "# Verificação rápida da integridade do pacote GTFS compilado\n",
                "import zipfile\n",
                "from pathlib import Path\n",
                "\n",
                "gtfs_zip = Path(\"../03-gtfs-feed/araraquara-gtfs.zip\")\n",
                "if gtfs_zip.exists():\n",
                "    with zipfile.ZipFile(gtfs_zip, 'r') as z:\n",
                "        print(\"Arquivos presentes no feed GTFS oficial:\")\n",
                "        for info in z.infolist():\n",
                "            print(f\" - {info.filename:18s} ({info.file_size:,} bytes)\")\n",
                "else:\n",
                "    print(\"Feed GTFS compilado ainda não localizado. Execute 'python compilar_gtfs.py' em 03-gtfs-feed/.\")"
            ]
        }
    ]

    notebook = {
        "cells": cells,
        "metadata": {
            "language_info": {
                "name": "python"
            }
        },
        "nbformat": 4,
        "nbformat_minor": 5
    }

    try:
        with open(DIARY_PATH, "w", encoding="utf-8") as f:
            json.dump(notebook, f, ensure_ascii=False, indent=1)
        print("[OK] Diário do TCC (diario_tcc.ipynb) totalmente atualizado e reestruturado com sucesso!")
    except Exception as e:
        print(f"[Erro] Falha ao atualizar o diário: {e}")

if __name__ == "__main__":
    generate_diary_notebook()

