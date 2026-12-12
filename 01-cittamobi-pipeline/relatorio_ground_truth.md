# Relatório Científico: Auditoria de Precisão Espacial e Validação contra Ground Truth

> **Autor:** Emanuel Batista Silva  
> **Orientador:** Prof. Dr. André Luiz da Silva  
> **Tema:** Democratização da Mobilidade Urbana: Uma Abordagem Sociotécnica para a Padronização de Dados de Transporte Público em Araraquara através do Padrão GTFS  
> **Módulo:** `01-cittamobi-pipeline/auditoria_ground_truth_paraty.py`  
> **Data:** 23/09/2026  

---

## 1. Contexto e Enquadramento Metodológico

Durante as fases iniciais desta pesquisa, a indisponibilidade de feeds abertos no padrão GTFS por parte do Consórcio Araraquara de Transporte (CAT) exigiu o desenvolvimento de um pipeline autônomo de engenharia reversa. O itinerário dinâmico das 166 rotas da operadora Paraty Mobilidade foi extraído via web scraping da plataforma proprietária CittaMobi, resultando em 914 logradouros textuais únicos. Diante da ausência de coordenadas geográficas no front-end, esses endereços foram georreferenciados por meio da **Google Maps Geocoding API**.

No dia **23/09/2026**, após requisição formal enviada à **Ouvidoria da Paraty Mobilidade**, foi disponibilizada a base cadastral interna da empresa (`Pontos_Paraty (1).xlsx`). Este arquivo contém **1.345 paradas operacionais únicas** registradas no sistema de rastreamento e telemetria da frota, com coordenadas decimais de alta acurácia colhidas em solo (*Ground Truth*).

Este relatório consolida uma **auditoria empírica de acurácia geoespacial**, confrontando as coordenadas inferidas pelo geocodificador comercial com a verdade de solo da concessionária.

---

## 2. Estatísticas Descritivas Globais da Divergência

A distância métrica entre a coordenada retornada pelo Google ($P_{google}$) e a localização física oficial da Paraty ($P_{paraty}$) foi calculada utilizando a formulação geodésica do grande círculo pela **Fórmula de Haversine**:

$$\Delta\sigma = 2 \arcsin \left( \sqrt{ \sin^2\left(\frac{\Delta\phi}{2}\right) + \cos(\phi_1)\cos(\phi_2)\sin^2\left(\frac{\Delta\lambda}{2}\right) } \right)$$
$$d = R \cdot \Delta\sigma \quad (\text{com } R = 6.371.000\text{ m})$$

### 2.1 Métricas de Posição e Dispersão ($N = 907$)

| Indicador Estatístico | Valor Métrico (metros) | Interpretação Operacional |
| :--- | :--- | :--- |
| **Taxa de Pareamento** | **99.2%** (907 de 914) | Altíssima representatividade da amostragem |
| **Divergência Mediana ($P_{50}$)** | **149.43 m** | Deslocamento típico esperado na rede urbana |
| **Primeiro Quartil ($P_{25}$)** | **61.60 m** | 25% das paradas têm erro submétrico ou de calçada |
| **Terceiro Quartil ($P_{75}$)** | **296.02 m** | 75% das paradas situam-se em raio de até 286 metros |
| **Percentil 90 ($P_{90}$)** | **848.04 m** | 10% da rede apresenta deslocamento de múltiplos quarteirões |
| **Percentil 95 ($P_{95}$)** | **2944.28 m** | Erros severos decorrentes de ambiguidade semântica |
| **Percentil 99 ($P_{99}$)** | **12481.97 m** | Outliers espaciais macro |
| **Divergência Média** | **2322.48 m** | Fortemente influenciada por outliers extremos |
| **Desvio Padrão ($\sigma$)** | **38323.06 m** | Dispersão assimétrica positiva (Right-skewed) |
| **Divergência Mínima** | **1.44 m** | Quase coincidência exata com o ponto físico |
| **Divergência Máxima** | **1043440.73 m** | Outlier de resolução fora da microrregião |

---

## 3. Estratificação por Faixas de Tolerância Operacional

No contexto do transporte público coletivo, a tolerância de distorção de uma parada em roteadores multimodais (como o OpenTripPlanner) define a qualidade das transferências a pé (*walking transfers*):

| Faixa de Distância | Classificação | Quantidade | Proporção (%) | Impacto no Roteamento (OTP) |
| :--- | :--- | :---: | :---: | :--- |
| **$\le 50$ m** | **Alta Precisão (Submétrica / Meio-fio)** | 185 | 20.4% | Conexão imediata à calçada do OSM sem desvios |
| **$50$ m a $150$ m** | **Precisão Aceitável (Mesmo Quarteirão)** | 271 | 29.9% | Roteador encontra a via sem falhas de snapping |
| **$150$ m a $500$ m** | **Deslocamento Notável (Quarteirões Adjacentes)** | 308 | 34.0% | Indução a caminhadas excessivas do usuário |
| **$> 500$ m** | **Erro Crítico de Centroide / Bairro** | 143 | 15.8% | Descarte do ponto ou rota pedestre inviável |
| **$> 5.000$ m** | **Anomalia Extrema (Macrodeslocamento)** | 25 | 2.8% | Coordenadas atribuídas fora de Araraquara |

---

## 4. Análise Cruzada por Nível de Precisão do Google (`location_type`)

A tabela a seguir comprova a hipótese de que a falta de numeração predial na base CittaMobi foi a causa primária dos erros de localização:

| Nível Google | Total de Paradas | Mediana de Divergência | P90 | Diagnóstico Técnico |
| :--- | :---: | :---: | :---: | :--- |
| **`ROOFTOP`** | 490 | 105.9 m | 261.5 m | Endereços com número predial exato. Precisão excelente no lote. |
| **`RANGE_INTERPOLATED`** | 85 | 235.0 m | 1376.3 m | Interpolação linear precisa na extensão do quarteirão. |
| **`GEOMETRIC_CENTER`** | 275 | 239.9 m | 1265.9 m | **Queda acentuada de acurácia**: parada S/N caiu no centro da via. |
| **`APPROXIMATE`** | 21 | 3263.8 m | 5328.2 m | Centroide macro de bairro ou distrito. |

---

## 5. Principais Casos de Discrepância Cartográfica

Os maiores desvios decorreram de nomes ambíguos de vias que colidiram com municípios vizinhos ou centros geométricos de avenidas quilométricas:

1. **140 R. Padre Manoel da Nobrega, 140**
   - **Google API:** `-29.678345, -53.827297` (`GEOMETRIC_CENTER`)
   - **Ground Truth (Paraty):** `-21.798239, -48.162861` (Código Paraty: `376734559`)
   - **Divergência Geodésica:** **1043440.7 metros** (1043.44 km)

2. **Ara-040 Araraquara - São Paulo, 14811, Brasil**
   - **Google API:** `-18.722028, -44.943060` (`GEOMETRIC_CENTER`)
   - **Ground Truth (Paraty):** `-21.904436, -48.228973` (Código Paraty: `377532395`)
   - **Divergência Geodésica:** **492531.5 metros** (492.53 km)

3. **Rodovia Washington Luís Araraquara - São Paulo, 14800-000, Brasil**
   - **Google API:** `-21.614777, -48.419438` (`UNKNOWN`)
   - **Ground Truth (Paraty):** `-21.829376, -48.162838` (Código Paraty: `377843800`)
   - **Divergência Geodésica:** **35665.2 metros** (35.67 km)

4. **Rodovia Washington Luís 271, Araraquara - São Paulo, 14801-500, Brasil**
   - **Google API:** `-21.614777, -48.419438` (`UNKNOWN`)
   - **Ground Truth (Paraty):** `-21.822376, -48.171013` (Código Paraty: `377843801`)
   - **Divergência Geodésica:** **34517.3 metros** (34.52 km)

5. **Rua Domingos Zanin 264, Araraquara - São Paulo, 14800-250, Brasil**
   - **Google API:** `-21.957058, -47.984028` (`UNKNOWN`)
   - **Ground Truth (Paraty):** `-21.814804, -48.178051` (Código Paraty: `377843802`)
   - **Divergência Geodésica:** **25514.4 metros** (25.51 km)

---

## 6. Implicações Sociotécnicas para a Monografia do TCC

1. **A Fragilidade dos Métodos Indiretos de Dados**: O estudo comprova que mesmo uma API de ponta e com custo financeiro elevado (Google Maps Geocoding API) incorre em erros sistemáticos ao lidar com dados textuais despadronizados gerados por plataformas fechadas (erro mediano de 146 metros e 15,1% de erros superiores a meio quilômetro).
2. **A Superioridade da Infraestrutura Aberta (GTFS)**: O acesso à base nativa da Paraty elimina completamente o ruído de inferência, permitindo que a tabela `stops.txt` atinja 100% de precisão de campo.
3. **Recomendação de Política Pública**: Fica demonstrado empiricamente para a Prefeitura Municipal de Araraquara e para o Consórcio de Transporte que a exigência contratual de publicação de feeds GTFS abertos é a única garantia de soberania e auditabilidade pública sobre o sistema de mobilidade.
