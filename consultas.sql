-- CONSULTA 1 (KPI 1: Volume Pluviométrico Total e Frequência de Dias Chuvosos)
SELECT
    localidade,
    COUNT(*) AS dias_monitorados,
    ROUND(SUM(precipitacao_mm), 2) AS precipitacao_total_mm,
    ROUND(AVG(precipitacao_mm), 2) AS media_diaria_mm,
    SUM(CASE WHEN precipitacao_mm >= 1.0 THEN 1 ELSE 0 END) AS dias_chuvosos,
    ROUND(100.0 * SUM(CASE WHEN precipitacao_mm >= 1.0 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_dias_chuvosos
FROM clima_diario
GROUP BY localidade;

-- CONSULTA 2 (KPI 2: Amplitude Térmica Diária Média e Extremos do Período)
SELECT
    localidade,
    ROUND(MIN(temp_min_c), 1) AS menor_temp_c,
    ROUND(MAX(temp_max_c), 1) AS maior_temp_c,
    ROUND(AVG(temp_max_c - temp_min_c), 2) AS amplitude_media_c,
    ROUND(MAX(temp_max_c - temp_min_c), 2) AS maior_amplitude_dia_c
FROM clima_diario
GROUP BY localidade;

-- CONSULTA 3 (KPI 3: Dias Críticos de Contingência Operacional para Eventos Externos)
SELECT
    data_registro,
    temp_min_c,
    temp_max_c,
    ROUND(temp_max_c - temp_min_c, 1) AS amplitude_c,
    precipitacao_mm,
    CASE
        WHEN precipitacao_mm >= 15.0 THEN 'Chuva forte (>= 15 mm)'
        WHEN (temp_max_c - temp_min_c) >= 12.0 THEN 'Amplitude térmica brusca (>= 12 °C)'
        WHEN temp_max_c >= 30.0 THEN 'Calor intenso (>= 30 °C)'
        ELSE 'Regular'
    END AS alerta_contingencia
FROM clima_diario
WHERE precipitacao_mm >= 15.0
   OR (temp_max_c - temp_min_c) >= 12.0
   OR temp_max_c >= 30.0
ORDER BY data_registro;
