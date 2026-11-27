import json
from datetime import datetime, timezone
from pathlib import Path
import requests

LOCALIDADE = "Curitiba - PR (Centro)"
LATITUDE = -25.4284
LONGITUDE = -49.2733
DATA_INICIO = "2026-10-01"
DATA_FIM = "2026-10-30"
VARIAVEIS_DAILY = [
    "temperature_2m_min",
    "temperature_2m_max",
    "precipitation_sum",
]
FUSO_HORARIO = "America/Sao_Paulo"

URL_API = "https://archive-api.open-meteo.com/v1/archive"
PASTA_DADOS = Path("dados")


def coletar_dados() -> None:
    PASTA_DADOS.mkdir(parents=True, exist_ok=True)

    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "start_date": DATA_INICIO,
        "end_date": DATA_FIM,
        "daily": ",".join(VARIAVEIS_DAILY),
        "timezone": FUSO_HORARIO,
    }

    resposta = requests.get(URL_API, params=params, timeout=30)
    resposta.raise_for_status()
    dados_brutos = resposta.json()

    caminho_json = PASTA_DADOS / "raw_open_meteo.json"
    with caminho_json.open("w", encoding="utf-8") as f:
        json.dump(dados_brutos, f, ensure_ascii=False, indent=2)

    metadados = {
        "data_hora_coleta_utc": datetime.now(timezone.utc).isoformat(),
        "fonte": URL_API,
        "localidade": LOCALIDADE,
        "parametros": params,
        "arquivo_json_preservado": str(caminho_json),
    }
    with (PASTA_DADOS / "coleta_metadata.json").open("w", encoding="utf-8") as f:
        json.dump(metadados, f, ensure_ascii=False, indent=2)

    print("=== COLETA CONCLUÍDA ===")
    print(f"Data/Hora (UTC): {metadados['data_hora_coleta_utc']}")
    print(f"Localidade: {LOCALIDADE} ({LATITUDE}, {LONGITUDE})")
    print(f"Período: {DATA_INICIO} a {DATA_FIM}")
    print(f"JSON original salvo em: {caminho_json}")


if __name__ == "__main__":
    coletar_dados()
