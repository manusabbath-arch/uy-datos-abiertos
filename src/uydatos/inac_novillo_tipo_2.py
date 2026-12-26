"""Valor del Novillo Tipo 2.0 de INAC, mes por mes desde enero de 2022.

La página «Valor Novillo Tipo» de INAC (`v/5690`) enlaza la planilla `evolucion-novillo-tipo.xls`
bajo el título «Serie mensual novillo tipo 2.0 — Datos desde enero 2022», y también la serie vieja
2007-2021 (`v/5689`, que lee `uydatos.inac_novillo_tipo`; este lector no la toca). El archivo es un
`.xls` OLE/BIFF de verdad, con una sola hoja `Novillo Tipo`, de 66 filas por 4 columnas: ocho filas
de cabecera y 58 meses de datos, de 2022-01 a 2026-10, día 1, todos seguidos. Cada fila trae tres
montos en **USD por cabeza**: Valor Novillo Tipo, Valor de Hacienda y Valor Agregado Industrial.

Medido el 24/12/2026 (hora de Montevideo): 83.456 bytes, sha256
`7edee755f6fe4cb5eac7b2b2beab22f71a873b5f1a0370f872d27bc9a1a716fa`. El `.xls` no tiene
codificación ni delimitador: es binario y se lee con `xlrd` a través de `uydatos.hojas`.

El informe PDF de la misma serie (`informe-novillo-tipo-2.0.pdf`, actualizado el 15/12/2026) ya
publica **noviembre de 2026** en 2.207 USD/cabeza, con hacienda 1.783 (81 %) y valor agregado
industrial 424 (19 %); la planilla medida el 24/12/2026 termina en **octubre de 2026** (2.212, 1.783,
429). El dato del PDF es coherente con la planilla: 2.207 es −0,2 % contra 2.212. El lector lee solo
la planilla y no adelanta el mes que el PDF trae antes de que el XLS se actualice.

Términos de INAC: los términos y condiciones del portal restringen la redistribución
(https://www.inac.uy/innovaportal/v/14571/37/innova.bs/terminos-y-condiciones-de-uso-del-portal-del-instituto-nacional-de-carnes-inac).
Por eso este lector es **local**: baja y lee la copia en disco, y no se publica el archivo ni una URL
pública con los datos.

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **Es un `.xls` viejo y las fechas son números seriales de Excel** (`44562.0` es 2022-01-01,
   `46296.0` es 2026-10-01), sin formato de fecha. Se convierten con el sistema de 1900 y se rechaza
   un serial que no sea un primero de mes entero.
2. **La cabecera ocupa ocho filas** (título, institución, gerencia y dos filas de nombres y
   unidades). Las columnas se fijan por posición y se verifica el texto exacto de la fila de
   productos (`Valor Novillo Tipo`, `Valor de Hacienda`, `Valor Agregado Industrial`) y la de
   unidades (`MES` y tres veces `USD/Cab`): una columna que se corra rechaza el archivo en lugar de
   poner la hacienda bajo el total.
3. **El total no siempre cierra al centavo con las dos partes**: en 3 de los 58 meses hay decimales
   y la diferencia es −0,885 USD (2022-05: 1.869,5149798949647 contra 1.544,4 + 326), +0,195 USD
   (2024-01: 1.366 contra 1.015 + 350,804920351717) y −0,44 USD (2025-07: 1.725 contra 1.454,44 +
   271). No se recalcula ni se exige la identidad; los tres valores se devuelven tal cual.
4. **Los montos son por cabeza y en dólares corrientes**, no por kilo ni deflactados. No se
   convierten a otra unidad.
5. **Una celda vacía sería `None`, nunca cero.** Medido: no hay ninguna vacía en las 174 celdas de
   montos de los 58 meses. Un valor presente fuera de `(0, 5000)` USD/Cab (máximo medido: 2.212;
   mínimo: 1.318 en el total, 947 en hacienda, 213 en valor agregado industrial) o no numérico
   rechaza el archivo.
6. **Un mes que falta, se repite o no es primero de mes rechaza la serie entera.** Medido: los 58
   meses son consecutivos, de 2022-01 a 2026-10.

Uso:
    python -m uydatos.inac_novillo_tipo_2 bajar novillo_tipo_2.xls
    python -m uydatos.inac_novillo_tipo_2 ver novillo_tipo_2.xls 2022-01 2026-10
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

PAGINA = "https://www.inac.uy/innovaportal/v/5690/37/innova.bs/valor-novillo-tipo"
NOMBRE = "evolucion-novillo-tipo.xls"
# La última URL conocida, por si la página no responde.
URL_RESPALDO = "https://www.inac.uy/innovaportal/file/21699/1/" + NOMBRE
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
PRECIO_MAXIMO = 5000.0  # USD/cab: lo más alto de la serie es 2212
_ORIGEN_EXCEL = date(1899, 12, 30)
_ENLACE = re.compile(r'href="([^"]*evolucion-novillo-tipo\.xls)"')


class NovilloTipo2Invalido(DatosInvalidos):
    """La planilla no tiene la forma que el lector exige."""


def _texto(celda: object) -> Optional[str]:
    return " ".join(str(celda).split()) if celda not in (None, "") else None


def _fecha(celda: object, donde: str) -> date:
    if isinstance(celda, bool) or not isinstance(celda, (int, float)) or not math.isfinite(celda):
        raise NovilloTipo2Invalido(f"{donde}: el mes {celda!r} no es un serial de Excel")
    dias = int(celda)
    if celda != dias:
        raise NovilloTipo2Invalido(f"{donde}: el serial de fecha {celda!r} no es un día entero")
    try:
        fecha = _ORIGEN_EXCEL + timedelta(days=dias)
    except (OverflowError, ValueError):
        raise NovilloTipo2Invalido(f"{donde}: el serial de fecha {celda!r} no es una fecha") from None
    if fecha.day != 1:
        raise NovilloTipo2Invalido(f"{donde}: {fecha} no es un primero de mes")
    return fecha


def _valor(celda: object, donde: str, nombre: str) -> Optional[float]:
    if celda in (None, ""):
        return None
    if isinstance(celda, bool) or not isinstance(celda, (int, float)) or not math.isfinite(celda):
        raise NovilloTipo2Invalido(f"{donde}: {nombre} {celda!r} no es un número")
    if not 0 < celda < PRECIO_MAXIMO:
        raise NovilloTipo2Invalido(f"{donde}: {nombre} {celda!r} no es un precio entre 0 y {PRECIO_MAXIMO} USD/Cab")
    return float(celda)


def leer(ruta: Path) -> list[dict]:
    """Los meses de la hoja `Novillo Tipo`, de menor a mayor: `mes` (`AAAA-MM`) y los tres montos en USD/cab."""
    ruta = Path(ruta)
    try:
        if HOJA not in hojas.nombres(ruta):
            raise NovilloTipo2Invalido(f"{ruta.name}: no tiene la hoja `{HOJA}`")
        filas = hojas.leer(ruta, HOJA)
    except hojas.HojasInvalido as e:
        raise NovilloTipo2Invalido(str(e)) from None
    if len(filas) <= PRIMERA_FILA_DE_DATOS or any(len(f) < 4 for f in filas[: PRIMERA_FILA_DE_DATOS + 1]):
        raise NovilloTipo2Invalido(f"{ruta.name}: la hoja `{HOJA}` no tiene la forma esperada")
    if _texto(filas[FILA_TITULO][0]) != TITULO:
        raise NovilloTipo2Invalido(f"{ruta.name}: la fila 5 dice {filas[FILA_TITULO][0]!r} y se esperaba {TITULO!r}")
    if _texto(filas[FILA_UNIDAD][0]) != "MES":
        raise NovilloTipo2Invalido(f"{ruta.name}: la fila 8 dice {filas[FILA_UNIDAD][0]!r} y se esperaba 'MES'")
    for pos, (clave, producto) in COLUMNAS.items():
        real_producto = _texto(filas[FILA_PRODUCTO][pos])
        real_unidad = _texto(filas[FILA_UNIDAD][pos])
        if real_producto != producto or real_unidad != UNIDAD:
            raise NovilloTipo2Invalido(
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
            raise NovilloTipo2Invalido(f"{donde}: {clave} aparece dos veces")
        fila: dict = {"mes": clave}
        for pos, (nombre, _) in COLUMNAS.items():
            fila[nombre] = _valor(f[pos] if pos < len(f) else None, donde, nombre)
        meses[clave] = fila
    if vistos < 24 or len(meses) < 24:
        raise NovilloTipo2Invalido(f"{ruta.name}: trae {len(meses)} meses, no es la serie del Novillo Tipo 2.0")
    orden = sorted(meses)
    a, m = map(int, orden[0].split("-"))
    for clave in orden:
        if clave != f"{a}-{m:02d}":
            raise NovilloTipo2Invalido(f"{ruta.name}: falta {a}-{m:02d} antes de {clave}")
        a, m = a + (m == 12), m % 12 + 1
    return [meses[k] for k in orden]


def url_vigente() -> str:
    """La URL del XLS que INAC publica hoy en la página del Novillo Tipo. **Sale a la red.**"""
    try:
        html = red.pedir(PAGINA).decode("utf-8", "replace")
    except OSError:
        return URL_RESPALDO
    enlaces = sorted(set(_ENLACE.findall(html)))
    if len(enlaces) != 1:
        raise NovilloTipo2Invalido(f"{PAGINA}: {len(enlaces)} enlaces a la serie 2.0, se esperaba 1")
    return enlaces[0] if enlaces[0].startswith("http") else "https://www.inac.uy" + enlaces[0]


def descargar(destino: Path, url: Optional[str] = None) -> Path:
    """Baja la planilla a `destino`. **Sale a la red.** Los términos de INAC restringen la
    redistribución: la copia es local y no se publica en una URL pública."""
    return red.bajar(url or url_vigente(), destino)


def sello(ruta: Path, *, url: Optional[str] = None, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello("INAC, serie mensual del Novillo Tipo 2.0", ruta=Path(ruta), url=url, filas=filas)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.inac_novillo_tipo_2", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la serie mensual del Novillo Tipo 2.0 (sale a la red)")
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="los valores del Novillo Tipo 2.0 entre dos meses de un archivo")
    v.add_argument("archivo", type=Path)
    v.add_argument("desde")
    v.add_argument("hasta")
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.destino))
        return 0
    try:
        meses = leer(args.archivo)
    except (NovilloTipo2Invalido, OSError) as e:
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
    "lector": "inac_novillo_tipo_2",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-24",
    "trampa": (
        "Es un .xls con fechas seriales de Excel y cabecera de ocho filas; el total no cierra al centavo "
        "con las dos partes en 3 de 58 meses y el XLS llega un mes antes que el PDF (2026-10 contra 2026-11); "
        "los términos de INAC restringen redistribuir, así que la copia es local."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """Los meses de la serie del Novillo Tipo 2.0: 58 seguidos, sin huecos, desde 2022-01."""
    ruta = descargar(d / "novillo_tipo_2.xls")
    return {"ruta": ruta, **registro.forma(leer(ruta))}
