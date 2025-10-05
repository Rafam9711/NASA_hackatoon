import { NextResponse } from "next/server";
import { promisify } from "util";
import { execFile } from "child_process";
import path from "path";
import fs from "fs";

const execFileAsync = promisify(execFile);

export async function GET(request) {
  const searchParams = new URL(request.url).searchParams;
  const horizon = searchParams.get("horizon") ?? "730";
  const useAccu = searchParams.get("accu") ?? "true";
  const location = searchParams.get("location");
  const city = searchParams.get("city");
  const lat = searchParams.get("lat");
  const lon = searchParams.get("lon");

  const repoRoot = path.resolve(process.cwd(), "..");
  const scriptPath = path.resolve(repoRoot, "scripts", "get_forecast_json.py");

  const args = [scriptPath, "--horizon", horizon, "--use-accu", useAccu];
  if (location) {
    args.push("--location", location);
  }
  if (city) {
    args.push("--city", city);
  }
  if (lat) {
    args.push("--lat", lat);
  }
  if (lon) {
    args.push("--lon", lon);
  }

  const venvPython = path.resolve(repoRoot, ".venv", "bin", "python");
  const pythonCommand = fs.existsSync(venvPython) ? venvPython : "python3";

  try {
    const { stdout } = await execFileAsync(pythonCommand, args, {
      cwd: repoRoot,
      env: { ...process.env },
      maxBuffer: 20 * 1024 * 1024,
    });

    return NextResponse.json(JSON.parse(stdout));
  } catch (error) {
    const detail = error.stderr || error.stdout || error.message;
    console.error("Weather API error", detail);
    return NextResponse.json(
      { error: "No se pudo obtener el pronostico", detail },
      { status: 500 },
    );
  }
}
