# Observatorio Climatico Local — Curitiba (PR)

Projeto Integrador Extensionista dedicado a coleta, auditoria de qualidade, armazenamento em DuckDB e visualizacao em Streamlit de dados meteorologicos historicos de Curitiba - PR (apoio a Feira do Largo da Ordem e eventos ao ar livre).

## Estrutura do Repositorio
- app.py: Dashboard interativo em Streamlit (3 KPIs, 2 graficos, tabela e avisos)
- src/coleta.py: Coleta na API Open-Meteo e preservacao do JSON bruto
- src/banco.py: Validacao de qualidade (flag_qualidade) e carga idempotente no DuckDB
- sql/consultas.sql: Consultas SQL dos 3 KPIs (com FILTER e logica de 3 estados)
- dados/: raw_open_meteo.json, coleta_metadata.json e observatorio.duckdb
- docs/: Relatorios tecnicos, diagramas e plano de devolutiva

## Como Reproduzir e Executar Localmente
1. Clonar repositorio:
   git clone https://github.com/rafavwg/observatorio-climatico-local.git && cd observatorio-climatico-local
2. Criar ambiente virtual e instalar dependencias:
   python -m venv .venv && pip install -r requirements.txt
3. Executar coleta, validacao e carga no banco:
   python src/coleta.py && python src/banco.py
4. Iniciar o dashboard Streamlit:
   streamlit run app.py

## Contexto Historico (Outubro/2026) e Limitacoes
Outubro de 2026 foi o mais chuvoso da serie historica do Simepar em Curitiba. Em 24/10/2026, a reanalise Open-Meteo registrou 50,5 mm contra 96,8 mm na estacao fisica do Simepar, evidenciando a diferenca entre grade espacial e medicao pontual.
