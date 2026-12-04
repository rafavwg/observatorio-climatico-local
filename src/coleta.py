import json
from datetime import datetime, timezone
from pathlib import Path
import requests

URL_API = "https://archive-api.open-meteo.com/v1/archive"
PARAMS = {
    "latitude": -25.4284,
    "longitude": -49.2733,
    "start_date": "2026-10-01",
    "end_date": "2026-10-30",
    "daily": "temperature_2m_min,temperature_2m_max,precipitation_sum",
    "timezone": "America/Sao_Paulo",
}

def main():
    Path("dados").mkdir(exist_ok=True)
    resp = requests.get(URL_API, params=PARAMS, timeout=30)
    resp.raise_for_status()
    raw_data = resp.json()

    # Preservação integral da resposta original da API
    Path("dados/raw_open_meteo.json").write_text(
        json.dumps(raw_data, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    coleta_ts = datetime.now(timezone.utc).isoformat()
    metadata = {
        "fonte_dados": "Open-Meteo Historical Weather API",
        "url_endpoint": URL_API,
        "localidade": "Curitiba - PR (Centro)",
        "coordenadas_solicitadas": {"latitude": PARAMS["latitude"], "longitude": PARAMS["longitude"]},
        "coordenadas_retornadas_api": {
            "latitude_api": raw_data.get("latitude"),
            "longitude_api": raw_data.get("longitude"),
            "elevacao_m": raw_data.get("elevation"),
        },
        "timezone_retornado": raw_data.get("timezone"),
        "unidades_retornadas": raw_data.get("daily_units"),
        "periodo": {"inicio": PARAMS["start_date"], "fim": PARAMS["end_date"]},
        "data_coleta_utc": coleta_ts,
    }
    Path("dados/coleta_metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print("=== COLETA CONCLUÍDA ===")
    print(f"Fonte: {metadata['fonte_dados']} | Coleta (UTC): {coleta_ts}")
    print(f"Coords solicitadas: ({PARAMS['latitude']}, {PARAMS['longitude']}) -> Coords API (grade): ({raw_data.get('latitude')}, {raw_data.get('longitude')})")
    print(f"Fuso horário: {raw_data.get('timezone')} | Unidades: {raw_data.get('daily_units')}")

if __name__ == "__main__":
    main()
