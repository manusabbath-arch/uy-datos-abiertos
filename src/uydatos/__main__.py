"""`python -m uydatos`: los subcomandos de todos los lectores en un solo lugar.

    python -m uydatos                 # la lista
    python -m uydatos inumet resumen datos/inumet_temp.csv temperatura
    python -m uydatos catalogo inia-precipitacion-temps-extremas-sg
    python -m uydatos origen ursea ex_planta  # quién publica y bajo qué licencia, para citar

`semanas` y `rut` no estan en la lista a proposito: son modulos de biblioteca, sin CLI propia.
"""

from __future__ import annotations

import inspect
import sys
from typing import Optional, Sequence

from uydatos import (
    errores,
    red,
    registro,
)
from uydatos.errores import DatosInvalidos

_CENTRALES = {
    "red": red,
}

# Un lector que se declara en su módulo (ver `uydatos.registro`) entra solo, si trae `main`.
LECTORES = registro.unir(
    _CENTRALES,
    {n: d["modulo"] for n, d in registro.descubrir().items() if hasattr(d["modulo"], "main")},
    "los subcomandos",
)


# Los lectores que saben leer su licencia de la fuente. Los demás no la declaran, o no en algo legible.
ORIGENES = {n: m for n, m in LECTORES.items() if callable(getattr(m, "origen", None))}
MEDICION = "docs/2026-12-21-licencias-medicion.md"


def _forma(funcion) -> str:
    """Los argumentos posicionales de `origen()`: `<clave>`, o `[id_serie]` si tiene valor por omisión."""
    partes = []
    for p in inspect.signature(funcion).parameters.values():
        if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD):
            partes.append(f"<{p.name}>" if p.default is p.empty else f"[{p.name}]")
    return " ".join(partes)


def _linea_de_origen(o: dict) -> str:
    partes = [o.get("proveedor") or "proveedor no declarado"]
    if o.get("licencia"):
        partes.append(f"licencia {o['licencia']}")
        if o.get("licencia_url"):
            partes.append(o["licencia_url"])
    else:
        partes.append("la fuente no declara licencia")
    return " · ".join(partes)


def origen(argv: Sequence[str]) -> int:
    """`origen <lector> [argumentos]`: la nota de origen que pide la Licencia de Datos Abiertos. **Sale a la red.**"""
    if not argv:
        print("python -m uydatos origen <lector> [argumentos]\n")
        for nombre in sorted(ORIGENES):
            print(f"  {nombre} {_forma(ORIGENES[nombre].origen)}".rstrip())
        return 0
    lector, args = argv[0], list(argv[1:])
    if lector not in LECTORES:
        print(f"lector {lector!r} no existe. Hay: {', '.join(sorted(LECTORES))}", file=sys.stderr)
        return 2
    if lector not in ORIGENES:
        print(f"{lector} no lee su licencia de la fuente: ver {MEDICION}", file=sys.stderr)
        return 2
    funcion = ORIGENES[lector].origen
    try:
        inspect.signature(funcion).bind(*args)
    except TypeError:
        print(f"uso: python -m uydatos origen {lector} {_forma(funcion)}".rstrip(), file=sys.stderr)
        return 2
    try:
        o = funcion(*args)
    except DatosInvalidos as e:
        print(f"{lector}: {e}", file=sys.stderr)
        return 2
    except OSError as e:
        print(f"{lector}: no se pudo leer la licencia: {e}", file=sys.stderr)
        return 1
    print(_linea_de_origen(o))
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        print("uydatos: lectores de datos publicos de Uruguay\n")
        print("  python -m uydatos <lector> [argumentos]")
        print("  python -m uydatos origen <lector> [argumentos]   # proveedor y licencia, para citar\n")
        print("Lectores: " + ", ".join(sorted(LECTORES)))
        return 0
    lector, resto = argv[0], argv[1:]
    if lector == "origen":
        return origen(resto)
    if lector not in LECTORES:
        print(f"lector {lector!r} no existe. Hay: {', '.join(sorted(LECTORES))}", file=sys.stderr)
        return 2
    return errores.correr(LECTORES[lector].main, resto)


if __name__ == "__main__":
    sys.exit(errores.correr(main))
