#!/usr/bin/env python3
"""
Script para contar divs abiertos y cerrados en el archivo JSX y encontrar el problema
"""

def count_divs_in_jsx(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    open_divs = 0
    div_stack = []
    
    for i, line in enumerate(lines, 1):
        line_stripped = line.strip()
        
        # Contar <div> apertura (pero no self-closing)
        if '<div' in line and not line.strip().startswith('//') and not line.strip().startswith('*'):
            # Verificar si es self-closing
            if not '/>' in line:
                open_divs += 1
                div_stack.append(f"Line {i}: {line.strip()[:80]}...")
            
        # Contar </div> cierre
        if '</div>' in line and not line.strip().startswith('//') and not line.strip().startswith('*'):
            if div_stack:
                div_stack.pop()
            open_divs -= 1
            
        # Si llegamos a un número negativo, hay un </div> extra
        if open_divs < 0:
            print(f"❌ ERROR: Div extra cerrado en línea {i}: {line.strip()}")
            
    print(f"📊 Resumen:")
    print(f"   - Divs sin cerrar: {open_divs}")
    
    if div_stack:
        print(f"\n🔍 Divs abiertos sin cerrar:")
        for div_info in div_stack[-5:]:  # Mostrar los últimos 5
            print(f"   - {div_info}")
    
    return open_divs == 0

if __name__ == "__main__":
    jsx_file = r"c:\Users\emili\OneDrive\Desktop\NASA_hack\NASA_hackatoon\orbital_weather_web\app\page.js"
    is_balanced = count_divs_in_jsx(jsx_file)
    
    if is_balanced:
        print("✅ Todos los divs están balanceados correctamente")
    else:
        print("❌ Hay divs desbalanceados en el archivo")