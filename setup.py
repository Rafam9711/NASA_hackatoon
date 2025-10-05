#!/usr/bin/env python3
"""
Script para verificar e instalar dependencias del proyecto.
"""

import subprocess
import sys
from pathlib import Path

def run_command(command, cwd=None):
    """Ejecuta un comando y muestra el resultado."""
    try:
        result = subprocess.run(command, shell=True, cwd=cwd, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ {command}")
            if result.stdout:
                print(result.stdout)
        else:
            print(f"❌ {command}")
            print(f"Error: {result.stderr}")
            return False
        return True
    except Exception as e:
        print(f"❌ Error ejecutando {command}: {e}")
        return False

def main():
    project_root = Path(__file__).parent
    
    print("🚀 Configurando proyecto NASA Hackatoon...")
    
    # Verificar Python
    print("\n📋 Verificando Python...")
    if not run_command("python --version"):
        print("❌ Python no está disponible")
        return
    
    # Instalar dependencias de Flask backend
    print("\n📦 Instalando dependencias del backend Flask...")
    flask_dir = project_root / "flask_backend"
    if not run_command("pip install flask flask-cors python-dotenv", cwd=flask_dir):
        print("❌ Error instalando dependencias de Flask")
        return
    
    # Instalar dependencias principales
    print("\n📦 Instalando dependencias principales...")
    if not run_command("pip install -r requirements.txt", cwd=project_root):
        print("❌ Error instalando dependencias principales")
        return
    
    # Verificar Next.js
    print("\n🌐 Verificando Next.js...")
    web_dir = project_root / "orbital_weather_web"
    if not run_command("npm --version", cwd=web_dir):
        print("❌ Node.js/npm no están disponibles")
        return
    
    if not run_command("npm install", cwd=web_dir):
        print("❌ Error instalando dependencias de Next.js")
        return
    
    # Verificar archivo .env
    env_file = project_root / ".env"
    env_example = project_root / ".env.example"
    
    print("\n🔧 Verificando configuración...")
    if not env_file.exists():
        if env_example.exists():
            print(f"📋 Copia {env_example} a {env_file} y configura tus API keys")
        else:
            print("⚠️  No se encontró archivo .env ni .env.example")
    else:
        print("✅ Archivo .env encontrado")
    
    print("\n✅ ¡Configuración completada!")
    print("\n🚀 Para iniciar el proyecto:")
    print("1. Backend Flask: python flask_backend/run.py")
    print("2. Frontend Next.js: cd orbital_weather_web && npm run dev")
    print("3. Streamlit (opcional): streamlit run apps/streamlit_nuevo_leon.py")

if __name__ == "__main__":
    main()