"""El inventario de lectores: el manifiesto, la lista del docstring de `uydatos/__init__.py` y los
ejemplos de `docs/cli.md` se cruzan entre sí. Sin red."""

from __future__ import annotations

import re
from pathlib import Path

import uydatos
from uydatos import fuentes

RAIZ = Path(__file__).resolve().parent.parent

# Infraestructura: figura en la lista de `__init__`, pero no es una fuente.
NO_LECTORES = {"errores", "fuentes", "registro", "revisiones", "verificar"}

# Lector que está en `__init__` y no en el manifiesto. No se le inventa un REGISTRO: el motivo
# queda acá hasta que se resuelva el issue.
SIN_MANIFIESTO = {"espacios_culturales": "motivo pendiente: ver el issue abierto para este lector"}

# Lector sin línea de comandos: no tiene `main()`, así que no hay `python -m` que ejemplificar.
SIN_CLI = {
    "feriados": "calcula feriados desde la ley, sin `main()`",
    "rut": "dígito verificador como función, sin `main()`",
    "semanas": "semanas ISO como función, sin `main()`",
}


def _lista_de_init() -> set[str]:
    return set(re.findall(r"^- `([a-z0-9_]+)`", uydatos.__doc__, re.MULTILINE))


def _ejemplos_de_cli() -> set[str]:
    return set(re.findall(r"python -m uydatos\.([a-z0-9_]+)", (RAIZ / "docs" / "cli.md").read_text(encoding="utf-8")))


def test_cada_lector_del_manifiesto_figura_en_el_docstring_de_init():
    faltan = sorted(set(fuentes.FUENTES) - _lista_de_init())
    assert not faltan, f"lectores sin línea en el docstring de uydatos/__init__.py: {faltan}"


def test_cada_lector_del_manifiesto_tiene_ejemplo_en_docs_cli():
    faltan = sorted(set(fuentes.FUENTES) - _ejemplos_de_cli() - set(SIN_CLI))
    assert not faltan, f"lectores sin ejemplo `python -m uydatos.<modulo>` en docs/cli.md: {faltan}"


def test_el_docstring_de_init_no_lista_lectores_fuera_del_manifiesto():
    sobran = sorted(_lista_de_init() - set(fuentes.FUENTES) - NO_LECTORES - set(SIN_MANIFIESTO))
    assert not sobran, f"listados en __init__ y ni en el manifiesto ni en NO_LECTORES: {sobran}"


def test_las_excepciones_apuntan_a_lo_que_dicen():
    assert not (set(SIN_CLI) - set(fuentes.FUENTES)), "SIN_CLI tiene un módulo que no es lector"
    assert not (set(SIN_MANIFIESTO) & set(fuentes.FUENTES)), "SIN_MANIFIESTO ya tiene fila en el manifiesto"
    assert not (NO_LECTORES & set(fuentes.FUENTES)), "NO_LECTORES no debería ser lector"
