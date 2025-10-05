import { NextResponse } from "next/server";

const FLASK_BACKEND_URL = process.env.FLASK_BACKEND_URL || "http://localhost:5000";

export async function GET(request) {
  const searchParams = new URL(request.url).searchParams;
  const horizon = searchParams.get("horizon") ?? "1";  // Changed to 1 day default for Monterrey
  const useAccu = searchParams.get("accu") ?? "true";
  const location = searchParams.get("location") ?? "2425606"; // Default: Monterrey, NL
  const threshold = searchParams.get("threshold") ?? "0.5";

  try {
        // Construir URL para el backend Flask
        const flaskUrl = new URL("/api/rain-forecast", FLASK_BACKEND_URL);
        flaskUrl.searchParams.set("horizon", horizon);
        flaskUrl.searchParams.set("use_accu", useAccu);
        flaskUrl.searchParams.set("location", location);
        flaskUrl.searchParams.set("threshold", threshold);

        console.log(`Fetching from Flask backend: ${flaskUrl.toString()}`);

        // Realizar petición al backend Flask
        const response = await fetch(flaskUrl.toString(), {
          method: "GET",
          headers: {
            "Content-Type": "application/json",
          },
          // Timeout de 60 segundos para predicciones ML
          signal: AbortSignal.timeout(60000),
        });    if (!response.ok) {
      throw new Error(`Flask backend responded with status: ${response.status}`);
    }

    const data = await response.json();
    return NextResponse.json(data);

  } catch (error) {
    console.error("Weather API error:", error.message);
    
    // Si el backend Flask no está disponible, intentar respuesta de fallback
    const fallbackData = {
      error: "Backend no disponible",
      message: "No se pudo conectar con el servidor de pronósticos",
      detail: error.message,
      fallback: true,
      timestamp: new Date().toISOString()
    };

    return NextResponse.json(fallbackData, { status: 503 });
  }
}
