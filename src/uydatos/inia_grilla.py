"""Balance hídrico de INIA-GRAS por grilla: IBH, ANR y PAD, por celda de 30 km, décadas y meses, desde 2000.

Tres datasets del catálogo, `inia-ibh-por-grilla`, `inia-anr-por-grilla` e `inia-pad-por-grilla`, con un CSV por
año. Son salidas de un modelo de balance hídrico diario para **una pastura en crecimiento** sobre 179 celdas de
unos 30 por 30 km, no mediciones en un campo. Medido el 09/12/2026 sobre los 81 archivos.

- **IBH** = evapotranspiración real sobre potencial por 100 (de 0 a 100; cuanto menor, más estrés hídrico).
- **ANR** = escurrimiento superficial más excesos de agua del suelo, en milímetros (de 0 a cientos).
- **PAD** = agua disponible en el suelo sobre la potencialmente disponible neta por 100 (de 0 a 100).

La fuente **no declara umbrales de sequía**: el lector no los inventa ni clasifica una celda como «en sequía».

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **Un recurso apunta al archivo de otra variable.** El recurso «ANR por grilla - 2022» baja
   `inia_gras_pad2022.csv`: una serie con la media de un PAD (70) donde el ANR de 2020, 2021 y 2023 promedia
   entre 12 y 22 mm. `descargar` busca el archivo por su nombre (`inia_gras_anr2022.csv`) y, como no existe,
   rechaza con el motivo en vez de servir el PAD como si fuera ANR.
2. **Un archivo puede venir vacío.** `inia_gras_ibh2003.csv` tiene la cabecera y cero filas. Se rechaza: no
   es «un año sin sequía».
3. **El formato cambia de un año a otro.** Hasta 2020 no hay columna `id` y las coordenadas van truncadas
   (`-57.0, -34.6667`); 2020 las trae con ocho decimales; desde 2021 hay `id` (0 a 178) y los centroides
   llevan 14 decimales (`-58.33350002765656`). Es la misma grilla de 179 celdas: se identifica cada celda por
   sus coordenadas redondeadas a dos decimales (el paso es 0,33), no por el `id`, que no existe antes de 2021.
4. **Las columnas son `AAAA_MMD` y no están en orden cronológico**: por cada mes vienen `1`, `2`, `3` y
   `0` (décadas y promedio del mes: `2026_011`, `2026_012`, `2026_013`, `2026_010`). La década 3 va del 21 al
   fin de mes, así que tiene 8 a 11 días; el promedio del mes (`0`) pondera por días (enero de 2025, celda 0:
   47,023 contra 47,026 de la media simple). Se exige que cada mes traiga las cuatro columnas, salvo el último
   mes del archivo: si viene con menos décadas (el mes en curso a medio publicar), se devuelve como parcial
   en `meses_parciales` y no se completa ni interpola. Un mes incompleto que no es el último se rechaza.
5. **El año en curso viene parcial**: 2026 trae enero a noviembre (44 columnas) en lugar de 12 meses, y el mes
   en curso puede aparecer con una sola década (`2026_121`).
6. **Los valores se validan por variable**: IBH y PAD entre 0 y 100 (con tolerancia de 0,01), ANR no negativo.
   Un `NaN`, un texto o un valor fuera de rango rechaza el archivo.

Uso:
    python -m uydatos.inia_grilla bajar ibh 2025 ibh_2025.csv
    python -m uydatos.inia_grilla ver ibh ibh_2025.csv 2025 -34.9 -56.2
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path
from typing import Optional, Sequence

from uydatos import errores, procedencia, red, registro
from uydatos.errores import DatosInvalidos

DATASETS = {
    "ibh": "inia-ibh-por-grilla",
    "anr": "inia-anr-por-grilla",
    "pad": "inia-pad-por-grilla",
}
UNIDADES = {"ibh": "% (ETR/ETP x 100)", "anr": "mm", "pad": "% (agua disponible / potencialmente disponible neta)"}
MAXIMO = {"ibh": 100.0, "pad": 100.0, "anr": None}
CELDAS = 179
PRIMER_ANIO = 2000
DISTANCIA_MAXIMA_KM = 40.0
_COLUMNA = re.compile(r"^(\d{4})_(0[1-9]|1[0-2])([0-3])$")
_TOLERANCIA = 0.01


class GrillaInvalida(DatosInvalidos):
    """El CSV no tiene la forma que el lector exige."""


def nombre_de_archivo(variable: str, anio: int) -> str:
    """El nombre del CSV de la variable y el año, tal como lo publica la fuente."""
    if variable not in DATASETS:
        raise GrillaInvalida(f"variable {variable!r}: se esperaba ibh, anr o pad")
    return f"inia_gras_{variable}{anio}.csv"


def _celda(lon: float, lat: float) -> tuple[float, float]:
    return round(lon, 2), round(lat, 2)


def leer(ruta: Path, variable: str, anio: int, celdas_esperadas: int = CELDAS) -> dict:
    """`{"variable", "anio", "unidad", "meses", "meses_parciales", "celdas": [{"lon", "lat", "id", "valores"}]}`.

    `valores` es `{"AAAA-MM": {"d1": x, "d2": x, "d3": x, "mes": x}}`. `id` es `None` antes de 2021.
    `meses_parciales` es `{"AAAA-MM": [columnas]}` con el último mes si vino incompleto; no está en `meses`
    ni en `valores` y no se completa.
    """
    if variable not in DATASETS:
        raise GrillaInvalida(f"variable {variable!r}: se esperaba ibh, anr o pad")
    ruta = Path(ruta)
    try:
        texto = ruta.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise GrillaInvalida(f"{ruta.name}: no es UTF-8") from None
    lineas = [x for x in texto.replace("\r\n", "\n").split("\n") if x.strip()]
    if not lineas:
        raise GrillaInvalida(f"{ruta.name}: archivo vacío")
    cabecera = [c.strip() for c in lineas[0].split(",")]
    for obligatoria in ("Longitud", "Latitud"):
        if obligatoria not in cabecera:
            raise GrillaInvalida(f"{ruta.name}: la cabecera no trae `{obligatoria}`: {cabecera[:5]}")
    if len(lineas) == 1:
        raise GrillaInvalida(f"{ruta.name}: trae la cabecera y cero filas: no es «un año sin datos de sequía»")
    posicion = {c: i for i, c in enumerate(cabecera)}
    columnas: dict[str, dict[str, int]] = {}
    for c in cabecera:
        if c in ("id", "Longitud", "Latitud"):
            continue
        m = _COLUMNA.match(c)
        if not m:
            raise GrillaInvalida(f"{ruta.name}: la columna {c!r} no es `AAAA_MMD`")
        if int(m.group(1)) != anio:
            raise GrillaInvalida(f"{ruta.name}: la columna {c} es del año {m.group(1)}, se pidió {anio}")
        mes = f"{m.group(1)}-{m.group(2)}"
        clave = "mes" if m.group(3) == "0" else f"d{m.group(3)}"
        if clave in columnas.setdefault(mes, {}):
            raise GrillaInvalida(f"{ruta.name}: la columna {c} está repetida")
        columnas[mes][clave] = posicion[c]
    if not columnas:
        raise GrillaInvalida(f"{ruta.name}: no trae ninguna columna de valores")
    meses_parciales: dict[str, list[str]] = {}
    ultimo = max(columnas)
    for mes in sorted(columnas):
        cols = columnas[mes]
        if set(cols) == {"d1", "d2", "d3", "mes"}:
            continue
        if mes != ultimo:
            raise GrillaInvalida(f"{ruta.name}: {mes} trae {sorted(cols)} y se esperaban d1, d2, d3 y mes")
        meses_parciales[mes] = sorted(cols)
        del columnas[mes]
    tope = MAXIMO[variable]
    celdas: list[dict] = []
    vistas: set[tuple[float, float]] = set()
    for n, linea in enumerate(lineas[1:], 2):
        campos = [c.strip() for c in linea.split(",")]
        donde = f"{ruta.name}: fila {n}"
        if len(campos) != len(cabecera):
            raise GrillaInvalida(f"{donde}: {len(campos)} campos y la cabecera tiene {len(cabecera)}")
        try:
            lon, lat = float(campos[posicion["Longitud"]]), float(campos[posicion["Latitud"]])
        except ValueError:
            raise GrillaInvalida(f"{donde}: coordenadas ilegibles") from None
        if not (-60 < lon < -52 and -36 < lat < -30):
            raise GrillaInvalida(f"{donde}: ({lat}, {lon}) cae fuera de Uruguay")
        clave = _celda(lon, lat)
        if clave in vistas:
            raise GrillaInvalida(f"{donde}: la celda {clave} aparece dos veces")
        vistas.add(clave)
        valores: dict[str, dict[str, float]] = {}
        for mes, cols in columnas.items():
            valores[mes] = {}
            for k, i in cols.items():
                try:
                    v = float(campos[i])
                except ValueError:
                    raise GrillaInvalida(f"{donde}: el valor {campos[i]!r} de {mes} {k} no es un número") from None
                if not math.isfinite(v) or v < -_TOLERANCIA or (tope is not None and v > tope + _TOLERANCIA):
                    raise GrillaInvalida(f"{donde}: {v} fuera de rango para {variable.upper()} ({mes} {k})")
                valores[mes][k] = v
        ident = campos[posicion["id"]] if "id" in posicion else None
        try:
            ident_num = int(ident) if ident not in (None, "") else None
        except ValueError:
            raise GrillaInvalida(f"{donde}: el id {ident!r} no es un número") from None
        celdas.append({"lon": lon, "lat": lat, "id": ident_num, "valores": valores})
    if len(celdas) != celdas_esperadas:
        raise GrillaInvalida(
            f"{ruta.name}: trae {len(celdas)} celdas y se esperaban {celdas_esperadas} (la grilla tiene {CELDAS})"
        )
    return {
        "variable": variable,
        "anio": anio,
        "unidad": UNIDADES[variable],
        "meses": sorted(columnas),
        "meses_parciales": meses_parciales,
        "celdas": celdas,
    }


def distancia_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * math.asin(math.sqrt(a))


def celda_mas_cercana(datos: dict, lat: float, lon: float) -> tuple[dict, float]:
    """La celda cuyo centroide está más cerca de un punto, con la distancia en km. Un punto a más de
    `DISTANCIA_MAXIMA_KM` de todo centroide (fuera del país) se rechaza."""
    if not (math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180):
        raise GrillaInvalida(f"({lat}, {lon}) no son coordenadas geográficas válidas")
    mejor = min(datos["celdas"], key=lambda c: distancia_km(lat, lon, c["lat"], c["lon"]))
    d = distancia_km(lat, lon, mejor["lat"], mejor["lon"])
    if d > DISTANCIA_MAXIMA_KM:
        raise GrillaInvalida(f"({lat}, {lon}) está a {d:.0f} km de la celda más cercana: fuera de la grilla de Uruguay")
    return mejor, d


def url_vigente(variable: str, anio: int) -> str:
    """La URL del CSV que el catálogo publica hoy, elegida por **el nombre del archivo**. **Sale a la red.**"""
    from uydatos.catalogo import recursos

    nombre = nombre_de_archivo(variable, anio)
    todos = recursos(DATASETS[variable])
    candidatos = [r["url"] for r in todos if r["url"].split("?")[0].rsplit("/", 1)[-1] == nombre]
    if len(candidatos) != 1:
        otros = sorted(
            {r["url"].rsplit("/", 1)[-1] for r in todos if str(anio) in r["url"] and r["url"].endswith(".csv")}
        )
        raise GrillaInvalida(
            f"{DATASETS[variable]}: {len(candidatos)} recursos con el archivo {nombre} "
            f"(hay {otros or 'ninguno de ese año'}): un recurso del catálogo puede apuntar al archivo de otra variable"
        )
    return candidatos[0]


def descargar(variable: str, anio: int, destino: Path, url: Optional[str] = None) -> Path:
    """Baja el CSV a `destino`. **Sale a la red.**"""
    if anio < PRIMER_ANIO:
        raise GrillaInvalida(f"año {anio}: la serie empieza en {PRIMER_ANIO}")
    return red.bajar(url or url_vigente(variable, anio), destino)


def origen(variable: str) -> dict:
    """Quién publica el dataset de `variable` y bajo qué licencia, para `sello(..., origen=...)`. **Sale a la red.**"""
    from uydatos import catalogo

    if variable not in DATASETS:
        raise GrillaInvalida(f"variable desconocida {variable!r}; hay {sorted(DATASETS)}")
    return catalogo.origen(DATASETS[variable])


def sello(
    ruta: Path, variable: str, anio: int, *, filas: Optional[int] = None, origen: Optional[dict] = None
) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello(
        f"INIA-GRAS, balance hídrico {variable.upper()} {anio}",
        ruta=Path(ruta),
        url=None,
        filas=filas,
        **(origen or {}),
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.inia_grilla", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja el CSV de una variable y un año (sale a la red)")
    b.add_argument("variable", choices=sorted(DATASETS))
    b.add_argument("anio", type=int)
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="los valores de la celda más cercana a un punto")
    v.add_argument("variable", choices=sorted(DATASETS))
    v.add_argument("archivo", type=Path)
    v.add_argument("anio", type=int)
    v.add_argument("lat", type=float)
    v.add_argument("lon", type=float)
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.variable, args.anio, args.destino))
        return 0
    try:
        datos = leer(args.archivo, args.variable, args.anio)
        celda, km = celda_mas_cercana(datos, args.lat, args.lon)
    except GrillaInvalida as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    titulo = f"{args.variable.upper()} {args.anio} ({datos['unidad']})"
    print(f"# {titulo}: celda ({celda['lat']:.3f}, {celda['lon']:.3f}) a {km:.0f} km")
    for mes in datos["meses"]:
        print(mes, {k: round(x, 1) for k, x in celda["valores"][mes].items()})
    for mes, columnas in datos["meses_parciales"].items():
        print(f"aviso: {mes} es parcial, trae {', '.join(columnas)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "inia_grilla",
    "tipo": "catalogo",
    "datasets": tuple(DATASETS.values()),
    "recurso": {d: nombre_de_archivo(v, 2025) for v, d in DATASETS.items()},
    "medido": "2026-12-09",
    "trampa": (
        "El recurso «ANR 2022» baja el archivo de PAD, el IBH de 2003 viene vacío, el formato (id, coordenadas) "
        "cambia entre años y las columnas no están en orden; son salidas de un modelo para una pastura, no "
        "mediciones, y la fuente no declara umbrales de sequía."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """Las celdas del IBH del último año cerrado: la grilla entera (179), no un archivo vacío."""
    anio = 2025
    ruta = descargar("ibh", anio, d / f"ibh_{anio}.csv")
    celdas = leer(ruta, "ibh", anio)["celdas"]
    return {"ruta": ruta, **registro.forma([{"lon": c["lon"], "lat": c["lat"]} for c in celdas])}
