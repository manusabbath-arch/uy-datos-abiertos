"""Índice de Costo de la Construcción de Vivienda (ICCV) del INE, mes por mes desde enero de 1976.

Es el XLSX «ICC C1 B23 M» del sitio del INE (`www5.ine.gub.uy`), base junio 2023 = 100, con tres series. Medido el
09/12/2026: la serie larga llega a 610 meses (1976-01 a 2026-10) y las otras dos tienen 41 (de 2023-06).

- **`iccv`**: el ICCV general, desde junio de 2023.
- **`iccv_pu`**: el ICCV «con participación pública» (la serie histórica del ICC, la de las viviendas con apoyo
  del sector público): es la única que cubre desde 1976.
- **`iccv_pr`**: el ICCV «privado», desde junio de 2023.

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **La serie larga no es el índice general.** El ICCV general nace en junio de 2023; antes de eso, lo que hay desde
   1976 es el índice de las viviendas con participación pública (`iccv_pu`). Nombrarlo «el índice de costo de la
   construcción» de 1976 a 2023 sería afirmar más de lo que la fuente mide. Las tres series se devuelven por
   separado y cada una dice desde cuándo vale.
2. **Hay dos versiones de 2026 y esta es la oficial.** El INE publicó el 09/09/2026 una *nota de recálculo*: una
   estimación teórica de abril a julio con el laudo salarial del Grupo 9 como si se hubiese aprobado a tiempo
   (abril: 117,71 recalculado contra 114,43 en la serie oficial). Este archivo es la serie oficial, que sube 2,97% en
   julio cuando el laudo entra en lo que declaran las empresas. No se mezclan.
3. **Meses corregidos con una marca.** Junio, julio, agosto y octubre de 2017 traen `(1)` o `(2)` en una columna
   aparte: «datos corregidos a octubre de 2017» y «a diciembre de 2017». Se devuelven en `corregidos` con el texto
   de la nota; el índice de esos meses no es el que se publicó originalmente.
4. **La base es junio de 2023 = 100 para toda la serie.** Enero de 1976 vale 0,00075: es el mismo índice rebasado,
   sirve para cocientes y no para leerse solo.
5. **La URL lleva la base** (`Base Junio 2023=100`): cuando el INE rebase, el archivo deja de actualizarse y otro
   toma su lugar. Una hoja con otra base se rechaza.
6. **Las columnas son tres bloques de cuatro** (índice, mensual, acumulada del año y de 12 meses) separados por una
   columna vacía. Se verifica el texto exacto de la cabecera y se rechaza una hoja corrida.
7. **Un mes que falta rompe los cocientes**: se rechaza. La variación mensual publicada se compara con la del
   índice (dos centésimas de punto).

Uso:
    python -m uydatos.ine_icc bajar icc.xlsx
    python -m uydatos.ine_icc ver icc.xlsx iccv_pu 2025-10 2026-10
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
    "https://www5.ine.gub.uy/documents/Estad%C3%ADsticasecon%C3%B3micas/SERIES%20Y%20OTROS/ICCV/"
    "Base%20Junio%202023=100/ICC%20C1%20B23%20M.xlsx"
)
BASE = "Junio 2023 = 100"
_BASE = re.compile(r"^Base\s+Junio\s+2023\s*=\s*100$", re.I)
TOLERANCIA_VARIACION = 0.02  # puntos porcentuales
#: serie -> (columna del índice, nombre en la cabecera)
SERIES = {"iccv": (2, "ICCV"), "iccv_pu": (7, "ICCVPu"), "iccv_pr": (12, "ICCVPr")}
_SUBCABECERA = ["Índice", "Mensual", "Acum. año", "Acum.12 meses"]
_NOTA = re.compile(r"^\((\d)\):\s*(.+)$")


class IccInvalido(DatosInvalidos):
    """La planilla no tiene la forma que el lector exige."""


def _clave(d: datetime) -> str:
    return f"{d.year}-{d.month:02d}"


def _variacion(celda: object, donde: str) -> Optional[float]:
    """La variación publicada: `None` solo si la celda está vacía; otra cosa que no sea un número se rechaza."""
    if celda is None or celda == "":
        return None
    if isinstance(celda, bool) or not isinstance(celda, (int, float)) or not math.isfinite(celda):
        raise IccInvalido(f"{donde}: la variación {celda!r} no es un número")
    return float(celda)


def leer(ruta: Path) -> dict:
    """`{"base", "series", "variacion_mensual", "corregidos"}`.

    `series` es `{serie: {"AAAA-MM": índice}}`, `variacion_mensual` el mismo esquema con la variación publicada (% o
    `None`) y `corregidos` `{mes: texto de la nota}`.
    """
    ruta = Path(ruta)
    try:
        filas = hojas.leer(ruta)
    except hojas.HojasInvalido as e:
        raise IccInvalido(str(e)) from None
    base = next(
        (str(f[0]).strip() for f in filas[:10] if f and f[0] and str(f[0]).strip().lower().startswith("base")), None
    )
    if base is None or not _BASE.match(base):
        raise IccInvalido(f"{ruta.name}: la base declarada es {base!r}, se esperaba «Base {BASE}»")
    encabezados = [f for f in filas[:12] if f and f[0] == "Mes y año"]
    bloques = [f for f in filas[:12] if len(f) > 2 and f[2] == "ICCV"]
    if len(encabezados) != 1 or len(bloques) != 1:
        raise IccInvalido(f"{ruta.name}: no se encuentra la cabecera de las tres series")
    fila_series, fila_sub = bloques[0], encabezados[0]
    ancho = max(col for col, _ in SERIES.values()) + len(_SUBCABECERA)
    if len(fila_series) < ancho or len(fila_sub) < ancho:
        raise IccInvalido(
            f"{ruta.name}: la cabecera tiene {min(len(fila_series), len(fila_sub))} columnas, se esperaban {ancho}"
        )
    for nombre, (col, texto) in SERIES.items():
        if fila_series[col] != texto:
            raise IccInvalido(
                f"{ruta.name}: la columna {col} dice {fila_series[col]!r}, se esperaba {texto!r} ({nombre})"
            )
        sub = [str(fila_sub[col + k]).strip() for k in range(4)]
        if sub != _SUBCABECERA:
            raise IccInvalido(f"{ruta.name}: bajo {texto} la cabecera es {sub}, se esperaba {_SUBCABECERA}")
    notas = {
        m.group(1): m.group(2).strip()
        for f in filas
        if f and isinstance(f[0], str) and (m := _NOTA.match(f[0].strip()))
    }
    series: dict[str, dict[str, float]] = {n: {} for n in SERIES}
    variacion: dict[str, dict[str, Optional[float]]] = {n: {} for n in SERIES}
    corregidos: dict[str, str] = {}
    for n, f in enumerate(filas, 1):
        if not f or not isinstance(f[0], datetime):
            continue
        if f[0].day != 1:
            raise IccInvalido(f"{ruta.name}: fila {n}, {f[0]:%Y-%m-%d} no es un primero de mes")
        mes = _clave(f[0])
        marca = f[1] if len(f) > 1 else None
        if isinstance(marca, str) and marca.strip():
            m = re.fullmatch(r"\((\d)\)", marca.strip())
            if not m or m.group(1) not in notas:
                raise IccInvalido(f"{ruta.name}: {mes}, la marca {marca!r} no tiene nota al pie")
            corregidos[mes] = notas[m.group(1)]
        for nombre, (col, _) in SERIES.items():
            v = f[col] if len(f) > col else None
            if v is None or v == "":
                continue
            if mes in series[nombre]:
                raise IccInvalido(f"{ruta.name}: {mes} aparece dos veces en {nombre}")
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not v > 0:
                raise IccInvalido(f"{ruta.name}: {mes}, {nombre} {v!r} no es un número positivo")
            series[nombre][mes] = float(v)
            pub = f[col + 1] if len(f) > col + 1 else None
            variacion[nombre][mes] = _variacion(pub, f"{ruta.name}: {nombre} {mes}")
    for nombre, s in series.items():
        if len(s) < 24:
            raise IccInvalido(f"{ruta.name}: {nombre} trae {len(s)} meses, no es una serie del ICCV")
        orden = sorted(s)
        a, m = map(int, orden[0].split("-"))
        for clave in orden:
            if clave != f"{a}-{m:02d}":
                raise IccInvalido(f"{ruta.name}: en {nombre} falta {a}-{m:02d} antes de {clave}: rompe los cocientes")
            a, m = a + (m == 12), m % 12 + 1
        previo = None
        for clave in orden:
            v = variacion[nombre][clave]
            if previo is not None and v is not None:
                calculada = (s[clave] / s[previo] - 1) * 100
                if abs(calculada - v) > TOLERANCIA_VARIACION:
                    raise IccInvalido(
                        f"{ruta.name}: {nombre} {clave}, la variación publicada {v:.2f}% no coincide con la del "
                        f"índice ({calculada:.2f}%)"
                    )
            previo = clave
    ultimos = {max(s) for s in series.values()}
    if len(ultimos) != 1:
        raise IccInvalido(f"{ruta.name}: las series terminan en meses distintos: {sorted(ultimos)}")
    return {"base": BASE, "series": series, "variacion_mensual": variacion, "corregidos": corregidos}


def cociente(serie: dict[str, float], hasta: str, desde: str) -> float:
    """`serie[hasta] / serie[desde]`. Un mes fuera de la serie se rechaza, no se estima."""
    for mes in (hasta, desde):
        if mes not in serie:
            raise IccInvalido(f"la serie no tiene {mes} (va de {min(serie)} a {max(serie)})")
    return serie[hasta] / serie[desde]


def descargar(destino: Path) -> Path:
    """Baja la planilla a `destino`. **Sale a la red.**"""
    return red.bajar(URL, destino)


def sello(ruta: Path, *, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello(
        "INE, Índice de Costo de la Construcción de Vivienda", ruta=Path(ruta), url=URL, filas=filas
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.ine_icc", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la planilla del ICCV (sale a la red)")
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="el índice y su cociente entre dos meses de una serie")
    v.add_argument("archivo", type=Path)
    v.add_argument("serie", choices=sorted(SERIES))
    v.add_argument("desde")
    v.add_argument("hasta")
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.destino))
        return 0
    try:
        d = leer(args.archivo)
        s = d["series"][args.serie]
        c = cociente(s, args.hasta, args.desde)
    except (IccInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    meses = sorted(s)
    print(f"# {args.serie}, base {d['base']}, {len(meses)} meses, {meses[0]} a {meses[-1]}")
    print(f"{args.desde}: {s[args.desde]}  {args.hasta}: {s[args.hasta]}  cociente {c:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "ine_icc",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-09",
    "trampa": (
        "La serie desde 1976 es la de participación pública, no el índice general (nace en 2023); hay una "
        "serie oficial y otra recalculada por el laudo; meses de 2017 corregidos; base junio 2023 = 100."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """Los meses de la serie larga del ICCV: más de seiscientos desde 1976; un mes que falta rechaza la lectura."""
    ruta = descargar(d / "icc.xlsx")
    return {"ruta": ruta, **registro.serie(leer(ruta)["series"]["iccv_pu"])}
