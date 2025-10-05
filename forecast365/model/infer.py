"""Funciones de inferencia con el modelo binario de lluvia."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

import numpy as np
import pandas as pd


@dataclass
class PredictionResult:
    probabilities: np.ndarray
    labels: np.ndarray


def run_inference(model, features: pd.DataFrame, threshold: float = 0.5) -> PredictionResult:
    import logging
    logger = logging.getLogger("forecast365")
    
    logger.info(f"🎯 EJECUTANDO PREDICCIÓN CON RANDOMFOREST...")
    logger.info(f"📊 Features de entrada: {features.shape} (filas x columnas)")
    logger.info(f"🎲 Threshold: {threshold}")
    
    probas = model.predict_proba(features)[:, 1]
    labels = (probas >= threshold).astype(int)
    
    logger.info(f"🎪 RESULTADOS DEL MODELO:")
    logger.info(f"   - Probabilidades: {probas}")
    logger.info(f"   - Predicciones binarias: {labels}")
    logger.info(f"   - Lluvia predicha: {'SÍ' if labels[0] == 1 else 'NO'}")
    logger.info(f"   - Confianza: {probas[0]:.2%}")
    
    return PredictionResult(probabilities=probas, labels=labels)


def attach_predictions(df: pd.DataFrame, result: PredictionResult) -> pd.DataFrame:
    output = df.copy()
    output["prob_lluvia"] = result.probabilities
    output["llovera"] = result.labels
    output["prob_no_lluvia"] = 1 - result.probabilities
    return output
