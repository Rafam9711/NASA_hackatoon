#!/usr/bin/env python3
"""Pipeline principal para generar el pronóstico de lluvia a 365 días."""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import date
from pathlib import Path
from typing import Dict

import numpy as np
import pandas as pd

PACKAGE_ROOT = Path(__file__).resolve().parent
PARENT = PACKAGE_ROOT.parent
if str(PARENT) not in sys.path:
    sys.path.insert(0, str(PARENT))

from forecast365 import config
from forecast365.features.aligner import align_columns
from forecast365.features.builders import (
    build_forecast_dataframe,
    load_historical_dataset,
    prepare_features_for_model,
)
from forecast365.model.loader import extract_feature_list, load_model
from forecast365.model.infer import attach_predictions, run_inference
from forecast365.utils.logging import setup_logging
from forecast365.utils.io import ensure_output_dir
from forecast365.utils.plots import plot_calendar_heatmap, plot_probability_line


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Pronóstico binario de lluvia para 365 días")
    parser.add_argument("--accu", type=str, default="false", help="Usar AccuWeather si hay API key (true/false)")
    parser.add_argument("--location", type=str, default=config.DEFAULT_LOCATION_KEY, help="AccuWeather location key")
    parser.add_argument("--horizon", type=int, default=config.MAX_HORIZON, help="Horizonte en días")
    parser.add_argument("--threshold", type=float, default=0.5, help="Umbral de clasificación")
    parser.add_argument("--anomaly", type=float, default=1.0, help="Factor multiplicador climatológico")
    return parser.parse_args()


def confidence_for_offset(offset: int, accu_used: bool) -> str:
    if offset in config.CONFIDENCE_SEGMENTS["alta"]:
        return "alta"
    if offset in config.CONFIDENCE_SEGMENTS["media"] and accu_used:
        return "media"
    return "baja"


def generate_forecast(
    use_accuweather: bool,
    location_key: str,
    horizon: int,
    threshold: float,
    anomaly: float,
    lat: float,
    lon: float,
    save_outputs: bool = True,
    logger: logging.Logger | None = None,
):
    horizon = min(horizon, config.MAX_HORIZON)

    if logger is None:
        logger = logging.getLogger("forecast365")
        if not logger.handlers:
            logger.addHandler(logging.NullHandler())

    logger.info("🔥 CARGANDO MODELO RANDOMFOREST...")
    logger.info(f"📁 Archivo: {config.MODEL_PATH}")
    
    model = load_model()
    logger.info(f"✅ Modelo cargado exitosamente: {type(model).__name__}")
    
    feature_list = extract_feature_list(model)
    logger.info(f"📊 Features del modelo: {len(feature_list)} columnas")
    logger.info(f"🎯 Features principales: {feature_list[:5]}...")

    historical = load_historical_dataset()
    logger.info("📈 Histórico disponible hasta %s", historical["date"].max().date())

    forecast_df = build_forecast_dataframe(
        horizon=horizon,
        location_key=location_key if use_accuweather else None,
        anomaly_factor=anomaly,
        lat=lat,
        lon=lon,
    )

    features_with_date = prepare_features_for_model(historical, forecast_df, feature_list)
    aligned_features = align_columns(features_with_date.drop(columns=["date"]), feature_list)

    prediction_result = run_inference(model, aligned_features, threshold=threshold)
    probabilities = prediction_result.probabilities.copy()
    labels = prediction_result.labels.copy()

    features_na_mask = features_with_date.drop(columns=["date"]).isna().any(axis=1).values
    if features_na_mask.any():
        logger.info("Aplicando fallback climatológico a %d días sin features completas", features_na_mask.sum())
        clima_probs = forecast_df.loc[features_na_mask, "climatology_prob"].fillna(0.5).to_numpy()
        probabilities[features_na_mask] = clima_probs
        labels[features_na_mask] = (clima_probs >= threshold).astype(int)

    offsets = forecast_df["date"].dt.date.apply(lambda d: (d - date.today()).days).to_numpy()
    long_horizon_mask = offsets > 45
    if long_horizon_mask.any():
        clima_probs = forecast_df.loc[long_horizon_mask, "climatology_prob"].fillna(0.5).to_numpy()
        probabilities[long_horizon_mask] = clima_probs
        labels[long_horizon_mask] = (clima_probs >= threshold).astype(int)

    if not (use_accuweather and config.ACCU_API_KEY):
        medium_mask = (offsets > 16) & (offsets <= 45)
        if medium_mask.any():
            clima_probs = forecast_df.loc[medium_mask, "climatology_prob"].fillna(0.5).to_numpy()
            probabilities[medium_mask] = clima_probs
            labels[medium_mask] = (clima_probs >= threshold).astype(int)

    features_export = features_with_date.copy()
    features_export.reset_index(drop=True, inplace=True)
    aligned_features.reset_index(drop=True, inplace=True)

    feature_cols_prefixed = {
        col: f"feat_{col}"
        for col in features_export.columns
        if col != "date"
    }
    features_export.rename(columns=feature_cols_prefixed, inplace=True)

    output_df = forecast_df.merge(features_export, on="date", how="left")
    output_df["prob_lluvia"] = probabilities
    output_df["llovera"] = labels
    output_df["offset_dias"] = (output_df["date"].dt.date - date.today()).apply(lambda d: d.days)
    output_df["horizonte"] = output_df["offset_dias"].apply(
        lambda x: "0-16d" if x <= 16 else ("17-45d" if x <= 45 else ("46-180d" if x <= 180 else "181-365d"))
    )
    output_df["confianza"] = output_df["offset_dias"].apply(
        lambda x: confidence_for_offset(x, use_accuweather and bool(config.ACCU_API_KEY))
    )

    output_df.sort_values("date", inplace=True)

    summary = output_df.groupby("horizonte")["prob_lluvia"].mean().to_dict()
    logger.info("Probabilidad promedio por horizonte: %s", summary)

    if save_outputs:
        ensure_output_dir()
        output_df.to_csv(config.OUTPUT_CSV, index=False)
        plot_probability_line(output_df, config.OUTPUT_LINE_PLOT)
        plot_calendar_heatmap(output_df, config.OUTPUT_CALENDAR_PLOT)
        logger.info(
            "Resultados guardados en %s, %s y %s",
            config.OUTPUT_CSV,
            config.OUTPUT_LINE_PLOT,
            config.OUTPUT_CALENDAR_PLOT,
        )

    return output_df, summary


def main() -> None:
    args = parse_args()

    ensure_output_dir()
    logger = setup_logging()
    logger.info("Iniciando pipeline con argumentos: %s", vars(args))

    df, _ = generate_forecast(
        use_accuweather=args.accu.lower() == "true",
        location_key=args.location,
        horizon=args.horizon,
        threshold=args.threshold,
        anomaly=args.anomaly,
        lat=config.DEFAULT_LAT,
        lon=config.DEFAULT_LON,
        save_outputs=True,
        logger=logger,
    )

    logger.info("Proceso completado. Filas generadas: %d", len(df))


if __name__ == "__main__":
    main()
