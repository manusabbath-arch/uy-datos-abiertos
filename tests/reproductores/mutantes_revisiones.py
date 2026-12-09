"""Ejecutar desde la raíz con el Python del entorno de pytest."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
MUTANTES = {
    "aceptar_no_finitos": ("return valor if math.isfinite(valor) else None", "return valor", "no_finitos"),
    "omitir_validacion_tolerancia": ("if not _no_negativo(tolerancia):", "if False:", "tolerancia_invalida"),
    "ignorar_ancho": ("if len(campos) != len(encabezado):", "if False:", "fila_malformada"),
    "ignorar_clave_vacia": ("if not all(k):", "if False:", "clave_de_fila_ambigua"),
    "incluir_delta_en_el_umbral": ("if abs(delta) > tolerancia:", "if abs(delta) >= tolerancia:", "permutar_filas"),
    "ignorar_desborde": ("if not math.isfinite(delta):", "if False:", "delta_fuera"),
}


def main() -> int:
    test = RAIZ / "tests/test_revisiones_hardening.py"
    con_pytest = [sys.executable, "-m", "pytest", "-q", str(test)]
    subprocess.run(con_pytest, cwd=RAIZ, check=True)
    sobreviven = []
    with tempfile.TemporaryDirectory() as directorio:
        paquete = Path(directorio) / "uydatos"
        shutil.copytree(RAIZ / "src/uydatos", paquete, ignore=shutil.ignore_patterns("__pycache__"))
        ruta = paquete / "revisiones.py"
        original = ruta.read_text(encoding="utf-8")
        entorno = {**os.environ, "PYTHONPATH": directorio, "PYTHONDONTWRITEBYTECODE": "1"}
        for nombre, (antes, despues, seleccion) in MUTANTES.items():
            if original.count(antes) != 1:
                raise RuntimeError(f"El mutante {nombre} debe alterar exactamente una expresión")
            ruta.write_text(original.replace(antes, despues), encoding="utf-8")
            resultado = subprocess.run(
                [*con_pytest, "-k", seleccion], cwd=RAIZ, env=entorno, capture_output=True, text=True
            )
            if resultado.returncode == 1 and "FAILED " in resultado.stdout:
                fallos = [li.strip() for li in resultado.stdout.splitlines() if li.startswith("FAILED ")]
                print(nombre, "detectado por", ", ".join(fallos))
            else:
                sobreviven.append(nombre)
                print(nombre, "sin detección válida", resultado.stdout, resultado.stderr)
    return int(bool(sobreviven))


if __name__ == "__main__":
    raise SystemExit(main())
