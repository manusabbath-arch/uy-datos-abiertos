"""Cada lector del manifiesto tiene una ficha generada, y no se editan a mano.

Sin red. Si alguien suma un lector al manifiesto y no regenera `docs/fichas/`, esto se cae.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from uydatos import fuentes

RAIZ = Path(__file__).resolve().parents[1]
FICHAS = RAIZ / "docs" / "fichas"
INDICE = RAIZ / "docs" / "fichas.md"
GENERADOR = RAIZ / "scripts" / "generar_fichas.py"


def test_el_generador_deja_las_fichas_al_dia():
    resultado = subprocess.run(
        [sys.executable, str(GENERADOR), "--check"],
        cwd=RAIZ,
        capture_output=True,
        text=True,
    )
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr


def test_hay_una_ficha_por_lector_del_manifiesto():
    archivos = {p.stem for p in FICHAS.glob("*.md")}
    faltan = sorted(set(fuentes.FUENTES) - archivos)
    extra = sorted(archivos - set(fuentes.FUENTES))
    assert not faltan, f"sin ficha: {faltan}"
    assert not extra, f"ficha huérfana: {extra}"


def test_cada_ficha_declara_la_trampa_y_la_fecha_medida():
    for nombre, fila in fuentes.FUENTES.items():
        texto = (FICHAS / f"{nombre}.md").read_text(encoding="utf-8")
        assert f"# `uydatos.{nombre}`" in texto
        assert fila["trampa"] in texto
        assert fila["medido"] in texto
        assert f"`{nombre}`" in INDICE.read_text(encoding="utf-8")
