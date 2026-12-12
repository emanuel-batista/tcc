# Relatório de Auditoria de Acurácia Geoespacial — Google Geocoding API
**Projeto:** Pipeline de Padronização GTFS de Araraquara-SP
**Fonte:** Google Maps Geocoding API Oficial

Este documento audita a fidelidade posicional e a dispersão dos pontos de ônibus geocodificados via API oficial da Google, discriminados por classe de precisão (`location_type`).

---

## 1. Estatísticas Descritivas por Nível de Precisão

- **Total de Paradas Processadas:** 913
- **Precisão Submétrica (ROOFTOP):** 492 (53.9%)
- **Interpolação de Trecho (RANGE_INTERPOLATED):** 86 (9.4%)
- **Centróide Geométrico da Via (GEOMETRIC_CENTER):** 276 (30.2%)
- **Aproximação Macro (APPROXIMATE):** 22 (2.4%)

---

## 2. Métricas de Dispersão do Viewport da API

| Métrica | Valor (Metros) |
| :--- | :---: |
| **Mínimo** | 0.00 m |
| **Mediana (P50)** | 7.05 m |
| **Média** | 176.84 m |
| **Percentil 90 (P90)** | 80.63 m |
| **Desvio Padrão** | 3268.59 m |
| **Máximo** | 97533.37 m |

---

## 3. Conclusão Metodológica

A utilização das coordenadas oficiais `location.lat/lng` com metadados de `location_type` substituiu a inferência manual por um padrão auditável e internacionalmente reconhecido para a composição do feed GTFS de Araraquara-SP.
