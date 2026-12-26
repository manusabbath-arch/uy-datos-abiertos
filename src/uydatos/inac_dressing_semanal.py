"""Pesos promedio, rendimiento y dressing semanales de la faena de INAC, desde 2013-09-28.

La página «Faena» de INAC (`https://www.inac.uy/innovaportal/v/5539/37/innova.bs/faena`)
enlaza `serie-semanal-de-dressing.xlsx`
(`https://www.inac.uy/innovaportal/file/14989/1/serie-semanal-de-dressing.xlsx`). Se reescribe
semanalmente en la misma URL: la fecha de corte es el último sábado de la serie.

Medido el 24/12/2026 (hora de Montevideo): **3.449.100 bytes**, sha256
`85ae5002c5bb9bd638bc52ca43fe633e501c8612e56e84fb8cc561d016ef5bc6`. Es un XLSX de dos hojas:
`Grafico` (69 filas x 6 columnas) y `DCP3 BDD` (32.033 filas x 15 columnas). La tabla está en
`DCP3 BDD`: filas 1 a 6 con título, institución y «Desde 28/09/2013»; cabecera en la fila 7;
**32.026 filas de datos** (fila 8 a 32.033): **689 semanas seguidas**, del sábado 2013-09-28 al
sábado 2026-12-05, dos categorías (`Novillos` 15.617 filas, `Vacas` 16.408), un `TOTAL` y hasta 32
establecimientos por semana y categoría. Tras descartar dos pares de filas idénticas quedan
**32.024 filas únicas** (1.377 de total y 30.647 de establecimiento).

Tiempo y memoria medidos con este entorno: abrir el libro con `hojas.leer` pide **314 MB de pico**
(las 32.000 filas de la hoja más el resto del libro se materializan enteras). Leer solo la hoja
necesaria con el motor de `hojas` en `read_only`, como hace `ine_ech`, baja el pico a **58 a 99 MB**
y tarda entre 1,7 s y 6,9 s según la carga del contenedor (medido el 24/12/2026); eso hace este
lector. La primera hoja es un pivote viejo y no se toca.

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **La primera hoja `Grafico` es un pivote truncado y solo de Novillos.** Trae 60 semanas de
   2013-09-28 a 2014-11-15, dos columnas de rendimiento y una fila `Total general`. Leer la primera
   hoja (o caer en ella si falta la otra) devuelve una serie creíble de dos años. El lector exige la
   hoja `DCP3 BDD` por su nombre exacto; si no está, rechaza y lista las hojas que hay.
2. **Cinco columnas de la izquierda se calculan con fórmulas y no son confiables.** En la planilla
   hay 52.167 celdas de fórmula: `Fin` (=`Ini`+6) en 987 filas, `Semana` (`WEEKNUM`), `Año`
   (`YEAR`), `Trimestre` y `Mes` (`MONTH`) en 12.790 filas cada una, y 16 en `Ini`. El resto está
   escrito a mano. Medido contra la fecha de `Fin`: 6.767 filas no coinciden con el año-semana ISO,
   169 tienen otro `Año`, 2.180 tienen otro `Trimestre` o `Mes`, y dos fechas traen dos números de
   semana distintos (`2025-02-22`: 7 y 8; `2026-09-12`: 35 y 36). Además `Ini` no es `Fin` menos 6
   días en 687 filas (bloques con el año corrido, 50 filas de 2016, 49 de 2017, 2018-2019, etc.) y
   una fila (25.001) tiene `Ini` = `|`. El lector **ignora `Ini`, `Semana`, `Año`, `Trimestre` y
   `Mes`** y arma `semana` solo con `Fin`, que en las 32.026 filas es un sábado y forma 689 semanas
   consecutivas sin huecos. Un `Fin` que no sea fecha o no sea sábado rechaza la fila.
3. **`Dressing` no es el porcentaje de dressing.** Es una brecha relativa negativa:
   `dressing = rendimiento_4ta / rendimiento_3ra - 1` (medido: -0,09788866 en la primera fila,
   -0,07738549 en el total de Vacas de 2026-12-05; en los totales con más decimales cierra a 1e-12).
   El rendimiento propiamente dicho está en `rendimiento_3ra` y `rendimiento_4ta` como fracción
   (0,52 a 0,62), y 26.133 filas traen los tres números redondeados a 3 decimales, así que la
   identidad solo se cumple dentro del redondeo. El lector devuelve la columna tal cual, sin
   multiplicarla por 100 ni cambiarle el signo: quien busque el «dressing %» tiene que mirar los
   rendimientos.
4. **`TOTAL` y `Total` conviven.** Hay 1.374 filas `TOTAL` y **4 `Total`** (las semanas que terminan
   el 2026-10-31 y el 2026-11-07, en las dos categorías). Filtrar por `== "TOTAL"` pierde las dos
   semanas más nuevas del archivo en silencio. El lector compara sin distinguir mayúsculas y
   normaliza `Total` a `TOTAL`; cualquier otro texto se conserva con espacios colapsados.
5. **Hay claves repetidas y un total que falta.** Diez claves `(semana, categoria, establecimiento)`
   aparecen dos veces en 2014 y 2024: dos son pares exactos (`FRIGORIFICO CUAREIM LTDA.` de Vacas al
   2014-12-27 y el `TOTAL` de Vacas al 2024-05-18) y se descartan contando
   (`resumen()["duplicadas"]` = 2); las otras ocho traen **valores distintos** (semanas de 2014-03-22
   a 2014-06-28, con la primera fila de la semana siguiente intercalada antes del bloque) y se
   devuelven **las dos**: no se elige una en silencio. Medido al 2014-03-22 Novillos Las Piedras:
   1.787 y 1.446 cabezas; el TOTAL de la semana es 21.345 y la suma de las 22 filas 21.273, mientras
   que quitando una cae a 19.486, así que el total parece contar ambas. `resumen()["repetidas"]` = 8.
   Al 2022-08-20 Vacas tiene 22 establecimientos y **no tiene fila TOTAL**: el lector no lo inventa
   ni lo suma; `resumen()["sin_total"]` lo lista (medido: ese único par).
6. **Valores imposibles publicados en rendimiento y dressing.** 26 de las 32.025 filas traen
   valores que no son rendimientos: 23 establecimientos de Novillos al 2022-05-21 tienen en
   `Rendimiento 3ra`, `Rendimiento 4ta` y `Dressing` los mismos números que los pesos (552, 333,
   306…), y los dos `TOTAL` al 2025-04-12 traen los rendimientos multiplicados por 100 (57,7516 y
   53,4559; 53,5719 y 49,3853). Además el `TOTAL` de Novillos al 2020-08-08 tiene el `Dressing` con
   el signo cambiado (+0,0821338 en vez de -0,0821338). No se corrigen ni se descartan:
   `rendimiento_3ra`, `rendimiento_4ta` y `dressing` quedan **sin rango a propósito** y
   `resumen()` declara sus extremos para que el valor imposible se vea.
7. **Cabezas y pesos sí tienen rango amplio.** Medido: cabezas de 1 a 29.378; peso en pie de 370 a
   965 kg; en 3ra de 165 a 586; en 4ta de 158 a 538. Se rechaza una cabeza que no sea entera entre
   0 y 10.000.000, o un peso fuera de `(0, 2000)` kg. Una celda vacía es `None`, nunca 0 (medido:
   ninguna vacía en las 480.390 celdas de las 15 columnas).

Contrato de `leer()`
--------------------
Devuelve las 32.024 filas únicas (dos pares idénticos descartados), ordenadas por semana, categoría
y establecimiento; ocho claves conservan dos filas con valores distintos (trampa 5). Las claves, en
orden, son:

- `semana`: `AAAA-MM-DD`, el sábado de `Fin` (la columna `Fin`, no `Semana` ni `Ini`).
- `categoria`: `Novillos` o `Vacas`. Otra categoría rechaza el archivo entero (cambia el dominio).
- `establecimiento`: el nombre de la planta, o `TOTAL` (normalizado desde `TOTAL`/`Total`).
- `cabezas`: entero positivo o `None`.
- `peso_en_pie`, `peso_en_3ra`, `peso_en_4ta`: kilos, `(0, 2000)`, o `None`.
- `rendimiento_3ra`, `rendimiento_4ta`: fracción publicada, sin rango (ver trampa 6), o `None`.
- `dressing`: brecha publicada `r4/r3 - 1`, sin rango (ver trampas 3 y 6), o `None`.

Rechaza con `InacDressingInvalido`: algo que no es XLSX, la falta de la hoja `DCP3 BDD`, una
cabecera que no sea exactamente la de 15 columnas, una fila con fecha de fin inválida o que no sea
sábado, una categoría fuera de las dos, un establecimiento vacío, un texto o número no finito donde
va un número, una cabeza o un peso fuera de rango, o un archivo con menos de cuatro semanas. Una
fila totalmente vacía se saltea y se cuenta; una clave repetida con el mismo valor se descarta y se
cuenta, y con valores distintos se conservan las dos filas.

Las condiciones de uso de INAC están en
`https://www.inac.uy/innovaportal/v/14571/37/innova.bs/terminos-y-condiciones-de-uso-del-portal-del-instituto-nacional-de-carnes-inac`;
INAC no declara una licencia abierta y este lector es local: no se publica una URL propia ni se
atribuye otra licencia. No hay dependencias nuevas: el XLSX se lee con el extra `uydatos[hojas]`.

Uso:
    python -m uydatos.inac_dressing_semanal bajar datos/dressing.xlsx
    python -m uydatos.inac_dressing_semanal ver datos/dressing.xlsx 2026-10-31 2026-12-05
    python -m uydatos.inac_dressing_semanal resumen datos/dressing.xlsx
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

PAGINA = "https://www.inac.uy/innovaportal/v/5539/37/innova.bs/faena"
NOMBRE = "serie-semanal-de-dressing.xlsx"
URL = "https://www.inac.uy/innovaportal/file/14989/1/" + NOMBRE
# La última URL medida, por si la página no responde. Se reescribe semanalmente en la misma dirección.
URL_RESPALDO = URL
TERMINOS = (
    "https://www.inac.uy/innovaportal/v/14571/37/innova.bs/"
    "terminos-y-condiciones-de-uso-del-portal-del-instituto-nacional-de-carnes-inac"
)
HOJA = "DCP3 BDD"
HOJA_GRAFICO = "Grafico"
FILA_CABECERA = 6  # 0-based: la fila 7 de la hoja
PRIMERA_FILA_DE_DATOS = 7
MAX_COLUMNAS = 15
PRIMERA_SEMANA = date(2013, 9, 28)  # «Desde 28/09/2013» en la fila 4
MIN_SEMANAS = 4
PESO_MAXIMO = 2000.0  # kg; el máximo medido es 965 (en pie)
CABEZAS_MAXIMO = 10_000_000  # el máximo medido es 29.378
CATEGORIAS = ("Novillos", "Vacas")

#: La cabecera exacta de la fila 7, en orden. Se verifica entera: una columna corrida rechaza.
COLUMNAS = (
    "Ini",
    "Fin",
    "Semana",
    "Año",
    "Trimestre",
    "Mes",
    "Categoria",
    "Establecimiento",
    "Cabezas",
    "Peso en pie",
    "Peso en 3ra",
    "Peso en 4ta",
    "Rendimiento 3ra",
    "Rendimiento 4ta",
    "Dressing",
)

#: Las claves que devuelve `leer()`, en orden.
SALIDA = (
    "semana",
    "categoria",
    "establecimiento",
    "cabezas",
    "peso_en_pie",
    "peso_en_3ra",
    "peso_en_4ta",
    "rendimiento_3ra",
    "rendimiento_4ta",
    "dressing",
)

#: Columna de la hoja -> clave de salida, para los números.
NUMERICAS = {
    8: ("cabezas", "entero"),
    9: ("peso_en_pie", "peso"),
    10: ("peso_en_3ra", "peso"),
    11: ("peso_en_4ta", "peso"),
    12: ("rendimiento_3ra", "sin_rango"),
    13: ("rendimiento_4ta", "sin_rango"),
    14: ("dressing", "sin_rango"),
}

_ENLACE = re.compile(r'href="([^"]*serie-semanal-de-dressing\.xlsx)"')


class InacDressingInvalido(DatosInvalidos):
    """La planilla o la página no tienen la forma que el lector exige."""


def _texto(celda: object) -> Optional[str]:
    return " ".join(str(celda).split()) if celda not in (None, "") else None


def _filas(ruta: Path) -> list[list]:
    """Las filas de `DCP3 BDD`, solo esa hoja y en `read_only` para no cargar el libro entero."""
    ruta = Path(ruta)
    if hojas.firma(ruta) != "xlsx":
        raise InacDressingInvalido(
            f"{ruta.name}: no es un XLSX. La extensión no alcanza para decidirlo, así que se mira la firma "
            "del archivo, y la firma dice otra cosa."
        )
    try:
        motor = hojas._motor(ruta)
        with ruta.open("rb") as f:
            libro = motor.load_workbook(f, data_only=True, read_only=True)
            try:
                nombres = [str(n) for n in libro.sheetnames]
                if HOJA not in nombres:
                    raise InacDressingInvalido(
                        f"{ruta.name}: no tiene la hoja `{HOJA}`. Tiene: {nombres} "
                        f"(la primera hoja `{HOJA_GRAFICO}` es un pivote truncado y no se usa)"
                    )
                filas = hojas.exigir_enteros(
                    [
                        list(fila)
                        for fila in libro[HOJA].iter_rows(min_row=1, min_col=1, max_col=MAX_COLUMNAS, values_only=True)
                    ],
                    ruta,
                )
            finally:
                libro.close()
    except hojas.HojasInvalido as e:
        raise InacDressingInvalido(str(e)) from None
    except InacDressingInvalido:
        raise
    except Exception as e:  # según dónde caiga el daño falla el ZIP, zlib o el XML: ver `hojas._abrir_xlsx`
        raise InacDressingInvalido(f"{ruta.name}: el XLSX no se puede leer ({type(e).__name__})") from None
    return filas


def _dia_fin(celda: object, donde: str) -> date:
    if isinstance(celda, datetime):
        dia = celda.date()
    elif isinstance(celda, date):
        dia = celda
    else:
        raise InacDressingInvalido(f"{donde}: la fecha de fin {celda!r} no es una fecha")
    if dia < PRIMERA_SEMANA:
        raise InacDressingInvalido(
            f"{donde}: la fecha de fin {dia} es anterior al inicio de la serie ({PRIMERA_SEMANA})"
        )
    if dia.weekday() != 5:
        raise InacDressingInvalido(f"{donde}: la fecha de fin {dia} no es sábado")
    return dia


def _numero(celda: object, donde: str, nombre: str, clase: str) -> Optional[float]:
    """Un número de la hoja; `None` si la celda está vacía. Según `clase`, exige entero o rango de peso."""
    if celda in (None, ""):
        return None
    if isinstance(celda, bool) or not isinstance(celda, (int, float)) or not math.isfinite(celda):
        raise InacDressingInvalido(f"{donde}: {nombre} {celda!r} no es un número")
    if clase == "entero":
        if celda != int(celda) or not 0 < celda <= CABEZAS_MAXIMO:
            raise InacDressingInvalido(
                f"{donde}: {nombre} {celda!r} no es una cantidad entera entre 0 y {CABEZAS_MAXIMO}"
            )
        return int(celda)
    valor = float(celda)
    if clase == "peso" and not 0 < valor < PESO_MAXIMO:
        raise InacDressingInvalido(f"{donde}: {nombre} {celda!r} no es un peso entre 0 y {PESO_MAXIMO:g} kg")
    return valor


def _leer(ruta: Path) -> tuple[list[dict], dict]:
    ruta = Path(ruta)
    filas = _filas(ruta)
    if len(filas) <= PRIMERA_FILA_DE_DATOS:
        raise InacDressingInvalido(f"{ruta.name}: la hoja `{HOJA}` no tiene filas de datos")
    cabecera = list(filas[FILA_CABECERA][:MAX_COLUMNAS]) if len(filas) > FILA_CABECERA else []
    if len(cabecera) < MAX_COLUMNAS or [_texto(c) for c in cabecera] != list(COLUMNAS):
        raise InacDressingInvalido(
            f"{ruta.name}: la fila 7 de `{HOJA}` no tiene las 15 columnas esperadas. "
            f"Dice {[_texto(c) for c in cabecera]}: la planilla cambió de forma"
        )
    por_clave: dict[tuple[str, str, str], list[dict]] = {}
    resultado: list[dict] = []
    repetidas: set[tuple[str, str, str]] = set()
    duplicadas = 0
    vacias = 0
    for n, cruda in enumerate(filas[PRIMERA_FILA_DE_DATOS:], PRIMERA_FILA_DE_DATOS + 1):
        r = list(cruda[:MAX_COLUMNAS]) + [None] * max(0, MAX_COLUMNAS - len(cruda))
        if all(_texto(c) is None for c in r):
            vacias += 1
            continue
        donde = f"{ruta.name}: fila {n}"
        dia = _dia_fin(r[1], donde)
        categoria = _texto(r[6])
        if categoria not in CATEGORIAS:
            raise InacDressingInvalido(
                f"{donde}: la categoría {categoria!r} no es una de {list(CATEGORIAS)}: cambió el dominio"
            )
        establecimiento = _texto(r[7])
        if establecimiento is None:
            raise InacDressingInvalido(f"{donde}: el establecimiento está vacío")
        if establecimiento.upper() == "TOTAL":
            establecimiento = "TOTAL"
        fila: dict = {
            "semana": dia.isoformat(),
            "categoria": categoria,
            "establecimiento": establecimiento,
        }
        for columna, (nombre, clase) in NUMERICAS.items():
            fila[nombre] = _numero(r[columna] if columna < len(r) else None, donde, nombre, clase)
        clave = (fila["semana"], categoria, establecimiento)
        previas = por_clave.setdefault(clave, [])
        if fila in previas:
            duplicadas += 1
            continue
        if previas:
            repetidas.add(clave)
        previas.append(fila)
        resultado.append(fila)
    resultado = sorted(resultado, key=lambda f: (f["semana"], f["categoria"], f["establecimiento"]))
    semanas = {f["semana"] for f in resultado}
    categorias = {f["categoria"] for f in resultado}
    if len(semanas) < MIN_SEMANAS or categorias != set(CATEGORIAS):
        raise InacDressingInvalido(
            f"{ruta.name}: trae {len(semanas)} semanas y categorías {sorted(categorias)}; "
            f"no es la serie semanal de faena (se esperaban al menos {MIN_SEMANAS} semanas y {list(CATEGORIAS)})"
        )
    return resultado, {"duplicadas": duplicadas, "repetidas": len(repetidas), "vacias": vacias}


def leer(ruta: Path) -> list[dict]:
    """Las filas únicas de la hoja `DCP3 BDD`, ordenadas por semana, categoría y establecimiento."""
    return _leer(ruta)[0]


def resumen(ruta: Path) -> dict:
    """Cobertura, establecimientos, duplicados, totales ausentes y extremos por columna numérica."""
    filas, meta = _leer(Path(ruta))
    extremos = {}
    for nombre in (
        "cabezas",
        "peso_en_pie",
        "peso_en_3ra",
        "peso_en_4ta",
        "rendimiento_3ra",
        "rendimiento_4ta",
        "dressing",
    ):
        valores = [f[nombre] for f in filas if f[nombre] is not None]
        if valores:
            extremos[nombre] = {"min": min(valores), "max": max(valores), "n": len(valores)}
    pares = {(f["semana"], f["categoria"]) for f in filas}
    con_total = {(f["semana"], f["categoria"]) for f in filas if f["establecimiento"] == "TOTAL"}
    sin_total = [{"semana": s, "categoria": c} for s, c in sorted(pares - con_total)]
    return {
        "filas": len(filas),
        "semanas": len({f["semana"] for f in filas}),
        "desde": filas[0]["semana"],
        "hasta": filas[-1]["semana"],
        "categorias": sorted({f["categoria"] for f in filas}),
        "establecimientos": len({f["establecimiento"] for f in filas} - {"TOTAL"}),
        "totales": sum(1 for f in filas if f["establecimiento"] == "TOTAL"),
        "sin_total": sin_total,
        "duplicadas": meta["duplicadas"],
        "repetidas": meta["repetidas"],
        "vacias": meta["vacias"],
        "extremos": extremos,
    }


def url_vigente() -> str:
    """La URL del XLSX que INAC publica hoy en la página de faena. **Sale a la red.**"""
    try:
        html = red.pedir(PAGINA).decode("utf-8", "replace")
    except OSError:
        return URL_RESPALDO
    enlaces = sorted(set(_ENLACE.findall(html)))
    if len(enlaces) != 1:
        raise InacDressingInvalido(f"{PAGINA}: {len(enlaces)} enlaces a la serie semanal de dressing, se esperaba 1")
    return enlaces[0] if enlaces[0].startswith("http") else "https://www.inac.uy" + enlaces[0]


def descargar(destino: Path, url: Optional[str] = None) -> Path:
    """Baja la planilla a `destino`. **Sale a la red.**"""
    return red.bajar(url or url_vigente(), destino)


def sello(ruta: Path, filas: object = None, *, url: Optional[str] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    if filas is not None and not isinstance(filas, int):
        filas = len(filas)  # type: ignore[arg-type]
    return procedencia.sello(
        "INAC, serie semanal de pesos promedios, rendimiento y dressing",
        ruta=Path(ruta),
        url=url,
        filas=filas,
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.inac_dressing_semanal", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la serie semanal de dressing (sale a la red)")
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="los totales semanales entre dos fechas de un archivo")
    v.add_argument("archivo", type=Path)
    v.add_argument("desde")
    v.add_argument("hasta")
    v.add_argument("--establecimiento", default="TOTAL", help="nombre del establecimiento; por defecto TOTAL")
    r = sub.add_parser("resumen", help="cobertura, extremos y totales ausentes de un archivo")
    r.add_argument("archivo", type=Path)
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.destino))
        return 0
    try:
        if args.orden == "resumen":
            s = resumen(args.archivo)
            print(
                f"# {s['filas']} filas, {s['semanas']} semanas ({s['desde']} a {s['hasta']}), "
                f"{s['establecimientos']} establecimientos, {s['totales']} totales, "
                f"{s['duplicadas']} duplicadas, {s['repetidas']} claves repetidas, {s['vacias']} vacías"
            )
            if s["sin_total"]:
                print("sin TOTAL:", s["sin_total"])
            for nombre, e in s["extremos"].items():
                print(f"  {nombre:<18} min={e['min']} max={e['max']} n={e['n']}")
            return 0
        filas = leer(args.archivo)
    except (InacDressingInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    print(f"# {len(filas)} filas, {filas[0]['semana']} a {filas[-1]['semana']}")
    for f in filas:
        if args.desde <= f["semana"] <= args.hasta and f["establecimiento"] == args.establecimiento:
            print(
                f["semana"],
                f["categoria"],
                f["establecimiento"],
                f["cabezas"],
                "rendimiento_4ta",
                f["rendimiento_4ta"],
                "dressing",
                f["dressing"],
            )
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "inac_dressing_semanal",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-24",
    "trampa": (
        "La hoja Grafico es un pivote truncado solo de Novillos; Dressing = R4/R3 - 1 (negativo) y no el %; "
        "Semana, Año, Trimestre y Mes no coinciden con la fecha; «TOTAL» y «Total», filas duplicadas y "
        "rendimientos con valores de peso."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """La serie semanal de faena: dos categorías y al menos cuatro semanas; sin red en este módulo."""
    ruta = descargar(d / "dressing.xlsx")
    return {"ruta": ruta, **registro.forma(leer(ruta))}
