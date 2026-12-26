"""Monitoreo del agua de las playas de Montevideo (Intendencia de Montevideo, SECCA).

## 1. La fuente

Dataset `intendencia-montevideo-monitoreo-de-agua-de-playas` del catálogo nacional, publicado por la
Intendencia de Montevideo en `ckan-data.montevideo.gub.uy`. Cuatro recursos, que se resuelven por el
catálogo y no por una URL fija: los análisis (`Datos de calidad de agua en playas`), las medias
geométricas de enterococos y de coliformes, y el metadato oficial (TXT). Dos muestreos por semana.

## 2. La medición (2026-12-18, hora de Montevideo)

| recurso | bytes | sha256 | filas |
|---|---|---|---|
| datos | 2.296.379 | `3d19a5e44025f565bb06f0db3078227a04519430fbe270894f8fa3994a9c1d0a` | 27.722 |
| media enterococos | 29.449 | `610cb09669b0ac1165594165971b4c99c4e34a8d5e4ffcfea264e9f79d9610e8` | 516 |
| media coliformes | 207.793 | `609bb99dd0cc1b47607fd8e48bebded40ef673cc0313ab20f6c71553f2cdefd5` | 3.653 |

UTF-8 sin BOM, coma, fin de línea LF. Los datos van del 2011-01-02 al 2026-12-14. **El archivo viene
con lo más reciente primero**: la «última fila» no es el último dato en el sentido del tiempo del
archivo, pero acá se ordena siempre.

## 3. Las trampas

- **Hay dos puntos en una misma playa**: `Pocitos` tiene `POC` (Pocitos en Barreiro) y `POC-B`
  (Pocitos en Av. Brasil). Son 22 puntos y 21 playas. Promediar por playa mezcla dos puntos.
- **Una celda vacía es «no se midió», nunca cero.** Vacíos sobre 27.722 filas: temperatura 18.192
  (66 %), pH 26.142 (94 %), turbidez 8.239, enterococos 7.757, coliformes 1.116, salinidad 182.
- **`cianobacterias` no es un número**: `Ausencia` (estadio 0), `Presencia` (estadio 1) y `Espuma`
  (estadio 2), según el metadato; 129 filas vacías. Se devuelve el texto y su estadio.
- **`tipo`**: `Representativo` es una muestra sin lluvia en las 24 h previas; `No Representativo` es
  una con lluvia (3.896 de 27.722). Los dos se devuelven con la bandera `representativo`: un lector
  que los mezclara sin decirlo promediaría días de lluvia con días secos.
- **Los valores son enteros grandes, no una escala corta**: coliformes hasta 1.500.000 y enterococos
  hasta 280.000 UFC/100 ml. Un rango «normal» rechazaría datos reales.
- **No aparece ningún valor del tipo `<10`**: en las seis columnas numéricas todo valor no vacío es
  un número. Si la fuente empieza a publicar uno, el lector rechaza el archivo con el motivo.
- **Las medias geométricas de coliformes repiten 20 claves** `(fecha_desde, fecha_hasta, punto)`,
  todas con el mismo valor y **con la playa escrita distinto** (`Buceo` / `Playa Buceo`), de cuatro
  ventanas de 2021. Se deduplican y se cuentan en `repetidas`; una repetida con otro valor se
  rechaza. Las de enterococos empiezan el 2026-02-18 y no repiten; las de coliformes van de
  2021-03-24 a 2026-05-11. La ventana típica es de 14 días.
- **En las medias, el nombre de la playa no es una clave confiable; el punto sí.** En coliformes 20
  de los 22 puntos aparecen con dos etiquetas de playa, y una fila del punto `PPB` (Puerto del Buceo,
  ventana 2025-02-13 a 2025-03-10) dice `La Colorada` en el lugar y en la playa, mientras que en los
  27.722 análisis `PPB` es siempre `Puerto Del Buceo`. Esa fila queda en `dudosas`: se devuelve, no
  se corrige ni se descarta. Unir por `punto`, o por `clave_playa` si no hay más remedio.
- **El metadato oficial no define las medias**: no dice la unidad de `mg5` ni cuántas muestras
  entran. «Media geométrica de 5 muestras» es lo que dice la ficha del catálogo, no el metadato.
- **Los enterococos no sirven para contralor**: el metadato oficial advierte que «aún no cuentan con
  todas las verificaciones» del método EPA 1600 y que los datos sirven para tendencias, no para
  decidir. Este lector **no dice «apta» ni «no apta»**: la fuente no publica la habilitación de
  cada playa, solo los análisis.

## 4. El contrato

| campo | unidad | rango aceptado | por qué |
|---|---|---|---|
| `coliformes_ufc_100ml`, `enterococos_ufc_100ml` | UFC/100 ml | 0 a 100.000.000 | medido: hasta 1.500.000 |
| `salinidad_psu` | PSU | 0 a 50 | medido: 0,1 a 36 |
| `temperatura_c` | °C | -5 a 45 | medido: 6,8 a 33,5 |
| `turbidez_ntu` | NTU | 0 a 10.000 | medido: 1 a 1.000 |
| `ph` | — | 0 a 14 | medido: 6,43 a 9,3 |

`fecha` es la hora local de Montevideo, sin zona horaria en el archivo; no se convierte. Rechaza con
`PlayasInvalido`: columnas distintas, fila con otro ancho si trae fecha, fecha ilegible, fecha y punto
duplicados, número ilegible o fuera de rango, un `tipo` o una `cianobacterias` desconocidos y un
archivo sin filas. Una línea sin fecha se saltea y se cuenta.

## 5. La salida

`leer()` devuelve filas tipadas, `unidades`, `puntos`, `desde`, `hasta` y las cuentas de lo salteado.
`sello()` cierra con la procedencia: fuente, URL, fecha de la copia, sha256 y filas.

## 6. La red

Solo por `uydatos.red` (`bajar`). El servidor es lento (~50 KB/s medido el 2026-12-17) y a ratos se
cuelga; `red.bajar` corta una bajada que gotea y la reintenta.

    python -m uydatos.playas_montevideo bajar datos/playas
    python -m uydatos.playas_montevideo resumen datos/playas/datos.csv
    python -m uydatos.playas_montevideo ultimo datos/playas/datos.csv
    python -m uydatos.playas_montevideo playa datos/playas/datos.csv Pocitos 2026-12-01 2026-12-31
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
import unicodedata
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from typing import Any, Optional, Sequence

from uydatos import catalogo, errores, procedencia, red, registro
from uydatos.errores import DatosInvalidos, legible

ACCIONES = catalogo.ACCIONES
DATASET = "intendencia-montevideo-monitoreo-de-agua-de-playas"
CODIFICACION = "utf-8"
ROLES = ("datos", "media_enterococos", "media_coliformes", "metadatos")
EXTENSION = {"datos": "csv", "media_enterococos": "csv", "media_coliformes": "csv", "metadatos": "txt"}

COLUMNAS = [
    "fecha_muestra",
    "desc_abreviada_punto",
    "desc_lugar_muestreo",
    "playa",
    "coliformes",
    "salinidad",
    "temperatura",
    "enterococos",
    "cianobacterias",
    "turbidez",
    "ph",
    "tipo",
]
COLUMNAS_MEDIA = ["fecha_desde", "fecha_hasta", "desc_abreviada_punto", "desc_lugar_muestreo", "playa", "mg5"]

# columna de origen -> (campo de salida, unidad, mínimo, máximo)
NUMERICOS = {
    "coliformes": ("coliformes_ufc_100ml", "UFC/100 ml", 0.0, 100_000_000.0),
    "salinidad": ("salinidad_psu", "PSU", 0.0, 50.0),
    "temperatura": ("temperatura_c", "°C", -5.0, 45.0),
    "enterococos": ("enterococos_ufc_100ml", "UFC/100 ml", 0.0, 100_000_000.0),
    "turbidez": ("turbidez_ntu", "NTU", 0.0, 10_000.0),
    "ph": ("ph", "", 0.0, 14.0),
}
UNIDADES = {campo: unidad for campo, unidad, _, _ in NUMERICOS.values()}
CAMPOS_NUMERICOS = [campo for campo, *_ in NUMERICOS.values()]
# Estadios del metadato oficial: Ausencia (0), Presencia = floración incipiente (1), Espuma = desarrollada (2).
CIANOBACTERIAS = {"Ausencia": 0, "Presencia": 1, "Espuma": 2}
TIPOS = {"Representativo": True, "No Representativo": False}
MEDIAS = {"media_enterococos": "enterococos", "media_coliformes": "coliformes"}
RANGO_MEDIA = (0.0, 100_000_000.0)

_FECHA_HORA = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$")
_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_NUMERO = re.compile(r"^-?\d+(?:\.\d+)?$")


class PlayasInvalido(DatosInvalidos):
    """Los recursos del monitoreo de playas no tienen la forma medida o un dato no cumple el contrato."""


def _sin_tildes(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))


def clave_playa(nombre: str) -> str:
    """El nombre de una playa en minúsculas, sin tildes ni el prefijo «playa », para unir fuentes.

    El monitoreo de agua dice `Ramirez` y los residuos retirados dicen `PLAYA RAMIREZ`: con esta clave
    los dos dan `ramirez`. **No resuelve alias**: `Del Nacional (o Frigonal)` sigue siendo ese texto.
    """
    t = re.sub(r"\s+", " ", _sin_tildes(nombre).casefold()).strip()
    return t.removeprefix("playa ").strip()


def _rol(recurso: dict, archivo: str) -> Optional[str]:
    nombre = _sin_tildes(recurso.get("name") or "").casefold()
    if nombre.startswith("metadato"):
        return "metadatos"
    if "media geometrica" in nombre and "enterococo" in nombre:
        return "media_enterococos"
    if "media geometrica" in nombre and "coliforme" in nombre:
        return "media_coliformes"
    if nombre.startswith("datos de calidad"):
        return "datos"
    return None


def recursos_vigentes() -> dict[str, dict]:
    """Los cuatro recursos del dataset, con lo que el catálogo declara de cada uno. **Sale a la red.**

    El rol se decide por el nombre del recurso, no por una URL fija. `bytes`, `hash` y `modificado` son
    lo que **declara** el catálogo; la huella que vale es el sha256 del archivo bajado (`sello()`). Un
    recurso que no se reconoce se ignora; uno repetido o ausente se rechaza.
    """
    paquete = catalogo.accion("package_show", base=ACCIONES, id=DATASET)
    vigentes: dict[str, dict] = {}
    for r in paquete.get("resources") or []:
        archivo = (r.get("url") or "").rsplit("/", 1)[-1]
        rol = _rol(r, archivo)
        if rol is None:
            continue
        if rol in vigentes:
            raise PlayasInvalido(f"{DATASET}: más de un recurso para {rol}: {vigentes[rol]['archivo']!r} y {archivo!r}")
        vigentes[rol] = {
            "recurso": r.get("id") or "",
            "nombre": r.get("name") or "",
            "archivo": archivo,
            "url": r.get("url") or "",
            "bytes": r.get("size"),
            "hash": r.get("hash") or "",
            "modificado": r.get("last_modified") or r.get("metadata_modified") or "",
        }
    faltan = sorted(set(ROLES) - set(vigentes))
    if faltan:
        nombres = [r.get("name") for r in paquete.get("resources") or []]
        raise PlayasInvalido(f"{DATASET}: no se encontró el recurso de {faltan}; los recursos son {nombres}")
    return vigentes


def descargar(destino: Path) -> dict[str, Path]:
    """Baja los cuatro recursos a `destino/<rol>.<csv|txt>`. **Sale a la red.** Sin URL fija en el código."""
    destino = Path(destino)
    vigentes = recursos_vigentes()
    return {rol: red.bajar(vigentes[rol]["url"], destino / f"{rol}.{EXTENSION[rol]}") for rol in ROLES}


def _abrir(ruta: Path, columnas: list[str]):
    ruta = Path(ruta)
    if not ruta.is_file():
        raise PlayasInvalido(f"{ruta}: el archivo no está en el disco")
    f = ruta.open(encoding=CODIFICACION, newline="")
    lector = csv.reader(f)
    try:
        with legible(PlayasInvalido, ruta):
            encabezado = [c.replace("﻿", "").strip() for c in next(lector)]
    except PlayasInvalido:
        f.close()
        raise
    except StopIteration:
        f.close()
        raise PlayasInvalido(f"{ruta.name}: archivo vacío") from None
    if encabezado != columnas:
        f.close()
        raise PlayasInvalido(f"{ruta.name}: columnas inesperadas {encabezado}, se esperaban {columnas}")
    return f, lector


def _numero(crudo: str, ruta: Path, n: int, columna: str, lo: float, hi: float) -> Optional[float]:
    if crudo == "":
        return None
    if not _NUMERO.match(crudo):
        raise PlayasInvalido(f"{ruta.name} fila {n}: valor no numérico en {columna}: {crudo!r}")
    valor = float(crudo)
    if not lo <= valor <= hi:
        raise PlayasInvalido(f"{ruta.name} fila {n}: {columna}={valor:g} fuera de rango {lo:g}..{hi:g}")
    return valor


def leer(ruta: Path) -> dict:
    """Lee el CSV de análisis y devuelve las filas, ordenadas de la más vieja a la más nueva.

    Cada fila trae `fecha` (`datetime` local de Montevideo), `punto`, `lugar`, `playa`, las seis medidas
    (`float | None`, con la unidad en el nombre), `cianobacterias` (texto o `None`),
    `cianobacterias_estadio` (0, 1, 2 o `None`) y `representativo` (`bool`: sin lluvia en las 24 h
    previas). `unidades` declara la unidad de cada medida; `puntos` lista los puntos con su playa;
    `sin_fecha` cuenta las líneas salteadas; `sin_dato` cuenta los vacíos por medida.
    """
    filas: list[dict] = []
    vistas: set[tuple] = set()
    sin_fecha = 0
    sin_dato = {c: 0 for c in CAMPOS_NUMERICOS}
    ruta = Path(ruta)
    f, lector = _abrir(ruta, COLUMNAS)
    with legible(PlayasInvalido, ruta), f:
        for n, c in enumerate(lector, start=2):
            if not c or not c[0].strip():
                sin_fecha += 1
                continue
            if len(c) != len(COLUMNAS):
                raise PlayasInvalido(f"{ruta.name} fila {n}: {len(c)} columnas, se esperaban {len(COLUMNAS)}")
            texto = c[0].strip()
            if not _FECHA_HORA.match(texto):
                raise PlayasInvalido(f"{ruta.name} fila {n}: fecha ilegible {texto!r}; se esperaba AAAA-MM-DD HH:MM")
            try:
                fecha = datetime.strptime(texto, "%Y-%m-%d %H:%M")
            except ValueError:
                raise PlayasInvalido(f"{ruta.name} fila {n}: fecha imposible {texto!r}") from None
            punto = c[1].strip()
            if not punto:
                raise PlayasInvalido(f"{ruta.name} fila {n}: fila con fecha y sin punto de muestreo")
            if (fecha, punto) in vistas:
                raise PlayasInvalido(f"{ruta.name} fila {n}: muestra duplicada {texto} en {punto}")
            vistas.add((fecha, punto))
            ciano = c[8].strip()
            if ciano and ciano not in CIANOBACTERIAS:
                raise PlayasInvalido(
                    f"{ruta.name} fila {n}: cianobacterias desconocida {ciano!r}; hay {list(CIANOBACTERIAS)}"
                )
            tipo = c[11].strip()
            if tipo not in TIPOS:
                raise PlayasInvalido(f"{ruta.name} fila {n}: tipo desconocido {tipo!r}; hay {list(TIPOS)}")
            fila: dict[str, Any] = {
                "fecha": fecha,
                "punto": punto,
                "lugar": c[2].strip(),
                "playa": c[3].strip(),
            }
            for columna, (campo, _, lo, hi) in NUMERICOS.items():
                valor = _numero(c[COLUMNAS.index(columna)].strip(), ruta, n, columna, lo, hi)
                fila[campo] = valor
                sin_dato[campo] += valor is None
            fila["cianobacterias"] = ciano or None
            fila["cianobacterias_estadio"] = CIANOBACTERIAS[ciano] if ciano else None
            fila["representativo"] = TIPOS[tipo]
            filas.append(fila)
    if not filas:
        raise PlayasInvalido(f"{ruta.name}: archivo sin filas de datos")
    filas.sort(key=lambda x: (x["fecha"], x["punto"]))
    puntos: dict[str, str] = {}
    for x in filas:
        puntos[x["punto"]] = x["playa"]
    return {
        "filas": filas,
        "unidades": dict(UNIDADES),
        "puntos": puntos,
        "sin_fecha": sin_fecha,
        "sin_dato": sin_dato,
        "desde": filas[0]["fecha"],
        "hasta": filas[-1]["fecha"],
    }


def leer_media(ruta: Path, parametro: str) -> dict:
    """Lee un CSV de medias geométricas. `parametro` es `enterococos` o `coliformes` (el CSV no lo dice).

    Cada fila trae `desde` y `hasta` (`date`), `punto`, `lugar`, `playa`, `mg5` (`float`) y `parametro`.
    **La unidad y el número de muestras no los define el metadato oficial**: `mg5` es lo que dice el
    nombre de la columna y la ficha del catálogo («media geométrica de 5 muestras»). Las claves
    `(desde, hasta, punto)` repetidas con el mismo valor se deduplican y se cuentan en `repetidas`; con
    otro valor se rechazan. `dudosas` lista las filas cuya playa (por `clave_playa`) no es la que ese
    punto tiene en la mayoría de sus filas: no se corrigen ni se descartan.
    """
    if parametro not in MEDIAS.values():
        raise PlayasInvalido(f"parámetro desconocido {parametro!r}; hay {sorted(MEDIAS.values())}")
    ruta = Path(ruta)
    filas: dict[tuple, dict] = {}
    repetidas = 0
    f, lector = _abrir(ruta, COLUMNAS_MEDIA)
    with legible(PlayasInvalido, ruta), f:
        for n, c in enumerate(lector, start=2):
            if not c or not c[0].strip():
                continue
            if len(c) != len(COLUMNAS_MEDIA):
                raise PlayasInvalido(f"{ruta.name} fila {n}: {len(c)} columnas, se esperaban {len(COLUMNAS_MEDIA)}")
            fechas = []
            for texto in (c[0].strip(), c[1].strip()):
                if not _FECHA.match(texto):
                    raise PlayasInvalido(f"{ruta.name} fila {n}: fecha ilegible {texto!r}; se esperaba AAAA-MM-DD")
                try:
                    fechas.append(date.fromisoformat(texto))
                except ValueError:
                    raise PlayasInvalido(f"{ruta.name} fila {n}: fecha imposible {texto!r}") from None
            if fechas[0] > fechas[1]:
                raise PlayasInvalido(
                    f"{ruta.name} fila {n}: la ventana empieza ({fechas[0]}) después de terminar ({fechas[1]})"
                )
            mg5 = _numero(c[5].strip(), ruta, n, "mg5", *RANGO_MEDIA)
            if mg5 is None or mg5 <= 0:
                raise PlayasInvalido(
                    f"{ruta.name} fila {n}: mg5 vacío o no positivo ({c[5]!r}); una media geométrica es mayor que cero"
                )
            fila = {
                "desde": fechas[0],
                "hasta": fechas[1],
                "punto": c[2].strip(),
                "lugar": c[3].strip(),
                "playa": c[4].strip(),
                "mg5": mg5,
                "parametro": parametro,
            }
            clave = (fila["desde"], fila["hasta"], fila["punto"])
            if clave in filas:
                if filas[clave]["mg5"] != mg5:
                    raise PlayasInvalido(
                        f"{ruta.name} fila {n}: {clave} repetida con otro valor ({filas[clave]['mg5']:g} y {mg5:g})"
                    )
                repetidas += 1
                continue
            filas[clave] = fila
    if not filas:
        raise PlayasInvalido(f"{ruta.name}: archivo sin filas de datos")
    ordenadas = sorted(filas.values(), key=lambda x: (x["hasta"], x["punto"]))
    por_punto: dict[str, Counter] = {}
    for x in ordenadas:
        por_punto.setdefault(x["punto"], Counter())[clave_playa(x["playa"])] += 1
    habitual = {punto: cuentas.most_common(1)[0][0] for punto, cuentas in por_punto.items()}
    dudosas = [x for x in ordenadas if clave_playa(x["playa"]) != habitual[x["punto"]]]
    return {
        "filas": ordenadas,
        "parametro": parametro,
        "repetidas": repetidas,
        "dudosas": dudosas,
        "desde": min(x["desde"] for x in ordenadas),
        "hasta": ordenadas[-1]["hasta"],
    }


def _filas(serie: Any) -> list[dict]:
    return serie["filas"] if isinstance(serie, dict) and "filas" in serie else list(serie)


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
        raise PlayasInvalido(f"{nombre} {valor!r}: fecha ilegible, se espera AAAA-MM-DD") from None


def muestreos(
    serie: Any,
    playa: Optional[str] = None,
    desde: Any = None,
    hasta: Any = None,
    *,
    solo_representativos: bool = False,
) -> list[dict]:
    """Las filas de `leer()` de una playa y un rango de fechas (ambos incluidos), de la más vieja a la nueva.

    `playa` se compara con `clave_playa`: `Pocitos` y `PLAYA POCITOS` son la misma. Una playa que no está
    en la serie se rechaza en vez de devolver una lista vacía, para que un error de tipeo no parezca
    «sin muestreos». `solo_representativos` deja afuera las muestras con lluvia.
    """
    filas = _filas(serie)
    if playa is not None:
        clave = clave_playa(playa)
        conocidas = sorted({x["playa"] for x in filas})
        if clave not in {clave_playa(p) for p in conocidas}:
            raise PlayasInvalido(f"playa desconocida {playa!r}; hay {conocidas}")
        filas = [x for x in filas if clave_playa(x["playa"]) == clave]
    inicio, fin = _a_fecha(desde, "desde"), _a_fecha(hasta, "hasta")
    if inicio is not None and fin is not None and inicio > fin:
        raise PlayasInvalido(f"rango al revés: {inicio} es posterior a {fin}")
    return [
        x
        for x in filas
        if (inicio is None or x["fecha"].date() >= inicio)
        and (fin is None or x["fecha"].date() <= fin)
        and (not solo_representativos or x["representativo"])
    ]


def ultimo_por_punto(serie: Any) -> dict[str, dict]:
    """El muestreo más reciente de cada punto: `{punto: fila}`.

    Es por **punto** y no por playa: `Pocitos` tiene dos. No hay una fecha común, así que cada fila trae
    la suya, y un punto que dejó de muestrearse aparece con su última fecha vieja.
    """
    ultimos: dict[str, dict] = {}
    for x in sorted(_filas(serie), key=lambda x: x["fecha"]):
        ultimos[x["punto"]] = x
    return ultimos


def resumen(serie: Any) -> dict:
    """Cobertura, extremos y vacíos por medida. Los extremos se calculan solo sobre valores no vacíos."""
    filas = _filas(serie)
    if not filas:
        raise PlayasInvalido("resumen() necesita al menos una fila: la serie vino vacía")
    extremos = {}
    for campo in CAMPOS_NUMERICOS:
        v = [x[campo] for x in filas if x[campo] is not None]
        if v:
            extremos[campo] = {"min": min(v), "max": max(v), "n": len(v), "unidad": UNIDADES[campo]}
    fechas = [x["fecha"] for x in filas]
    return {
        "filas": len(filas),
        "desde": min(fechas),
        "hasta": max(fechas),
        "puntos": len({x["punto"] for x in filas}),
        "playas": len({clave_playa(x["playa"]) for x in filas}),
        "no_representativas": sum(1 for x in filas if not x["representativo"]),
        "sin_dato": {c: sum(1 for x in filas if x[c] is None) for c in CAMPOS_NUMERICOS},
        "extremos": extremos,
    }


def origen() -> dict:
    """Quién publica el dataset y bajo qué licencia, para `sello(..., origen=origen())`. **Sale a la red.**"""
    return catalogo.origen(DATASET, base=ACCIONES)


def sello(
    rol: str, ruta: Path, filas: Any = None, *, url: Optional[str] = None, origen: Optional[dict] = None
) -> procedencia.Sello:
    """El sello de procedencia de una copia. Con `url` no sale a la red; sin `url` resuelve la vigente."""
    if rol not in ROLES:
        raise PlayasInvalido(f"rol desconocido {rol!r}; hay {list(ROLES)}")
    if url is None:
        url = recursos_vigentes()[rol]["url"]
    if filas is not None and not isinstance(filas, int):
        filas = len(filas)
    return procedencia.sello(
        f"Intendencia de Montevideo — monitoreo de agua de playas ({rol})",
        ruta=Path(ruta),
        url=url,
        filas=filas,
        **(origen or {}),
    )


REGISTRO: registro.Fuente = {
    "lector": "playas_montevideo",
    "tipo": "catalogo",
    "datasets": (DATASET,),
    "recurso": None,
    "medido": "2026-12-18",
    "trampa": (
        "Pocitos tiene dos puntos, una celda vacía es no medido, cianobacterias es texto y los enterococos "
        "no sirven para contralor: la fuente no publica la habilitación de cada playa."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """El adaptador del informe semanal (`uydatos.verificar`): baja los cuatro recursos y valida los tres CSV."""
    rutas = descargar(d)
    leer_media(rutas["media_enterococos"], "enterococos")
    leer_media(rutas["media_coliformes"], "coliformes")
    return {"ruta": rutas["datos"], **registro.forma(leer(rutas["datos"])["filas"])}


def _linea(x: dict) -> str:
    def m(campo: str) -> str:
        return "—" if x[campo] is None else f"{x[campo]:g}"

    return (
        f"{x['fecha']:%Y-%m-%d %H:%M}  {x['punto']:<6} {x['playa']:<26} "
        f"enterococos {m('enterococos_ufc_100ml')}  coliformes {m('coliformes_ufc_100ml')} UFC/100 ml  "
        f"cianobacterias {x['cianobacterias'] or '—'}  {'seco' if x['representativo'] else 'con lluvia'}"
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.playas_montevideo", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja los cuatro recursos a una carpeta (sale a la red)")
    b.add_argument("destino", type=Path)
    r = sub.add_parser("resumen", help="cobertura, extremos y vacíos de un datos.csv")
    r.add_argument("archivo", type=Path)
    u = sub.add_parser("ultimo", help="el muestreo más reciente de cada punto")
    u.add_argument("archivo", type=Path)
    p = sub.add_parser("playa", help="los muestreos de una playa, con rango opcional")
    p.add_argument("archivo", type=Path)
    p.add_argument("playa")
    p.add_argument("desde", nargs="?")
    p.add_argument("hasta", nargs="?")
    p.add_argument("--solo-secos", action="store_true", help="deja afuera las muestras con lluvia")
    args = ap.parse_args(argv)
    try:
        if args.orden == "bajar":
            for rol, ruta in sorted(descargar(args.destino).items()):
                print(f"{rol:18} {ruta}")
            return 0
        leido = leer(args.archivo)
        if args.orden == "ultimo":
            for x in ultimo_por_punto(leido).values():
                print(_linea(x))
        elif args.orden == "playa":
            for x in muestreos(leido, args.playa, args.desde, args.hasta, solo_representativos=args.solo_secos):
                print(_linea(x))
        else:
            res = resumen(leido)
            print(
                f"{res['filas']} filas de {res['desde']:%Y-%m-%d} a {res['hasta']:%Y-%m-%d} · "
                f"{res['puntos']} puntos · {res['playas']} playas · {res['no_representativas']} con lluvia"
            )
            print(f"  vacíos {res['sin_dato']}")
            for campo, e in res["extremos"].items():
                print(f"  {campo:<24} min {e['min']:g} · max {e['max']:g} {e['unidad']}")
        return 0
    except (PlayasInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(errores.correr(main))
