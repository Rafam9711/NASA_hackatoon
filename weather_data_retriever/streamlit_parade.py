
"""Streamlit app that answers "¿Va a llover en mi desfile?" using NASA climatology + Open-Meteo forecast."""

import datetime as dt
import re
import time
from pathlib import Path

import pandas as pd
import streamlit as st

from weather_data_retriever import (
    fetch_larc_power_historical_weather_data,
    fetch_open_meteo_weather_data,
)


st.set_page_config(page_title="¿Va a llover en mi desfile?", layout="wide")
st.title("¿Va a llover en mi desfile?")
st.write(
    "Usamos climatología histórica de NASA POWER y el pronóstico de Open-Meteo para estimar la probabilidad de lluvia en tu fecha elegida."
)



CACHE_ROOT = Path(".cache") / "nasa_power"


def slugify_location(location: str) -> str:
    """Create a filesystem-friendly key for a location string."""
    slug = re.sub(r"[^0-9a-zA-Z]+", "_", location.strip().lower())
    return slug.strip("_") or "location"


def load_or_fetch_year(location: str, year: int) -> pd.DataFrame:
    """Fetch daily data for a specific year, using on-disk cache if available."""

    CACHE_ROOT.mkdir(parents=True, exist_ok=True)
    location_dir = CACHE_ROOT / slugify_location(location)
    location_dir.mkdir(parents=True, exist_ok=True)
    cache_file = location_dir / f"{year}.pkl"

    if cache_file.exists():
        year_df = pd.read_pickle(cache_file)
        return year_df

    start = f"{year}-01-01"
    end = f"{year}-12-31"
    year_df = fetch_larc_power_historical_weather_data(
        location_name=location,
        start_date=start,
        end_date=end,
        aggregation="daily",
    )

    year_df = year_df.copy()
    if not year_df.empty:
        year_df["date"] = pd.to_datetime(year_df["date"])
        year_df["source_year"] = year
    year_df.to_pickle(cache_file)

    # Give the API a brief break before the next request
    time.sleep(1.5)
    return year_df

@st.cache_data(show_spinner=False)
def load_climatology(location: str, start_year: int, end_year: int, rain_threshold: float) -> pd.DataFrame:
    """Return daily rain climatology (probability + average precip) for a location."""

    years = list(range(start_year, end_year + 1))
    if not years:
        raise ValueError("Rango de años inválido para la climatología.")

    yearly_frames = []
    for year in years:
        year_df = load_or_fetch_year(location, year)
        if year_df.empty:
            continue
        if "date" not in year_df.columns:
            year_df = year_df.copy()
            year_df["date"] = pd.to_datetime(year_df["date"])
        yearly_frames.append(year_df)

    if not yearly_frames:
        raise ValueError("No se pudieron obtener datos históricos para la climatología.")

    hist_df = pd.concat(yearly_frames, ignore_index=True)
    hist_df["date"] = pd.to_datetime(hist_df["date"])

    rain = hist_df["PRECTOTCORR"].astype(float)
    valid = rain >= 0
    hist_df = hist_df[valid]
    hist_df["rain_flag"] = rain[valid] > rain_threshold
    hist_df["day_of_year"] = hist_df["date"].dt.strftime("%m-%d")

    prob = (
        hist_df.groupby("day_of_year")["rain_flag"].mean().rename("climatology_prob")
    )
    avg_precip = (
        hist_df.groupby("day_of_year")["PRECTOTCORR"].mean().rename("avg_precip_mm")
    )
    samples = (
        hist_df.groupby("day_of_year")["rain_flag"].size().rename("samples")
    )
    climatology = pd.concat([prob, avg_precip, samples], axis=1)
    climatology.index.name = "day_of_year"
    return climatology


@st.cache_data(show_spinner=False)
def load_forecast(location: str, rain_threshold: float) -> pd.DataFrame:
    """Return daily forecast from Open-Meteo enriched with probability values."""

    variables = [
        "temperature_2m_max",
        "temperature_2m_min",
        "precipitation_sum",
        "rain_sum",
        "precipitation_probability_mean",
    ]
    forecast_df, _ = fetch_open_meteo_weather_data(
        location_name=location,
        aggregation="daily",
        case="forecast",
        variables_to_fetch=variables,
    )

    df = forecast_df.copy()
    df["time"] = pd.to_datetime(df["time"], unit="s")

    if "precipitation_probability_mean" in df.columns:
        df["prob_forecast"] = df["precipitation_probability_mean"] / 100.0
    else:
        df["prob_forecast"] = (df.get("precipitation_sum", 0) > rain_threshold).astype(float)

    df["day_of_year"] = df["time"].dt.strftime("%m-%d")
    return df


today = dt.date.today()
default_date = today + dt.timedelta(days=2)

with st.form("inputs"):
    location = st.text_input(
        "¿Dónde será el desfile?",
        value="Monterrey, Nuevo Leon, Mexico",
        help="Escribe una ciudad o localidad reconocida (se usa geocodificación OSM).",
    )
    parade_date = st.date_input(
        "¿Cuándo es el desfile?",
        value=default_date,
        min_value=today,
    )
    climatology_years = st.slider(
        "Años históricos a considerar",
        min_value=3,
        max_value=10,
        value=7,
        help="Cantidad de años hacia atrás (terminando en el último año completo) para la climatología.",
    )
    weight_forecast = st.slider(
        "Peso del pronóstico",
        min_value=0.0,
        max_value=1.0,
        value=0.6,
        step=0.05,
        help="Combina el pronóstico reciente con la climatología histórica.",
    )
    rain_threshold = st.number_input(
        "Umbral de precipitación para considerar lluvia (mm)",
        min_value=0.0,
        value=0.1,
        step=0.1,
    )
    submitted = st.form_submit_button("Calcular probabilidad")

if submitted:
    if not location.strip():
        st.error("Por favor indica una ubicación válida.")
    else:
        with st.spinner("Consultando datos..."):
            end_year = today.year - 1
            start_year = end_year - climatology_years + 1
            try:
                climatology = load_climatology(
                    location.strip(), start_year, end_year, rain_threshold
                )
            except (InterruptedError, ValueError) as exc:
                st.error(f"No fue posible obtener la climatología de NASA POWER: {exc}")
                st.stop()

            try:
                forecast_df = load_forecast(location.strip(), rain_threshold)
            except Exception as exc:
                st.error(f"No fue posible obtener el pronóstico de Open-Meteo: {exc}")
                st.stop()

        day_key = parade_date.strftime("%m-%d")
        clim_row = climatology.loc[day_key] if day_key in climatology.index else None

        parade_forecast = forecast_df[forecast_df["time"].dt.date == parade_date]

        if parade_forecast.empty:
            st.warning(
                "Open-Meteo no ofrece pronóstico para esa fecha (probablemente está fuera del horizonte disponible)."
            )
        else:
            fc_row = parade_forecast.iloc[0]

            if clim_row is not None:
                climatology_prob = float(clim_row["climatology_prob"])
                avg_precip = float(clim_row["avg_precip_mm"])
                samples = int(clim_row["samples"])
            else:
                climatology_prob = float(climatology["climatology_prob"].mean())
                avg_precip = float(climatology["avg_precip_mm"].mean())
                samples = int(climatology["samples"].mean())

            prob_forecast = float(fc_row["prob_forecast"])
            combined_prob = weight_forecast * prob_forecast + (1 - weight_forecast) * climatology_prob

            rain_prediction = "Sí" if combined_prob >= 0.5 else "No"

            st.subheader("Resultado")
            st.metric(
                label="¿Va a llover en mi desfile?",
                value=rain_prediction,
                delta=f"Prob. combinada {combined_prob:.0%}",
            )

            col_a, col_b, col_c, col_d = st.columns(4)
            col_a.metric("Pronóstico Open-Meteo", f"{prob_forecast:.0%}")
            col_b.metric("Climatología", f"{climatology_prob:.0%}", help=f"Basada en {samples} días históricos.")
            col_c.metric("Precipitación esperada (mm)", f"{float(fc_row.get('precipitation_sum', 0.0)):.2f}")
            col_d.metric("Promedio hist. (mm)", f"{avg_precip:.2f}")

            st.caption(
                f"La climatología usa años completos entre {start_year} y {end_year} con umbral {rain_threshold} mm."
            )

            with st.expander("Tabla del pronóstico completo"):
                merged = forecast_df.merge(
                    climatology.reset_index(), how="left", on="day_of_year"
                )
                merged["combined_prob"] = (
                    weight_forecast * merged["prob_forecast"]
                    + (1 - weight_forecast) * merged["climatology_prob"].fillna(climatology_prob)
                )
                merged_display = merged[[
                    "time",
                    "precipitation_sum",
                    "prob_forecast",
                    "climatology_prob",
                    "combined_prob",
                ]]
                st.dataframe(merged_display)

            st.success("Cálculo completado")
else:
    st.info("Completa el formulario y presiona *Calcular probabilidad*.")
