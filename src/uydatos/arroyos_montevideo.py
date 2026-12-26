"""Calidad de agua en los arroyos de Montevideo (monitoreo de la Intendencia de Montevideo).

## 1. La fuente

Dataset `intendencia-montevideo-monitoreo-de-calidad-en-los-cuerpos-de-agua` del catálogo nacional. Un solo
recurso, resuelto por catálogo y por nombre (`NOMBRE_RECURSO`), en `ckan-data.montevideo.gub.uy`. **La ficha habla
de 65 puntos (21 en cursos principales y 44 en menores); el CSV trae 32 estaciones**, de las cuales hoy se miden 20
o 21 por año. No hay metadato ni diccionario de columnas.

## 2. La medición (2026-12-18, hora de Montevideo)

Se bajó entero: 100.054 bytes (el catálogo declara lo mismo), sha256
`771b92ddacc06d590d3cc165440755934ef420d7b46e57f5e1ce6e9b6afdeb9c`. ASCII puro, coma, LF, sin BOM, 19 columnas.
**1.146 filas** de **210 fechas**, del 2012-01-04 al **2026-07-29**, con lo más nuevo primero. La ficha se modificó
el 2026-12-17: **el último dato tiene casi cinco meses de atraso** respecto de la ficha. Sin repetidos
`(fecha, estación)` y sin espacios sobrantes. Cada fecha trae 5 o 6 estaciones (135 y 39 de las 210), con
excepciones de hasta 9; hay saltos de 4 a 5 meses entre fechas (2021-02-24 a 2021-07-28, 154 días).

| año | filas | estaciones | fechas |
|---|---|---|---|
| 2012 | 115 | 29 | 16 |
| 2014 | 95 | 32 | 16 |
| 2015 | 84 | 21 | 16 |
| 2020 | 62 | 21 | 15 |
| 2023 | 51 | 21 | 10 |
| 2025 | 62 | 21 | 12 |
| 2026 | 39 | 20 | 8 |

## 3. Las trampas

- **La fuente no declara ninguna unidad** (ni en la ficha ni en un diccionario). Este lector no las inventa: no hay
  campo `unidad`. Las columnas son `temperatura`, `ph`, `ce`, `od`, `dbo`, `dqo`, `sst`, `amonio_n_nh4`,
  `fosforo_total`, `nitrogeno_total`, `cromo`, `plomo`, `coliformes_fecales`, `nh3`, `isca` y `tensoactivos`.
- **`nombre_arroyo` es el curso principal de la cuenca, no el arroyo de la estación.** Solo toma cuatro valores
  (Carrasco 290 filas, Miguelete 324, Pantanoso 277, Las Piedras 255) y agrupa bajo `Carrasco` a `CA*`, `CDCH`,
  `CDCN`, `MN*` y `TO*`, es decir, también las cañadas y los arroyos Manga y Toledo que la ficha nombra aparte.
  La fuente no dice qué curso es cada estación.
- **El ISCA viene calculado, pero falta en 380 de 1.146 filas.** Nunca aparece de 2012 a 2014 (0 de 326 filas) ni
  en 12 estaciones (`M4`, que se sigue midiendo, tiene 0 de 52). De las 380 filas sin ISCA, **317 traen DBO, SST,
  CE y temperatura**, así que se podría calcular, pero el lector **no lo calcula**: la ficha nombra sus insumos
  («DBO, sólidos suspendidos totales, contenido de sales inorgánicas y temperatura») y no su fórmula. Hay además 21
  filas con ISCA y algún insumo vacío: la ficha no permite decir qué se usó. Rango publicado: 9 a 76, siempre
  entero. La ficha dice que va de 0 a 100 y que más es mejor, y no define categorías.
- **Hay valores que parecen un piso, sin marca alguna.** Ninguna `sst` es menor que 25 y **903 de 1.092 (82,7 %)**
  valen exactamente 25; el mínimo de `cromo` es 0,005 (359 de 600 lo igualan) y el de `plomo` también (150 de 595).
  La fuente no dice si son mediciones o un límite de detección completado. Se devuelven tal cual, y `en_piso`
  lista las columnas (`PISOS`) en las que una fila vale el mínimo publicado. Un 25 de `sst` no es «25 medidos».
- **Un campo vacío no es cero.** `ph`, `ce`, `od` y `amonio_n_nh4` quedan vacíos juntos en las mismas 43
  filas (2 a 4 por año desde 2014); `temperatura` en 22 filas y `coliformes_fecales` en otras 22 (ninguna fila
  tiene ambos vacíos). Se devuelve `None`. En cambio **`nh3` vale `0` en 31 filas** (con amonio de 0,2 a 2,21): es
  un cero publicado, no un vacío. `nh3` no figura en la lista de parámetros de la ficha.
- **Cromo, plomo y tensoactivos no se midieron siempre.** Cromo: 2012, 2017 a 2018 y 2020 a 2026 (más una fila de
  2014); plomo igual; tensoactivos desde 2018. Faltan por completo 2013, 2015, 2016 y 2019 para cromo y plomo.
- **Cambió el conjunto de estaciones**: 29 en 2012 y 2013, 32 en 2014 (la mayor), 21 desde 2015. Once estaciones
  (`M0`, `M3`, `M7`, `CA2`, `CDCN`, `MN1`, `TO1`, `P0`, `P6`, `P7`, `P9`) tienen su último dato entre enero y
  febrero de 2014 (tres, `M0`, `P0` y `P9`, con una sola fila). **Un promedio anual por arroyo mezcla estaciones
  distintas antes y después de 2015**: `anual()` devuelve cuántas estaciones entran en cada año.
- **La fecha es un día, sin hora ni zona.** 474 de las 1.146 filas son de miércoles, 326 de martes y 233 de jueves.
- **Los coliformes llegan a 9.500.000** y `od` baja a 0,01: son datos de arroyos urbanos contaminados, no errores.
  Se validan solo contra rangos físicos amplios (`RANGOS`).

## 4. El contrato

Una columna que no está en el conjunto medido (o que falta), una estación que no es una de las 32 o cuyo curso no es
el medido, una fecha ilegible o imposible, un valor que no es un número no negativo o cae fuera de `RANGOS`, un
`isca` que no es un entero de 0 a 100, una muestra `(fecha, estación)` repetida, una fila con otro ancho y un archivo
vacío, sin filas o que no sea UTF-8 se rechazan con `ArroyosInvalido`. Una línea sin fecha se saltea y se cuenta.

## 5. La salida

`leer()` devuelve `filas` (una por fecha y estación, de la más vieja a la más nueva, con `None` para lo vacío y
`en_piso`), más `estaciones`, `desde`, `hasta`, `sin_fecha` y `aviso`. `ultimo_por_estacion()`, `serie()`,
`anual()` y `resumen()` consultan lo leído. Ninguna función dice «el arroyo está limpio» ni «mejoró»: devuelve
valores con su fecha y estación.

    python -m uydatos.arroyos_montevideo bajar datos/arroyos
    python -m uydatos.arroyos_montevideo ultimo datos/arroyos/arroyos_montevideo.csv
    python -m uydatos.arroyos_montevideo serie datos/arroyos/arroyos_montevideo.csv isca --arroyo Pantanoso
    python -m uydatos.arroyos_montevideo anual datos/arroyos/arroyos_montevideo.csv dbo --arroyo Miguelete
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import statistics
import sys
import unicodedata
from datetime import date, datetime
from pathlib import Path
from typing import Any, Optional, Sequence

from uydatos import catalogo, errores, procedencia, red, registro
from uydatos.errores import DatosInvalidos

DATASET = "intendencia-montevideo-monitoreo-de-calidad-en-los-cuerpos-de-agua"
NOMBRE_RECURSO = "Monitoreo de calidad de cuerpos de agua"
AVISO = (
    "La fuente no declara unidades ni qué significa un valor repetido en el mínimo (por ejemplo `sst` 25 o `cromo` "
    "0,005): se devuelven tal cual. `nombre_arroyo` es el curso principal de la cuenca, no el de la estación."
)

COLUMNAS = [
    "fecha", "estacion_muestreo", "nombre_arroyo", "temperatura", "ph", "ce", "od", "dbo", "dqo", "sst",
    "amonio_n_nh4", "fosforo_total", "nitrogeno_total", "cromo", "plomo", "coliformes_fecales", "nh3", "isca",
    "tensoactivos",
]  # fmt: skip
# columna del CSV -> nombre del campo de salida
PARAMETROS = {c: c for c in COLUMNAS[3:]}
PARAMETROS["amonio_n_nh4"] = "amonio"
ENTRADA = {v: k for k, v in PARAMETROS.items()}

# estación -> curso principal que le asigna la fuente en `nombre_arroyo`
ESTACIONES: dict[str, str] = {
    **{e: "Las Piedras" for e in ("LP1", "LP2", "LP3", "LP4", "LP5")},
    **{e: "Miguelete" for e in ("M0", "M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8")},
    **{e: "Pantanoso" for e in ("P0", "P1", "P3", "P4", "P5", "P6", "P7", "P8", "P9")},
    **{e: "Carrasco" for e in ("CA1", "CA2", "CA3", "CDCH", "CDCN", "MN1", "MN2", "TO1", "TO2")},
}
# máximo físico muy amplio, solo para rechazar basura; el máximo medido de cada columna es bastante menor
RANGOS: dict[str, float] = {
    "temperatura": 50, "ph": 14, "ce": 200_000, "od": 30, "dbo": 100_000, "dqo": 100_000, "sst": 100_000,
    "amonio": 10_000, "fosforo_total": 1_000, "nitrogeno_total": 10_000, "cromo": 100, "plomo": 100,
    "coliformes_fecales": 1e9, "nh3": 100, "isca": 100, "tensoactivos": 1_000,
}  # fmt: skip
# mínimo publicado de cada columna que se repite sin marca: sst 903/1092, cromo 359/600, plomo 150/595
PISOS: dict[str, float] = {"sst": 25.0, "cromo": 0.005, "plomo": 0.005}

_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_NUMERO = re.compile(r"^\d+(?:\.\d+)?$")


class ArroyosInvalido(DatosInvalidos):
    """El CSV de arroyos no tiene la forma medida o un dato no cumple el contrato."""


def _clave(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", "", t)).strip()


def _valor(texto: str, campo: str, ruta: Path, n: int) -> Any:
    t = texto.strip()
    if not t:
        return None
    if campo == "isca":
        if _NUMERO.match(t) and "." in t:
            raise ArroyosInvalido(f"{ruta.name} fila {n}: isca {t!r} no es un entero")
        if not (t.isascii() and t.isdigit()):
            raise ArroyosInvalido(f"{ruta.name} fila {n}: isca no numérico: {t!r}")
    elif not _NUMERO.match(t):
        raise ArroyosInvalido(f"{ruta.name} fila {n}: {campo} no numérico: {t!r}")
    v = float(t)
    if v > RANGOS[campo]:
        raise ArroyosInvalido(f"{ruta.name} fila {n}: {campo}={v:g} fuera de rango 0..{RANGOS[campo]:g}")
    return int(v) if campo == "isca" else v


@errores.lectura(ArroyosInvalido)
def leer(ruta: Path) -> dict:
    """Lee el CSV y devuelve `filas` de la fecha más vieja a la más nueva (ver el docstring del módulo).

    Cada fila: `fecha` (`date`), `estacion`, `arroyo` (el curso principal que dice la fuente), un campo por
    parámetro (`float`, `int` para `isca`, `None` si está vacío) y `en_piso` (columnas de `PISOS` en su mínimo).
    """
    ruta = Path(ruta)
    if not ruta.is_file():
        raise ArroyosInvalido(f"{ruta}: el archivo no está en el disco")
    try:
        texto = ruta.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ArroyosInvalido(f"{ruta.name}: no es UTF-8 (el archivo medido es ASCII)") from None
    lector = csv.reader(io.StringIO(texto, newline=""))
    try:
        encabezado = [c.strip() for c in next(lector)]
    except StopIteration:
        raise ArroyosInvalido(f"{ruta.name}: archivo vacío") from None
    if encabezado != COLUMNAS:
        faltan, sobran = sorted(set(COLUMNAS) - set(encabezado)), sorted(set(encabezado) - set(COLUMNAS))
        raise ArroyosInvalido(f"{ruta.name}: columnas inesperadas; faltan {faltan} y sobran {sobran}")
    filas: list[dict] = []
    vistos: set[tuple] = set()
    sin_fecha = 0
    for n, c in enumerate(lector, start=2):
        if not c or not c[0].strip():
            sin_fecha += 1
            continue
        if len(c) != len(COLUMNAS):
            raise ArroyosInvalido(f"{ruta.name} fila {n}: {len(c)} columnas, se esperaban {len(COLUMNAS)}")
        d = dict(zip(COLUMNAS, (x.strip() for x in c)))
        if not _FECHA.match(d["fecha"]):
            raise ArroyosInvalido(f"{ruta.name} fila {n}: fecha ilegible {d['fecha']!r}; se esperaba AAAA-MM-DD")
        try:
            fecha = datetime.strptime(d["fecha"], "%Y-%m-%d").date()
        except ValueError:
            raise ArroyosInvalido(f"{ruta.name} fila {n}: fecha imposible {d['fecha']!r}") from None
        est = d["estacion_muestreo"]
        if est not in ESTACIONES:
            raise ArroyosInvalido(f"{ruta.name} fila {n}: estación desconocida {est!r}; hay {sorted(ESTACIONES)}")
        if d["nombre_arroyo"] != ESTACIONES[est]:
            raise ArroyosInvalido(
                f"{ruta.name} fila {n}: la estación {est} trae el curso {d['nombre_arroyo']!r}, "
                f"se midió {ESTACIONES[est]!r}"
            )
        if (fecha, est) in vistos:
            raise ArroyosInvalido(f"{ruta.name} fila {n}: muestra repetida {fecha} {est}")
        vistos.add((fecha, est))
        fila: dict[str, Any] = {"fecha": fecha, "estacion": est, "arroyo": d["nombre_arroyo"]}
        for col, campo in PARAMETROS.items():
            fila[campo] = _valor(d[col], campo, ruta, n)
        fila["en_piso"] = tuple(k for k, p in PISOS.items() if fila[k] is not None and fila[k] == p)
        filas.append(fila)
    if not filas:
        raise ArroyosInvalido(f"{ruta.name}: archivo sin filas de datos")
    filas.sort(key=lambda x: (x["fecha"], x["estacion"]))
    return {
        "filas": filas,
        "estaciones": sorted({f["estacion"] for f in filas}),
        "desde": filas[0]["fecha"],
        "hasta": filas[-1]["fecha"],
        "sin_fecha": sin_fecha,
        "aviso": AVISO,
    }


def _a_fecha(valor: Any, nombre: str) -> Optional[date]:
    if valor is None:
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    try:
        return date.fromisoformat(str(valor).strip())
    except ValueError:
        raise ArroyosInvalido(f"{nombre} {valor!r}: fecha ilegible, se espera AAAA-MM-DD") from None


def _filtrar(res: dict, estacion: Optional[str], arroyo: Optional[str]) -> list[dict]:
    filas = res["filas"]
    if estacion is not None:
        if estacion not in ESTACIONES:
            raise ArroyosInvalido(f"estación desconocida {estacion!r}; hay {sorted(ESTACIONES)}")
        filas = [f for f in filas if f["estacion"] == estacion]
    if arroyo is not None:
        por_clave = {_clave(v): v for v in ESTACIONES.values()}
        if _clave(arroyo) not in por_clave:
            raise ArroyosInvalido(f"arroyo desconocido {arroyo!r}; hay {sorted(por_clave.values())}")
        filas = [f for f in filas if f["arroyo"] == por_clave[_clave(arroyo)]]
    return filas


def _campo(parametro: str) -> str:
    p = PARAMETROS.get(parametro, parametro)  # acepta el nombre de la columna (`amonio_n_nh4`) o el del campo
    if p not in RANGOS:
        raise ArroyosInvalido(f"parámetro desconocido {parametro!r}; hay {sorted(RANGOS)}")
    return p


def serie(
    res: dict,
    parametro: str,
    *,
    estacion: Optional[str] = None,
    arroyo: Optional[str] = None,
    desde: Any = None,
    hasta: Any = None,
) -> list[dict]:
    """Los valores **con dato** de un parámetro, de la más vieja a la nueva: `{fecha, estacion, arroyo, valor}`."""
    campo = _campo(parametro)
    ini, fin = _a_fecha(desde, "desde"), _a_fecha(hasta, "hasta")
    if ini is not None and fin is not None and ini > fin:
        raise ArroyosInvalido(f"rango al revés: {ini} es posterior a {fin}")
    return [
        {"fecha": f["fecha"], "estacion": f["estacion"], "arroyo": f["arroyo"], "valor": f[campo]}
        for f in _filtrar(res, estacion, arroyo)
        if f[campo] is not None and (ini is None or f["fecha"] >= ini) and (fin is None or f["fecha"] <= fin)
    ]


def ultimo_por_estacion(res: dict) -> dict[str, dict]:
    """La fila más nueva de cada estación, con su fecha: una estación que dejó de medirse conserva la última."""
    ultimas: dict[str, dict] = {}
    for f in res["filas"]:
        if f["estacion"] not in ultimas or f["fecha"] > ultimas[f["estacion"]]["fecha"]:
            ultimas[f["estacion"]] = f
    return dict(sorted(ultimas.items()))


def anual(res: dict, parametro: str, *, estacion: Optional[str] = None, arroyo: Optional[str] = None) -> list[dict]:
    """Por año: `n`, cuántas `estaciones` entran, `mediana`, `min` y `max` de un parámetro. No dice si «mejoró».

    El conjunto de estaciones cambia (29 en 2012, 21 desde 2015): comparar años con distinto `estaciones` mezcla puntos.
    """
    por_anio: dict[int, list[dict]] = {}
    for x in serie(res, parametro, estacion=estacion, arroyo=arroyo):
        por_anio.setdefault(x["fecha"].year, []).append(x)
    return [
        {
            "anio": y,
            "n": len(v),
            "estaciones": len({x["estacion"] for x in v}),
            "mediana": statistics.median(x["valor"] for x in v),
            "min": min(x["valor"] for x in v),
            "max": max(x["valor"] for x in v),
        }
        for y, v in sorted(por_anio.items())
    ]


def resumen(res: dict) -> dict:
    """Cobertura, ISCA faltante, valores en el piso y vacíos por parámetro de lo leído."""
    filas = res["filas"]
    if not filas:
        raise ArroyosInvalido("resumen() necesita al menos una fila: la serie vino vacía")
    insumos = ("dbo", "sst", "ce", "temperatura")
    sin = [f for f in filas if f["isca"] is None]
    return {
        "filas": len(filas),
        "estaciones": len({f["estacion"] for f in filas}),
        "fechas": len({f["fecha"] for f in filas}),
        "desde": res["desde"],
        "hasta": res["hasta"],
        "con_isca": len(filas) - len(sin),
        "sin_isca": len(sin),
        "sin_isca_con_insumos": sum(1 for f in sin if all(f[i] is not None for i in insumos)),
        "en_piso": {k: sum(1 for f in filas if k in f["en_piso"]) for k in PISOS},
        "vacios": {k: sum(1 for f in filas if f[k] is None) for k in RANGOS},
    }


def recursos_vigentes() -> dict:
    """El recurso del CSV tal como lo declara el catálogo (por nombre). **Sale a la red.**"""
    hallados = [r for r in catalogo.recursos(DATASET) if _clave(r.get("nombre") or "") == _clave(NOMBRE_RECURSO)]
    hallados = [r for r in hallados if (r.get("formato") or "").upper() == "CSV"]
    if not hallados:
        raise ArroyosInvalido(f"{DATASET}: no se encontró el recurso CSV {NOMBRE_RECURSO!r}")
    if len(hallados) > 1:
        raise ArroyosInvalido(f"{DATASET}: más de un recurso CSV llamado {NOMBRE_RECURSO!r}")
    return hallados[0]


def descargar(destino: Path) -> Path:
    """Baja el CSV a `destino/arroyos_montevideo.csv`. **Sale a la red.** Sin URL fija: se la pregunta al catálogo."""
    destino = Path(destino)
    return red.bajar(recursos_vigentes()["url"], destino / "arroyos_montevideo.csv")


def origen() -> dict:
    """Quién publica el dataset y bajo qué licencia, para `sello(..., origen=origen())`. **Sale a la red.**"""
    return catalogo.origen(DATASET)


def sello(
    ruta: Path, filas: Any = None, *, url: Optional[str] = None, origen: Optional[dict] = None
) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha, sha256, bytes y filas. Con `url` no sale a la red."""
    if filas is not None and not isinstance(filas, int):
        filas = len(filas["filas"] if isinstance(filas, dict) else filas)
    return procedencia.sello(
        "Intendencia de Montevideo — calidad de agua en arroyos",
        ruta=Path(ruta),
        url=url,
        filas=filas,
        **(origen or {}),
    )


REGISTRO: registro.Fuente = {
    "lector": "arroyos_montevideo",
    "tipo": "catalogo",
    "datasets": (DATASET,),
    "recurso": None,
    "medido": "2026-12-18",
    "trampa": (
        "La fuente no declara unidades, trae 32 de los 65 puntos de la ficha, `nombre_arroyo` es el curso de la "
        "cuenca, el ISCA falta en 380 de 1.146 filas y su último dato es de julio de 2026."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """El adaptador del informe semanal (`uydatos.verificar`): baja el CSV (100 KB) y lo valida."""
    ruta = descargar(d)
    return {"ruta": ruta, **registro.forma(leer(ruta)["filas"])}


def _num(v: Any) -> str:
    return "—" if v is None else f"{v:g}"


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.arroyos_montevideo", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja el CSV (sale a la red)")
    b.add_argument("destino", type=Path)
    u = sub.add_parser("ultimo", help="la última fila de cada estación")
    u.add_argument("archivo", type=Path)
    s = sub.add_parser("serie", help="los valores de un parámetro")
    s.add_argument("archivo", type=Path)
    s.add_argument("parametro")
    an = sub.add_parser("anual", help="mediana, mínimo y máximo por año de un parámetro")
    an.add_argument("archivo", type=Path)
    an.add_argument("parametro")
    for p in (s, an):
        p.add_argument("--arroyo")
        p.add_argument("--estacion")
    s.add_argument("--desde")
    s.add_argument("--hasta")
    args = ap.parse_args(argv)
    try:
        if args.orden == "bajar":
            print(descargar(args.destino))
            return 0
        print(AVISO, file=sys.stderr)
        res = leer(args.archivo)
        if args.orden == "ultimo":
            for e, f in ultimo_por_estacion(res).items():
                print(
                    f"{e:<5} {f['fecha']}  {f['arroyo']:<12} isca {_num(f['isca']):>3}  "
                    f"dbo {_num(f['dbo'])}  od {_num(f['od'])}"
                )
        elif args.orden == "serie":
            for x in serie(
                res, args.parametro, estacion=args.estacion, arroyo=args.arroyo, desde=args.desde, hasta=args.hasta
            ):
                print(f"{x['fecha']}  {x['estacion']:<5} {x['valor']:g}")
        else:
            for x in anual(res, args.parametro, estacion=args.estacion, arroyo=args.arroyo):
                print(
                    f"{x['anio']}  n {x['n']:>3}  estaciones {x['estaciones']:>2}  "
                    f"mediana {x['mediana']:g}  min {x['min']:g}  max {x['max']:g}"
                )
        return 0
    except (ArroyosInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(errores.correr(main))
