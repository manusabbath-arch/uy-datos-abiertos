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
import functools
import json
import math
import sys
from contextlib import contextmanager
from typing import Any, Callable, Iterator, Optional, Sequence, TypeVar

_F = TypeVar("_F", bound=Callable[..., Any])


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
    except DatosInvalidos:
        raise
    except ValueError as e:
        if "integer string conversion" not in str(e):  # cualquier otro `ValueError` es un bug del lector: se ve entero
            raise
        raise error(f"{ruta}: trae un número de miles de dígitos") from None


def lectura(error: type[DatosInvalidos]) -> Callable[[_F], _F]:
    """`legible` para una función entera que recibe la ruta primero: `@errores.lectura(AncapInvalido)`.

    No sirve para un generador: el error saldría al recorrerlo, fuera de la función.
    """

    def decorar(funcion: _F) -> _F:
        @functools.wraps(funcion)
        def envuelta(ruta: Any, *args: Any, **kwargs: Any) -> Any:
            with legible(error, ruta):
                return funcion(ruta, *args, **kwargs)

        return envuelta  # type: ignore[return-value]

    return decorar


def json_finito(texto: str, **opciones: Any) -> Any:
    """`json.loads` sin `NaN`, `Infinity` ni un `1e400`, que se vuelve infinito: no son JSON, y Python los acepta.

    Los rechaza con `json.JSONDecodeError`, como a cualquier otro JSON roto. También un entero de miles de dígitos.
    """

    def _constante(nombre: str) -> float:
        raise json.JSONDecodeError(f"{nombre} no es un número JSON", texto, max(texto.find(nombre), 0))

    def _decimal(numero: str) -> float:
        valor = float(numero)
        return valor if math.isfinite(valor) else _constante(numero)

    def _entero(numero: str) -> int:
        try:
            return int(numero)
        except ValueError:
            raise json.JSONDecodeError("número de miles de dígitos", texto, texto.find(numero)) from None

    return json.loads(texto, parse_constant=_constante, parse_float=_decimal, parse_int=_entero, **opciones)


def correr(main: Callable[[Optional[Sequence[str]]], int], argv: Optional[Sequence[str]] = None) -> int:
    """`main(argv)` para una terminal: el rechazo de la fuente o el error del disco o de la red salen como un
    mensaje y código 1, no como un traceback. Cualquier otra excepción es un bug y se muestra entera.

    Al redirigir la salida en Windows la codificación es cp1252, que no tiene `→`: lo que no entra se escribe
    escapado (`\\u2192`) en vez de cortar el informe. No se cambia por `?`, que borraría el dato."""
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):  # `None` con `>&-` o `pythonw`
            flujo.reconfigure(errors="backslashreplace")
    try:
        return main(argv)
    except (DatosInvalidos, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
