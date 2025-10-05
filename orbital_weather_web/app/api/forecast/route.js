import { NextResponse } from "next/server";

const FLASK_BACKEND_URL = process.env.FLASK_BACKEND_URL || "http://localhost:5000";

export async function GET(request) {
  const searchParams = new URL(request.url).searchParams;
  const location = searchParams.get("location") ?? "2425606"; // Default: Monterrey, NL
  const days = searchParams.get("days") ?? "5";

  try {
    // Construir URL para el backend Flask
    const flaskUrl = new URL("/api/forecast", FLASK_BACKEND_URL);
    flaskUrl.searchParams.set("location", location);
    flaskUrl.searchParams.set("days", days);

    console.log(`Fetching forecast from Flask backend: ${flaskUrl.toString()}`);

    // Realizar petición al backend Flask
    const response = await fetch(flaskUrl.toString(), {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
      },
      // Timeout de 20 segundos
      signal: AbortSignal.timeout(20000),
    });

    if (!response.ok) {
      throw new Error(`Flask backend responded with status: ${response.status}`);
    }

    const data = await response.json();
    return NextResponse.json(data);

  } catch (error) {
    console.error("Forecast API error:", error.message);
    
    // Respuesta de fallback
    const fallbackData = {
      error: "Backend no disponible",
      message: "No se pudo obtener el pronóstico",
      detail: error.message,
      fallback: true,
      timestamp: new Date().toISOString()
    };

    return NextResponse.json(fallbackData, { status: 503 });
  }
}