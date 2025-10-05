"""Cálculo de climatología y utilidades para completar horizontes largos."""

from __future__ import annotations

import logging
from datetime import date
from typing import Dict

import pandas as pd

from forecast365 import config
from forecast365.data_sources.openmeteo import load_historical_openmeteo

LOGGER = logging.getLogger(__name__)


def build_monthly_climatology() -> pd.DataFrame:
    """Calcula probabilidad media de lluvia y precipitación promedio por mes."""

    df = load_historical_openmeteo()
    df["lluvia"] = (df["om_rain_sum"].astype(float) > 0.1).astype(int)
    climatology = (
        df.groupby(df["date"].dt.month)
        .agg(
            prob_lluvia=("lluvia", "mean"),
            precip_media=("om_rain_sum", "mean"),
            temp_max_media=("om_temperature_2m_max", "mean"),
            temp_min_media=("om_temperature_2m_min", "mean"),
        )
        .rename_axis("month")
        .reset_index()
    )
    LOGGER.info("Climatología mensual calculada")
    return climatology


def climatology_lookup(climatology: pd.DataFrame, target_date: date, anomaly_factor: float = 1.0) -> Dict[str, float]:
    """Devuelve valores climatológicos ajustados para una fecha concreta."""

    month = target_date.month
    row = climatology[climatology["month"] == month]
    if row.empty:
        return {"prob_clima": 0.5 * anomaly_factor, "precip_media": 0.0}

    prob = float(row.iloc[0]["prob_lluvia"]) * anomaly_factor
    return {
        "prob_clima": max(0.0, min(prob, 1.0)),
        "precip_media": float(row.iloc[0]["precip_media"]),
        "temp_max_media": float(row.iloc[0]["temp_max_media"]),
        "temp_min_media": float(row.iloc[0]["temp_min_media"]),
    }


# TODO: Añadir pesos climatológicos por fase ENSO o clima reciente.
