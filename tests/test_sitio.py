"""El sitio de documentación (MkDocs) declara páginas que existen y se puede construir.

Sin red: no publica ni baja nada. Si `mkdocs` no está instalado, la construcción se omite y
quedan las guardas de archivos.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
MKDOCS = RAIZ / "mkdocs.yml"


def _nav_paths(texto: str) -> list[str]:
    """Rutas de página en el `nav:` de mkdocs.yml (`algo.md` o `dir/algo.md`)."""
    return re.findall(r":\s*([A-Za-z0-9_./-]+\.md)\s*$", texto, re.MULTILINE)


def test_mkdocs_yml_existe_y_declara_el_sitio():
    texto = MKDOCS.read_text(encoding="utf-8")
    assert "site_name:" in texto
    assert "site_url: https://manusabbath-arch.github.io/uy-datos-abiertos/" in texto
    assert "docs_dir: docs" in texto
    assert "theme:" in texto and "name: material" in texto


def test_cada_pagina_del_nav_existe():
    texto = MKDOCS.read_text(encoding="utf-8")
    faltan = [p for p in _nav_paths(texto) if not (RAIZ / "docs" / p).is_file()]
    assert not faltan, f"mkdocs.yml apunta a páginas que no están: {faltan}"


def test_el_inicio_del_sitio_no_duplica_la_tabla_de_modulos():
    """La tabla de 65 filas vive en el README de GitHub; el sitio enlaza, no la copia."""
    inicio = (RAIZ / "docs" / "index.md").read_text(encoding="utf-8")
    assert "Por dónde empezar" in inicio or "Inicio" in inicio or "uydatos" in inicio
    assert "github.com/manusabbath-arch/uy-datos-abiertos" in inicio
    assert not re.search(r"^\| `uydatos\.[a-z0-9_]+`", inicio, re.MULTILINE)


def test_la_referencia_nombra_los_lectores_del_manifiesto():
    from uydatos import fuentes

    texto = (RAIZ / "docs" / "referencia.md").read_text(encoding="utf-8")
    nombrados = set(re.findall(r"^::: uydatos\.([a-z0-9_]+)\s*$", texto, re.MULTILINE))
    faltan = sorted(set(fuentes.FUENTES) - nombrados)
    assert not faltan, f"docs/referencia.md no documenta: {faltan}"


def test_mkdocs_build_strict_si_esta_instalado():
    if shutil.which("mkdocs") is None:
        r = subprocess.run(
            [sys.executable, "-m", "mkdocs", "--version"],
            cwd=RAIZ,
            capture_output=True,
            text=True,
        )
        if r.returncode != 0:
            return
        cmd = [sys.executable, "-m", "mkdocs", "build", "--strict"]
    else:
        cmd = ["mkdocs", "build", "--strict"]
    resultado = subprocess.run(cmd, cwd=RAIZ, capture_output=True, text=True)
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr
