"""La sección «Por dónde empezar» del README cubre los cuatro perfiles del plan, sin tocar la tabla.

Sin red. No ejecuta los ejemplos (algunos salen a internet); sí comprueba que existen y que
nombran módulos del manifiesto.
"""

from __future__ import annotations

import re
from pathlib import Path

from uydatos import fuentes

RAIZ = Path(__file__).resolve().parents[1]


def _seccion(readme: str, titulo: str) -> str:
    partes = re.split(r"^## ", readme, flags=re.MULTILINE)
    for parte in partes:
        if parte.startswith(titulo):
            return parte
    raise AssertionError(f"no está la sección ## {titulo}")


def test_por_donde_empezar_esta_antes_de_modulos():
    texto = (RAIZ / "README.md").read_text(encoding="utf-8")
    i_perfil = texto.index("## Por dónde empezar")
    i_modulos = texto.index("## Módulos")
    assert i_perfil < i_modulos


def test_por_donde_empezar_tiene_cuatro_perfiles_sin_subtitulos():
    texto = (RAIZ / "README.md").read_text(encoding="utf-8")
    seccion = _seccion(texto, "Por dónde empezar")
    assert seccion.count("\n### ") == 0
    for marca in ("Periodismo", "Contabilidad", "Investigación", "Agentes"):
        assert marca in seccion, f"falta el perfil {marca}"


def test_por_donde_empezar_nombra_modulos_del_manifiesto():
    texto = (RAIZ / "README.md").read_text(encoding="utf-8")
    seccion = _seccion(texto, "Por dónde empezar")
    mencionados = set(re.findall(r"`uydatos\.([a-z0-9_]+)`", seccion))
    assert mencionados <= set(fuentes.FUENTES)
    for modulo in ("compras", "bcu", "feriados", "rut", "ine_ipc"):
        assert modulo in mencionados, f"el perfil no nombra uydatos.{modulo}"


def test_instalacion_menciona_windows():
    texto = (RAIZ / "README.md").read_text(encoding="utf-8")
    instalacion = _seccion(texto, "Instalación")
    assert "Windows" in instalacion
    assert "py -3" in instalacion or "python.org" in instalacion


def test_readme_en_tiene_la_misma_seccion():
    texto = (RAIZ / "README.en.md").read_text(encoding="utf-8")
    i_perfil = texto.index("## Where to start")
    i_modulos = texto.index("## Modules")
    assert i_perfil < i_modulos
    seccion = _seccion(texto, "Where to start")
    assert seccion.count("\n### ") == 0
    for marca in ("Journalism", "Accounting", "Research", "Agents"):
        assert marca in seccion, f"falta el perfil {marca} en el README en inglés"
