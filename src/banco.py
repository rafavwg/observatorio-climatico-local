import json
from pathlib import Path
import duckdb
import pandas as pd

def avaliar_flag_qualidade(row):
    flags = []
    if pd.isna(row["temp_min_c"]) or pd.isna(row["temp_max_c"]) or pd.isna(row["precipitacao_mm"]):
        flags.append("DADO_AUSENTE_FONTE")
    if pd.notna(row["temp_min_c"]) and pd.notna(row["temp_max_c"]) and row["temp_min_c"] > row["temp_max_c"]:
        flags.append("ERRO_COERENCIA_TERMICA")
    if pd.notna(row["precipitacao_mm"]) and row["precipitacao_mm"] < 0:
        flags.append("ERRO_PRECIPITACAO_NEGATIVA")
    if (
        (pd.notna(row["temp_min_c"]) and not (-5.0 <= row["temp_min_c"] <= 35.0))
        or (pd.notna(row["temp_max_c"]) and not (0.0 <= row["temp_max_c"] <= 42.0))
        or (pd.notna(row["precipitacao_mm"]) and not (0.0 <= row["precipitacao_mm"] <= 250.0))
    ):
        flags.append("ALERTA_FAIXA_PLAUSIVEL")
    return "OK" if not flags else "; ".join(flags)

def main():
    raw = json.loads(Path("dados/raw_open_meteo.json").read_text(encoding="utf-8"))
    meta = json.loads(Path("dados/coleta_metadata.json").read_text(encoding="utf-8"))

    # Checagens de fuso horário e unidades retornadas pela API
    tz_ok = raw.get("timezone") == "America/Sao_Paulo"
    units = raw.get("daily_units", {})
    units_ok = (
        units.get("temperature_2m_min") == "°C"
        and units.get("temperature_2m_max") == "°C"
        and units.get("precipitation_sum") == "mm"
    )
    assert tz_ok, f"Fuso horário inesperado: {raw.get('timezone')}"
    assert units_ok, f"Unidades inesperadas: {units}"

    daily = raw["daily"]
    df = pd.DataFrame({
        "localidade": "Curitiba - PR (Centro)",
        "data_registro": pd.to_datetime(daily["time"]).date,
        "temp_min_c": pd.to_numeric(daily["temperature_2m_min"], errors="coerce"),
        "temp_max_c": pd.to_numeric(daily["temperature_2m_max"], errors="coerce"),
        "precipitacao_mm": pd.to_numeric(daily["precipitation_sum"], errors="coerce"),
        "latitude_api": float(raw["latitude"]),
        "longitude_api": float(raw["longitude"]),
        "fonte_dados": meta["fonte_dados"],
        "data_coleta": meta["data_coleta_utc"],
    })

    # Checagem de duplicidade e cobertura de 30 dias
    duplicados = int(df.duplicated(subset=["localidade", "data_registro"]).sum())
    datas_esperadas = pd.date_range("2026-10-01", "2026-10-30", freq="D").date
    datas_ausentes = sorted(set(datas_esperadas) - set(df["data_registro"]))

    # Aplicação da flag de qualidade (preservando os valores originais sem converter erros em NULL)
    df["flag_qualidade"] = df.apply(avaliar_flag_qualidade, axis=1)

    print("=== RELATÓRIO DE QUALIDADE E METADADOS (PANDAS) ===")
    print(f"Checagem Fuso ('America/Sao_Paulo'): {'OK' if tz_ok else 'FALHA'} | Checagem Unidades (°C, mm): {'OK' if units_ok else 'FALHA'}")
    print(f"Registros processados: {len(df)}/30 | Duplicados: {duplicados} | Datas ausentes: {len(datas_ausentes)}")
    print(f"Distribuição flag_qualidade: {df['flag_qualidade'].value_counts().to_dict()}")

    # Carga idempotente no DuckDB
    con = duckdb.connect("dados/observatorio.duckdb")
    con.execute("""
        CREATE TABLE IF NOT EXISTS clima_diario (
            localidade VARCHAR NOT NULL,
            data_registro DATE NOT NULL,
            temp_min_c DOUBLE,
            temp_max_c DOUBLE,
            precipitacao_mm DOUBLE,
            latitude_api DOUBLE NOT NULL,
            longitude_api DOUBLE NOT NULL,
            fonte_dados VARCHAR NOT NULL,
            data_coleta VARCHAR NOT NULL,
            flag_qualidade VARCHAR NOT NULL,
            PRIMARY KEY (localidade, data_registro)
        )
    """)

    con.execute("BEGIN TRANSACTION")
    con.execute(
        "DELETE FROM clima_diario WHERE localidade = ? AND data_registro BETWEEN ? AND ?",
        ["Curitiba - PR (Centro)", "2026-10-01", "2026-10-30"],
    )
    con.register("df_stage", df)
    con.execute("INSERT INTO clima_diario SELECT * FROM df_stage")
    con.execute("COMMIT")

    print("\n=== CARGA NO DUCKDB (dados/observatorio.duckdb) ===")
    print(con.execute("SELECT data_registro, localidade, temp_min_c, temp_max_c, precipitacao_mm, latitude_api, longitude_api, flag_qualidade FROM clima_diario LIMIT 3").df().to_string(index=False))

    print("\n=== RESULTADOS DAS CONSULTAS SQL (KPIs CORRIGIDOS) ===")
    sql_text = Path("sql/consultas.sql").read_text(encoding="utf-8")
    queries = [q.strip() for q in sql_text.split(";") if q.strip()]
    for idx, q in enumerate(queries, start=1):
        print(f"\n--- Resultado Consulta {idx} ---")
        print(con.execute(q).df().to_string(index=False))

    con.close()

if __name__ == "__main__":
    main()
