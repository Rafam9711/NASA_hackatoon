import { NextResponse } from "next/server";

const FLASK_BACKEND_URL = process.env.FLASK_BACKEND_URL || "http://localhost:5000";

const FALLBACK_INDICES = [
  {
    name: "Confort Actividades Exteriores",
    category: "Actividades",
    value: 7.2,
    level: "Bueno",
    description: "Condiciones moderadas para actividades al aire libre",
    icon: "🏃",
  },
  {
    name: "Calidad del Aire Estimada",
    category: "Salud",
    value: 6.8,
    level: "Buena",
    description: "Aire relativamente limpio",
    icon: "🌬️",
  },
  {
    name: "Índice UV",
    category: "Salud",
    value: 5,
    level: "Moderado",
    description: "Protección solar recomendada",
    icon: "☀️",
  },
  {
    name: "Ejercicio al Aire Libre",
    category: "Deportes",
    value: 6.5,
    level: "Bueno",
    description: "Buenas condiciones para ejercitarse",
    icon: "🚴",
  },
  {
    name: "Necesidad de Hidratación",
    category: "Salud",
    value: 4.2,
    level: "Moderada",
    description: "Mantente hidratado durante el día",
    icon: "💧",
  },
  {
    name: "Sequedad de Piel",
    category: "Salud",
    value: 3.1,
    level: "Normal",
    description: "Niveles normales de humedad",
    icon: "🧴",
  },
];

export async function GET(request) {
  const searchParams = new URL(request.url).searchParams;
  const location = searchParams.get("location") ?? "2425606";

  try {
    const flaskUrl = new URL("/api/weather-indices", FLASK_BACKEND_URL);
    flaskUrl.searchParams.set("location", location);

    console.log(`Fetching weather indices from Flask backend: ${flaskUrl.toString()}`);

    const response = await fetch(flaskUrl.toString(), {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
      },
      signal: AbortSignal.timeout(15000),
    });

    if (response.ok) {
      const data = await response.json();
      return NextResponse.json(data);
    }

    throw new Error(`Flask backend responded with status: ${response.status}`);
  } catch (error) {
    console.error("Weather indices API error:", error.message ?? error);
    return NextResponse.json({
      status: "fallback",
      fallback: true,
      location,
      indices: FALLBACK_INDICES,
      timestamp: new Date().toISOString(),
    });
  }
}
