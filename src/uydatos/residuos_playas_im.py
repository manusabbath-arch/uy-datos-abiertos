"""Residuos retirados de las playas de Montevideo, en kg por mes (Intendencia de Montevideo).

## 1. La fuente

Dataset `intendencia-montevideo-residuos-retirados-por-playa` del catálogo nacional, publicado por la
Intendencia en `ckan-data.montevideo.gub.uy`. Dos recursos, resueltos por catálogo y por nombre: el CSV
(`Residuos (en kg) retirados en playas`) y su metadato (`Metadatos: ...`, TXT). Mensual.

## 2. La medición (2026-12-18, hora de Montevideo)

CSV de 41.552 bytes, sha256 `d094b62f86b780f7e24e0e196f0f7820863588c174fe2c92f4bdc27acec3b9c1`, 1.162
filas, UTF-8 sin BOM, coma, LF. Columnas `fecha,playa,sector,kg_retirados`. 47 meses de 2023-01 a
2026-11, 25 «playas», de 23 a 27 filas por mes. Viene con el mes más reciente primero.

## 3. Las trampas

- **Hay tres (mes, playa) repetidos y no se suman.** `2026-10 PLAYA BUCEO` (38.299 y 39.645),
  `2025-03 PLAYA RAMIREZ` (38.329 y 29.243) y `2025-03 PLAYA BUCEO` (0 y 7.196). En los dos primeros,
  **uno de los valores es idéntico al del mes anterior de esa misma playa** (septiembre de Buceo
  38.299; febrero de Ramírez 38.329): parece una copia del mes previo que no se pisó. En el tercero
  una de las filas es un `0`. Sumar duplicaría. La regla: de un grupo repetido se descarta el valor
  que coincide con el del mes anterior; si eso no decide, el `0` cuando el otro no lo es; si tampoco,
  se rechaza. **Es una inferencia sobre estos tres casos, no una explicación de la Intendencia**; las
  filas descartadas se devuelven en `descartadas`.
- **`kg_retirados` es una estimación**: el metadato dice «peso en kg retirados (estimado por cantidad
  de bolsas)». Hay 194 ceros (Capurro 41 de 47 meses, Sector Explanada 30, Del Gas 27): un `0` es
  lo que reporta la fuente, y no se distingue «no se retiró nada» de «no se registró».
- **`sector` va por fila, no por playa**: Capurro y Del Gas figuran en `Este` y en `Oeste` según el
  mes, y `PLAYA HONDA` 2025-02 no trae sector (queda `None`).
- **Los 25 lugares no son 25 playas**: `PUNTA YEGUAS (GRANDE Y CHICA)` junta dos y
  `SECTOR EXPLANADA (EJIDO/MINAS)` no es una playa. Una playa puede faltar un mes (Explanada, 14 de 47).
- **Los nombres no coinciden con los del monitoreo de agua** (`playas_montevideo`): con `clave_playa`
  coinciden 17 de las 25. De las otras 8, dos son la misma playa con otro nombre (`DEL NACIONAL` y
  `LA ZABALA`), dos son **probables** (`PUERTITO DEL BUCEO` contra `Puerto Del Buceo`, `PUNTA YEGUAS
  (GRANDE Y CHICA)` contra `Punta Yeguas`) y cuatro no tienen punto de agua (Capurro, Del Gas, La
  Estacada, Sector Explanada). `clave_agua()` lo dice con `None`; los probables solo se unen si se pide.

## 4. El contrato

`mes` es el primer día del mes (`date`), `kg` un entero de 0 a 10.000.000 (medido: 0 a 127.138),
`sector` `Este`, `Oeste` o `None`. Rechaza con `ResiduosInvalido`: columnas distintas, fila con otro
ancho, mes ilegible, playa vacía, sector desconocido, kg no entero o fuera de rango, un repetido que
la regla no decide, y un archivo sin filas. Una línea sin mes se saltea y se cuenta.

## 5. La salida

`leer()` devuelve las filas ordenadas, `descartadas`, `sin_mes` y los extremos. `sello()` cierra con
la procedencia.

    python -m uydatos.residuos_playas_im bajar datos/residuos
    python -m uydatos.residuos_playas_im resumen datos/residuos/datos.csv
    python -m uydatos.residuos_playas_im playa datos/residuos/datos.csv Pocitos
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any, Optional, Sequence

from uydatos import catalogo, errores, procedencia, red, registro
from uydatos.errores import DatosInvalidos, legible
from uydatos.playas_montevideo import clave_playa

ACCIONES = catalogo.ACCIONES
DATASET = "intendencia-montevideo-residuos-retirados-por-playa"
CODIFICACION = "utf-8"
ROLES = ("datos", "metadatos")
EXTENSION = {"datos": "csv", "metadatos": "txt"}
COLUMNAS = ["fecha", "playa", "sector", "kg_retirados"]
SECTORES = ("Este", "Oeste")
KG_MAXIMO = 10_000_000

# Playa de este dataset (por `clave_playa`) -> playa del monitoreo de agua (por `clave_playa`).
IGUALES = {"del nacional": "del nacional (o frigonal)", "la zabala": "zabala"}
PROBABLES = {"puertito del buceo": "puerto del buceo", "punta yeguas (grande y chica)": "punta yeguas"}
SIN_PUNTO_DE_AGUA = ("capurro", "del gas", "la estacada", "sector explanada (ejido/minas)")

_MES = re.compile(r"^(\d{4})-(\d{2})$")


class ResiduosInvalido(DatosInvalidos):
    """Los residuos por playa no tienen la forma medida o un dato no cumple el contrato."""


def clave_agua(playa: str, *, probables: bool = False) -> Optional[str]:
    """La `clave_playa` de la playa equivalente en `playas_montevideo`, o `None` si no hay una segura.

    Con `probables=True` incluye las dos uniones que son una suposición (`PUERTITO DEL BUCEO`,
    `PUNTA YEGUAS (GRANDE Y CHICA)`). Las cuatro sin punto de agua dan siempre `None`.
    """
    k = clave_playa(playa)
    if k in IGUALES:
        return IGUALES[k]
    if probables and k in PROBABLES:
        return PROBABLES[k]
    if k in PROBABLES or k in SIN_PUNTO_DE_AGUA:
        return None
    return k


def _rol(recurso: dict) -> Optional[str]:
    nombre = (recurso.get("name") or "").strip().casefold()
    if nombre.startswith("metadatos"):
        return "metadatos"
    if nombre.startswith("residuos"):
        return "datos"
    return None


def recursos_vigentes() -> dict[str, dict]:
    """Los dos recursos del dataset, con lo que el catálogo declara de cada uno. **Sale a la red.**

    El rol sale del nombre del recurso. Uno desconocido se ignora; uno repetido o ausente se rechaza.
    """
    paquete = catalogo.accion("package_show", base=ACCIONES, id=DATASET)
    vigentes: dict[str, dict] = {}
    for r in paquete.get("resources") or []:
        rol = _rol(r)
        if rol is None:
            continue
        archivo = (r.get("url") or "").rsplit("/", 1)[-1]
        if rol in vigentes:
            raise ResiduosInvalido(
                f"{DATASET}: más de un recurso para {rol}: {vigentes[rol]['archivo']!r} y {archivo!r}"
            )
        vigentes[rol] = {
            "recurso": r.get("id") or "",
            "nombre": r.get("name") or "",
            "archivo": archivo,
            "url": r.get("url") or "",
            "bytes": r.get("size"),
            "modificado": r.get("last_modified") or r.get("metadata_modified") or "",
        }
    faltan = sorted(set(ROLES) - set(vigentes))
    if faltan:
        raise ResiduosInvalido(f"{DATASET}: no se encontró el recurso de {faltan}")
    return vigentes


def descargar(destino: Path) -> dict[str, Path]:
    """Baja el CSV y el metadato a `destino/<rol>.<csv|txt>`. **Sale a la red.** Sin URL fija."""
    destino = Path(destino)
    vigentes = recursos_vigentes()
    return {rol: red.bajar(vigentes[rol]["url"], destino / f"{rol}.{EXTENSION[rol]}") for rol in ROLES}


def _mes(texto: str, ruta: Path, n: int) -> date:
    m = _MES.match(texto)
    if not m:
        raise ResiduosInvalido(f"{ruta.name} fila {n}: mes ilegible {texto!r}; se esperaba AAAA-MM")
    try:
        return date(int(m[1]), int(m[2]), 1)
    except ValueError:
        raise ResiduosInvalido(f"{ruta.name} fila {n}: mes imposible {texto!r}") from None


def _mes_anterior(mes: date) -> date:
    return date(mes.year - 1, 12, 1) if mes.month == 1 else date(mes.year, mes.month - 1, 1)


def _resolver(grupo: list[dict], anteriores: list[int], ruta: Path) -> tuple[dict, list[dict]]:
    """De un grupo repetido, la fila que vale y las descartadas (ver «Las trampas»)."""
    por_regla = [f for f in grupo if f["kg"] not in anteriores]
    elegida = por_regla if len(por_regla) == 1 else None
    if elegida is None:
        distintos = [f for f in grupo if f["kg"] != 0]
        elegida = distintos if len(distintos) == 1 else None
    if elegida is None:
        valores = [f["kg"] for f in grupo]
        raise ResiduosInvalido(
            f"{ruta.name}: {grupo[0]['mes']:%Y-%m} {grupo[0]['playa']!r} repetido con {valores}, "
            "sin regla que lo decida"
        )
    return elegida[0], [f for f in grupo if f is not elegida[0]]


def leer(ruta: Path) -> dict:
    """Lee el CSV y devuelve una fila por (mes, playa), de la más vieja a la más nueva.

    Cada fila: `mes` (`date`, día 1), `playa` (como viene), `clave` (`clave_playa`), `sector`
    (`Este`, `Oeste` o `None`) y `kg` (`int`, estimado por cantidad de bolsas). `descartadas` trae las
    filas repetidas que la regla dejó afuera; `sin_mes` cuenta las líneas salteadas.
    """
    ruta = Path(ruta)
    if not ruta.is_file():
        raise ResiduosInvalido(f"{ruta}: el archivo no está en el disco")
    crudas: list[dict] = []
    sin_mes = 0
    with legible(ResiduosInvalido, ruta), ruta.open(encoding=CODIFICACION, newline="") as f:
        lector = csv.reader(f)
        try:
            encabezado = [c.replace("﻿", "").strip() for c in next(lector)]
        except StopIteration:
            raise ResiduosInvalido(f"{ruta.name}: archivo vacío") from None
        if encabezado != COLUMNAS:
            raise ResiduosInvalido(f"{ruta.name}: columnas inesperadas {encabezado}, se esperaban {COLUMNAS}")
        for n, c in enumerate(lector, start=2):
            if not c or not c[0].strip():
                sin_mes += 1
                continue
            if len(c) != len(COLUMNAS):
                raise ResiduosInvalido(f"{ruta.name} fila {n}: {len(c)} columnas, se esperaban {len(COLUMNAS)}")
            mes = _mes(c[0].strip(), ruta, n)
            playa = c[1].strip()
            if not playa:
                raise ResiduosInvalido(f"{ruta.name} fila {n}: fila con mes y sin playa")
            sector = c[2].strip()
            if sector and sector not in SECTORES:
                raise ResiduosInvalido(f"{ruta.name} fila {n}: sector desconocido {sector!r}; hay {list(SECTORES)}")
            kg = c[3].strip()
            if not (kg.isascii() and kg.isdigit()):
                raise ResiduosInvalido(f"{ruta.name} fila {n}: kg no entero {kg!r}")
            if int(kg) > KG_MAXIMO:
                raise ResiduosInvalido(f"{ruta.name} fila {n}: kg={kg} fuera de rango 0..{KG_MAXIMO}")
            crudas.append(
                {"mes": mes, "playa": playa, "clave": clave_playa(playa), "sector": sector or None, "kg": int(kg)}
            )
    if not crudas:
        raise ResiduosInvalido(f"{ruta.name}: archivo sin filas de datos")
    grupos: dict[tuple, list[dict]] = {}
    for x in crudas:
        grupos.setdefault((x["mes"], x["playa"]), []).append(x)
    filas, descartadas = [], []
    for (mes, playa), grupo in grupos.items():
        if len(grupo) == 1:
            filas.append(grupo[0])
            continue
        previos = [x["kg"] for x in grupos.get((_mes_anterior(mes), playa), [])]
        elegida, fuera = _resolver(grupo, previos, ruta)
        filas.append(elegida)
        descartadas.extend(fuera)
    filas.sort(key=lambda x: (x["mes"], x["playa"]))
    return {
        "filas": filas,
        "descartadas": descartadas,
        "sin_mes": sin_mes,
        "desde": filas[0]["mes"],
        "hasta": filas[-1]["mes"],
        "playas": sorted({x["playa"] for x in filas}),
    }


def _filas(serie: Any) -> list[dict]:
    return serie["filas"] if isinstance(serie, dict) and "filas" in serie else list(serie)


def _a_mes(valor: Any, nombre: str) -> Optional[date]:
    if valor is None:
        return None
    if isinstance(valor, date):
        return valor.replace(day=1)
    m = _MES.match(str(valor).strip()[:7])
    if not m:
        raise ResiduosInvalido(f"{nombre} {valor!r}: mes ilegible, se espera AAAA-MM")
    return date(int(m[1]), int(m[2]), 1)


def por_playa(serie: Any, playa: str, desde: Any = None, hasta: Any = None) -> list[dict]:
    """Las filas de una playa entre dos meses (incluidos). Compara por `clave_playa`.

    Una playa que no está en la serie se rechaza en vez de devolver una lista vacía.
    """
    filas = _filas(serie)
    clave = clave_playa(playa)
    conocidas = sorted({x["playa"] for x in filas})
    if clave not in {x["clave"] for x in filas}:
        raise ResiduosInvalido(f"playa desconocida {playa!r}; hay {conocidas}")
    inicio, fin = _a_mes(desde, "desde"), _a_mes(hasta, "hasta")
    if inicio is not None and fin is not None and inicio > fin:
        raise ResiduosInvalido(f"rango al revés: {inicio:%Y-%m} es posterior a {fin:%Y-%m}")
    return [
        x
        for x in filas
        if x["clave"] == clave and (inicio is None or x["mes"] >= inicio) and (fin is None or x["mes"] <= fin)
    ]


def total_mensual(serie: Any, mes: Any) -> dict:
    """El total de kg de un mes y cuántas playas lo componen. **Mezcla estimaciones**: ver `kg`."""
    m = _a_mes(mes, "mes")
    delmes = [x for x in _filas(serie) if x["mes"] == m]
    if not delmes:
        raise ResiduosInvalido(f"no hay filas para {m:%Y-%m}")
    return {"mes": m, "kg": sum(x["kg"] for x in delmes), "playas": len(delmes)}


def resumen(serie: Any) -> dict:
    """Cobertura, extremos y ceros. Los ceros se cuentan aparte: no se distingue «nada» de «sin registro»."""
    filas = _filas(serie)
    if not filas:
        raise ResiduosInvalido("resumen() necesita al menos una fila: la serie vino vacía")
    kg = [x["kg"] for x in filas]
    return {
        "filas": len(filas),
        "desde": min(x["mes"] for x in filas),
        "hasta": max(x["mes"] for x in filas),
        "meses": len({x["mes"] for x in filas}),
        "playas": len({x["playa"] for x in filas}),
        "ceros": sum(1 for k in kg if k == 0),
        "sin_sector": sum(1 for x in filas if x["sector"] is None),
        "min_kg": min(kg),
        "max_kg": max(kg),
    }


def origen() -> dict:
    """Quién publica el dataset y bajo qué licencia, para `sello(..., origen=origen())`. **Sale a la red.**"""
    return catalogo.origen(DATASET, base=ACCIONES)


def sello(
    rol: str, ruta: Path, filas: Any = None, *, url: Optional[str] = None, origen: Optional[dict] = None
) -> procedencia.Sello:
    """El sello de procedencia de una copia. Con `url` no sale a la red; sin `url` resuelve la vigente."""
    if rol not in ROLES:
        raise ResiduosInvalido(f"rol desconocido {rol!r}; hay {list(ROLES)}")
    if url is None:
        url = recursos_vigentes()[rol]["url"]
    if filas is not None and not isinstance(filas, int):
        filas = len(filas)
    return procedencia.sello(
        f"Intendencia de Montevideo — residuos retirados por playa ({rol})",
        ruta=Path(ruta),
        url=url,
        filas=filas,
        **(origen or {}),
    )


REGISTRO: registro.Fuente = {
    "lector": "residuos_playas_im",
    "tipo": "catalogo",
    "datasets": (DATASET,),
    "recurso": None,
    "medido": "2026-12-18",
    "trampa": (
        "Tres (mes, playa) repetidos que no se suman (uno copia el mes anterior), kg estimado por bolsas y "
        "8 de 25 nombres que no coinciden con el monitoreo de agua."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """El adaptador del informe semanal (`uydatos.verificar`): baja y valida el CSV."""
    ruta = descargar(d)["datos"]
    return {"ruta": ruta, **registro.forma(leer(ruta)["filas"])}


def _linea(x: dict) -> str:
    return f"{x['mes']:%Y-%m}  {x['playa']:<32} {x['sector'] or '—':<6} {x['kg']:>8} kg"


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.residuos_playas_im", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja el CSV y el metadato a una carpeta (sale a la red)")
    b.add_argument("destino", type=Path)
    r = sub.add_parser("resumen", help="cobertura, extremos y ceros de un datos.csv")
    r.add_argument("archivo", type=Path)
    p = sub.add_parser("playa", help="los meses de una playa, con rango opcional")
    p.add_argument("archivo", type=Path)
    p.add_argument("playa")
    p.add_argument("desde", nargs="?")
    p.add_argument("hasta", nargs="?")
    args = ap.parse_args(argv)
    try:
        if args.orden == "bajar":
            for rol, ruta in sorted(descargar(args.destino).items()):
                print(f"{rol:10} {ruta}")
            return 0
        leido = leer(args.archivo)
        if args.orden == "playa":
            for x in por_playa(leido, args.playa, args.desde, args.hasta):
                print(_linea(x))
        else:
            res = resumen(leido)
            print(
                f"{res['filas']} filas de {res['desde']:%Y-%m} a {res['hasta']:%Y-%m} · {res['meses']} meses · "
                f"{res['playas']} playas · {res['ceros']} ceros · {len(leido['descartadas'])} repetidas descartadas"
            )
            print(f"  kg por fila: min {res['min_kg']} · max {res['max_kg']} (estimado por bolsas)")
        return 0
    except (ResiduosInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(errores.correr(main))
