"""Carga del modelo y utilidades relacionadas."""

from __future__ import annotations

import joblib
from pathlib import Path
from typing import List, Tuple

from forecast365 import config


def load_model(model_path: Path | None = None):
    path = model_path or config.MODEL_PATH
    if not path.exists():
        raise FileNotFoundError(f"No se encontró el modelo en {path}")
    return joblib.load(path)


def extract_feature_list(model) -> List[str]:
    if hasattr(model, "feature_names_in_"):
        return list(model.feature_names_in_)
    if hasattr(model, "named_steps"):
        for step in model.named_steps.values():
            if hasattr(step, "feature_names_in_"):
                return list(step.feature_names_in_)
    raise RuntimeError("No fue posible extraer las columnas esperadas del modelo.")
