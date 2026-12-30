"""Una sola salida en CSV y JSON para lectores que devuelven cosas distintas.

No cambia lo que lee cada módulo: se arma **encima** de lo que ya devuelve. Una tabla declara sus columnas con
nombre y tipo, y una fila que no cumple se rechaza con el motivo: acá no se convierte ni se completa nada.

- **Series**: siempre las mismas tres columnas, `fecha`, `serie` y `valor`, tenga una serie o veinte.
- **`None` es vacío** en CSV y `null` en JSON, nunca cero.
- **CSV**: RFC 4180, coma, un encabezado y ninguna línea de comentario. La procedencia va aparte.
- **JSON**: `{"columnas": [...], "filas": [...], "sello": {...}}`. Sin sello, `null`. Un lector que sabe
  hasta qué período llega la copia agrega `cobertura`.

Los tipos son `str`, `int`, `float`, `bool`, `date`, `datetime` y `mes` (`AAAA-MM`): una serie mensual no tiene
día, y ponerle el 1 sería inventarlo.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import re
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, NamedTuple, Optional

from uydatos.errores import DatosInvalidos

_MES = re.compile(r"[0-9]{4}-(0[1-9]|1[0-2])")


class SalidaInvalida(DatosInvalidos):
    """Una fila no cumple las columnas declaradas."""


def _numero(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


# `bool` es un `int` y `datetime` es un `date`: se descartan a mano, o pasarían callados.
_TIPOS: dict[str, Callable[[object], bool]] = {
    "str": lambda v: isinstance(v, str),
    "int": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "float": _numero,
    "bool": lambda v: isinstance(v, bool),
    "date": lambda v: isinstance(v, date) and not isinstance(v, datetime),
    "datetime": lambda v: isinstance(v, datetime),
    "mes": lambda v: isinstance(v, str) and _MES.fullmatch(v) is not None,
}


class Tabla(NamedTuple):
    """Filas ya comprobadas contra `columnas` (`{nombre: tipo}`). Se arma con `tabla()` o `series()`."""

    columnas: dict[str, str]
    filas: list[dict[str, Any]]


def tabla(filas: Iterable[Mapping[str, Any]], columnas: Mapping[str, str]) -> Tabla:
    """Comprueba cada fila contra las columnas declaradas. `None` vale en cualquiera."""
    desconocidos = sorted(set(columnas.values()) - set(_TIPOS))
    if desconocidos:
        raise ValueError(f"tipos de columna desconocidos {desconocidos}; hay {sorted(_TIPOS)}")
    salida = []
    for n, fila in enumerate(filas, 1):
        if fila.keys() != columnas.keys():
            faltan, sobran = sorted(columnas.keys() - fila.keys()), sorted(fila.keys() - columnas.keys())
            raise SalidaInvalida(f"fila {n}: faltan {faltan} y sobran {sobran}")
        for nombre, tipo in columnas.items():
            if fila[nombre] is not None and not _TIPOS[tipo](fila[nombre]):
                raise SalidaInvalida(f"fila {n}, columna {nombre!r}: {fila[nombre]!r} no es {tipo}")
        salida.append({c: fila[c] for c in columnas})
    return Tabla(dict(columnas), salida)


def series(valores: Mapping[str, Mapping[Any, Optional[float]]], *, fecha: str = "date") -> Tabla:
    """Una o varias series `{nombre: {fecha: valor}}` en forma larga: `fecha`, `serie`, `valor`.

    `fecha` es el tipo de la primera columna: `date`, `datetime` o `mes`."""
    return tabla(
        ({"fecha": f, "serie": nombre, "valor": serie[f]} for nombre, serie in valores.items() for f in sorted(serie)),
        {"fecha": fecha, "serie": "str", "valor": "float"},
    )


def _iso(v: Any) -> Any:
    return v.isoformat() if isinstance(v, date) else v


def _celda(v: Any) -> Any:
    if v is None:
        return ""
    return ("true" if v else "false") if isinstance(v, bool) else _iso(v)


def a_csv(t: Tabla) -> str:
    """La tabla en CSV. Termina cada línea en `\\r\\n`, como pide el RFC 4180."""
    texto = io.StringIO(newline="")
    w = csv.writer(texto)
    w.writerow(t.columnas)
    w.writerows([_celda(v) for v in fila.values()] for fila in t.filas)
    return texto.getvalue()


def a_json(t: Tabla, sello: Optional[Mapping[str, Any]] = None, cobertura: Optional[Mapping[str, Any]] = None) -> str:
    """La tabla en JSON, con sus columnas y el sello de procedencia (`null` si no hay). La `cobertura`
    (`uydatos.cobertura`) se agrega solo si llega: sin ella la salida es la de siempre."""
    cuerpo = {
        "columnas": [{"nombre": c, "tipo": tipo} for c, tipo in t.columnas.items()],
        "filas": [{c: _iso(v) for c, v in fila.items()} for fila in t.filas],
        "sello": dict(sello) if sello is not None else None,
    }
    if cobertura is not None:
        cuerpo["cobertura"] = dict(cobertura)
    return json.dumps(cuerpo, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def opciones(ap: argparse.ArgumentParser) -> None:
    """Suma `--formato` y `--sello` a una orden de lectura. Por omisión sale el texto de siempre."""
    ap.add_argument("--formato", choices=("texto", "csv", "json"), default="texto", help="por omisión, texto")
    ap.add_argument("--sello", type=Path, metavar="ARCHIVO", help="con csv o json: el sello de procedencia, aparte")


def pide_tabla(ap: argparse.ArgumentParser, args: argparse.Namespace) -> bool:
    """Si hay que llamar a `emitir()` en vez de imprimir el texto. `--sello` con texto es un error de uso."""
    if args.formato == "texto" and args.sello is not None:
        ap.error("--sello necesita --formato csv o json")
    return args.formato != "texto"


def emitir(
    args: argparse.Namespace,
    t: Tabla,
    sello: Optional[Mapping[str, Any]],
    *,
    lector: str,
    cobertura: Optional[Mapping[str, Any]] = None,
) -> None:
    """Escribe la tabla en la salida estándar y, con `--sello`, el sello en su archivo.

    Va en bytes: en Windows la salida redirigida es cp1252 y traduce los saltos de línea, y el formato promete
    UTF-8. Un lector sin sello lo dice por la salida de error."""
    if sello is None and (args.formato == "json" or args.sello is not None):
        print(f"{lector} no tiene sello de procedencia: sale null", file=sys.stderr)
    if args.sello is not None:
        cuerpo = json.dumps(sello, ensure_ascii=False, indent=2) + "\n"
        args.sello.write_text(cuerpo, encoding="utf-8", newline="\n")
    texto = a_csv(t) if args.formato == "csv" else a_json(t, sello, cobertura)
    sys.stdout.flush()
    sys.stdout.buffer.write(texto.encode("utf-8"))
    sys.stdout.buffer.flush()
