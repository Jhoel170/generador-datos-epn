import importlib.util
import subprocess
import sys

# (nombre_pip, nombre_import, es_opcional)
DEPENDENCIAS = [
    ("streamlit", "streamlit", False),
    ("pandas", "pandas", False),
    ("openpyxl", "openpyxl", False),
    ("reportlab", "reportlab", False),
    ("pyarrow", "pyarrow", True),  # Opcional: solo para exportar a .parquet
]


def verificar_e_instalar():
    print(f"Python detectado: {sys.version.split()[0]}\n")
    fallos_criticos = []

    for paquete_pip, modulo, opcional in DEPENDENCIAS:
        if importlib.util.find_spec(modulo) is not None:
            print(f"[OK] {paquete_pip} ya está instalada.")
            continue

        print(f"[INSTALANDO] {paquete_pip} no encontrada. Instalando...")
        resultado = subprocess.run(
            [sys.executable, "-m", "pip", "install", paquete_pip],
            capture_output=True,
            text=True,
        )

        if resultado.returncode == 0:
            print(f"[OK] {paquete_pip} instalada correctamente.")
        else:
            tipo = "AVISO (opcional)" if opcional else "ERROR"
            print(f"[{tipo}] No se pudo instalar {paquete_pip}.")
            if not opcional:
                fallos_criticos.append(paquete_pip)
                print(resultado.stderr.strip().splitlines()[-1] if resultado.stderr else "")

    print("\n--- RESULTADO FINAL ---")
    if fallos_criticos:
        print("Faltan librerías obligatorias:", ", ".join(fallos_criticos))
        sys.exit(1)
    else:
        print("Entorno listo para continuar al Paso 2.")


if __name__ == "__main__":
    verificar_e_instalar()