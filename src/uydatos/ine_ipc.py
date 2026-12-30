"""Índice de Precios del Consumo del INE, total del país, mes por mes desde julio de 1937.

Es el XLSX «IPC gral y variaciones, base octubre 2022» que el INE publica en su sitio (`www5.ine.gub.uy`).
Se lee de ahí y no del catálogo nacional: los espejos del IPC en el catálogo llevan años congelados aunque
respondan 200. Medido el 09/12/2026: 1.073 meses seguidos, de 1937-07 a 2026-11.

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **La base es octubre de 2022 = 100 para toda la serie.** Los meses de 1937 valen 1,6e-7: son el mismo
   índice rebasado (cociente exacto con los precios de entonces), no un dato roto. Sirven para cocientes y
   no para leerse solos; por eso el lector devuelve la base que declara la hoja y se niega a leer una que
   no sea esa.
2. **La hoja no es una tabla limpia.** Trae un título de cinco líneas, dos encabezados, filas vacías antes y
   después de los datos y columnas de variaciones (mensual, del año, de 12 meses...). Se leen solo las filas
   cuya primera celda es una fecha.
3. **Una serie con un hueco no se completa.** Un mes que falta rompe cualquier cociente que lo cruce: se
   rechaza el archivo. Tampoco se acepta un mes repetido ni un índice que no sea positivo.
4. **La variación mensual que publica la hoja tiene que coincidir con la del índice.** Se compara hasta
   centésimas de punto; si no coincide, algo se corrió una fila y se rechaza.
5. **El IPC de un mes se publica a principios del mes siguiente**: el último mes del archivo es el último
   cerrado. No hay un valor «de hoy».

Uso:
    python -m uydatos.ine_ipc bajar ipc.xlsx
    python -m uydatos.ine_ipc ver ipc.xlsx 2026-01 2026-11
    python -m uydatos.ine_ipc ver ipc.xlsx 2026-01 2026-11 --formato csv  # todos los meses del rango
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional, Sequence

from uydatos import errores, hojas, procedencia, red, registro, salida
from uydatos.cobertura import Cobertura, calcular
from uydatos.errores import DatosInvalidos

URL = (
    "https://www5.ine.gub.uy/documents/Estad%C3%ADsticasecon%C3%B3micas/SERIES%20Y%20OTROS/IPC/"
    "Base%20Octubre%202022=100/IPC%20gral%20y%20variaciones_base%202022.xlsx"
)
BASE = "Octubre 2022 = 100"
_BASE = re.compile(r"^Base\s+Octubre\s+2022\s*=\s*100$", re.I)
TOLERANCIA_VARIACION = 0.01  # puntos porcentuales


class IpcInvalido(DatosInvalidos):
    """La planilla no tiene la forma que el lector exige."""


def _variacion(celda: object, donde: str) -> Optional[float]:
    """La variación publicada: `None` solo si la celda está vacía; otra cosa que no sea un número se rechaza."""
    if celda is None or celda == "":
        return None
    if isinstance(celda, bool) or not isinstance(celda, (int, float)) or not math.isfinite(celda):
        raise IpcInvalido(f"{donde}: la variación {celda!r} no es un número")
    return float(celda)


def leer(ruta: Path) -> dict:
    """`{"base": ..., "indice": {"AAAA-MM": número}, "variacion_mensual": {"AAAA-MM": % o None}}`."""
    ruta = Path(ruta)
    try:
        filas = hojas.leer(ruta)
    except hojas.HojasInvalido as e:
        raise IpcInvalido(str(e)) from None
    base = next(
        (str(f[0]).strip() for f in filas[:10] if f and f[0] and str(f[0]).strip().lower().startswith("base")), None
    )
    if base is None or not _BASE.match(base):
        raise IpcInvalido(f"{ruta.name}: la base declarada es {base!r}, se esperaba «Base {BASE}»")
    indice: dict[str, float] = {}
    variacion: dict[str, Optional[float]] = {}
    for n, f in enumerate(filas, 1):
        if not f or not isinstance(f[0], datetime):
            continue
        clave = f"{f[0].year}-{f[0].month:02d}"
        if f[0].day != 1:
            raise IpcInvalido(f"{ruta.name}: fila {n}, {f[0]:%Y-%m-%d} no es un primero de mes")
        if clave in indice:
            raise IpcInvalido(f"{ruta.name}: {clave} aparece dos veces")
        valor = f[1] if len(f) > 1 else None
        if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor) or not valor > 0:
            raise IpcInvalido(f"{ruta.name}: {clave}, índice {valor!r} no es un número positivo")
        indice[clave] = float(valor)
        publicado = f[2] if len(f) > 2 else None
        variacion[clave] = _variacion(publicado, f"{ruta.name}: {clave}")
    if len(indice) < 24:
        raise IpcInvalido(f"{ruta.name}: trae {len(indice)} meses, no es la serie del IPC")
    meses = sorted(indice)
    a, m = map(int, meses[0].split("-"))
    for clave in meses:
        if clave != f"{a}-{m:02d}":
            raise IpcInvalido(f"{ruta.name}: falta {a}-{m:02d} antes de {clave}: un mes que falta rompe los cocientes")
        a, m = a + (m == 12), m % 12 + 1
    previo = None
    for clave in meses:
        if previo is not None and variacion[clave] is not None:
            calculada = (indice[clave] / indice[previo] - 1) * 100
            if abs(calculada - variacion[clave]) > TOLERANCIA_VARIACION:
                raise IpcInvalido(
                    f"{ruta.name}: {clave}, la variación publicada {variacion[clave]:.2f}% no coincide con la del "
                    f"índice ({calculada:.2f}%)"
                )
        previo = clave
    return {"base": BASE, "indice": indice, "variacion_mensual": variacion}


def cociente(indice: dict[str, float], hasta: str, desde: str) -> float:
    """`indice[hasta] / indice[desde]`. Un mes fuera de la serie se rechaza, no se estima."""
    for mes in (hasta, desde):
        if mes not in indice:
            raise IpcInvalido(f"el IPC no tiene {mes} (va de {min(indice)} a {max(indice)})")
    return indice[hasta] / indice[desde]


def descargar(destino: Path) -> Path:
    """Baja la planilla a `destino`. **Sale a la red.**"""
    return red.bajar(URL, destino)


_FUENTE = "INE, IPC del total del país"


def sello(ruta: Path, *, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello(_FUENTE, ruta=Path(ruta), url=URL, filas=filas)


def cobertura_temporal(datos: dict) -> Cobertura:
    """Hasta qué mes llega el índice de `leer()`."""
    return calcular(_FUENTE, "mensual", datos["indice"].items())


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.ine_ipc", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la planilla del IPC (sale a la red)")
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="el índice y su cociente entre dos meses de un archivo")
    v.add_argument("archivo", type=Path)
    v.add_argument("desde")
    v.add_argument("hasta")
    salida.opciones(v)
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.destino))
        return 0
    en_tabla = salida.pide_tabla(v, args)
    try:
        d = leer(args.archivo)
        c = cociente(d["indice"], args.hasta, args.desde)
    except IpcInvalido as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    if en_tabla:
        desde, hasta = sorted((args.desde, args.hasta))
        rango = {m: x for m, x in d["indice"].items() if desde <= m <= hasta}
        t = salida.series({f"IPC, {d['base']}": rango}, fecha="mes")
        salida.emitir(
            args, t, sello(args.archivo, filas=len(d["indice"])), lector="ine_ipc", cobertura=cobertura_temporal(d)
        )
        return 0
    meses = sorted(d["indice"])
    print(f"# base {d['base']}, {len(meses)} meses, {meses[0]} a {meses[-1]}")
    print(f"{args.desde}: {d['indice'][args.desde]}  {args.hasta}: {d['indice'][args.hasta]}  cociente {c:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "ine_ipc",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-09",
    "trampa": (
        "Base octubre 2022 = 100 para toda la serie (1937 vale 1,6e-7); la hoja no es una tabla limpia y un "
        "mes que falta rompe los cocientes. Los espejos del catálogo llevan años congelados."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """Los meses del IPC: más de mil desde 1937. Un mes que falta rechaza la lectura entera."""
    ruta = descargar(d / "ipc.xlsx")
    datos = leer(ruta)
    return {"ruta": ruta, **registro.serie(datos["indice"])}
