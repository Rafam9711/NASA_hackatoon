#!/usr/bin/env python3
"""Exporta el pronóstico del modelo y AccuWeather en formato JSON para el frontend."""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))


def load_env() -> None:
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        if not key:
            continue
        os.environ.setdefault(key, value.strip())


load_env()

from forecast365 import config  # noqa: E402
from forecast365.pipeline import generate_forecast  # noqa: E402
from forecast365.data_sources.accuweather import (  # noqa: E402
    fetch_current_conditions,
    fetch_daily_extended_forecast,
    fetch_daily_forecast,
    fetch_hourly_forecast,
)

SPANISH_WEEKDAYS = [
    "Lunes",
    "Martes",
    "Miercoles",
    "Jueves",
    "Viernes",
    "Sabado",
    "Domingo",
]

SPANISH_MONTHS = [
    "",
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
]

SPANISH_MONTHS_SHORT = [
    "",
    "Ene",
    "Feb",
    "Mar",
    "Abr",
    "May",
    "Jun",
    "Jul",
    "Ago",
    "Sep",
    "Oct",
    "Nov",
    "Dic",
]


RAIN_CODES = {
    12,
    13,
    14,
    15,
    16,
    17,
    18,
    25,
    26,
    29,
    30,
    31,
    32,
    39,
    40,
    41,
    42,
    43,
    44,
}
STORM_CODES = {15, 16, 41, 42}
SNOW_CODES = {19, 20, 21, 22, 23, 24}
CLEAR_NIGHT = {33, 34}
CLOUDY_NIGHT = {35, 36, 37, 38}


def weekday_name(dt: datetime) -> str:
    return SPANISH_WEEKDAYS[dt.weekday()]


def month_name(month_index: int) -> str:
    if 0 <= month_index < len(SPANISH_MONTHS):
        return SPANISH_MONTHS[month_index].capitalize()
    return ""


def month_name_short(month_index: int) -> str:
    if 0 <= month_index < len(SPANISH_MONTHS_SHORT):
        return SPANISH_MONTHS_SHORT[month_index]
    return ""


def parse_iso_date(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def safe_float(value: Any, default: Optional[float] = None) -> Optional[float]:
    try:
        num = float(value)
        if math.isnan(num):
            return default
        return num
    except (TypeError, ValueError):
        return default


def safe_int(value: Any, default: Optional[int] = None) -> Optional[int]:
    try:
        num = int(round(float(value)))
        return num
    except (TypeError, ValueError):
        return default


def icon_from_accu(code: Optional[int], is_day: bool) -> str:
    if code is None:
        return "cloud"
    if code in STORM_CODES:
        return "storm"
    if code in SNOW_CODES:
        return "snow"
    if code in RAIN_CODES:
        return "cloud-rain"
    if not is_day:
        if code in CLEAR_NIGHT:
            return "moon"
        if code in CLOUDY_NIGHT:
            return "cloud-moon"
        return "cloud-moon"
    if code in {1, 2, 3, 4, 5, 30, 31}:
        return "sun"
    if code in {6, 7, 8, 11}:
        return "cloud-sun"
    return "cloud"


def icon_from_probability(prob: Optional[float], precip: Optional[float], is_day: bool) -> str:
    if prob is None:
        return "cloud"
    if prob >= 0.7 or (precip or 0.0) >= 10.0:
        return "cloud-rain"
    if prob >= 0.4:
        return "cloud-sun" if is_day else "cloud-moon"
    return "sun" if is_day else "moon"


def describe_probability(prob: Optional[float]) -> str:
    if prob is None:
        return "Condiciones estables"
    if prob >= 0.7:
        return "Lluvia muy probable"
    if prob >= 0.5:
        return "Probables chubascos"
    if prob >= 0.3:
        return "Posibles lluvias aisladas"
    return "Cielo mayormente estable"


def extract_air_and_pollen(entry: dict, name: str) -> Optional[dict]:
    for item in entry.get("AirAndPollen", []):
        if item.get("Name") == name:
            return item
    return None


def convert_daily_payload(payload: Optional[dict]) -> Dict[str, dict]:
    results: Dict[str, dict] = {}
    if not payload:
        return results
    for entry in payload.get("DailyForecasts", []):
        date_key = parse_iso_date(entry["Date"]).date().isoformat()
        temperature = entry.get("Temperature", {})
        real_feel = entry.get("RealFeelTemperature", {})
        day_block = entry.get("Day", {})
        air_quality = extract_air_and_pollen(entry, "AirQuality")
        uv_info = extract_air_and_pollen(entry, "UVIndex")
        results[date_key] = {
            "max": safe_float(temperature.get("Maximum", {}).get("Value")),
            "min": safe_float(temperature.get("Minimum", {}).get("Value")),
            "feels_like": safe_float(real_feel.get("Maximum", {}).get("Value")),
            "phrase": day_block.get("IconPhrase"),
            "icon_code": day_block.get("Icon"),
            "is_day": True,
            "rain_probability": safe_int(day_block.get("RainProbability"), 0),
            "humidity_avg": safe_int(day_block.get("RelativeHumidity", {}).get("Average")),
            "wind_speed": safe_float(day_block.get("Wind", {}).get("Speed", {}).get("Value")),
            "wind_dir": day_block.get("Wind", {}).get("Direction", {}).get("Localized"),
            "uv_index": uv_info.get("Value") if uv_info else None,
            "uv_category": uv_info.get("Category") if uv_info else None,
            "air_quality": air_quality.get("Category") if air_quality else None,
            "precip_mm": safe_float(day_block.get("TotalLiquid", {}).get("Value")),
        }
    return results


def convert_hourly_payload(payload: Optional[List[dict]]) -> List[dict]:
    if not payload:
        return []
    hours: List[dict] = []
    for idx, entry in enumerate(payload[:12]):
        dt = parse_iso_date(entry["DateTime"])
        label = "Ahora" if idx == 0 else dt.strftime("%H:%M")
        temperature = entry.get("Temperature", {}).get("Value")
        hours.append(
            {
                "time": label,
                "temp": safe_int(temperature, 0) or 0,
                "icon": icon_from_accu(entry.get("WeatherIcon"), entry.get("IsDaylight", True)),
            }
        )
    return hours


def build_calendar_card(
    date_str: str,
    row: pd.Series,
    daily_info: Optional[dict],
) -> dict:
    date_dt = row["date"].to_pydatetime()
    prob = safe_float(row.get("prob_lluvia"), 0.0) or 0.0
    precip = safe_float(row.get("om_precipitation_sum"), 0.0) or 0.0

    month_full = month_name(date_dt.month)
    month_short = month_name_short(date_dt.month)
    weekday_full = weekday_name(date_dt)
    weekday_short = f"{weekday_full[:3]}."

    max_temp = daily_info.get("max") if daily_info else safe_float(row.get("om_temperature_2m_max"))
    min_temp = daily_info.get("min") if daily_info else safe_float(row.get("om_temperature_2m_min"))
    feels_like = daily_info.get("feels_like") if daily_info else safe_float(row.get("om_apparent_temperature_max"))
    humidity = daily_info.get("humidity_avg") if daily_info else safe_int(row.get("RH2M"))
    wind_speed = daily_info.get("wind_speed") if daily_info else None
    wind_dir = daily_info.get("wind_dir") if daily_info else None
    uv_index = daily_info.get("uv_index") if daily_info else None
    uv_category = daily_info.get("uv_category") if daily_info else None
    air_quality = daily_info.get("air_quality") if daily_info else None

    icon = (
        icon_from_accu(daily_info.get("icon_code"), True)
        if daily_info and daily_info.get("icon_code") is not None
        else icon_from_probability(prob, precip, True)
    )
    description = daily_info.get("phrase") if daily_info and daily_info.get("phrase") else describe_probability(prob)

    wind = None
    if wind_speed is not None and wind_dir:
        wind = f"{round(wind_speed)} km/h {wind_dir}"
    elif wind_speed is not None:
        wind = f"{round(wind_speed)} km/h"

    uv_text = None
    if uv_index is not None:
        uv_val = round(uv_index)
        uv_caption = uv_category or ""
        uv_text = f"{uv_val} ({uv_caption})" if uv_caption else str(uv_val)

    precip_from_daily = daily_info.get("precip_mm") if daily_info else None
    precip_total = precip_from_daily if precip_from_daily is not None else precip

    return {
        "date": date_str,
        "day_label": f"{weekday_full}, {date_dt.day:02d} {month_full} {date_dt.year}",
        "day_short": f"{weekday_short} {date_dt.day:02d} {month_short} {date_dt.year}",
        "temp": round(max_temp) if max_temp is not None else None,
        "max": round(max_temp) if max_temp is not None else None,
        "min": round(min_temp) if min_temp is not None else None,
        "description": description,
        "icon": icon,
        "feelsLike": f"{round(feels_like)}°" if feels_like is not None else "--",
        "humidity": f"{humidity}%" if humidity is not None else "--",
        "wind": wind or "--",
        "uvIndex": uv_text or "--",
        "airQuality": air_quality or "--",
        "rainProbability": round(prob * 100),
        "precipMM": round(precip_total, 1) if precip_total is not None else 0.0,
    }


def build_daily_list(calendar_cards: List[dict]) -> List[dict]:
    items: List[dict] = []
    for card in calendar_cards[:7]:
        items.append(
            {
                "day": card["date"],
                "label": card.get("day_short", card.get("day_label")),
                "max": card.get("max") or 0,
                "min": card.get("min") or 0,
                "icon": card.get("icon", "cloud"),
            }
        )
    for item in items:
        item["day"] = item.pop("label")
    return items


def build_custom_results(calendar_cards: List[dict]) -> List[dict]:
    ranked = sorted(calendar_cards, key=lambda x: x.get("rainProbability", 0), reverse=True)
    return [
        {
            "day": card["day_label"],
            "temp": card.get("temp") or 0,
            "description": card.get("description", ""),
            "icon": card.get("icon", "cloud"),
            "feelsLike": card.get("feelsLike", "--"),
            "humidity": card.get("humidity", "--"),
            "wind": card.get("wind", "--"),
            "uvIndex": card.get("uvIndex", "--"),
        }
        for card in ranked[:4]
    ]


def build_current_block(
    city: str,
    calendar_cards: List[dict],
    current_payload: Optional[List[dict]],
) -> Dict[str, Any]:
    now = datetime.now()
    current_card = calendar_cards[0] if calendar_cards else None

    default_date_label = f"{weekday_name(now)}, {now.day:02d} {month_name(now.month)} {now.year}"
    date_label = current_card.get("day_label") if current_card else default_date_label

    obs_time = now
    if current_payload:
        current = current_payload[0]
        obs_raw = current.get("LocalObservationDateTime")
        if obs_raw:
            try:
                obs_time = parse_iso_date(obs_raw)
            except ValueError:
                obs_time = now

    time_label = obs_time.strftime("%H:%M")
    display_time = f"{date_label} · {time_label}"

    if current_payload:
        current = current_payload[0]
        temp_val = safe_float(current.get("Temperature", {}).get("Metric", {}).get("Value"))
        icon = icon_from_accu(current.get("WeatherIcon"), current.get("IsDayTime", True))
        description = current.get("WeatherText")
        max_temp = current_card.get("max") if current_card else None
        min_temp = current_card.get("min") if current_card else None
    else:
        temp_val = current_card.get("temp") if current_card else None
        icon = current_card.get("icon") if current_card else "cloud"
        description = current_card.get("description") if current_card else "Sin datos"
        max_temp = current_card.get("max") if current_card else None
        min_temp = current_card.get("min") if current_card else None

    return {
        "city": city,
        "time": display_time,
        "dateLabel": date_label,
        "timeLabel": time_label,
        "temp": temp_val,
        "description": description or "Sin datos",
        "maxTemp": max_temp,
        "minTemp": min_temp,
        "icon": icon,
    }


def build_details_block(current_payload: Optional[List[dict]], calendar_cards: List[dict]) -> Dict[str, str]:
    if current_payload:
        current = current_payload[0]
        feels_like = current.get("RealFeelTemperature", {}).get("Metric", {}).get("Value")
        humidity = current.get("RelativeHumidity")
        wind_speed = current.get("Wind", {}).get("Speed", {}).get("Metric", {}).get("Value")
        wind_dir = current.get("Wind", {}).get("Direction", {}).get("Localized")
        uv_index = current.get("UVIndex")
        uv_text = current.get("UVIndexText")
        air_quality_summary = current.get("AirQuality", {})
        feels_like_text = f"{round(feels_like)}°C" if feels_like is not None else "--"
        humidity_text = f"{humidity}%" if humidity is not None else "--"
        wind_text = "--"
        if wind_speed is not None and wind_dir:
            wind_text = f"{round(wind_speed)} km/h {wind_dir}"
        elif wind_speed is not None:
            wind_text = f"{round(wind_speed)} km/h"
        uv_caption = f"{uv_index} ({uv_text})" if uv_index is not None and uv_text else (str(uv_index) if uv_index is not None else "--")
        air_quality = air_quality_summary.get("Category") if isinstance(air_quality_summary, dict) else None
        air_quality_text = air_quality or "--"
        if (air_quality_text == "--" or air_quality_text is None) and calendar_cards:
            air_quality_text = calendar_cards[0].get("airQuality", "--")
        if (uv_caption == "--" or uv_caption is None) and calendar_cards:
            uv_caption = calendar_cards[0].get("uvIndex", "--")
    else:
        card = calendar_cards[0] if calendar_cards else {}
        feels_like_text = card.get("feelsLike", "--")
        humidity_text = card.get("humidity", "--")
        wind_text = card.get("wind", "--")
        uv_caption = card.get("uvIndex", "--")
        air_quality_text = card.get("airQuality", "--")

    return {
        "feelsLike": feels_like_text,
        "humidity": humidity_text,
        "wind": wind_text,
        "uvIndex": uv_caption,
        "airQuality": air_quality_text,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera una salida JSON lista para el frontend")
    parser.add_argument("--location", default=config.DEFAULT_LOCATION_KEY, help="Clave de ubicación AccuWeather")
    parser.add_argument("--city", default="Monterrey, NL", help="Nombre de la ciudad a mostrar en UI")
    parser.add_argument("--horizon", type=int, default=730, help="Número de días a pronosticar")
    parser.add_argument("--threshold", type=float, default=0.5, help="Umbral de clasificación del modelo")
    parser.add_argument("--anomaly", type=float, default=1.0, help="Factor de anomalía climatológica")
    parser.add_argument("--lat", type=float, default=config.DEFAULT_LAT, help="Latitud objetivo")
    parser.add_argument("--lon", type=float, default=config.DEFAULT_LON, help="Longitud objetivo")
    parser.add_argument("--use-accu", default="true", help="Usar AccuWeather (true/false)")
    args = parser.parse_args()

    use_accu = args.use_accu.lower() == "true"

    forecast_df, _ = generate_forecast(
        use_accuweather=use_accu,
        location_key=args.location,
        horizon=args.horizon,
        threshold=args.threshold,
        anomaly=args.anomaly,
        lat=args.lat,
        lon=args.lon,
        save_outputs=False,
        logger=None,
    )

    forecast_df = forecast_df.copy()
    forecast_df.sort_values("date", inplace=True)

    accu_daily: Dict[str, dict] = {}
    hourly_payload: List[dict] = []
    current_payload: Optional[List[dict]] = None
    if use_accu and config.ACCU_API_KEY:
        accu_daily = convert_daily_payload(fetch_daily_extended_forecast(args.location))
        short_term_daily = convert_daily_payload(fetch_daily_forecast(args.location, days=5))
        accu_daily.update(short_term_daily)
        hourly_payload = convert_hourly_payload(
            fetch_hourly_forecast(args.location, hours=12)
        )
        current_payload = fetch_current_conditions(args.location)

    calendar_cards: List[dict] = []
    for _, row in forecast_df.iterrows():
        date_str = row["date"].strftime("%Y-%m-%d")
        daily_info = accu_daily.get(date_str)
        calendar_cards.append(build_calendar_card(date_str, row, daily_info))

    weather_block = {
        "current": build_current_block(args.city, calendar_cards, current_payload),
        "hourly": hourly_payload,
        "daily": build_daily_list(calendar_cards),
        "details": build_details_block(current_payload, calendar_cards),
    }

    payload = {
        "weather": weather_block,
        "customResults": build_custom_results(calendar_cards),
        "calendarCards": calendar_cards,
    }

    print(json.dumps(payload, ensure_ascii=False, default=lambda o: o))


if __name__ == "__main__":
    main()
