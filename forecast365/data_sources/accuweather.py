"""Cliente para consumir la API de AccuWeather con cacheo local."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional

import requests

from forecast365 import config
from forecast365.utils.dates import daterange
from forecast365.utils.io import ensure_cache_dir

LOGGER = logging.getLogger(__name__)


def _cache_path(name: str) -> Path:
    ensure_cache_dir()
    return config.CACHE_DIR / f"accuweather_{name}.json"


def _load_cache(name: str) -> Optional[dict]:
    cache_file = _cache_path(name)
    if cache_file.exists():
        try:
            with cache_file.open("r", encoding="utf-8") as fh:
                return json.load(fh)
        except json.JSONDecodeError:
            LOGGER.warning("Cache AccuWeather corrupta: %s", cache_file)
    return None


def _save_cache(name: str, payload: dict) -> None:
    cache_file = _cache_path(name)
    with cache_file.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh)


def _perform_request(endpoint: str, cache_name: str, params: Optional[Dict[str, str]] = None) -> Optional[dict]:
    if not config.ACCU_API_KEY:
        LOGGER.info("No hay API key de AccuWeather. Se omite llamada a %s", endpoint)
        return None

    cached = _load_cache(cache_name)
    if cached is not None:
        return cached

    url = f"https://dataservice.accuweather.com/{endpoint}"
    params = params or {}
    params.setdefault("apikey", config.ACCU_API_KEY)
    params.setdefault("language", "es-mx")
    params.setdefault("metric", "true")

    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
    except requests.RequestException as exc:
        LOGGER.error("Error consultando AccuWeather (%s): %s", endpoint, exc)
        return None

    payload = response.json()
    _save_cache(cache_name, payload)
    return payload


def fetch_daily_forecast(location_key: str, days: int = 15) -> Optional[dict]:
    """Obtiene el pronóstico diario de 1-15 días (15 o 25 en endpoints extendidos)."""

    endpoint = f"forecasts/v1/daily/{days}day/{location_key}"
    cache_name = f"daily_{days}_{location_key}"
    params = {"details": "true"}
    return _perform_request(endpoint, cache_name, params=params)


def fetch_daily_extended_forecast(location_key: str) -> Optional[dict]:
    """Obtiene el pronóstico extendido de 45 días (cuando la suscripción lo permite)."""

    endpoint = f"forecasts/v1/daily/45day/{location_key}"
    cache_name = f"daily45_{location_key}"
    params = {"details": "true"}
    return _perform_request(endpoint, cache_name, params=params)


def fetch_hourly_forecast(location_key: str, hours: int = 120) -> Optional[dict]:
    """Obtiene pronóstico horario con granularidad adaptativa (12h, 24h, 72h, 120h, 240h)."""

    if hours <= 12:
        valid_hours = 12
    elif hours <= 24:
        valid_hours = 24
    elif hours <= 72:
        valid_hours = 72
    elif hours <= 120:
        valid_hours = 120
    else:
        valid_hours = 240
    endpoint = f"forecasts/v1/hourly/{valid_hours}hour/{location_key}"
    cache_name = f"hourly_{valid_hours}_{location_key}"
    params = {"details": "true"}
    return _perform_request(endpoint, cache_name, params=params)


def fetch_current_conditions(location_key: str) -> Optional[dict]:
    """Obtiene las condiciones actuales detalladas para una ubicación."""

    endpoint = f"currentconditions/v1/{location_key}"
    cache_name = f"current_{location_key}"
    params = {"details": "true"}
    return _perform_request(endpoint, cache_name, params=params)


def map_daily_payload(payload: dict) -> Dict[datetime, Dict[str, float]]:
    """Convierte la respuesta diaria en un diccionario indexado por fecha."""

    mapped: Dict[datetime, Dict[str, float]] = {}
    if not payload:
        return mapped

    for entry in payload.get("DailyForecasts", []):
        date_key = datetime.fromisoformat(entry["Date"].replace("Z", "+00:00")).date()
        mapped[date_key] = {
            "om_precipitation_sum": entry.get("Day", {}).get("TotalLiquid", {}).get("Value") or 0.0,
            "om_rain_sum": entry.get("Day", {}).get("Rain", {}).get("Value") or 0.0,
            "om_temperature_2m_max": entry.get("Temperature", {}).get("Maximum", {}).get("Value"),
            "om_temperature_2m_min": entry.get("Temperature", {}).get("Minimum", {}).get("Value"),
            "RH2M_proxy": entry.get("Day", {}).get("RelativeHumidity", {}).get("Average"),
            "CloudCover_proxy": entry.get("Day", {}).get("CloudCover"),
            "UVIndex": entry.get("AirAndPollen", [{}])[0].get("Value"),
        }
    return mapped


def map_hourly_payload(payload: dict) -> Dict[datetime, Dict[str, float]]:
    """Procesa la respuesta horaria para estimar humedad, temperatura y dew point promedio."""

    aggregated: Dict[datetime, Dict[str, float]] = {}
    if not payload:
        return aggregated

    for entry in payload:
        ts = datetime.fromisoformat(entry["DateTime"].replace("Z", "+00:00"))
        day = ts.date()
        bucket = aggregated.setdefault(day, {"dewpoint": [], "humidity": [], "uv": [], "cloud": []})
        if "DewPoint" in entry:
            bucket["dewpoint"].append(entry["DewPoint"]["Value"])
        if "RelativeHumidity" in entry:
            bucket["humidity"].append(entry["RelativeHumidity"])
        if "UVIndex" in entry:
            bucket["uv"].append(entry["UVIndex"])
        if "CloudCover" in entry:
            bucket["cloud"].append(entry["CloudCover"])

    stats: Dict[datetime, Dict[str, float]] = {}
    for day, values in aggregated.items():
        stats[day] = {
            "T2MDEW_proxy": sum(values["dewpoint"]) / len(values["dewpoint"]) if values["dewpoint"] else None,
            "RH2M_proxy": sum(values["humidity"]) / len(values["humidity"]) if values["humidity"] else None,
            "UVIndex_proxy": sum(values["uv"]) / len(values["uv"]) if values["uv"] else None,
            "CloudCover_proxy": sum(values["cloud"]) / len(values["cloud"]) if values["cloud"] else None,
        }
    return stats


def assemble_accuweather_forecast(location_key: str) -> Dict[datetime, Dict[str, float]]:
    """Combina pronósticos diarios y horarios para obtener las señales necesarias.

    Devuelve un diccionario indexado por fecha con las variables mapeadas al esquema de entrenamiento.
    """

    daily_short = map_daily_payload(fetch_daily_forecast(location_key, days=15) or {})
    daily_extended = map_daily_payload(fetch_daily_extended_forecast(location_key) or {})
    hourly_stats = map_hourly_payload(fetch_hourly_forecast(location_key, hours=240) or {})

    combined: Dict[datetime, Dict[str, float]] = {}

    for day in sorted(set(daily_short.keys()) | set(daily_extended.keys()) | set(hourly_stats.keys())):
        combined[day] = {}
        for source in (daily_extended, daily_short, hourly_stats):
            if day in source:
                combined[day].update(source[day])

        # Calcular derivadas
        max_t = combined[day].get("om_temperature_2m_max")
        min_t = combined[day].get("om_temperature_2m_min")
        if max_t is not None and min_t is not None:
            combined[day]["om_diurnal_temp_range"] = max_t - min_t

        cloud = combined[day].get("CloudCover_proxy")
        uv = combined[day].get("UVIndex_proxy") or combined[day].get("UVIndex")
        if cloud is not None:
            combined[day]["ALLSKY_SFC_SW_DWN"] = 100 - cloud
        elif uv is not None:
            combined[day]["ALLSKY_SFC_SW_DWN"] = uv * 10  # aproximación

        if "T2MDEW_proxy" in combined[day]:
            combined[day]["T2MDEW"] = combined[day].pop("T2MDEW_proxy")
        if "RH2M_proxy" in combined[day]:
            combined[day]["RH2M"] = combined[day].pop("RH2M_proxy")

        if "om_precipitation_sum" in combined[day]:
            combined[day][config.PRECIP_NASA_COL] = combined[day]["om_precipitation_sum"]

    LOGGER.info("AccuWeather proporcionó %d días de pronóstico", len(combined))
    return combined


# TODO: Agregar integración con otros proveedores estacionales (ECMWF/CFS) para horizontes >45d.


def search_location(query: str) -> Optional[list]:
    """Busca ubicaciones por nombre usando la API de AccuWeather."""
    
    if not config.ACCU_API_KEY:
        LOGGER.info("No hay API key de AccuWeather. No se puede buscar ubicaciones.")
        return None

    endpoint = "locations/v1/cities/search"
    cache_name = f"search_{query.replace(' ', '_').lower()}"
    params = {"q": query}
    
    result = _perform_request(endpoint, cache_name, params=params)
    return result if isinstance(result, list) else None
