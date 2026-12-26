"""Espacios culturales de Montevideo (Intendencia de Montevideo): bibliotecas, museos, teatros, parques.

Fuente: dataset `intendencia-montevideo-espacios-culturales` del catalogo nacional, recurso CSV
«Espacios Culturales». Lo publica la Intendencia en `ckan-data.montevideo.gub.uy`; el catalogo solo
lo enlaza, y su URL cambia cuando el organismo vuelve a subir el archivo, asi que se le pregunta al
catalogo cual es la vigente (`catalogo.recursos`).

Medido el 2026-12-10 y otra vez el 2026-12-23, sobre el recurso modificado el 2026-12-08 (47.063 bytes,
sha256 b3de2ea3...; detalle en docs/2026-12-23-espacios-culturales.md):

- UTF-8 sin BOM, delimitador `,`, fin de linea CRLF, 11 columnas, **249 filas**, todas del mismo ancho.
- Latitud y Longitud nativas en grados decimales con punto, **sin un solo vacio** ni fila fuera de
  Montevideo (lat entre -35,1 y -34,7; lon entre -56,5 y -55,9). No hace falta convertir coordenadas.
- `Tipo de espacio`: Espacio descentralizado 183, Biblioteca 16, Escenarios populares carnaval 16,
  Museo 12, Teatro 9, Complejo cultural 3, Parque 5, Otro 5. **Los «espacios descentralizados» son
  casi tres de cada cuatro filas**: pedir «lo mas cercano» sin filtrar por tipo devuelve casi siempre
  uno de ellos, no una biblioteca ni un museo.
- `Municipio`: A, B, C, CH, D, E, F, G. No es un municipio de Montevideo a secas: es la letra.
- **No hay agenda ni horarios**: es donde esta cada espacio, no que pasa hoy. `Informacion` es texto
  libre y a veces una URL.
- No trae fecha de actualizacion por fila: la fecha del dato es la del recurso en el catalogo.
- **No declara licencia**, ni en el catalogo nacional ni en el de la Intendencia: `origen()` la devuelve `None`.

Contrato: las 11 columnas exactas, ancho constante, nombre y coordenadas presentes, y el punto dentro
de la caja de Montevideo. Una fila fuera de contrato **se rechaza con su numero**: una coordenada de
otro departamento pondria un teatro de Salto como «el mas cercano» sin dar error.

Uso:
    python -m uydatos.espacios_culturales bajar datos/espacios.csv
    python -m uydatos.espacios_culturales cerca datos/espacios.csv -34.9 -56.17 --tipo Biblioteca
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import Optional, Sequence

from uydatos import catalogo, errores, procedencia, red, registro
from uydatos.errores import DatosInvalidos, legible
from uydatos.limites import distancia_km

DATASET = "intendencia-montevideo-espacios-culturales"
NOMBRE_RECURSO = "Espacios Culturales"
NOMBRE_CSV = "espacios_culturales.csv"
CODIFICACION = "utf-8"

COLUMNAS = [
    "Tipo de espacio",
    "Gestión",
    "Nombre",
    "Dirección",
    "Teléfono",
    "Web",
    "Correo",
    "Información",
    "Municipio",
    "Latitud",
    "Longitud",
]
_CLAVES = ["tipo", "gestion", "nombre", "direccion", "telefono", "web", "correo", "informacion", "municipio"]

# Caja de Montevideo, con margen. Una coordenada fuera de ella es de otro lugar o esta mal cargada.
LAT_MIN, LAT_MAX = -35.1, -34.7
LON_MIN, LON_MAX = -56.5, -55.9

# Mas lejos que esto del punto pedido, "lo mas cercano" ya no informa nada.
MAX_KM = 30.0


class EspaciosInvalido(DatosInvalidos):
    """El archivo o la consulta no cumplen el contrato de la fuente."""


def _en_montevideo(lat: float, lon: float) -> bool:
    return LAT_MIN <= lat <= LAT_MAX and LON_MIN <= lon <= LON_MAX


def _numero(crudo: str, ruta: Path, fila: int, campo: str) -> float:
    try:
        return float(crudo.strip())
    except ValueError:
        raise EspaciosInvalido(
            f"{ruta.name} fila {fila}: {campo} {crudo!r} no es un numero; se esperaba grados decimales con punto"
        ) from None


def leer(ruta: Path) -> list[dict]:
    """Las filas del CSV como dicts (`tipo`, `nombre`, `direccion`, ..., `lat`, `lon`).

    Un campo vacio es `None`. Rechaza columnas distintas, filas de otro ancho, filas sin nombre o sin
    coordenadas y coordenadas fuera de Montevideo, siempre con el numero de fila (la 1 es la
    cabecera)."""
    ruta = Path(ruta)
    with legible(EspaciosInvalido, ruta), ruta.open(encoding=CODIFICACION, newline="") as f:
        lector = csv.reader(f)
        cabecera = next(lector, None)
        if cabecera != COLUMNAS:
            raise EspaciosInvalido(f"{ruta.name}: columnas {cabecera!r}; se esperaba {COLUMNAS!r}")
        filas: list[dict] = []
        for n, crudo in enumerate(lector, start=2):
            if not any(c.strip() for c in crudo):
                continue
            if len(crudo) != len(COLUMNAS):
                raise EspaciosInvalido(f"{ruta.name} fila {n}: {len(crudo)} campos; se esperaban {len(COLUMNAS)}")
            fila = {k: (v.strip() or None) for k, v in zip(_CLAVES, crudo[:9])}
            if not fila["nombre"] or not fila["tipo"]:
                raise EspaciosInvalido(f"{ruta.name} fila {n}: sin nombre o sin tipo de espacio")
            if not crudo[9].strip() or not crudo[10].strip():
                raise EspaciosInvalido(f"{ruta.name} fila {n}: {fila['nombre']!r} sin latitud o longitud")
            lat = _numero(crudo[9], ruta, n, "Latitud")
            lon = _numero(crudo[10], ruta, n, "Longitud")
            if not _en_montevideo(lat, lon):
                raise EspaciosInvalido(
                    f"{ruta.name} fila {n}: {fila['nombre']!r} en ({lat}, {lon}), fuera de Montevideo"
                )
            fila["lat"], fila["lon"] = lat, lon
            filas.append(fila)
    if not filas:
        raise EspaciosInvalido(f"{ruta.name}: sin filas de datos")
    return filas


def tipos(filas: list[dict]) -> list[str]:
    """Los tipos de espacio que hay, ordenados."""
    return sorted({f["tipo"] for f in filas})


def cerca_de(
    filas: list[dict],
    lat: float,
    lon: float,
    cantidad: int = 5,
    tipo: Optional[str] = None,
    max_km: float = MAX_KM,
) -> list[tuple[dict, float]]:
    """Los `cantidad` espacios mas cercanos a un punto, con la distancia en km, de menor a mayor.

    `tipo` filtra sin importar mayusculas. Rechaza un tipo que no existe (y dice cuales hay), un punto
    fuera de Montevideo, una cantidad menor a 1 y un resultado vacio por `max_km`."""
    if cantidad < 1:
        raise EspaciosInvalido(f"cantidad {cantidad}: tiene que ser 1 o mas")
    if not _en_montevideo(lat, lon):
        raise EspaciosInvalido(f"el punto ({lat}, {lon}) no es de Montevideo: esta capa solo cubre Montevideo")
    elegidas = filas
    if tipo is not None:
        elegidas = [f for f in filas if f["tipo"].casefold() == tipo.strip().casefold()]
        if not elegidas:
            raise EspaciosInvalido(f"tipo {tipo!r} sin espacios; los que hay: {', '.join(tipos(filas))}")
    ordenadas = sorted(((f, distancia_km(lat, lon, f["lat"], f["lon"])) for f in elegidas), key=lambda x: x[1])
    cercanas = [(f, km) for f, km in ordenadas[:cantidad] if km <= max_km]
    if not cercanas:
        raise EspaciosInvalido(f"ningun espacio a menos de {max_km:g} km de ({lat}, {lon})")
    return cercanas


def recurso_vigente() -> dict:
    """El recurso CSV vigente en el catalogo. **Sale a la red.** Rechaza si no hay exactamente uno."""
    candidatos = [
        r for r in catalogo.recursos(DATASET) if r["formato"] == "CSV" and r["nombre"].strip() == NOMBRE_RECURSO
    ]
    if len(candidatos) != 1:
        raise EspaciosInvalido(f"{DATASET}: {len(candidatos)} recursos CSV llamados {NOMBRE_RECURSO!r}; se esperaba 1")
    return candidatos[0]


def descargar(destino: Path) -> Path:
    """Baja el CSV vigente. **Sale a la red.** Son unos 47 KB."""
    return red.bajar(recurso_vigente()["url"], Path(destino))


def origen() -> dict:
    """Quién publica el dataset y bajo qué licencia, para `sello(..., origen=origen())`. **Sale a la red.**"""
    return catalogo.origen(DATASET)


def sello(ruta: Path, filas: Optional[list[dict]] = None, *, origen: Optional[dict] = None):
    """El sello de procedencia: fuente, fecha de la copia, sha256, bytes, filas y la URL vigente."""
    vigente = recurso_vigente()
    return procedencia.sello(
        "Intendencia de Montevideo - espacios culturales",
        ruta=Path(ruta),
        url=vigente["url"],
        filas=len(filas) if filas is not None else None,
        **(origen or {}),
    )


REGISTRO: registro.Fuente = {
    "lector": "espacios_culturales",
    "tipo": "catalogo",
    "datasets": (DATASET,),
    "recurso": NOMBRE_CSV,
    "medido": "2026-12-23",
    "trampa": (
        "183 de las 249 filas son espacios descentralizados: sin filtrar por tipo, lo más cercano casi nunca es una "
        "biblioteca o un museo; no trae agenda ni horarios y la fuente no declara licencia."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """El adaptador del informe semanal (`uydatos.verificar`): baja el CSV vigente y lo valida entero."""
    ruta = descargar(Path(d) / NOMBRE_CSV)
    return {"ruta": ruta, **registro.forma(leer(ruta))}


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.espacios_culturales", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar")
    b.add_argument("destino", type=Path)
    c = sub.add_parser("cerca", help="los espacios mas cercanos a un punto")
    c.add_argument("archivo", type=Path)
    c.add_argument("lat", type=float)
    c.add_argument("lon", type=float)
    c.add_argument("--tipo")
    c.add_argument("--cantidad", type=int, default=5)
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(f"bajado {descargar(args.destino)}")
        return 0
    for f, km in cerca_de(leer(args.archivo), args.lat, args.lon, args.cantidad, args.tipo):
        print(f"{km:6.2f} km  {f['tipo']:<28} {f['nombre']}  ({f['direccion'] or 'sin direccion'})")
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))
