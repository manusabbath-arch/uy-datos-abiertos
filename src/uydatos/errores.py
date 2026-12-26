"""La base de los rechazos del paquete.

Cada lector levanta su propia clase (`AncapInvalido`, `InumetInvalido`, ...) porque el mensaje es del
dominio: dice qué columna, qué fila y qué valor se midió. Pero todas heredan de `DatosInvalidos`, así
que un consumidor —`mcp-uruguay`, una planilla, un `except` en un script— atrapa el rechazo de
cualquier fuente con un solo tipo, y no tiene que importar diecinueve ni actualizar el `except` cada
vez que el paquete suma un lector.

Hereda de `ValueError` a propósito: el paquete rechazaba con `ValueError` desde la 0.1.0, y un
`except ValueError` escrito contra la 0.13.0 sigue funcionando.
"""

from __future__ import annotations

import csv
import sys
from contextlib import contextmanager
from typing import Callable, Iterator, Optional, Sequence


class DatosInvalidos(ValueError):
    """La fuente no dice lo que el lector exige. El mensaje dice qué, dónde y el valor medido."""


@contextmanager
def legible(error: type[DatosInvalidos], ruta: object) -> Iterator[None]:
    """Lo que se lee adentro es texto y CSV, o se rechaza con `error` y el nombre del archivo.

    `UnicodeDecodeError` es un `ValueError` pero no un `DatosInvalidos`, y aparece donde caiga el byte malo: al
    abrir, en el encabezado o en la fila 40.000. Por eso envuelve la lectura entera y no solo la apertura.
    """
    try:
        yield
    except UnicodeDecodeError as e:
        raise error(f"{ruta}: no se puede leer como {e.encoding} ({e.reason})") from None
    except csv.Error as e:  # un NUL en Python 3.10, o un campo más largo que el límite
        raise error(f"{ruta}: CSV ilegible ({e})") from None


def correr(main: Callable[[Optional[Sequence[str]]], int], argv: Optional[Sequence[str]] = None) -> int:
    """`main(argv)` para una terminal: el rechazo de la fuente o el error del disco o de la red salen como un
    mensaje y código 1, no como un traceback. Cualquier otra excepción es un bug y se muestra entera."""
    try:
        return main(argv)
    except (DatosInvalidos, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
