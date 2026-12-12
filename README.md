# Democratização da Mobilidade Urbana: Uma Abordagem Sociotécnica para a Padronização de Dados de Transporte Público em Araraquara através do Padrão GTFS

> **Trabalho de Conclusão de Curso (TCC)** — Implementação Computacional e Pipeline de Engenharia de Dados  
> **Autor:** Emanuel Batista Silva  
> **Orientador:** Prof. Dr. André Luiz da Silva  
> **Instituição / Contexto:** Rede de linhas de transporte urbano de Araraquara-SP

---

## Sumário

1. [Visão Geral do Projeto](#visão-geral-do-projeto)
2. [Contexto, Motivação e Abordagem Sociotécnica](#contexto-motivação-e-abordagem-sociotécnica)
3. [Objetivos do Projeto](#objetivos-do-projeto)
4. [Arquitetura e Estrutura do Projeto](#arquitetura-e-estrutura-do-projeto)
5. [Fases de Desenvolvimento](#fases-de-desenvolvimento)
   - [Fase 1 — Coleta Automatizada de Dados via HTML (Web Scraping CittaMobi)](#fase-1--coleta-automatizada-de-dados-via-html-web-scraping-cittamobi)
   - [Fase 2 — Parsing e Processamento Estruturado de Paradas](#fase-2--parsing-e-processamento-estruturado-de-paradas)
   - [Fase 3 — Geocodificação Oficial via Google Maps Geocoding API](#fase-3--geocodificação-oficial-via-google-maps-geocoding-api)
   - [Fase 4 — Garantia de Qualidade de Dados (QA/QC) e Perfilamento Espacial](#fase-4--garantia-de-qualidade-de-dados-qaqc-e-perfilamento-espacial)
   - [Fase 5 — Automação de Coleta (n8n) e Pipeline de Normalização (Novocard)](#fase-5--automação-de-coleta-n8n-e-pipeline-de-normalização-novocard)
   - [Fase 6 — Extração e Download dos Traçados Geográficos (Shapes)](#fase-6--extração-e-download-dos-traçados-geográficos-shapes)
   - [Fase 7 — Aplicativo Móvel Multimodal (React Native / Expo) e Validação Empírica](#fase-7--aplicativo-móvel-multimodal-react-native--expo-e-validação-empírica)
6. [Datificação para Sintaxe Espacial (NAIN & NACH)](#datificação-para-sintaxe-espacial-nain--nach)
7. [Tecnologias Utilizadas](#tecnologias-utilizadas)
8. [Como Executar](#como-executar)
9. [Resultados Obtidos](#resultados-obtidos)
10. [Conexão e Comparação Sociotécnica: Ecossistema Aberto vs. CittaMobi](#conexão-e-comparação-sociotécnica-ecossistema-aberto-vs-cittamobi)
11. [Limitações e Trabalhos Futuros](#limitações-e-trabalhos-futuros)

---

## Visão Geral do Projeto

Este repositório contém a **arquitetura computacional e a implementação dos pipelines de engenharia de dados** concebidos e desenvolvidos para o meu Trabalho de Conclusão de Curso (TCC). O objetivo central é reverter o cenário de **pobreza informacional** imposto sobre a mobilidade urbana de **Araraquara, São Paulo**, por meio da construção de um feed de dados abertos no padrão internacional **GTFS (General Transit Feed Specification)**. 

A solução proposta extrai de forma automatizada e transparente dados operacionais estáticos que hoje estão fragmentados ou fechados em ecossistemas proprietários, unificando-os em um pacote interoperável pronto para alimentar motores de roteamento global, como o **OpenTripPlanner (OTP)**, e viabilizar a auditoria pública da rede de transporte pela sociedade civil e pela administração municipal.

---

## Contexto, Motivação e Abordagem Sociotécnica

No município de Araraquara, as informações em tempo real e os itinerários digitais do transporte público coletivo são monopolizados pelo aplicativo **CittaMobi**, uma plataforma proprietária operada sob concessão privada que restringe o acesso público a dados de interesse coletivo. Este modelo mercantiliza a informação urbana, cercando-a com anúncios publicitários invasivos e cobrando tarifas adicionais para a remoção destas barreiras digitais. Sob a perspectiva de Henri Lefebvre em *O Direito à Cidade*, esse cerceamento informacional compromete o direito pleno de apropriação e uso democrático do espaço urbano.

Para romper essa opacidade e reverter a assimetria informacional, este projeto estrutura um pipeline de dados baseado no padrão aberto comunitário **GTFS**. Ao invés de dependermos do ecossistema fechado do CittaMobi, que recentemente removeu a exportação pública de itinerários em PDF, desenvolvemos algoritmos e automações autônomas para coletar dados a partir de fontes dispersas (HTMLs das linhas da CittaMobi e do portal NovoCard), consolidando um feed de utilidade pública livre de dependências proprietárias (*lock-in* tecnológico).

---

## Objetivos do Projeto

### Objetivo Geral

Desenvolver e estruturar um pipeline de engenharia de dados aberto e integrado baseado no padrão **GTFS**, demonstrando que a padronização de dados de mobilidade urbana em Araraquara-SP pode reverter a opacidade informativa de sistemas proprietários fechados, devolvendo o controle e a auditabilidade desses dados à sociedade civil e à administração municipal.

### Objetivos Específicos

1. **Automação da Extração de Horários (Novocard)**: Desenvolver fluxos de coleta automatizada (*web scraping*) das tabelas de horários estáticos de ônibus disponíveis no portal da Novocard, orquestrados pela plataforma local de automação de processos **n8n** rodando em contêineres Docker.
2. **Geocodificação, Auditoria e Calibração das Paradas**: Implementar um módulo de raspagem dinâmica via **Selenium WebDriver** e **BeautifulSoup4** para extração das paradas textuais e integrá-lo à **Google Maps Geocoding API** oficial (`main.py`), auditando divergências e calibrando os pontos com a base oficial (*Ground Truth*) da Paraty Mobilidade.
3. **Modelagem e Compilação GTFS**: Integrar os dados de paradas geolocalizadas, grades de horários operacionais e traçados geográficos (shapes) obtidos via KML/KMZ em arquivos oficiais tabulares compatíveis com a especificação internacional GTFS (`stops.txt`, `routes.txt`, `trips.txt`, `stop_times.txt`, `calendar.txt`, `shapes.txt`).
4. **Validação da Operação (OpenTripPlanner)**: Estruturar um ambiente de roteamento local utilizando o motor de código aberto **OpenTripPlanner (OTP)** e a malha viária do OpenStreetMap para validar a integridade topológica do feed GTFS gerado por meio de consultas via API **GraphQL**.
5. **Auditoria e Diagnóstico Científico de DQA**: Aplicar frameworks formais de Garantia de Qualidade de Dados (DQA) e criar algoritmos matemáticos baseados em monotonicidade cronológica em Python para tratar omissões e ruídos nos dados brutos, comparando os resultados limpos com o ecossistema CittaMobi.

---

## Arquitetura e Estrutura do Projeto

```
tcc-codes/
│
├── 📂 01-cittamobi-pipeline/     # Fase 1 a 4: Coleta, Geocodificação e QA das paradas
│   ├── coletorpdfs.py            # Script de scraping estruturado (CittaMobi)
│   ├── main.py                   # Script de geocodificação oficial e auditoria de divergência
│   ├── analise_qualidade.py      # Script de QA/QC de paradas (DQA Espacial e Semântico)
│   ├── gerar_grafico_divergencias.py # Script de diagnóstico e auditoria de divergências
│   ├── auditoria_ground_truth_paraty.py # Auditoria empírica contra base oficial Paraty (Ground Truth)
│   ├── progress.json             # Controle de progresso do Cittamobi
│   ├── stops_geocoded.json       # Cache enriquecido do geocodificador com métricas de auditoria
│   ├── stops.json                # Saída unificada de paradas do Cittamobi
│   ├── paradas.json              # Paradas brutas
│   ├── paradas.txt               # Paradas brutas textuais
│   ├── qualidade_paradas_tcc.png # Gráfico composto científico (QA Cittamobi)
│   ├── grafico_divergencias_geocoding.png # Gráfico composto de auditoria de divergência
│   ├── comparativo_geocoding_vs_paraty.png # Gráfico científico 4-quadrantes: Google vs Paraty (300 DPI)
│   ├── relatorio_qualidade.md    # Relatório descritivo de qualidade (QA Cittamobi)
│   ├── relatorio_divergencias.md # Relatório descritivo de auditoria de divergência
│   ├── relatorio_ground_truth.md # Relatório científico de validação empírica contra Ground Truth
│   └── stops/                    # Pasta contendo os JSONs das linhas
│
├── 📂 02-novocard-pipeline/      # Fase 5 e 6: n8n, Normalização de viagens e traçados (Shapes)
│   ├── test_novocard_parser.py   # Validador de parsing do n8n
│   ├── aggregate_data.py         # Script de consolidação de CSVs do Novocard
│   ├── normalizar_dados.py       # Script de DQA e algoritmo de monotonicidade
│   ├── baixar_mapas.py           # Script de download de shapes (My Maps)
│   └── relatorio_qualidade_scraper.md # Relatório de DQA do Novocard
│
├── 📂 03-gtfs-feed/              # Entregável GTFS consolidado
│   ├── Pontos_Paraty (1).xlsx    # Base oficial de paradas e sequenciamento (Ouvidoria Paraty)
│   ├── build_gtfs_from_paraty.py # Compilador GTFS canônico 100% baseado na base Paraty + KMLs
│   ├── calibrar_stops_paraty.py  # Calibrador de paradas e injeção de stop_code oficial
│   ├── compilar_gtfs.py          # Script compilador GTFS unificado
│   ├── agency.txt                # Metadados da agência (Paraty)
│   ├── routes.txt                # Linhas padronizadas no GTFS
│   ├── trips.txt                 # Grade de viagens no GTFS
│   ├── stops.txt                 # Paradas georreferenciadas calibradas com Ground Truth
│   ├── stop_times.txt            # Matriz de horários em cada ponto
│   ├── transfers.txt             # Regras de transferência entre plataformas do terminal
│   ├── calendar.txt              # Calendário operacional (Útil/Sáb/Dom)
│   ├── shapes.txt                # Traçados das rotas (Novocard shapes)
│   └── araraquara-gtfs.zip       # Pacote final compactado pronto para o OTP
│
├── 📂 04-otp-engine/             # Configuração e inicialização do OpenTripPlanner
│   ├── build-otp.bat             # Script de automação e inicialização do OTP
│   ├── otp-config.json           # Ativação de APIs avançadas (GraphQL / Transmodel)
│   ├── router-config.json        # Parâmetros de roteamento multimodal
│   ├── araraquara-gtfs.zip       # (gerado/baixado localmente pelo build-otp.bat)
│   ├── araraquara.osm.pbf        # (gerado/baixado localmente pelo build-otp.bat)
│   └── graph.obj                 # (gerado/baixado localmente pelo build-otp.bat)
│
├── 📂 05-documents-journal/      # Diário e anotações do TCC
│   ├── diario_tcc.ipynb          # Diário de bordo em Jupyter Notebook
│   └── update_diary.py           # Script de atualização automática do diário
│
├── 📂 06-mobile-app/             # Fase 7: Aplicativo móvel multimodal (React Native / Expo)
│   ├── App.tsx                   # Ponto de entrada e mapa principal (Google Maps + OTP)
│   ├── app.config.ts             # Configuração Expo e leitura segura de variáveis de ambiente
│   ├── .env.example              # Modelo de variáveis de ambiente (GOOGLE_MAPS_API_KEY / OTP_API_URL)
│   ├── eas.json                  # Perfis de build do EAS
│   ├── package.json              # Dependências Expo / React Native
│   └── src/
│       ├── config/               # Configuração de URL da API OTP e região inicial do mapa
│       ├── hooks/                # Hook useTransit (cache local em AsyncStorage e roteamento)
│       ├── services/             # Cliente REST do OpenTripPlanner (otpService.ts)
│       ├── components/           # Componentes de busca, cards e planejador de rotas
│       ├── types/                # Tipagens TypeScript das respostas do OTP
│       └── utils/                # Decodificação de polilinhas e formatação
│
├── 📂 ESTATISTICAS/              # Análise estatística do questionário e consumo de rede móvel
│   ├── respostas_questionario.csv # Respostas consolidadas do levantamento de campo
│   ├── detalhar_indicadores.py   # Detalhamento estatístico das variáveis da pesquisa
│   ├── gerar_tabela_wilson.py    # Cálculo de intervalos de confiança de Wilson (95%)
│   ├── gerar_grafico_survey.py   # Gráfico científico de fatores de incômodo e prioridades
│   ├── medir_consumo_rede.py     # Benchmark de tráfego (RX/TX) via Android ADB netstats
│   ├── resultados_consumo_rede.csv # Resultados empíricos (Cittamobi vs Google Maps vs TCC Maps)
│   ├── gerar_graficos_consumo_rede.py # Gráficos comparativos de consumo de dados móveis
│   ├── grafico_survey_fatores_e_prioridades.png
│   ├── grafico_consumo_decomposicao_rx_tx.png
│   └── grafico_consumo_total_comparativo.png
│
├── 📂 shared_files/              # Data Lake do Docker (Mantido na raiz para o container do n8n)
│   ├── novocard_scraper_workflow.json # Fluxo n8n pronto para importação
│   ├── raw_html/                 # Camada Raw (HTMLs do n8n)
│   ├── parsed_data/              # Camada Structured (JSONs do n8n)
│   ├── kml/                      # Cache local de traçados KML baixados do Google My Maps
│   ├── aggregated_trips.csv      # CSV consolidado bruto de horários
│   ├── aggregated_itineraries.csv # CSV consolidado bruto de ruas
│   ├── normalized_trips.csv      # CSV higienizado e imputado
│   ├── normalized_itineraries.csv # CSV higienizado e padronizado
│   ├── qualidade_scraper_tcc.png # Gráfico composto científico de DQA (Wang & Strong)
│   └── shapes/                   # Shapes gerados por baixar_mapas.py
│
├── .env.example                  # Modelo de variáveis de ambiente da raiz (GEOCODING_KEY)
├── docker-compose.yml            # Configuração do n8n (orquestração local)
├── preparar_demo.py              # Script sandbox para demonstração ao vivo do pipeline
└── README.md                     # Documentação do projeto
```

---

## Fases de Desenvolvimento

### Fase 1 — Coleta Automatizada de Dados via HTML (Web Scraping)

**Módulo:** [coletorpdfs.py](01-cittamobi-pipeline/coletorpdfs.py)

A primeira fase consiste na varredura e coleta das linhas de ônibus de Araraquara. Diante da indisponibilidade do botão de download de itinerários em PDF na CittaMobi, o pipeline foi reestruturado para realizar a navegação e o parsing direto no navegador:
1. **Configuração Stealth**: Inicialização do ChromeDriver configurado para simulação de comportamento de usuário humano com esperas dinâmicas.
2. **Resiliência de Rolagem**: O script percorre e clica em "Ver mais" de cada linha. Ao retornar para a página principal, implementa um loop dinâmico que executa a rolagem de tela (`smooth_scroll_to_bottom`) para recarregar todas as linhas após voltar da tela de detalhes de cada linha de ônibus.
3. **Registro de Progresso**: Um arquivo `progress.json` armazena os registros baixados com sucesso e eventuais falhas, permitindo retomar de forma segura.

**Resultado**: Coleta concluída com sucesso para **todas as 166 linhas** da Paraty Mobilidade registradas no sistema em Araraquara.

---

### Fase 2 — Parsing e Processamento Estruturado

**Módulo:** [coletorpdfs.py](01-cittamobi-pipeline/coletorpdfs.py)

Nesta etapa, o HTML de detalhes dinâmicos da rota é processado utilizando a biblioteca **BeautifulSoup4**. 
1. O parser analisa os dados estruturais da linha como número do itinerário, headsign, operador responsável e lista os elementos associados a cada ponto.
2. Extrai de forma estruturada um array contendo o UUID de cada parada (`stop_id`), o nome descritivo do endereço (`stop_name`) e a respectiva grade horária (`schedule`).
3. O conjunto de dados é salvo individualmente dentro do diretório `stops/` como arquivos JSON nomeados com a hash única da linha (ex: `stops/0b900d08a2c4.json`).

---

### Fase 3 — Geocodificação Oficial via Google Maps Geocoding API

**Módulos:** [main.py](01-cittamobi-pipeline/main.py), [gerar_grafico_divergencias.py](01-cittamobi-pipeline/gerar_grafico_divergencias.py)

A terceira fase transforma as paradas geográficas textuais em localizações cartográficas decimais de alta precisão via API oficial autenticada:
1. **Deduplicação de Endereços**: O script lê todos os JSONs gerados na pasta `stops/` e mapeia exatamente **914 paradas únicas**, garantindo consumo estrito e controlado da cota gratuita da API.
2. **Integração Autenticada com Google Geocoding API**:
   - Utiliza a chave `GEOCODING_KEY` carregada automaticamente do arquivo `.env` na raiz do projeto (ignorado no Git).
   - Extrai coordenadas pontuais exatas (`geometry.location.lat/lng`) e metadados de precisão do Google (`location_type`: `ROOFTOP`, `RANGE_INTERPOLATED`, `GEOMETRIC_CENTER`, `APPROXIMATE`).
3. **Auditoria de Divergência Espacial**:
   - Calcula a distância geodésica de Haversine contra o centróide do viewport (`geometry.viewport`).
4. **Proteção e Persistência de Cota**:
   - Cada resposta é gravada atomicamente no cache `stops_geocoded.json`. Se o processo for interrompido, nenhum dado ou requisição é perdida.
   - Em caso de erros de cota (`OVER_QUERY_LIMIT` ou `REQUEST_DENIED`), o script aborta imediatamente para evitar consumo desnecessário.
5. **Gerenciamento Seguro de Cache**:
   - Suporte a `--clear-cache` com backup automático carimbado (`stops_geocoded_backup_<data>.json`), `--reprocess-failed` e `--limit`.

---

### Fase 4 — Garantia de Qualidade de Dados (QA/QC) e Perfilamento Espacial

**Módulo:** [analise_qualidade.py](01-cittamobi-pipeline/analise_qualidade.py)

Como etapa acadêmica obrigatória para fundamentar a precisão cartográfica do TCC, foi inserido um módulo de controle de qualidade semicontrolado:
1. **Address Profiling (Semântica):** Classificação textual via regex das 914 paradas únicas para isolar logradouros sem numeração (que representam 29,6% da base e estão sob risco de deslocamento geográfico).
2. **Geospatial QA (Espacial):**
   - **Bounding Box Check:** Filtra e sinaliza coordenadas que caíram fora dos limites aproximados do município de Araraquara-SP (Latitude `[-21.90, -21.65]` / Longitude `[-48.30, -48.05]`).
   - **Centroid Collision Detection:** Identifica aglomerados espaciais redundantes (mais de 3 paradas textuais distintas colidindo no mesmo local centróide truncado, o que indica falhas de fallback de busca do Google Maps).
3. **Outputs Metodológicos:** Geração automática do relatório descritivo [relatorio_qualidade.md](01-cittamobi-pipeline/relatorio_qualidade.md) e do gráfico composto científico [qualidade_paradas_tcc.png](01-cittamobi-pipeline/qualidade_paradas_tcc.png) contendo as proporções semânticas, status do geocodificador e dispersão cartográfica tricolor.

---

### Fase 5 — Automação de Coleta (n8n) e Pipeline de Normalização (Novocard)

**Módulos:** `docker-compose.yml`, [novocard_scraper_workflow.json](shared_files/novocard_scraper_workflow.json), [normalizar_dados.py](02-novocard-pipeline/normalizar_dados.py)

Esta fase implementa o pipeline de engenharia de dados e DQA para consolidar os horários operacionais e itinerários de ruas do site Novocard no padrão GTFS (`trips.txt`):
1. **Infraestrutura Local Dockerizada:** Execução de um container estável do n8n com volumes nomeados para persistência e diretório compartilhado `./shared_files` atuando como um Data Lake local.
2. **Trilha de Auditoria Física (Audit Trail):** O fluxo n8n realiza requisições sequenciais anti-ban (com esperas de 2s) e grava preventivamente o HTML original retornado em `/files/raw_html/{route_id}.html`, oferecendo comprovação empírica de integridade para a banca examinadora do TCC.
3. **Decodificação e Parsing Resiliente:** Um parser em JavaScript rodando no n8n decodifica entidades HTML complexas e isola os blocos de dados. Em seguida, o consolidador [aggregate_data.py](02-novocard-pipeline/aggregate_data.py) unifica todos os JSONs em planilhas CSV brutas.
4. **Algoritmo de Imputação por Quebra de Monotonicidade:** Como as colunas de sentido no site original não possuem rótulo direto, o pipeline [normalizar_dados.py](02-novocard-pipeline/normalizar_dados.py) analisa a ordem cronológica das partidas e detecta o fim de um sentido quando o horário de saída retrocede no tempo ($t_i \leq t_{i-1}$, medido em minutos a partir de 00:00). O algoritmo auto-imputa os sentidos oficiais cruzando com as ruas mapeadas.
5. **DQA Wang & Strong (1996):** Geração do relatório técnico [relatorio_qualidade_scraper.md](02-novocard-pipeline/relatorio_qualidade_scraper.md)  e do gráfico científico `qualidade_scraper_tcc.png` baseados no framework clássico de **Wang & Strong (1996)**, demonstrando a redução drástica de omissões de sentido (de 25.87% para 1.16%) e a higienização completa das strings.

---

### Fase 6 — Extração e Download dos Traçados Geográficos (Shapes)

**Módulo:** [baixar_mapas.py](02-novocard-pipeline/baixar_mapas.py)

Esta fase resolve a coleta automatizada do traçado físico das linhas (geometrias lineares das rotas de ônibus) para viabilizar a validação operacional no **OpenTripPlanner (OTP)**:
1. **Parsing de iframe e extração de mid:** O script lê de forma automatizada cada arquivo HTML contido em `shared_files/raw_html/` (camada Raw) e usa expressões regulares para extrair o ID do Google My Maps (`mid`) contido na tag `iframe`.
2. **Download e Descompressão RAM:** Realiza o download seguro dos dados geográficos via URL direta de exportação `/kml?mid={mid}&forcekml=1`. Caso o Google retorne o arquivo compactado `.kmz` (assinalado pelo cabeçalho `PK\x03\x04`), o script o descompacta em tempo de execução diretamente na memória RAM usando a biblioteca nativa `zipfile` para extrair o XML do KML original.
3. **Parsing agnóstico e filtragem espacial:** Utiliza `xml.etree.ElementTree` para varrer o XML de forma namespace-agnóstica. O script ignora marcadores de pontos simples e extrai estritamente as coordenadas das feições do tipo `<LineString>`, convertendo a string espacial de coordenadas `longitude,latitude,altitude` em vetores decimais numéricos de alta precisão.
4. **Exportação de Entregáveis:**
   - **`shapes.txt`**: Arquivo final no padrão GTFS ordenado por `shape_id,shape_pt_lat,shape_pt_lon,shape_pt_sequence`. Integra-se diretamente na pasta GTFS que alimenta o OpenTripPlanner.
   - **`shapes.geojson`**: Feição cartográfica unificada em formato GeoJSON contendo todas as rotas desenhadas, permitindo controle de qualidade rápido no QGIS.

---

### Fase 7 — Aplicativo Móvel Multimodal (React Native / Expo) e Validação Empírica

**Módulos:** [App.tsx](06-mobile-app/App.tsx), [otpService.ts](06-mobile-app/src/services/otpService.ts), [useTransit.ts](06-mobile-app/src/hooks/useTransit.ts), [medir_consumo_rede.py](ESTATISTICAS/medir_consumo_rede.py)

Para demonstrar a aplicabilidade prática do feed GTFS aberto no cotidiano do passageiro, foi desenvolvido um protótipo de aplicativo móvel e conduzida uma avaliação empírica comparativa:
1. **Aplicativo Móvel (`06-mobile-app/`)**: Construído com **React Native**, **Expo** e **TypeScript**, consome diretamente a API REST do servidor **OpenTripPlanner (OTP)** local, exibe paradas e trajetos sobre o **Google Maps** (`react-native-maps`), implementa cache local de paradas com `AsyncStorage` e oferece planejamento multimodal (caminhada + ônibus) com recursos de acessibilidade.
2. **Levantamento de Campo e Benchmark de Rede (`ESTATISTICAS/`)**:
   - **Questionário com Usuários (`respostas_questionario.csv`)**: Análise estatística com intervalos de confiança de Wilson (95%) em `gerar_tabela_wilson.py` e `detalhar_indicadores.py`, avaliando confiabilidade, fatores de incômodo e prioridades funcionais.
   - **Benchmark de Consumo de Rede (`medir_consumo_rede.py`)**: Medição empírica de tráfego móvel (RX/TX via `adb shell dumpsys netstats`) comparando Cittamobi, Google Maps e o protótipo TCC Maps em cenários de *Cold Start*, *Cálculo de Rota* e *Standby*.

---

## Datificação para Sintaxe Espacial (NAIN & NACH)

A padronização dos dados em formato GTFS realizada neste projeto é um passo metodológico crítico e indispensável para a análise avançada da acessibilidade urbana e centralidade das rotas de Araraquara por meio da **Sintaxe Espacial** (Teoria da Lógica Social do Espaço de Bill Hillier).

Como o padrão GTFS realiza a estruturação geoespacial e temporal sistemática de todas as viagens (`trips.txt`), horários (`stop_times.txt`), traçados (`shapes.txt`) e paradas físicas (`stops.txt`), ele atua como o motor de **datificação** para os softwares de análise morfológica (como o QGIS e o Depthmap). Com essa base unificada e limpa produzida pela engenharia de dados deste pipeline, torna-se possível calcular com alto grau de precisão os seguintes indicadores sintáticos viários em Araraquara:

- **NAIN (Normalized Angular Integration / Integração Angular Normalizada)**: Mede a acessibilidade global de cada via da malha, refletindo o potencial de atração de fluxos (movimento de destino, *to-movement potential*). A modelagem GTFS indica a facilidade relativa de acessar diferentes paradas e serviços minimizando distâncias e desvios angulares na rede de Araraquara.
- **NACH (Normalized Angular Choice / Escolha Angular Normalizada)**: Quantifica a centralidade de atravessamento das vias, indicando a probabilidade de um determinado segmento viário ser escolhido como rota de passagem (*through-movement potential*). A presença de shapes geográficos precisos permite correlacionar o fluxo físico planejado dos ônibus com as centralidades estruturais da rede urbana de Araraquara.

Com isso, o feed GTFS gerado por esta engenharia de dados deixa de ser uma mera ferramenta operacional de roteamento e passa a ser uma **infraestrutura científica**, permitindo auditorias e o desenvolvimento de novas políticas públicas de transporte integradas à morfologia da cidade de Araraquara.

---

## Tecnologias Utilizadas

| Tecnologia | Versão | Finalidade |
|---|---|---|
| Python | 3.x | Linguagem principal do pipeline, compilação GTFS e DQA |
| Docker & Compose | v2.x | Orquestração da infraestrutura e conteneirização local |
| n8n | Latest (Stable) | Orquestração de web scraping de horários e auditoria |
| Google Maps Geocoding API | Oficial | Geocodificação autenticada e metadados de precisão espacial |
| OpenTripPlanner (OTP) | v2.2.0 | Motor de roteamento multimodal e API REST/GraphQL |
| React Native / Expo | SDK 57 / TypeScript | Aplicativo móvel multimodal integrado ao servidor OTP local |
| Selenium WebDriver | — | Automação e coleta dinâmica de itinerários (CittaMobi) |
| ChromeDriver | — | Driver de integração do Google Chrome |
| BeautifulSoup4 | — | Parsing robusto de elementos no código HTML (Cittamobi) |
| Matplotlib & NumPy | — | Geração de gráficos científicos e análises estatísticas (300 DPI) |
| json / re / html / zipfile / xml.etree / csv | (stdlib) | Utilitários de decodificação, expressões regulares, parsing de KML, descompressão e geração de CSV |

---

## Como Executar

### Pré-requisitos
- Python 3.8 ou superior
- Google Chrome instalado no sistema
- Docker Desktop (com WSL2) instalado

### Instalação de Dependências

```bash
pip install selenium beautifulsoup4 matplotlib numpy
```

### 1. Coleta das Paradas (Cittamobi), Geocodificação Oficial e Auditoria
Antes de executar o geocodificador, copie `.env.example` para `.env` na raiz do projeto e preencha sua chave `GEOCODING_KEY`. Em seguida, execute a extração das paradas dinâmicas e o pipeline de coordenadas via Google Geocoding API:

```bash
cd 01-cittamobi-pipeline

# 1. Extração estruturada do CittaMobi
python coletorpdfs.py

# 2. Geocodificação oficial autenticada via Google Geocoding API (Consome cota controlada)
python main.py --plot

# (Opcional) Limpar cache com backup automático e recomeçar do zero via API
# python main.py --clear-cache --plot

# 3. Geração avulsa dos gráficos de divergência e qualidade
python gerar_grafico_divergencias.py

# 4. Avaliação geral de qualidade de dados (DQA Espacial e Semântico)
python analise_qualidade.py
```
*Gera os relatórios espaciais (`relatorio_qualidade.md`, `relatorio_divergencias.md`), as figuras científicas (`qualidade_paradas_tcc.png`, `grafico_divergencias_geocoding.png`) e a base GTFS oficial `stops.txt`.*

### 2. Inicialização do n8n e Importação do Scraper Novocard
Suba o container do n8n na raiz do projeto:

```bash
docker compose up -d
```
> **Nota:** `N8N_SECURE_COOKIE=false` em `docker-compose.yml` destina-se estritamente ao ambiente local (`localhost`).
1. Acesse `http://localhost:5678` no navegador e crie sua conta inicial.
2. Crie um fluxo em branco, copie o texto do arquivo `shared_files/novocard_scraper_workflow.json` e simplesmente **cole** (Ctrl+V) no editor canvas.
3. Clique em **Execute Workflow** para coletar todas as rotas e horários. Os dados originais e processados serão gravados automaticamente na sua pasta compartilhada `shared_files/`.

### 3. Agregação e Normalização Avançada de Qualidade (Novocard)
Consolide as saídas brutas e aplique o pipeline de normalização com heurística de quebra de monotonicidade:

```bash
cd 02-novocard-pipeline
python aggregate_data.py
python normalizar_dados.py
```
*Isso gerará os arquivos prontos e higienizados `shared_files/normalized_trips.csv` e `shared_files/normalized_itineraries.csv`, além do gráfico científico de DQA `qualidade_scraper_tcc.png` para inclusão imediata no TCC.*

### 4. Extração e Download dos Traçados Geográficos (Shapes)
Baixe e extraia de forma automatizada os trajetos físicos das linhas a partir do Google My Maps:

```bash
cd 02-novocard-pipeline
python baixar_mapas.py
```
*Isso gerará os arquivos `shared_files/shapes/shapes.txt` (GTFS/OTP) e `shared_files/shapes/shapes.geojson` (QGIS/Leaflet).*

### 5. Compilação do Feed GTFS (`03-gtfs-feed`)
Caso queira recompilar o pacote `araraquara-gtfs.zip` a partir da base oficial da Paraty e dos KMLs/horários processados:

```bash
cd 03-gtfs-feed
python build_gtfs_from_paraty.py
```
*(Alternativamente, `python compilar_gtfs.py` compila o feed a partir do pipeline combinado).*

### 6. Execução e Roteamento Multimodal no OpenTripPlanner (OTP)

O script `04-otp-engine/build-otp.bat` automatiza a verificação do ambiente, a compilação do grafo de roteamento e a inicialização do servidor OTP local.

#### Pré-requisitos
- **Java 17 ou superior** (ex: OpenJDK / Temurin 17, 21 ou 25). Teste no terminal com `java -version`.
- Pelo menos **4 GB de memória RAM** livre para a JVM (`-Xmx4G`).
- Utilitário `curl` disponível no PATH (nativo no Windows 10/11).

#### Execução
Execute o script em lote a partir do diretório `04-otp-engine`:

```powershell
cd 04-otp-engine
.\build-otp.bat
```

O fluxo do script realiza as seguintes etapas:
1. **Verificação do GTFS**: Copia automaticamente `03-gtfs-feed/araraquara-gtfs.zip` caso ainda não esteja na pasta local.
2. **Verificação da Malha Viária (OSM)**: Detecta o arquivo `araraquara.osm.pbf` (ou efetua o download automático via Overpass API com a Bounding Box de Araraquara).
3. **Detecção do Motor OTP**: Detecta qualquer arquivo `otp-*.jar` presente no diretório (ex: `otp-2.2.0-shaded.jar`) ou baixa a versão padrão.
4. **Build do Grafo (`graph.obj`)**: Pergunta interativamente `Fazer Build (S/N)?`:
   - Digite **`S`** se for a primeira execução ou se você atualizou o arquivo GTFS ou o mapa OSM. Isso processará as vias e conectará as 1.324 paradas à malha, salvando o grafo otimizado em `graph.obj` (~7.8 MB).
   - Digite **`N`** se o `graph.obj` já foi construído, pulando direto para o carregamento do servidor em poucos segundos.
5. **Servidor Ativo**: O servidor OTP é inicializado automaticamente ouvindo na porta `8080`.

#### Testes e Acessos Disponíveis

- **Interface Web Interativa (Leaflet Map & Trip Planner)**:
  Acesse no navegador:
  ```
  http://localhost:8080/
  ```
  Permite visualizar no mapa todas as paradas e itinerários de Araraquara e calcular rotas a pé e por transporte coletivo em tempo real.

- **API GraphQL Oficial**:
  Endpoint disponível em:
  ```
  http://localhost:8080/otp/routers/default/index/graphql
  ```
  *(Habilitado via `otp-config.json` com `SandboxAPILegacyGraphQLApi: true`)*.  
  Exemplo de requisição no PowerShell:
  ```powershell
  Invoke-RestMethod -Uri "http://localhost:8080/otp/routers/default/index/graphql" `
    -Method Post -ContentType "application/json" `
    -Body '{"query":"{ routes { shortName longName mode } }"}'
  ```

- **API REST / Índices GTFS**:
  - Listar todas as rotas: `http://localhost:8080/otp/routers/default/index/routes`
  - Listar todas as paradas: `http://localhost:8080/otp/routers/default/index/stops`
  - Planejar viagens via REST: `http://localhost:8080/otp/routers/default/plan?fromPlace=-21.794,-48.176&toPlace=-21.782,-48.185&mode=TRANSIT,WALK`

Para encerrar o servidor OTP a qualquer momento, pressione `Ctrl + C` no terminal.

### 7. Execução do Aplicativo Móvel (`06-mobile-app`)

Com o servidor OTP ativo na porta `8080`, configure e execute o aplicativo React Native / Expo:

1. Acesse a pasta do aplicativo e instale as dependências:
   ```bash
   cd 06-mobile-app
   npm install
   ```
2. Copie o arquivo de modelo de variáveis de ambiente:
   ```bash
   cp .env.example .env
   ```
3. Preencha no `06-mobile-app/.env`:
   - `GOOGLE_MAPS_API_KEY`: sua chave do Google Maps SDK para Android (com restrições configuradas no Google Cloud Console).
   - `EXPO_PUBLIC_OTP_API_URL`: URL acessível pelo aparelho ou emulador (ex: `http://localhost:8080` ou o IP da máquina na rede local).
4. Inicie o Expo:
   ```bash
   npx expo start
   ```

---

## Resultados Obtidos

- **166 rotas de ônibus totalmente coletadas** e processadas, com extração limpa e estruturada de paradas no formato JSON.
- **Geocodificação de 914 paradas únicas concluída**, com persistência robusta em cache incremental e conformidade com o padrão internacional **GTFS** (`stops.txt`).
- **Automação robusta do scraping Novocard via n8n** com salvamento preventivo de auditoria de HTMLs brutos.
- **Normalização de dados e eliminação de omissões (DQA)**: Redução do índice de sentidos perdidos em viagens de **25.87%** para **1.16%** com algoritmo de quebra de monotonicidade temporal em Python, gerando datasets ideais para a estruturação de `trips.txt` e `stop_times.txt`.
- **Download e Extração de Traçados Físicos (Shapes)**: Extração automatizada e download de mais de **18.000 pontos de coordenadas espaciais** organizados sequencialmente nos formatos `shapes.txt` (padrão oficial GTFS) e `shapes.geojson`, prontos para a validação operacional e visual da rede no **OpenTripPlanner** via API GraphQL.
- **Relatórios técnicos metodológicos e gráficos de alta resolução** formatados conforme o referencial acadêmico internacional, prontos para inserção imediata no Trabalho de Conclusão de Curso (TCC).

---

## Conexão e Comparação Sociotécnica: Ecossistema Aberto vs. CittaMobi

Este projeto serve como uma contraposição empírica ao modelo fechado praticado pelo Consórcio Araraquara de Transporte (CAT) por meio do aplicativo **CittaMobi**. A análise comparativa desenvolvida no meu TCC evidencia as profundas implicações da plataformização sobre a utilidade pública do transporte:

| Dimensão | Ecossistema Proprietário (CittaMobi / CAT) | Ecossistema Aberto Desenvolvido (GTFS / OTP) | Impacto Sociotécnico no Direito à Cidade |
|---|---|---|---|
| **Acesso ao Dado** | Opaco. Dados retidos em infraestrutura de banco proprietário. Remoção recente de itinerários públicos em PDF do front-end. | Totalmente aberto e transparente. Disponibilização do feed consolidado `araraquara-gtfs.zip`. | **Democratização**: A sociedade civil e a prefeitura municipal recuperam a capacidade de auditar os serviços contratados de forma autônoma. |
| **Monetização e Barreiras** | Mercantilizado. Anúncios invasivos no aplicativo e cobrança de assinaturas financeiras para removê-los. | Gratuito e agnóstico. Dados no padrão GTFS podem ser consumidos em qualquer interface de escolha do cidadão. | **Inclusão Digital**: O cidadão de baixa renda acessa informações de horários limpas de cobranças simbólicas e econômicas. |
| **Interoperabilidade** | Nula no nível local. Silos fechados que dificultam integrações com outras aplicações regionais ou acadêmicas. | Altíssima. Compatível com Google Maps, OpenTripPlanner, QGIS (Sintaxe Espacial) e qualquer roteador global. | **Inovação Descentralizada**: Desenvolvedores e pesquisadores locais podem criar novos serviços de mobilidade sem contratos privados. |
| **Qualidade da Interface (UX)** | Poluída. Alta carga cognitiva ao usuário em movimento devido ao excesso de publicidade e pop-ups. | Foco na Usabilidade. Interface limpa, minimalista e acessível orientada pelas heurísticas de usabilidade (OTP + GraphQL). | **Redução de Carga Cognitiva**: Facilita a tomada de decisões rápidas em condições adversas de deslocamento físico diário no terminal urbano. |

---

## Limitações e Trabalhos Futuros

Embora o pipeline de engenharia de dados desenvolvido atinja o sucesso total em normalizar as grades de horários e o mapeamento físico no padrão GTFS estático, a pesquisa reconhece as seguintes limitações e aponta direções de continuidade:

1. **Resiliência do Scraping Frente a Mudanças**: Mudanças estruturais bruscas no front-end dinâmico do CittaMobi ou Novocard exigiriam a atualização das regras regex no n8n e seletores BeautifulSoup4. Um canal oficial de fornecimento de dados por parte do município de Araraquara é o caminho ideal para a sustentabilidade de longo prazo.
2. **Camada em Tempo Real (GTFS-RT)**: O passo natural de evolução desta arquitetura é a expansão para dados em tempo real (`GTFS-RT`), integrando localizações dinâmicas de ônibus via sinais de GPS, superando de vez o isolamento tecnológico imposto pela CAT.
3. **Modelagem de Indicadores de Sintaxe Espacial**: Realizar a simulação aplicada dos indicadores urbanos NAIN e NACH no QGIS utilizando os pesos operacionais reais fornecidos por nosso feed GTFS compilado, identificando formalmente zonas de pobreza informacional e barreiras de acessibilidade espacial em Araraquara.
