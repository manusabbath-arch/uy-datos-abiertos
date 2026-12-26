"""Evolución semanal de las exportaciones del sector cárnico de INAC (IMEx): el denominador del RHE.

INAC publica en <https://www.inac.uy/innovaportal/v/5541/37/innova.bs/precios> el archivo
`evolucion-semanal-de-exportacion.xlsx`
(<https://www.inac.uy/innovaportal/file/9799/1/evolucion-semanal-de-exportacion.xlsx>), que reescribe
semanalmente en la misma URL. No está en el catálogo nacional de datos abiertos. La serie es el
denominador del **RHE** (Relación Hacienda/Exportación) de INAC: el valor unitario de exportación
(`USD / Ton PC`, y su media móvil de 30 días) es contra lo que se relaciona el precio de la hacienda.

Medido el 24/12/2026 (hora de Montevideo): 281.329 bytes, sha256
`5a546d658041d68ad10f76756fc89d830197ca639964e647cbf23480848ed6e9`. Es un XLSX (ZIP OOXML; no
tiene codificación ni delimitador de texto) con **una sola hoja `INAC`**, de 1.330 filas por 23
columnas declaradas. Las filas 1-8 son la cabecera y las 1.303 filas de datos van de la 9 a la 1311
(las filas 1312-1330 y las columnas O-W son formato vacío). Hay **1.303 semanas**, todos sábados
corridos, de **2002-01-05 a 2026-12-19**: 52 semanas en casi todos los años, **53** en 2005, 2011,
2016 y 2022, y 51 en 2026 hasta el 19/12.

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **Dos filas de cabecera y tres columnas vacías en medio.** La fila 7 agrupa por producto
   (`CARNE BOVINA` x4, `CARNE OVINA` x4, `OTROS PRODUCTOS` x4 y `Total`) y la fila 8 trae la unidad.
   Bajo `OTROS PRODUCTOS` hay **tres columnas vacías** (K-M) y solo se publica su `M USD` en J; el
   `Total` está en N y A-N usan 14 columnas aunque la hoja declare 23. Se verifica el texto exacto de
   ambas filas en las 14 posiciones (incluidas las tres celdas vacías) y se rechaza cualquier dato
   después de N: una columna que se corra o una categoría nueva rechaza el archivo en lugar de poner
   un importe bajo otra carne.
2. **La cadencia es semanal y los años no tienen 52 semanas.** Las 1.303 fechas son sábados y distan
   exactamente 7 días; una fecha que no es sábado, repetida, fuera de orden o con un hueco de una
   semana rechaza la serie. No se asume 52: hay años de 53 semanas y 2026 termina en 51.
3. **La «Fecha de actualización» de la hoja (celda B5) es anterior a la última semana.** Medido:
   B5 dice 2026-12-16 y la serie llega a 2026-12-19. No se usa como fecha de corte ni para recortar
   la serie; manda la fecha de la última fila.
4. **«Ton PC» está en miles de toneladas aunque el encabezado no lo diga.** `M USD × 1.000.000 /
   (Ton PC × 1.000)` reproduce la columna `USD / Ton PC` en las 1.303 filas (diferencia máxima
   medida 9,1e-13). Los importes son millones de USD corrientes y las toneladas, peso carcasa; no se
   convierten ni se deflactan. El `Total` (N) suma las tres categorías en todas las filas (diferencia
   máxima 1,5e-11), incluso en las tres filas sin ovina (allí suma bovina + otros).
5. **Tres filas traen la ovina vacía.** Medido: 2003-07-19 y 2003-09-06 no traen ninguno de los
   cuatro datos de `CARNE OVINA`, y 2026-07-04 no trae `M USD`, `Ton PC` ni `USD / Ton PC` pero sí su
   media móvil de 30 días (6419,335048). Una celda vacía es `None`, nunca 0.
6. **La media móvil de 30 días viene calculada por INAC, no se recalcula.** Ya trae valor en la
   primera fila (2002-01-05: 1239,737706) sin historia anterior en el archivo; se devuelve tal cual
   se publica, sin interpolar ni recomputar.
7. **Los términos de INAC restringen el uso.** No declara licencia y sus términos y condiciones
   prohíben descargar, publicar, reproducir, distribuir o explotar comercialmente los contenidos sin
   permiso previo por escrito de INAC. El sello deja `licencia=None` y `licencia_url` apunta a los
   términos; el lector es local y no se publica una copia ni un servicio con los datos.

Contrato de `leer()`
--------------------
Devuelve una fila por semana, de menor a mayor, con once columnas:

- `semana`: `AAAA-MM-DD`, el sábado de la fila (columna A, «Semana al...»).
- `bovina_musd`, `ovina_musd`, `otros_musd`, `total_musd`: millones de USD corrientes.
- `bovina_ton_pc`, `ovina_ton_pc`: miles de toneladas peso carcasa.
- `bovina_usd_ton_pc`, `ovina_usd_ton_pc`: USD por tonelada peso carcasa.
- `bovina_usd_ton_pc_movil_30d`, `ovina_usd_ton_pc_movil_30d`: media móvil de 30 días publicada por
  INAC, en USD por tonelada.

Extremos medidos (24/12/2026): M USD de 5,635 a 96.323,6266; Ton PC de 5,21 a 19.861,5395;
USD/Ton PC de 729,2466 a 10.543,3512; móvil 30 días de 904,8689 a 7.968,3881. Cada valor presente
debe ser numérico, finito y estar en `(0, máximo amplio)` (1.000.000 para M USD y Ton PC, 100.000
para USD/Ton PC); un vacío es `None`. Se rechaza con `InacImexInvalido` (hereda de `DatosInvalidos`)
si falta la hoja `INAC`, cambia el título o alguna de las dos filas de cabecera, hay datos después de
la columna N, una fecha no es sábado o no es una fecha, hay semanas repetidas, fuera de orden o con
hueco, o un valor no es un número finito en su rango. Una fila sin fecha no es fila de dato: se
saltea (así se ignoran las filas de formato vacío).

Uso:
    python -m uydatos.inac_imex_semanal bajar datos/imex.xlsx
    python -m uydatos.inac_imex_semanal ver datos/imex.xlsx 2026-11-01 2026-12-31
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional, Sequence

from uydatos import errores, hojas, procedencia, red, registro
from uydatos.errores import DatosInvalidos

PAGINA = "https://www.inac.uy/innovaportal/v/5541/37/innova.bs/precios"
NOMBRE = "evolucion-semanal-de-exportacion.xlsx"
# La última URL conocida, por si la página no responde.
URL_RESPALDO = "https://www.inac.uy/innovaportal/file/9799/1/" + NOMBRE
TERMINOS = (
    "https://www.inac.uy/innovaportal/v/14571/37/innova.bs/"
    "terminos-y-condiciones-de-uso-del-portal-del-instituto-nacional-de-carnes-inac"
)
HOJA = "INAC"
FILA_TITULO = 2  # 0-based: la fila 3 de la hoja
FILA_DESDE = 3
FILA_PRODUCTO = 6  # la fila 7
FILA_UNIDAD = 7  # la fila 8
PRIMERA_FILA_DE_DATOS = 8  # la fila 9
TITULO = "Evolución semanal de exportaciones totales del sector cárnico"
DESDE = "Desde año 2002"
#: texto exacto de la fila 7 (grupos de producto) para las columnas A-N
GRUPOS = (
    "Producto",
    *(("CARNE BOVINA",) * 4),
    *(("CARNE OVINA",) * 4),
    *(("OTROS PRODUCTOS",) * 4),
    "Total",
)
#: texto exacto de la fila 8 (unidades) para las columnas A-N; K-M están vacías bajo OTROS PRODUCTOS
UNIDADES = (
    "Semana al...",
    "M USD",
    "Ton PC",
    "USD / Ton PC",
    "USD / Ton PC móvil 30 días",
    "M USD",
    "Ton PC",
    "USD / Ton PC",
    "USD / Ton PC móvil 30 días",
    "M USD",
    None,
    None,
    None,
    "M USD",
)
#: posición -> (clave, máximo amplio del rango físico)
CAMPOS = {
    1: ("bovina_musd", 1_000_000),
    2: ("bovina_ton_pc", 1_000_000),
    3: ("bovina_usd_ton_pc", 100_000),
    4: ("bovina_usd_ton_pc_movil_30d", 100_000),
    5: ("ovina_musd", 1_000_000),
    6: ("ovina_ton_pc", 1_000_000),
    7: ("ovina_usd_ton_pc", 100_000),
    8: ("ovina_usd_ton_pc_movil_30d", 100_000),
    9: ("otros_musd", 1_000_000),
    13: ("total_musd", 1_000_000),
}
COLUMNAS = ("semana", *(clave for clave, _ in CAMPOS.values()))
_ENLACE = re.compile(r'href="([^"]*evolucion-semanal-de-exportacion\.xlsx)"')


class InacImexInvalido(DatosInvalidos):
    """La planilla o la página no tienen la forma que el lector exige."""


def _texto(celda: object) -> Optional[str]:
    return " ".join(str(celda).split()) if celda not in (None, "") else None


def _celda(fila: Sequence, pos: int) -> object:
    return fila[pos] if pos < len(fila) else None


def _fecha(celda: object, donde: str) -> date:
    if isinstance(celda, datetime):
        if (celda.hour, celda.minute, celda.second, celda.microsecond) != (0, 0, 0, 0):
            raise InacImexInvalido(f"{donde}: la fecha {celda!r} trae hora y no es una fecha de semana")
        return celda.date()
    if isinstance(celda, date):
        return celda
    raise InacImexInvalido(f"{donde}: la fecha {celda!r} no es una fecha")


def _valor(celda: object, donde: str, nombre: str, maximo: int) -> Optional[float]:
    if celda in (None, ""):
        return None
    if isinstance(celda, bool) or not isinstance(celda, (int, float)) or not math.isfinite(celda):
        raise InacImexInvalido(f"{donde}: {nombre} {celda!r} no es un número finito")
    if not 0 < celda < maximo:
        raise InacImexInvalido(f"{donde}: {nombre} {celda!r} no es un valor entre 0 y {maximo}")
    return float(celda)


def leer(ruta: Path) -> list[dict]:
    """Las semanas de la hoja `INAC`, de menor a mayor, con `semana` y los diez valores en USD y toneladas."""
    ruta = Path(ruta)
    try:
        if HOJA not in hojas.nombres(ruta):
            raise InacImexInvalido(f"{ruta.name}: no tiene la hoja `{HOJA}`")
        filas = hojas.leer(ruta, HOJA)
    except hojas.HojasInvalido as e:
        raise InacImexInvalido(str(e)) from None
    if len(filas) <= PRIMERA_FILA_DE_DATOS or any(len(f) < 14 for f in filas[FILA_PRODUCTO:PRIMERA_FILA_DE_DATOS]):
        raise InacImexInvalido(f"{ruta.name}: la hoja `{HOJA}` no tiene la forma esperada")
    if _texto(_celda(filas[FILA_TITULO], 0)) != TITULO:
        raise InacImexInvalido(
            f"{ruta.name}: la fila 3 dice {_celda(filas[FILA_TITULO], 0)!r} y se esperaba {TITULO!r}"
        )
    if _texto(_celda(filas[FILA_DESDE], 0)) != DESDE:
        raise InacImexInvalido(f"{ruta.name}: la fila 4 dice {_celda(filas[FILA_DESDE], 0)!r} y se esperaba {DESDE!r}")
    for pos in range(14):
        real_grupo = _texto(_celda(filas[FILA_PRODUCTO], pos))
        real_unidad = _texto(_celda(filas[FILA_UNIDAD], pos))
        if real_grupo != GRUPOS[pos] or real_unidad != UNIDADES[pos]:
            raise InacImexInvalido(
                f"{ruta.name}: la columna {pos} dice {(real_grupo, real_unidad)} y se esperaba "
                f"{(GRUPOS[pos], UNIDADES[pos])}: la planilla cambió de forma"
            )
    for n, f in enumerate(filas, 1):
        if any(_texto(c) is not None for c in f[14:]):
            raise InacImexInvalido(f"{ruta.name}: fila {n}: hay datos después de la columna N")
    semanas: dict[str, dict] = {}
    anterior: Optional[date] = None
    for n, f in enumerate(filas[PRIMERA_FILA_DE_DATOS:], PRIMERA_FILA_DE_DATOS + 1):
        primera = _celda(f, 0)
        if primera in (None, ""):
            continue  # una fila sin fecha no es fila de dato (las de formato vacío al final)
        donde = f"{ruta.name}: fila {n}"
        fecha = _fecha(primera, donde)
        if fecha.weekday() != 5:
            raise InacImexInvalido(f"{donde}: {fecha} no es sábado")
        clave = fecha.isoformat()
        if clave in semanas:
            raise InacImexInvalido(f"{donde}: {clave} aparece dos veces")
        if anterior is not None:
            if fecha <= anterior:
                raise InacImexInvalido(f"{donde}: {clave} está fuera de orden después de {anterior}")
            if (fecha - anterior).days != 7:
                raise InacImexInvalido(
                    f"{donde}: falta la semana del {(anterior + timedelta(days=7))} antes de {clave}"
                )
        anterior = fecha
        fila = {"semana": clave}
        for pos, (nombre, maximo) in CAMPOS.items():
            fila[nombre] = _valor(_celda(f, pos), donde, nombre, maximo)
        semanas[clave] = fila
    if len(semanas) < 24:
        raise InacImexInvalido(f"{ruta.name}: trae {len(semanas)} semanas, no es la serie semanal de exportaciones")
    return list(semanas.values())


def url_vigente() -> str:
    """La URL del XLSX que INAC publica hoy en su página de precios. **Sale a la red.**"""
    try:
        html = red.pedir(PAGINA).decode("utf-8", "replace")
    except OSError:
        return URL_RESPALDO
    enlaces = sorted(set(_ENLACE.findall(html)))
    if len(enlaces) != 1:
        raise InacImexInvalido(
            f"{PAGINA}: {len(enlaces)} enlaces a la evolución semanal de exportaciones, se esperaba 1"
        )
    return enlaces[0] if enlaces[0].startswith("http") else "https://www.inac.uy" + enlaces[0]


def descargar(destino: Path, url: Optional[str] = None) -> Path:
    """Baja la planilla a `destino`. **Sale a la red.**"""
    return red.bajar(url or url_vigente(), destino)


def sello(ruta: Path, *, url: Optional[str] = None, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello(
        "INAC, evolución semanal de exportaciones del sector cárnico", ruta=Path(ruta), url=url, filas=filas
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.inac_imex_semanal", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la evolución semanal de exportaciones (sale a la red)")
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="las exportaciones semanales entre dos fechas de un archivo")
    v.add_argument("archivo", type=Path)
    v.add_argument("desde")
    v.add_argument("hasta")
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.destino))
        return 0
    try:
        semanas = leer(args.archivo)
    except (InacImexInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    print(f"# {len(semanas)} semanas, {semanas[0]['semana']} a {semanas[-1]['semana']}")
    for s in semanas:
        if args.desde <= s["semana"] <= args.hasta:
            print(
                s["semana"],
                "bovina",
                s["bovina_musd"],
                "ovina",
                s["ovina_musd"],
                "otros",
                s["otros_musd"],
                "total",
                s["total_musd"],
            )
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "inac_imex_semanal",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-24",
    "trampa": (
        "Dos cabeceras y tres columnas vacías bajo OTROS PRODUCTOS; semanas sabados corridas (años de 53), "
        "la fecha de actualización de la hoja (16/12) es anterior a la última semana (19/12), «Ton PC» está en "
        "miles de toneladas y 3 filas traen la ovina vacía (None, no 0)."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """Las semanas de exportaciones: 1.303 desde 2002-01-05; un hueco o una fecha que no es sábado rechaza."""
    ruta = descargar(d / NOMBRE)
    return {"ruta": ruta, **registro.forma(leer(ruta))}
