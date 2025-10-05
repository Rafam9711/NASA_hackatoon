'use client';

import { useEffect } from "react";
import Script from "next/script";
const GEMINI_MODEL = "models/gemini-pro";
const DEFAULT_LOCATION = {
  key: "2425606",
  name: "Monterrey, NL",
};
const MS_PER_DAY = 24 * 60 * 60 * 1000;
const TODAY_ISO = new Date().toISOString().split("T")[0];
const GOOGLE_MAPS_API_KEY = process.env.NEXT_PUBLIC_GOOGLE_MAPS_API_KEY || "";

const WEATHER_ICONS = {
  sun: '<i class="fas fa-sun text-yellow-400 text-3xl"></i>',
  moon: '<i class="fas fa-moon text-blue-200 text-3xl"></i>',
  "cloud-sun": '<i class="fas fa-cloud-sun text-gray-300 text-3xl"></i>',
  "cloud-moon": '<i class="fas fa-cloud-moon text-gray-400 text-3xl"></i>',
  cloud: '<i class="fas fa-cloud text-gray-400 text-3xl"></i>',
  "cloud-rain": '<i class="fas fa-cloud-showers-heavy text-blue-400 text-3xl"></i>',
  storm: '<i class="fas fa-bolt text-yellow-300 text-3xl"></i>',
  snow: '<i class="fas fa-snowflake text-white text-3xl"></i>',
};

const DETAIL_LABELS = {
  feelsLike: "Sensación",
  humidity: "Humedad",
  wind: "Viento",
  uvIndex: "Índice UV",
  airQuality: "Cal. Aire",
  pressure: "Presión",
  visibility: "Visibilidad",
};

const clamp = (value, min, max) => Math.min(Math.max(value, min), max);

const capitalize = (value = "") => value.charAt(0).toUpperCase() + value.slice(1);

const formatTemperature = (value, withSymbol = false) => {
  if (typeof value === "number" && !Number.isNaN(value)) {
    const rounded = Math.round(value);
    return withSymbol ? `${rounded}°` : `${rounded}`;
  }
  if (typeof value === "string" && value.trim() !== "") {
    return withSymbol ? `${value}` : value;
  }
  return withSymbol ? "--°" : "--";
};

const formatPercentage = (value) => {
  if (typeof value === "number" && !Number.isNaN(value)) {
    return `${clamp(Math.round(value), 0, 100)}%`;
  }
  return "--";
};

const getWeatherIconKey = (description = "") => {
  const normalized = description.toLowerCase();
  if (normalized.includes("tormenta")) return "storm";
  if (normalized.includes("nieve")) return "snow";
  if (normalized.includes("lluv")) return "cloud-rain";
  if (normalized.includes("nublado")) return "cloud";
  if (normalized.includes("parcial")) {
    return normalized.includes("noche") || normalized.includes("luna") ? "cloud-moon" : "cloud-sun";
  }
  if (normalized.includes("noche") || normalized.includes("luna")) return "moon";
  return "sun";
};

const buildFallbackWeather = () => {
  const now = new Date();
  return {
    current: {
      city: DEFAULT_LOCATION.name,
      time: now.toLocaleString("es-MX", {
        weekday: "long",
        day: "numeric",
        month: "long",
        hour: "2-digit",
        minute: "2-digit",
      }),
      temp: 24,
      maxTemp: 28,
      minTemp: 18,
      description: "Clima despejado",
      icon: "sun",
    },
    hourly: Array.from({ length: 12 }, (_, index) => ({
      time: new Date(now.getTime() + index * 60 * 60 * 1000).toLocaleTimeString("es-MX", { hour: "2-digit", minute: "2-digit" }),
      icon: index % 2 === 0 ? "sun" : "cloud-sun",
      temp: 24 + clamp(Math.sin(index) * 2, -3, 4),
    })),
    daily: Array.from({ length: 7 }, (_, index) => ({
      day: new Date(Date.now() + index * MS_PER_DAY).toLocaleDateString("es-MX", { weekday: "long" }),
      icon: index % 3 === 0 ? "cloud-rain" : "cloud-sun",
      max: 27 + clamp(Math.sin(index) * 5, -3, 4),
      min: 18 + clamp(Math.cos(index) * 4, -4, 3),
      description: index % 3 === 0 ? "Probabilidad de lluvia" : "Mayormente despejado",
    })),
    details: {
      feelsLike: "25°",
      humidity: "60%",
      airQuality: "Buena",
      wind: "12 km/h NE",
      uvIndex: "5",
      pressure: "1013 hPa",
      visibility: "10 km",
    },
  };
};

const buildHourlyForecast = (currentWeather) => {
  if (!currentWeather) return [];
  const baseTemp = typeof currentWeather.temperature === "number" ? currentWeather.temperature : 22;
  const iconKey = getWeatherIconKey(currentWeather.description);
  const now = new Date();
  return Array.from({ length: 12 }, (_, index) => {
    const date = new Date(now.getTime() + index * 60 * 60 * 1000);
    const tempVariation = Math.sin(index / 2) * 2;
    return {
      time: date.toLocaleTimeString("es-MX", { hour: "2-digit", minute: "2-digit" }),
      temp: Math.round(baseTemp + tempVariation),
      icon: iconKey,
    };
  });
};

const buildDailyForecast = (forecast, currentWeather) => {
  if (forecast?.forecast?.length) {
    return forecast.forecast.slice(0, 7).map((entry) => ({
      day: new Date(entry.date).toLocaleDateString("es-MX", { weekday: "long" }),
      icon: getWeatherIconKey(entry.day?.description || entry.day?.IconPhrase || ""),
      max: entry.temperature?.max ?? entry.day?.temperature ?? currentWeather?.temperature ?? 25,
      min: entry.temperature?.min ?? entry.night?.temperature ?? currentWeather?.temperature ?? 18,
      description: entry.day?.description || entry.day?.IconPhrase || "",
    }));
  }

  const baseTemp = typeof currentWeather?.temperature === "number" ? currentWeather.temperature : 24;
  return Array.from({ length: 7 }, (_, index) => {
    const date = new Date(Date.now() + index * MS_PER_DAY);
    return {
      day: date.toLocaleDateString("es-MX", { weekday: "long" }),
      icon: index % 2 === 0 ? "cloud-sun" : "cloud",
      max: baseTemp + clamp(Math.sin(index) * 4, -3, 5),
      min: baseTemp - 5 + clamp(Math.cos(index) * 3, -4, 3),
      description: index % 2 === 0 ? "Parcialmente nublado" : "Mayormente nublado",
    };
  });
};

const buildFallbackCalendar = () => (
  Array.from({ length: 30 }, (_, index) => {
    const date = new Date(Date.now() + index * MS_PER_DAY);
    const rainProbability = clamp(Math.random() * 100, 0, 100);
    return {
      date: date.toISOString().split("T")[0],
      temp: Math.round(20 + Math.random() * 10),
      description: rainProbability > 50 ? "Probabilidad de lluvia" : "Sin lluvia significativa",
      icon: rainProbability > 50 ? "cloud-rain" : "sun",
      humidity: Math.round(40 + Math.random() * 40),
      wind: Math.round(5 + Math.random() * 20),
      uvIndex: clamp(Math.round(Math.random() * 8), 0, 10),
      rainProbability,
      confidence: rainProbability > 65 ? "alta" : rainProbability > 35 ? "media" : "baja",
    };
  })
);

const buildCalendarSummary = (cards) => {
  if (!cards.length) {
    return { total: 0, rainy: 0, probability: "--", confidence: "--" };
  }
  const rainy = cards.filter((card) => card.rainProbability >= 50).length;
  const probability = Math.round(
    cards.reduce((acc, card) => acc + card.rainProbability, 0) / cards.length
  );
  const confidenceScore = cards.reduce((acc, card) => {
    if (card.confidence === "alta") return acc + 3;
    if (card.confidence === "media") return acc + 2;
    return acc + 1;
  }, 0) / cards.length;
  const confidence = confidenceScore >= 2.5 ? "Alta" : confidenceScore >= 1.75 ? "Media" : "Baja";
  return {
    total: cards.length,
    rainy,
    probability: `${probability}%`,
    confidence,
  };
};

const getIndicesFallback = () => ([
  {
    name: "Confort Actividades Exteriores",
    category: "Actividades",
    value: 7.2,
    level: "Bueno",
    description: "Condiciones moderadas para actividades al aire libre",
    icon: "🏃",
    max: 10,
  },
  {
    name: "Calidad del Aire Estimada",
    category: "Salud",
    value: 6.8,
    level: "Buena",
    description: "Aire relativamente limpio",
    icon: "🌬️",
    max: 10,
  },
  {
    name: "Índice UV",
    category: "Salud",
    value: 5,
    level: "Moderado",
    description: "Se recomienda protección solar",
    icon: "☀️",
    max: 11,
    scale: "0 - 11",
  },
  {
    name: "Ejercicio al Aire Libre",
    category: "Deportes",
    value: 6.5,
    level: "Bueno",
    description: "Buenas condiciones para ejercitarse",
    icon: "🚴",
    max: 10,
  },
  {
    name: "Necesidad de Hidratación",
    category: "Salud",
    value: 4.2,
    level: "Moderada",
    description: "Mantente hidratado",
    icon: "💧",
    max: 10,
  },
  {
    name: "Sequedad de Piel",
    category: "Salud",
    value: 3.1,
    level: "Normal",
    description: "Niveles normales de humedad",
    icon: "🧴",
    max: 10,
  },
]);

const renderIndicesCards = (container, indices) => {
  if (!container) return;
  container.innerHTML = "";
  indices.forEach((index) => {
    const card = document.createElement("div");
    card.className = "bg-gray-800/50 backdrop-blur-sm rounded-2xl p-6 shadow-lg border border-gray-700/50 hover:border-blue-500/50 transition-all duration-200";
    card.innerHTML = `
      <div class="flex items-center justify-between mb-4">
        <div class="flex items-center space-x-3">
          <div class="text-3xl">${index.icon ?? "📊"}</div>
          <div>
            <h3 class="font-semibold text-white text-lg">${index.name}</h3>
            <p class="text-gray-400 text-sm">${index.category}</p>
          </div>
        </div>
        <span class="px-3 py-1 rounded-full text-sm font-medium bg-blue-500/20 text-blue-300">${index.level}</span>
      </div>
      <div class="mb-4">
        <div class="flex items-center justify-between mb-2">
          <span class="text-2xl font-bold text-white">${index.value}</span>
          <span class="text-gray-400 text-sm">${index.scale ?? "0 - 10"}</span>
        </div>
        <div class="w-full bg-gray-700 rounded-full h-2">
          <div class="bg-gradient-to-r from-blue-500 to-purple-600 h-2 rounded-full" style="width: ${Math.min(100, (index.value / (index.max ?? 10)) * 100)}%"></div>
        </div>
      </div>
      <p class="text-gray-300 text-sm">${index.description}</p>
    `;
    container.appendChild(card);
  });
};

const renderChatMessage = (container, { sender, message }) => {
  if (!container) return;
  const messageWrapper = document.createElement("div");
  messageWrapper.className = `flex items-start space-x-3 ${sender === "user" ? "justify-end" : ""}`;
  if (sender === "assistant") {
    messageWrapper.innerHTML = `
      <div class="w-8 h-8 bg-gradient-to-r from-blue-500 to-purple-500 rounded-full flex items-center justify-center flex-shrink-0">🤖</div>
      <div class="bg-gray-600/50 rounded-lg p-3 text-gray-200 flex-1">${message.replace(/\n/g, '<br>')}</div>
    `;
  } else {
    messageWrapper.innerHTML = `
      <div class="flex-1"></div>
      <div class="bg-blue-600/70 rounded-lg p-3 text-white max-w-xs">${message}</div>
      <div class="w-8 h-8 bg-gray-500 rounded-full flex items-center justify-center flex-shrink-0">👤</div>
    `;
  }
  container.appendChild(messageWrapper);
  container.scrollTop = container.scrollHeight;
};

const toggleTypingIndicator = (visible) => {
  const typingIndicator = document.getElementById("typing-indicator");
  if (!typingIndicator) return;
  if (visible) {
    typingIndicator.classList.remove("hidden");
  } else {
    typingIndicator.classList.add("hidden");
  }
};

export default function Home() {
  useEffect(() => {
    if (typeof window === "undefined") {
      return;
    }

    if (!GOOGLE_MAPS_API_KEY) {
      console.warn("NEXT_PUBLIC_GOOGLE_MAPS_API_KEY no está configurada; el mapa no podrá inicializarse.");
    }

    const state = {
      weather: null,
      customResults: [],
      calendarCards: [],
      calendarMap: new Map(),
      dataLoaded: false,
      chatHistory: [],
      indices: [],
      selectedLocation: { ...DEFAULT_LOCATION },
      selectedDate: null,
      threshold: 0.5,
      horizon: 1,
      useAccuWeather: true,
    };

    let map = null;
    let marker = null;
    let locationCalendar = null;
    let inlineDatePicker = null;
    let initialized = false;
    const cleanupFns = [];

    const setPredictionLoading = (visible, message = "Analizando clima para tu evento...") => {
      const statusDiv = document.getElementById("prediction-status");
      const statusText = document.getElementById("prediction-status-text");
      if (!statusDiv) return;
      if (visible) {
        statusDiv.classList.remove("hidden");
        if (statusText) statusText.textContent = message;
      } else {
        statusDiv.classList.add("hidden");
      }
    };

    const showPredictionError = (message) => {
      const errorDiv = document.getElementById("prediction-error");
      const errorText = document.getElementById("prediction-error-text");
      if (!errorDiv) return;
      errorDiv.classList.remove("hidden");
      if (errorText) errorText.textContent = message;
    };

    const hidePredictionError = () => {
      const errorDiv = document.getElementById("prediction-error");
      if (errorDiv) errorDiv.classList.add("hidden");
    };

    const updateMainWeatherUI = (data) => {
      const cityEl = document.getElementById("current-city");
      const timeEl = document.getElementById("current-time");
      const maxTempEl = document.getElementById("current-max-temp");
      const minTempEl = document.getElementById("current-min-temp");
      const tempEl = document.getElementById("current-temp");
      const descEl = document.getElementById("current-description");
      const iconMainEl = document.getElementById("current-weather-icon-main");
      const hourlyContainer = document.getElementById("hourly-forecast");
      const dailyContainer = document.getElementById("daily-forecast");
      const detailsContainer = document.getElementById("weather-details");

      if (!data || !data.current || !cityEl || !hourlyContainer || !dailyContainer || !detailsContainer) {
        return;
      }

      cityEl.textContent = data.current.city ?? DEFAULT_LOCATION.name;
      if (timeEl) {
        timeEl.textContent = data.current.time ?? data.current.dateLabel ?? new Date().toLocaleString("es-MX");
      }
      if (maxTempEl) {
        maxTempEl.textContent = formatTemperature(data.current.maxTemp);
      }
      if (minTempEl) {
        minTempEl.textContent = formatTemperature(data.current.minTemp);
      }
      if (tempEl) {
        tempEl.textContent = formatTemperature(data.current.temp, true);
      }
      if (descEl) {
        descEl.textContent = data.current.description ?? "Sin descripción";
      }
      if (iconMainEl) {
        const iconKey = data.current.icon ?? getWeatherIconKey(data.current.description);
        iconMainEl.innerHTML = WEATHER_ICONS[iconKey] ?? WEATHER_ICONS.sun;
      }

      hourlyContainer.innerHTML = "";
      data.hourly.forEach((hour) => {
        const hourElement = document.createElement("div");
        hourElement.className = "flex flex-col items-center space-y-2 flex-shrink-0";
        hourElement.innerHTML = `
          <p class="text-sm text-gray-400">${hour.time}</p>
          ${WEATHER_ICONS[hour.icon] ?? WEATHER_ICONS.cloud}
          <p class="font-semibold">${hour.temp}°</p>
        `;
        hourlyContainer.appendChild(hourElement);
      });

      dailyContainer.innerHTML = "";
      data.daily.forEach((day) => {
        const dayElement = document.createElement("div");
        dayElement.className = "flex items-center justify-between";
        const maxText = formatTemperature(day.max);
        const minText = formatTemperature(day.min);
        dayElement.innerHTML = `
          <p class="w-1/3 text-gray-300 capitalize">${day.day}</p>
          <div class="w-1/3 text-center">
            ${WEATHER_ICONS[day.icon] ?? WEATHER_ICONS.cloud}
          </div>
          <p class="w-1/3 text-right text-gray-400">
            <span class="font-semibold text-white">${maxText}${maxText !== "--" ? "°" : ""}</span> /
            ${minText}${minText !== "--" ? "°" : ""}
          </p>
        `;
        dailyContainer.appendChild(dayElement);
      });

      detailsContainer.innerHTML = "";
      Object.entries(data.details ?? {}).forEach(([key, value]) => {
        const detailElement = document.createElement("div");
        detailElement.className = "bg-gray-900/50 rounded-lg p-3 flex-shrink-0 w-40 text-center";
        detailElement.innerHTML = `
          <p class="text-sm text-gray-400">${DETAIL_LABELS[key] ?? capitalize(key)}</p>
          <p class="text-xl font-semibold">${value}</p>
        `;
        detailsContainer.appendChild(detailElement);
      });
    };

    const renderCustomResults = (results) => {
      const container = document.getElementById("custom-results");
      if (!container) return;
      container.innerHTML = "";
      if (!results.length) {
        container.innerHTML = '<p class="text-gray-400 col-span-full text-center">No hay resultados disponibles.</p>';
        return;
      }
      results.forEach((result) => {
        const card = document.createElement("div");
        card.className = "bg-gray-900/50 rounded-2xl p-5 relative flex flex-col justify-between border border-gray-700/50";
        card.innerHTML = `
          <div class="absolute top-4 left-4">
            ${(WEATHER_ICONS[result.icon] ?? WEATHER_ICONS.cloud).replace('text-3xl', 'text-xl')}
          </div>
          <div class="text-center pt-6">
            <p class="font-semibold text-gray-300 capitalize">${result.day_label ?? result.day ?? "Día"}</p>
          </div>
          <div class="text-center my-4">
            <p class="text-5xl font-bold">${formatTemperature(result.temperature ?? result.temp, true)}</p>
            <p class="text-sm text-gray-400">${result.description ?? "Sin descripción"}</p>
          </div>
          <div class="border-t border-gray-700 pt-3 mt-3 text-xs text-gray-400 grid grid-cols-2 gap-x-4 gap-y-2">
            <div class="flex justify-between">
              <span>Sensación:</span>
              <span class="font-semibold text-white">${result.feels_like ?? result.feelsLike ?? "--"}</span>
            </div>
            <div class="flex justify-between">
              <span>Humedad:</span>
              <span class="font-semibold text-white">${result.humidity ?? "--"}</span>
            </div>
            <div class="flex justify-between">
              <span>Viento:</span>
              <span class="font-semibold text-white">${result.wind ?? "--"}</span>
            </div>
            <div class="flex justify-between">
              <span>Índice UV:</span>
              <span class="font-semibold text-white">${result.uvIndex ?? result.uv_index ?? "--"}</span>
            </div>
          </div>
        `;
        container.appendChild(card);
      });
    };

    const renderDayDetails = (card) => {
      const detailsContainer = document.getElementById("day-details");
      const detailsContent = document.getElementById("day-details-content");
      if (!detailsContainer || !detailsContent) return;
      detailsContainer.classList.remove("hidden");
      detailsContent.innerHTML = `
        <div class="flex items-center justify-between mb-4">
          <div>
            <h4 class="text-xl font-semibold text-white">${new Date(card.date).toLocaleDateString("es-MX", { weekday: "long", day: "numeric", month: "long" })}</h4>
            <p class="text-sm text-gray-400 capitalize">Confianza ${card.confidence}</p>
          </div>
          <div class="text-4xl">
            ${WEATHER_ICONS[card.icon] ?? WEATHER_ICONS.cloud}
          </div>
        </div>
        <div class="grid grid-cols-2 gap-4">
          <div class="bg-gray-700/40 rounded-lg p-4">
            <p class="text-sm text-gray-400">Temperatura</p>
            <p class="text-3xl font-bold text-white">${formatTemperature(card.temp, true)}</p>
          </div>
          <div class="bg-gray-700/40 rounded-lg p-4">
            <p class="text-sm text-gray-400">Sensación térmica</p>
            <p class="text-3xl font-bold text-white">${card.feelsLike ?? card.feels_like ?? "--"}</p>
          </div>
          <div class="bg-gray-700/40 rounded-lg p-4">
            <p class="text-sm text-gray-400">Humedad</p>
            <p class="text-2xl font-bold text-white">${formatPercentage(card.humidity)}</p>
          </div>
          <div class="bg-gray-700/40 rounded-lg p-4">
            <p class="text-sm text-gray-400">Probabilidad de lluvia</p>
            <p class="text-2xl font-bold text-white">${formatPercentage(card.rainProbability)}</p>
          </div>
        </div>
        <div class="mt-4 bg-gray-700/30 rounded-lg p-4">
          <h5 class="text-lg font-semibold text-white mb-2">Recomendación</h5>
          <p class="text-sm text-gray-300">${
            card.rainProbability >= 70
              ? "Se recomienda mover el evento a interiores o contar con alternativas cubiertas."
              : card.rainProbability >= 40
              ? "Considera contar con paraguas o toldo."
              : "Condiciones favorables para realizar actividades al aire libre."
          }</p>
        </div>
      `;
    };

    const renderSummaryCards = (summary) => {
      const summaryContainer = document.getElementById("prediction-summary");
      const summaryGrid = document.getElementById("prediction-summary-grid");
      if (!summaryContainer || !summaryGrid) return;
      summaryGrid.innerHTML = `
        <div class="bg-gray-700/60 rounded-lg p-4 text-center">
          <div class="text-2xl font-bold text-blue-400">${summary.total}</div>
          <div class="text-sm text-gray-400">Días analizados</div>
        </div>
        <div class="bg-gray-700/60 rounded-lg p-4 text-center">
          <div class="text-2xl font-bold text-green-400">${summary.rainy}</div>
          <div class="text-sm text-gray-400">Días con lluvia</div>
        </div>
        <div class="bg-gray-700/60 rounded-lg p-4 text-center">
          <div class="text-2xl font-bold text-yellow-400">${summary.probability}</div>
          <div class="text-sm text-gray-400">Probabilidad agregada</div>
        </div>
        <div class="bg-gray-700/60 rounded-lg p-4 text-center">
          <div class="text-2xl font-bold text-purple-400">${summary.confidence}</div>
          <div class="text-sm text-gray-400">Confianza promedio</div>
        </div>
      `;
      summaryContainer.classList.remove("hidden");
    };

    const renderPredictionList = (cards) => {
      const resultsContainer = document.getElementById("prediction-results");
      const calendarSection = document.getElementById("prediction-calendar-section");
      if (!resultsContainer || !calendarSection) return;
      resultsContainer.innerHTML = "";
      if (!cards.length) {
        const empty = document.createElement("p");
        empty.className = "text-center text-gray-400 py-6";
        empty.textContent = "Genera una predicción para ver resultados";
        resultsContainer.appendChild(empty);
        return;
      }
      cards.forEach((card) => {
        const row = document.createElement("button");
        row.type = "button";
        row.className = "flex w-full items-center justify-between bg-gray-800/40 rounded-xl px-4 py-3 border border-gray-700/40 hover:border-blue-400/40 transition-all text-left";
        row.innerHTML = `
          <div>
            <p class="text-white font-semibold">${new Date(card.date).toLocaleDateString("es-MX", { weekday: "long", day: "numeric", month: "long" })}</p>
            <p class="text-sm text-gray-400">${card.description}</p>
          </div>
          <div class="flex items-center space-x-4">
            <span class="text-lg text-blue-300 font-semibold">${formatPercentage(card.rainProbability)}</span>
            <span class="text-sm text-gray-400 capitalize">Confianza ${card.confidence}</span>
            <span class="text-sm text-gray-400">Temp ${formatTemperature(card.temp, true)}</span>
          </div>
        `;
        row.addEventListener("click", () => renderDayDetails(card));
        resultsContainer.appendChild(row);
      });
      calendarSection.classList.remove("hidden");
    };

    const renderCalendar = (cards) => {
      const calendarContainer = document.getElementById("prediction-calendar-grid");
      const emptyState = document.getElementById("no-calendar-data");
      if (!calendarContainer || !emptyState) return;
      calendarContainer.innerHTML = "";
      if (!cards.length) {
        emptyState.classList.remove("hidden");
        return;
      }
      emptyState.classList.add("hidden");
      const months = cards.reduce((acc, card) => {
        const date = new Date(`${card.date}T00:00:00`);
        const key = `${date.getFullYear()}-${date.getMonth()}`;
        if (!acc.has(key)) {
          acc.set(key, []);
        }
        acc.get(key).push({ ...card, dateObj: date });
        return acc;
      }, new Map());
      Array.from(months.entries()).forEach(([key, days]) => {
        const [year, month] = key.split("-");
        const monthDate = new Date(Number(year), Number(month), 1);
        const monthName = monthDate.toLocaleDateString("es-MX", { month: "long", year: "numeric" });
        const monthCard = document.createElement("div");
        monthCard.className = "bg-gray-800/40 rounded-2xl p-4 shadow-lg border border-gray-700/40";
        const firstDay = new Date(Number(year), Number(month), 1);
        const startWeekday = firstDay.getDay();
        const daysInMonth = new Date(Number(year), Number(month) + 1, 0).getDate();
        const grid = document.createElement("div");
        grid.className = "grid grid-cols-7 gap-2 text-center";
        ["Dom", "Lun", "Mar", "Mié", "Jue", "Vie", "Sáb"].forEach((day) => {
          const label = document.createElement("div");
          label.className = "text-gray-400 font-medium py-2";
          label.textContent = day;
          grid.appendChild(label);
        });
        Array.from({ length: startWeekday }).forEach(() => {
          const emptyDay = document.createElement("div");
          emptyDay.className = "py-4";
          grid.appendChild(emptyDay);
        });
        Array.from({ length: daysInMonth }, (_, index) => index + 1).forEach((day) => {
          const date = new Date(Number(year), Number(month), day);
          const isoDate = date.toISOString().split("T")[0];
          const card = days.find((entry) => entry.date === isoDate);
          const button = document.createElement("button");
          button.type = "button";
          button.dataset.date = isoDate;
          button.className = "rounded-xl border border-transparent bg-gray-700/40 text-white py-3 px-2 transition-all duration-200 hover:scale-[1.03] focus:outline-none focus:ring-2 focus:ring-blue-500 flex flex-col";
          button.innerHTML = `
            <span class="text-sm font-semibold">${day}</span>
            <span class="text-xs text-gray-400">${card ? formatPercentage(card.rainProbability) : "--"}</span>
          `;
          if (card) {
            if (card.rainProbability >= 70) {
              button.classList.add("bg-blue-600/60", "border-blue-400/40");
            } else if (card.rainProbability >= 40) {
              button.classList.add("bg-yellow-500/40", "border-yellow-300/40");
            } else {
              button.classList.add("bg-green-500/30", "border-green-300/40");
            }
          }
          button.addEventListener("click", () => renderDayDetails(card ?? {
            date: isoDate,
            temp: "--",
            description: "Sin datos disponibles",
            icon: "cloud",
            feelsLike: "--",
            humidity: "--",
            wind: "--",
            uvIndex: "--",
            rainProbability: 0,
            confidence: "baja",
          }));
          cleanupFns.push(() => button.replaceWith(button.cloneNode(true)));
          grid.appendChild(button);
        });
        monthCard.innerHTML = `
          <div class="flex items-center justify-between mb-3">
            <h4 class="text-lg font-semibold text-white capitalize">${monthName}</h4>
            <span class="text-sm text-gray-400">${days.length} predicciones</span>
          </div>
        `;
        monthCard.appendChild(grid);
        calendarContainer.appendChild(monthCard);
      });
    };

    const applyStateToUI = () => {
      if (!initialized) return;
      if (state.weather) {
        updateMainWeatherUI(state.weather);
      }
      if (state.customResults.length || state.dataLoaded) {
        renderCustomResults(state.customResults);
      }
      if (state.calendarCards.length) {
        renderCalendar(state.calendarCards);
        renderSummaryCards(buildCalendarSummary(state.calendarCards));
        renderPredictionList(state.calendarCards.slice(0, 10));
      }
    };

    const loadIndices = async () => {
      try {
        const loading = document.getElementById("indices-loading");
        if (loading) loading.classList.remove("hidden");
        const response = await fetch(`/api/weather-indices?location=${state.selectedLocation.key}`);
        if (!response.ok) {
          throw new Error(`HTTP ${response.status}`);
        }
        const payload = await response.json();
        const indices = (payload?.indices || []).map((index) => ({
          ...index,
          icon: index.name.includes("Confort") ? "🏃" : index.name.includes("Ejercicio") ? "⚽" : index.name.includes("Hidratación") ? "💧" : index.name.includes("Sequedad") ? "🧴" : "📊",
          max: 10,
          scale: "0 - 10",
        }));
        state.indices = indices;
        ["indices-grid", "indices-grid-detailed"].forEach((id) => {
          const container = document.getElementById(id);
          if (container) {
            renderIndicesCards(container, state.indices);
          }
        });
      } catch (error) {
        console.error("Error cargando índices", error);
        state.indices = getIndicesFallback();
        ["indices-grid", "indices-grid-detailed"].forEach((id) => {
          const container = document.getElementById(id);
          if (container) {
            renderIndicesCards(container, state.indices);
          }
        });
      } finally {
        ["indices-loading", "indices-loading-detailed"].forEach((id) => {
          const loader = document.getElementById(id);
          if (loader) {
            loader.classList.add("hidden");
          }
        });
      }
    };

    const loadWeatherData = async (retry = 0) => {
      try {
        const loadingIndicator = document.getElementById("loading-indicator");
        const errorMessage = document.getElementById("error-message");
        if (loadingIndicator) loadingIndicator.classList.remove("hidden");
        if (errorMessage) errorMessage.classList.add("hidden");

        const [currentResp, forecastResp, rainResp] = await Promise.all([
          fetch(`/api/current?location=${state.selectedLocation.key}`),
          fetch(`/api/forecast?location=${state.selectedLocation.key}&days=7`),
          fetch(`/api/weather?accu=true&horizon=1&location=${state.selectedLocation.key}`),
        ]);

        const currentWeather = currentResp.ok ? await currentResp.json() : null;
        const forecast = forecastResp.ok ? await forecastResp.json() : null;
        const rainForecast = rainResp.ok ? await rainResp.json() : null;

        const ensureNumber = (value, fallback) =>
          typeof value === "number" && !Number.isNaN(value) ? value : fallback;

        const selectedCityName = state.selectedLocation?.name ?? DEFAULT_LOCATION.name;
        const observedAt = currentWeather?.timestamp ? new Date(currentWeather.timestamp) : new Date();
        const observedDateIso = observedAt.toISOString().split("T")[0];

        const forecastList = Array.isArray(forecast?.forecast) ? forecast.forecast : [];
        const todayForecast = forecastList.find((entry) => {
          if (!entry?.date) return false;
          if (typeof entry.date === "string") {
            return entry.date.slice(0, 10) === observedDateIso;
          }
          try {
            return new Date(entry.date).toISOString().split("T")[0] === observedDateIso;
          } catch (error) {
            console.warn("No se pudo interpretar la fecha del pronóstico", entry.date, error);
            return false;
          }
        }) ?? forecastList[0] ?? null;

        const baseTemp = ensureNumber(currentWeather?.temperature, 24);
        const maxTempValue = ensureNumber(todayForecast?.temperature?.max, baseTemp + 3);
        const minTempValue = ensureNumber(todayForecast?.temperature?.min, baseTemp - 5);
        const resolvedDescription =
          currentWeather?.description ??
          todayForecast?.day?.description ??
          todayForecast?.day?.IconPhrase ??
          "Sin descripción";

        const resolvedFeels = ensureNumber(currentWeather?.feelsLike, baseTemp);
        const humidityValue = ensureNumber(currentWeather?.humidity, 60);
        const windSpeedValue = ensureNumber(currentWeather?.wind?.speed, 10);
        const windDirectionValue = currentWeather?.wind?.direction ?? "N";
        const uvIndexValue = ensureNumber(currentWeather?.uvIndex, todayForecast?.day?.uvIndex ?? 5);
        const pressureValue = ensureNumber(currentWeather?.pressure, 1013);
        const visibilityValue = ensureNumber(currentWeather?.visibility, 10);

        const formattedWeather = currentWeather
          ? {
              current: {
                city: selectedCityName,
                time: observedAt.toLocaleString("es-MX", {
                  weekday: "long",
                  day: "numeric",
                  month: "long",
                  hour: "2-digit",
                  minute: "2-digit",
                }),
                dateLabel: observedDateIso,
                temp: Math.round(baseTemp),
                maxTemp: Math.round(maxTempValue),
                minTemp: Math.round(minTempValue),
                description: resolvedDescription,
                icon: getWeatherIconKey(resolvedDescription),
              },
              hourly: buildHourlyForecast(currentWeather),
              daily: buildDailyForecast(forecast, currentWeather),
              details: {
                feelsLike: `${Math.round(resolvedFeels)}°`,
                humidity: `${Math.round(humidityValue)}%`,
                wind: `${Math.round(windSpeedValue)} km/h ${windDirectionValue}`,
                uvIndex: typeof uvIndexValue === "number" ? Number(uvIndexValue.toFixed(1)) : uvIndexValue,
                airQuality: "Moderado",
                pressure: `${pressureValue.toFixed(1)} hPa`,
                visibility: `${visibilityValue.toFixed(1)} km`,
              },
            }
          : buildFallbackWeather();

        let calendarCards = [];
        if (rainForecast?.rain_forecast?.length) {
          calendarCards = rainForecast.rain_forecast.map((day, index) => ({
            date: day.date ?? new Date(Date.now() + index * MS_PER_DAY).toISOString().split("T")[0],
            temp: Math.round(day.temperature ?? 25),
            description: day.rain_probability >= (state.threshold ?? 0.5) ? "Probabilidad de lluvia" : "Sin lluvia esperada",
            icon: day.rain_probability >= (state.threshold ?? 0.5) ? "cloud-rain" : "sun",
            humidity: Math.round((day.humidity ?? 0) * 100) || Math.round(60 + Math.random() * 20),
            wind: Math.round(day.wind_speed ?? 10),
            uvIndex: clamp(Math.round(day.uv_index ?? 5), 0, 11),
            rainProbability: Math.round((day.rain_probability ?? 0) * 100),
            confidence: day.confidence ?? "media",
            feelsLike: day.feels_like ?? `${Math.round(day.temperature ?? 25)}°`,
          }));
        } else {
          calendarCards = buildFallbackCalendar();
        }

        if (forecast?.forecast?.length) {
          state.customResults = forecast.forecast.slice(0, 4).map((day) => ({
            day: new Date(day.date).toLocaleDateString("es-MX", { weekday: "long" }),
            day_label: new Date(day.date).toLocaleDateString("es-MX", { weekday: "long", day: "numeric" }),
            temperature: day.temperature?.max ?? day.temperature?.min ?? 25,
            description: day.day?.description ?? day.day?.IconPhrase ?? "Sin información",
            icon: getWeatherIconKey(day.day?.description ?? ""),
            humidity: `${day.day?.rainProbability ?? 0}%`,
            wind: `${day.day?.wind ?? "--"}`,
            uvIndex: day.day?.uv_index ?? 5,
            feels_like: `${day.day?.feelsLike ?? day.temperature?.max ?? 25}°`,
          }));
        }

        state.weather = formattedWeather;
        state.calendarCards = calendarCards;
        state.calendarMap = new Map(calendarCards.map((card) => [card.date, card]));
        state.dataLoaded = true;

        if (loadingIndicator) loadingIndicator.classList.add("hidden");
        applyStateToUI();
      } catch (error) {
        console.error("Error cargando datos meteorológicos", error);
        if (retry < 3) {
          setTimeout(() => loadWeatherData(retry + 1), 2000);
          return;
        }
        state.weather = buildFallbackWeather();
        state.calendarCards = buildFallbackCalendar();
        state.calendarMap = new Map(state.calendarCards.map((card) => [card.date, card]));
        state.customResults = [];
        state.dataLoaded = true;
        const loadingIndicator = document.getElementById("loading-indicator");
        const errorMessage = document.getElementById("error-message");
        if (loadingIndicator) loadingIndicator.classList.add("hidden");
        if (errorMessage) errorMessage.classList.remove("hidden");
        applyStateToUI();
      }
    };

    const generateCustomPrediction = async () => {
      try {
        if (!state.selectedDate) {
          alert("Selecciona la fecha de tu evento primero.");
          return;
        }
        const today = new Date();
        today.setHours(0, 0, 0, 0);
        const eventDate = new Date(state.selectedDate);
        eventDate.setHours(0, 0, 0, 0);
        const daysUntilEvent = Math.ceil((eventDate.getTime() - today.getTime()) / MS_PER_DAY);
        if (daysUntilEvent < 1) {
          alert("La fecha del evento debe ser futura.");
          return;
        }
        hidePredictionError();
        setPredictionLoading(true, `🎯 Analizando clima para tu evento en ${daysUntilEvent} día${daysUntilEvent === 1 ? "" : "s"}...`);
        const params = new URLSearchParams({
          location: state.selectedLocation.key,
          horizon: String(state.horizon ?? 1),
          threshold: String(state.threshold ?? 0.5),
          accu: String(state.useAccuWeather),
          target_date: state.selectedDate,
        });
        const response = await fetch(`/api/weather?${params.toString()}`);
        if (!response.ok) {
          throw new Error(`HTTP ${response.status}`);
        }
        const payload = await response.json();
        const cards = (payload?.rain_forecast ?? []).map((day) => ({
          date: day.date ?? state.selectedDate,
          temp: Math.round(day.temperature ?? 25),
          description: day.rain_probability >= (state.threshold ?? 0.5) ? "Probabilidad de lluvia" : "Sin lluvia esperada",
          icon: day.rain_probability >= (state.threshold ?? 0.5) ? "cloud-rain" : "sun",
          humidity: Math.round((day.humidity ?? 0) * 100) || Math.round(60 + Math.random() * 20),
          wind: Math.round(day.wind_speed ?? 10),
          uvIndex: clamp(Math.round(day.uv_index ?? 5), 0, 11),
          rainProbability: Math.round((day.rain_probability ?? 0) * 100),
          confidence: day.confidence ?? "media",
          feelsLike: `${Math.round(day.temperature ?? 25)}°`,
        }));
        if (!cards.length) {
          throw new Error("Sin resultados disponibles");
        }
        state.calendarCards = cards;
        state.calendarMap = new Map(cards.map((card) => [card.date, card]));
        renderPredictionList(cards);
        renderSummaryCards(buildCalendarSummary(cards));
        renderCalendar(cards);
        renderDayDetails(cards[0]);
      } catch (error) {
        console.error("Error generando predicción personalizada", error);
        showPredictionError("No pudimos generar la predicción. Intenta de nuevo más tarde.");
      } finally {
        setPredictionLoading(false);
      }
    };

    const exportPredictionResults = () => {
      if (!state.calendarCards.length) {
        alert("No hay resultados para exportar.");
        return;
      }
      const csv = ["fecha,temp,prob_lluvia,confianza,descripcion"].concat(
        state.calendarCards.map((card) => `${card.date},${card.temp},${card.rainProbability},${card.confidence},${card.description}`)
      ).join("\n");
      const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `prediccion_${state.selectedLocation.key}_${state.selectedDate ?? new Date().toISOString().split("T")[0]}.csv`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
    };

    const selectLocation = (key, name) => {
      state.selectedLocation = { key, name };
      const locationInfo = document.getElementById("selected-location-info");
      const locationText = document.getElementById("selected-location-text");
      if (locationInfo) locationInfo.classList.remove("hidden");
      if (locationText) locationText.textContent = name;
      document.querySelectorAll(".location-preset").forEach((btn) => {
        if (btn.dataset.location === key) {
          btn.classList.add("bg-blue-600", "border-blue-400/30");
          btn.classList.remove("bg-gray-700");
        } else {
          btn.classList.remove("bg-blue-600", "border-blue-400/30");
          btn.classList.add("bg-gray-700");
        }
      });
    };

    const searchCustomLocation = () => {
      const locationInput = document.getElementById("location-search");
      const query = locationInput?.value?.trim();
      if (!query) {
        alert("Ingresa una ciudad o ubicación");
        return;
      }
      selectLocation(DEFAULT_LOCATION.key, query);
      if (locationInput) {
        locationInput.value = "";
      }
    };

    const setupCustomPrediction = () => {
      const generateBtn = document.getElementById("generate-prediction-btn");
      const exportBtn = document.getElementById("export-results-btn");
      const searchBtn = document.getElementById("search-location-btn");
      const locationInput = document.getElementById("location-search");
      const thresholdSelector = document.getElementById("threshold-selector");
      const horizonSelector = document.getElementById("horizon-selector");
      const useAccuCheckbox = document.getElementById("use-accuweather");
      const eventDateInput = document.getElementById("event-date");

      document.querySelectorAll(".location-preset").forEach((btn) => {
        btn.addEventListener("click", (event) => {
          const element = event.currentTarget;
          selectLocation(element.dataset.location, element.dataset.name);
        });
        cleanupFns.push(() => btn.replaceWith(btn.cloneNode(true)));
      });

      if (searchBtn) {
        searchBtn.addEventListener("click", searchCustomLocation);
        cleanupFns.push(() => searchBtn.replaceWith(searchBtn.cloneNode(true)));
      }

      if (locationInput) {
        const handler = (event) => {
          if (event.key === "Enter") {
            event.preventDefault();
            searchCustomLocation();
          }
        };
        locationInput.addEventListener("keypress", handler);
        cleanupFns.push(() => locationInput.removeEventListener("keypress", handler));
      }

      if (thresholdSelector) {
        thresholdSelector.addEventListener("change", (event) => {
          state.threshold = parseFloat(event.target.value);
        });
        cleanupFns.push(() => thresholdSelector.replaceWith(thresholdSelector.cloneNode(true)));
      }

      if (horizonSelector) {
        horizonSelector.addEventListener("change", (event) => {
          state.horizon = parseInt(event.target.value, 10);
        });
        cleanupFns.push(() => horizonSelector.replaceWith(horizonSelector.cloneNode(true)));
      }

      if (useAccuCheckbox) {
        useAccuCheckbox.addEventListener("change", (event) => {
          state.useAccuWeather = event.target.checked;
        });
        cleanupFns.push(() => useAccuCheckbox.replaceWith(useAccuCheckbox.cloneNode(true)));
      }

      if (eventDateInput) {
        eventDateInput.addEventListener("change", (event) => {
          state.selectedDate = event.target.value;
        });
        cleanupFns.push(() => eventDateInput.replaceWith(eventDateInput.cloneNode(true)));
        if (eventDateInput.value) {
          state.selectedDate = eventDateInput.value;
        }
      }

      if (generateBtn) {
        generateBtn.addEventListener("click", generateCustomPrediction);
        cleanupFns.push(() => generateBtn.replaceWith(generateBtn.cloneNode(true)));
      }

      if (exportBtn) {
        exportBtn.addEventListener("click", exportPredictionResults);
        cleanupFns.push(() => exportBtn.replaceWith(exportBtn.cloneNode(true)));
      }

      selectLocation(DEFAULT_LOCATION.key, DEFAULT_LOCATION.name);
      renderCalendar(state.calendarCards);
    };

    const setupNavigation = () => {
      const navInicio = document.getElementById("nav-inicio");
      const navPersonalizado = document.getElementById("nav-personalizado");
      const navPersonal = document.getElementById("nav-personal");
      const navIndices = document.getElementById("nav-indices");

      const pageInicio = document.getElementById("page-inicio");
      const pagePersonalizado = document.getElementById("page-personalizado");
      const pagePersonal = document.getElementById("page-personal");
      const pageIndices = document.getElementById("page-indices");

      const setActiveNav = (active) => {
        const navItems = [navInicio, navPersonalizado, navPersonal, navIndices];
        navItems.forEach((item) => {
          if (!item) return;
          if (item === active) {
            item.classList.add("text-blue-400", "border-blue-400");
            item.classList.remove("text-gray-400", "hover:text-white");
          } else {
            item.classList.remove("text-blue-400", "border-blue-400");
            item.classList.add("text-gray-400", "hover:text-white");
          }
        });
      };

      const showPage = (page) => {
        pageInicio?.classList.add("hidden");
        pagePersonalizado?.classList.add("hidden");
        pagePersonal?.classList.add("hidden");
        pageIndices?.classList.add("hidden");
        page?.classList.remove("hidden");
      };

      if (navInicio) {
        navInicio.addEventListener("click", (event) => {
          event.preventDefault();
          showPage(pageInicio);
          setActiveNav(navInicio);
        });
        cleanupFns.push(() => navInicio.replaceWith(navInicio.cloneNode(true)));
      }

      if (navPersonalizado) {
        navPersonalizado.addEventListener("click", (event) => {
          event.preventDefault();
          showPage(pagePersonalizado);
          setActiveNav(navPersonalizado);
        });
        cleanupFns.push(() => navPersonalizado.replaceWith(navPersonalizado.cloneNode(true)));
      }

      if (navPersonal) {
        navPersonal.addEventListener("click", (event) => {
          event.preventDefault();
          showPage(pagePersonal);
          setActiveNav(navPersonal);
          setTimeout(() => initializeGeminiChatbot(), 100);
        });
        cleanupFns.push(() => navPersonal.replaceWith(navPersonal.cloneNode(true)));
      }

      if (navIndices) {
        navIndices.addEventListener("click", (event) => {
          event.preventDefault();
          showPage(pageIndices);
          setActiveNav(navIndices);
          setTimeout(() => loadIndices(), 100);
        });
        cleanupFns.push(() => navIndices.replaceWith(navIndices.cloneNode(true)));
      }

      const goToPersonalizadoBtn = document.getElementById("go-to-personalizado");
      if (goToPersonalizadoBtn) {
        goToPersonalizadoBtn.addEventListener("click", () => {
          showPage(pagePersonalizado);
          setActiveNav(navPersonalizado);
        });
        cleanupFns.push(() => goToPersonalizadoBtn.replaceWith(goToPersonalizadoBtn.cloneNode(true)));
      }

      showPage(pageInicio);
      setActiveNav(navInicio);
    };

    const setupGoogleMaps = () => {
      const input = document.getElementById("address-search");
      const mapElement = document.getElementById("map");
      if (!input || !mapElement || typeof window.google === "undefined") {
        return;
      }
      const autocomplete = new window.google.maps.places.Autocomplete(input, {
        fields: ["formatted_address", "geometry", "name"],
        types: ["address"],
      });
      const listener = autocomplete.addListener("place_changed", () => {
        const place = autocomplete.getPlace();
        if (!place.geometry || !place.geometry.location) {
          alert("No pudimos obtener la ubicación exacta.");
          return;
        }
        const filtersContainer = document.getElementById("filters-container");
        const calendarView = document.getElementById("calendar-view-container");
        const calendarTitle = document.getElementById("calendar-location-title");
        const customResultsContainer = document.getElementById("custom-results-container");
        const mapContainer = document.getElementById("map-container");
        filtersContainer?.classList.add("hidden");
        calendarView?.classList.remove("hidden");
        customResultsContainer?.classList.add("hidden");
        mapContainer?.classList.remove("hidden");
        if (calendarTitle) {
          calendarTitle.textContent = place.formatted_address ?? place.name;
        }
        selectLocation(
          DEFAULT_LOCATION.key,
          place.formatted_address ?? place.name ?? "Ubicación personalizada"
        );
        if (!map) {
          map = new window.google.maps.Map(mapElement, {
            center: place.geometry.location,
            zoom: 12,
            disableDefaultUI: true,
            styles: [
              { featureType: "all", elementType: "geometry", stylers: [{ color: "#242f3e" }] },
              { featureType: "all", elementType: "labels.text.stroke", stylers: [{ color: "#242f3e" }] },
              { featureType: "all", elementType: "labels.text.fill", stylers: [{ color: "#746855" }] },
              { featureType: "poi", elementType: "labels.text.fill", stylers: [{ color: "#d59563" }] },
              { featureType: "road", elementType: "geometry", stylers: [{ color: "#38414e" }] },
              { featureType: "road", elementType: "labels.text.fill", stylers: [{ color: "#9ca5b3" }] },
              { featureType: "transit", elementType: "geometry", stylers: [{ color: "#2f3948" }] },
              { featureType: "water", elementType: "geometry", stylers: [{ color: "#17263c" }] },
              { featureType: "water", elementType: "labels.text.fill", stylers: [{ color: "#515c6d" }] },
            ],
          });
          marker = new window.google.maps.Marker({ map, position: place.geometry.location });
        } else {
          map.setCenter(place.geometry.location);
          marker?.setPosition(place.geometry.location);
        }
      });
      cleanupFns.push(() => {
        window.google.maps.event.removeListener(listener);
      });
    };

    const switchToFiltersView = () => {
      const calendarView = document.getElementById("calendar-view-container");
      const filtersContainer = document.getElementById("filters-container");
      const customResultsContainer = document.getElementById("custom-results-container");
      const mapContainer = document.getElementById("map-container");
      const singleDayContainer = document.getElementById("single-day-card-container");
      calendarView?.classList.add("hidden");
      filtersContainer?.classList.remove("hidden");
      customResultsContainer?.classList.remove("hidden");
      mapContainer?.classList.add("hidden");
      if (singleDayContainer) singleDayContainer.innerHTML = "";
    };

    const initializeCalendarPickers = () => {
      if (typeof window.flatpickr === "undefined") {
        return;
      }
      locationCalendar = window.flatpickr("#calendar-button", {
        dateFormat: "Y-m-d",
        locale: "es",
        monthSelectorType: "dropdown",
        yearSelectorType: "dropdown",
        onChange: (selectedDates, dateStr) => {
          if (!dateStr) return;
          state.selectedDate = dateStr;
          const card = state.calendarMap.get(dateStr);
          if (card) {
            renderDayDetails(card);
          }
        },
      });
      inlineDatePicker = window.flatpickr("#date-picker-button", {
        dateFormat: "Y-m-d",
        locale: "es",
        monthSelectorType: "dropdown",
        yearSelectorType: "dropdown",
        onChange: (selectedDates, dateStr) => {
          if (selectedDates[0]) {
            state.selectedDate = dateStr;
          }
        },
      });
      cleanupFns.push(() => locationCalendar?.destroy());
      cleanupFns.push(() => inlineDatePicker?.destroy());
    };

    const initializeGeminiChatbot = () => {
      const form = document.getElementById("personal-form");
      const chatInput = document.getElementById("chat-input");
      const chatMessages = document.getElementById("chat-messages");
      const sendButton = document.getElementById("send-message");
      if (!form || !chatInput || !chatMessages || !sendButton) return;

      const promptBuilder = () => {
        const name = form.querySelector("#user-name")?.value ?? "";
        const location = form.querySelector("#user-location")?.value ?? "monterrey";
        const timePreference = form.querySelector("input[name='time-preference']:checked")?.value ?? "flexible";
        const activities = Array.from(form.querySelectorAll(".activity-checkbox:checked"))
          .map((input) => input.value)
          .join(", ") || "actividades al aire libre";
        const sensitivities = Array.from(form.querySelectorAll(".weather-sensitivity:checked"))
          .map((input) => input.value)
          .join(", ") || "ninguna";
        return `Actúa como un asesor meteorológico personalizado.
        Usuario: ${name || "sin nombre"}.
        Ubicación: ${location}.
        Actividades favoritas: ${activities}.
        Sensibilidades climáticas: ${sensitivities}.
        Horario preferido: ${timePreference}.
        Ofrece recomendaciones en español, con tono amigable.`;
      };

      const sendChatMessage = async () => {
        const message = chatInput.value.trim();
        if (!message) return;
        renderChatMessage(chatMessages, { sender: "user", message });
        state.chatHistory.push({ sender: "user", message, timestamp: Date.now() });
        chatInput.value = "";
        toggleTypingIndicator(true);

        try {
          const prompt = `${promptBuilder()}\nUsuario pregunta: ${message}`;
          const response = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              prompt,
              history: state.chatHistory.map(({ sender, message: msg }) => ({ sender, message: msg })),
            }),
          });

          if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
          }

          const payload = await response.json();
          const text = typeof payload?.message === "string" && payload.message.trim()
            ? payload.message.trim()
            : "No pude generar una respuesta ahora.";

          renderChatMessage(chatMessages, { sender: "assistant", message: text });
          state.chatHistory.push({ sender: "assistant", message: text, timestamp: Date.now() });
        } catch (error) {
          console.error("Error con el chatbot", error);
          const fallback = "Aún no puedo responder. Revisa tu conexión o intenta más tarde.";
          renderChatMessage(chatMessages, {
            sender: "assistant",
            message: fallback,
          });
          state.chatHistory.push({ sender: "assistant", message: fallback, timestamp: Date.now() });
        } finally {
          toggleTypingIndicator(false);
        }
      };

      sendButton.addEventListener("click", () => sendChatMessage());
      cleanupFns.push(() => sendButton.replaceWith(sendButton.cloneNode(true)));

      chatInput.addEventListener("keypress", (event) => {
        if (event.key === "Enter" && !event.shiftKey) {
          event.preventDefault();
          sendChatMessage();
        }
      });
      cleanupFns.push(() => chatInput.replaceWith(chatInput.cloneNode(true)));

      state.chatHistory.length = 0;
      chatMessages.innerHTML = `
        <div class="flex items-start space-x-3">
          <div class="w-8 h-8 bg-gradient-to-r from-blue-500 to-purple-500 rounded-full flex items-center justify-center flex-shrink-0">🤖</div>
          <div class="bg-gray-600/50 rounded-lg p-3 text-gray-200">
            ¡Hola! Soy tu asistente personal de clima. Llena el formulario y cuéntame tus planes para recomendarte el mejor momento.
          </div>
        </div>
      `;
    };

    const initializeApp = () => {
      if (initialized) return;
      initialized = true;
      applyStateToUI();
      setupNavigation();
      setupCustomPrediction();
      initializeCalendarPickers();
      setupGoogleMaps();
      loadWeatherData();
      loadIndices();
      const backToFiltersBtn = document.getElementById("back-to-filters-btn");
      if (backToFiltersBtn) {
        backToFiltersBtn.addEventListener("click", switchToFiltersView);
        cleanupFns.push(() => backToFiltersBtn.replaceWith(backToFiltersBtn.cloneNode(true)));
      }
    };

    if (typeof window !== "undefined") {
      window.__orbitalInitApp = initializeApp;
    }

    const interval = window.setInterval(() => {
      if (initialized) {
        window.clearInterval(interval);
        return;
      }
      if (typeof window.flatpickr !== "undefined" && typeof window.google !== "undefined") {
        initializeApp();
      }
    }, 200);

    initializeApp();

    return () => {
      if (typeof window !== "undefined") {
        window.clearInterval(interval);
        if (window.__orbitalInitApp === initializeApp) {
          delete window.__orbitalInitApp;
        }
      }
      cleanupFns.forEach((fn) => {
        try {
          fn();
        } catch (error) {
          console.warn("Error limpiando listener", error);
        }
      });
    };
  }, []);

  return (
    <>
      <Script
        src="https://cdn.jsdelivr.net/npm/flatpickr"
        strategy="beforeInteractive"
        onLoad={() => {
          if (typeof window !== "undefined" && window.__orbitalInitApp) {
            window.__orbitalInitApp();
          }
        }}
      />
      <Script
        src="https://npmcdn.com/flatpickr/dist/l10n/es.js"
        strategy="beforeInteractive"
        onLoad={() => {
          if (typeof window !== "undefined" && window.__orbitalInitApp) {
            window.__orbitalInitApp();
          }
        }}
      />
      {GOOGLE_MAPS_API_KEY ? (
        <Script
          src={`https://maps.googleapis.com/maps/api/js?key=${GOOGLE_MAPS_API_KEY}&libraries=places`}
          strategy="afterInteractive"
          onLoad={() => {
            if (typeof window !== "undefined" && window.__orbitalInitApp) {
              window.__orbitalInitApp();
            }
          }}
        />
      ) : null}
      <div className="text-white">
        <video autoPlay loop muted playsInline id="video-bg">
          <source src="https://cdn.pixabay.com/video/2024/11/22/242794_large.mp4" type="video/mp4" />
          Tu navegador no soporta videos HTML5.
        </video>
        <div className="video-overlay" />

        <div className="container mx-auto max-w-7xl p-4 sm:p-6 md:p-8 relative z-10">
          <nav className="flex justify-between items-center mb-8 pb-4 border-b border-white/20">
            <div className="flex items-center space-x-6">
              <div className="flex items-center flex-shrink-0">
                <img src="/logo.png" alt="Logo ClimaWeb" className="h-[120px] w-[280px] object-contain" />
              </div>
              <div className="hidden sm:flex items-center space-x-6 text-sm font-medium text-gray-300">
                <a href="#" id="nav-inicio" className="cursor-pointer hover:text-white transition-colors">
                  Inicio
                </a>
                <a href="#" id="nav-personalizado" className="cursor-pointer hover:text-white transition-colors">
                  Personalizado
                </a>
                <a href="#" id="nav-personal" className="cursor-pointer hover:text-white transition-colors">
                  Asistente IA
                </a>
                <a href="#" id="nav-indices" className="cursor-pointer hover:text-white transition-colors">
                  Índices
                </a>
              </div>
            </div>
            <div className="hidden sm:flex items-center space-x-6 text-sm font-medium text-gray-300">
              <a href="#" className="hover:text-white transition-colors">
                Personal
              </a>
              <a href="#" className="hover:text-white transition-colors">
                Profesional
              </a>
              <a href="#" className="bg-blue-600 px-4 py-2 rounded-full text-white hover:bg-blue-700 transition-colors">
                Iniciar Sesión
              </a>
            </div>
            <div className="sm:hidden">
              <button className="text-white focus:outline-none" type="button">
                <i className="fas fa-bars text-2xl" />
              </button>
            </div>
          </nav>

          <div id="page-inicio">
            <header className="mb-8 flex flex-col md:flex-row md:items-center md:space-x-4 space-y-4 md:space-y-0">
              <button
                id="date-picker-button"
                className="flex-shrink-0 flex items-center space-x-2 bg-gray-800/70 text-white rounded-full py-3 px-6 focus:outline-none focus:ring-2 focus:ring-blue-500 hover:bg-gray-700/70 transition-colors"
                type="button"
              >
                <i className="fas fa-calendar-alt text-gray-400" />
                <span>Fecha</span>
              </button>
              <div className="relative flex-grow">
                <input
                  id="city-search-main"
                  type="text"
                  placeholder="Buscar una ciudad..."
                  className="w-full bg-gray-800/70 text-white placeholder-gray-400 rounded-full py-3 px-6 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
                <i className="fa fa-search absolute right-6 top-1/2 -translate-y-1/2 text-gray-400" />
              </div>
            </header>

            <main className="w-full">
              <div className="flex flex-col space-y-8" id="weather-content">
                <div id="loading-indicator" className="bg-blue-600/80 backdrop-blur-sm rounded-2xl p-4 shadow-lg text-center">
                  <div className="flex items-center justify-center space-x-3">
                    <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-white"></div>
                    <span className="text-white font-medium">Cargando datos AccuWeather...</span>
                  </div>
                </div>
                <div id="error-message" className="hidden bg-red-600/80 backdrop-blur-sm rounded-2xl p-4 shadow-lg text-center">
                  <div className="flex items-center justify-center space-x-3">
                    <i className="fas fa-exclamation-triangle text-white"></i>
                    <span className="text-white font-medium">No se pudo conectar con el servidor meteorológico. Mostramos datos de ejemplo.</span>
                  </div>
                </div>

                <div className="bg-gray-800/50 backdrop-blur-sm rounded-2xl p-8 shadow-lg">
                  <div className="text-center mb-6">
                    <div className="inline-flex items-center space-x-2 bg-blue-600/20 px-4 py-2 rounded-full">
                      <i className="fas fa-satellite text-blue-400"></i>
                      <span className="text-blue-400 font-medium">Datos en Tiempo Real - AccuWeather</span>
                    </div>
                  </div>
                  <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between mb-6 space-y-4 lg:space-y-0">
                    <div>
                      <h2 className="text-3xl sm:text-4xl font-bold text-white mb-2" id="current-city">
                        {DEFAULT_LOCATION.name}
                      </h2>
                      <p className="text-lg text-gray-300 mb-2" id="current-time">Conectando con AccuWeather...</p>
                      <div className="flex items-center space-x-2 text-sm text-blue-400">
                        <i className="fas fa-sync-alt animate-spin"></i>
                        <span>Actualización en tiempo real</span>
                      </div>
                    </div>
                    <div className="text-right text-sm text-gray-300">
                      <p>
                        Máx: <span id="current-max-temp" className="font-semibold text-red-400">--</span>° /
                        Mín: <span id="current-min-temp" className="font-semibold text-blue-400">--</span>°
                      </p>
                    </div>
                  </div>

                  <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between bg-gradient-to-r from-blue-600/20 to-purple-600/20 rounded-2xl p-6">
                    <div className="flex items-center space-x-8">
                      <div className="w-20 h-20 sm:w-24 sm:h-24 text-6xl" id="current-weather-icon-main">
                        <i className="fas fa-cloud text-gray-400"></i>
                      </div>
                      <div>
                        <p className="text-5xl sm:text-6xl font-bold text-white mb-2" id="current-temp">--°</p>
                        <p className="text-xl text-gray-300" id="current-description">Cargando descripción...</p>
                        <p className="text-sm text-blue-400">
                          Sensación: <span id="feels-like-temp" className="font-medium">--°</span>
                        </p>
                      </div>
                    </div>
                    <div className="hidden sm:block">
                      <div className="text-center bg-white/10 rounded-lg p-4">
                        <div className="text-2xl font-bold text-yellow-400" id="uv-index">--</div>
                        <div className="text-xs text-gray-400">Índice UV</div>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="bg-gray-800/50 backdrop-blur-sm rounded-2xl p-6 shadow-lg">
                  <h3 className="text-xl font-semibold mb-6 text-white flex items-center">
                    <i className="fas fa-info-circle text-blue-400 mr-3"></i>
                    Detalles AccuWeather
                  </h3>
                  <div className="grid grid-cols-2 md:grid-cols-5 gap-4" id="weather-details"></div>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
                  <div className="bg-gray-800/50 backdrop-blur-sm rounded-2xl p-6 shadow-lg">
                    <h3 className="text-xl font-semibold mb-6 text-white flex items-center">
                      <i className="fas fa-clock text-blue-400 mr-3"></i>
                      Pronóstico por Hora
                    </h3>
                    <div className="flex overflow-x-auto space-x-4 pb-2 no-scrollbar" id="hourly-forecast" />
                  </div>
                  <div className="bg-gray-800/50 backdrop-blur-sm rounded-2xl p-6 shadow-lg">
                    <h3 className="text-xl font-semibold mb-6 text-white flex items-center">
                      <i className="fas fa-calendar-day text-blue-400 mr-3"></i>
                      Pronóstico de 7 Días
                    </h3>
                    <div className="space-y-3" id="daily-forecast" />
                  </div>
                </div>

                <div className="bg-gray-800/50 backdrop-blur-sm rounded-2xl p-6 shadow-lg">
                  <h3 className="text-xl font-semibold mb-4 text-white flex items-center">
                    <i className="fas fa-tachometer-alt text-blue-400 mr-3"></i>
                    Índices Meteorológicos
                  </h3>
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4" id="indices-grid">
                    <div className="col-span-full text-center" id="indices-loading">
                      <div className="flex items-center justify-center space-x-2">
                        <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-white"></div>
                        <span className="text-white font-medium">Cargando índices...</span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </main>
          </div>

          <div id="page-personalizado" className="hidden">
            <div className="grid grid-cols-1 xl:grid-cols-4 gap-8">
              <aside className="xl:col-span-1 space-y-6">
                <div className="bg-gray-800/50 backdrop-blur-sm rounded-2xl p-6 shadow-lg space-y-6">
                  <div className="relative">
                    <input
                      id="address-search"
                      type="text"
                      placeholder="Buscar dirección..."
                      className="w-full bg-gray-700/80 text-white placeholder-gray-400 rounded-full py-3 px-6 focus:outline-none focus:ring-2 focus:ring-blue-500"
                    />
                    <i className="fa fa-map-marker-alt absolute right-6 top-1/2 -translate-y-1/2 text-gray-400" />
                  </div>

                  <div className="space-y-4">
                    <h3 className="text-sm font-semibold text-gray-300 uppercase tracking-wider">
                      Ubicaciones rápidas
                    </h3>
                    <div className="grid grid-cols-2 gap-2">
                      <button
                        className="location-preset bg-gray-700 text-white text-sm font-medium py-2 px-3 rounded-xl border border-transparent hover:border-blue-400 transition"
                        data-location="2425606"
                        data-name="Monterrey, NL"
                        type="button"
                      >
                        Monterrey
                      </button>
                      <button
                        className="location-preset bg-gray-700 text-white text-sm font-medium py-2 px-3 rounded-xl border border-transparent hover:border-blue-400 transition"
                        data-location="2425607"
                        data-name="Ciudad de México"
                        type="button"
                      >
                        CDMX
                      </button>
                    </div>
                  </div>

                  <div id="filters-container" className="space-y-6">
                    <h3 className="text-lg font-semibold text-white border-b border-gray-600 pb-3">
                      Filtros rápidos
                    </h3>
                    <div>
                      <h4 className="text-sm font-semibold text-gray-300 mb-3">
                        Tipo de clima
                      </h4>
                      <div className="flex flex-wrap gap-2">
                        <button className="filter-btn bg-gray-700 text-white text-xs font-medium py-2 px-3 rounded-full transition-colors" type="button">
                          Soleado
                        </button>
                        <button className="filter-btn bg-gray-700 text-white text-xs font-medium py-2 px-3 rounded-full transition-colors" type="button">
                          Nublado
                        </button>
                        <button className="filter-btn bg-gray-700 text-white text-xs font-medium py-2 px-3 rounded-full transition-colors" type="button">
                          Lluvioso
                        </button>
                      </div>
                    </div>
                    <div>
                      <h4 className="text-sm font-semibold text-gray-300 mb-3">
                        Temperatura
                      </h4>
                      <div className="flex flex-wrap gap-2">
                        <button className="filter-btn bg-gray-700 text-white text-xs font-medium py-2 px-3 rounded-full transition-colors" type="button">
                          &lt; 15°C
                        </button>
                        <button className="filter-btn bg-gray-700 text-white text-xs font-medium py-2 px-3 rounded-full transition-colors" type="button">
                          15 - 25°C
                        </button>
                        <button className="filter-btn bg-gray-700 text-white text-xs font-medium py-2 px-3 rounded-full transition-colors" type="button">
                          &gt; 25°C
                        </button>
                      </div>
                    </div>
                    <div>
                      <h4 className="text-sm font-semibold text-gray-300 mb-3">
                        Humedad
                      </h4>
                      <div className="flex flex-wrap gap-2">
                        <button className="filter-btn bg-gray-700 text-white text-xs font-medium py-2 px-3 rounded-full transition-colors" type="button">
                          Baja
                        </button>
                        <button className="filter-btn bg-gray-700 text-white text-xs font-medium py-2 px-3 rounded-full transition-colors" type="button">
                          Media
                        </button>
                        <button className="filter-btn bg-gray-700 text-white text-xs font-medium py-2 px-3 rounded-full transition-colors" type="button">
                          Alta
                        </button>
                      </div>
                    </div>
                  </div>

                  <div id="calendar-view-container" className="hidden space-y-4">
                    <button
                      id="back-to-filters-btn"
                      className="flex items-center text-sm text-blue-400 hover:text-blue-300 transition-colors"
                      type="button"
                    >
                      <i className="fas fa-arrow-left mr-2" />
                      Volver a filtros
                    </button>
                    <div>
                      <h4
                        id="calendar-location-title"
                        className="text-md font-semibold text-gray-300 mb-2 truncate"
                      />
                      <button
                        id="calendar-button"
                        className="w-full bg-blue-600 text-white py-2 px-4 rounded-lg hover:bg-blue-700 transition-colors flex items-center justify-center space-x-2"
                        type="button"
                      >
                        <i className="fas fa-calendar-day" />
                        <span>Seleccionar fecha</span>
                      </button>
                    </div>
                    <div id="single-day-card-container" />
                  </div>
                </div>

                <div id="map-container" className="hidden bg-gray-800/50 backdrop-blur-sm rounded-2xl p-0 shadow-lg overflow-hidden">
                  <div id="map" className="h-[480px] w-full" />
                </div>
              </aside>

              <main className="xl:col-span-3 space-y-6">
                <div id="selected-location-info" className="hidden bg-blue-600/20 border border-blue-500/30 text-blue-200 rounded-2xl px-5 py-4 flex items-center justify-between">
                  <div className="flex items-center space-x-3">
                    <i className="fas fa-map-marker-alt text-blue-300"></i>
                    <div>
                      <p className="text-xs uppercase tracking-[0.2em] text-blue-300">Ubicación seleccionada</p>
                      <p id="selected-location-text" className="font-semibold text-white">Monterrey, NL</p>
                    </div>
                  </div>
                  <button id="go-to-personalizado" className="hidden" type="button" />
                </div>

                <section className="bg-gray-800/50 backdrop-blur-sm rounded-2xl p-6 shadow-lg space-y-6">
                  <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
                    <div>
                      <h3 className="text-lg font-semibold text-white">Configura tu evento</h3>
                      <p className="text-sm text-gray-400">Selecciona fecha, umbral y horizonte para estimar riesgos de lluvia.</p>
                    </div>
                    <div className="flex items-center space-x-3">
                      <label htmlFor="use-accuweather" className="flex items-center space-x-2 text-sm text-gray-300">
                        <input id="use-accuweather" type="checkbox" defaultChecked className="rounded border-gray-600 bg-gray-700 text-blue-500 focus:ring-blue-500" />
                        <span>Usar datos AccuWeather</span>
                      </label>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
                    <div className="flex flex-col">
                      <label htmlFor="event-date" className="text-sm text-gray-300 mb-2">Fecha del evento</label>
                      <input
                        id="event-date"
                        type="date"
                        min={TODAY_ISO}
                        className="bg-gray-900/60 border border-gray-700 rounded-xl px-4 py-2 text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                      />
                    </div>
                    <div className="flex flex-col">
                      <label htmlFor="threshold-selector" className="text-sm text-gray-300 mb-2">Umbral lluvia (prob.)</label>
                      <select
                        id="threshold-selector"
                        className="bg-gray-900/60 border border-gray-700 rounded-xl px-4 py-2 text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                        defaultValue="0.5"
                      >
                        <option value="0.3">30%</option>
                        <option value="0.5">50%</option>
                        <option value="0.7">70%</option>
                        <option value="0.9">90%</option>
                      </select>
                    </div>
                    <div className="flex flex-col">
                      <label htmlFor="horizon-selector" className="text-sm text-gray-300 mb-2">Horizonte (días)</label>
                      <select
                        id="horizon-selector"
                        className="bg-gray-900/60 border border-gray-700 rounded-xl px-4 py-2 text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                        defaultValue="7"
                      >
                        <option value="1">1</option>
                        <option value="3">3</option>
                        <option value="7">7</option>
                        <option value="14">14</option>
                      </select>
                    </div>
                    <div className="flex flex-col">
                      <label htmlFor="location-search" className="text-sm text-gray-300 mb-2">Buscar ciudad</label>
                      <div className="flex">
                        <input
                          id="location-search"
                          type="text"
                          placeholder="Ej. San Pedro Garza"
                          className="flex-1 bg-gray-900/60 border border-gray-700 rounded-l-xl px-4 py-2 text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                        <button
                          id="search-location-btn"
                          type="button"
                          className="bg-blue-600 hover:bg-blue-700 text-white px-4 rounded-r-xl transition-colors"
                        >
                          Buscar
                        </button>
                      </div>
                    </div>
                  </div>

                  <div className="flex flex-wrap gap-3">
                    <button
                      id="generate-prediction-btn"
                      type="button"
                      className="inline-flex items-center space-x-2 bg-blue-600 hover:bg-blue-700 transition-colors text-white px-5 py-2.5 rounded-xl font-semibold"
                    >
                      <i className="fas fa-magic" />
                      <span>Generar predicción</span>
                    </button>
                    <button
                      id="export-results-btn"
                      type="button"
                      className="inline-flex items-center space-x-2 bg-gray-700 hover:bg-gray-600 transition-colors text-white px-5 py-2.5 rounded-xl"
                    >
                      <i className="fas fa-file-export" />
                      <span>Exportar CSV</span>
                    </button>
                  </div>

                  <div id="prediction-status" className="hidden bg-blue-500/10 border border-blue-400/30 text-blue-200 px-4 py-3 rounded-xl">
                    <span id="prediction-status-text">Analizando clima para tu evento...</span>
                  </div>

                  <div id="prediction-error" className="hidden bg-red-500/10 border border-red-400/30 text-red-200 px-4 py-3 rounded-xl">
                    <span id="prediction-error-text">No pudimos generar la predicción.</span>
                  </div>
                </section>

                <section id="custom-results-container" className="bg-gray-800/50 backdrop-blur-sm rounded-2xl p-6 shadow-lg">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="text-lg font-semibold text-white">Pronóstico a corto plazo</h3>
                    <span className="text-xs uppercase tracking-[0.2em] text-gray-400">AccuWeather · OpenMeteo</span>
                  </div>
                  <div id="custom-results" className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-6" />
                </section>

                <section id="prediction-summary" className="hidden bg-gray-800/50 backdrop-blur-sm rounded-2xl p-6 shadow-lg">
                  <h3 className="text-lg font-semibold text-white mb-4">Resumen rápido</h3>
                  <div id="prediction-summary-grid" className="grid grid-cols-2 md:grid-cols-4 gap-4" />
                </section>

                <section id="prediction-calendar-section" className="hidden bg-gray-800/50 backdrop-blur-sm rounded-2xl p-6 shadow-lg space-y-6">
                  <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
                    <div className="xl:col-span-1">
                      <h4 className="text-md font-semibold text-white mb-3">Lista de predicciones</h4>
                      <div id="prediction-results" className="space-y-3" />
                    </div>
                    <div id="day-details" className="xl:col-span-2 hidden bg-gray-900/40 border border-gray-700/50 rounded-2xl p-5">
                      <div id="day-details-content" />
                    </div>
                  </div>
                  <div>
                    <h4 className="text-md font-semibold text-white mb-3">Calendario de confianza</h4>
                    <div id="prediction-calendar-grid" className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6" />
                    <p id="no-calendar-data" className="text-center text-gray-400 py-8">Genera una predicción para visualizar el calendario.</p>
                  </div>
                </section>
              </main>
            </div>
          </div>

          <div id="page-personal" className="hidden">
            <div className="grid grid-cols-1 xl:grid-cols-5 gap-8">
              <form
                id="personal-form"
                onSubmit={(event) => event.preventDefault()}
                className="xl:col-span-2 bg-gray-800/50 backdrop-blur-sm rounded-2xl p-6 shadow-lg space-y-6"
              >
                <div>
                  <h3 className="text-lg font-semibold text-white mb-1">Tu perfil meteorológico</h3>
                  <p className="text-sm text-gray-400">Personaliza al asistente indicando tus datos y preferencias.</p>
                </div>

                <div className="space-y-4">
                  <div className="flex flex-col">
                    <label htmlFor="user-name" className="text-sm text-gray-300 mb-1">Nombre</label>
                    <input
                      id="user-name"
                      type="text"
                      placeholder="¿Cómo te llamas?"
                      className="bg-gray-900/60 border border-gray-700 rounded-xl px-4 py-2 text-white focus:outline-none focus:ring-2 focus:ring-purple-500"
                    />
                  </div>
                  <div className="flex flex-col">
                    <label htmlFor="user-location" className="text-sm text-gray-300 mb-1">Ciudad base</label>
                    <input
                      id="user-location"
                      type="text"
                      placeholder="Ej. Monterrey, NL"
                      className="bg-gray-900/60 border border-gray-700 rounded-xl px-4 py-2 text-white focus:outline-none focus:ring-2 focus:ring-purple-500"
                      defaultValue="Monterrey"
                    />
                  </div>
                </div>

                <div className="space-y-3">
                  <p className="text-sm font-semibold text-gray-300">¿Qué actividades disfrutas?</p>
                  <div className="grid grid-cols-2 gap-2">
                    <label className="flex items-center space-x-2 bg-gray-900/40 rounded-xl px-3 py-2 text-sm text-gray-200">
                      <input type="checkbox" value="senderismo" className="activity-checkbox rounded border-gray-600 bg-gray-700 text-purple-500 focus:ring-purple-500" />
                      <span>Senderismo</span>
                    </label>
                    <label className="flex items-center space-x-2 bg-gray-900/40 rounded-xl px-3 py-2 text-sm text-gray-200">
                      <input type="checkbox" value="correr" className="activity-checkbox rounded border-gray-600 bg-gray-700 text-purple-500 focus:ring-purple-500" />
                      <span>Correr</span>
                    </label>
                    <label className="flex items-center space-x-2 bg-gray-900/40 rounded-xl px-3 py-2 text-sm text-gray-200">
                      <input type="checkbox" value="picnic" className="activity-checkbox rounded border-gray-600 bg-gray-700 text-purple-500 focus:ring-purple-500" />
                      <span>Picnic</span>
                    </label>
                    <label className="flex items-center space-x-2 bg-gray-900/40 rounded-xl px-3 py-2 text-sm text-gray-200">
                      <input type="checkbox" value="fotografia" className="activity-checkbox rounded border-gray-600 bg-gray-700 text-purple-500 focus:ring-purple-500" />
                      <span>Fotografía</span>
                    </label>
                  </div>
                </div>

                <div className="space-y-3">
                  <p className="text-sm font-semibold text-gray-300">Sensibilidad al clima</p>
                  <div className="grid grid-cols-2 gap-2">
                    <label className="flex items-center space-x-2 bg-gray-900/40 rounded-xl px-3 py-2 text-sm text-gray-200">
                      <input type="checkbox" value="calor" className="weather-sensitivity rounded border-gray-600 bg-gray-700 text-purple-500 focus:ring-purple-500" />
                      <span>Calor intenso</span>
                    </label>
                    <label className="flex items-center space-x-2 bg-gray-900/40 rounded-xl px-3 py-2 text-sm text-gray-200">
                      <input type="checkbox" value="frio" className="weather-sensitivity rounded border-gray-600 bg-gray-700 text-purple-500 focus:ring-purple-500" />
                      <span>Frío extremo</span>
                    </label>
                    <label className="flex items-center space-x-2 bg-gray-900/40 rounded-xl px-3 py-2 text-sm text-gray-200">
                      <input type="checkbox" value="lluvia" className="weather-sensitivity rounded border-gray-600 bg-gray-700 text-purple-500 focus:ring-purple-500" />
                      <span>Lluvia</span>
                    </label>
                    <label className="flex items-center space-x-2 bg-gray-900/40 rounded-xl px-3 py-2 text-sm text-gray-200">
                      <input type="checkbox" value="viento" className="weather-sensitivity rounded border-gray-600 bg-gray-700 text-purple-500 focus:ring-purple-500" />
                      <span>Viento fuerte</span>
                    </label>
                  </div>
                </div>

                <div className="space-y-2">
                  <p className="text-sm font-semibold text-gray-300">Preferencia de horario</p>
                  <div className="flex flex-wrap gap-3 text-sm text-gray-200">
                    <label className="flex items-center space-x-2">
                      <input type="radio" name="time-preference" value="mañana" className="text-purple-500 focus:ring-purple-500" />
                      <span>Mañana</span>
                    </label>
                    <label className="flex items-center space-x-2">
                      <input type="radio" name="time-preference" value="tarde" className="text-purple-500 focus:ring-purple-500" />
                      <span>Tarde</span>
                    </label>
                    <label className="flex items-center space-x-2">
                      <input type="radio" name="time-preference" value="noche" className="text-purple-500 focus:ring-purple-500" />
                      <span>Noche</span>
                    </label>
                    <label className="flex items-center space-x-2">
                      <input type="radio" name="time-preference" value="flexible" defaultChecked className="text-purple-500 focus:ring-purple-500" />
                      <span>Flexible</span>
                    </label>
                  </div>
                </div>
              </form>

              <section className="xl:col-span-3 bg-gray-800/50 backdrop-blur-sm rounded-2xl p-6 shadow-lg flex flex-col">
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <h3 className="text-lg font-semibold text-white">Chat con el asistente</h3>
                    <p className="text-sm text-gray-400">Haz preguntas sobre tu evento, pronósticos y recomendaciones.</p>
                  </div>
                  <span className="text-xs uppercase tracking-[0.2em] text-purple-300">Gemini Pro</span>
                </div>

                <div id="chat-messages" className="flex-1 space-y-4 overflow-y-auto bg-gray-900/40 border border-gray-700/40 rounded-2xl p-4" />

                <div id="typing-indicator" className="hidden text-sm text-blue-300 mt-3">
                  <i className="fas fa-ellipsis-h animate-pulse mr-2"></i>
                  El asistente está escribiendo...
                </div>

                <div className="mt-4 flex flex-col md:flex-row md:items-end gap-3">
                  <textarea
                    id="chat-input"
                    rows={2}
                    placeholder="Describe tu plan o pregunta algo específico..."
                    className="flex-1 bg-gray-900/60 border border-gray-700 rounded-2xl px-4 py-3 text-white focus:outline-none focus:ring-2 focus:ring-purple-500"
                  />
                  <button
                    id="send-message"
                    type="button"
                    className="bg-purple-600 hover:bg-purple-700 transition-colors text-white px-6 py-3 rounded-2xl font-semibold flex items-center justify-center space-x-2"
                  >
                    <i className="fas fa-paper-plane" />
                    <span>Enviar</span>
                  </button>
                </div>
              </section>
            </div>
          </div>
        </div>
      </div>
    </>
  );
}
