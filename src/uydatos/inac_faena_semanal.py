"""Faena semanal de bovinos y ovinos en establecimientos habilitados de INAC, semana a semana desde 2005.

La fuente es la página «Faena» del Instituto Nacional de Carnes
(`https://www.inac.uy/innovaportal/v/5539/37/innova.bs/faena`), que enlaza una única planilla:
`https://www.inac.uy/innovaportal/file/11998/1/evolucion-semanal-de-faena.xlsx`. Se publica en el
sitio de INAC, no en el catálogo nacional de datos abiertos, y se reescribe **en la misma URL** todas
las semanas: la dirección no cambia, el archivo sí. Según los términos y condiciones del portal de
INAC (`https://www.inac.uy/innovaportal/v/14571/37/innova.bs/terminos-y-condiciones-de-uso-del-portal-del-instituto-nacional-de-carnes-inac`),
el lector trabaja sobre una copia local: no publica una URL pública de datos ni redistribuye el archivo.

Medido el 24/12/2026 (hora de Montevideo): 300.663 bytes, sha256
`d936d2a37646b0accb7416117c18660f37f0143b6c4ec369d7a69f4c6b0d2fdd`, XLSX (firma `PK`, 26 columnas
declaradas en cada hoja). Tiene **dos hojas**, `Bovinos` y `Ovinos` (no hay hoja de porcinos), con 1384
y 1382 filas de hoja: 7 filas de título y cabecera, 1146 filas de datos (filas 9 a 1154) y el resto
vacías. Las dos hojas traen las mismas 1146 semanas, de la que cierra el 08/01/2005 a la que cierra el
19/12/2026, en el orden de la planilla. Columnas de `Bovinos`: `Novillos`, `Vacas`, `Vaquillonas`,
`Terneros`, `Toros` y `Total`; de `Ovinos`: `Borregos`, `Capones`, `Carneros`, `Corderos`, `Ovejas` y
`Total`. Todas en **número de cabezas** por semana (domingo a sábado; las dos primeras columnas, sin
encabezado, son la fecha de inicio y la de cierre).

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **Cinco filas tienen fechas incoherentes, y se conservan tal cual.** Medido: en 5 de las 1146 filas
   `fin - inicio` no son 6 días: la del 27/12/2015 termina el **02/01/2015** (el año del cierre está mal:
   -359 días), las del 07/02/2021 y 14/02/2021 cierran el 13/03 y el 20/03/2021 (34 días), la del
   21/03/2021 al 28/03/2021 dura 7 días y la del 29/03/2021 al 03/04/2021 dura 5. Por eso la fecha de
   inicio se repite dos veces (07/02/2021 y 14/02/2021) y la serie de cierres tiene 4 saltos; la fecha
   de **cierre** sí es única en las 1146 filas. El lector usa el cierre como clave `semana`, expone
   `inicio` sin corregirlo y devuelve las filas en el orden de la hoja: no reordena ni repara.
2. **Cuatro celdas traen media cabeza.** Medido: en `Bovinos`, las semanas que cierran el 24/01/2026 y el
   31/01/2026 tienen `Vacas` 18137,5 y 18146,5 y `Total` 46081,5 y 49447,5. Una cantidad de cabezas no
   es entera, pero rechazar el archivo entero dejaría afuera toda la serie: los valores se devuelven sin
   redondear y la columna no exige entero a propósito. El rango aceptado es amplio, de 0 a 999.999
   cabezas (máximo medido: 86.170, total de ovinos); un 0 es dato y un vacío es `None`.
3. **El `Total` no siempre es la suma de las categorías.** Medido: en `Bovinos`, 4 de las 1146 filas
   difieren: 26/02/2023 a 04/03/2023 da 45.173 contra 45.174 (-1), 05/03/2023 a 11/03/2023 da 47.347
   contra 47.348 (-1), 19/03/2023 a 25/03/2023 da **44.595 contra 44.525 (+70)** y 12/11/2023 a
   18/11/2023 da 56.834 contra 56.835 (-1). En `Ovinos` no hay ninguna diferencia. No se recalcula ni
   se exige la identidad: el total se devuelve como lo publica INAC.
4. **32 celdas vacías en `Ovinos`, y tres ceros que no son vacíos.** Medido: 26 vacíos en `Carneros`,
   5 en `Borregos` y 1 en `Corderos`, todos en filas con fechas y total; por ejemplo la semana al
   11/04/2020 tiene `Borregos` y `Carneros` vacíos y total 119, y la del 02/05/2020 tiene además
   `Corderos` vacío y total 520. Los vacíos salen `None`, nunca `0`. En cambio `Carneros` tiene **tres
   ceros reales** (semanas al 03/01/2009, 06/07/2019 y 27/07/2019), que se devuelven como 0. En
   `Bovinos` no hay ninguna celda vacía ni ningún cero.
5. **La planilla declara 26 columnas pero solo 8 tienen datos.** Medido: las columnas 9 a 26 están
   vacías en todas las filas; un valor en cualquiera de ellas rechaza el archivo en vez de ignorarse,
   porque sería una categoría nueva. También rechaza una hoja de más (por ejemplo `Porcinos`), una hoja
   de menos, un título o una categoría renombrada: la cabecera se verifica por posición y texto exacto.
6. **Las hojas tienen que estar alineadas.** Medido: `Bovinos` y `Ovinos` traen las mismas 1146 semanas
   con idénticas fechas de inicio y cierre. Si una hoja cambia una fecha o pierde una semana, la
   lectura rechaza en lugar de emparejar semanas distintas.
7. **INAC corrige semanas ya publicadas.** Medido el 29/12/2026 contra la copia del 24/12: cambiaron los ovinos de las
   semanas al 05/12, 12/12 y 19/12/2026 (el total de la última, de 28.221 a 28.069) y ningún otro dato. Una cifra de
   las últimas semanas se cita con la fecha de la copia.

El contrato
-----------
Cada fila devuelta tiene `semana` (fecha de cierre, `AAAA-MM-DD`), `inicio` (fecha de apertura,
`AAAA-MM-DD`), `bovinos` y `ovinos`, estos dos con las cinco categorías y `total` como enteros o
`None` (las cuatro medias cabezas quedan como decimal `.5`). Se rechaza con `FaenaSemanalInvalida`
(hereda de `uydatos.errores.DatosInvalidos`) una hoja ausente o de más, un título o una cabecera que
no coincidan, datos más allá de la columna 8, una fecha que no sea fecha o que traiga hora, una semana
de cierre repetida, hojas desalineadas, un valor no numérico, negativo, no finito o mayor o igual a
999.999, y una planilla con menos de 1000 semanas (la real trae 1146). Las filas vacías del final se
saltean y se cuentan.

La red
------
Solo se sale por `uydatos.red`: `url_vigente()` lee la página de faena y exige exactamente un enlace a
la planilla; si la página no responde se usa `URL_RESPALDO`, la última URL conocida. `descargar()`
baja el archivo. El archivo cambia cada semana y el sha256 con él; por eso el test de red fija la forma
y la fecha mínima, nunca un sha exacto. `sello()` cita fuente, URL, fecha de la copia, sha256, bytes y
filas; no hay cifras calculadas.

Uso:
    python -m uydatos.inac_faena_semanal bajar faena_semanal.xlsx
    python -m uydatos.inac_faena_semanal ver faena_semanal.xlsx 2026-12-06 2026-12-19
"""

from __future__ import annotations

import argparse
import datetime
import math
import re
import sys
from pathlib import Path
from typing import Optional, Sequence

from uydatos import errores, hojas, procedencia, red, registro
from uydatos.errores import DatosInvalidos

PAGINA = "https://www.inac.uy/innovaportal/v/5539/37/innova.bs/faena"
NOMBRE = "evolucion-semanal-de-faena.xlsx"
# La última URL conocida, por si la página no responde.
URL_RESPALDO = "https://www.inac.uy/innovaportal/file/11998/1/evolucion-semanal-de-faena.xlsx"
HOJAS = ("Bovinos", "Ovinos")
FILA_TITULO = 2  # 0-based: la fila 3 de la hoja
FILA_CABECERA = 7  # 0-based: la fila 8 de la hoja
PRIMERA_FILA_DE_DATOS = 8  # 0-based: fila 9
SEMANAS_MINIMAS = 1000
MAXIMO = 1_000_000  # cabezas por semana: el máximo medido es 86.170
TITULOS = {"Bovinos": "FAENA SEMANAL DE BOVINOS", "Ovinos": "FAENA SEMANAL DE OVINOS"}
SUBTITULO = "EN ESTABLECIMIENTOS HABILITADOS A NIVEL NACIONAL"
UNIDAD = "En número de cabezas"
DESDE = "Desde el 02/01/2005"

#: hoja -> {posición de la columna: (clave, texto exacto de la fila 8)}
COLUMNAS = {
    "Bovinos": {
        2: ("novillos", "Novillos"),
        3: ("vacas", "Vacas"),
        4: ("vaquillonas", "Vaquillonas"),
        5: ("terneros", "Terneros"),
        6: ("toros", "Toros"),
        7: ("total", "Total"),
    },
    "Ovinos": {
        2: ("borregos", "Borregos"),
        3: ("capones", "Capones"),
        4: ("carneros", "Carneros"),
        5: ("corderos", "Corderos"),
        6: ("ovejas", "Ovejas"),
        7: ("total", "Total"),
    },
}
_ENLACE = re.compile(r'href="([^"]*evolucion-semanal-de-faena\.xlsx)"')


class FaenaSemanalInvalida(DatosInvalidos):
    """La planilla no tiene la forma que el lector exige."""


def _texto(celda: object) -> Optional[str]:
    return " ".join(str(celda).split()) if celda not in (None, "") else None


def _fecha(celda: object, donde: str, campo: str) -> datetime.date:
    if isinstance(celda, datetime.datetime):
        if celda.time() != datetime.time(0, 0):
            raise FaenaSemanalInvalida(f"{donde}: la fecha de {campo} {celda!r} tiene hora")
        return celda.date()
    if isinstance(celda, datetime.date):
        return celda
    raise FaenaSemanalInvalida(f"{donde}: la fecha de {campo} {celda!r} no es una fecha")


def _cabeza(celda: object, donde: str, nombre: str) -> Optional[int | float]:
    if celda in (None, ""):
        return None
    if isinstance(celda, bool) or not isinstance(celda, (int, float)) or not math.isfinite(celda):
        raise FaenaSemanalInvalida(f"{donde}: {nombre} {celda!r} no es un número")
    if not 0 <= celda < MAXIMO:
        raise FaenaSemanalInvalida(f"{donde}: {nombre} {celda!r} no es una cantidad entre 0 y {MAXIMO}")
    return int(celda) if celda == int(celda) else float(celda)


def _leer_hoja(ruta: Path, hoja: str) -> list[dict]:
    filas = hojas.leer(ruta, hoja)
    if len(filas) <= PRIMERA_FILA_DE_DATOS or any(len(f) < 8 for f in filas[:PRIMERA_FILA_DE_DATOS]):
        raise FaenaSemanalInvalida(f"{ruta.name}: la hoja `{hoja}` no tiene la forma esperada")
    for n, f in enumerate(filas, 1):
        for pos, v in enumerate(f[8:], 9):
            if v not in (None, ""):
                raise FaenaSemanalInvalida(
                    f"{ruta.name}: la hoja `{hoja}`, fila {n}, tiene {v!r} en la columna {pos}: "
                    "la planilla cambió de forma"
                )
    esperado = [
        (FILA_TITULO, TITULOS[hoja]),
        (PRIMERA_FILA_DE_DATOS - 4, UNIDAD),
        (PRIMERA_FILA_DE_DATOS - 2, DESDE),
    ]
    for pos, texto in esperado:
        real = _texto(filas[pos][0])
        if real != texto:
            raise FaenaSemanalInvalida(
                f"{ruta.name}: la hoja `{hoja}`, fila {pos + 1}, dice {real!r} y no dice {texto!r}"
            )
    if _texto(filas[FILA_TITULO + 1][0]) != SUBTITULO:
        raise FaenaSemanalInvalida(
            f"{ruta.name}: la hoja `{hoja}`, fila {FILA_TITULO + 2}, dice {filas[FILA_TITULO + 1][0]!r} "
            f"y no dice {SUBTITULO!r}"
        )
    cabecera = filas[FILA_CABECERA]
    for pos, (clave, texto) in COLUMNAS[hoja].items():
        real = _texto(cabecera[pos])
        if real != texto:
            raise FaenaSemanalInvalida(
                f"{ruta.name}: la hoja `{hoja}`, columna {pos}, dice {real!r} y se esperaba {texto!r} "
                f"({clave}): la planilla cambió de forma"
            )
    semanas: dict[str, dict] = {}
    salida: list[dict] = []
    for n, f in enumerate(filas[PRIMERA_FILA_DE_DATOS:], PRIMERA_FILA_DE_DATOS + 1):
        if not any(c not in (None, "") for c in f[:8]):
            continue  # una fila vacía no es un dato
        donde = f"{ruta.name}: hoja `{hoja}`, fila {n}"
        inicio = _fecha(f[0], donde, "inicio")
        fin = _fecha(f[1], donde, "cierre")
        clave = fin.isoformat()
        if clave in semanas:
            raise FaenaSemanalInvalida(f"{donde}: la semana {clave} aparece dos veces")
        fila = {
            "semana": clave,
            "inicio": inicio.isoformat(),
            "valores": {
                nombre: _cabeza(f[pos] if pos < len(f) else None, donde, nombre)
                for pos, (nombre, _) in COLUMNAS[hoja].items()
            },
        }
        semanas[clave] = fila
        salida.append(fila)
    return salida


def leer(ruta: Path) -> list[dict]:
    """Las semanas de la planilla, en el orden de la hoja: `semana` (cierre), `inicio`, `bovinos` y `ovinos`."""
    ruta = Path(ruta)
    try:
        nombres = hojas.nombres(ruta)
        if nombres != list(HOJAS):
            raise FaenaSemanalInvalida(f"{ruta.name}: las hojas son {nombres} y se esperaban {list(HOJAS)}")
        por_hoja = {nombre: _leer_hoja(ruta, nombre) for nombre in HOJAS}
    except hojas.HojasInvalido as e:
        raise FaenaSemanalInvalida(str(e)) from None
    bovinos, ovinos = por_hoja["Bovinos"], por_hoja["Ovinos"]
    if len(bovinos) != len(ovinos):
        raise FaenaSemanalInvalida(
            f"{ruta.name}: las hojas no coinciden: Bovinos trae {len(bovinos)} semanas y Ovinos {len(ovinos)}"
        )
    semanas: list[dict] = []
    for b, o in zip(bovinos, ovinos):
        if (b["semana"], b["inicio"]) != (o["semana"], o["inicio"]):
            raise FaenaSemanalInvalida(
                f"{ruta.name}: las hojas no coinciden en {b['semana']}: Bovinos dice "
                f"{(b['inicio'], b['semana'])} y Ovinos {(o['inicio'], o['semana'])}"
            )
        semanas.append({"semana": b["semana"], "inicio": b["inicio"], "bovinos": b["valores"], "ovinos": o["valores"]})
    if len(semanas) < SEMANAS_MINIMAS:
        raise FaenaSemanalInvalida(
            f"{ruta.name}: trae {len(semanas)} semanas, no es la serie de faena semanal "
            f"(se esperaban {SEMANAS_MINIMAS} o más)"
        )
    return semanas


def url_vigente() -> str:
    """La URL del XLSX que INAC publica hoy, sacada de su página de faena. **Sale a la red.**"""
    try:
        html = red.pedir(PAGINA).decode("utf-8", "replace")
    except OSError:
        return URL_RESPALDO
    enlaces = sorted(set(_ENLACE.findall(html)))
    if len(enlaces) != 1:
        raise FaenaSemanalInvalida(f"{PAGINA}: {len(enlaces)} enlaces a la faena semanal, se esperaba 1")
    return enlaces[0] if enlaces[0].startswith("http") else "https://www.inac.uy" + enlaces[0]


def descargar(destino: Path, url: Optional[str] = None) -> Path:
    """Baja la planilla a `destino`. **Sale a la red.**"""
    return red.bajar(url or url_vigente(), destino)


def sello(ruta: Path, *, url: Optional[str] = None, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256, bytes y filas."""
    return procedencia.sello("INAC, faena semanal por especie", ruta=Path(ruta), url=url, filas=filas)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.inac_faena_semanal", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la planilla de faena semanal (sale a la red)")
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="los totales de bovinos y ovinos entre dos semanas de un archivo")
    v.add_argument("archivo", type=Path)
    v.add_argument("desde")
    v.add_argument("hasta")
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.destino))
        return 0
    try:
        semanas = leer(args.archivo)
    except (FaenaSemanalInvalida, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    print(f"# {len(semanas)} semanas, {semanas[0]['semana']} a {semanas[-1]['semana']}")
    for s in semanas:
        if args.desde <= s["semana"] <= args.hasta:
            print(s["semana"], "bovinos", s["bovinos"]["total"], "ovinos", s["ovinos"]["total"])
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "inac_faena_semanal",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-24",
    "trampa": (
        "Dos hojas (Bovinos y Ovinos, sin porcinos) y 26 columnas de las que solo 8 tienen datos; 5 filas "
        "con fechas incoherentes (una termina el 02/01/2015), 4 celdas con media cabeza, 32 vacíos en "
        "Ovinos y 4 totales de Bovinos que no suman sus categorías."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """Las semanas de la faena semanal: 1146 desde 2005, con bovinos y ovinos en la misma fila."""
    ruta = descargar(d / "faena_semanal.xlsx")
    return {"ruta": ruta, **registro.forma(leer(ruta))}
