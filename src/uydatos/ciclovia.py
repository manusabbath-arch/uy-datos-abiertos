"""Bicicletas por hora en una ciclovía de Montevideo: conteo automático con una cámara (Intendencia de Montevideo).

**Es un solo punto de conteo.** Sirve para ver la tendencia de esa ciclovía, no cuántas bicicletas hay en Montevideo.

## 1. La fuente

Dataset `intendencia-montevideo-conteo-ciclovia` del catálogo nacional, licencia `odc-uy`: una cámara fija en una
intersección, con un modelo que cuenta cada bicicleta que cruza una línea. **La ficha no dice qué intersección es.**
Hay un CSV por año, y el del año en curso se republica a diario. El archivo se elige por su nombre en el catálogo.

## 2. La medición (28/12/2026, 06:20, hora de Montevideo)

| Archivo | Bytes | Filas | Desde | Hasta | Días sin filas | Días completos |
|---|---|---|---|---|---|---|
| `conteo_ciclovia_2024.csv` | 62.672 | 3.223 | 2024-08-01 | 2024-12-31 | 10 | 121 |
| `conteo_ciclovia_2025.csv` | 135.008 | 6.966 | 2025-01-01 | 2025-12-31 | 51 | 235 |
| `conteo_ciclovia_2026.csv` | 164.339 | 8.338 | 2026-01-01 | 2026-12-27 | 6 | 334 |

ASCII, coma, LF. Los sha256 están en `docs/2026-12-28-ciclovia.md`.

## 3. Las trampas

1. **Es horario, no cada 5 minutos** como dice la ficha, y trae dos sentidos por fila.
2. **Un día sin filas no es un día sin bicicletas.** En 2025 faltan 51 días enteros y otros 79 tienen menos de 24 horas.
   `por_dia()` pone los días que faltan, con `None`, y no da total para un día incompleto.
3. **Hay ceros que parecen cortes de la cámara**: 217 horas entre las 7 y las 20 con 0 en los dos sentidos (118 en 2025,
   99 en 2026, ninguna en 2024), en franjas que promedian más de 70 bicicletas. La fuente no las marca. Se devuelven
   como vienen y se listan en `horas_dudosas`: un total diario que las incluya puede quedar corto.
4. **2024 empieza en agosto**: no se compara un año entero con 2025.

## 4. El contrato

`hora` de 0 a 23 y cada conteo entero de 0 a 10.000 (medido: hasta 662). Rechaza con `CicloviaInvalido` columnas
distintas, una fecha ilegible, una celda vacía, una hora repetida y un valor fuera de rango. No hay celdas vacías.

**Sin medir**: el huso horario. Los picos de las 8 y las 18 son los de la hora de Montevideo, pero la ficha no lo dice.

    python -m uydatos.ciclovia bajar datos/ciclovia_2026.csv --anio 2026
    python -m uydatos.ciclovia resumen datos/ciclovia_2026.csv
    python -m uydatos.ciclovia dias datos/ciclovia_2026.csv --formato csv
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from typing import Optional, Sequence

from uydatos import catalogo, errores, procedencia, red, registro, salida
from uydatos.errores import DatosInvalidos

DATASET = "intendencia-montevideo-conteo-ciclovia"
COLUMNAS = ["fecha", "hora", "hacia_ciudad_vieja", "hacia_tres_cruces"]
SENTIDOS = ("hacia_ciudad_vieja", "hacia_tres_cruces")
MAXIMO = 10_000
DE_DIA = range(7, 21)  # las horas en que un cero en los dos sentidos no es creíble
UN_PUNTO = "es un solo punto de conteo, no toda Montevideo"

_ARCHIVO = re.compile(r"conteo_ciclovia_([0-9]{4})\.csv")
_FECHA = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_ENTERO = re.compile(r"[0-9]{1,9}")


class CicloviaInvalido(DatosInvalidos):
    """El conteo de bicicletas no tiene la forma medida."""


def _entero(texto: str, donde: str, columna: str, maximo: int) -> int:
    if not texto:
        raise CicloviaInvalido(f"{donde}: {columna} vacío")
    if not _ENTERO.fullmatch(texto):
        raise CicloviaInvalido(f"{donde}: {columna}={texto!r} no es un entero")
    if int(texto) > maximo:
        raise CicloviaInvalido(f"{donde}: {columna}={texto} fuera de rango 0..{maximo}")
    return int(texto)


@errores.lectura(CicloviaInvalido)
def leer(ruta: Path) -> dict:
    """Las horas medidas de un archivo anual.

    `filas` (por fecha y hora) trae `fecha`, `hora`, `hacia_ciudad_vieja` y `hacia_tres_cruces`; una hora que
    falta no está. `horas_dudosas` lista las horas de 7 a 20 con cero en los dos sentidos."""
    ruta = Path(ruta)
    filas: list[dict] = []
    vistas: set[tuple[date, int]] = set()
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        lector = csv.reader(f)
        encabezado = [c.strip() for c in next(lector, [])]
        if encabezado != COLUMNAS:
            raise CicloviaInvalido(f"{ruta.name}: columnas inesperadas {encabezado}, se esperaban {COLUMNAS}")
        for n, celdas in enumerate(lector, start=2):
            if not celdas:
                continue
            donde = f"{ruta.name} fila {n}"
            if len(celdas) != len(COLUMNAS):
                raise CicloviaInvalido(f"{donde}: {len(celdas)} columnas, se esperaban {len(COLUMNAS)}")
            texto, hora, *conteos = (c.strip() for c in celdas)
            try:
                fecha = date.fromisoformat(texto) if _FECHA.fullmatch(texto) else None
            except ValueError:
                fecha = None
            if fecha is None:
                raise CicloviaInvalido(f"{donde}: fecha ilegible o imposible {texto!r}, se espera AAAA-MM-DD")
            fila = {"fecha": fecha, "hora": _entero(hora, donde, "hora", 23)}
            if (fecha, fila["hora"]) in vistas:
                raise CicloviaInvalido(f"{donde}: hora repetida, {fecha} a las {fila['hora']}")
            vistas.add((fecha, fila["hora"]))
            for sentido, c in zip(SENTIDOS, conteos):
                fila[sentido] = _entero(c, donde, sentido, MAXIMO)
            filas.append(fila)
    if not filas:
        raise CicloviaInvalido(f"{ruta.name}: archivo sin filas de datos")
    filas.sort(key=lambda x: (x["fecha"], x["hora"]))
    return {
        "filas": filas,
        "desde": filas[0]["fecha"],
        "hasta": filas[-1]["fecha"],
        "horas_dudosas": [{"fecha": x["fecha"], "hora": x["hora"]} for x in filas if _dudosa(x)],
    }


def _dudosa(fila: dict) -> bool:
    return fila["hora"] in DE_DIA and not any(fila[s] for s in SENTIDOS)


def por_dia(filas: list[dict]) -> list[dict]:
    """Un día por fila, **también los que no tienen ninguna medición**, de la primera fecha a la última.

    `horas` dice cuántas se midieron. Con menos de 24, los conteos y `total` son `None`: una suma parcial no se
    compara con un día entero. `horas_dudosas` cuenta las horas de día en cero que entraron en la suma."""
    if not filas:
        return []
    del_dia: dict[date, list[dict]] = defaultdict(list)
    for f in filas:
        del_dia[f["fecha"]].append(f)
    primero, ultimo = min(del_dia), max(del_dia)
    dias = []
    for i in range((ultimo - primero).days + 1):
        horas = del_dia.get(primero + timedelta(days=i), [])
        sumas = {s: sum(h[s] for h in horas) if len(horas) == 24 else None for s in SENTIDOS}
        dias.append(
            {
                "fecha": primero + timedelta(days=i),
                **sumas,
                "total": sum(h[s] for h in horas for s in SENTIDOS) if len(horas) == 24 else None,
                "horas": len(horas),
                "horas_dudosas": sum(map(_dudosa, horas)),
            }
        )
    return dias


def por_hora(filas: list[dict]) -> list[dict]:
    """El promedio de cada hora del día sobre los días en que se midió esa hora (`dias`)."""
    de_la_hora: dict[int, list[dict]] = defaultdict(list)
    for f in filas:
        de_la_hora[f["hora"]].append(f)
    return [
        {"hora": h, "dias": len(v), **{s: round(sum(x[s] for x in v) / len(v), 1) for s in SENTIDOS}}
        for h, v in sorted(de_la_hora.items())
    ]


def recursos_vigentes() -> dict[int, str]:
    """La URL del archivo de cada año, según el catálogo. **Sale a la red.**"""
    urls: dict[int, str] = {}
    for r in catalogo.accion("package_show", id=DATASET).get("resources") or []:
        m = _ARCHIVO.fullmatch((r.get("url") or "").split("?")[0].rsplit("/", 1)[-1])
        if not m:
            continue
        if int(m[1]) in urls:
            raise CicloviaInvalido(f"{DATASET}: más de un archivo para {m[1]}")
        urls[int(m[1])] = r["url"]
    if not urls:
        raise CicloviaInvalido(f"{DATASET}: ningún recurso se llama conteo_ciclovia_AAAA.csv")
    return urls


def descargar(destino: Path, anio: Optional[int] = None) -> Path:
    """Baja el archivo de un año; sin `anio`, el último publicado. **Sale a la red.**"""
    urls = recursos_vigentes()
    anio = max(urls) if anio is None else anio
    if anio not in urls:
        raise CicloviaInvalido(f"no hay conteo de {anio}; los años son {sorted(urls)}")
    return red.bajar(urls[anio], Path(destino))


def origen() -> dict:
    """Quién publica el dataset y bajo qué licencia, para `sello(..., origen=origen())`. **Sale a la red.**"""
    return catalogo.origen(DATASET)


def sello(
    ruta: Path, *, url: Optional[str] = None, filas: Optional[int] = None, origen: Optional[dict] = None
) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    fuente = "Intendencia de Montevideo, conteo automático de bicicletas en un punto"
    return procedencia.sello(fuente, ruta=Path(ruta), url=url, filas=filas, **(origen or {}))


def _texto(v: Optional[int]) -> str:
    return "sin dato" if v is None else str(v)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.ciclovia", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja el conteo de un año (por omisión, el último)")
    b.add_argument("destino", type=Path)
    b.add_argument("--anio", type=int)
    sub.add_parser("resumen", help="cobertura y promedio por hora").add_argument("archivo", type=Path)
    dias = sub.add_parser("dias", help="el total de cada día completo")
    dias.add_argument("archivo", type=Path)
    salida.opciones(dias)
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(f"bajado {descargar(args.destino, args.anio)}")
        return 0
    en_tabla = args.orden == "dias" and salida.pide_tabla(dias, args)
    d = leer(args.archivo)
    diario = por_dia(d["filas"])
    if en_tabla:
        nombres = {
            "hacia_ciudad_vieja": "hacia Ciudad Vieja",
            "hacia_tres_cruces": "hacia Tres Cruces",
            "total": "total",
            "horas": "horas medidas",
            "horas_dudosas": "horas dudosas",
        }
        t = salida.series({n: {x["fecha"]: x[c] for x in diario} for c, n in nombres.items()})
        copia = sello(args.archivo, filas=len(d["filas"]))
        como = "bicicletas por día; un día con menos de 24 horas medidas queda sin valor"
        print(UN_PUNTO, file=sys.stderr)
        salida.emitir(args, t, procedencia.transformado(copia, como), lector="ciclovia")
        return 0
    if args.orden == "dias":
        for x in diario:
            sentidos = " · ".join(f"{s.replace('_', ' ')} {_texto(x[s])}" for s in SENTIDOS)
            dudosas = f", {x['horas_dudosas']} dudosas" if x["horas_dudosas"] else ""
            print(f"{x['fecha']}  total {_texto(x['total'])} · {sentidos} ({x['horas']} horas{dudosas})")
        print(UN_PUNTO)
        return 0
    completos = sum(x["horas"] == 24 for x in diario)
    vacios = sum(x["horas"] == 0 for x in diario)
    print(f"{d['desde']} a {d['hasta']}: {len(diario)} días, {completos} completos y {vacios} sin ninguna medición")
    print(f"{len(d['horas_dudosas'])} horas de día en cero en los dos sentidos: pueden ser cortes de la cámara")
    print("promedio por hora (hacia Ciudad Vieja / hacia Tres Cruces):")
    for h in por_hora(d["filas"]):
        print(f"  {h['hora']:>2} h  {h['hacia_ciudad_vieja']:>6} / {h['hacia_tres_cruces']:>6}  ({h['dias']} días)")
    print(UN_PUNTO)
    return 0


REGISTRO: registro.Fuente = {
    "lector": "ciclovia",
    "tipo": "catalogo",
    "datasets": (DATASET,),
    "recurso": None,
    "medido": "2026-12-28",
    "trampa": (
        "Es un solo punto de conteo. Un día sin filas no es un día sin bicicletas, y hay horas de día en cero que "
        "parecen cortes de la cámara."
    ),
}


def verificar_fuente(d: Path) -> dict:
    ruta = descargar(d / "ciclovia.csv")
    return {"ruta": ruta, **registro.forma(leer(ruta)["filas"])}


if __name__ == "__main__":
    sys.exit(errores.correr(main))
