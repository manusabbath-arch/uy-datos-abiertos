"""Tasa de desempleo por área geográfica del INE (ECH0013), mensual, trimestral y anual.

Es el XLSX «Tasa de desempleo por área geográfica» de las series históricas de la ECH que el INE
publica en su sitio (`www5.ine.gub.uy`). Medido el 13/12/2026: 3.550.161 bytes, sha256
`12778e5d…b81d4a`, una sola hoja «TASA DESEMPLEO», 452 filas con datos de 2006-01 a 2026-10.

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **La hoja declara 16.384 columnas.** Solo usa seis, pero la dimensión del XLSX dice `XFD`.
   `hojas.leer` sin acotar materializa 452 filas por 16.384 columnas: medido el 13/12/2026, 1,8 GB
   de memoria y el proceso muerto por el sistema. Este lector abre el XLSX con el motor de `hojas`
   y lee solo las primeras 32 columnas; si aparece un dato fuera de las cinco áreas conocidas, lo
   rechaza en vez de ignorarlo.
2. **Las tres frecuencias están apiladas en la misma columna.** Cada año trae doce filas mensuales,
   cuatro trimestres y un total anual. Una lectura que tome «la última fila» devuelve el total anual
   como si fuera el mes. Se devuelven series separadas, cada una con su `frecuencia`.
3. **El trimestre no se puede recalcular con los meses publicados.** La nota (14) dice que los
   trimestres y los años son el promedio simple de las estimaciones mensuales, pero desde 2012 los
   meses vienen redondeados a un decimal y el trimestre no: 2012-T1 publica 6,0519 y el promedio de
   6,1, 6,3 y 5,6 es 6,0. El lector conserva el valor publicado y su etiqueta original.
4. **El año no siempre es un número.** Las filas de 2006 a 2014 y de 2021 en adelante traen un
   entero; las de 2015 a 2020 y 2022 traen texto con marcas de revisión (`2015 (5)`). Se leen las
   dos formas y se exige que cada año siga al anterior: un año salteado descolocaría todos los meses.
5. **Hay 22 notas al pie.** Numeran las revisiones de la serie (de agosto de 2013 a octubre de 2026)
   y definen el promedio trimestral y anual. Se devuelven textuales en `notas`; sin ellas, una cifra
   no se puede citar.
6. **Un vacío es sin dato, no cero.** Noviembre y diciembre de 2026, el cuarto trimestre y el total
   anual figuran como filas con la etiqueta y sin valor: quedan en `sin_dato`, no como puntos.

Uso:
    python -m uydatos.ine_ech bajar ech0013.xlsx
    python -m uydatos.ine_ech ver ech0013.xlsx
"""

from __future__ import annotations

import argparse
import math
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Optional, Sequence

from uydatos import errores, hojas, procedencia, red, registro
from uydatos.errores import DatosInvalidos

URL = (
    "https://www5.ine.gub.uy/documents/Demograf%C3%ADayEESS/SERIES%20Y%20OTROS/ECH/"
    "Series%20hist%C3%B3ricas/Actividad,%20empleo%20y%20desempleo/ECH0013.xlsx"
)
HOJA = "TASA DESEMPLEO"
#: La hoja declara 16.384 columnas y usa seis. Se leen 32: alcanza para ver una columna nueva y no
#: para repetir el pico de 1,8 GB de una lectura sin tope.
MAX_COLUMNAS = 32

#: Las cinco áreas que declara la planilla. No hay desempleo por departamento en esta tabla.
ZONAS = {
    "total_pais": "Total Pais",
    "montevideo": "Montevideo",
    "interior": "Interior",
    "localidades_5000_o_mas": "Localidades de 5.000 o más hab.",
    "localidades_pequenas_rurales": "Localidades Pequeñas y Zonas rurales",
}
FRECUENCIAS = ("mensual", "trimestral", "anual")

MESES = {
    "ENERO": 1,
    "FEBRERO": 2,
    "MARZO": 3,
    "ABRIL": 4,
    "MAYO": 5,
    "JUNIO": 6,
    "JULIO": 7,
    "AGOSTO": 8,
    "SETIEMBRE": 9,
    "OCTUBRE": 10,
    "NOVIEMBRE": 11,
    "DICIEMBRE": 12,
}
_MESES_TRIMESTRE = {1: "ENERO", 4: "ABRIL", 7: "JULIO", 10: "OCTUBRE"}
_POR_ETIQUETA = {
    "TOTAL PAIS": "total_pais",
    "MONTEVIDEO": "montevideo",
    "INTERIOR TOTAL": "interior",
    "LOCALIDADES DE 5.000 O MAS HAB.": "localidades_5000_o_mas",
    "LOCALIDADES PEQUENAS Y ZONAS RURALES": "localidades_pequenas_rurales",
}
_NOTA_AL_PIE = re.compile(r"\s*\(\d+\)\s*")
_TRIMESTRE = re.compile(r"^([A-Z]+) - ([A-Z]+)/(\d{2})$")
_TOTAL = re.compile(r"^TOTAL (\d{4})$")
_ANIO = re.compile(r"^(\d{4})$")
_ANIO_EN_TEXTO = re.compile(r"^(\d{4})\b")
_NOTA = re.compile(r"^\(\d+\):")


class EchInvalido(DatosInvalidos):
    """La planilla no tiene la forma que el lector exige."""


def _norm(valor: object) -> str:
    """Mayúsculas, sin tildes y con los espacios colapsados: la forma en que se comparan las etiquetas."""
    texto = "" if valor is None else str(valor)
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(texto.upper().split())


def _sin_notas(texto: str) -> str:
    """La etiqueta sin las marcas de revisión: `Octubre  (1)` y `Abril - Junio/23 (16)`."""
    return " ".join(_NOTA_AL_PIE.sub(" ", str(texto)).split())


def _filas(ruta: Path) -> tuple[str, list[list]]:
    """El nombre de la hoja y sus primeras `MAX_COLUMNAS` columnas, sin cargar las 16.384 declaradas."""
    ruta = Path(ruta)
    if hojas.firma(ruta) != "xlsx":
        raise EchInvalido(
            f"{ruta.name}: no es un XLSX. La extensión no alcanza para decidirlo, así que se mira la firma "
            "del archivo, y la firma dice otra cosa."
        )
    try:
        motor = hojas._motor(ruta)
        with ruta.open("rb") as f:
            libro = motor.load_workbook(f, data_only=True, read_only=True)
            try:
                nombres = [str(n) for n in libro.sheetnames]
                if len(nombres) != 1:
                    raise EchInvalido(f"{ruta.name}: trae {len(nombres)} hojas ({nombres}), se esperaba una")
                if "DESEMPLEO" not in _norm(nombres[0]):
                    raise EchInvalido(f"{ruta.name}: la hoja se llama {nombres[0]!r}, se esperaba «{HOJA}»")
                hoja = libro[nombres[0]]
                filas = hojas.exigir_enteros(
                    [
                        list(fila)
                        for fila in hoja.iter_rows(min_row=1, min_col=1, max_col=MAX_COLUMNAS, values_only=True)
                    ],
                    ruta,
                )
            finally:
                libro.close()
    except hojas.HojasInvalido as e:
        raise EchInvalido(str(e)) from None
    except EchInvalido:
        raise
    except Exception as e:  # según dónde caiga el daño falla el ZIP, zlib o el XML: ver `hojas._abrir_xlsx`
        raise EchInvalido(f"{ruta.name}: el XLSX no se puede leer ({type(e).__name__})") from None
    return nombres[0], filas


def _fila_de_encabezado(filas: list[list], ruta: Path) -> int:
    for i, fila in enumerate(filas[:30]):
        if fila and _norm(fila[0]) == "ANO, TRIMESTRE Y MES":
            return i
    raise EchInvalido(f"{ruta.name}: no está la fila de encabezados «Año, Trimestre y Mes»")


def _columnas(filas: list[list], i: int, ruta: Path) -> dict[int, str]:
    """Columna de la hoja -> zona. Exige las cinco áreas, en orden, y ninguna otra columna con datos."""
    cabecera = filas[i]
    sub = filas[i + 1] if i + 1 < len(filas) else []
    arriba = filas[i - 1] if i > 0 else []
    mapa: dict[int, str] = {}
    etiquetas: dict[int, str] = {}
    for c in range(1, MAX_COLUMNAS):
        partes = []
        for fila in (arriba, cabecera, sub):
            if c < len(fila) and fila[c] not in (None, ""):
                partes.append(fila[c])
        etiqueta = _norm(" ".join(str(p) for p in partes))
        if not etiqueta:
            continue
        etiquetas[c] = etiqueta
        if etiqueta in _POR_ETIQUETA:
            mapa[c] = _POR_ETIQUETA[etiqueta]
    if sorted(mapa) != list(range(1, 6)) or set(mapa.values()) != set(ZONAS):
        raise EchInvalido(
            f"{ruta.name}: las áreas no son las cinco medidas. Se encontró {etiquetas}; se esperaban "
            f"{list(_POR_ETIQUETA)} en las columnas B a F"
        )
    return mapa


def _anio(celda: object) -> Optional[int]:
    """El año de una fila separadora: entero (2006) o texto con revisiones (`2015 (5)`)."""
    if isinstance(celda, bool):
        return None
    if isinstance(celda, int):
        return celda
    if isinstance(celda, str):
        m = _ANIO.match(_sin_notas(celda))
        if m:
            return int(m.group(1))
        m = _ANIO_EN_TEXTO.match(_sin_notas(celda))
        if m:
            return int(m.group(1))
    return None


def _punto(periodo: str, valor: object, donde: str, etiqueta: Optional[str] = None) -> dict:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor):
        raise EchInvalido(f"{donde}: {valor!r} no es un número")
    if not 0 <= valor <= 100:
        raise EchInvalido(f"{donde}: {valor} no es una tasa entre 0 y 100")
    punto = {"periodo": periodo, "valor": float(valor)}
    if etiqueta is not None:
        punto["etiqueta"] = etiqueta
    return punto


def leer(ruta: Path) -> dict:
    """`{"titulo", "periodo_declarado", "series": [{zona, zona_etiqueta, frecuencia, puntos, sin_dato}], "notas"}`.

    `puntos` trae un `{"periodo", "valor"}` por observación; los trimestres suman la `etiqueta`
    original de la planilla. Un período sin valor queda en `sin_dato` y no se interpola.
    """
    ruta = Path(ruta)
    _, filas = _filas(ruta)
    if not filas or not filas[0] or not filas[0][0]:
        raise EchInvalido(f"{ruta.name}: la hoja está vacía")
    titulo = " ".join(str(filas[0][0]).split())
    if "DESEMPLEO" not in _norm(titulo):
        raise EchInvalido(f"{ruta.name}: el título es {titulo!r}, no es la tasa de desempleo")
    periodo_declarado = " ".join(str(filas[1][0]).split()) if len(filas) > 1 and filas[1] else ""
    if not _norm(periodo_declarado).startswith("PERIODO"):
        raise EchInvalido(f"{ruta.name}: falta el período declarado en la segunda fila")
    i = _fila_de_encabezado(filas, ruta)
    columnas = _columnas(filas, i, ruta)

    series: dict[tuple[str, str], list[dict]] = {(z, f): [] for z in ZONAS for f in FRECUENCIAS}
    sin_dato: Counter = Counter()
    vistos: set[tuple[str, str, str]] = set()
    notas: list[str] = []
    en_notas = False
    anio_actual: Optional[int] = None
    ultimo_mes = 0

    for n, fila in enumerate(filas[i + 2 :], i + 3):
        if not fila:
            continue
        a = fila[0] if fila else None
        if a is None or (isinstance(a, str) and not a.strip()):
            continue
        if en_notas:
            if any(c < len(fila) and fila[c] not in (None, "") for c in range(1, MAX_COLUMNAS)):
                raise EchInvalido(f"{ruta.name}: fila {n}: hay datos después de las notas")
            notas.append(" ".join(str(a).split()))
            continue
        if isinstance(a, str) and (
            _norm(a).startswith("FUENTE") or _norm(a).startswith("NOTA") or _NOTA.match(_norm(a))
        ):
            en_notas = True
            if any(c < len(fila) and fila[c] not in (None, "") for c in range(1, MAX_COLUMNAS)):
                raise EchInvalido(f"{ruta.name}: fila {n}: hay datos después de las notas")
            notas.append(" ".join(str(a).split()))
            continue
        for c in range(6, MAX_COLUMNAS):
            if c < len(fila) and fila[c] not in (None, ""):
                raise EchInvalido(
                    f"{ruta.name}: fila {n}, columna {c + 1}: hay un dato fuera de las cinco áreas conocidas "
                    f"({fila[c]!r})"
                )
        anio = _anio(a)
        if anio is not None:
            if not 1900 <= anio <= 2100:
                raise EchInvalido(f"{ruta.name}: fila {n}: {anio!r} no es un año")
            if anio_actual is not None and anio != anio_actual + 1:
                raise EchInvalido(f"{ruta.name}: fila {n}: el año {anio} no sigue a {anio_actual}")
            anio_actual, ultimo_mes = anio, 0
            continue
        if anio_actual is None:
            raise EchInvalido(f"{ruta.name}: fila {n}: {a!r} aparece antes de la fila de un año")
        if not isinstance(a, str):
            raise EchInvalido(f"{ruta.name}: fila {n}: {a!r} no es un mes, un trimestre ni un total anual")
        etiqueta = _sin_notas(a)
        m_total = _TOTAL.match(_norm(etiqueta))
        if m_total:
            frecuencia, periodo, etiqueta_punto = "anual", m_total.group(1), None
            if int(periodo) != anio_actual:
                raise EchInvalido(f"{ruta.name}: fila {n}: {a!r} no corresponde al año {anio_actual}")
        else:
            m_trim = _TRIMESTRE.match(_norm(etiqueta))
            if m_trim:
                frecuencia, etiqueta_punto = "trimestral", etiqueta
                inicio, fin, sufijo = m_trim.groups()
                if int(sufijo) != anio_actual % 100:
                    raise EchInvalido(f"{ruta.name}: fila {n}: {a!r} no corresponde al año {anio_actual}")
                if MESES.get(inicio) not in _MESES_TRIMESTRE or MESES.get(fin) != MESES[inicio] + 2:
                    raise EchInvalido(f"{ruta.name}: fila {n}: {a!r} no es un trimestre calendario")
                periodo = f"{anio_actual}-T{MESES[inicio] // 3 + 1}"
            else:
                primera = _norm(etiqueta).split()[0] if _norm(etiqueta) else ""
                if primera not in MESES or len(_norm(etiqueta).split()) != 1:
                    raise EchInvalido(f"{ruta.name}: fila {n}: {a!r} no es un mes, un trimestre ni un total anual")
                frecuencia, etiqueta_punto = "mensual", None
                mes = MESES[primera]
                if mes <= ultimo_mes:
                    raise EchInvalido(f"{ruta.name}: fila {n}: el mes {a!r} está fuera de orden")
                ultimo_mes = mes
                periodo = f"{anio_actual}-{mes:02d}"
        for c, zona in columnas.items():
            clave = (zona, frecuencia, periodo)
            if clave in vistos:
                raise EchInvalido(f"{ruta.name}: {periodo} aparece dos veces en {zona}/{frecuencia}")
            vistos.add(clave)
            valor = fila[c] if c < len(fila) else None
            if valor is None or valor == "":
                sin_dato[(zona, frecuencia)] += 1
                continue
            series[(zona, frecuencia)].append(
                _punto(periodo, valor, f"{ruta.name}: fila {n}, {zona}/{frecuencia}", etiqueta_punto)
            )
    if anio_actual is None:
        raise EchInvalido(f"{ruta.name}: no trae ninguna fila de año con datos")
    for (zona, frecuencia), puntos in series.items():
        if not puntos:
            raise EchInvalido(f"{ruta.name}: la serie {zona}/{frecuencia} quedó sin datos; no se completa desde otra")
    return {
        "titulo": titulo,
        "periodo_declarado": periodo_declarado,
        "series": [
            {
                "zona": zona,
                "zona_etiqueta": ZONAS[zona],
                "frecuencia": frecuencia,
                "puntos": series[(zona, frecuencia)],
                "sin_dato": sin_dato[(zona, frecuencia)],
            }
            for zona in ZONAS
            for frecuencia in FRECUENCIAS
        ],
        "notas": notas,
    }


def descargar(destino: Path) -> Path:
    """Baja la planilla a `destino`. **Sale a la red.**"""
    return red.bajar(URL, destino)


def sello(ruta: Path, *, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello(
        "INE, Tasa de desempleo por área geográfica (ECH0013)", ruta=Path(ruta), url=URL, filas=filas
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.ine_ech", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la planilla de ECH0013 (sale a la red)")
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="las series de un archivo, con su cobertura")
    v.add_argument("archivo", type=Path)
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.destino))
        return 0
    try:
        d = leer(args.archivo)
    except EchInvalido as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    print(f"# {d['titulo']} · {d['periodo_declarado']}")
    for s in d["series"]:
        puntos = s["puntos"]
        print(
            f"{s['zona']:32s} {s['frecuencia']:10s} {len(puntos):4d} "
            f"{puntos[0]['periodo']}..{puntos[-1]['periodo']} sin_dato={s['sin_dato']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "ine_ech",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-13",
    "trampa": (
        "La hoja declara 16.384 columnas y leerla sin tope pide 1,8 GB; las tres frecuencias están apiladas "
        "y el trimestre no se recalcula con los meses redondeados; las notas numeran 22 revisiones."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """Las quince series de ECH0013 (cinco áreas por tres frecuencias); una serie vacía rechaza el archivo."""
    ruta = descargar(d / "ech0013.xlsx")
    datos = leer(ruta)
    return {"ruta": ruta, **registro.forma(datos["series"])}
