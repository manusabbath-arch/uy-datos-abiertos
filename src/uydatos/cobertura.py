"""Hasta qué período llegan los datos de una copia, con el mismo formato en todos los lectores.

La fecha de bajada no lo dice: una copia de hoy puede traer datos de hace dos años. Acá el período sale de las
filas ya leídas, sin otra descarga, y **es el de esa copia**, no el de todo lo que publica la fuente.

- Un período sin ningún valor no cuenta: una última fila vacía no es el último dato.
- El orden de las filas no importa.
- Se calcula sobre la copia entera, antes de filtrar: pedir 2020 no cambia hasta dónde llega el archivo.
- Lo que no se sabe se dice (`desconocido` o `no aplica`, con su `motivo`); no se completa con otra fecha.

Un lector que lo informa tiene una función `cobertura_temporal()` que recibe lo que devuelve su `leer()`.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any, Callable, Iterable, Optional, TypedDict

from uydatos.errores import DatosInvalidos


class CoberturaInvalida(DatosInvalidos):
    """Un período no tiene la forma de su granularidad."""


class Cobertura(TypedDict):
    """El rango de una copia. `desde`, `hasta` y `granularidad` son `None` si `estado` no es `disponible`.

    `tipo` es `observado` (algo que ya pasó o ya se publicó) o `prospectivo` (un vencimiento, un aviso): el
    `hasta` prospectivo no es un último dato. `parcial` dice si el último período está incompleto; `None` es que
    el lector no lo sabe. `motivo` explica un estado que no es `disponible` o aclara cómo leer el rango."""

    fuente: str
    granularidad: Optional[str]
    desde: Optional[str]
    hasta: Optional[str]
    estado: str
    motivo: Optional[str]
    tipo: Optional[str]
    parcial: Optional[bool]


TIPOS = ("observado", "prospectivo")


def _con_forma(patron: str) -> Callable[[Any], bool]:
    return lambda v: isinstance(v, str) and re.fullmatch(patron, v, re.ASCII) is not None


# Cada granularidad: qué período acepta y cómo se escribe. Un mes no lleva día: ponerle el 1 sería inventarlo.
GRANULARIDADES: dict[str, tuple[Callable[[Any], bool], Callable[[Any], str]]] = {
    "diaria": (lambda v: isinstance(v, date) and not isinstance(v, datetime), date.isoformat),
    "mensual": (_con_forma(r"\d{4}-(0[1-9]|1[0-2])"), str),
    "trimestral": (_con_forma(r"\d{4}-T[1-4]"), str),
    "anual": (lambda v: isinstance(v, int) and not isinstance(v, bool) and 1000 <= v <= 9999, str),
}


def calcular(
    fuente: str,
    granularidad: str,
    observaciones: Iterable[tuple[Any, Any]],
    *,
    tipo: str = "observado",
    parcial: Optional[bool] = None,
    motivo: Optional[str] = None,
    si_vacia: str = "la copia no trae ningún período con dato",
) -> Cobertura:
    """La cobertura de pares `(período, valor)`. Un `valor` en `None` no cuenta; un 0 sí.

    Una fila con varios valores se pasa como varios pares. Sin ningún dato, el estado es `desconocido` y el
    motivo es `si_vacia`. Un período con otra forma se rechaza, aunque su valor venga vacío."""
    if granularidad not in GRANULARIDADES:
        raise ValueError(f"granularidad {granularidad!r}; hay {sorted(GRANULARIDADES)}")
    if tipo not in TIPOS:
        raise ValueError(f"tipo {tipo!r}; hay {list(TIPOS)}")
    vale, texto = GRANULARIDADES[granularidad]
    con_dato = set()
    for periodo, valor in observaciones:
        if not vale(periodo):
            raise CoberturaInvalida(f"{fuente}: el período {periodo!r} no es de una serie {granularidad}")
        if valor is not None:
            con_dato.add(texto(periodo))
    if not con_dato:
        return desconocida(fuente, si_vacia)
    return {
        "fuente": fuente,
        "granularidad": granularidad,
        "desde": min(con_dato),
        "hasta": max(con_dato),
        "estado": "disponible",
        "motivo": motivo,
        "tipo": tipo,
        "parcial": parcial,
    }


def _sin_rango(fuente: str, estado: str, motivo: str) -> Cobertura:
    if not motivo.strip():
        raise ValueError(f"{estado}: hace falta el motivo")
    return {
        "fuente": fuente,
        "granularidad": None,
        "desde": None,
        "hasta": None,
        "estado": estado,
        "motivo": motivo,
        "tipo": None,
        "parcial": None,
    }


def desconocida(fuente: str, motivo: str) -> Cobertura:
    """Los datos son de un período, pero la copia no dice cuál."""
    return _sin_rango(fuente, "desconocido", motivo)


def no_aplica(fuente: str, motivo: str) -> Cobertura:
    """Los datos no forman una serie: una lista de lugares, una foto única."""
    return _sin_rango(fuente, "no aplica", motivo)
