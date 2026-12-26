"""Existencias de vacunos y ovinos por departamento, del Anuario Estadístico Agropecuario 2026 de DIEA-MGAP.

Fuente: Oficina de Estadísticas Agropecuarias (DIEA) del Ministerio de Ganadería, Agricultura y Pesca (MGAP),
*Anuario Estadístico Agropecuario 2026*, capítulo 2 («Producción»), Cuadro 10, en el Centro de Descargas del
MGAP: <https://descargas.mgap.gub.uy/DIEA/Anuarios/Anuario2026/Descargas/CAPII/226_2_010.xlsx>. Es una copia
fija de la edición 2026: si DIEA publica una edición nueva, la URL y el contenido cambian y hay que volver a
medir. La ficha de la publicación del MGAP (14/10/2026) **no declara licencia**, así que el sello queda con
`licencia=None`.

Medido el 2026-12-24 (hora de Montevideo) sobre el XLSX real: 22.650 bytes, sha256
`1e60c62c6e886df51237f88dc7e0ebd20fe1dc7431ea5cdb158a9fe349e9dda3`, una hoja `226_2_010`, 54 filas x 11
columnas (con datos en A:I; J y K están vacías), título en A3 (combinado A3:E3) y años en la fila 5. Son
**304 observaciones**: 19 departamentos x 2 especies (vacunos y ovinos) x 8 años agrícolas (2018 a 2025),
en **miles de cabezas**. El cuadro es el más cercano a «existencias por departamento y categoría»: el Anuario
2026 publica las categorías solo a nivel nacional (Cuadro 9, `226_2_009.xlsx`) y los departamentos solo por
especie (este Cuadro 10); no hay un cruce de departamento x categoría en la edición.

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **La planilla está formateada para imprimir, no como tabla.** El título está en la fila 3 con celdas
   combinadas, la cabecera en la fila 5 (la columna A queda vacía, sin decir «Departamento») y sobran celdas
   y columnas vacías. El lector busca el título por su texto exacto, busca la fila de años por el texto de sus
   celdas y arma el mapa año -> columna con esas celdas; no adivina columnas por posición. Rechaza si el
   título no es el del Cuadro 10, si no hay una fila con al menos cinco años, si los años no son consecutivos
   o si una fila trae datos sin etiqueta.
2. **Dos bloques en la misma hoja, con los departamentos en orden distinto.** `TOTAL VACUNOS` está en la fila
   7 y sus 19 departamentos van de la fila 9 a la 27 (empieza por Tacuarembó); `TOTAL OVINOS` está en la fila
   30 y los suyos van de la 32 a la 50 (empieza por Salto). El mismo departamento aparece dos veces y el orden
   no identifica a la especie: el lector exige los dos bloques `TOTAL VACUNOS` y `TOTAL OVINOS`, arrastra la
   especie por bloque y rechaza un departamento fuera de los 19, repetido o faltante.
3. **Los totales publicados de 2018 no suman los departamentos por uno.** Medido: vacunos 11.468 contra una
   suma de 11.467; ovinos 6.399 contra 6.398. De 2019 en adelante los totales cierran con la suma (diferencia
   menor a 1e-6). El lector valida cada total contra la suma de sus departamentos con tolerancia de 1 unidad,
   lo usa como control y **no devuelve filas de total**: mezclarlas con departamentos duplicaría al sumar.
   Un total que se aparte más de 1 unidad rechaza el archivo.
4. **El año es el año agrícola al 30 de junio, no el año calendario.** La nota al pie `(1) Al 30 de junio de
   cada año.` define el corte. Se exige esa nota y la línea `Fuente: Elaborado por MGAP-DIEA en base a la
   Declaración Jurada de DICOSE.`; sin ellas el año sería ambiguo y se rechaza la lectura.
5. **La unidad es miles de cabezas, no cabezas**, y los números vienen como flotantes con ruido binario
   (`11582.195999999996`). No se redondea ni se multiplica por mil: se devuelve el número tal cual, en
   `miles_cabezas`.
6. **No hay celdas vacías medidas en este cuadro** (0 de 304). Si la fuente empieza a usar los comodines de
   imprenta «…», «-» o «s/d», el lector los devuelve como `None`, nunca como cero; un texto que no sea uno
   de esos ni un número, o un número negativo, infinito o fuera del rango 0–20.000 miles de cabezas, rechaza
   el archivo. El cero explícito de la fuente sería 0.0, no un vacío.
7. **La copia vive en `Descargas/CAPII/` y el listado de SharePoint no es un directorio.** La ruta de 2026 no
   es la de 2023 (`CapII/`): el listado raíz trae la carpeta `Descargas` y el PDF, y cada carpeta pagina de a
   30 elementos dentro del JavaScript `WPQ1ListData`. El lector usa la URL directa medida del XLSX.

Contrato de `leer()`
--------------------
Devuelve una fila por (año agrícola, especie, departamento), ordenadas por año, especie (vacunos y luego
ovinos) y departamento alfabético:

- `anio`: entero del encabezado (2018 a 2025 en esta edición), año agrícola al 30 de junio.
- `especie`: `vacunos` u `ovinos`.
- `departamento`: los 19 nombres oficiales.
- `miles_cabezas`: número no negativo en miles de cabezas, o `None` si la celda es un comodín de vacío.
  **Sin rango** en el resumen: el rango 0–20.000 se controla al leer, y el máximo medido es 1.339,407.

Uso:
    python -m uydatos.diea_anuario_existencias bajar datos/existencias.xlsx
    python -m uydatos.diea_anuario_existencias ver datos/existencias.xlsx 2025 [DEPARTAMENTO]
"""

from __future__ import annotations

import argparse
import math
import re
import sys
import warnings
from pathlib import Path
from typing import Optional, Sequence

from uydatos import errores, hojas, procedencia, red, registro
from uydatos.errores import DatosInvalidos

URL = "https://descargas.mgap.gub.uy/DIEA/Anuarios/Anuario2026/Descargas/CAPII/226_2_010.xlsx"
HOJA = "226_2_010"
COLUMNAS = ("anio", "especie", "departamento", "miles_cabezas")
DEPARTAMENTOS = (
    "Artigas",
    "Canelones",
    "Cerro Largo",
    "Colonia",
    "Durazno",
    "Flores",
    "Florida",
    "Lavalleja",
    "Maldonado",
    "Montevideo",
    "Paysandú",
    "Río Negro",
    "Rivera",
    "Rocha",
    "Salto",
    "San José",
    "Soriano",
    "Tacuarembó",
    "Treinta y Tres",
)
MAXIMO_MILES = 20000.0
TOLERANCIA_TOTAL = 1.0 + 1e-6
_TITULO = re.compile(
    r"^Cuadro 10\.\s+Existencias de vacunos y ovinos por año agrícola \(1\) según departamento, "
    r"en miles de cabezas\s*\.$"
)
_TOTAL = re.compile(r"^TOTAL (VACUNOS|OVINOS)$")
_NOTA = re.compile(r"^\(1\)\s+Al 30 de junio de cada año\.?$")


class AnuarioInvalido(DatosInvalidos):
    """La planilla no tiene la forma que el lector exige."""


def _texto(celda: object) -> Optional[str]:
    if celda is None:
        return None
    texto = " ".join(str(celda).split())
    return texto or None


def _anio(celda: object) -> Optional[int]:
    """Un año de la cabecera: entero, o texto de cuatro dígitos. `None` si no es un año razonable."""
    if isinstance(celda, bool):
        return None
    if isinstance(celda, (int, float)):
        if not math.isfinite(celda) or not float(celda).is_integer():
            return None
        n = int(celda)
    elif isinstance(celda, str) and len(celda.strip()) == 4 and celda.strip().isdigit():
        n = int(celda.strip())
    else:
        return None
    return n if 2000 <= n <= 2100 else None


def _miles(valor: object, donde: str, etiqueta: str, *, total: bool = False) -> Optional[float]:
    if valor is None:
        if total:
            raise AnuarioInvalido(f"{donde}: el total de {etiqueta} viene vacío")
        return None
    if isinstance(valor, str):
        texto = valor.strip()
        if texto in ("", "…", "...", "-") or texto.lower() in ("s/d", "sd"):
            if total:
                raise AnuarioInvalido(f"{donde}: el total de {etiqueta} viene vacío")
            return None
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor):
        raise AnuarioInvalido(f"{donde}: {etiqueta} {valor!r} no es un número en miles de cabezas")
    if valor < 0 or valor > MAXIMO_MILES:
        raise AnuarioInvalido(f"{donde}: {etiqueta} {valor!r} está fuera de 0–{MAXIMO_MILES:.0f} miles de cabezas")
    return float(valor)


def _cabecera(ruta: Path, filas: list[list]) -> tuple[int, list[tuple[int, int]]]:
    """La fila de años (0-based) y el mapa `(año, columna 1-based)`, localizados por su texto."""
    titulos = [
        celda for fila in filas for celda in fila if isinstance(celda, str) and _TITULO.match(_texto(celda) or "")
    ]
    if len(titulos) != 1:
        raise AnuarioInvalido(
            f"{ruta.name}: no tiene el título del Cuadro 10 de existencias ({len(titulos)} títulos encontrados)"
        )
    candidatas: list[tuple[int, dict[int, int]]] = []
    for i, fila in enumerate(filas):
        anios = {c: a for c, v in enumerate(fila, 1) if (a := _anio(v)) is not None}
        ocupadas = {c for c, v in enumerate(fila, 1) if _texto(v) is not None}
        if len(anios) >= 5 and ocupadas <= set(anios):
            candidatas.append((i, anios))
    if len(candidatas) != 1:
        raise AnuarioInvalido(
            f"{ruta.name}: {len(candidatas)} filas de años encontradas, se esperaba 1 cabecera con los años"
        )
    i, anios = candidatas[0]
    columnas = sorted(anios)
    valores = [anios[c] for c in columnas]
    if valores != sorted(valores) or len(set(valores)) != len(valores):
        raise AnuarioInvalido(f"{ruta.name}: los años de la cabecera no están en orden: {valores}")
    if valores != list(range(valores[0], valores[-1] + 1)):
        raise AnuarioInvalido(f"{ruta.name}: la serie de años de la cabecera no es consecutiva: {valores}")
    return i, [(anio, col) for col, anio in zip(columnas, valores)]


def leer(ruta: Path) -> list[dict]:
    """Las 304 existencias por año agrícola, especie y departamento de la hoja `226_2_010`."""
    ruta = Path(ruta)
    try:
        if HOJA not in hojas.nombres(ruta):
            raise AnuarioInvalido(f"{ruta.name}: no tiene la hoja `{HOJA}`")
        with warnings.catch_warnings():
            # openpyxl avisa que descarta la validación de datos de la planilla: no cambia ninguna celda.
            warnings.filterwarnings("ignore", message="Data Validation extension")
            filas = hojas.leer(ruta, HOJA)
    except hojas.HojasInvalido as e:
        raise AnuarioInvalido(str(e)) from None
    if not filas:
        raise AnuarioInvalido(f"{ruta.name}: planilla vacía")
    fila_cabecera, mapa_anios = _cabecera(ruta, filas)

    totales: list[tuple[int, int, str]] = []
    for n, fila in enumerate(filas[fila_cabecera + 1 :], fila_cabecera + 2):
        for c, v in enumerate(fila, 1):
            texto = _texto(v)
            if texto and (m := _TOTAL.match(texto.upper())):
                totales.append((n, c, m.group(1).lower()))
    if len(totales) != 2 or {t[2] for t in totales} != {"vacunos", "ovinos"}:
        raise AnuarioInvalido(f"{ruta.name}: se esperaban los dos bloques TOTAL VACUNOS y TOTAL OVINOS, hay {totales}")
    columnas_etiqueta = {c for _, c, _ in totales}
    if len(columnas_etiqueta) != 1:
        raise AnuarioInvalido(f"{ruta.name}: los totales no están en una sola columna: {sorted(columnas_etiqueta)}")
    col_etiqueta = columnas_etiqueta.pop()
    if any(col == col_etiqueta for _, col in mapa_anios):
        raise AnuarioInvalido(f"{ruta.name}: la columna de etiquetas coincide con una columna de años")

    serie: dict[tuple[str, str], dict[int, Optional[float]]] = {}
    totales_valores: dict[str, dict[int, float]] = {}
    especie: Optional[str] = None
    fuente: Optional[str] = None
    notas: list[str] = []
    en_pie = False
    for n, fila in enumerate(filas[fila_cabecera + 1 :], fila_cabecera + 2):
        donde = f"{ruta.name}: fila {n}"
        etiqueta = _texto(fila[col_etiqueta - 1]) if col_etiqueta <= len(fila) else None
        valores = {anio: (fila[col - 1] if col <= len(fila) else None) for anio, col in mapa_anios}
        if en_pie:
            if etiqueta:
                notas.append(etiqueta)
            continue
        if etiqueta and etiqueta.startswith("Fuente:"):
            fuente = etiqueta
            en_pie = True
            continue
        if etiqueta and (m := _TOTAL.match(etiqueta.upper())):
            nombre = m.group(1).lower()
            if nombre in totales_valores:
                raise AnuarioInvalido(f"{donde}: el bloque TOTAL {nombre.upper()} aparece dos veces")
            especie = nombre
            totales_valores[nombre] = {
                anio: _miles(v, donde, f"el total de {nombre} {anio}", total=True) for anio, v in valores.items()
            }
            continue
        if etiqueta is None and all(v is None for v in valores.values()):
            continue
        if etiqueta is None:
            raise AnuarioInvalido(f"{donde}: trae valores sin etiqueta de departamento")
        if especie is None:
            raise AnuarioInvalido(f"{donde}: {etiqueta!r} aparece antes de TOTAL VACUNOS o TOTAL OVINOS")
        if etiqueta not in DEPARTAMENTOS:
            raise AnuarioInvalido(
                f"{donde}: {etiqueta!r} no es un departamento de Uruguay ({len(DEPARTAMENTOS)} esperados)"
            )
        if (especie, etiqueta) in serie:
            raise AnuarioInvalido(f"{donde}: {etiqueta} aparece dos veces en {especie}")
        serie[(especie, etiqueta)] = {
            anio: _miles(v, donde, f"{especie} {etiqueta} {anio}") for anio, v in valores.items()
        }
    if fuente is None:
        raise AnuarioInvalido(f"{ruta.name}: no tiene la línea de Fuente del cuadro")
    if "MGAP-DIEA" not in fuente or "Declaración Jurada de DICOSE" not in fuente:
        raise AnuarioInvalido(f"{ruta.name}: la fuente cambió: {fuente!r}")
    if not any(_NOTA.match(nota) for nota in notas):
        raise AnuarioInvalido(f"{ruta.name}: falta la nota (1) Al 30 de junio de cada año")
    for nombre in ("vacunos", "ovinos"):
        faltan = set(DEPARTAMENTOS) - {d for (e, d) in serie if e == nombre}
        if faltan:
            raise AnuarioInvalido(f"{ruta.name}: faltan departamentos de {nombre}: {sorted(faltan)}")

    anios = [anio for anio, _ in mapa_anios]
    for nombre in ("vacunos", "ovinos"):
        for anio in anios:
            valores = [serie[(nombre, d)][anio] for d in DEPARTAMENTOS]
            if any(v is None for v in valores):
                continue
            suma = sum(valores)
            total = totales_valores[nombre][anio]
            if abs(suma - total) > TOLERANCIA_TOTAL:
                raise AnuarioInvalido(
                    f"{ruta.name}: el total de {nombre} de {anio} ({total}) no coincide con la suma de "
                    f"sus departamentos ({suma})"
                )

    salida: list[dict] = []
    for anio in sorted(anios):
        for nombre in ("vacunos", "ovinos"):
            for departamento in DEPARTAMENTOS:
                salida.append(
                    {
                        "anio": anio,
                        "especie": nombre,
                        "departamento": departamento,
                        "miles_cabezas": serie[(nombre, departamento)][anio],
                    }
                )
    return salida


def descargar(destino: Path, url: Optional[str] = None) -> Path:
    """Baja el XLSX del Cuadro 10 a `destino`. **Sale a la red.**"""
    return red.bajar(url or URL, destino)


def sello(ruta: Path, *, url: Optional[str] = None, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas.

    La ficha del MGAP no declara licencia: `licencia` queda en `None`.
    """
    return procedencia.sello(
        "MGAP-DIEA, Anuario Estadístico Agropecuario 2026, existencias por departamento",
        ruta=Path(ruta),
        url=url or URL,
        filas=filas,
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.diea_anuario_existencias", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja el Cuadro 10 (sale a la red)")
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="las existencias de un año y, si se pasa, de un departamento")
    v.add_argument("archivo", type=Path)
    v.add_argument("anio", type=int)
    v.add_argument("departamento", nargs="?")
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.destino))
        return 0
    try:
        filas = leer(args.archivo)
    except (AnuarioInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    elegidas = [f for f in filas if f["anio"] == args.anio]
    if not elegidas:
        anios = sorted({f["anio"] for f in filas})
        print(f"rechazado: el año {args.anio} no está en el archivo ({anios[0]} a {anios[-1]})", file=sys.stderr)
        return 1
    if args.departamento:
        depto = next((d for d in DEPARTAMENTOS if d.lower() == args.departamento.lower()), None)
        if depto is None:
            print(f"rechazado: departamento {args.departamento!r} no existe", file=sys.stderr)
            return 1
        elegidas = [f for f in elegidas if f["departamento"] == depto]
    for f in elegidas:
        valor = "sin dato" if f["miles_cabezas"] is None else f"{f['miles_cabezas']:.3f}"
        print(f"{f['especie']} {f['departamento']} {valor} miles de cabezas")
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "diea_anuario_existencias",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-24",
    "trampa": (
        "El XLSX está formateado para imprimir (título combinado, cabecera con la columna A vacía, bloques "
        "vacunos y ovinos con los departamentos en orden distinto); es al 30 de junio; los totales de 2018 "
        "no suman los departamentos por 1; los valores están en miles de cabezas; la ficha no declara licencia."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """El Cuadro 10 entero: 304 filas de 19 departamentos por 2 especies y 8 años agrícolas."""
    ruta = descargar(d / "diea_anuario_existencias.xlsx")
    return {"ruta": ruta, **registro.forma(leer(ruta))}
