import json
from pathlib import Path
import duckdb
import pandas as pd

PASTA_DADOS = Path("dados")
CAMINHO_JSON = PASTA_DADOS / "raw_open_meteo.json"
CAMINHO_META = PASTA_DADOS / "coleta_metadata.json"
CAMINHO_DB = PASTA_DADOS / "observatorio.duckdb"
CAMINHO_SQL = Path("consultas.sql")


def tratar_dados() -> pd.DataFrame:
    with CAMINHO_JSON.open("r", encoding="utf-8") as f:
        bruto = json.load(f)

    with CAMINHO_META.open("r", encoding="utf-8") as f:
        meta = json.load(f)

    df = pd.DataFrame(bruto["daily"])

    df = df.rename(
        columns={
            "time": "data_registro",
            "temperature_2m_min": "temp_min_c",
            "temperature_2m_max": "temp_max_c",
            "precipitation_sum": "precipitacao_mm",
        }
    )
    df["localidade"] = meta["localidade"]

    df["data_registro"] = pd.to_datetime(
        df["data_registro"], format="%Y-%m-%d", errors="raise"
    ).dt.date

    for col in ["temp_min_c", "temp_max_c", "precipitacao_mm"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    duplicadas = int(df.duplicated(subset=["data_registro"]).sum())
    if duplicadas > 0:
        df = df.drop_duplicates(subset=["data_registro"], keep="first")

    nulos = df.isna().sum().to_dict()
    inconsist_temp = int((df["temp_min_c"] > df["temp_max_c"]).sum())
    inconsist_chuva = int((df["precipitacao_mm"] < 0).sum())

    datas_esperadas = pd.date_range(
        start=meta["parametros"]["start_date"],
        end=meta["parametros"]["end_date"],
        freq="D",
    ).date
    dias_faltantes = sorted(set(datas_esperadas) - set(df["data_registro"]))

    print("=== RELATÓRIO DE QUALIDADE DOS DADOS (PANDAS) ===")
    print(f"Registros validados: {len(df)} | Esperado: {len(datas_esperadas)}")
    print(f"Valores ausentes (mantidos como NULL): {nulos}")
    print(f"Duplicidades encontradas/removidas: {duplicadas}")
    print(f"Inconsistências (temp_min > temp_max): {inconsist_temp}")
    print(f"Inconsistências (precipitacao < 0): {inconsist_chuva}")
    print(f"Datas ausentes no intervalo: {len(dias_faltantes)}")

    return df[["data_registro", "localidade", "temp_min_c", "temp_max_c", "precipitacao_mm"]]


def carregar_e_analisar(df: pd.DataFrame) -> None:
    con = duckdb.connect(str(CAMINHO_DB))

    con.execute("""
        CREATE TABLE IF NOT EXISTS clima_diario (
            data_registro DATE PRIMARY KEY,
            localidade VARCHAR NOT NULL,
            temp_min_c DOUBLE,
            temp_max_c DOUBLE,
            precipitacao_mm DOUBLE
        );
    """)

    data_min = df["data_registro"].min()
    data_max = df["data_registro"].max()

    con.execute("BEGIN TRANSACTION;")
    con.execute(
        "DELETE FROM clima_diario WHERE data_registro BETWEEN ? AND ?;",
        [data_min, data_max],
    )
    con.register("df_tratado", df)
    con.execute("""
        INSERT INTO clima_diario (data_registro, localidade, temp_min_c, temp_max_c, precipitacao_mm)
        SELECT data_registro, localidade, temp_min_c, temp_max_c, precipitacao_mm
        FROM df_tratado;
    """)
    con.execute("COMMIT;")

    total = con.execute("SELECT COUNT(*) FROM clima_diario;").fetchone()[0]
    print(f"\n=== CARGA NO DUCKDB ({CAMINHO_DB}) ===")
    print(f"Total de registros na tabela 'clima_diario': {total}")
    print("\nAmostra dos 5 primeiros registros:")
    print(con.execute("SELECT * FROM clima_diario ORDER BY data_registro LIMIT 5;").df().to_string(index=False))

    if CAMINHO_SQL.exists():
        print("\n=== RESULTADOS DAS CONSULTAS SQL (KPIs) ===")
        sql_texto = CAMINHO_SQL.read_text(encoding="utf-8")
        consultas = [c.strip() for c in sql_texto.split(";") if c.strip()]
        for i, query in enumerate(consultas, start=1):
            print(f"\n--- Resultado Consulta {i} ---")
            print(con.execute(query).df().to_string(index=False))

    con.close()


if __name__ == "__main__":
    df_validado = tratar_dados()
    carregar_e_analisar(df_validado)
