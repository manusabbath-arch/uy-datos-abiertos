"""Índice de Precios al Productor de Productos Nacionales (IPPN) del INE, base octubre 2024 = 100.

Es el XLSX «IPPN Nivel Gral, Seccion, División y Agrupación B2024» del sitio del INE (`www5.ine.gub.uy`), con el
Nivel General y la desagregación CIIU Rev. 4 (tres secciones, 23 divisiones y 34 agrupaciones). Medido el
18/12/2026: 29.344 bytes, una sola hoja (`Hoja1`) de 36×62, con 26 meses seguidos, de 2024-10 a 2026-11, y 61
series (el general más 60 códigos). El sha256 del archivo medido es
`23ca6024d4d9f3cbcf58a8317ae909a810e5b93ca74ff5f9e01f480f5be83299`.

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **La fecha de la columna A viene en dos tipos.** 22 filas son `datetime` de Excel y 4 son texto en español:
   `Oct-24`, `Nov-24`, `Dic-24` y `set-26` (con `set` en minúscula). Un lector que solo mire `datetime` pierde
   cuatro meses, y uno que lea el texto como número devuelve un año falso. Se normalizan las dos formas a
   `AAAA-MM`; `sep` se acepta como sinónimo de `set`.
2. **Los códigos CIIU del encabezado vienen con relleno de espacios** (`'A           '`, `'01          '`, hasta
   12 caracteres). Sin recortarlos, el código de una serie no coincide con el que uno escribe y la búsqueda
   devuelve vacío sin error.
3. **`(s)` no es un número ni un cero.** Las 26 filas de la división `26` y de la agrupación `26x` traen `"(s)"`
   (secreto estadístico, Ley 16.616 art. 3), 52 celdas: se devuelven como `None`, nunca como `0`, porque un cero
   es un precio y `(s)` es un dato que la fuente no publica.
4. **Después de los datos hay filas que no son datos**: la 35 dice `Fuente: ...` y la 36 `Nota: ...`. La lectura
   corta ahí; una fila vacía en el medio se saltea.
5. **La base es octubre de 2024 = 100** y la URL lleva el año de la base (`B2024`): cuando el INE rebase, otro
   archivo toma su lugar. Se rechaza una hoja que declare otra base.
6. **Un mes que falta rompe los cocientes**: se rechaza el archivo. Tampoco se acepta un mes repetido, un código
   repetido en el encabezado ni un índice que no sea un número positivo.

La salida
---------
Tabla larga, una fila por (mes, serie), que es la forma que mejor encaja con 61 series: un dict por serie como el
de `ine_icc` sería un anidado de 61 claves con el mismo mes repetido 61 veces.

    {"base": "Octubre 2024 = 100",
     "filas": [{"periodo": "2024-10", "codigo": "Índice General", "indice": 100.0},
               {"periodo": "2024-10", "codigo": "A", "indice": 100.0},
               ...]}

`codigo` es el texto del encabezado sin los espacios: `Índice General` o el código CIIU (`A`, `01`, `011`,
`26x`). `indice` es un número positivo, o `None` cuando la celda está vacía o dice `(s)`.

Uso:
    python -m uydatos.ine_ippn bajar ippn.xlsx
    python -m uydatos.ine_ippn ver ippn.xlsx 01 2025-10 2026-10
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional, Sequence

from uydatos import errores, hojas, procedencia, red, registro
from uydatos.errores import DatosInvalidos

URL = (
    "https://www5.ine.gub.uy/documents/Estad%C3%ADsticasecon%C3%B3micas/SERIES%20Y%20OTROS/IPPN/"
    "IPPN%20Nivel%20Gral,%20Seccion,%20Divisi%C3%B3n%20y%20Agrupaci%C3%B3n%20B2024.xlsx"
)
BASE = "Octubre 2024 = 100"
_BASE = re.compile(r"^Base\s+Octubre\s+2024\s*=\s*100$", re.I)
#: Las abreviaturas que publica la hoja, con `sep` como sinónimo de `set` (el INE escribe `set-26`).
_MESES = {
    "ene": 1,
    "feb": 2,
    "mar": 3,
    "abr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "ago": 8,
    "set": 9,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dic": 12,
}
_MES_TEXTO = re.compile(r"^(ene|feb|mar|abr|may|jun|jul|ago|set|sep|oct|nov|dic)-(\d{2})$", re.I)
_FIN = ("fuente:", "nota:")


class IppnInvalido(DatosInvalidos):
    """La planilla no tiene la forma que el lector exige."""


def _periodo(celda: object, donde: str) -> str:
    """El mes en `AAAA-MM`, venga como `datetime` de Excel o como texto (`Oct-24`, `set-26`)."""
    if isinstance(celda, datetime):
        if celda.day != 1:
            raise IppnInvalido(f"{donde}: {celda:%Y-%m-%d} no es un primero de mes")
        return f"{celda.year}-{celda.month:02d}"
    if isinstance(celda, str):
        m = _MES_TEXTO.match(celda.strip())
        if not m:
            raise IppnInvalido(f"{donde}: la fecha {celda!r} no es un mes en español")
        return f"{2000 + int(m.group(2))}-{_MESES[m.group(1).lower()]:02d}"
    raise IppnInvalido(f"{donde}: la fecha {celda!r} no es un mes")


def _indice(celda: object, donde: str) -> Optional[float]:
    """El índice: `None` si la celda está vacía o dice `(s)`; otra cosa que no sea un número positivo se rechaza."""
    if celda is None or celda == "":
        return None
    if isinstance(celda, str) and celda.strip() == "(s)":
        return None
    if isinstance(celda, bool) or not isinstance(celda, (int, float)) or not math.isfinite(celda) or not celda > 0:
        raise IppnInvalido(f"{donde}: el índice {celda!r} no es un número positivo")
    return float(celda)


def leer(ruta: Path) -> dict:
    """`{"base": ..., "filas": [{"periodo", "codigo", "indice"}]}`, en el orden de la hoja."""
    ruta = Path(ruta)
    try:
        filas = hojas.leer(ruta)
    except hojas.HojasInvalido as e:
        raise IppnInvalido(str(e)) from None
    base = next(
        (str(f[0]).strip() for f in filas[:10] if f and f[0] and str(f[0]).strip().lower().startswith("base")), None
    )
    if base is None or not _BASE.match(base):
        raise IppnInvalido(f"{ruta.name}: la base declarada es {base!r}, se esperaba «Base {BASE}»")
    cabecera = next(
        (i for i, f in enumerate(filas[:12]) if f and isinstance(f[0], str) and f[0].strip() == "Año y mes"), None
    )
    if cabecera is None:
        raise IppnInvalido(f"{ruta.name}: no se encuentra la cabecera «Año y mes»")
    codigos = [str(c).strip() if c is not None else "" for c in filas[cabecera][1:]]
    if len(codigos) < 2 or codigos[0] != "Índice General":
        raise IppnInvalido(
            f"{ruta.name}: la cabecera arranca en {codigos[:1]}, se esperaba «Índice General» y al menos un código CIIU"
        )
    if any(not c for c in codigos):
        raise IppnInvalido(f"{ruta.name}: la cabecera tiene un código vacío")
    if len(set(codigos)) != len(codigos):
        raise IppnInvalido(f"{ruta.name}: la cabecera repite un código")
    datos: list[dict] = []
    meses: set[str] = set()
    for n, f in enumerate(filas[cabecera + 1 :], cabecera + 2):
        if not f or all(c is None or c == "" for c in f):
            continue
        if isinstance(f[0], str) and f[0].strip().lower().startswith(_FIN):
            break
        periodo = _periodo(f[0], f"{ruta.name}: fila {n}")
        if periodo in meses:
            raise IppnInvalido(f"{ruta.name}: {periodo} aparece dos veces")
        meses.add(periodo)
        for col, codigo in enumerate(codigos, 1):
            celda = f[col] if len(f) > col else None
            datos.append({"periodo": periodo, "codigo": codigo, "indice": _indice(celda, f"{ruta.name}: {periodo}")})
    if len(meses) < 2:
        raise IppnInvalido(f"{ruta.name}: trae {len(meses)} meses, no es la serie del IPPN")
    orden = sorted(meses)
    a, m = map(int, orden[0].split("-"))
    for clave in orden:
        if clave != f"{a}-{m:02d}":
            raise IppnInvalido(f"{ruta.name}: falta {a}-{m:02d} antes de {clave}: un mes que falta rompe los cocientes")
        a, m = a + (m == 12), m % 12 + 1
    return {"base": BASE, "filas": datos}


def serie(filas: list[dict], codigo: str) -> dict[str, float]:
    """Los índices de un código, `{"AAAA-MM": número}`. Los meses con `(s)` no están: la fuente no los publica."""
    s = {f["periodo"]: f["indice"] for f in filas if f["codigo"] == codigo and f["indice"] is not None}
    if not s:
        raise IppnInvalido(f"el IPPN no tiene el código {codigo!r}")
    return s


def cociente(serie_: dict[str, float], hasta: str, desde: str) -> float:
    """`serie_[hasta] / serie_[desde]`. Un mes fuera de la serie se rechaza, no se estima."""
    for mes in (hasta, desde):
        if mes not in serie_:
            raise IppnInvalido(f"el IPPN no tiene {mes} (va de {min(serie_)} a {max(serie_)})")
    return serie_[hasta] / serie_[desde]


def descargar(destino: Path) -> Path:
    """Baja la planilla a `destino`. **Sale a la red.**"""
    return red.bajar(URL, destino)


def sello(ruta: Path, *, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello(
        "INE, Índice de Precios al Productor de Productos Nacionales", ruta=Path(ruta), url=URL, filas=filas
    )


REGISTRO: registro.Fuente = {
    "lector": "ine_ippn",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-18",
    "trampa": "Cuatro meses vienen como texto («set-26») y el secreto estadístico es «(s)», que no es un cero.",
}


def verificar_fuente(d: Path) -> dict:
    """El adaptador del informe semanal (`uydatos.verificar`): baja la planilla y devuelve su forma."""
    ruta = descargar(d / "ine_ippn.xlsx")
    return {"ruta": ruta, **registro.forma(leer(ruta)["filas"])}


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.ine_ippn", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la planilla del IPPN (sale a la red)")
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="los índices de un código y su cociente entre dos meses")
    v.add_argument("archivo", type=Path)
    v.add_argument("codigo")
    v.add_argument("desde")
    v.add_argument("hasta")
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.destino))
        return 0
    try:
        d = leer(args.archivo)
        s = serie(d["filas"], args.codigo)
        c = cociente(s, args.hasta, args.desde)
    except (IppnInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    meses = sorted(s)
    print(f"# {args.codigo}, base {d['base']}, {len(meses)} meses, {meses[0]} a {meses[-1]}")
    print(f"{args.desde}: {s[args.desde]}  {args.hasta}: {s[args.hasta]}  cociente {c:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))
