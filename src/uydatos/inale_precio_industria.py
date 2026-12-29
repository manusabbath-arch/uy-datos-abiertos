"""Precio de venta de la industria láctea por destino de INALE: leche equivalente, mes por mes desde 2016.

INALE publica, en la página «Precios recibidos por la industria por leche comercializada», el **precio de venta
de la industria por litro de leche equivalente** (promedio, mercado interno y exportación), y no el precio pagado
al tambo. Medido el 29/12/2026: la hoja `Listado Datos` trae 129 meses seguidos, de 2016-01 a 2026-09, con el tipo
de cambio y el precio en US$ y en pesos para los tres destinos.

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **Otra página enlazó este archivo por error.** Medido el 24/12/2026: «Precio de la leche en tambo y composición»
   apuntaba a una subida de diciembre, con 130 meses (hasta 2026-10). El 29/12/2026 ya enlazaba el archivo del
   tambo. La página de la industria enlaza la subida de octubre, con 129 meses, idénticos a los de la otra copia. El
   lector usa la que publica su página: 2026-10 no está hasta que INALE la actualice ahí.
2. **La URL cambia con el año y el mes de subida** (`wp-content/uploads/AAAA/MM/...`). Una URL fija se rompe en
   silencio; `url_vigente` la saca de la página y rechaza si hay cero o más de un enlace.
3. **La tabla no está al principio ni en la primera hoja.** El libro trae cinco hojas (`Promedio`, `Mercado
   Interno`, `Exportación`, `Listado Datos`, `Metodología de cálculo`); la serie está en `Listado Datos`, con la
   cabecera en la **fila 13** (las doce primeras filas son un tablero con celdas combinadas y enlaces) y la fecha
   en la **columna B**, no en la A.
4. **Las fechas llegan como fecha de Excel** (objetos `datetime`), no como texto; se exige un primero de mes. Al
   final hay filas vacías y tres filas de notas («Fuente: INALE, BCU» y dos al pie): no son datos y se saltean;
   una fila con números y la fecha que no es fecha se rechaza.
5. **El precio en pesos no siempre es el de dólares por el tipo de cambio.** Las columnas en $ son fórmulas
   (`=D14*$C14`), pero hay celdas escritas a mano que no cierran: 2021-04, mercado interno $ = 22,76 (US$ 0,6373
   × 44,09 = 28,10); 2021-05, exportación $ = 22,76 (US$ 0,4945 × 43,985 = 21,75); 2023-05, promedio $ = 25,47
   (US$ 0,66 × 39,09 = 25,80). El lector no recalcula ni exige la igualdad; solo rechaza un valor no positivo.
6. **La hoja `Promedio` mezcla años numéricos y años en texto** (`'2020'`, `'2021'`). No se usa: se lee
   `Listado Datos`, que trae los meses uno por uno.
7. **El archivo se llama «revision-2018» pero la serie arranca en 2016-01**, no en 2018.
8. **Un hueco o un mes repetido** rompe la serie y se rechaza.

Uso:
    python -m uydatos.inale_precio_industria bajar precio.xlsx
    python -m uydatos.inale_precio_industria ver precio.xlsx 2026-01 2026-10
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Optional, Sequence

from uydatos import errores, hojas, procedencia, red, registro
from uydatos.errores import DatosInvalidos

PAGINA = "https://www.inale.org/estadisticas/precios-recibidos-por-la-industria-por-leche-comercializada/"
NOMBRE = "Precios-por-litro-LE-Industria-revision-2018.xlsx"
# La última URL conocida, por si la página no responde. Cambia cada vez que INALE republica.
URL_RESPALDO = "https://www.inale.org/wp-content/uploads/2026/10/" + NOMBRE
HOJA = "Listado Datos"
# La cabecera publicada trae espacios dobles en dos celdas («interno  en», «exportación  en»): se normaliza.
CABECERA = [
    "Fecha",
    "Tipo de cambio ($/US$)",
    "Precio promedio en US$/lt de leche equivalente",
    "Precio promedio en $/lt de leche equivalente",
    "Precio mercado interno en US$/lt de leche equivalente",
    "Precio mercado interno en $/lt de leche equivalente",
    "Precio exportación en US$/lt de leche equivalente",
    "Precio exportación en $/lt de leche equivalente",
]
CAMPOS = (
    "promedio_usd",
    "promedio_pesos",
    "interno_usd",
    "interno_pesos",
    "exportacion_usd",
    "exportacion_pesos",
)
_ENLACE = re.compile(r'href="([^"]*' + re.escape(NOMBRE) + r')"')


class PrecioInvalido(DatosInvalidos):
    """La planilla no tiene la forma que el lector exige."""


def _texto(celda: object) -> str:
    """La celda como texto con los espacios internos colapsados (`None` es texto vacío)."""
    return " ".join(str(celda).split()) if celda is not None else ""


def leer(ruta: Path) -> list[dict]:
    """Los meses de la hoja `Listado Datos`: `mes` (`AAAA-MM`), `tipo_cambio`, y el precio en US$ y en pesos para
    el promedio, el mercado interno y la exportación, de menor a mayor. Un mes que falta, repetido o con un
    valor no positivo rechaza el archivo."""
    ruta = Path(ruta)
    try:
        if HOJA not in hojas.nombres(ruta):
            raise PrecioInvalido(f"{ruta.name}: no tiene la hoja `{HOJA}`: {hojas.nombres(ruta)}")
        filas = hojas.leer(ruta, HOJA)
    except hojas.HojasInvalido as e:
        raise PrecioInvalido(str(e)) from None
    cabecera = None
    for f in filas:
        if len(f) > 8 and _texto(f[1]) == "Fecha":
            cabecera = [_texto(c) for c in f[1:9]]
            break
    if cabecera != CABECERA:
        raise PrecioInvalido(f"{ruta.name}: la cabecera es {cabecera}, se esperaba {CABECERA}")
    meses: dict[str, dict] = {}
    for n, f in enumerate(filas, 1):
        if len(f) < 9:
            continue
        if isinstance(f[1], (datetime, date)):
            donde = f"{ruta.name}: fila {n}"
            d = f[1]
            if d.day != 1:
                raise PrecioInvalido(f"{donde}: {d:%Y-%m-%d} no es un primero de mes")
            clave = f"{d.year}-{d.month:02d}"
            if clave in meses:
                raise PrecioInvalido(f"{donde}: {clave} aparece dos veces")
            valores = []
            for k, campo in zip(range(2, 9), ("tipo_cambio", *CAMPOS)):
                v = f[k]
                if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not v > 0:
                    raise PrecioInvalido(f"{donde}: {clave}, {campo} {v!r} no es un número positivo")
                valores.append(float(v))
            meses[clave] = {"mes": clave, "tipo_cambio": valores[0], **dict(zip(CAMPOS, valores[1:]))}
        elif any(isinstance(x, (int, float)) and not isinstance(x, bool) for x in f[2:9]):
            raise PrecioInvalido(f"{ruta.name}: fila {n}, la fecha {f[1]!r} de un mes con mediciones no es una fecha")
    if len(meses) < 24:
        raise PrecioInvalido(f"{ruta.name}: trae {len(meses)} meses, no es la serie de precios")
    orden = sorted(meses)
    a, m = map(int, orden[0].split("-"))
    for clave in orden:
        if clave != f"{a}-{m:02d}":
            raise PrecioInvalido(f"{ruta.name}: falta {a}-{m:02d} antes de {clave}")
        a, m = a + (m == 12), m % 12 + 1
    return [meses[k] for k in orden]


def url_vigente() -> str:
    """La URL del `.xlsx` que INALE publica hoy, sacada de su página. **Sale a la red.**"""
    try:
        html = red.pedir(PAGINA).decode("utf-8", "replace")
    except OSError:
        return URL_RESPALDO
    enlaces = sorted(set(_ENLACE.findall(html)))
    if len(enlaces) != 1:
        raise PrecioInvalido(f"{PAGINA}: {len(enlaces)} enlaces a {NOMBRE}, se esperaba 1")
    return enlaces[0]


def descargar(destino: Path, url: Optional[str] = None) -> Path:
    """Baja la planilla a `destino`. **Sale a la red.**"""
    return red.bajar(url or url_vigente(), destino)


def sello(ruta: Path, *, url: Optional[str] = None, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello(
        "INALE, precio de venta de la industria por leche equivalente", ruta=Path(ruta), url=url, filas=filas
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.inale_precio_industria", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la planilla de precios de la industria (sale a la red)")
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="los precios entre dos meses de un archivo")
    v.add_argument("archivo", type=Path)
    v.add_argument("desde")
    v.add_argument("hasta")
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.destino))
        return 0
    try:
        meses = leer(args.archivo)
    except (PrecioInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    elegidos = [m for m in meses if args.desde <= m["mes"] <= args.hasta]
    print(f"# {len(meses)} meses, {meses[0]['mes']} a {meses[-1]['mes']}")
    for m in elegidos:
        print(
            m["mes"],
            f"TC {m['tipo_cambio']:.3f}",
            f"prom {m['promedio_usd']:.4f} US$/lt",
            f"MI {m['interno_usd']:.4f}",
            f"EXP {m['exportacion_usd']:.4f}",
        )
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "inale_precio_industria",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-29",
    "trampa": (
        "La página «precio en tambo» enlazó este archivo por error hasta diciembre de 2026, con un mes más que la "
        "página de la industria; la tabla está en la hoja Listado Datos con la cabecera en la fila 13 y la "
        "fecha en la columna B; el precio en $ no siempre "
        "es el de US$ por el tipo de cambio (2021-04 interno: 22,76 en vez de 28,10)."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """Los meses de precio de venta de la industria: 129 desde 2016-01; la URL cambia y se resuelve en la página."""
    ruta = descargar(d / "precio_industria.xlsx")
    return {"ruta": ruta, **registro.forma(leer(ruta))}
