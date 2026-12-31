"""Interconsultas del primer nivel de atención de la Intendencia de Montevideo, por policlínica y mes.

Dataset `intendencia-montevideo-interconsultas` del catálogo nacional, publicado en
`ckan-data.montevideo.gub.uy`. Cada año es un CSV cuyo nombre en el catálogo es
`Interconsultas - AAAA`. El archivo se resuelve por ese nombre, no por una URL fija.

La medición de las filas está en el issue #225 (2026-12-28). Desde este entorno, el 2026-12-31,
`ckan-data.montevideo.gub.uy` no contestó: `curl` al CSV de 2026, 20 s, código 000, exit 28.
No hay sha256 ni línea de base de una copia bajada acá. `SIN_VERIFICAR` lo deja fuera del
control de los lunes hasta que alguien lo baje.

La trampa, tal como la registra el issue (no re-medida acá)
-----------------------------------------------------------
2023-03-01, `Jose P. Varela`: `asistidas=9`, `derivaciones=13`, `resueltas=-4`,
`resolutividad=-44`. La suma cierra (13 + -4 = 9) pero hay un negativo. La fila se conserva
y queda `inconsistente=True`. No se corrige el número.

Contrato
--------
Cada fila: `fecha` (date, primer día del mes), `ua` (str), `asistidas`, `derivaciones`,
`resueltas` y `resolutividad` (int, el porcentaje que publica la fuente, no uno recalculado),
`inconsistente` (bool). Es inconsistente si algún conteo es negativo o si
`asistidas != derivaciones + resueltas`. Eso no rechaza el archivo. Sí se rechaza un
encabezado distinto, un número que no es un entero, una fecha ilegible, un `ua` vacío,
un duplicado `(fecha, ua)` o un archivo sin filas.

Uso:
    python -m uydatos.interconsultas_im bajar datos/interconsultas
    python -m uydatos.interconsultas_im resumen datos/interconsultas/interconsultas_2026.csv
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from datetime import date
from pathlib import Path
from typing import Optional, Sequence

from uydatos import catalogo, errores, procedencia, red, registro
from uydatos.errores import DatosInvalidos

DATASET = "intendencia-montevideo-interconsultas"
_FUENTE = "Intendencia de Montevideo, interconsultas del primer nivel"
COLUMNAS = ["fecha", "ua", "asistidas", "derivaciones", "resueltas", "resolutividad"]
_CONTEOS = ("asistidas", "derivaciones", "resueltas")
_NOMBRE = re.compile(r"^Interconsultas - (\d{4})$")
_ENTERO = re.compile(r"-?[0-9]{1,9}")


class InterconsultasInvalido(DatosInvalidos):
    """El CSV de interconsultas no cumple el contrato de la fuente."""


def _entero(texto: str, ruta: Path, fila: int, columna: str) -> int:
    if _ENTERO.fullmatch(texto) is None:
        raise InterconsultasInvalido(f"{ruta}: fila {fila}, {columna}={texto!r} no es un entero")
    return int(texto)


def leer(ruta: Path) -> list[dict]:
    """Lee un CSV de un año. No sale a la red."""
    ruta = Path(ruta)
    with errores.legible(InterconsultasInvalido, ruta):
        texto = ruta.read_text(encoding="utf-8")
        filas_csv = list(csv.reader(texto.splitlines()))
        if not filas_csv:
            raise InterconsultasInvalido(f"{ruta}: archivo vacío")
        encabezado = [c.replace("\ufeff", "").strip() for c in filas_csv[0]]
        if encabezado != COLUMNAS:
            raise InterconsultasInvalido(f"{ruta}: encabezado {encabezado}, se esperaba {COLUMNAS}")
        vistos: set[tuple[date, str]] = set()
        filas: list[dict] = []
        for n, campos in enumerate(filas_csv[1:], start=2):
            if len(campos) != len(COLUMNAS):
                raise InterconsultasInvalido(
                    f"{ruta}: fila {n} tiene {len(campos)} campos, se esperaban {len(COLUMNAS)}"
                )
            crudo = dict(zip(COLUMNAS, (c.strip() for c in campos)))
            try:
                cuando = date.fromisoformat(crudo["fecha"])
            except ValueError as e:
                raise InterconsultasInvalido(f"{ruta}: fila {n}, fecha={crudo['fecha']!r}") from e
            ua = crudo["ua"]
            if not ua:
                raise InterconsultasInvalido(f"{ruta}: fila {n} sin ua")
            if (cuando, ua) in vistos:
                raise InterconsultasInvalido(f"{ruta}: duplicado {cuando.isoformat()} {ua}")
            vistos.add((cuando, ua))
            conteos = {k: _entero(crudo[k], ruta, n, k) for k in _CONTEOS}
            resolutividad = _entero(crudo["resolutividad"], ruta, n, "resolutividad")
            inconsistente = any(v < 0 for v in conteos.values()) or conteos["asistidas"] != (
                conteos["derivaciones"] + conteos["resueltas"]
            )
            filas.append(
                {
                    "fecha": cuando,
                    "ua": ua,
                    **conteos,
                    "resolutividad": resolutividad,
                    "inconsistente": inconsistente,
                }
            )
        if not filas:
            raise InterconsultasInvalido(f"{ruta}: archivo sin filas de datos")
        return filas


def recursos_anuales(recursos: list[dict]) -> list[dict]:
    """Los recursos llamados `Interconsultas - AAAA`, uno por año, del más viejo al más nuevo."""
    por_anio: dict[int, dict] = {}
    for recurso in recursos:
        encontrado = _NOMBRE.fullmatch((recurso.get("nombre") or "").strip())
        if not encontrado:
            continue
        anio = int(encontrado.group(1))
        if anio in por_anio:
            raise InterconsultasInvalido(f"{DATASET}: dos recursos para {anio}")
        if not recurso.get("url"):
            raise InterconsultasInvalido(f"{DATASET}: el recurso de {anio} no trae url")
        por_anio[anio] = {"anio": anio, "nombre": recurso["nombre"], "url": recurso["url"]}
    if not por_anio:
        raise InterconsultasInvalido(f"{DATASET}: ningún recurso llamado 'Interconsultas - AAAA'")
    return [por_anio[anio] for anio in sorted(por_anio)]


def descargar(directorio: Path) -> list[Path]:
    """Baja un CSV por año a `directorio`. **Sale a la red.**"""
    directorio = Path(directorio)
    directorio.mkdir(parents=True, exist_ok=True)
    rutas = []
    for recurso in recursos_anuales(catalogo.recursos(DATASET)):
        rutas.append(red.bajar(recurso["url"], directorio / f"interconsultas_{recurso['anio']}.csv"))
    return rutas


def resumen(filas: list[dict]) -> dict:
    """Filas, policlínicas, rango de meses y cuántas filas quedaron marcadas."""
    if not filas:
        raise InterconsultasInvalido("resumen() necesita al menos una fila")
    fechas = sorted({f["fecha"] for f in filas})
    return {
        "filas": len(filas),
        "inconsistentes": sum(1 for f in filas if f["inconsistente"]),
        "desde": fechas[0].isoformat(),
        "hasta": fechas[-1].isoformat(),
        "ua": sorted({f["ua"] for f in filas}),
    }


def sello(
    ruta: Path, *, url: Optional[str] = None, filas: Optional[int] = None, origen: Optional[dict] = None
) -> procedencia.Sello:
    """El sello de una copia. No consulta la licencia por su cuenta."""
    return procedencia.sello(_FUENTE, ruta=Path(ruta), url=url, filas=filas, **(origen or {}))


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.interconsultas_im", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar")
    b.add_argument("directorio", type=Path)
    r = sub.add_parser("resumen")
    r.add_argument("archivo", type=Path, nargs="+")
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        for ruta in descargar(args.directorio):
            print(f"bajado {ruta}")
        return 0
    filas: list[dict] = []
    vistos: set[tuple[date, str]] = set()
    for archivo in args.archivo:
        for fila in leer(archivo):
            clave = (fila["fecha"], fila["ua"])
            if clave in vistos:
                raise InterconsultasInvalido(f"duplicado {clave[0].isoformat()} {clave[1]}")
            vistos.add(clave)
            filas.append(fila)
    r_ = resumen(filas)
    print(f"{r_['filas']} filas, {r_['inconsistentes']} inconsistentes, {r_['desde']} a {r_['hasta']}")
    print(f"ua: {', '.join(r_['ua'])}")
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "interconsultas_im",
    "tipo": "catalogo",
    "datasets": (DATASET,),
    "recurso": None,
    "medido": "2026-12-31",
    "trampa": (
        "2023-03-01, Jose P. Varela: resueltas=-4 con asistidas=9 (la suma cierra y la fila se "
        "conserva marcada). El nombre del recurso es 'Interconsultas - AAAA', no el del archivo."
    ),
}

SIN_VERIFICAR = (
    "el 2026-12-31, desde este entorno, ckan-data.montevideo.gub.uy no contestó "
    "(curl al CSV de 2026, 20 s, código 000, exit 28; issue #225). Sin línea de base hasta bajarlo."
)
