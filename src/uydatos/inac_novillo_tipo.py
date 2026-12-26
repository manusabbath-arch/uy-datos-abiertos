"""Valor del Novillo Tipo de INAC, mes por mes de enero de 2007 a diciembre de 2021.

La serie `serie-mensual-novillo-tipo-de-2007-al-2021.xls` del sitio de INAC es un `.xls` OLE/BIFF
(no un XLSX con extensión cambiada), con una sola hoja `Novillo Tipo`. Medido el 24/12/2026: 90.112
bytes, sha256 `0dec4e4240769c593f38fab34353e1c92843a21ebc6c6b4bc9327bbdcbf9471c`, 188 filas de las
cuales 180 son datos (2007-01 a 2021-12, todos los meses seguidos, día 1). Cada fila trae tres montos
en **USD por cabeza**: Valor Novillo Tipo, Valor de Hacienda y Valor Agregado Industrial.

La página con el enlace directo es la de «Novillo Tipo 2007 - 2021»; la de «Novillo Tipo» es un
índice que apunta a esa y a «Novillo Tipo 2.0», cuya página solo ofrece un informe PDF. La serie
tabular termina en diciembre de 2021; después de eso el sitio no publica una planilla.

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **Es un `.xls` viejo y las fechas son números seriales de Excel** (`39083.0` es 2007-01-01), sin
   formato de fecha. Se convierten con el sistema de 1900 y se rechaza un serial que no sea un
   primero de mes entero.
2. **La cabecera ocupa ocho filas** (título, institución, gerencia y dos filas de nombres y
   unidades). Las columnas se fijan por posición y se verifica el texto exacto de la fila de
   productos (`Valor Novillo Tipo`, `Valor de Hacienda`, `Valor Agregado Industrial`) y la de
   unidades (`MES` y tres veces `USD/Cab`): una columna que se corra rechaza el archivo en lugar de
   poner la hacienda bajo el total.
3. **El total no siempre es la suma de las dos partes**: en 22 de las 180 filas la diferencia es
   de ±1 USD por redondeo de la fuente (2010-01: 815 contra 575+241=816). No se recalcula ni se
   exige la identidad; los tres valores se devuelven tal cual.
4. **Los montos son por cabeza y en dólares corrientes**, no por kilo ni deflactados. No se
   convierten a otra unidad.
5. **Una celda vacía sería `None`, nunca cero.** Medido: no hay ninguna vacía en las 540 celdas de
   datos. Un valor presente fuera de `(0, 5000)` USD/Cab (máximo medido: 1403) o no numérico
   rechaza el archivo.
6. **Un mes que falta, se repite o no es primero de mes rechaza la serie entera.** Medido: los 180
   meses son consecutivos, de 2007-01 a 2021-12.

Uso:
    python -m uydatos.inac_novillo_tipo bajar novillo_tipo.xls
    python -m uydatos.inac_novillo_tipo ver novillo_tipo.xls 2007-01 2021-12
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
from uydatos.errores import DatosInvalidos

PAGINA = "https://www.inac.uy/innovaportal/v/21480/37/innova.bs/novillo-tipo-2007---2021"
NOMBRE = "serie-mensual-novillo-tipo-de-2007-al-2021.xls"
# La última URL conocida, por si la página no responde.
URL_RESPALDO = "https://www.inac.uy/innovaportal/file/5689/1/" + NOMBRE
HOJA = "Novillo Tipo"
FILA_TITULO = 4  # 0-based: la fila 5 de la hoja
FILA_PRODUCTO = 6
FILA_UNIDAD = 7
PRIMERA_FILA_DE_DATOS = 8

#: posición de la columna -> (clave, texto exacto de la fila de productos)
COLUMNAS = {
    1: ("valor_novillo_tipo", "Valor Novillo Tipo"),
    2: ("valor_hacienda", "Valor de Hacienda"),
    3: ("valor_agregado_industrial", "Valor Agregado Industrial"),
}
TITULO = "SERIE VALOR NOVILLO TIPO"
UNIDAD = "USD/Cab"
PRECIO_MAXIMO = 5000.0  # USD/cab: lo más alto de la serie es 1403
_ORIGEN_EXCEL = date(1899, 12, 30)
_ENLACE = re.compile(r'href="([^"]*serie-mensual-novillo-tipo-de-2007-al-2021\.xls)"')


class NovilloTipoInvalido(DatosInvalidos):
    """La planilla no tiene la forma que el lector exige."""


def _texto(celda: object) -> Optional[str]:
    return " ".join(str(celda).split()) if celda not in (None, "") else None


def _fecha(celda: object, donde: str) -> date:
    if isinstance(celda, bool) or not isinstance(celda, (int, float)) or not math.isfinite(celda):
        raise NovilloTipoInvalido(f"{donde}: el mes {celda!r} no es un serial de Excel")
    dias = int(celda)
    if celda != dias:
        raise NovilloTipoInvalido(f"{donde}: el serial de fecha {celda!r} no es un día entero")
    try:
        fecha = _ORIGEN_EXCEL + timedelta(days=dias)
    except (OverflowError, ValueError):
        raise NovilloTipoInvalido(f"{donde}: el serial de fecha {celda!r} no es una fecha") from None
    if fecha.day != 1:
        raise NovilloTipoInvalido(f"{donde}: {fecha} no es un primero de mes")
    return fecha


def _valor(celda: object, donde: str, nombre: str) -> Optional[float]:
    if celda in (None, ""):
        return None
    if isinstance(celda, bool) or not isinstance(celda, (int, float)) or not math.isfinite(celda):
        raise NovilloTipoInvalido(f"{donde}: {nombre} {celda!r} no es un número")
    if not 0 < celda < PRECIO_MAXIMO:
        raise NovilloTipoInvalido(f"{donde}: {nombre} {celda!r} no es un precio entre 0 y {PRECIO_MAXIMO} USD/Cab")
    return float(celda)


def leer(ruta: Path) -> list[dict]:
    """Los meses de la hoja `Novillo Tipo`, de menor a mayor: `mes` (`AAAA-MM`) y los tres montos en USD/cab."""
    ruta = Path(ruta)
    try:
        if HOJA not in hojas.nombres(ruta):
            raise NovilloTipoInvalido(f"{ruta.name}: no tiene la hoja `{HOJA}`")
        filas = hojas.leer(ruta, HOJA)
    except hojas.HojasInvalido as e:
        raise NovilloTipoInvalido(str(e)) from None
    if len(filas) <= PRIMERA_FILA_DE_DATOS or any(len(f) < 4 for f in filas[: PRIMERA_FILA_DE_DATOS + 1]):
        raise NovilloTipoInvalido(f"{ruta.name}: la hoja `{HOJA}` no tiene la forma esperada")
    if _texto(filas[FILA_TITULO][0]) != TITULO:
        raise NovilloTipoInvalido(f"{ruta.name}: la fila 5 dice {filas[FILA_TITULO][0]!r} y se esperaba {TITULO!r}")
    if _texto(filas[FILA_UNIDAD][0]) != "MES":
        raise NovilloTipoInvalido(f"{ruta.name}: la fila 8 dice {filas[FILA_UNIDAD][0]!r} y se esperaba 'MES'")
    for pos, (clave, producto) in COLUMNAS.items():
        real_producto = _texto(filas[FILA_PRODUCTO][pos])
        real_unidad = _texto(filas[FILA_UNIDAD][pos])
        if real_producto != producto or real_unidad != UNIDAD:
            raise NovilloTipoInvalido(
                f"{ruta.name}: la columna {pos} dice {(real_producto, real_unidad)} y se esperaba "
                f"{(producto, UNIDAD)} ({clave}): la planilla cambió de forma"
            )
    meses: dict[str, dict] = {}
    vistos = 0
    for n, f in enumerate(filas[PRIMERA_FILA_DE_DATOS:], PRIMERA_FILA_DE_DATOS + 1):
        if not any(_texto(c) is not None for c in f):
            continue  # una fila vacía no es un dato
        vistos += 1
        donde = f"{ruta.name}: fila {n}"
        d = _fecha(f[0], donde)
        clave = f"{d.year}-{d.month:02d}"
        if clave in meses:
            raise NovilloTipoInvalido(f"{donde}: {clave} aparece dos veces")
        fila: dict = {"mes": clave}
        for pos, (nombre, _) in COLUMNAS.items():
            fila[nombre] = _valor(f[pos] if pos < len(f) else None, donde, nombre)
        meses[clave] = fila
    if vistos < 24 or len(meses) < 24:
        raise NovilloTipoInvalido(f"{ruta.name}: trae {len(meses)} meses, no es la serie del Novillo Tipo")
    orden = sorted(meses)
    a, m = map(int, orden[0].split("-"))
    for clave in orden:
        if clave != f"{a}-{m:02d}":
            raise NovilloTipoInvalido(f"{ruta.name}: falta {a}-{m:02d} antes de {clave}")
        a, m = a + (m == 12), m % 12 + 1
    return [meses[k] for k in orden]


def url_vigente() -> str:
    """La URL del XLS que INAC publica hoy en la página de la serie. **Sale a la red.**"""
    try:
        html = red.pedir(PAGINA).decode("utf-8", "replace")
    except OSError:
        return URL_RESPALDO
    enlaces = sorted(set(_ENLACE.findall(html)))
    if len(enlaces) != 1:
        raise NovilloTipoInvalido(f"{PAGINA}: {len(enlaces)} enlaces a la serie del Novillo Tipo, se esperaba 1")
    return enlaces[0] if enlaces[0].startswith("http") else "https://www.inac.uy" + enlaces[0]


def descargar(destino: Path, url: Optional[str] = None) -> Path:
    """Baja la planilla a `destino`. **Sale a la red.**"""
    return red.bajar(url or url_vigente(), destino)


def sello(ruta: Path, *, url: Optional[str] = None, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello("INAC, serie mensual del Novillo Tipo 2007-2021", ruta=Path(ruta), url=url, filas=filas)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.inac_novillo_tipo", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la serie mensual del Novillo Tipo (sale a la red)")
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="los valores del Novillo Tipo entre dos meses de un archivo")
    v.add_argument("archivo", type=Path)
    v.add_argument("desde")
    v.add_argument("hasta")
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.destino))
        return 0
    try:
        meses = leer(args.archivo)
    except (NovilloTipoInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    print(f"# {len(meses)} meses, {meses[0]['mes']} a {meses[-1]['mes']}")
    for m in meses:
        if args.desde <= m["mes"] <= args.hasta:
            print(
                m["mes"],
                "novillo tipo",
                m["valor_novillo_tipo"],
                "hacienda",
                m["valor_hacienda"],
                "industrial",
                m["valor_agregado_industrial"],
            )
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "inac_novillo_tipo",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-24",
    "trampa": (
        "Es un .xls con fechas seriales de Excel, cabecera de ocho filas y el total no siempre suma "
        "las dos partes (±1 USD en 22 de 180 meses); la serie tabular termina en 2021."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """Los meses de la serie del Novillo Tipo 2007-2021: 180 seguidos, sin huecos."""
    ruta = descargar(d / "novillo_tipo.xls")
    return {"ruta": ruta, **registro.forma(leer(ruta))}
