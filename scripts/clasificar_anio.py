#!/usr/bin/env python3
"""Genera predicciones diarias de lluvia para un año específico usando el modelo entrenado."""

from __future__ import annotations

import argparse
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import classification_report

DATA_DIR = Path('data')
MODELS_DIR = Path('models')
NASA_FILE = DATA_DIR / 'nasa_power_nuevo_leon_daily_2000-01-01_2025-12-31.csv'
OPEN_METEO_FILE = DATA_DIR / 'open_meteo_nuevo_leon_daily_2000-01-01_2025-10-05.csv'
MODEL_FILE = MODELS_DIR / 'nuevo_leon_randomforest_classifier.pkl'
OUTPUT_DIR = Path('outputs')


def cargar_datos() -> tuple[pd.DataFrame, pd.DataFrame]:
    nasa_df = pd.read_csv(NASA_FILE, parse_dates=['date']).sort_values('date')
    nasa_numeric_cols = nasa_df.columns.drop('date')
    nasa_df[nasa_numeric_cols] = nasa_df[nasa_numeric_cols].apply(pd.to_numeric, errors='coerce')

    open_meteo_df = pd.read_csv(OPEN_METEO_FILE, parse_dates=['time']).sort_values('time')
    open_meteo_df['date'] = open_meteo_df['time'].dt.normalize()
    sunrise_dt = pd.to_datetime(open_meteo_df['sunrise'], unit='s', errors='coerce')
    open_meteo_df['om_sunrise_hour'] = sunrise_dt.dt.hour + sunrise_dt.dt.minute / 60.0
    open_meteo_df = open_meteo_df.drop(columns=['time', 'sunrise'])
    open_meteo_df = open_meteo_df.rename(columns=lambda col: f"om_{col}" if col != 'date' else col)
    open_numeric_cols = open_meteo_df.columns.drop('date')
    open_meteo_df[open_numeric_cols] = open_meteo_df[open_numeric_cols].apply(pd.to_numeric, errors='coerce')
    open_meteo_df['om_diurnal_temp_range'] = (
        open_meteo_df.get('om_temperature_2m_max') - open_meteo_df.get('om_temperature_2m_min')
    )

    return nasa_df, open_meteo_df


def enriquecer(nasa_df: pd.DataFrame, open_df: pd.DataFrame) -> pd.DataFrame:
    merged = nasa_df.merge(open_df, on='date', how='inner', validate='one_to_one')

    threshold_mm = 0.1
    enriched = merged.sort_values('date').copy()
    enriched['lluvia'] = (enriched['PRECTOTCORR'] > threshold_mm).astype(int)
    enriched['month'] = enriched['date'].dt.month
    enriched['day_of_year'] = enriched['date'].dt.dayofyear
    enriched['prev_day_rain_flag'] = enriched['lluvia'].shift(1).fillna(0)

    for base_col in ['PRECTOTCORR', 'om_precipitation_sum', 'om_rain_sum']:
        if base_col in enriched.columns:
            enriched[f'{base_col}_lag_1'] = enriched[base_col].shift(1)
            enriched[f'{base_col}_rolling_3'] = (
                enriched[base_col].rolling(window=3, min_periods=1).mean().shift(1)
            )
            enriched[f'{base_col}_rolling_7'] = (
                enriched[base_col].rolling(window=7, min_periods=1).mean().shift(1)
            )

    enriched = enriched.dropna().reset_index(drop=True)
    return enriched


def obtener_columnas_modelo(model) -> list[str]:
    if hasattr(model, 'feature_names_in_'):
        return list(model.feature_names_in_)
    if hasattr(model, 'named_steps'):
        for step in model.named_steps.values():
            if hasattr(step, 'feature_names_in_'):
                return list(step.feature_names_in_)
    raise RuntimeError('No fue posible obtener las columnas del modelo. Ejecuta el notebook de nuevo.')


def generar_predicciones(year: int) -> Path:
    nasa_df, open_df = cargar_datos()
    enriched = enriquecer(nasa_df, open_df)

    if year not in enriched['date'].dt.year.unique():
        raise ValueError(f'El año {year} no está presente en los datos combinados.')

    feature_blacklist = {'date', 'lluvia', 'PRECTOTCORR'}
    feature_cols = [col for col in enriched.columns if col not in feature_blacklist]
    X = enriched[feature_cols].apply(pd.to_numeric, errors='coerce')

    model = joblib.load(MODEL_FILE)
    ordered_cols = obtener_columnas_modelo(model)
    missing = set(ordered_cols) - set(X.columns)
    if missing:
        raise RuntimeError(f'Faltan columnas esperadas por el modelo: {sorted(missing)}')
    X = X[ordered_cols]

    preds = model.predict(X)
    probs = model.predict_proba(X)

    output = enriched[['date', 'lluvia']].copy()
    output['prediccion'] = preds.astype(int)
    output['prob_no_lluvia'] = probs[:, 0]
    output['prob_lluvia'] = probs[:, 1]
    output['acierto'] = output['prediccion'] == output['lluvia']

    output_year = output[output['date'].dt.year == year].reset_index(drop=True)

    report = classification_report(
        output_year['lluvia'], output_year['prediccion'], target_names=['No lluvia', 'Lluvia'], zero_division=0
    )
    print('--- Métricas ---')
    print(report)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / f'predicciones_nuevo_leon_{year}.csv'
    output_year.to_csv(output_path, index=False)
    print(f'Se guardaron {len(output_year)} filas en {output_path}')
    return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Clasificación diaria de lluvia para un año')
    parser.add_argument('--year', type=int, required=True, help='Año a clasificar (ej. 2024)')
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    generar_predicciones(args.year)


if __name__ == '__main__':
    main()
