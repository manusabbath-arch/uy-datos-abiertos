"""Niveles de deuda y activos del Gobierno Central del MEF (Unidad de Gestión de Deuda), trimestre por trimestre.

La planilla XLSX de la UGD (`niveles-de-deuda-esp-<mes>-<año>.xlsx`) tiene una sola hoja, `CG Debt Stock esp`,
con tres bloques de cinco indicadores por trece períodos: deuda bruta, activos financieros (liquidez de tesorería
y otros activos) y deuda neta, en millones de USD, miles de millones de UYU y porcentaje del PIB. Medido el
23/12/2026: 24.005 bytes, sha256 `9fef6472aa292854c31d11d28eeba9100352b0f09eb021734a7278a3c8203eb0`, 195 filas
largas (3 unidades × 5 indicadores × 13 períodos): 2016 a 2025 anuales y `2026 Trim. 1` a `2026 Trim. 3`.

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **El nombre del XLSX cambia cada trimestre.** `niveles-de-deuda-esp-setiembre-2026.xlsx` no es una URL fija:
   `url_vigente` resuelve el enlace desde la página estable de la UGD y rechaza si hay cero o más de un enlace.
2. **La hoja declara 30 filas por 222 columnas.** La columna A está vacía, las etiquetas y los títulos de unidad
   viven en la columna B, los bloques se separan con filas en blanco y hay 207 columnas vacías al final (las
   útiles son B a O). El lector lee cada bloque desde su título y rechaza datos fuera de los tres bloques.
3. **Los sub-rubros traen espacios iniciales** (`'   Liquidez de Tesorería'`, `'   Otros Activos'`). Se normalizan
   con `.strip()` y se exige el orden exacto de los cinco indicadores en cada bloque.
4. **El último período del bloque `% de PIB` trae ` (*)` y la nota al pie `*Preliminar`.** Se normaliza el
   identificador del período (`2026 Trim. 3`) y la fila devuelve `preliminar: True`; los otros bloques y períodos
   devuelven `False`. Un período fuera de formato o repetido rechaza la planilla.
5. **La cabecera del bloque `% de PIB` son fórmulas para los años.** Las celdas C..K de la fila 22 son `=+C4`
   hasta `=+K4` con el valor cacheado; se lee el XLSX con `data_only=True` (como todo `hojas.leer`) y se
   rechaza si el caché no está. Una copia guardada con las fórmulas sin recalcular no tiene períodos debajo.
6. **El XLSX trae tres unidades en la misma hoja y los valores son stocks a fin de cada período.** Dólares y pesos
   van en columnas separadas, no convertidos ni sumados; la unidad es una columna de la salida larga.
7. **Los cocientes de `% de PIB` los calcula la fuente con numerador y denominador en pesos.** La nota de la hoja
   lo declara; el lector devuelve el cociente publicado y no lo recalcula.
8. **Los totales tienen que cerrar.** En las tres unidades y los 13 períodos, la deuda neta es la bruta menos los
   activos, y los activos son la liquidez más los otros (medido el 26/12/2026: la diferencia mayor es 1,5e-14). Si
   una de las dos cuentas se aparta más de `TOLERANCIA`, se rechaza la planilla entera.

Uso:
    python -m uydatos.mef_deuda bajar datos/deuda.xlsx
    python -m uydatos.mef_deuda resumen datos/deuda.xlsx
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path
from typing import Any, Optional, Sequence
from urllib.parse import urljoin

from uydatos import errores, hojas, procedencia, red, registro
from uydatos.errores import DatosInvalidos

PAGINA = "https://deuda.mef.gub.uy/29612/14/areas/niveles-de-deuda.html"
# La última URL conocida, por si la página no responde. Cambia cada trimestre.
URL_RESPALDO = "https://deuda.mef.gub.uy/innovaportal/file/29612/29/niveles-de-deuda-esp-setiembre-2026.xlsx"
HOJA = "CG Debt Stock esp"
TITULOS = {
    "(en millones de dólares, a fin de cada período)": "usd_millones",
    "(en miles de millones de pesos, a fin de cada período)": "uyu_miles_millones",
    "(en % de PIB)": "pct_pib",
}
INDICADORES = ("Deuda Bruta", "Activos Financieros", "Liquidez de Tesorería", "Otros Activos", "Deuda Neta")
COLUMNAS = ["periodo", "unidad", "indicador", "valor", "preliminar"]
# Por encima del ruido de punto flotante y muy por debajo de cualquier cifra publicada.
TOLERANCIA = 1e-6
_ENLACE = re.compile(r'href="([^"]*niveles-de-deuda[^"]*\.xlsx)"')
_PRELIMINAR = re.compile(r"^(?P<periodo>.+?)\s*\(\*\)$")
_PERIODO = re.compile(r"^(?P<anio>\d{4})(?: Trim\. (?P<trim>[1-4]))?$")


class MefDeudaInvalido(DatosInvalidos):
    """La planilla del MEF no tiene la forma que el lector exige."""


def _texto(celda: object) -> Optional[str]:
    if celda is None:
        return None
    texto = " ".join(str(celda).split())
    return texto or None


def _periodos(fila: list, ruta: Path, n: int) -> tuple[list[str], list[bool]]:
    periodos: list[str] = []
    preliminares: list[bool] = []
    claves: list[tuple[int, int]] = []
    vacio = False
    for celda in fila[2:]:
        if celda is None or (isinstance(celda, str) and not celda.strip()):
            vacio = True
            continue
        if vacio:
            raise MefDeudaInvalido(f"{ruta.name} fila {n}: hay un período después de una celda vacía")
        if isinstance(celda, bool) or not isinstance(celda, (int, str)):
            raise MefDeudaInvalido(f"{ruta.name} fila {n}: período ilegible {celda!r}")
        texto = " ".join(str(celda).split())
        marca = _PRELIMINAR.match(texto)
        preliminar = marca is not None
        if marca:
            texto = marca.group("periodo").strip()
        m = _PERIODO.match(texto)
        if not m:
            raise MefDeudaInvalido(f"{ruta.name} fila {n}: período {celda!r} no es un año ni «AAAA Trim. N»")
        clave = (int(m.group("anio")), int(m.group("trim") or 0))
        if claves and clave <= claves[-1]:
            raise MefDeudaInvalido(f"{ruta.name} fila {n}: período {texto!r} repetido o fuera de orden")
        claves.append(clave)
        periodos.append(texto)
        preliminares.append(preliminar)
    if not periodos:
        raise MefDeudaInvalido(f"{ruta.name} fila {n}: la cabecera no trae períodos")
    return periodos, preliminares


def _cerrar(valores: dict[str, list[float]], periodos: list[str], unidad: str, ruta: Path) -> None:
    """Las dos cuentas de la planilla, período por período. Toda cifra entra en al menos una."""
    for j, periodo in enumerate(periodos):
        bruta, activos, liquidez, otros, neta = (valores[i][j] for i in INDICADORES)
        for nombre, valor, cuenta, esperado in (
            ("Activos Financieros", activos, "Liquidez de Tesorería + Otros Activos", liquidez + otros),
            ("Deuda Neta", neta, "Deuda Bruta − Activos Financieros", bruta - activos),
        ):
            if abs(valor - esperado) > TOLERANCIA:
                raise MefDeudaInvalido(
                    f"{ruta.name}: {periodo} ({unidad}), {nombre} {valor!r} no coincide con {cuenta} ({esperado!r})"
                )


def leer(ruta: Path) -> dict:
    """Devuelve las filas largas de la hoja (ver el docstring del módulo).

    Cada fila trae `periodo`, `unidad` (`usd_millones`, `uyu_miles_millones` o `pct_pib`), `indicador`, `valor`
    y `preliminar`. La salida es `{"filas", "unidades", "indicadores", "periodos", "desde", "hasta"}`.
    """
    ruta = Path(ruta)
    try:
        nombres = hojas.nombres(ruta)
        if HOJA not in nombres:
            raise MefDeudaInvalido(f"{ruta.name}: no tiene la hoja `{HOJA}`: {nombres}")
        filas = hojas.leer(ruta, HOJA)
    except hojas.HojasInvalido as e:
        raise MefDeudaInvalido(str(e)) from None
    resultado: list[dict] = []
    consumidas: set[int] = set()
    vistos: set[str] = set()
    periodos_ref: Optional[list[str]] = None
    i = 0
    while i < len(filas):
        fila = filas[i]
        titulo = _texto(fila[1]) if len(fila) > 1 else None
        if titulo not in TITULOS:
            i += 1
            continue
        unidad = TITULOS[titulo]
        if unidad in vistos:
            raise MefDeudaInvalido(f"{ruta.name}: el bloque {unidad!r} aparece dos veces")
        vistos.add(unidad)
        if len(filas) <= i + 6:
            raise MefDeudaInvalido(f"{ruta.name} fila {i + 1}: al bloque {unidad!r} le faltan filas")
        n_cabecera = i + 2
        periodos, preliminares = _periodos(filas[i + 1], ruta, n_cabecera)
        if periodos_ref is None:
            periodos_ref = periodos
        elif periodos != periodos_ref:
            raise MefDeudaInvalido(
                f"{ruta.name} fila {n_cabecera}: los períodos de {unidad!r} no coinciden con los del primer bloque"
            )
        consumidas.update(range(i, i + 7))
        limite = 2 + len(periodos)
        valores: dict[str, list[float]] = {indicador: [] for indicador in INDICADORES}
        for k, indicador in enumerate(INDICADORES):
            idx = i + 2 + k
            n = idx + 1
            datos = filas[idx]
            etiqueta = _texto(datos[1]) if len(datos) > 1 else None
            if etiqueta != indicador:
                raise MefDeudaInvalido(
                    f"{ruta.name} fila {n}: el indicador es {etiqueta!r}, se esperaba {indicador!r} en {unidad}"
                )
            if any(c is not None and not (isinstance(c, str) and not c.strip()) for c in datos[limite:]):
                raise MefDeudaInvalido(
                    f"{ruta.name} fila {n}: hay valores fuera de los {len(periodos)} períodos de la cabecera"
                )
            for j, (periodo, preliminar) in enumerate(zip(periodos, preliminares)):
                crudo = datos[2 + j] if len(datos) > 2 + j else None
                if (
                    isinstance(crudo, bool)
                    or not isinstance(crudo, (int, float))
                    or not math.isfinite(crudo)
                    or not crudo > 0
                ):
                    raise MefDeudaInvalido(
                        f"{ruta.name} fila {n}: {periodo}, {indicador} ({unidad}) {crudo!r} no es un número positivo"
                    )
                valores[indicador].append(float(crudo))
                resultado.append(
                    {
                        "periodo": periodo,
                        "unidad": unidad,
                        "indicador": indicador,
                        "valor": float(crudo),
                        "preliminar": preliminar,
                    }
                )
        _cerrar(valores, periodos, unidad, ruta)
        i += 7
    faltan = sorted(set(TITULOS.values()) - vistos)
    if faltan:
        raise MefDeudaInvalido(f"{ruta.name}: faltan los bloques {faltan} en la hoja `{HOJA}`")
    for idx, fila in enumerate(filas):
        if idx in consumidas:
            continue
        if any(c is not None and not (isinstance(c, str) and not c.strip()) for c in fila[2:]):
            raise MefDeudaInvalido(f"{ruta.name} fila {idx + 1}: hay datos fuera de los bloques de la hoja `{HOJA}`")
    unidades = list(dict.fromkeys(f["unidad"] for f in resultado))
    periodos = periodos_ref or []
    return {
        "filas": resultado,
        "unidades": unidades,
        "indicadores": list(INDICADORES),
        "periodos": periodos,
        "desde": periodos[0],
        "hasta": periodos[-1],
    }


def url_vigente() -> str:
    """La URL del XLSX que la UGD publica hoy, sacada de su página. **Sale a la red.**"""
    try:
        html = red.pedir(PAGINA).decode("utf-8", "replace")
    except OSError:
        return URL_RESPALDO
    enlaces = sorted({urljoin(PAGINA, e) for e in _ENLACE.findall(html)})
    if len(enlaces) != 1:
        raise MefDeudaInvalido(f"{PAGINA}: {len(enlaces)} enlaces a la planilla de deuda, se esperaba 1")
    return enlaces[0]


def descargar(destino: Path, url: Optional[str] = None) -> Path:
    """Baja la planilla a `destino`. **Sale a la red.**"""
    return red.bajar(url or url_vigente(), Path(destino))


def resumen(leido: Any) -> dict:
    """Filas, unidades, indicadores, períodos, preliminares y extremos por unidad de lo leído."""
    filas = leido["filas"] if isinstance(leido, dict) and "filas" in leido else list(leido)
    if not filas:
        raise MefDeudaInvalido("resumen() necesita al menos una fila: la tabla vino vacía")
    unidades = list(dict.fromkeys(f["unidad"] for f in filas))
    indicadores = list(dict.fromkeys(f["indicador"] for f in filas))
    periodos = list(dict.fromkeys(f["periodo"] for f in filas))
    extremos = {}
    for unidad in unidades:
        valores = [f["valor"] for f in filas if f["unidad"] == unidad]
        extremos[unidad] = {"min": min(valores), "max": max(valores)}
    return {
        "filas": len(filas),
        "unidades": unidades,
        "indicadores": indicadores,
        "periodos": len(periodos),
        "desde": periodos[0],
        "hasta": periodos[-1],
        "preliminares": sum(1 for f in filas if f["preliminar"]),
        "extremos": extremos,
    }


def sello(ruta: Path, filas: Any = None, *, url: Optional[str] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha, sha256, bytes y filas. Con `url` no sale a la red."""
    if filas is not None and not isinstance(filas, int):
        filas = len(filas["filas"] if isinstance(filas, dict) else filas)
    return procedencia.sello(
        "MEF, Unidad de Gestión de Deuda — deuda y activos del Gobierno Central",
        ruta=Path(ruta),
        url=url,
        filas=filas,
    )


REGISTRO: registro.Fuente = {
    "lector": "mef_deuda",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-23",
    "trampa": (
        "El nombre del XLSX cambia cada trimestre y se resuelve en la página de la UGD; las etiquetas están "
        "en la columna B con espacios iniciales y el último período del bloque % de PIB trae « (*)»."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """El adaptador del informe semanal (`uydatos.verificar`): baja el XLSX vigente y lo valida."""
    ruta = descargar(Path(d) / "mef_deuda.xlsx")
    return {"ruta": ruta, **registro.forma(leer(ruta)["filas"])}


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.mef_deuda", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja el XLSX vigente (sale a la red)")
    b.add_argument("destino", type=Path)
    r = sub.add_parser("resumen", help="filas, unidades, períodos y extremos por unidad")
    r.add_argument("archivo", type=Path)
    args = ap.parse_args(argv)
    try:
        if args.orden == "bajar":
            print(descargar(args.destino))
            return 0
        leido = leer(args.archivo)
        res = resumen(leido)
        print(
            f"{res['filas']} filas, {len(res['unidades'])} unidades, {res['periodos']} períodos "
            f"de {res['desde']} a {res['hasta']}"
        )
        print("  unidades: " + ", ".join(res["unidades"]))
        print("  indicadores: " + ", ".join(res["indicadores"]))
        print(f"  preliminares: {res['preliminares']}")
        for unidad, e in res["extremos"].items():
            print(f"  {unidad}: {e['min']} .. {e['max']}")
        return 0
    except (MefDeudaInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(errores.correr(main))
