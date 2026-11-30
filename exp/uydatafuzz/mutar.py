#!/usr/bin/env python3
"""Arnés de mutaciones deliberadas (UYDataFuzz Fase 1, T3).

Aplica mutaciones de comportamiento, una por corrida, a los tres módulos bajo prueba
(rut, bcu, ose); contra cada mutante corre la suite vieja (sin propiedades) y la
completa (con propiedades), y registra quién lo mata. Al terminar restaura los
archivos y verifica con git que `src/` quedó como estaba.

Las mutaciones son deliberadas y con nombre: cada una ataca una garantía declarada
del módulo (el zfill del float de Excel, el chequeo TCC == TCV, el solape de
`leer_serie`, la cuenta de muestras contra la de filas, los bordes del trimestre).

Uso (desde la raíz del worktree):

    PYTHONPATH=src uv run --no-project --with pytest --with openpyxl --with xlrd \
        --with hypothesis python exp/uydatafuzz/mutar.py

Salida: exp/uydatafuzz/resultados/mutaciones.json
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
RESULTADOS = RAIZ / "exp" / "uydatafuzz" / "resultados"

PROPIEDADES = [
    "tests/test_propiedades_rut.py",
    "tests/test_propiedades_bcu.py",
    "tests/test_propiedades_ose.py",
]

IGNORA_PROPIEDADES = [f"--ignore={p}" for p in PROPIEDADES]

MUTANTES = [
    (
        "R1",
        "src/uydatos/rut.py",
        "    resto = 11 - (suma % 11)",
        "    resto = suma % 11",
        "dv_rut: módulo 11 invertido",
    ),
    (
        "R2",
        "src/uydatos/rut.py",
        "    if resto == 11:\n        return 0",
        "    if resto == 11:\n        return 1",
        "dv_rut: resto 11 mapea a 1",
    ),
    (
        "R3",
        "src/uydatos/rut.py",
        "    return digitos.zfill(ancho), None",
        "    return digitos, None",
        "normalizar: zfill removido (trampa del float de Excel)",
    ),
    (
        "R4",
        "src/uydatos/rut.py",
        '        return None, "notacion_cientifica"',
        "        return None, None",
        "notación científica aceptada sin motivo",
    ),
    (
        "R5",
        "src/uydatos/rut.py",
        "    if len(digitos) > ancho:",
        "    if len(digitos) > ancho + 1:",
        "ancho tolera un dígito de más",
    ),
    (
        "R6",
        "src/uydatos/rut.py",
        '    if not texto or texto == "0":',
        "    if not texto:",
        "vacio_o_cero solo para el vacío",
    ),
    (
        "R7",
        "src/uydatos/rut.py",
        '    if digitos[8:10] != "00":',
        '    if digitos[8:10] != "0":',
        "estructura rara siempre",
    ),
    (
        "B1",
        "src/uydatos/bcu.py",
        "        if tcc != tcv:",
        "        if False and tcc != tcv:",
        "TCC != TCV aceptado en silencio",
    ),
    (
        "B2",
        "src/uydatos/bcu.py",
        "        if fecha in serie:",
        "        if False:",
        "día repetido aceptado en leer_crudo",
    ),
    ("B3", "src/uydatos/bcu.py", "MAX_DIAS_ATRAS = 7", "MAX_DIAS_ATRAS = 70", "hacia_atras salta hasta 70 días"),
    (
        "B4",
        "src/uydatos/bcu.py",
        "round(sum(vs) / len(vs), 6)",
        "round(sum(vs) / (len(vs) + 1), 6)",
        "promedio mensual con denominador corrido",
    ),
    (
        "B5",
        "src/uydatos/bcu.py",
        "    return {m: v * ui[base] / ui[m] for m, v in montos.items()}",
        "    return {m: v * ui[m] / ui[base] for m, v in montos.items()}",
        "deflacción invertida en a_pesos_de",
    ),
    (
        "B6",
        "src/uydatos/bcu.py",
        "        repetidos = serie.keys() & parte.keys()",
        "        repetidos = set()",
        "solape entre archivos aceptado en leer_serie",
    ),
    (
        "B7",
        "src/uydatos/bcu.py",
        "    if dia in serie:",
        "    if False:",
        "el día exacto se ignora en cotizacion_del_dia",
    ),
    (
        "O1",
        "src/uydatos/ose.py",
        "    inicio = date(anio, 3 * (trimestre - 1) + 1, 1)",
        "    inicio = date(anio, 3 * (trimestre - 1) + 2, 1)",
        "borde desde del trimestre corrido un mes",
    ),
    (
        "O2",
        "src/uydatos/ose.py",
        '    return float(texto.replace(",", ".")), condicion, "." in texto',
        '    return float(texto), condicion, "." in texto',
        "la coma decimal ya no se convierte",
    ),
    (
        "O3",
        "src/uydatos/ose.py",
        '        "muestras": len(por_muestra),',
        '        "muestras": len(filas),',
        "resumen cuenta filas en vez de muestras",
    ),
    (
        "O4",
        "src/uydatos/ose.py",
        "    if not ANIO_MIN <= anio <= ANIO_MAX:",
        "    if not ANIO_MIN - 1 <= anio <= ANIO_MAX + 1:",
        "rango de años flojo en los bordes",
    ),
    (
        "O5",
        "src/uydatos/ose.py",
        '        "censurados": sum(1 for f in filas if f["condicion"] == "menor_que"),',
        '        "censurados": sum(1 for f in filas if f["condicion"] == "mayor_que"),',
        "censurados cuenta el signo al revés",
    ),
    (
        "O6",
        "src/uydatos/ose.py",
        "    if parametro in NUMERICOS:",
        "    if parametro not in NUMERICOS:",
        "rama numérica/categórica invertida",
    ),
    (
        "O7",
        "src/uydatos/ose.py",
        "        if encabezado != COLUMNAS:",
        "        if False:",
        "encabezado cambiado aceptado",
    ),
]


def correr_pytest(extra: list[str] | None = None) -> int:
    cmd = [sys.executable, "-m", "pytest", "-q", "tests"]
    if extra:
        cmd += extra
    env = dict(os.environ)
    env["PYTHONPATH"] = "src"
    r = subprocess.run(cmd, cwd=RAIZ, env=env, capture_output=True, text=True, timeout=600)
    return r.returncode


def main() -> int:
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    salida: list[dict] = []
    try:
        for mid, archivo, viejo, nuevo, descripcion in MUTANTES:
            ruta = RAIZ / archivo
            original = ruta.read_text(encoding="utf-8")
            apariciones = original.count(viejo)
            if apariciones != 1:
                salida.append({"id": mid, "error": f"patron no unico en {archivo}: {apariciones} apariciones"})
                print(f"{mid:3} ERROR patron no unico ({apariciones}) {descripcion}", flush=True)
                continue
            ruta.write_text(original.replace(viejo, nuevo), encoding="utf-8")
            t0 = time.time()
            try:
                exit_vieja = correr_pytest(IGNORA_PROPIEDADES)
                exit_completa = correr_pytest(None)
            finally:
                ruta.write_text(original, encoding="utf-8")
            muerto = "nadie"
            if exit_vieja != 0:
                muerto = "vieja"
            elif exit_completa != 0:
                muerto = "propiedades"
            salida.append(
                {
                    "id": mid,
                    "archivo": archivo,
                    "mutacion": descripcion,
                    "suite_vieja_exit": exit_vieja,
                    "suite_completa_exit": exit_completa,
                    "muerto_por": muerto,
                    "segundos": round(time.time() - t0, 1),
                }
            )
            print(
                f"{mid:3} {muerto:12} vieja={exit_vieja} completa={exit_completa} ({salida[-1]['segundos']}s) {descripcion}",
                flush=True,
            )
    finally:
        RESULTADOS.mkdir(parents=True, exist_ok=True)
        (RESULTADOS / "mutaciones.json").write_text(
            json.dumps(salida, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        r = subprocess.run(["git", "diff", "--stat", "src"], cwd=RAIZ, capture_output=True, text=True)
        print("---")
        print("verificacion src/ restaurado:", "LIMPIO" if not r.stdout.strip() else f"DIRTY:\n{r.stdout}")
        validos = [s for s in salida if "error" not in s]
        vieja = sum(1 for s in validos if s["muerto_por"] == "vieja")
        propiedades = sum(1 for s in validos if s["muerto_por"] == "propiedades")
        nadie = sum(1 for s in validos if s["muerto_por"] == "nadie")
        total = len(validos)
        print(
            f"mutantes={total} vieja={vieja} solo_propiedades={propiedades} sobrevivientes={nadie} "
            f"| score vieja {vieja}/{total} = {vieja / total:.0%} | "
            f"score completa {(vieja + propiedades)}/{total} = {(vieja + propiedades) / total:.0%}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
