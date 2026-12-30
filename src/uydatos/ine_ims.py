"""Índice Medio de Salarios (IMS) del INE, general, mes por mes desde enero de 1968.

Es el `.xls` «IMS C1 Gral emp M B08» del sitio del INE (`www5.ine.gub.uy`), base julio 2008 = 100. Medido el
09/12/2026: 706 meses seguidos, de 1968-01 a 2026-10. Es el índice de salarios **nominales**: no descuenta la
inflación (el real es otra planilla, IMSR).

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **Es un `.xls` y las fechas llegan como números seriales de Excel** (`24838.0` es 1968-01-01), no como
   fechas. Leerlas como texto o como `datetime` falla o, peor, da el año equivocado. Se convierten con el
   sistema de 1900 y se rechaza un serial que no sea un primero de mes.
2. **La base es julio 2008 = 100 para toda la serie.** Los meses de 1968 valen 0,00016: es el mismo índice
   rebasado, sirve para cocientes y no para leerse solo. Se rechaza una hoja con otra base.
3. **La precisión cambia al final de la serie**: los meses viejos traen todos los decimales
   (`0.90084953532128`) y los últimos vienen redondeados (`533.15`, variación `0.1`). La variación publicada se
   compara con la del índice con una tolerancia de dos centésimas de punto, por esa razón.
4. **Una variación publicada viene como texto.** La de febrero de 2000 es la cadena `'-0,02'` (con coma decimal) y
   no el número `-0.02` de las demás. Se lee como número y se verifica igual contra el índice; cualquier otro texto en
   esa columna rechaza el archivo.
5. **Un mes que falta rompe los cocientes**: se rechaza el archivo. Tampoco se acepta un mes repetido o un
   índice no positivo.
6. **El último mes es el último cerrado**: el IMS de un mes se publica semanas después.

Uso:
    python -m uydatos.ine_ims bajar ims.xls
    python -m uydatos.ine_ims ver ims.xls 2025-10 2026-10
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Optional, Sequence

from uydatos import errores, hojas, procedencia, red, registro
from uydatos.cobertura import Cobertura, calcular
from uydatos.errores import DatosInvalidos

URL = (
    "https://www5.ine.gub.uy/documents/Estad%C3%ADsticasecon%C3%B3micas/SERIES%20Y%20OTROS/IMS/"
    "Base%20Julio%202008=100/IMS%20C1%20Gral%20emp%20M%20B08.xls"
)
BASE = "Julio 2008 = 100"
_BASE = re.compile(r"^Base\s+Julio\s+2008\s*=\s*100$", re.I)
TOLERANCIA_VARIACION = 0.02  # puntos porcentuales (los últimos meses vienen redondeados)
_ORIGEN_EXCEL = date(1899, 12, 30)
_COMA = re.compile(r"^-?\d+,\d+$")


class ImsInvalido(DatosInvalidos):
    """La planilla no tiene la forma que el lector exige."""


def _fecha(serial: float) -> date:
    try:
        dias = int(serial)
        fecha = _ORIGEN_EXCEL + timedelta(days=dias)
    except (OverflowError, ValueError):
        raise ImsInvalido(f"el serial de fecha {serial!r} no es una fecha") from None
    if serial != dias:
        raise ImsInvalido(f"el serial de fecha {serial!r} no es un día entero")
    return fecha


def _variacion(celda: object, donde: str) -> Optional[float]:
    """La variación publicada: `None` solo si la celda está vacía; otra cosa que no sea un número se rechaza."""
    if celda is None or celda == "":
        return None
    if isinstance(celda, str) and _COMA.match(celda.strip()):
        return float(celda.strip().replace(",", "."))  # una celda de febrero de 2000: «-0,02» como texto
    if isinstance(celda, bool) or not isinstance(celda, (int, float)) or not math.isfinite(celda):
        raise ImsInvalido(f"{donde}: la variación {celda!r} no es un número")
    return float(celda)


def leer(ruta: Path) -> dict:
    """`{"base", "indice": {"AAAA-MM": número}, "variacion_mensual": {"AAAA-MM": % o None}}`."""
    ruta = Path(ruta)
    try:
        filas = hojas.leer(ruta)
    except hojas.HojasInvalido as e:
        raise ImsInvalido(str(e)) from None
    base = next((str(f[0]).strip() for f in filas[:10] if f and str(f[0]).strip().lower().startswith("base")), None)
    if base is None or not _BASE.match(base):
        raise ImsInvalido(f"{ruta.name}: la base declarada es {base!r}, se esperaba «Base {BASE}»")
    indice: dict[str, float] = {}
    variacion: dict[str, Optional[float]] = {}
    for n, f in enumerate(filas, 1):
        if not f or isinstance(f[0], bool) or not isinstance(f[0], (int, float)):
            continue
        d = _fecha(float(f[0]))
        if d.day != 1:
            raise ImsInvalido(f"{ruta.name}: fila {n}, {d} no es un primero de mes")
        clave = f"{d.year}-{d.month:02d}"
        if clave in indice:
            raise ImsInvalido(f"{ruta.name}: {clave} aparece dos veces")
        valor = f[1] if len(f) > 1 else None
        if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor) or not valor > 0:
            raise ImsInvalido(f"{ruta.name}: {clave}, índice {valor!r} no es un número positivo")
        indice[clave] = float(valor)
        v = f[2] if len(f) > 2 else None
        variacion[clave] = _variacion(v, f"{ruta.name}: {clave}")
    if len(indice) < 24:
        raise ImsInvalido(f"{ruta.name}: trae {len(indice)} meses, no es la serie del IMS")
    meses = sorted(indice)
    a, m = map(int, meses[0].split("-"))
    for clave in meses:
        if clave != f"{a}-{m:02d}":
            raise ImsInvalido(f"{ruta.name}: falta {a}-{m:02d} antes de {clave}: un mes que falta rompe los cocientes")
        a, m = a + (m == 12), m % 12 + 1
    previo = None
    for clave in meses:
        if previo is not None and variacion[clave] is not None:
            calculada = (indice[clave] / indice[previo] - 1) * 100
            if abs(calculada - variacion[clave]) > TOLERANCIA_VARIACION:
                raise ImsInvalido(
                    f"{ruta.name}: {clave}, la variación publicada {variacion[clave]:.2f}% no coincide con la del "
                    f"índice ({calculada:.2f}%)"
                )
        previo = clave
    return {"base": BASE, "indice": indice, "variacion_mensual": variacion}


def cociente(indice: dict[str, float], hasta: str, desde: str) -> float:
    """`indice[hasta] / indice[desde]`. Un mes fuera de la serie se rechaza, no se estima."""
    for mes in (hasta, desde):
        if mes not in indice:
            raise ImsInvalido(f"el IMS no tiene {mes} (va de {min(indice)} a {max(indice)})")
    return indice[hasta] / indice[desde]


def descargar(destino: Path) -> Path:
    """Baja la planilla a `destino`. **Sale a la red.**"""
    return red.bajar(URL, destino)


_FUENTE = "INE, Índice Medio de Salarios"


def sello(ruta: Path, *, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello(_FUENTE, ruta=Path(ruta), url=URL, filas=filas)


def cobertura_temporal(datos: dict) -> Cobertura:
    """Hasta qué mes llega el índice de `leer()`."""
    return calcular(_FUENTE, "mensual", datos["indice"].items())


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.ine_ims", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la planilla del IMS (sale a la red)")
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="el índice y su cociente entre dos meses de un archivo")
    v.add_argument("archivo", type=Path)
    v.add_argument("desde")
    v.add_argument("hasta")
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.destino))
        return 0
    try:
        d = leer(args.archivo)
        c = cociente(d["indice"], args.hasta, args.desde)
    except ImsInvalido as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    meses = sorted(d["indice"])
    print(f"# base {d['base']}, {len(meses)} meses, {meses[0]} a {meses[-1]}")
    print(f"{args.desde}: {d['indice'][args.desde]}  {args.hasta}: {d['indice'][args.hasta]}  cociente {c:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "ine_ims",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-09",
    "trampa": (
        "Es un .xls con fechas como seriales de Excel, base julio 2008 = 100 para toda la serie, los últimos "
        "meses redondeados, y es nominal: no descuenta la inflación."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """Los meses del IMS: más de setecientos desde 1968. Un mes que falta rechaza la lectura entera."""
    ruta = descargar(d / "ims.xls")
    return {"ruta": ruta, **registro.serie(leer(ruta)["indice"])}
