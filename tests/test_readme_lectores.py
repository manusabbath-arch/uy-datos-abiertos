"""Los README dicen la verdad sobre los lectores: cada lector del manifiesto tiene su fila en la
tabla de módulos, en español y en inglés, y el número del encabezado coincide con esa tabla. Sin red."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from uydatos import fuentes

RAIZ = Path(__file__).resolve().parent.parent
READMES = ("README.md", "README.en.md")

# Una fila de la tabla de módulos: | `uydatos.<modulo>` | ...
FILA_MODULO = re.compile(r"^\| `uydatos\.([a-z0-9_]+)`", re.MULTILINE)
# El encabezado: **46 lectores** (es) o **46 readers** (en).
ENCABEZADO = re.compile(r"\*\*(\d+) (?:lectores|readers)\*\*")


def _modulos_de_la_tabla(readme: str) -> set[str]:
    return set(FILA_MODULO.findall(readme))


@pytest.mark.parametrize("nombre", READMES)
def test_cada_lector_del_manifiesto_tiene_fila_en_el_readme(nombre):
    """Agregar un lector al manifiesto sin su fila en el README se cae acá."""
    texto = (RAIZ / nombre).read_text(encoding="utf-8")
    faltan = sorted(set(fuentes.FUENTES) - _modulos_de_la_tabla(texto))
    assert not faltan, f"lectores sin fila en {nombre}: {faltan}"


@pytest.mark.parametrize("nombre", READMES)
def test_hay_un_solo_encabezado_de_conteo(nombre):
    """Un rebase que deja **70** y **74** juntos pasa `search()` (toma el primero) y miente."""
    texto = (RAIZ / nombre).read_text(encoding="utf-8")
    encontrados = ENCABEZADO.findall(texto)
    assert len(encontrados) == 1, f"{nombre} declara {encontrados} en el encabezado; tiene que haber uno"


@pytest.mark.parametrize("nombre", READMES)
def test_el_encabezado_cuenta_los_modulos_de_la_tabla(nombre):
    """El «N lectores» del encabezado tiene que ser la cantidad de módulos distintos de la tabla."""
    texto = (RAIZ / nombre).read_text(encoding="utf-8")
    encabezado = ENCABEZADO.search(texto)
    assert encabezado, f"{nombre} no tiene el encabezado «**N lectores**» o «**N readers**»"
    declarados = int(encabezado.group(1))
    reales = len(_modulos_de_la_tabla(texto))
    assert declarados == reales, f"{nombre} dice {declarados} y la tabla tiene {reales} módulos"
