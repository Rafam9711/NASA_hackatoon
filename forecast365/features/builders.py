"""Construcción de features para el modelo y horizontes extendidos."""

from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Dict, Iterable, List, Optional

import numpy as np
import pandas as pd

from forecast365 import config
from forecast365.data_sources.accuweather import assemble_accuweather_forecast
from forecast365.data_sources.climatologia import climatology_lookup
from forecast365.data_sources.openmeteo import (
    fetch_forecast as fetch_openmeteo_forecast,
    load_historical_openmeteo,
)
from forecast365.utils.dates import daterange

LOGGER = logging.getLogger(__name__)


def load_historical_dataset() -> pd.DataFrame:
    """Carga datos históricos de NASA y Open-Meteo y construye features base."""

    nasa_df = pd.read_csv(config.NASA_HIST_PATH, parse_dates=["date"]).sort_values("date")
    nasa_numeric_cols = nasa_df.columns.difference(["date"])
    nasa_df[nasa_numeric_cols] = nasa_df[nasa_numeric_cols].apply(pd.to_numeric, errors="coerce")
    nasa_df[nasa_numeric_cols] = nasa_df[nasa_numeric_cols].where(nasa_df[nasa_numeric_cols] > -900, np.nan)

    open_df = load_historical_openmeteo()

    merged = nasa_df.merge(open_df, on="date", how="inner")
    merged.sort_values("date", inplace=True)

    threshold_mm = 0.1
    merged["lluvia"] = (merged[config.PRECIP_NASA_COL].astype(float) > threshold_mm).astype(int)
    merged["month"] = merged["date"].dt.month
    merged["day_of_year"] = merged["date"].dt.dayofyear
    merged["prev_day_rain_flag"] = merged["lluvia"].shift(1).fillna(0)

    for base_col in [config.PRECIP_NASA_COL, config.PRECIP_OPEN_METEO_COL, config.RAIN_OPEN_METEO_COL]:
        if base_col in merged.columns:
            merged[f"{base_col}_lag_1"] = merged[base_col].shift(1)
            merged[f"{base_col}_rolling_3"] = merged[base_col].rolling(window=3, min_periods=1).mean().shift(1)
            merged[f"{base_col}_rolling_7"] = merged[base_col].rolling(window=7, min_periods=1).mean().shift(1)

    numeric_cols = merged.select_dtypes(include=[np.number]).columns
    merged[numeric_cols] = merged[numeric_cols].ffill().bfill()
    return merged


def _forecast_from_accuweather(location_key: str) -> Dict[date, Dict[str, float]]:
    try:
        forecast = assemble_accuweather_forecast(location_key)
    except Exception as exc:  # pragma: no cover
        LOGGER.error("Fallo AccuWeather: %s", exc)
        forecast = {}
    return forecast


def _forecast_from_openmeteo(lat: float, lon: float) -> Dict[date, Dict[str, float]]:
    df = fetch_openmeteo_forecast(lat, lon)
    if df is None:
        return {}

    df["date"] = df["date"].dt.date
    df["om_precipitation_sum"] = df["om_precipitation_sum"].astype(float)
    df["om_rain_sum"] = df["om_rain_sum"].astype(float)
    df["om_diurnal_temp_range"] = df["om_diurnal_temp_range"].astype(float)
    df["om_sunrise_hour"] = df.get("om_sunrise_hour", np.nan)

    mapped: Dict[date, Dict[str, float]] = {}
    for _, row in df.iterrows():
        mapped[row["date"]] = row.drop(labels=["date"]).to_dict()
    return mapped


def build_forecast_dataframe(
    horizon: int,
    location_key: Optional[str],
    anomaly_factor: float = 1.0,
    lat: float = config.DEFAULT_LAT,
    lon: float = config.DEFAULT_LON,
) -> pd.DataFrame:
    """Crea un DataFrame con valores base para 0-365 días, mezclando fuentes."""

    today = date.today()
    dates = [today + timedelta(days=offset) for offset in range(0, horizon)]

    baseline = pd.DataFrame({"date": pd.to_datetime(dates)})
    baseline["month"] = baseline["date"].dt.month
    baseline["day_of_year"] = baseline["date"].dt.dayofyear

    # Pronóstico corto
    accuweather_data: Dict[date, Dict[str, float]] = {}
    if location_key and config.ACCU_API_KEY:
        accuweather_data = _forecast_from_accuweather(location_key)

    openmeteo_data = _forecast_from_openmeteo(lat, lon)

    combined_rows: List[Dict[str, float]] = []
    climatology = build_monthly_climatology_cached()

    for single_date in baseline["date"].dt.date:
        row: Dict[str, float] = {
            "date": single_date,
            "month": single_date.month,
            "day_of_year": single_date.timetuple().tm_yday,
        }

        if single_date in accuweather_data:
            row.update(accuweather_data[single_date])
        elif single_date in openmeteo_data:
            row.update(openmeteo_data[single_date])

        clima_info = climatology_lookup(climatology, single_date, anomaly_factor)
        row.update({
            "climatology_prob": clima_info["prob_clima"],
            "climatology_precip": clima_info["precip_media"],
            "climatology_temp_max": clima_info["temp_max_media"],
            "climatology_temp_min": clima_info["temp_min_media"],
        })

        # Establecer valores fallback para columnas clave
        row.setdefault(config.PRECIP_NASA_COL, clima_info["precip_media"])
        row.setdefault(config.PRECIP_OPEN_METEO_COL, clima_info["precip_media"])
        row.setdefault(config.RAIN_OPEN_METEO_COL, clima_info["precip_media"])
        if "om_temperature_2m_max" not in row:
            row["om_temperature_2m_max"] = clima_info["temp_max_media"]
        if "om_temperature_2m_min" not in row:
            row["om_temperature_2m_min"] = clima_info["temp_min_media"]
        if "om_diurnal_temp_range" not in row and row.get("om_temperature_2m_max") is not None and row.get("om_temperature_2m_min") is not None:
            row["om_diurnal_temp_range"] = row["om_temperature_2m_max"] - row["om_temperature_2m_min"]
        row.setdefault("RH2M", 70.0)
        row.setdefault("T2MDEW", row.get("om_temperature_2m_min", 15.0))
        row.setdefault("ALLSKY_SFC_SW_DWN", 50.0)

        combined_rows.append(row)

    forecast_df = pd.DataFrame(combined_rows)
    forecast_df["date"] = pd.to_datetime(forecast_df["date"])

    return forecast_df


_climatology_cache: Optional[pd.DataFrame] = None

def build_monthly_climatology_cached() -> pd.DataFrame:
    global _climatology_cache
    if _climatology_cache is None:
        from forecast365.data_sources.climatologia import build_monthly_climatology

        _climatology_cache = build_monthly_climatology()
    return _climatology_cache


def extend_with_lags(
    historical: pd.DataFrame,
    forecast_df: pd.DataFrame,
    base_columns: Iterable[str],
) -> pd.DataFrame:
    """Genera lags y promedios móviles usando datos históricos + pronóstico."""

    combined = pd.concat([historical, forecast_df], ignore_index=True, sort=False)
    combined.sort_values("date", inplace=True)
    combined.set_index("date", inplace=True)

    for col in base_columns:
        if col in combined.columns:
            combined[f"{col}_lag_1"] = combined[col].shift(1)
            combined[f"{col}_rolling_3"] = combined[col].rolling(window=3, min_periods=1).mean().shift(1)
            combined[f"{col}_rolling_7"] = combined[col].rolling(window=7, min_periods=1).mean().shift(1)

    combined["prev_day_rain_flag"] = (combined[config.PRECIP_NASA_COL] > 0.1).astype(float).shift(1)
    combined.reset_index(inplace=True)
    combined["month"] = combined["date"].dt.month
    combined["day_of_year"] = combined["date"].dt.dayofyear

    forecast_enriched = combined[combined["date"].isin(forecast_df["date"])].copy()
    return forecast_enriched


def prepare_features_for_model(
    historical: pd.DataFrame,
    forecast_df: pd.DataFrame,
    feature_columns: List[str],
) -> pd.DataFrame:
    base_columns = [config.PRECIP_NASA_COL, config.PRECIP_OPEN_METEO_COL, config.RAIN_OPEN_METEO_COL]
    extended = extend_with_lags(historical, forecast_df, base_columns)

    missing_cols = [col for col in feature_columns if col not in extended.columns]
    if missing_cols:
        LOGGER.debug("Columnas faltantes tras extensión: %s", missing_cols)
        for missing in missing_cols:
            extended[missing] = np.nan

    mask = extended["date"].isin(forecast_df["date"])
    features = (
        extended.loc[mask, ["date"] + feature_columns]
        .drop_duplicates(subset="date", keep="last")
        .reset_index(drop=True)
    )
    return features


# TODO: Adaptar para generar features con pronósticos estacionales reales cuando estén disponibles.
