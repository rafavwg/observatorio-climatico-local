-- Consulta 1 (KPI 1: Pluviosidade Total e Frequência de Dias Chuvosos com COUNT(*) FILTER)
SELECT
    localidade,
    COUNT(*) AS dias_monitorados,
    COUNT(*) FILTER (WHERE precipitacao_mm IS NOT NULL AND flag_qualidade = 'OK') AS dias_validos_chuva,
    ROUND(SUM(precipitacao_mm) FILTER (WHERE flag_qualidade = 'OK'), 2) AS precipitacao_total_mm,
    ROUND(AVG(precipitacao_mm) FILTER (WHERE flag_qualidade = 'OK'), 2) AS media_diaria_mm,
    COUNT(*) FILTER (WHERE precipitacao_mm >= 1.0 AND flag_qualidade = 'OK') AS dias_chuvosos,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE precipitacao_mm >= 1.0 AND flag_qualidade = 'OK')
        / NULLIF(COUNT(*) FILTER (WHERE precipitacao_mm IS NOT NULL AND flag_qualidade = 'OK'), 0),
        1
    ) AS pct_dias_chuvosos
FROM clima_diario
GROUP BY localidade;

-- Consulta 2 (KPI 2: Amplitude Térmica Diária e Extremos do Período)
SELECT
    localidade,
    ROUND(MIN(temp_min_c) FILTER (WHERE flag_qualidade = 'OK'), 1) AS menor_temp_c,
    ROUND(MAX(temp_max_c) FILTER (WHERE flag_qualidade = 'OK'), 1) AS maior_temp_c,
    ROUND(AVG(temp_max_c - temp_min_c) FILTER (WHERE flag_qualidade = 'OK'), 2) AS amplitude_media_c,
    ROUND(MAX(temp_max_c - temp_min_c) FILTER (WHERE flag_qualidade = 'OK'), 2) AS maior_amplitude_dia_c
FROM clima_diario
GROUP BY localidade;

-- Consulta 3A (KPI 3: Lógica de 3 Estados + Contagem Individual de Disparo por Critério)
WITH classificado AS (
    SELECT
        data_registro,
        CASE
            WHEN flag_qualidade <> 'OK' OR precipitacao_mm IS NULL OR temp_min_c IS NULL OR temp_max_c IS NULL THEN 'Indeterminado'
            WHEN precipitacao_mm >= 15.0 OR (temp_max_c - temp_min_c) >= 12.0 OR temp_max_c >= 30.0 THEN 'Crítico'
            ELSE 'Regular'
        END AS status_contingencia,
        CASE WHEN flag_qualidade = 'OK' AND precipitacao_mm >= 15.0 THEN 1 ELSE 0 END AS crit_chuva_forte,
        CASE WHEN flag_qualidade = 'OK' AND (temp_max_c - temp_min_c) >= 12.0 THEN 1 ELSE 0 END AS crit_amplitude_brusca,
        CASE WHEN flag_qualidade = 'OK' AND temp_max_c >= 30.0 THEN 1 ELSE 0 END AS crit_calor_intenso
    FROM clima_diario
)
SELECT
    COUNT(*) AS total_dias,
    COUNT(*) FILTER (WHERE status_contingencia = 'Crítico') AS dias_criticos,
    ROUND(100.0 * COUNT(*) FILTER (WHERE status_contingencia = 'Crítico') / COUNT(*), 1) AS pct_criticos,
    COUNT(*) FILTER (WHERE status_contingencia = 'Regular') AS dias_regulares,
    COUNT(*) FILTER (WHERE status_contingencia = 'Indeterminado') AS dias_indeterminados,
    SUM(crit_chuva_forte) AS disparos_chuva_forte_15mm,
    SUM(crit_amplitude_brusca) AS disparos_amplitude_12c,
    SUM(crit_calor_intenso) AS disparos_calor_30c
FROM classificado;

-- Consulta 3B (Detalhamento dos Dias Críticos e Indeterminados)
SELECT
    data_registro,
    temp_min_c,
    temp_max_c,
    ROUND(temp_max_c - temp_min_c, 1) AS amplitude_c,
    precipitacao_mm,
    flag_qualidade,
    CASE
        WHEN flag_qualidade <> 'OK' OR precipitacao_mm IS NULL OR temp_min_c IS NULL OR temp_max_c IS NULL THEN 'Indeterminado'
        WHEN precipitacao_mm >= 15.0 THEN 'Crítico: Chuva forte (>= 15 mm)'
        WHEN (temp_max_c - temp_min_c) >= 12.0 THEN 'Crítico: Amplitude brusca (>= 12 °C)'
        WHEN temp_max_c >= 30.0 THEN 'Crítico: Calor intenso (>= 30 °C)'
        ELSE 'Regular'
    END AS status_contingencia
FROM clima_diario
WHERE flag_qualidade <> 'OK'
   OR precipitacao_mm IS NULL OR temp_min_c IS NULL OR temp_max_c IS NULL
   OR precipitacao_mm >= 15.0 OR (temp_max_c - temp_min_c) >= 12.0 OR temp_max_c >= 30.0
ORDER BY data_registro;
