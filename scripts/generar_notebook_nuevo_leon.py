#!/usr/bin/env python3
"""Genera el notebook con el flujo de clasificación para Nuevo León."""

import json
import textwrap
from pathlib import Path


def to_lines(text: str):
    processed = textwrap.dedent(text).strip("\n")
    if not processed:
        return []
    return [line + "\n" for line in processed.splitlines()]


def markdown_cell(text: str):
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": to_lines(text),
    }


def code_cell(text: str):
    return {
        "cell_type": "code",
        "metadata": {},
        "execution_count": None,
        "outputs": [],
        "source": to_lines(text),
    }


cells = [
    markdown_cell(
        """
        # Clasificación de días lluviosos con NASA POWER + Open-Meteo
        Integramos observaciones diarias de NASA POWER y Open-Meteo para Nuevo León (México), enriqueciendo las características antes de entrenar varios modelos de clasificación.
        """
    ),
    markdown_cell(
        """
        ## Flujo de trabajo
        - Cargar y perfilar los datos diarios de NASA POWER y Open-Meteo.
        - Unificar ambos datasets por fecha y construir variables derivadas (lags, promedios móviles, estacionalidad).
        - Definir la etiqueta binaria `lluvia` a partir de `PRECTOTCORR` (> 0.1 mm).
        - Balancear la variable objetivo para obtener una proporción 50/50 antes de entrenar.
        - Entrenar y comparar múltiples clasificadores (`LogisticRegression`, `RandomForest`, `HistGradientBoosting`, `XGBoost`).
        - Revisar métricas globales, matriz de confusión y relevancia de atributos del mejor modelo.
        """
    ),
    code_cell(
        """
        import warnings
        warnings.filterwarnings('ignore')

        import json
        import numpy as np
        import pandas as pd
        import seaborn as sns
        import matplotlib.pyplot as plt
        import joblib

        from pathlib import Path

        from sklearn.model_selection import train_test_split
        from sklearn.metrics import (
            accuracy_score,
            precision_score,
            recall_score,
            f1_score,
            classification_report,
            confusion_matrix,
        )
        from sklearn.pipeline import Pipeline
        from sklearn.impute import SimpleImputer
        from sklearn.preprocessing import StandardScaler
        from sklearn.linear_model import LogisticRegression
        from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
        from sklearn.base import clone

        try:
            from xgboost import XGBClassifier
        except ImportError as exc:
            raise ImportError("Instala xgboost con `pip install xgboost` antes de continuar.") from exc

        plt.style.use('seaborn-v0_8')
        """
    ),
    code_cell(
        """
        data_dir = Path('..') / 'data'
        nasa_path = data_dir / 'nasa_power_nuevo_leon_daily_2000-01-01_2025-12-31.csv'
        open_meteo_path = data_dir / 'open_meteo_nuevo_leon_daily_2000-01-01_2025-10-05.csv'

        weather_df = pd.read_csv(nasa_path, parse_dates=['date']).sort_values('date')

        nasa_numeric_cols = weather_df.columns.drop('date')
        weather_df[nasa_numeric_cols] = weather_df[nasa_numeric_cols].apply(pd.to_numeric, errors='coerce')

        weather_df.head()
        """
    ),
    code_cell("weather_df.describe().T"),
    code_cell(
        """
        open_meteo_df = pd.read_csv(open_meteo_path, parse_dates=['time']).sort_values('time')

        open_meteo_df['date'] = open_meteo_df['time'].dt.normalize()
        sunrise_dt = pd.to_datetime(open_meteo_df['sunrise'], unit='s', errors='coerce')
        open_meteo_df['om_sunrise_hour'] = sunrise_dt.dt.hour + sunrise_dt.dt.minute / 60.0
        open_meteo_df = open_meteo_df.drop(columns=['time', 'sunrise'])
        open_meteo_df = open_meteo_df.rename(columns=lambda col: f"om_{col}" if col != 'date' else col)

        open_meteo_numeric_cols = open_meteo_df.columns.drop('date')
        open_meteo_df[open_meteo_numeric_cols] = open_meteo_df[open_meteo_numeric_cols].apply(pd.to_numeric, errors='coerce')
        open_meteo_df['om_diurnal_temp_range'] = open_meteo_df['om_temperature_2m_max'] - open_meteo_df['om_temperature_2m_min']

        open_meteo_df.head()
        """
    ),
    code_cell(
        """
        merged_df = weather_df.merge(open_meteo_df, on='date', how='inner', validate='one_to_one')
        print(f"Dimensiones del dataset combinado: {merged_df.shape}")
        merged_df[['date', 'PRECTOTCORR', 'om_precipitation_sum', 'om_rain_sum']].head()
        """
    ),
    code_cell(
        """
        threshold_mm = 0.1
        enriched_df = merged_df.sort_values('date').copy()

        enriched_df['lluvia'] = (enriched_df['PRECTOTCORR'] > threshold_mm).astype(int)
        enriched_df['month'] = enriched_df['date'].dt.month
        enriched_df['day_of_year'] = enriched_df['date'].dt.dayofyear
        enriched_df['prev_day_rain_flag'] = enriched_df['lluvia'].shift(1).fillna(0)

        for base_col in ['PRECTOTCORR', 'om_precipitation_sum', 'om_rain_sum']:
            if base_col in enriched_df.columns:
                enriched_df[f'{base_col}_lag_1'] = enriched_df[base_col].shift(1)
                enriched_df[f'{base_col}_rolling_3'] = (
                    enriched_df[base_col]
                    .rolling(window=3, min_periods=1)
                    .mean()
                    .shift(1)
                )
                enriched_df[f'{base_col}_rolling_7'] = (
                    enriched_df[base_col]
                    .rolling(window=7, min_periods=1)
                    .mean()
                    .shift(1)
                )

        enriched_df = enriched_df.dropna().reset_index(drop=True)
        enriched_df.head()
        """
    ),
    code_cell(
        """
        class_counts = enriched_df['lluvia'].value_counts()
        min_class = class_counts.min()
        print('Distribución original:', class_counts.to_dict())

        balanced_df = (
            enriched_df.groupby('lluvia', group_keys=False)
            .apply(lambda df: df.sample(min_class, random_state=42))
            .sample(frac=1, random_state=42)
            .reset_index(drop=True)
        )

        balanced_counts = balanced_df['lluvia'].value_counts()
        print('Distribución balanceada:', balanced_counts.to_dict())
        balanced_df.head()
        """
    ),
    code_cell(
        """
        feature_blacklist = {'date', 'lluvia', 'PRECTOTCORR'}
        feature_cols = [col for col in balanced_df.columns if col not in feature_blacklist]

        X = balanced_df[feature_cols].apply(pd.to_numeric, errors='coerce')
        y = balanced_df['lluvia']

        X.head()
        """
    ),
    code_cell(
        """
        feature_cols_path = Path('..') / 'models' / 'nuevo_leon_feature_columns.json'
        feature_cols_path.parent.mkdir(parents=True, exist_ok=True)
        feature_cols_path.write_text(json.dumps(feature_cols, indent=2))
        print(f"Columnas de características guardadas en {feature_cols_path}")
        """
    ),
    code_cell(
        """
        X_train, X_test, y_train, y_test = train_test_split(
            X, y,
            test_size=0.2,
            random_state=42,
            stratify=y
        )

        X_train.shape, X_test.shape
        """
    ),
    code_cell(
        """
        model_registry = {
            'LogisticRegression': Pipeline([
                ('imputer', SimpleImputer(strategy='median')),
                ('scaler', StandardScaler()),
                ('clf', LogisticRegression(max_iter=1000, class_weight='balanced')),
            ]),
            'RandomForest': Pipeline([
                ('imputer', SimpleImputer(strategy='median')),
                ('clf', RandomForestClassifier(
                    n_estimators=400,
                    random_state=42,
                    class_weight=None,
                    n_jobs=-1,
                )),
            ]),
            'HistGradientBoosting': Pipeline([
                ('imputer', SimpleImputer(strategy='median')),
                ('clf', HistGradientBoostingClassifier(
                    max_depth=None,
                    learning_rate=0.05,
                    max_iter=400,
                    random_state=42,
                )),
            ]),
            'XGBoost': Pipeline([
                ('imputer', SimpleImputer(strategy='median')),
                ('clf', XGBClassifier(
                    objective='binary:logistic',
                    n_estimators=500,
                    learning_rate=0.05,
                    max_depth=5,
                    subsample=0.8,
                    colsample_bytree=0.8,
                    reg_lambda=1.0,
                    eval_metric='logloss',
                    tree_method='hist',
                    random_state=42,
                    n_jobs=-1,
                )),
            ]),
        }

        model_results = []
        for name, pipeline in model_registry.items():
            model = clone(pipeline)
            model.fit(X_train, y_train)
            y_pred = model.predict(X_test)

            metrics = {
                'model': name,
                'accuracy': accuracy_score(y_test, y_pred),
                'precision': precision_score(y_test, y_pred, zero_division=0),
                'recall': recall_score(y_test, y_pred, zero_division=0),
                'f1': f1_score(y_test, y_pred, zero_division=0),
            }

            model_results.append({
                'name': name,
                'estimator': model,
                'y_pred': y_pred,
                'metrics': metrics,
            })

        results_df = (
            pd.DataFrame([entry['metrics'] for entry in model_results])
            .set_index('model')
            .sort_values('f1', ascending=False)
        )
        results_df
        """
    ),
    code_cell(
        """
        best_entry = max(model_results, key=lambda item: item['metrics']['f1'])
        print(f"Mejor modelo según F1: {best_entry['name']}")
        print()
        print('Reporte de clasificación:')
        print(classification_report(y_test, best_entry['y_pred'], target_names=['No lluvia', 'Lluvia']))
        """
    ),
    code_cell(
        """
        cm = confusion_matrix(y_test, best_entry['y_pred'])
        fig, ax = plt.subplots(figsize=(5, 4))
        sns.heatmap(
            cm,
            annot=True,
            fmt='d',
            cmap='Blues',
            cbar=False,
            xticklabels=['No lluvia', 'Lluvia'],
            yticklabels=['No lluvia', 'Lluvia'],
            ax=ax,
        )
        ax.set_xlabel('Predicción')
        ax.set_ylabel('Real')
        ax.set_title(f"Matriz de confusión - {best_entry['name']}")
        plt.tight_layout()
        plt.show()
        """
    ),
    code_cell(
        """
        best_model = best_entry['estimator']
        feature_names = X.columns

        if hasattr(best_model.named_steps['clf'], 'feature_importances_'):
            importances = best_model.named_steps['clf'].feature_importances_
            feature_importance_df = (
                pd.DataFrame({'feature': feature_names, 'importance': importances})
                .sort_values('importance', ascending=False)
                .head(15)
            )
            fig, ax = plt.subplots(figsize=(6, 5))
            sns.barplot(
                data=feature_importance_df,
                x='importance',
                y='feature',
                ax=ax,
                palette='viridis'
            )
            ax.set_title(f'Importancia de características (top 15) - {best_entry["name"]}')
            plt.tight_layout()
            plt.show()
        elif hasattr(best_model.named_steps['clf'], 'coef_'):
            coefs = best_model.named_steps['clf'].coef_.ravel()
            coef_df = (
                pd.DataFrame({'feature': feature_names, 'coefficient': coefs})
                .assign(abs_coef=lambda df: df['coefficient'].abs())
                .sort_values('abs_coef', ascending=False)
                .head(15)
            )
            fig, ax = plt.subplots(figsize=(6, 5))
            sns.barplot(
                data=coef_df,
                x='coefficient',
                y='feature',
                ax=ax,
                palette='mako'
            )
            ax.set_title(f'Coeficientes más influyentes - {best_entry["name"]}')
            plt.tight_layout()
            plt.show()
        else:
            print('El modelo seleccionado no expone importancias de características directamente.')
        """
    ),
    code_cell(
        """
        models_dir = Path('..') / 'models'
        models_dir.mkdir(parents=True, exist_ok=True)

        model_filename = f"nuevo_leon_{best_entry['name'].lower()}_classifier.pkl"
        model_path = models_dir / model_filename

        joblib.dump(best_model, model_path)
        print(f"Modelo guardado en {model_path}")
        """
    ),
    markdown_cell(
        """
        ### Notas
        - Ajusta el umbral de lluvia (`threshold_mm`), las ventanas de suavizado y el método de balanceo si deseas otra combinación.
        - Añade más variables externas (p. ej. nubosidad, radiación) para enriquecer la señal meteorológica.
        - Para escenarios prospectivos, prueba estrategias de validación temporal (train/test por periodos) o validación cruzada con `TimeSeriesSplit`.
        """
    ),
]

notebook = {
    "cells": cells,
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        },
        "language_info": {
            "name": "python",
            "version": "3.12",
        },
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}

output_path = Path('notebooks') / 'nasa_power_daily_classification.ipynb'
output_path.parent.mkdir(parents=True, exist_ok=True)
with output_path.open('w', encoding='utf-8') as fh:
    json.dump(notebook, fh, ensure_ascii=True, indent=2)

print(f"Notebook actualizado en {output_path}")
