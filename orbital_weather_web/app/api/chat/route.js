import { NextResponse } from "next/server";
import { GoogleGenerativeAI } from "@google/generative-ai";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const DEFAULT_MODEL = process.env.GEMINI_MODEL || "gemini-1.5-flash";

const FALLBACK_REASONS = {
  missingKey: "missing-api-key",
  invalidPrompt: "invalid-prompt",
  emptyResponse: "empty-response",
  modelError: "model-error",
};

const TIME_SUGGESTIONS = {
  mañana: "aproveches las primeras horas del día, cuando la temperatura suele ser más fresca y estable",
  tarde: "planifiques actividades cerca del atardecer para evitar el calor fuerte y disfrutar de brisas suaves",
  noche: "busques espacios bien iluminados y verifica que no haya pronóstico de lluvia antes de salir",
  flexible: "consultes rápidamente el radar local y el índice UV para elegir el mejor momento del día",
};

const SENSITIVITY_TIPS = {
  calor: "hidrátate de forma constante y busca sombras ligeras si la sensación térmica sube",
  frio: "considera capas ligeras que puedas quitar y poner según cambie el viento",
  lluvia: "lleva una chamarra impermeable o planea un plan B bajo techo en caso de chubascos",
  viento: "prefiere zonas resguardadas y evita actividades con objetos ligeros que puedan salir volando",
};

const ACTIVITY_TIPS = {
  senderismo: "lleva calzado con buen agarre y revisa la humedad del terreno antes de salir",
  correr: "realiza un calentamiento breve y prioriza rutas con buena ventilación",
  picnic: "elige áreas con sombra natural y mantén tus alimentos en recipientes térmicos",
  fotografia: "la luz dorada del amanecer o atardecer te dará mejores tomas, especialmente si el cielo está despejado",
};

const sanitizeList = (value) =>
  value
    .split(",")
    .map((item) => item.replace(/[.\n]/g, "").trim())
    .filter(Boolean);

const parsePromptContext = (rawPrompt) => {
  if (typeof rawPrompt !== "string" || !rawPrompt.trim()) {
    return {
      name: "meteoronauta",
      location: "tu zona",
      activities: [],
      sensitivities: [],
      timePreference: "flexible",
      question: "",
    };
  }

  const nameMatch = rawPrompt.match(/Usuario:\s*([^\.\n]+)/i);
  const locationMatch = rawPrompt.match(/Ubicación:\s*([^\.\n]+)/i);
  const activitiesMatch = rawPrompt.match(/Actividades favoritas:\s*([^\.\n]+)/i);
  const sensitivitiesMatch = rawPrompt.match(/Sensibilidades climáticas:\s*([^\.\n]+)/i);
  const scheduleMatch = rawPrompt.match(/Horario preferido:\s*([^\.\n]+)/i);
  const questionMatch = rawPrompt.match(/Usuario pregunta:\s*([\s\S]+)/i);

  return {
    name: nameMatch?.[1]?.trim() || "meteoronauta",
    location: locationMatch?.[1]?.trim() || "tu zona",
    activities: activitiesMatch?.[1] ? sanitizeList(activitiesMatch[1]) : [],
    sensitivities: sensitivitiesMatch?.[1] ? sanitizeList(sensitivitiesMatch[1]) : [],
    timePreference: scheduleMatch?.[1]?.trim().toLowerCase() || "flexible",
    question: questionMatch?.[1]?.trim() || "",
  };
};

const buildFallbackMessage = (context, history, reason) => {
  const displayName = context.name && context.name.toLowerCase() !== "sin nombre"
    ? context.name
    : "meteoronauta";
  const locationText = context.location || "tu zona";
  const activities = context.activities.length ? context.activities : ["actividades al aire libre"];
  const sensitivities = context.sensitivities.length ? context.sensitivities : ["ninguna sensibilidad especial"];
  const scheduleTip = TIME_SUGGESTIONS[context.timePreference] || TIME_SUGGESTIONS.flexible;

  const sensitivityAdvice = context.sensitivities
    .map((item) => SENSITIVITY_TIPS[item] || null)
    .filter(Boolean)
    .join(" ") ||
    "Mantén tus cuidados habituales; las condiciones lucen manejables.";

  const activityAdvice = context.activities
    .map((item) => ACTIVITY_TIPS[item] || null)
    .filter(Boolean)
    .join(" ") ||
    "Lleva agua, bloqueador y consulta el pronóstico detallado antes de salir.";

  const lastUserMessage = Array.isArray(history)
    ? [...history].reverse().find((entry) => entry?.sender === "user")?.message ?? ""
    : "";

  const topicReference = lastUserMessage || context.question;
  const intro = reason === FALLBACK_REASONS.missingKey
    ? "Por ahora no puedo conectar con Gemini, pero te dejo una guía rápida basada en tus datos:"
    : "Tu consulta se atendió con un plan alterno mientras restablecemos Gemini:";

  const conclusion = topicReference
    ? `Si buscas más detalles sobre "${topicReference}", revisa el pronóstico detallado y ajusta tu plan según las actualizaciones del radar.`
    : "Revisa el pronóstico horario y los índices meteorológicos para afinar tus actividades.";

  return `Hola ${displayName}! ${intro} En ${locationText}, te sugiero que ${scheduleTip}. Para ${activities.join(", ")}, ${activityAdvice} ${sensitivityAdvice} ${conclusion}`.trim();
};

export async function POST(request) {
  let body;

  try {
    body = await request.json();
  } catch (error) {
    console.error("Gemini chat body parse error:", error);
    return NextResponse.json({
      message: "No pude interpretar tu mensaje. Intenta de nuevo.",
      fallback: true,
      reason: FALLBACK_REASONS.invalidPrompt,
    });
  }

  const prompt = typeof body?.prompt === "string" ? body.prompt.trim() : "";
  const history = Array.isArray(body?.history) ? body.history : [];

  if (!prompt) {
    return NextResponse.json({
      message: "Necesito un prompt válido para ayudarte.",
      fallback: true,
      reason: FALLBACK_REASONS.invalidPrompt,
    });
  }

  const context = parsePromptContext(prompt);
  const fallbackMessage = buildFallbackMessage(context, history, FALLBACK_REASONS.modelError);

  if (!process.env.GOOGLE_GEN_AI_API_KEY) {
    console.warn("GOOGLE_GEN_AI_API_KEY no está configurada. Devolviendo respuesta alternativa.");
    return NextResponse.json({
      message: buildFallbackMessage(context, history, FALLBACK_REASONS.missingKey),
      fallback: true,
      reason: FALLBACK_REASONS.missingKey,
    });
  }

  try {
    const genAI = new GoogleGenerativeAI(process.env.GOOGLE_GEN_AI_API_KEY);
    const model = genAI.getGenerativeModel({ model: DEFAULT_MODEL });

    const result = await model.generateContent(prompt);
    const text = result?.response?.text?.();
    const cleaned = typeof text === "string" ? text.trim() : "";

    if (!cleaned) {
      console.warn("Gemini devolvió una respuesta vacía. Usando fallback.");
      return NextResponse.json({
        message: buildFallbackMessage(context, history, FALLBACK_REASONS.emptyResponse),
        fallback: true,
        reason: FALLBACK_REASONS.emptyResponse,
      });
    }

    return NextResponse.json({
      message: cleaned,
      fallback: false,
      model: DEFAULT_MODEL,
    });
  } catch (error) {
    console.error("Gemini chat error:", error);
    return NextResponse.json({
      message: fallbackMessage,
      fallback: true,
      reason: FALLBACK_REASONS.modelError,
      error: error?.message || "unknown",
    });
  }
}
