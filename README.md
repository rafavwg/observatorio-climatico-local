# Observatório Climático Local — Curitiba (PR)

## 1. Objetivo e Público-Alvo
Este projeto implementa um pipeline reproduzível de coleta, tratamento, armazenamento analítico e consulta de dados meteorológicos históricos para subsidiar **organizadores de feiras comunitárias, eventos culturais ao ar livre e grupos de esporte amador na região central de Curitiba — PR**. O objetivo é transformar séries climáticas históricas em indicadores objetivos para planejamento logístico e mitigação de riscos climáticos.

## 2. Fonte, Localidade, Período e Variáveis
- **Fonte de dados:** Open-Meteo Historical Weather API (`https://archive-api.open-meteo.com/v1/archive`)
- **Localidade:** Curitiba — PR (Centro / Praça Tiradentes) — Latitude `-25.4284`, Longitude `-49.2733`
- **Fuso horário:** `America/Sao_Paulo`
- **Período analisado:** `2026-10-01` a `2026-10-30` (30 dias consecutivos)
- **Variáveis coletadas:**
  - `temperature_2m_min`: Temperatura mínima diária a 2 m (°C)
  - `temperature_2m_max`: Temperatura máxima diária a 2 m (°C)
  - `precipitation_sum`: Precipitação diária acumulada (mm)

## 3. Estrutura do Repositório
    ├── dados/
    │   ├── raw_open_meteo.json      # Resposta original da API preservada
    │   ├── coleta_metadata.json     # Metadados e parâmetros da coleta
    │   └── observatorio.duckdb      # Banco analítico DuckDB gerado
    ├── docs/escopo-1/AE2/           # Relatório técnico-analítico da entrega
    ├── coleta.py                    # Coleta via API e salvamento do JSON bruto
    ├── banco.py                     # Tratamento com pandas, carga no DuckDB e execução SQL
    ├── consultas.sql                # Consultas analíticas dos KPIs
    ├── requirements.txt             # Dependências Python
    ├── .gitignore                   # Exclusão de ambiente virtual e arquivos temporários
    └── README.md                    # Documentação do projeto

## 4. Preparação do Ambiente e Instalação
1. Clone o repositório e acesse a pasta do projeto.
2. Crie e ative um ambiente virtual Python (3.10+):

    python -m venv .venv
    # Windows: .venv\Scripts\activate
    # Linux/macOS: source .venv/bin/activate

3. Instale as dependências:

    pip install -r requirements.txt

## 5. Ordem e Comandos de Execução
1. Coletar os dados brutos da API:

    python coleta.py

2. Tratar os dados, carregar no DuckDB e executar as consultas analíticas:

    python banco.py

*(Observação: o script `banco.py` é idempotente — executá-lo múltiplas vezes atualiza o recorte sem gerar registros duplicados na tabela `clima_diario`.)*

## 6. Como Acessar o Banco DuckDB
O arquivo `dados/observatorio.duckdb` pode ser consultado via Python:

    import duckdb
    con = duckdb.connect("dados/observatorio.duckdb")
    print(con.execute("SELECT * FROM clima_diario ORDER BY data_registro;").df())

## 7. Principais Limitações
- Os dados da Open-Meteo Historical API derivam de modelos de reanálise meteorológica em grade espacial (não constituem medições diretas de uma estação física instalada no local exato), podendo haver divergências em microclimas urbanos.
- O recorte de 30 dias retrata o comportamento histórico de outubro de 2026 e não substitui boletins oficiais de previsão do tempo ou alertas da Defesa Civil.

- ## 8. Desenho da Solução e Estágio Atual (AE2-2)
- **Estágio atual:** Arquitetura de dados, dicionário de dados (v1), modelo lógico (`clima_diario`), plano de qualidade (8 checagens) e wireframe do dashboard Streamlit concluídos e documentados em `/docs/escopo-1/AE2-2`.
- **Fluxo planejado:** API Histórica Open-Meteo → Coleta (`Python` + `Requests` + JSON bruto) → Qualidade (`pandas`) → Banco Analítico (`DuckDB` + `SQL`) → Painel Interativo (`Streamlit`).
