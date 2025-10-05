import datetime as dt
import pandas as pd
import streamlit as st

from weather_data_retriever import fetch_larc_power_historical_weather_data


st.set_page_config(page_title="Probabilidad de lluvia", layout="wide")
st.title("Probabilidad de lluvia con datos de NASA POWER")
st.write(
    """Consulta la probabilidad histórica de lluvia en un punto usando la función
    `fetch_larc_power_historical_weather_data`. Ajusta los parámetros y obtén un resumen
    junto con las series diarias y mensuales."""
)


def fetch_daily_data(location: str, start: str, end: str) -> pd.DataFrame:
    """Envuelve la llamada a la librería con caché para evitar peticiones repetidas."""

    @st.cache_data(show_spinner=False)
    def _do_fetch(location: str, start: str, end: str) -> pd.DataFrame:
        df = fetch_larc_power_historical_weather_data(
            location_name=location,
            start_date=start,
            end_date=end,
            aggregation="daily",
        )
        return df

    return _do_fetch(location, start, end)


with st.form("rain-probability-form"):
    default_start = dt.date.today().replace(year=dt.date.today().year - 1, month=1, day=1)
    default_end = dt.date.today().replace(month=12, day=31)

    location = st.text_input(
        "Ubicación",
        value="Monterrey, Nuevo Leon, Mexico",
        help="Acepta nombres de lugares geocodificables (OpenStreetMap).",
    )
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("Fecha inicio", value=default_start, format="YYYY-MM-DD")
    with col2:
        end_date = st.date_input("Fecha fin", value=default_end, format="YYYY-MM-DD")

    threshold = st.number_input(
        "Umbral de lluvia (mm)",
        min_value=0.0,
        value=0.1,
        step=0.1,
        help="Se considera día lluvioso cuando la precipitación corregida (PRECTOTCORR) supera este valor.",
    )

    submitted = st.form_submit_button("Calcular probabilidad")

if submitted:
    if start_date > end_date:
        st.error("La fecha de inicio no puede ser posterior a la fecha final.")
    else:
        start_str = start_date.strftime("%Y-%m-%d")
        end_str = end_date.strftime("%Y-%m-%d")

        try:
            with st.spinner("Consultando API de NASA POWER..."):
                daily_df = fetch_daily_data(location, start_str, end_str)
        except Exception as exc:
            st.error(f"No fue posible recuperar datos: {exc}")
        else:
            if daily_df.empty:
                st.warning("La consulta no devolvió datos para los parámetros seleccionados.")
            else:
                df = daily_df.copy()
                df["date"] = pd.to_datetime(df["date"])
                df.sort_values("date", inplace=True)
                df["precipitation_mm"] = df["PRECTOTCORR"].astype(float)
                df["rainy_day"] = df["precipitation_mm"] > float(threshold)

                prob = df["rainy_day"].mean()
                rainy_days = int(df["rainy_day"].sum())
                total_days = len(df)

                st.subheader("Resumen")
                col_a, col_b, col_c = st.columns(3)
                col_a.metric("Probabilidad diaria de lluvia", f"{prob:.1%}")
                col_b.metric("Días con lluvia", f"{rainy_days}")
                col_c.metric("Total de días", f"{total_days}")

                st.caption(
                    "El cálculo se basa en la columna `PRECTOTCORR` (precipitación corregida, mm/día)."
                )

                with st.expander("Ver datos diarios"):
                    st.dataframe(df[["date", "precipitation_mm", "rainy_day"]])

                st.subheader("Precipitación diaria (mm)")
                st.line_chart(df.set_index("date")["precipitation_mm"])

                monthly_prob = (
                    df.set_index("date")
                    .resample("M")
                    .agg({"rainy_day": "mean", "precipitation_mm": "sum"})
                )
                monthly_prob = monthly_prob.rename(
                    columns={
                        "rainy_day": "prob_rainy_day",
                        "precipitation_mm": "precipitation_sum_mm",
                    }
                )
                monthly_prob.index = monthly_prob.index.to_period("M").astype(str)

                st.subheader("Resumen mensual")
                st.dataframe(monthly_prob)
                st.bar_chart(monthly_prob["prob_rainy_day"])

                st.success("Cálculo completado")
else:
    st.info("Rellena el formulario y presiona *Calcular probabilidad*." )
