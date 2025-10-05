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
    probas = model.predict_proba(features)[:, 1]
    labels = (probas >= threshold).astype(int)
    return PredictionResult(probabilities=probas, labels=labels)


def attach_predictions(df: pd.DataFrame, result: PredictionResult) -> pd.DataFrame:
    output = df.copy()
    output["prob_lluvia"] = result.probabilities
    output["llovera"] = result.labels
    output["prob_no_lluvia"] = 1 - result.probabilities
    return output
