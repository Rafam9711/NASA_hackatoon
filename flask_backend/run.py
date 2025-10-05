#!/usr/bin/env python3
"""
Script para iniciar el backend Flask con la configuración correcta.
"""

import os
import sys
from pathlib import Path

# Configurar variables de entorno
project_root = Path(__file__).parent.parent
env_file = project_root / ".env"

if env_file.exists():
    from dotenv import load_dotenv
    load_dotenv(env_file)
    print(f"✅ Variables de entorno cargadas desde {env_file}")

# Verificar API key
accu_key = os.getenv("ACCUWEATHER_API_KEY")
if not accu_key:
    print("⚠️  ADVERTENCIA: No se encontró ACCUWEATHER_API_KEY")
    print("   Crea un archivo .env en la raíz del proyecto con:")
    print("   ACCUWEATHER_API_KEY=tu_api_key_aqui")
else:
    print("✅ API key de AccuWeather encontrada")

# Importar y ejecutar la aplicación Flask
sys.path.append(str(project_root))
from flask_backend.app import app

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000, debug=True)