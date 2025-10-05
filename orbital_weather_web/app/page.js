'use client';

import { useEffect } from "react";
import Script from "next/script";

export default function Home() {
  useEffect(() => {
    if (typeof window === "undefined") {
      return;
    }

    const state = {
      weather: null,
      customResults: [],
      calendarCards: [],
      calendarMap: new Map(),
      dataLoaded: false,
    };

    const toDetailData = (card) => ({
      temp: card?.temp ?? card?.max ?? "--",
      description: card?.description ?? "Sin datos disponibles",
      icon: card?.icon ?? "cloud",
      feelsLike: card?.feelsLike ?? "--",
      humidity: card?.humidity ?? "--",
      wind: card?.wind ?? "--",
      uvIndex: card?.uvIndex ?? "--",
    });

    const formatTempValue = (value, withSymbol = false) => {
      if (typeof value === "number" && !Number.isNaN(value)) {
        const rounded = Math.round(value);
        return withSymbol ? `${rounded}°` : `${rounded}`;
      }
      if (typeof value === "string" && value.trim() !== "") {
        return value;
      }
      return withSymbol ? "--" : "--";
    };

    const weatherIcons = {
      sun: '<i class="fas fa-sun text-yellow-400 text-3xl"></i>',
      moon: '<i class="fas fa-moon text-blue-200 text-3xl"></i>',
      "cloud-sun": '<i class="fas fa-cloud-sun text-gray-300 text-3xl"></i>',
      "cloud-moon": '<i class="fas fa-cloud-moon text-gray-400 text-3xl"></i>',
      cloud: '<i class="fas fa-cloud text-gray-400 text-3xl"></i>',
      "cloud-rain":
        '<i class="fas fa-cloud-showers-heavy text-blue-400 text-3xl"></i>',
      storm: '<i class="fas fa-bolt text-yellow-300 text-3xl"></i>',
      snow: '<i class="fas fa-snowflake text-white text-3xl"></i>',
    };

    const detailsLabels = {
      feelsLike: "Sensación",
      humidity: "Humedad",
      wind: "Viento",
      uvIndex: "Índice UV",
      airQuality: "Cal. Aire",
    };

    let map = null;
    let marker = null;
    let locationCalendar = null;
    let selectedLocationForCalendar = null;
    let initialized = false;
    const cleanupFns = [];

    const updateUI = (data) => {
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

      if (
        !cityEl ||
        !timeEl ||
        !maxTempEl ||
        !minTempEl ||
        !tempEl ||
        !descEl ||
        !iconMainEl ||
        !hourlyContainer ||
        !dailyContainer ||
        !detailsContainer
      ) {
        return;
      }

      cityEl.textContent = data.current.city;
      if (data.current.time) {
        timeEl.textContent = data.current.time;
      } else if (data.current.dateLabel) {
        timeEl.textContent = data.current.dateLabel;
      }
      maxTempEl.textContent = formatTempValue(data.current.maxTemp);
      minTempEl.textContent = formatTempValue(data.current.minTemp);
      tempEl.textContent = formatTempValue(data.current.temp, true);
      descEl.textContent = data.current.description;
      iconMainEl.innerHTML =
        weatherIcons[data.current.icon] || weatherIcons["cloud"];

      hourlyContainer.innerHTML = "";
      data.hourly.forEach((hour) => {
        const hourElement = document.createElement("div");
        hourElement.className =
          "flex flex-col items-center space-y-2 flex-shrink-0";
        hourElement.innerHTML = `
          <p class="text-sm text-gray-400">${hour.time}</p>
          ${weatherIcons[hour.icon] || weatherIcons["cloud"]}
          <p class="font-semibold">${hour.temp}°</p>
        `;
        hourlyContainer.appendChild(hourElement);
      });

      dailyContainer.innerHTML = "";
      data.daily.forEach((day) => {
        const dayElement = document.createElement("div");
        dayElement.className = "flex items-center justify-between";
        const maxText = formatTempValue(day.max);
        const minText = formatTempValue(day.min);
        dayElement.innerHTML = `
          <p class="w-1/3 text-gray-300">${day.day}</p>
          <div class="w-1/3 text-center">
            ${weatherIcons[day.icon] || weatherIcons["cloud"]}
          </div>
          <p class="w-1/3 text-right text-gray-400">
            <span class="font-semibold text-white">${maxText}${maxText !== "--" ? "°" : ""}</span> / ${minText}${minText !== "--" ? "°" : ""}
          </p>
        `;
        dailyContainer.appendChild(dayElement);
      });

      detailsContainer.innerHTML = "";
      Object.keys(data.details).forEach((key) => {
        const detailElement = document.createElement("div");
        detailElement.className =
          "bg-gray-900/50 rounded-lg p-3 flex-shrink-0 w-40 text-center";
        detailElement.innerHTML = `
          <p class="text-sm text-gray-400">${detailsLabels[key] || key}</p>
          <p class="text-xl font-semibold">${data.details[key]}</p>
        `;
        detailsContainer.appendChild(detailElement);
      });
    };

    const displayCustomResults = (results) => {
      const resultsContainer = document.getElementById("custom-results");
      if (!resultsContainer) {
        return;
      }
      resultsContainer.innerHTML = "";
      if (results.length === 0) {
        resultsContainer.innerHTML =
          '<p class="text-gray-400 col-span-full text-center">No se encontraron resultados.</p>';
        return;
      }

      results.forEach((result) => {
        const card = document.createElement("div");
        card.className =
          "bg-gray-900/50 rounded-lg p-4 relative flex flex-col justify-between";
        const tempText = formatTempValue(result.temp, true);
        card.innerHTML = `
          <div>
            <div class="absolute top-4 left-4">
              ${(weatherIcons[result.icon] || weatherIcons["cloud"]).replace(
                "text-3xl",
                "text-xl"
              )}
            </div>
            <div class="text-center pt-6">
              <p class="font-semibold text-gray-300">${result.day}</p>
            </div>
          </div>
          <div class="text-center my-4">
            <p class="text-5xl font-bold">${tempText}</p>
            <p class="text-sm text-gray-400">${result.description}</p>
          </div>
          <div class="border-t border-gray-700 pt-3 mt-3 text-xs text-gray-400 grid grid-cols-2 gap-x-4 gap-y-2">
            <div class="flex justify-between">
              <span>Sensación:</span>
              <span class="font-semibold text-white">${result.feelsLike}</span>
            </div>
            <div class="flex justify-between">
              <span>Humedad:</span>
              <span class="font-semibold text-white">${result.humidity}</span>
            </div>
            <div class="flex justify-between">
              <span>Viento:</span>
              <span class="font-semibold text-white">${result.wind}</span>
            </div>
            <div class="flex justify-between">
              <span>Índice UV:</span>
              <span class="font-semibold text-white">${result.uvIndex}</span>
            </div>
          </div>
        `;
        resultsContainer.appendChild(card);
      });
    };

    const applyStateToUI = () => {
      if (!initialized) {
        return;
      }
      if (state.weather) {
        updateUI(state.weather);
      }
      if (state.customResults.length > 0 || state.dataLoaded) {
        displayCustomResults(state.customResults);
      }
      updateCalendarBounds();
    };

    const updateCalendarBounds = () => {
      if (!locationCalendar || state.calendarCards.length === 0) {
        return;
      }
      const firstCard = state.calendarCards[0];
      const lastCard = state.calendarCards[state.calendarCards.length - 1];
      locationCalendar.set("minDate", firstCard.date);
      locationCalendar.set("maxDate", lastCard.date);
      const selectedDate = locationCalendar.selectedDates?.[0];
      const firstDate = new Date(`${firstCard.date}T00:00:00`);
      const lastDate = new Date(`${lastCard.date}T23:59:59`);
      if (!selectedDate || selectedDate < firstDate || selectedDate > lastDate) {
        locationCalendar.setDate(firstCard.date, true);
      }
    };

    const loadWeatherData = async () => {
      try {
        const response = await fetch("/api/weather?accu=true&horizon=730");
        if (!response.ok) {
          throw new Error(`HTTP ${response.status}`);
        }
        const payload = await response.json();
        state.weather = payload.weather ?? null;
        state.customResults = payload.customResults ?? [];
        state.calendarCards = payload.calendarCards ?? [];
        state.calendarMap = new Map(
          state.calendarCards.map((card) => [card.date, card])
        );
        state.dataLoaded = true;
        applyStateToUI();
        updateCalendarBounds();
      } catch (error) {
        console.error("Error cargando datos meteorologicos", error);
      }
    };

    loadWeatherData();

    const showSingleDayCard = (dateStr, data, displayLabel) => {
      const container = document.getElementById("single-day-card-container");
      if (!container) {
        return;
      }
      const formattedDate =
        displayLabel ||
        new Date(`${dateStr}T12:00:00Z`).toLocaleDateString("es-ES", {
          weekday: "long",
          day: "numeric",
          month: "long",
          year: "numeric",
        });
      const tempDisplay = formatTempValue(data.temp, true);
      container.innerHTML = `
        <div class="bg-gray-700/50 rounded-lg p-4 mt-4">
          <p class="font-semibold text-center text-gray-300 mb-4">${formattedDate}</p>
          <div class="flex items-center justify-between mb-4">
            <div>
              <p class="text-5xl font-bold">${tempDisplay}</p>
              <p class="text-sm text-gray-400">${data.description}</p>
            </div>
            <div class="text-4xl">
              ${weatherIcons[data.icon] || weatherIcons["cloud"]}
            </div>
          </div>
          <div class="border-t border-gray-600 pt-3 text-xs text-gray-400 grid grid-cols-2 gap-2">
            <span>Sensación: <span class="font-semibold text-white">${
              data.feelsLike
            }</span></span>
            <span>Humedad: <span class="font-semibold text-white">${
              data.humidity
            }</span></span>
            <span>Viento: <span class="font-semibold text-white">${
              data.wind
            }</span></span>
            <span>Índice UV: <span class="font-semibold text-white">${
              data.uvIndex
            }</span></span>
          </div>
        </div>
      `;
    };

    const switchToFiltersView = () => {
      const calendarView = document.getElementById("calendar-view-container");
      const filtersContainer = document.getElementById("filters-container");
      const addressSearch = document.getElementById("address-search");
      const singleDayContainer = document.getElementById(
        "single-day-card-container"
      );
      const mapContainer = document.getElementById("map-container");
      const customResultsContainer = document.getElementById(
        "custom-results-container"
      );

      calendarView?.classList.add("hidden");
      filtersContainer?.classList.remove("hidden");
      if (addressSearch) {
        addressSearch.value = "";
      }
      if (singleDayContainer) {
        singleDayContainer.innerHTML = "";
      }
      selectedLocationForCalendar = null;
      mapContainer?.classList.add("hidden");
      customResultsContainer?.classList.remove("hidden");
      updateCalendarBounds();
    };

    const setupNavigation = () => {
      const navInicio = document.getElementById("nav-inicio");
      const navPersonalizado = document.getElementById("nav-personalizado");
      const pageInicio = document.getElementById("page-inicio");
      const pagePersonalizado = document.getElementById("page-personalizado");

      const handleInicio = (event) => {
        event.preventDefault();
        pageInicio?.classList.remove("hidden");
        pagePersonalizado?.classList.add("hidden");
      };

      const handlePersonalizado = (event) => {
        event.preventDefault();
        pageInicio?.classList.add("hidden");
        pagePersonalizado?.classList.remove("hidden");
      };

      if (navInicio) {
        navInicio.addEventListener("click", handleInicio);
        cleanupFns.push(() => navInicio.removeEventListener("click", handleInicio));
      }

      if (navPersonalizado) {
        navPersonalizado.addEventListener("click", handlePersonalizado);
        cleanupFns.push(() =>
          navPersonalizado.removeEventListener("click", handlePersonalizado)
        );
      }
    };

    const initApp = () => {
      if (initialized) {
        return;
      }

      if (typeof window.google === "undefined" || typeof window.flatpickr === "undefined") {
        return;
      }

      initialized = true;

      applyStateToUI();

      const input = document.getElementById("address-search");
      if (!input) {
        return;
      }

      const autocomplete = new window.google.maps.places.Autocomplete(input, {
        fields: ["formatted_address", "geometry", "name"],
        types: ["address"],
      });

      const autocompleteListener = autocomplete.addListener(
        "place_changed",
        () => {
          const place = autocomplete.getPlace();
          if (!place.geometry || !place.geometry.location) {
            return;
          }

          selectedLocationForCalendar = { name: place.formatted_address };

          const filtersContainer = document.getElementById("filters-container");
          const calendarView = document.getElementById("calendar-view-container");
          const calendarTitle = document.getElementById(
            "calendar-location-title"
          );
          const customResultsContainer = document.getElementById(
            "custom-results-container"
          );
          const mapContainer = document.getElementById("map-container");

          filtersContainer?.classList.add("hidden");
          calendarView?.classList.remove("hidden");
          if (calendarTitle) {
            calendarTitle.textContent = selectedLocationForCalendar.name;
          }

          customResultsContainer?.classList.add("hidden");
          mapContainer?.classList.remove("hidden");

          const location = place.geometry.location;
          const mapElement = document.getElementById("map");
          if (!mapElement) {
            return;
          }

          if (!map) {
            map = new window.google.maps.Map(mapElement, {
              center: location,
              zoom: 15,
              disableDefaultUI: true,
              styles: [
                {
                  featureType: "all",
                  elementType: "geometry",
                  stylers: [{ color: "#242f3e" }],
                },
                {
                  featureType: "all",
                  elementType: "labels.text.stroke",
                  stylers: [{ color: "#242f3e" }],
                },
                {
                  featureType: "all",
                  elementType: "labels.text.fill",
                  stylers: [{ color: "#746855" }],
                },
                {
                  featureType: "poi",
                  elementType: "labels.text.fill",
                  stylers: [{ color: "#d59563" }],
                },
                {
                  featureType: "road",
                  elementType: "geometry",
                  stylers: [{ color: "#38414e" }],
                },
                {
                  featureType: "road",
                  elementType: "labels.text.fill",
                  stylers: [{ color: "#9ca5b3" }],
                },
                {
                  featureType: "transit",
                  elementType: "geometry",
                  stylers: [{ color: "#2f3948" }],
                },
                {
                  featureType: "water",
                  elementType: "geometry",
                  stylers: [{ color: "#17263c" }],
                },
                {
                  featureType: "water",
                  elementType: "labels.text.fill",
                  stylers: [{ color: "#515c6d" }],
                },
              ],
            });
            marker = new window.google.maps.Marker({
              position: location,
              map,
            });
          } else {
            map.setCenter(location);
            marker?.setPosition(location);
          }

          updateCalendarBounds();
        }
      );

      cleanupFns.push(() => {
        window.google.maps.event.removeListener(autocompleteListener);
      });

      locationCalendar = window.flatpickr("#calendar-button", {
        dateFormat: "Y-m-d",
        locale: "es",
        monthSelectorType: "dropdown",
        yearSelectorType: "dropdown",
        onChange: (selectedDates, dateStr) => {
          if (!dateStr) {
            return;
          }
          const card = state.calendarMap.get(dateStr);
          if (!card) {
            showSingleDayCard(dateStr, {
              temp: "--",
              description: "Sin datos disponibles",
              icon: "cloud",
              feelsLike: "--",
              humidity: "--",
              wind: "--",
              uvIndex: "--",
            });
            return;
          }
          showSingleDayCard(dateStr, toDetailData(card), card.day_label);
        },
      });
      updateCalendarBounds();

      const inlineDatePicker = window.flatpickr("#date-picker-button", {
        dateFormat: "Y-m-d",
        locale: "es",
        monthSelectorType: "dropdown",
        yearSelectorType: "dropdown",
      });

      cleanupFns.push(() => {
        locationCalendar?.destroy();
        inlineDatePicker?.destroy();
      });

      setupNavigation();

      const backToFiltersBtn = document.getElementById("back-to-filters-btn");
      if (backToFiltersBtn) {
        backToFiltersBtn.addEventListener("click", switchToFiltersView);
        cleanupFns.push(() =>
          backToFiltersBtn.removeEventListener("click", switchToFiltersView)
        );
      }
    };

    window.__orbitalInitApp = initApp;

    const interval = window.setInterval(() => {
      if (initialized) {
        window.clearInterval(interval);
        return;
      }
      if (typeof window.flatpickr !== "undefined" && typeof window.google !== "undefined") {
        initApp();
      }
    }, 200);

    initApp();

    return () => {
      cleanupFns.forEach((fn) => fn());
      window.__orbitalInitApp = undefined;
      window.clearInterval(interval);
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
      <Script
        src="https://maps.googleapis.com/maps/api/js?key=AIzaSyDWe7_l49x1JwrQs4KyaE3pNsbFOz9hbbE&libraries=places"
        strategy="afterInteractive"
        onLoad={() => {
          if (typeof window !== "undefined" && window.__orbitalInitApp) {
            window.__orbitalInitApp();
          }
        }}
      />

      <div className="text-white">
        <video
          autoPlay
          loop
          muted
          playsInline
          id="video-bg"
        >
          <source
            src="https://cdn.pixabay.com/video/2024/11/22/242794_large.mp4"
            type="video/mp4"
          />
          Tu navegador no soporta videos HTML5.
        </video>
        <div className="video-overlay" />

        <div className="container mx-auto max-w-7xl p-4 sm:p-6 md:p-8 relative z-10">
          <nav className="flex justify-between items-center mb-8 pb-4 border-b border-white/20">
            <div className="flex items-center space-x-6">
              <div className="flex items-center flex-shrink-0">
                <img
                  src="/logo.png"
                  alt="Logo ClimaWeb"
                  className="h-[120px] w-[280px] object-contain"
                />
              </div>
              <div className="hidden sm:flex items-center space-x-6 text-sm font-medium text-gray-300">
                <a
                  href="#"
                  id="nav-inicio"
                  className="cursor-pointer hover:text-white transition-colors"
                >
                  Inicio
                </a>
                <a
                  href="#"
                  id="nav-personalizado"
                  className="cursor-pointer hover:text-white transition-colors"
                >
                  Personalizado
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
              <a
                href="#"
                className="bg-blue-600 px-4 py-2 rounded-full text-white hover:bg-blue-700 transition-colors"
              >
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
            <header className="mb-8 flex items-center space-x-4">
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
              <div className="flex flex-col space-y-8">
                <div className="bg-gray-800/50 backdrop-blur-sm rounded-2xl p-6 shadow-lg">
                  <div className="flex justify-between items-start">
                    <div>
                      <h2
                        className="text-xl sm:text-2xl font-bold"
                        id="current-city"
                      />
                      <p className="text-gray-300" id="current-time" />
                    </div>
                    <div className="text-right">
                      <p className="text-gray-300">
                        Máx: <span id="current-max-temp" />° / Mín: <span id="current-min-temp" />°
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center justify-center text-center my-8">
                    <div
                      className="w-24 h-24 sm:w-32 sm:h-32"
                      id="current-weather-icon-main"
                    />
                    <div className="ml-6">
                      <p className="text-6xl sm:text-7xl font-bold" id="current-temp" />
                      <p className="text-lg sm:text-xl text-gray-300" id="current-description" />
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                  <div className="bg-gray-800/50 backdrop-blur-sm rounded-2xl p-6 shadow-lg">
                    <h3 className="text-lg font-semibold mb-4 text-gray-400">
                      PRONÓSTICO POR HORA
                    </h3>
                    <div
                      className="flex overflow-x-auto space-x-6 no-scrollbar"
                      id="hourly-forecast"
                    />
                  </div>
                  <div className="bg-gray-800/50 backdrop-blur-sm rounded-2xl p-6 shadow-lg">
                    <h3 className="text-lg font-semibold mb-4 text-gray-400">
                      PRONÓSTICO DE 7 DÍAS
                    </h3>
                    <div className="space-y-3" id="daily-forecast" />
                  </div>
                </div>

                <div className="bg-gray-800/50 backdrop-blur-sm rounded-2xl p-6 shadow-lg">
                  <h3 className="text-lg font-semibold mb-4 text-gray-400">
                    DETALLES DEL CLIMA
                  </h3>
                  <div
                    className="flex overflow-x-auto space-x-4 pb-2 no-scrollbar"
                    id="weather-details"
                  />
                </div>
              </div>
            </main>
          </div>

          <div id="page-personalizado" className="hidden">
            <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
              <aside className="lg:col-span-1">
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

                  <div id="filters-container" className="space-y-6">
                    <h3 className="text-lg font-semibold text-white border-b border-gray-600 pb-3">
                      Filtros
                    </h3>
                    <div>
                      <h4 className="text-md font-semibold text-gray-300 mb-3">
                        Tipo de Clima
                      </h4>
                      <div className="flex flex-wrap gap-2">
                        <button className="filter-btn bg-gray-700 text-white text-sm font-medium py-2 px-3 rounded-full transition-colors" type="button">
                          Soleado
                        </button>
                        <button className="filter-btn bg-gray-700 text-white text-sm font-medium py-2 px-3 rounded-full transition-colors" type="button">
                          Nublado
                        </button>
                        <button className="filter-btn bg-gray-700 text-white text-sm font-medium py-2 px-3 rounded-full transition-colors" type="button">
                          Lluvia
                        </button>
                      </div>
                    </div>
                    <div>
                      <h4 className="text-md font-semibold text-gray-300 mb-3">
                        Temperatura
                      </h4>
                      <div className="flex flex-wrap gap-2">
                        <button className="filter-btn bg-gray-700 text-white text-sm font-medium py-2 px-3 rounded-full transition-colors" type="button">
                          &lt; 15°C
                        </button>
                        <button className="filter-btn bg-gray-700 text-white text-sm font-medium py-2 px-3 rounded-full transition-colors" type="button">
                          15-25°C
                        </button>
                        <button className="filter-btn bg-gray-700 text-white text-sm font-medium py-2 px-3 rounded-full transition-colors" type="button">
                          &gt; 25°C
                        </button>
                      </div>
                    </div>
                    <div>
                      <h4 className="text-md font-semibold text-gray-300 mb-3">
                        Humedad
                      </h4>
                      <div className="flex flex-wrap gap-2">
                        <button className="filter-btn bg-gray-700 text-white text-sm font-medium py-2 px-3 rounded-full transition-colors" type="button">
                          Baja
                        </button>
                        <button className="filter-btn bg-gray-700 text-white text-sm font-medium py-2 px-3 rounded-full transition-colors" type="button">
                          Media
                        </button>
                        <button className="filter-btn bg-gray-700 text-white text-sm font-medium py-2 px-3 rounded-full transition-colors" type="button">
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
                      Volver a Filtros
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
                        <span>Seleccionar Fecha</span>
                      </button>
                    </div>
                    <div id="single-day-card-container" />
                  </div>
                </div>
              </aside>

              <main className="lg:col-span-3">
                <div className="bg-gray-800/50 backdrop-blur-sm rounded-2xl p-6 shadow-lg h-full">
                  <div id="custom-results-container">
                    <h3 className="text-lg font-semibold mb-4 text-white">
                      Resultados Personalizados
                    </h3>
                    <div
                      id="custom-results"
                      className="grid grid-cols-1 md:grid-cols-2 gap-6"
                    />
                  </div>
                  <div id="map-container" className="hidden h-full">
                    <div id="map" />
                  </div>
                </div>
              </main>
            </div>
          </div>
        </div>
      </div>
    </>
  );
}
