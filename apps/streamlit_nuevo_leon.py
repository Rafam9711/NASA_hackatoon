"""Streamlit app to serve the Nuevo León rain classifier with an interactive map."""

from __future__ import annotations

import json
import os
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, Optional

import joblib
import numpy as np
import pandas as pd
import requests
import streamlit as st
import matplotlib.pyplot as plt
import seaborn as sns
import logging
from calendar import month_abbr
from geopy.geocoders import Nominatim
from streamlit_folium import st_folium
import folium
from sklearn.metrics import classification_report

PACKAGE_ROOT = Path(__file__).resolve().parent.parent / "forecast365"
sns.set_style("whitegrid")
if PACKAGE_ROOT.exists():
    import sys

    if str(PACKAGE_ROOT.parent) not in sys.path:
        sys.path.insert(0, str(PACKAGE_ROOT.parent))
    from forecast365.pipeline import generate_forecast
    from forecast365 import config as forecast_config
else:
    generate_forecast = None
    forecast_config = None

# ----------------------------------------------------------------------------------------------------------------------
# Constants
# ----------------------------------------------------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BASE_DIR / "models"
MODEL_PATH = MODELS_DIR / "nuevo_leon_randomforest_classifier.pkl"
FEATURES_PATH = MODELS_DIR / "nuevo_leon_feature_columns.json"
DEFAULT_LOCATION = {"lat": 25.6866, "lon": -100.3161}  # Monterrey, NL
HISTORICAL_DATA_END = date(2025, 10, 5)
NASA_VARIABLES = [
    "T2MDEW",
    "T2M_MAX",
    "T2M",
    "RH2M",
    "T2M_MIN",
    "T2M_RANGE",
    "WS2M",
    "ALLSKY_SFC_SW_DWN",
    "T2MWET",
    "TS",
    "PRECTOTCORR",
]
OPEN_METEO_VARIABLES = [
    "temperature_2m_max",
    "temperature_2m_min",
    "apparent_temperature_max",
    "apparent_temperature_min",
    "precipitation_sum",
    "rain_sum",
    "sunrise",
]
HISTORICAL_DATA_START = date(2000, 1, 1)
HISTORICAL_DATA_END = date(2025, 10, 5)
HISTORICAL_PRED_MIN = HISTORICAL_DATA_START + timedelta(days=7)
GOOGLE_TILES = "https://mt1.googleapis.com/vt?lyrs=m&x={{x}}&y={{y}}&z={{z}}&key={api_key}"

# ----------------------------------------------------------------------------------------------------------------------
# Data access helpers
# ----------------------------------------------------------------------------------------------------------------------


def load_model() -> joblib.Memory:  # type: ignore[override]
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"No se encontró el modelo en {MODEL_PATH}. Ejecuta el notebook para generarlo."
        )
    return joblib.load(MODEL_PATH)


def load_feature_columns() -> pd.Index:
    if FEATURES_PATH.exists():
        raw = json.loads(FEATURES_PATH.read_text())
        return pd.Index(raw)
    # fallback: infer from model if attribute exists
    model = load_model()
    if hasattr(model, "feature_names_in_"):
        return pd.Index(model.feature_names_in_)
    if hasattr(model, "named_steps"):
        ordered_steps = list(model.named_steps.values())
        for step in ordered_steps:
            if hasattr(step, "feature_names_in_"):
                return pd.Index(step.feature_names_in_)
    raise RuntimeError("No se pudieron recuperar los nombres de las características esperadas.")


@st.cache_data(show_spinner=False)
def fetch_nasa_daily(lat: float, lon: float, start: date, end: date) -> pd.DataFrame:
    params = {
        "start": start.strftime("%Y%m%d"),
        "end": end.strftime("%Y%m%d"),
        "latitude": f"{lat:.4f}",
        "longitude": f"{lon:.4f}",
        "community": "RE",
        "parameters": ",".join(NASA_VARIABLES),
        "format": "JSON",
    }
    url = "https://power.larc.nasa.gov/api/temporal/daily/point"
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()
    content = response.json()
    parameter_block = content.get("properties", {}).get("parameter", {})
    if not parameter_block:
        raise ValueError("La respuesta de NASA no contiene datos.")

    df = pd.DataFrame(parameter_block)
    df.reset_index(inplace=True)
    df.rename(columns={"index": "date"}, inplace=True)
    df["date"] = pd.to_datetime(df["date"], format="%Y%m%d")
    return df


@st.cache_data(show_spinner=False)
def fetch_open_meteo_daily(lat: float, lon: float, start: date, end: date) -> pd.DataFrame:
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "daily": ",".join(OPEN_METEO_VARIABLES),
        "timezone": "auto",
    }
    url = "https://archive-api.open-meteo.com/v1/archive"
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()
    content = response.json()
    daily = content.get("daily")
    if not daily:
        raise ValueError("Open-Meteo no devolvió datos para el rango solicitado.")

    df = pd.DataFrame(daily)
    df.rename(columns={col: f"om_{col}" for col in df.columns if col != "time"}, inplace=True)
    df.rename(columns={"time": "date"}, inplace=True)
    df["date"] = pd.to_datetime(df["date"])
    # sunrise viene en epoch segundos
    if "om_sunrise" in df.columns:
        sunrise_dt = pd.to_datetime(df["om_sunrise"], unit="s", errors="coerce")
        df["om_sunrise_hour"] = sunrise_dt.dt.hour + sunrise_dt.dt.minute / 60.0
        df.drop(columns=["om_sunrise"], inplace=True)
    df["om_diurnal_temp_range"] = (
        df.get("om_temperature_2m_max", np.nan) - df.get("om_temperature_2m_min", np.nan)
    )
    return df


def google_autocomplete(
    query: str,
    api_key: str,
    location: Optional[Dict[str, float]] = None,
    radius_m: int = 50000,
) -> list[dict]:
    if not query.strip():
        return []

    params = {
        "input": query,
        "key": api_key,
        "language": "es",
        "components": "country:mx",
    }
    if location:
        params["location"] = f"{location['lat']},{location['lon']}"
        params["radius"] = radius_m

    url = "https://maps.googleapis.com/maps/api/place/autocomplete/json"
    response = requests.get(url, params=params, timeout=15)
    response.raise_for_status()
    payload = response.json()
    if payload.get("status") != "OK":
        return []
    return payload.get("predictions", [])


def google_place_details(place_id: str, api_key: str) -> Optional[Dict[str, float]]:
    params = {
        "place_id": place_id,
        "key": api_key,
        "language": "es",
        "fields": "geometry/location,formatted_address",
    }
    url = "https://maps.googleapis.com/maps/api/place/details/json"
    response = requests.get(url, params=params, timeout=15)
    response.raise_for_status()
    payload = response.json()
    if payload.get("status") != "OK":
        return None

    result = payload.get("result", {})
    location = result.get("geometry", {}).get("location")
    if not location:
        return None

    return {
        "lat": location.get("lat"),
        "lon": location.get("lng"),
        "description": result.get("formatted_address", ""),
    }


@st.cache_data(show_spinner=False)
def compute_enriched_frame(lat: float, lon: float, start: date, end: date) -> pd.DataFrame:
    if start > end:
        raise ValueError("La fecha inicial debe ser anterior a la fecha final.")

    start_buffer = max(HISTORICAL_DATA_START, start - timedelta(days=7))
    end_clamped = min(end, HISTORICAL_DATA_END)

    nasa_df = fetch_nasa_daily(lat, lon, start_buffer, end_clamped)
    open_df = fetch_open_meteo_daily(lat, lon, start_buffer, end_clamped)

    merged = nasa_df.merge(open_df, on="date", how="inner")
    if merged.empty:
        raise ValueError("No se pudo combinar la información meteorológica para el rango solicitado.")

    threshold_mm = 0.1
    enriched = merged.sort_values("date").copy()
    enriched["lluvia"] = (enriched["PRECTOTCORR"].astype(float) > threshold_mm).astype(int)
    enriched["month"] = enriched["date"].dt.month
    enriched["day_of_year"] = enriched["date"].dt.dayofyear
    enriched["prev_day_rain_flag"] = enriched["lluvia"].shift(1)

    for base_col in ["PRECTOTCORR", "om_precipitation_sum", "om_rain_sum"]:
        if base_col in enriched.columns:
            enriched[f"{base_col}_lag_1"] = enriched[base_col].shift(1)
            enriched[f"{base_col}_rolling_3"] = (
                enriched[base_col].rolling(window=3, min_periods=1).mean().shift(1)
            )
            enriched[f"{base_col}_rolling_7"] = (
                enriched[base_col].rolling(window=7, min_periods=1).mean().shift(1)
            )

    enriched = enriched.reset_index(drop=True)
    return enriched


def build_feature_row(lat: float, lon: float, target_date: date, feature_index: pd.Index) -> pd.DataFrame:
    if target_date < HISTORICAL_PRED_MIN or target_date > HISTORICAL_DATA_END:
        raise ValueError("La fecha seleccionada está fuera del rango soportado por los datos.")

    enriched = compute_enriched_frame(lat, lon, target_date - timedelta(days=7), target_date)
    target_row = enriched[enriched["date"] == pd.to_datetime(target_date)]
    if target_row.empty:
        raise ValueError(
            "No hay suficientes días previos para generar las características. Elige una fecha posterior."
        )

    features = target_row.copy()
    features = features.drop(columns=[col for col in ["date", "lluvia", "PRECTOTCORR"] if col in features.columns])

    # Asegura que el orden/columnas coincidan con el entrenamiento
    for missing_col in feature_index.difference(features.columns):
        features[missing_col] = np.nan
    features = features[feature_index]
    return features


def build_feature_table(
    lat: float,
    lon: float,
    start_date: date,
    end_date: date,
    feature_index: pd.Index,
) -> pd.DataFrame:
    if start_date < HISTORICAL_PRED_MIN:
        start_date = HISTORICAL_PRED_MIN
    if end_date > HISTORICAL_DATA_END:
        end_date = HISTORICAL_DATA_END
    if start_date > end_date:
        raise ValueError("El rango de fechas es inválido.")

    enriched = compute_enriched_frame(lat, lon, start_date, end_date)

    mask = (enriched["date"].dt.date >= start_date) & (enriched["date"].dt.date <= end_date)
    filtered = enriched.loc[mask].copy()
    if filtered.empty:
        raise ValueError("No se encontraron datos en el rango solicitado.")

    features = filtered.drop(columns=[col for col in ["date", "lluvia", "PRECTOTCORR"] if col in filtered.columns])
    for missing_col in feature_index.difference(features.columns):
        features[missing_col] = np.nan
    features = features[feature_index]

    features.insert(0, "date", filtered["date"].values)
    features.insert(1, "lluvia_real", filtered["lluvia"].values)
    return features


def predict_rain_probability(model, features: pd.DataFrame) -> Dict[str, float]:
    probs = model.predict_proba(features)[0]
    prediction = int(model.predict(features)[0])
    return {"prediction": prediction, "prob_no_rain": probs[0], "prob_rain": probs[1]}


# ----------------------------------------------------------------------------------------------------------------------
# UI helpers
# ----------------------------------------------------------------------------------------------------------------------


@st.cache_resource(show_spinner=False)
def get_geocoder() -> Nominatim:
    return Nominatim(user_agent="nuevo_leon_rain_app")


def geocode_address(address: str) -> Optional[Dict[str, float]]:
    if not address.strip():
        return None

    geocoder = get_geocoder()
    try:
        location = geocoder.geocode(address)
    except Exception as exc:  # pragma: no cover - depende de servicio externo
        st.error(f"Error al consultar el geocodificador: {exc}")
        return None

    if not location:
        return None

    return {"lat": location.latitude, "lon": location.longitude}


@st.cache_data(show_spinner=True)
def cached_future_forecast(
    use_accu: bool,
    location_key: str,
    horizon: int,
    threshold: float,
    anomaly: float,
    lat: float,
    lon: float,
):
    if generate_forecast is None or forecast_config is None:
        raise RuntimeError("El paquete forecast365 no está disponible en el entorno.")

    logger = logging.getLogger("forecast365_app")
    logger.setLevel(logging.INFO)
    df, summary = generate_forecast(
        use_accuweather=use_accu and bool(forecast_config.ACCU_API_KEY),
        location_key=location_key,
        horizon=horizon,
        threshold=threshold,
        anomaly=anomaly,
        lat=lat,
        lon=lon,
        save_outputs=False,
        logger=logger,
    )
    return df.to_json(date_format="iso"), summary


@st.cache_data(show_spinner=False)
def cached_place_details(place_id: str, api_key: str) -> Optional[Dict[str, float]]:
    if not place_id:
        return None
    return google_place_details(place_id, api_key)

def render_map(current_location: Dict[str, float], label: Optional[str] = None) -> Dict[str, float]:
    api_key = os.getenv("GOOGLE_MAPS_API_KEY")

    tiles_url = GOOGLE_TILES.format(api_key=api_key) if api_key else "OpenStreetMap"
    lat, lon = current_location["lat"], current_location["lon"]

    map_container = st.container()
    with map_container:
        st.markdown("### Mapa interactivo")
        st.caption("Da clic en el mapa para mover el marcador o selecciona una dirección con el buscador.")
        folium_map = folium.Map(
            location=[lat, lon],
            zoom_start=8,
            tiles=tiles_url,
            attr="Google" if api_key else None,
        )
        tooltip = label if label else "Ubicación seleccionada"
        folium.Marker([lat, lon], tooltip=tooltip).add_to(folium_map)

        map_data = st_folium(
            folium_map,
            height=450,
            width=None,
            returned_objects=[],
        )
    if map_data and map_data.get("last_clicked"):
        clicked = map_data["last_clicked"]
        current_location = {"lat": clicked["lat"], "lon": clicked["lng"]}
        st.session_state["selected_location"] = current_location

    if label:
        st.info(f"Ubicación: {label} — lat={current_location['lat']:.4f}, lon={current_location['lon']:.4f}")
    else:
        st.info(f"Ubicación seleccionada: lat={current_location['lat']:.4f}, lon={current_location['lon']:.4f}")
    return current_location


def main() -> None:
    st.set_page_config(page_title="Lluvia Nuevo León", layout="wide")
    st.title("☔ Probabilidad de lluvia en Nuevo León")
    st.markdown(
        "Explora el comportamiento de la lluvia en cualquier punto de Nuevo León combinando datos históricos de NASA POWER y Open-Meteo."
    )

    forecast_available = generate_forecast is not None and forecast_config is not None
    google_api_key = os.getenv("GOOGLE_MAPS_API_KEY", "")

    try:
        model = load_model()
        feature_index = load_feature_columns()
    except Exception as exc:
        st.error(f"No se pudo cargar el modelo o las columnas de características: {exc}")
        st.stop()

    selected_location = st.session_state.get("selected_location", DEFAULT_LOCATION.copy())
    selected_label = st.session_state.get("selected_location_label")

    def register_location(label: Optional[str], coords: Dict[str, float]) -> None:
        label = (label or "").strip()
        if not label:
            label = f"{coords['lat']:.4f}, {coords['lon']:.4f}"
        st.session_state["selected_location"] = coords
        st.session_state["selected_location_label"] = label
        saved = st.session_state.setdefault("saved_locations", [])
        if not any(abs(item["lat"] - coords["lat"]) < 1e-6 and abs(item["lon"] - coords["lon"]) < 1e-6 for item in saved):
            saved.append({"label": label, "lat": coords["lat"], "lon": coords["lon"]})

    max_future_date = date.today() + timedelta(days=forecast_config.MAX_HORIZON if forecast_config else 365)
    max_allowed_date = max_future_date

    col1, col2 = st.columns([1, 1])

    with col1:
        with st.container():
            st.markdown("#### Selecciona la fecha")
            selected_date = st.date_input(
                "",
                min_value=HISTORICAL_PRED_MIN,
                max_value=max_allowed_date,
                value=date(2024, 9, 1),
                help="Necesitamos al menos 7 días previos de información para generar las características.",
                label_visibility="collapsed",
            )
            st.caption(
                "El modelo está calibrado con datos históricos. Para días futuros será necesario integrar pronósticos."
            )

    with col2:
        st.markdown("#### Ubicación")
        saved_locations = st.session_state.get("saved_locations", [])
        if saved_locations:
            options_saved = [loc["label"] for loc in saved_locations]
            placeholder = "Elegir dirección guardada"
            default_index = 0
            if selected_label in options_saved:
                default_index = options_saved.index(selected_label) + 1
            saved_choice = st.selectbox(
                "Direcciones guardadas",
                [placeholder] + options_saved,
                index=default_index,
                key="saved_location_select",
            )
            if saved_choice != placeholder:
                chosen = next((loc for loc in saved_locations if loc["label"] == saved_choice), None)
                if chosen:
                    selected_location = {"lat": chosen["lat"], "lon": chosen["lon"]}
                    selected_label = chosen["label"]
                    st.session_state["selected_location"] = selected_location
                    st.session_state["selected_location_label"] = selected_label

        address_input = st.text_input(
            "",
            value="",
            placeholder="Escribe una dirección en Nuevo León",
            key="address_input",
            label_visibility="collapsed",
        )
        buscar_clicked = st.button("🔎 Buscar dirección", use_container_width=True)
        if buscar_clicked:
            if google_api_key:
                suggestions = google_autocomplete(address_input, google_api_key, selected_location)
                if not suggestions:
                    st.warning("Google Maps no devolvió coincidencias. Ajusta la búsqueda o añade referencias.")
                else:
                    st.session_state["autocomplete_results"] = suggestions
                    st.session_state["autocomplete_input"] = address_input
            else:
                coords = geocode_address(address_input)
                if coords is None:
                    st.warning("No se encontró la dirección indicada. Intenta con otro nombre o añade referencias.")
                else:
                    st.success(
                        f"Se encontró la dirección: lat={coords['lat']:.4f}, lon={coords['lon']:.4f}", icon="📍"
                    )
                    register_location(address_input, coords)
                    selected_location = coords
                    selected_label = st.session_state.get("selected_location_label")

        if google_api_key and st.session_state.get("autocomplete_results"):
            options = [item.get("description", "") for item in st.session_state["autocomplete_results"]]
            if options:
                selected_option = st.selectbox(
                    "Coincidencias de Google Maps",
                    options,
                    key="autocomplete_select",
                )
                idx = options.index(selected_option)
                place_id = st.session_state["autocomplete_results"][idx].get("place_id")
                preview = cached_place_details(place_id, google_api_key) if place_id else None
                if preview:
                    st.caption(
                        f"Preview: {preview.get('description', selected_option)} — Lat: {preview['lat']:.4f}, Lon: {preview['lon']:.4f}"
                    )
                if st.button("📍 Usar dirección seleccionada", key="apply_google_selection", use_container_width=True):
                    details = preview
                    if details is None:
                        st.error("No fue posible obtener detalles de la dirección seleccionada.")
                    else:
                        st.success(
                            f"Dirección seleccionada: {details.get('description', selected_option)}", icon="📍"
                        )
                        coords = {"lat": details["lat"], "lon": details["lon"]}
                        register_location(details.get("description", selected_option), coords)
                        selected_location = coords
                        selected_label = st.session_state.get("selected_location_label")
                        st.session_state.pop("autocomplete_results", None)
                        st.session_state.pop("autocomplete_input", None)
            else:
                st.session_state.pop("autocomplete_results", None)

        prev_location = selected_location.copy()
        location = render_map(selected_location, selected_label)
        if (
            abs(location["lat"] - prev_location["lat"]) > 1e-6
            or abs(location["lon"] - prev_location["lon"]) > 1e-6
        ):
            st.session_state.pop("selected_location_label", None)
            selected_label = None
        st.session_state["selected_location"] = location
        selected_location = location

    st.markdown("### Clasificación puntual")
    st.caption("Calcula la probabilidad de lluvia para la fecha seleccionada en la ubicación actual.")
    if st.button("Calcular probabilidad", use_container_width=True):
        is_future = selected_date > HISTORICAL_DATA_END
        if is_future and not forecast_available:
            st.error("El pronóstico futuro requiere el paquete forecast365 disponible en este entorno.")
        else:
            with st.spinner("Calculando…"):
                try:
                    if not is_future:
                        features = build_feature_row(
                            lat=location["lat"],
                            lon=location["lon"],
                            target_date=selected_date,
                            feature_index=feature_index,
                        )
                        results = predict_rain_probability(model, features)
                        label = "Lluvia" if results["prediction"] == 1 else "No lluvia"
                        st.success(
                            f"Resultado: **{label}** — Prob. lluvia: {results['prob_rain']:.2%} | Prob. no lluvia: {results['prob_no_rain']:.2%}"
                        )
                        with st.expander("Características evaluadas"):
                            st.dataframe(features.T, use_container_width=True)
                    else:
                        defaults = st.session_state.get(
                            "forecast_defaults",
                            {
                                "use_accu": bool(forecast_config and forecast_config.ACCU_API_KEY),
                                "location_key": forecast_config.DEFAULT_LOCATION_KEY if forecast_config else "",
                                "threshold": 0.5,
                                "anomaly": 1.0,
                            },
                        )
                        horizon_needed = max(7, (selected_date - date.today()).days + 1)
                        df_json, summary = cached_future_forecast(
                            use_accu=defaults["use_accu"],
                            location_key=defaults["location_key"],
                            horizon=horizon_needed,
                            threshold=defaults["threshold"],
                            anomaly=defaults["anomaly"],
                            lat=location["lat"],
                            lon=location["lon"],
                        )
                        forecast_df = pd.read_json(df_json, convert_dates=["date"])
                        row = forecast_df[forecast_df["date"].dt.date == selected_date]
                        if row.empty:
                            raise ValueError("El horizonte generado no cubre la fecha solicitada.")
                        info = row.iloc[0]
                        label = "Lluvia" if info["prob_lluvia"] >= defaults["threshold"] else "No lluvia"
                        st.success(
                            f"Pronóstico: **{label}** — Prob. lluvia: {info['prob_lluvia']:.2%} (confianza {info['confianza']})"
                        )
                        with st.expander("Detalle del pronóstico"):
                            display_cols = [
                                "date",
                                "prob_lluvia",
                                "llovera",
                                "offset_dias",
                                "horizonte",
                                "confianza",
                            ]
                            st.dataframe(row[display_cols], use_container_width=True)
                except Exception as exc:
                    st.error(f"No fue posible obtener la predicción: {exc}")

    st.divider()
    st.subheader("Clasificación histórica para el punto seleccionado")
    default_hist_start = max(HISTORICAL_PRED_MIN, max_allowed_date - timedelta(days=365))
    history_range = st.date_input(
        "Rango histórico",
        value=(default_hist_start, max_allowed_date),
        min_value=HISTORICAL_PRED_MIN,
        max_value=max_allowed_date,
        key="history_range",
    )

    if isinstance(history_range, tuple) and len(history_range) == 2:
        history_start, history_end = history_range
    else:
        history_start = history_range
        history_end = history_range

    if history_start > history_end:
        history_start, history_end = history_end, history_start

    if st.button("Calcular serie histórica", key="calc_history", use_container_width=True):
        with st.spinner("Generando predicciones para el rango seleccionado…"):
            try:
                feature_table = build_feature_table(
                    lat=location["lat"],
                    lon=location["lon"],
                    start_date=history_start,
                    end_date=history_end,
                    feature_index=feature_index,
                )
            except Exception as exc:
                st.error(f"No fue posible generar la serie histórica: {exc}")
            else:
                features_only = feature_table.drop(columns=["date", "lluvia_real"])
                preds = model.predict(features_only)
                probs = model.predict_proba(features_only)

                results_df = feature_table[["date", "lluvia_real"]].copy()
                results_df["prediccion"] = preds.astype(int)
                results_df["prob_no_lluvia"] = probs[:, 0]
                results_df["prob_lluvia"] = probs[:, 1]
                results_df["acierto"] = results_df["prediccion"] == results_df["lluvia_real"]

                st.dataframe(results_df.tail(30), use_container_width=True)

                report = classification_report(
                    results_df["lluvia_real"],
                    results_df["prediccion"],
                    target_names=["No lluvia", "Lluvia"],
                    zero_division=0,
                )
                st.text("Métricas del rango seleccionado:\n" + report)

                st.line_chart(
                    results_df.set_index("date")[
                        ["prob_lluvia", "prob_no_lluvia"]
                    ],
                    height=250,
                )

                csv_data = results_df.to_csv(index=False).encode("utf-8")
                st.download_button(
                    "Descargar CSV",
                    data=csv_data,
                    file_name=f"predicciones_lluvia_{history_start}_{history_end}.csv",
                    mime="text/csv",
                )

    st.divider()
    st.subheader("Pronóstico a futuro (hasta 365 días)")
    if generate_forecast is None or forecast_config is None:
        st.warning("El paquete forecast365 no está disponible en el entorno. Asegúrate de ejecutar la app desde la raíz del proyecto donde reside `forecast365/`. El pronóstico futuro no estará disponible.")
        forecast_available = False
        google_api_key = os.getenv("GOOGLE_MAPS_API_KEY", "")
    else:
        st.caption("Genera la probabilidad de lluvia hasta un año hacia adelante usando la nueva tubería de pronóstico.")
        forecast_available = True
        google_api_key = os.getenv("GOOGLE_MAPS_API_KEY", "")

    defaults = st.session_state.get(
        "forecast_defaults",
        {
            "use_accu": bool(forecast_config and forecast_config.ACCU_API_KEY),
            "location_key": forecast_config.DEFAULT_LOCATION_KEY if forecast_config else "",
            "threshold": 0.5,
            "anomaly": 1.0,
            "horizon": forecast_config.MAX_HORIZON if forecast_config else 365,
        },
    )

    col_forecast_left, col_forecast_right = st.columns([1, 1])
    with col_forecast_left:
        max_slider = forecast_config.MAX_HORIZON if forecast_config else 365
        horizon_days = st.slider(
            "Horizon (días)",
            min_value=7,
            max_value=max_slider,
            value=min(defaults.get("horizon", max_slider), max_slider),
            step=1,
        )
        threshold = st.slider("Umbral de lluvia", min_value=0.1, max_value=0.9, value=defaults.get("threshold", 0.5), step=0.05)
        anomaly_factor = st.slider(
            "Factor de anomalía climatológica",
            min_value=0.5,
            max_value=1.5,
            value=defaults.get("anomaly", 1.0),
            step=0.05,
            help="Multiplica la climatología base para escenarios más húmedos (>1) o secos (<1).",
        )

    with col_forecast_right:
        use_accu = st.checkbox(
            "Usar AccuWeather",
            value=defaults.get("use_accu", False),
            help="Requiere `ACCUWEATHER_API_KEY`. Si no hay clave, se usará Open-Meteo + climatología.",
        )
        location_key = st.text_input(
            "AccuWeather location key",
            value=defaults.get("location_key", forecast_config.DEFAULT_LOCATION_KEY if forecast_config else ""),
            help="Puedes generar el location key desde AccuWeather Locations API.",
        )

    if st.button("Generar pronóstico futuro", use_container_width=True, disabled=not forecast_available):
        with st.spinner("Calculando pronóstico 365d…"):
            try:
                df_json, summary = cached_future_forecast(
                    use_accu=use_accu,
                    location_key=location_key,
                    horizon=horizon_days,
                    threshold=threshold,
                    anomaly=anomaly_factor,
                    lat=location["lat"],
                    lon=location["lon"],
                )
                forecast_df = pd.read_json(df_json, convert_dates=["date"])
            except Exception as exc:
                st.error(f"No se pudo generar el pronóstico: {exc}")
            else:
                st.success(f"Pronóstico generado para {len(forecast_df)} días.")
                st.json({"Promedio por horizonte": summary})

                chart_data = forecast_df.set_index("date")["prob_lluvia"]
                st.line_chart(chart_data, height=250)

                # Heatmap rápido
                heatmap_df = forecast_df.copy()
                heatmap_df["year"] = heatmap_df["date"].dt.year
                heatmap_df["month"] = heatmap_df["date"].dt.month
                heatmap_df["day"] = heatmap_df["date"].dt.day
                years = sorted(heatmap_df["year"].unique())
                fig, axes = plt.subplots(1, len(years), figsize=(5 * len(years), 4), sharey=True)
                if len(years) == 1:
                    axes = [axes]
                for ax, year in zip(axes, years):
                    year_df = heatmap_df[heatmap_df["year"] == year]
                    pivot = year_df.pivot_table(
                        index="day",
                        columns="month",
                        values="prob_lluvia",
                        aggfunc="mean",
                    )
                    pivot = pivot.reindex(index=range(1, 32), columns=range(1, 13))
                    sns.heatmap(
                        pivot,
                        cmap="Blues",
                        cbar_kws={"label": "Prob. lluvia"} if ax is axes[-1] else None,
                        linewidths=0.3,
                        ax=ax,
                    )
                    ax.set_title(f"{year}")
                    ax.set_xlabel("Mes")
                    ax.set_xticklabels([month_abbr[m] for m in range(1, 13)], rotation=45, ha="right", fontsize=8)
                    ax.set_ylabel("Día")
                    ax.set_yticks(range(1, 32, 2))
                plt.tight_layout()
                st.pyplot(fig, clear_figure=True)

                st.session_state["forecast_defaults"] = {
                    "use_accu": use_accu,
                    "location_key": location_key,
                    "threshold": threshold,
                    "anomaly": anomaly_factor,
                    "horizon": horizon_days,
                }

                csv_download = forecast_df.to_csv(index=False).encode("utf-8")
                st.download_button(
                    "Descargar pronóstico futuro",
                    data=csv_download,
                    file_name="pronostico_lluvia_365d_streamlit.csv",
                    mime="text/csv",
                )

    st.sidebar.header("Configuración")
    if os.getenv("GOOGLE_MAPS_API_KEY"):
        st.sidebar.success("Google Maps habilitado")
    else:
        st.sidebar.warning(
            "Define la variable de entorno `GOOGLE_MAPS_API_KEY` para habilitar mosaicos de Google Maps. Actualmente se usa OpenStreetMap."
        )
    st.sidebar.info(
        "Instala dependencias: `pip install streamlit streamlit-folium folium joblib requests geopy` (y `xgboost` si el notebook lo requiere)."
    )


if __name__ == "__main__":
    main()
