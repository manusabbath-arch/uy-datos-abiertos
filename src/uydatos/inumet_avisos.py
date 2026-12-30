"""Avisos meteorológicos vigentes de INUMET: lo que hay que mirar antes que el pronóstico.

`https://www.inumet.gub.uy/tiempo/avisos` es un JSON chico (una lista, un objeto por aviso) que el propio
sitio consume. No es un dataset del catálogo y no trae histórico: solo lo vigente. Medido el 09/12/2026
con un aviso (1.652 bytes, `cache-control: public, max-age=60`), el contrato real es este:

1. **El texto viene escapado dos veces.** El JSON trae `\\u0026nbsp;`, que decodificado es `&nbsp;`, que es
   un espacio de no separación. Sin `html.unescape` el cliente ve «&nbsp;Desde la tarde del miércoles 9».
2. **Cada párrafo empieza con ese espacio.** El aviso no trae lista de párrafos ni de zonas: es un solo
   texto donde `&nbsp;` hace de separador. Se parte ahí y se devuelve `parrafos`; el lector **no extrae
   zonas, umbrales ni colores**, porque la fuente no los declara como campo y deducirlos del texto sería
   inventar.
3. **`active` llega como texto** (`'1'`), no como booleano. Un valor que no sea `0`/`1`/booleano se rechaza.
4. **`due_date` es una fecha sin hora.** «Vence el 10/12» no dice a qué hora de ese día; la hora, si la hay,
   está en el texto. Un aviso con `due_date` anterior a hoy no es vigente aunque siga en el JSON.
5. **Una lista vacía es «sin avisos vigentes»**, no un error. Pero tampoco prueba calma: es lo que el
   sitio publica en ese momento, y el lector no puede distinguirlo de una caída silenciosa del feed.

El lector **rechaza en vez de arreglar**: algo que no es una lista de objetos con las cinco claves, una
fecha que no es ISO o un `active` raro. Una página de error de la CDN con código 200 no es JSON y se
rechaza con su comienzo, no se lee como «sin avisos».

Uso:
    python -m uydatos.inumet_avisos bajar datos/avisos.json
    python -m uydatos.inumet_avisos ver datos/avisos.json
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any, Optional, Sequence

from uydatos import errores, procedencia, red, registro
from uydatos.cobertura import Cobertura, calcular
from uydatos.errores import DatosInvalidos

URL = "https://www.inumet.gub.uy/tiempo/avisos"
CLAVES = ("date", "due_date", "title", "description", "active")

_ETIQUETAS = re.compile(r"<[^>]*>")
#: AAAA-MM-DD, con hora opcional; nada más después de la fecha
_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?$")


class AvisosInvalido(DatosInvalidos):
    """El JSON de avisos no tiene la forma que el lector exige."""


def _fecha(valor: Any, campo: str, n: int, ruta: Path) -> date:
    try:
        if not _FECHA.match(str(valor)):
            raise ValueError(valor)
        return date.fromisoformat(str(valor)[:10])
    except ValueError:
        raise AvisosInvalido(f"{ruta.name}: aviso {n}, `{campo}` {valor!r} no es una fecha AAAA-MM-DD") from None


def _activo(valor: Any, n: int, ruta: Path) -> bool:
    if valor in (True, 1, "1", "true", "True"):
        return True
    if valor in (False, 0, "0", "false", "False"):
        return False
    raise AvisosInvalido(f"{ruta.name}: aviso {n}, `active` {valor!r} no es 0 ni 1")


def _texto(valor: Any, campo: str, n: int, ruta: Path) -> str:
    if not isinstance(valor, str):
        raise AvisosInvalido(f"{ruta.name}: aviso {n}, `{campo}` no es texto ({type(valor).__name__})")
    return html.unescape(_ETIQUETAS.sub(" ", valor))


def leer(ruta: Path) -> list[dict]:
    """Los avisos del archivo: `emitido`, `vence`, `titulo`, `parrafos`, `texto` y `activo`.

    `texto` es el aviso entero con los espacios normalizados; `parrafos`, el mismo texto partido donde la fuente
    pone el espacio de no separación. No agrega ni deduce nada que el aviso no diga.
    """
    ruta = Path(ruta)
    crudo = ruta.read_bytes()
    try:
        datos = json.loads(crudo.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise AvisosInvalido(
            f"{ruta.name}: no es JSON (empieza con {crudo[:60]!r}); una página de error de la CDN llega con código 200"
        ) from None
    if not isinstance(datos, list):
        raise AvisosInvalido(f"{ruta.name}: se esperaba una lista de avisos y llegó {type(datos).__name__}")
    avisos = []
    for n, a in enumerate(datos, 1):
        if not isinstance(a, dict):
            raise AvisosInvalido(f"{ruta.name}: aviso {n} no es un objeto ({type(a).__name__})")
        faltan = [c for c in CLAVES if c not in a]
        if faltan:
            raise AvisosInvalido(f"{ruta.name}: aviso {n} sin {', '.join(faltan)}; trae {sorted(a)}")
        titulo = " ".join(_texto(a["title"], "title", n, ruta).split())
        bruto = _texto(a["description"], "description", n, ruta)
        # `&nbsp;` ya es U+00A0: separa los párrafos antes de colapsar los espacios.
        parrafos = [" ".join(p.split()) for p in bruto.split("\xa0") if p.strip()]
        avisos.append(
            {
                "emitido": _fecha(a["date"], "date", n, ruta),
                "vence": _fecha(a["due_date"], "due_date", n, ruta),
                "titulo": titulo,
                "parrafos": parrafos,
                "texto": " ".join(parrafos),
                "activo": _activo(a["active"], n, ruta),
            }
        )
    return avisos


def vigentes(avisos: Sequence[dict], hoy: date) -> list[dict]:
    """Los activos que todavía no vencieron: `vence` es una fecha sin hora y el día de vencimiento cuenta."""
    return [a for a in avisos if a["activo"] and a["vence"] >= hoy]


def descargar(destino: Path) -> Path:
    """Baja el JSON a `destino`. **Sale a la red.**"""
    return red.bajar(URL, destino)


def sello(ruta: Path, *, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello("INUMET, avisos meteorológicos vigentes", ruta=Path(ruta), url=URL, filas=filas)


def cobertura_temporal(avisos: Sequence[dict]) -> Cobertura:
    """De la primera emisión al último vencimiento de los avisos de `leer()`. Es prospectivo: no es un último dato."""
    return calcular(
        "INUMET, avisos meteorológicos vigentes",
        "diaria",
        ((a[campo], True) for a in avisos for campo in ("emitido", "vence")),
        tipo="prospectivo",
        motivo="de la primera emisión al último vencimiento, activos o no",
        si_vacia="el archivo no trae avisos",
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.inumet_avisos", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja los avisos vigentes (sale a la red)")
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="lista los avisos de un archivo")
    v.add_argument("archivo", type=Path)
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.destino))
        return 0
    try:
        avisos = leer(args.archivo)
    except AvisosInvalido as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    if not avisos:
        print("sin avisos en el archivo")
    for a in avisos:
        print(f"{a['emitido']} -> {a['vence']} {'activo' if a['activo'] else 'inactivo'}: {a['titulo']}")
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "inumet_avisos",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-09",
    "trampa": (
        "El texto viene escapado dos veces (`&nbsp;` hace de separador de párrafos), `active` es texto y "
        "`due_date` no trae hora. Una lista vacía no prueba calma: es lo que el sitio publica."
    ),
}


SIN_VERIFICAR = (
    "una lista vacía es legítima (sin avisos vigentes): `_forma` la rechazaría y el CI se pondría rojo por "
    "buen tiempo, un rojo del clima y no de la fuente. La forma la fija `tests/test_inumet_avisos.py`"
)
