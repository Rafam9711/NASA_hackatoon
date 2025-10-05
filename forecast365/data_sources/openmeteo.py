"""Funciones auxiliares para consumir Open-Meteo tanto histórico como forecast."""

from __future__ import annotations

import json
import logging
from datetime import date, datetime
from pathlib import Path
from typing import Dict, Iterable, Optional

import pandas as pd
import requests

from forecast365 import config
from forecast365.utils.io import ensure_cache_dir

LOGGER = logging.getLogger(__name__)


FORECAST_ENDPOINT = "https://api.open-meteo.com/v1/forecast"
FORECAST_DAILY_PARAMS = [
    "temperature_2m_max",
    "temperature_2m_min",
    "apparent_temperature_max",
    "apparent_temperature_min",
    "precipitation_sum",
    "rain_sum",
    "sunrise",
    "precipitation_probability_mean",
]


def _cache_file(name: str) -> Path:
    ensure_cache_dir()
    return config.CACHE_DIR / f"openmeteo_{name}.json"


def _fetch_with_cache(url: str, name: str, params: Optional[dict] = None) -> Optional[dict]:
    cache_path = _cache_file(name)
    if cache_path.exists():
        try:
            return json.loads(cache_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            LOGGER.warning("Cache Open-Meteo corrupta: %s", cache_path)

    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
    except requests.RequestException as exc:
        LOGGER.error("Error consultando Open-Meteo: %s", exc)
        return None

    payload = response.json()
    cache_path.write_text(json.dumps(payload), encoding="utf-8")
    return payload


def fetch_forecast(lat: float, lon: float, days: int = 16) -> Optional[pd.DataFrame]:
    params = {
        "latitude": lat,
        "longitude": lon,
        "timezone": "auto",
        "daily": ",".join(FORECAST_DAILY_PARAMS),
    }
    payload = _fetch_with_cache(
        FORECAST_ENDPOINT,
        name=f"forecast_{lat:.2f}_{lon:.2f}",
        params=params,
    )
    if not payload or "daily" not in payload:
        return None

    daily = payload["daily"]
    df = pd.DataFrame(daily)
    df.rename(columns={col: f"om_{col}" if col != "time" else "date" for col in df.columns}, inplace=True)
    df["date"] = pd.to_datetime(df["date"]).dt.normalize()
    if "om_sunrise" in df.columns:
        sunrise_dt = pd.to_datetime(df["om_sunrise"], unit="s", errors="coerce")
        df["om_sunrise_hour"] = sunrise_dt.dt.hour + sunrise_dt.dt.minute / 60.0
        df.drop(columns=["om_sunrise"], inplace=True)
    df["om_diurnal_temp_range"] = df.get("om_temperature_2m_max") - df.get("om_temperature_2m_min")
    return df


def load_historical_openmeteo() -> pd.DataFrame:
    df = pd.read_csv(config.OPEN_METEO_HIST_PATH, parse_dates=["time"])
    df.rename(columns={col: f"om_{col}" if col != "time" else "date" for col in df.columns}, inplace=True)
    df["date"] = pd.to_datetime(df["date"]).dt.normalize()
    df.sort_values("date", inplace=True)
    if "om_sunrise" in df.columns:
        sunrise_dt = pd.to_datetime(df["om_sunrise"], unit="s", errors="coerce")
        df["om_sunrise_hour"] = sunrise_dt.dt.hour + sunrise_dt.dt.minute / 60.0
        df.drop(columns=["om_sunrise"], inplace=True)
    df["om_diurnal_temp_range"] = df.get("om_temperature_2m_max") - df.get("om_temperature_2m_min")
    return df


# TODO: Integrar pronósticos estacionales multi-modelo para horizontes largos.
