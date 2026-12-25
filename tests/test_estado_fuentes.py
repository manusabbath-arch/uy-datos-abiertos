"""`docs/estado-fuentes.md` es un snapshot de la línea de base, no un ping en vivo.

Sin red. Si alguien cambia `docs/fuentes.json` o un `SIN_VERIFICAR` y no regenera la página,
esto se cae.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from uydatos import fuentes, verificar

RAIZ = Path(__file__).resolve().parents[1]
PAGINA = RAIZ / "docs" / "estado-fuentes.md"
GENERADOR = RAIZ / "scripts" / "generar_estado.py"
BASELINE = RAIZ / "docs" / "fuentes.json"


def test_el_generador_deja_la_pagina_al_dia():
    resultado = subprocess.run(
        [sys.executable, str(GENERADOR), "--check"],
        cwd=RAIZ,
        capture_output=True,
        text=True,
    )
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr


def test_la_pagina_nombra_todos_los_lectores_del_manifiesto():
    texto = PAGINA.read_text(encoding="utf-8")
    faltan = [n for n in sorted(fuentes.FUENTES) if f"`{n}`" not in texto]
    assert not faltan, f"estado-fuentes.md no nombra: {faltan}"


def test_la_pagina_declara_la_fecha_de_la_linea_de_base():
    informe = json.loads(BASELINE.read_text(encoding="utf-8"))
    texto = PAGINA.read_text(encoding="utf-8")
    assert informe["fecha"] in texto
    assert "no es un ping" in texto.lower() or "sin red" in texto.lower()


def test_los_pendientes_aparecen_con_su_motivo():
    texto = PAGINA.read_text(encoding="utf-8")
    for lector, motivo in verificar.PENDIENTES.items():
        assert f"`{lector}`" in texto
        # un recorte estable del motivo medido, no el texto entero (puede partirse en el markdown)
        cabeza = motivo.split("(")[0].strip()[:40]
        assert cabeza in texto, f"{lector}: no está el motivo ({cabeza!r})"
