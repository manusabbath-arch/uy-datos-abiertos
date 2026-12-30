"""Proyectos de inversión que la COMAP (MEF) recomendó aprobar: empresa, RUT, decreto e inversión, uno por fila.

La COMAP evalúa los pedidos de beneficios fiscales del Régimen de Promoción de Inversiones y se los
recomienda al Poder Ejecutivo. El MEF publica una planilla por año en `PAGINA`.

Este lector cubre las que están en XLSX: 2025 y enero a junio de 2026. **De 2024 para atrás son PDF y no se leen.** No
está en el catálogo de datos abiertos. La página no declara licencia.

Medido el 2026-12-30:

- 2025: 6.373.906 bytes, sha256 `fc34b891b0993620…`, 1.207 proyectos, actas del 02/01 al 23/12/2025.
- Enero a junio de 2026: 130.001 bytes, sha256 `2d336672701b3fe1…`, 951 proyectos, actas del 15/01 al 25/06/2026.

Las trampas
-----------
1. **Es una recomendación, no una exoneración.** La fecha es la del acta de la COMAP; la planilla no dice si el Poder
   Ejecutivo aprobó el proyecto ni cuánto se exoneró. La inversión es la del proyecto presentado.
2. **La hoja de 2025 declara 1.048.576 filas y tiene 1.207 proyectos.** El resto trae un texto vacío en `ACTIVIDAD`. Se
   corta en la primera fila sin proyecto, y no se pierde nada porque lo leído se compara con la hoja `Resumen`.
3. **La hoja `Resumen` tiene que cerrar.** Cantidad e inversión promovida de cada mes, y el total. En las dos planillas
   cierra; si no, se rechaza el archivo entero.
4. **Un solo proyecto pesa el 78 % de 2025:** US$ 5.385 millones de 6.879. Un total o un promedio sin decirlo engaña. La
   planilla lo aclara en una nota, que queda en `notas`.
5. **El RUT viene como número en 1.079 filas de 2025 y como texto en las demás.** Sale siempre como texto de 12 dígitos.
   En 7 de 2025 y 1 de 2026 el dígito verificador no cierra: se conservan, con el motivo en `rut_estado`.
6. **`TIPO DE TRÁMITE` cambia de mayúsculas entre años.** Sale `PROYECTO` o `AMPLIACIÓN`. Una ampliación es otra fila,
   con su propio número (`90002A1`): contar filas no es contar empresas ni proyectos distintos.
7. **`SECTOR` no es la misma lista los dos años:** 2025 trae además `Comercio y Servicios` (155). Queda como está.
8. **`DECRETO` puede traer dos** (`DEC.268/020 + DEC.175/003`) o un espacio de más. Queda como está publicado.
9. El libro de 2025 trae oculta `control_drive`, una planilla de trabajo interna. No se lee.

**Una razón social puede ser el nombre de una persona** (una unipersonal). `resumen` no muestra ninguna; `ver` sí.

Uso:
    python -m uydatos.comap bajar datos/comap.xlsx --anio 2025
    python -m uydatos.comap resumen datos/comap.xlsx
    python -m uydatos.comap ver datos/comap.xlsx --formato csv
"""

from __future__ import annotations

import argparse
import html
import math
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Optional, Sequence
from urllib.parse import urljoin

from uydatos import errores, hojas, procedencia, red, registro, rut, salida
from uydatos.cobertura import Cobertura, calcular
from uydatos.errores import DatosInvalidos

PAGINA = (
    "https://www.gub.uy/ministerio-economia-finanzas/datos-y-estadisticas/estadisticas/"
    "estadisticas-proyectos-enviados-poder-ejecutivo-recomendacion-aprobacion-comap"
)
CABECERA = [
    "PROYECTO",
    "TIPO DE TRÁMITE",
    "FECHA ACTA COMAP",
    "RAZÓN SOCIAL",
    "RUT",
    "SECTOR",
    "MINISTERIO EVALUADOR",
    "DECRETO",
    "INVERSIÓN TOTAL EN UI",
    "INVERSIÓN TOTAL EN US$",
    "INVERSIÓN PROMOVIDA EN US$",
    "ACTIVIDAD",
]
CABECERA_RESUMEN = ["Mes de recomendación", "Cantidad de proyectos", "Inversión promovida (en millones de US$)"]
COLUMNAS = {
    "proyecto": "str",
    "tramite": "str",
    "fecha": "date",
    "razon_social": "str",
    "rut": "str",
    "rut_estado": "str",
    "sector": "str",
    "ministerio": "str",
    "decreto": "str",
    "inversion_total_ui": "float",
    "inversion_total_usd": "float",
    "inversion_promovida_usd": "float",
    "actividad": "str",
}
TRAMITES = ("PROYECTO", "AMPLIACIÓN")
RESUMEN = "Resumen"
FILAS_ANTES = 10  # la cabecera está en la fila 4 de las dos planillas
# En US$. Medido: la diferencia mayor entre la suma de un mes y la hoja `Resumen` no llega a una millonésima.
TOLERANCIA = 1.0
_FUENTE = "MEF, proyectos recomendados por la COMAP"
_DESCARGA = re.compile(r"""aria-label="Descargar: ([^"]*\(\.xlsx [^"]*)"\s+href=['"]([^'"]+)['"]""")
_PROYECTO = re.compile(r"\d+(A\d+)?")
_MES_CORTO = re.compile(r"([A-Za-z]{3})-(\d{2})\*?")
_MESES = {m: n for n, m in enumerate("ene feb mar abr may jun jul ago set oct nov dic".split(), 1)}


class ComapInvalido(DatosInvalidos):
    """La planilla de la COMAP no tiene la forma que el lector exige."""


def _texto(celda: Any, columna: str, donde: str) -> str:
    texto = celda.strip() if isinstance(celda, str) else ""
    if not texto:
        raise ComapInvalido(f"{donde}: `{columna}` es {celda!r}, se esperaba un texto")
    return texto


def _numero(celda: Any, columna: str, donde: str) -> float:
    if isinstance(celda, bool) or not isinstance(celda, (int, float)) or not math.isfinite(celda) or celda <= 0:
        raise ComapInvalido(f"{donde}: `{columna}` es {celda!r}, se esperaba un número positivo")
    return float(celda)


def _fila(f: list, donde: str) -> dict:
    proyecto = str(f[0]).strip()
    if isinstance(f[0], bool) or not _PROYECTO.fullmatch(proyecto):
        raise ComapInvalido(f"{donde}: el proyecto {f[0]!r} no es un número, con `A1` si es una ampliación")
    tramite = _texto(f[1], CABECERA[1], donde).upper()
    if tramite not in TRAMITES:
        raise ComapInvalido(f"{donde}: el trámite {f[1]!r} no es ninguno de {list(TRAMITES)}")
    if not isinstance(f[2], datetime) or f[2] != datetime(f[2].year, f[2].month, f[2].day):
        raise ComapInvalido(f"{donde}: la fecha del acta es {f[2]!r}, se esperaba un día")
    estado, digitos = rut.validar_rut(f[4])
    if digitos is None:
        raise ComapInvalido(f"{donde}: el RUT no se puede leer ({estado})")
    return {
        "proyecto": proyecto,
        "tramite": tramite,
        "fecha": f[2].date(),
        "razon_social": _texto(f[3], CABECERA[3], donde),
        "rut": digitos,
        "rut_estado": estado,
        "sector": _texto(f[5], CABECERA[5], donde),
        "ministerio": _texto(f[6], CABECERA[6], donde),
        "decreto": _texto(f[7], CABECERA[7], donde),
        "inversion_total_ui": _numero(f[8], CABECERA[8], donde),
        "inversion_total_usd": _numero(f[9], CABECERA[9], donde),
        "inversion_promovida_usd": _numero(f[10], CABECERA[10], donde),
        "actividad": _texto(f[11], CABECERA[11], donde),
    }


def _celdas(fila: list) -> list:
    """La fila sin las celdas vacías del final. Un texto en blanco es una celda vacía."""
    limpia = [None if isinstance(c, str) and not c.strip() else c for c in fila]
    while limpia and limpia[-1] is None:
        limpia.pop()
    return limpia


def _proyectos(ruta: Path, hoja: str) -> list[dict]:
    filas: list[dict] = []
    vistos: set[str] = set()
    empezo = False
    for n, cruda in enumerate(hojas.iterar(ruta, hoja), 1):
        donde = f"{ruta.name}: hoja {hoja!r}, fila {n}"
        f = _celdas(cruda)
        if not empezo:
            empezo = f == CABECERA
            if not empezo and n >= FILAS_ANTES:
                break
            continue
        if not f:
            break  # el final de la tabla; que no falte nada lo controla la hoja `Resumen`
        if len(f) != len(CABECERA):
            raise ComapInvalido(f"{donde}: trae {len(f)} celdas, se esperaban {len(CABECERA)}")
        fila = _fila(f, donde)
        if fila["proyecto"] in vistos:
            raise ComapInvalido(f"{donde}: el proyecto {fila['proyecto']} aparece dos veces")
        vistos.add(fila["proyecto"])
        filas.append(fila)
    if not empezo:
        raise ComapInvalido(f"{ruta.name}: hoja {hoja!r}, no trae la cabecera {CABECERA}")
    if not filas:
        raise ComapInvalido(f"{ruta.name}: hoja {hoja!r}, no trae ningún proyecto")
    return filas


def _mes(celda: Any, donde: str) -> str:
    if isinstance(celda, datetime):
        return f"{celda.year}-{celda.month:02d}"
    m = _MES_CORTO.fullmatch(celda.strip()) if isinstance(celda, str) else None
    numero = _MESES.get(m.group(1).lower()) if m else None
    if not m or numero is None:
        raise ComapInvalido(f"{donde}: el mes {celda!r} no es una fecha ni «Set-25»")
    return f"20{m.group(2)}-{numero:02d}"


def _resumen_publicado(ruta: Path) -> tuple[dict[str, tuple[int, float]], tuple[int, float], list[str]]:
    """Lo que dice la hoja `Resumen`: `{mes: (cantidad, US$)}`, el total y las notas al pie."""
    meses: dict[str, tuple[int, float]] = {}
    total: Optional[tuple[int, float]] = None
    notas: list[str] = []
    empezo = False
    for n, cruda in enumerate(hojas.iterar(ruta, RESUMEN), 1):
        donde = f"{ruta.name}: hoja {RESUMEN!r}, fila {n}"
        f = _celdas(cruda)
        if not empezo:
            empezo = f == CABECERA_RESUMEN
            continue
        if not f:
            continue
        if total is not None:
            notas.append(_texto(f[0], "nota", donde))
            continue
        if len(f) != 3 or isinstance(f[1], bool) or not isinstance(f[1], int):
            raise ComapInvalido(f"{donde}: se esperaba mes, cantidad e inversión y vino {f}")
        valores = (f[1], _numero(f[2], CABECERA_RESUMEN[2], donde) * 1e6)
        if isinstance(f[0], str) and f[0].startswith("Total"):
            total = valores
            continue
        mes = _mes(f[0], donde)
        if mes in meses:
            raise ComapInvalido(f"{donde}: {mes} aparece dos veces")
        meses[mes] = valores
    if total is None:
        raise ComapInvalido(f"{ruta.name}: la hoja {RESUMEN!r} no trae la tabla por mes con su total")
    return meses, total, notas


def _cerrar(filas: list[dict], meses: dict[str, tuple[int, float]], total: tuple[int, float], ruta: Path) -> None:
    importes: dict[str, list[float]] = defaultdict(list)
    for f in filas:
        importes[f"{f['fecha']:%Y-%m}"].append(f["inversion_promovida_usd"])
    if set(importes) != set(meses):
        raise ComapInvalido(
            f"{ruta.name}: los meses de los proyectos no son los de {RESUMEN!r}: {sorted(set(importes) ^ set(meses))}"
        )
    leido = {mes: (len(v), math.fsum(v)) for mes, v in importes.items()}
    todo = (len(filas), math.fsum(f["inversion_promovida_usd"] for f in filas))
    for que, (n, usd), (n_dice, usd_dice) in [
        *((m, leido[m], meses[m]) for m in sorted(meses)),
        ("el total", todo, total),
    ]:
        if n != n_dice or abs(usd - usd_dice) > TOLERANCIA:
            raise ComapInvalido(
                f"{ruta.name}: {que} no cierra con la hoja {RESUMEN!r}: {n} proyectos por US$ {usd:.0f} contra "
                f"{n_dice} por US$ {usd_dice:.0f}"
            )


def leer(ruta: Path) -> dict:
    """`{"hoja": "Año 2025", "filas": [...], "notas": [...]}`, una fila por proyecto con las `COLUMNAS`.

    Se rechaza si la cantidad o la inversión de algún mes no es la que dice la hoja `Resumen`. No sale a la red."""
    ruta = Path(ruta)
    try:
        disponibles = hojas.nombres(ruta)
        if RESUMEN not in disponibles or disponibles[0] == RESUMEN:
            raise ComapInvalido(f"{ruta.name}: trae las hojas {disponibles}, se esperaba la de proyectos y {RESUMEN!r}")
        filas = _proyectos(ruta, disponibles[0])
        meses, total, notas = _resumen_publicado(ruta)
    except hojas.HojasInvalido as e:
        raise ComapInvalido(str(e)) from None
    _cerrar(filas, meses, total, ruta)
    return {"hoja": disponibles[0], "filas": filas, "notas": notas}


def resumen(filas: list[dict]) -> dict:
    """Cantidad, fechas e inversión promovida, en total y por ministerio y decreto. Sin nombres de empresas.

    `mayor_pct` es el peso del proyecto más grande en la inversión promovida (trampa 4)."""
    if not filas:
        raise ComapInvalido("resumen() necesita al menos un proyecto")
    total = math.fsum(f["inversion_promovida_usd"] for f in filas)
    por_ministerio: dict[str, list[float]] = defaultdict(list)
    for f in filas:
        por_ministerio[f["ministerio"]].append(f["inversion_promovida_usd"])
    return {
        "filas": len(filas),
        "ampliaciones": sum(f["tramite"] == "AMPLIACIÓN" for f in filas),
        "desde": min(f["fecha"] for f in filas),
        "hasta": max(f["fecha"] for f in filas),
        "ruts": len({f["rut"] for f in filas}),
        "ruts_que_no_validan": sum(f["rut_estado"] == "dv_no_valida" for f in filas),
        "inversion_promovida_usd": total,
        "mayor_pct": round(100 * max(f["inversion_promovida_usd"] for f in filas) / total, 1),
        "por_ministerio": {
            m: {"filas": len(v), "inversion_promovida_usd": math.fsum(v)}
            for m, v in sorted(por_ministerio.items(), key=lambda x: (-len(x[1]), x[0]))
        },
        "por_decreto": dict(Counter(f["decreto"] for f in filas).most_common()),
    }


def publicados() -> dict[int, str]:
    """`{año: URL}` de las planillas XLSX que ofrece hoy la página del MEF. **Sale a la red.**"""
    salen: dict[int, str] = {}
    for titulo, enlace in _DESCARGA.findall(red.pedir(PAGINA).decode("utf-8", "replace")):
        anios = re.findall(r"\b20\d{2}\b", titulo)
        if len(anios) != 1:
            raise ComapInvalido(f"{PAGINA}: el título {html.unescape(titulo)!r} no trae un solo año")
        anio = int(anios[0])
        if anio in salen:
            raise ComapInvalido(f"{PAGINA}: hay dos planillas de {anio}")
        salen[anio] = urljoin(PAGINA, html.unescape(enlace))
    if not salen:
        raise ComapInvalido(f"{PAGINA}: no ofrece ninguna planilla XLSX")
    return salen


def url_vigente(anio: Optional[int] = None) -> str:
    """La URL de la planilla de `anio`; sin él, la del último año publicado. **Sale a la red.**"""
    hay = publicados()
    elegido = max(hay) if anio is None else anio
    if elegido not in hay:
        raise ComapInvalido(f"no hay planilla XLSX de {elegido}; hay {sorted(hay)} (los años anteriores son PDF)")
    return hay[elegido]


def descargar(destino: Path, anio: Optional[int] = None) -> Path:
    """Baja la planilla de `anio` (la última, si no se dice) a `destino`. **Sale a la red.**"""
    return red.bajar(url_vigente(anio), Path(destino))


def sello(ruta: Path, *, url: Optional[str] = None, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello(_FUENTE, ruta=Path(ruta), url=url or PAGINA, filas=filas)


def cobertura_temporal(datos: dict) -> Cobertura:
    """Entre qué actas van los proyectos de lo que devuelve `leer()`."""
    return calcular(_FUENTE, "diaria", ((f["fecha"], f["proyecto"]) for f in datos["filas"]), motivo="fecha del acta")


REGISTRO: registro.Fuente = {
    "lector": "comap",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-30",
    "trampa": (
        "Es la recomendación, no la aprobación ni lo exonerado; un solo proyecto es el 78 % de la inversión de 2025; "
        "la hoja de 2025 declara 1.048.576 filas y trae 1.207 proyectos."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """El adaptador del informe semanal (`uydatos.verificar`): baja la última planilla y la valida."""
    ruta = descargar(Path(d) / "comap.xlsx")
    return {"ruta": ruta, **registro.forma(leer(ruta)["filas"])}


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.comap", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la planilla de un año (sale a la red)")
    b.add_argument("destino", type=Path)
    b.add_argument("--anio", type=int, help="por omisión, el último publicado")
    r = sub.add_parser("resumen", help="cantidad e inversión por ministerio y decreto, sin nombres")
    r.add_argument("archivo", type=Path)
    v = sub.add_parser("ver", help="una fila por proyecto")
    v.add_argument("archivo", type=Path)
    v.add_argument("--rut", help="solo los proyectos de este RUT")
    salida.opciones(v)
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.destino, args.anio))
        return 0
    en_tabla = args.orden == "ver" and salida.pide_tabla(v, args)
    datos = leer(args.archivo)
    filas = datos["filas"]
    if args.orden == "resumen":
        s = resumen(filas)
        print(f"{s['filas']} proyectos ({s['ampliaciones']} ampliaciones), actas del {s['desde']} al {s['hasta']}")
        print(f"inversión promovida: US$ {s['inversion_promovida_usd']:,.0f}; el mayor es el {s['mayor_pct']} %")
        print(f"RUT distintos: {s['ruts']}; proyectos cuyo RUT no valida: {s['ruts_que_no_validan']}")
        for m, x in s["por_ministerio"].items():
            print(f"  {m:<8} {x['filas']:>5}  US$ {x['inversion_promovida_usd']:,.0f}")
        return 0
    if args.rut is not None:
        estado, digitos = rut.validar_rut(args.rut)
        if digitos is None:
            raise ComapInvalido(f"el RUT {args.rut!r} no se puede leer ({estado})")
        filas = [f for f in filas if f["rut"] == digitos]
    if en_tabla:
        t = salida.tabla(filas, COLUMNAS)
        copia = sello(args.archivo, filas=len(datos["filas"]))
        salida.emitir(args, t, copia, lector="comap", cobertura=cobertura_temporal(datos))
        return 0
    for f in filas:
        usd = f["inversion_promovida_usd"]
        print(f"{f['fecha']}  {f['proyecto']:<8} {f['rut']}  US$ {usd:>16,.0f}  {f['razon_social']}")
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))
