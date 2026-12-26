"""Polen y esporas de hongos en el aire de Montevideo (Intendencia de Montevideo y Facultad de Ciencias, Udelar).

**Aviso de la fuente, que este lector repite en cada resultado (`AVISO`):** los datos los recaba el Laboratorio de
Palinología de la Facultad de Ciencias; la Facultad no se hace responsable por los cálculos ni por la
interpretación que se haga de ellos. Los niveles bajo, medio y alto están asociados a riesgo de alergenicidad.

## 1. La fuente

Dataset `intendencia-montevideo-monitoreo-de-polen-y-esporas-fungicas-en-el-aire-de-montevideo` del catálogo
nacional, fruto del convenio de 2023 entre la Intendencia y la Facultad. Una sola estación, `Malvín Norte
(Facultad de Ciencias)`, con un muestreador volumétrico de impacto por rotación GRIPST-2009. Recursos, resueltos
por catálogo y por nombre: un CSV **por año** (`Medidas de monitoreo - AAAA`) y dos metadatos (el de la estación,
de 93 bytes, y el de los datos, de 8.853).

## 2. La medición (2026-12-18, hora de Montevideo)

| año | bytes | filas | sha256 |
|---|---|---|---|
| 2023 | 140.419 | 501 | `7ff4a3407003ae40530fc9a572e34f48aa3365d7c10e513517f1af20cf2d97a7` |
| 2024 | 206.039 | 698 | `24a04124237bf0390a5e15731d18282c2dd42e345c8cb26ad304b6a9a22e7615` |
| 2025 | 92.872 | 309 | `a00d3c102cf8fba20ec238b708f8e532b7806fb0e9ec03b2452ed60135022e24` |
| 2026 | 150.820 | 508 | `2bb7e38cc1105e2eb9e972bfa878c3c21256b4cafd963d88626e2641ae339b10` |

Se bajaron enteros y coinciden con el tamaño del catálogo. UTF-8, sin BOM, coma, LF. **2.016 filas** en total, de
**688 fechas distintas**, del 2023-03-13 al 2026-12-10: una fila por fecha y por tipo de muestra (`hongos` 682,
`polenarboles` 676, `polenhierbas` 658), 60 columnas. Metadato de los datos: sha256
`a59608b3db751570b3df93855acced7e9adc6e5af4a06153be5d6e9d5bea5d8a`.

## 3. Las trampas

- **Los umbrales sí están publicados, en el metadato**, por taxón y con unidad: `bajo < a`, `medio a-b`, `alto > b`
  (`UMBRALES`, en granos/m3 o esporas/m3). El nivel que publica cada celda coincide con ellos en las **4.154
  celdas comparables, sin una sola discrepancia**. Aun así `discrepancia` marca una que no coincida, sin
  rechazar el archivo: los umbrales los puede cambiar la Facultad.
- **Hay tres grupos sin nivel** (Nota 3 del metadato): `Otras arbóreas`, `Otras hierbas` y `Otras esporas fúngicas`
  «incluyen tipos alergénicos y no alergénicos». Y **`Otras compuestas` tiene umbral en el metadato pero la fuente
  nunca le publica nivel** (0 de 546 filas, 245 con concentración): se devuelve el umbral y el nivel queda en `None`.
- **La columna `otras_*` cambia de significado**: en las filas de hierbas es `Otras compuestas` (546 filas) u
  `Otras hierbas` (112, de las cuales solo 4 con concentración). Se lee por el **nombre del taxón**, nunca por la
  columna.
- **Una celda vacía no es cero.** Hay 3.845 celdas con el nombre del taxón y sin concentración ni tiempo de
  muestreo, y ninguna concentración es 0 ni negativa. El metadato no dice si vacío es «no detectado» o «no
  contado». Solo 4 filas (de hierbas) no traen ninguna concentración. Se devuelve `None`.
- **Cada fecha cubre una ventana, y a veces es larga**: `tiempomuestreo` está en minutos. Se muestrea de lunes a
  viernes: los lunes cubren 72 h (349 de 409) y también hay ventanas de 48 h (244 celdas), de 96 h (239, los lunes
  con feriado), de 120 h (25) y de 144 h (11). **El metadato dice «5560 min = 96 h»: es un error de tipeo, son
  5760** (y 5760 es lo que trae el dato). Una sola fila (2026-07-02, árboles) trae ventanas distintas entre sus
  grupos (`Fresno` 48 h y `Otras arbóreas` 24 h).
- **La ventana se cumple, y hay huecos reales.** De 2.009 pares de muestras consecutivas del mismo tipo, 1.872 son
  continuos (los días que las separan son exactamente la ventana) y **137 dejan 1.033 días sin cubrir**. Faltan 291 de
  los 979 días hábiles del período, incluido un hueco de cinco meses: **del 2025-09-18 al 2026-02-24**.
  `huecos()` los lista. Un día sin fila es «no se midió», no «no hay polen».
- **El `nivel` de la fila no está definido en el metadato y no siempre es el máximo de sus grupos**: en 25 de las
  1.969 filas con nivel de grupo es distinto, y **siempre más alto** (15 de bajo a medio, 8 de medio a alto, 2 de
  bajo a alto), por ejemplo `Cladosporium` medio, `Otras esporas fúngicas` 541 esporas/m3 sin nivel y la fila alto.
  Las otras 47 filas no tienen nivel de grupo (43 con concentración solo en grupos sin nivel) y dicen `bajo`. Se
  devuelve tal cual, con `nivel_maximo_de_grupos` y `nivel_distinto`.
- **`fechahora_muestra` es la hora del reporte, no de la colecta** (el metadato lo dice de `ts`: «la hora
  corresponde a aquella en que efectuó el reporte»). Es siempre del mismo día que `fecha_muestra`, que trae
  `00:00:00`. Que `fechahora_muestra` sea el `ts` del metadato es una suposición por el nombre y la descripción.
- **El encabezado de 2023 trae un error de tipeo**: `artamisia_*` en vez de `artemisia_*`. Se acepta como alias, pero
  esas columnas están **vacías en las 163 filas de hierbas de 2023** (ni el nombre): Artemisia aparece recién en 2024
  (17 filas con concentración), 2025 (24) y 2026 (10). No se sabe si en 2023 no se informó o se informó en otra columna.
- **El nombre de la fila no es la estación**: la columna `nombre` dice `Esporas de hongos` o `Pólenes de árboles y
  arbustos`. La estación está en el metadato (`ESTACION`), con coordenadas X, Y que no declaran su sistema.

## 4. El contrato

Una columna que no está en el conjunto medido (o que falta), un `tipo_muestra` o un `nivel` desconocidos, una fecha
ilegible o imposible, una concentración que no es un número no negativo, un tiempo de muestreo que no es un entero
positivo, un grupo con datos y sin nombre, una muestra repetida `(fecha, tipo)` y un archivo vacío, que no sea UTF-8
o sin filas se rechazan con `PolenInvalido`. Una línea sin fecha se saltea y se cuenta.

## 5. La salida

`leer()` devuelve `muestreos` (una por fecha y tipo) y `mediciones` (una por taxón, con su unidad, ventana, nivel
publicado, nivel calculado y umbrales). `serie()`, `ultimos()`, `huecos()` y `resumen()` consultan lo leído. Ninguna
función dice «hoy hay mucho polen» ni «riesgo alto»: usa el nivel de la fuente y su aviso.

    python -m uydatos.polen bajar datos/polen 2026-01-01 2026-12-31
    python -m uydatos.polen ultimos datos/polen/polen_2026.csv 7
    python -m uydatos.polen serie datos/polen/polen_2026.csv Pastos
    python -m uydatos.polen huecos datos/polen/polen_2026.csv
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
import unicodedata
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Optional, Sequence

from uydatos import catalogo, errores, procedencia, red, registro
from uydatos.errores import DatosInvalidos, legible

ACCIONES = catalogo.ACCIONES
DATASET = "intendencia-montevideo-monitoreo-de-polen-y-esporas-fungicas-en-el-aire-de-montevideo"
ESTACION = "Malvín Norte (Facultad de Ciencias)"
AVISO = (
    "Datos recabados por el Laboratorio de Palinología de la Facultad de Ciencias (Udelar). La Facultad no se hace "
    "responsable por los cálculos, informaciones o análisis que se obtengan de ellos, ni de su interpretación."
)

BASE = ["id", "tipo_muestra", "longitud", "latitud", "nombre", "fechahora_muestra", "fecha_muestra", "nivel"]
GRUPOS = (
    "cladosporium", "alternaria", "cipreses", "eucalipto", "fresno", "olivo", "platano", "pastos", "parietaria",
    "altamisa", "artemisia", "quenopodios", "otras",
)  # fmt: skip
SUFIJOS = ("nombre", "concentracion", "tiempomuestreo", "nivel")
COLUMNAS = BASE + [f"{g}_{s}" for g in GRUPOS for s in SUFIJOS]
ALIAS_ENCABEZADO = {"artamisia": "artemisia"}  # el encabezado de 2023 está mal escrito
TIPOS = {"hongos": "esporas/m3", "polenarboles": "granos/m3", "polenhierbas": "granos/m3"}
NIVELES = ("bajo", "medio", "alto")
MAXIMO = 1_000_000.0  # concentración física amplia: el máximo medido es 5.988

# `bajo < a`, `medio a..b` (inclusive), `alto > b`. Copiado del metadato oficial; el test lo compara con él.
UMBRALES: dict[str, tuple] = {
    "altamisa": (1, 2),
    "artemisia": (1, 25),
    "otras compuestas": (10, 25),
    "quenopodios y otros": (1, 25),
    "parietaria y afines": (1, 15),
    "pastos y cereales": (12, 28),
    "cipreses y afines": (3, 8),
    "eucalipto y afines": (31, 50),
    "fresno": (16, 90),
    "olivo": (20, 50),
    "platano": (7, 32),
    "alternaria": (26, 73),
    "cladosporium": (173, 529),
}

_FECHA_HORA = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")
_NUMERO = re.compile(r"^\d+(?:\.\d+)?$")
_ENTERO = re.compile(r"^\d+$")
_NUM = r"(\d+(?:[.,]\d+)?)"


class PolenInvalido(DatosInvalidos):
    """Los CSV de polen no tienen la forma medida o un dato no cumple el contrato."""


def clave(texto: str) -> str:
    """Minúsculas, sin acentos ni signos: `Plátano` y `platano` son la misma clave."""
    t = unicodedata.normalize("NFKD", texto).lower()
    t = re.sub(r"[^a-z0-9 ]", "", t)
    return re.sub(r"\s+", " ", t).strip()


def _num(texto: str) -> float:
    return float(texto.replace(",", "."))


def _entero_si_se_puede(v: float) -> Any:
    return int(v) if float(v).is_integer() else v


@errores.lectura(PolenInvalido)
def leer_umbrales(ruta: Path) -> dict[str, tuple]:
    """Los umbrales por taxón del metadato oficial (`<Taxón>_nivel: bajo|medio|alto`). No sale a la red.

    Rechaza un taxón al que le falte un nivel o cuyos bordes no encajen (el máximo del medio debe ser el borde del
    alto y el del bajo el mínimo del medio): con un hueco, un valor caería en ningún nivel.
    """
    ruta = Path(ruta)
    if not ruta.is_file():
        raise PolenInvalido(f"{ruta}: el archivo no está en el disco")
    with legible(PolenInvalido, ruta):
        texto = ruta.read_bytes().decode("utf-8-sig")
    partes: dict[str, dict[str, Any]] = {}
    for fila in csv.reader(io.StringIO(texto, newline="")):
        if len(fila) < 2:
            continue
        m = re.match(r"^(.*)_nivel:\s*(bajo|medio|alto)\s*$", unicodedata.normalize("NFC", fila[0]).strip())
        if not m:
            continue
        taxon, nivel = clave(m[1]), m[2]
        expl = fila[1]
        if nivel == "bajo" and (x := re.findall(rf"<\s*{_NUM}", expl)):
            partes.setdefault(taxon, {})["bajo"] = _num(x[-1])
        elif nivel == "alto" and (x := re.findall(rf">\s*{_NUM}", expl)):
            partes.setdefault(taxon, {})["alto"] = _num(x[-1])
        elif nivel == "medio" and (x := re.findall(rf"{_NUM}\s*-\s*{_NUM}", expl)):
            partes.setdefault(taxon, {})["medio"] = (_num(x[-1][0]), _num(x[-1][1]))
    salida: dict[str, tuple] = {}
    for taxon, p in sorted(partes.items()):
        if set(p) != {"bajo", "medio", "alto"}:
            raise PolenInvalido(f"umbrales de {taxon!r}: faltan niveles {sorted({'bajo', 'medio', 'alto'} - set(p))}")
        if not (p["bajo"] == p["medio"][0] and p["medio"][1] == p["alto"] and p["medio"][0] < p["medio"][1]):
            raise PolenInvalido(
                f"umbrales de {taxon!r} inconsistentes: bajo<{p['bajo']}, medio {p['medio']}, alto>{p['alto']}"
            )
        salida[taxon] = (_entero_si_se_puede(p["bajo"]), _entero_si_se_puede(p["alto"]))
    return salida


def nivel_de(taxon: str, concentracion: float) -> str:
    """El nivel (`bajo`, `medio`, `alto`) que le corresponde a una concentración según `UMBRALES`.

    `bajo` por debajo de `a`; `medio` de `a` a `b`, ambos incluidos; `alto` por encima de `b`.
    """
    u = UMBRALES.get(clave(taxon))
    if u is None:
        raise PolenInvalido(f"{taxon!r}: sin umbrales (la fuente no define niveles para ese grupo)")
    return "bajo" if concentracion < u[0] else ("medio" if concentracion <= u[1] else "alto")


def _fecha_hora(texto: str, ruta: Path, n: int, columna: str) -> datetime:
    t = texto.strip()
    if not _FECHA_HORA.match(t):
        raise PolenInvalido(
            f"{ruta.name} fila {n}: fecha ilegible en {columna}: {texto!r}; se esperaba AAAA-MM-DD HH:MM:SS"
        )
    try:
        return datetime.strptime(t, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        raise PolenInvalido(f"{ruta.name} fila {n}: fecha imposible en {columna}: {texto!r}") from None


def _nivel(texto: str, ruta: Path, n: int, columna: str) -> Optional[str]:
    t = texto.strip()
    if not t:
        return None
    if t not in NIVELES:
        raise PolenInvalido(f"{ruta.name} fila {n}: nivel desconocido en {columna}: {texto!r}; hay {list(NIVELES)}")
    return t


@errores.lectura(PolenInvalido)
def leer(ruta: Path) -> dict:
    """Lee un CSV anual y devuelve `muestreos` y `mediciones`, de la fecha más vieja a la más nueva.

    **`muestreos`**, uno por `(fecha, tipo_muestra)`: `fecha` (`date`), `reportado` (`datetime`, la hora del reporte,
    no de la colecta), `tipo_muestra`, `nivel` (el de la fila, tal como lo publica la fuente), `con_dato` y
    `sin_dato` (taxones con y sin concentración), `ventanas_min` y `ventana_min` (la mayor), `nivel_maximo_de_grupos`
    y `nivel_distinto` (la fila no es el máximo de sus grupos).

    **`mediciones`**, una por taxón de cada fila, incluidas las que figuran sin dato (`concentracion` `None`):
    `fecha`, `tipo_muestra`, `grupo`, `taxon`, `concentracion`, `unidad`, `ventana_min`, `ventana_horas`,
    `nivel_publicado`, `nivel_calculado` (con `UMBRALES`, solo si la fuente publica nivel), `umbrales` y
    `discrepancia`.
    """
    ruta = Path(ruta)
    if not ruta.is_file():
        raise PolenInvalido(f"{ruta}: el archivo no está en el disco")
    try:
        texto = ruta.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise PolenInvalido(f"{ruta.name}: no es UTF-8 (los cuatro años medidos lo son)") from None
    lector = csv.reader(io.StringIO(texto, newline=""))
    try:
        crudo = next(lector)
    except StopIteration:
        raise PolenInvalido(f"{ruta.name}: archivo vacío") from None
    encabezado = []
    for c in crudo:
        c = c.replace("﻿", "").strip()
        for viejo, nuevo in ALIAS_ENCABEZADO.items():
            c = c.replace(viejo, nuevo)
        encabezado.append(c)
    if len(set(encabezado)) != len(encabezado) or set(encabezado) != set(COLUMNAS):
        faltan, sobran = sorted(set(COLUMNAS) - set(encabezado)), sorted(set(encabezado) - set(COLUMNAS))
        raise PolenInvalido(f"{ruta.name}: columnas inesperadas; faltan {faltan} y sobran {sobran}")
    i_fecha = encabezado.index("fecha_muestra")
    muestreos: list[dict] = []
    mediciones: list[dict] = []
    vistos: set[tuple] = set()
    sin_fecha = discrepantes = 0
    for n, c in enumerate(lector, start=2):
        if len(c) <= i_fecha or not c[i_fecha].strip():
            sin_fecha += 1
            continue
        if len(c) != len(encabezado):
            raise PolenInvalido(f"{ruta.name} fila {n}: {len(c)} columnas, se esperaban {len(encabezado)}")
        d = dict(zip(encabezado, (x.strip() for x in c)))
        fecha = _fecha_hora(d["fecha_muestra"], ruta, n, "fecha_muestra").date()
        reportado = _fecha_hora(d["fechahora_muestra"], ruta, n, "fechahora_muestra")
        tipo = d["tipo_muestra"]
        if tipo not in TIPOS:
            raise PolenInvalido(f"{ruta.name} fila {n}: tipo_muestra desconocido {tipo!r}; hay {list(TIPOS)}")
        if (fecha, tipo) in vistos:
            raise PolenInvalido(f"{ruta.name} fila {n}: muestra repetida {fecha} {tipo}")
        vistos.add((fecha, tipo))
        nivel_fila = _nivel(d["nivel"], ruta, n, "nivel")
        if nivel_fila is None:
            raise PolenInvalido(f"{ruta.name} fila {n}: nivel desconocido en nivel: ''")
        con_dato = sin_dato = 0
        ventanas: set[int] = set()
        niveles_grupo: list[str] = []
        for g in GRUPOS:
            nombre, conc, tm, niv = (d[f"{g}_{s}"] for s in SUFIJOS)
            if not (nombre or conc or tm or niv):
                continue
            if not nombre:
                raise PolenInvalido(f"{ruta.name} fila {n}: el grupo {g!r} trae datos y sin nombre")
            if conc:
                if not _NUMERO.match(conc):
                    raise PolenInvalido(f"{ruta.name} fila {n}: concentración no numérica en {g}: {conc!r}")
                valor: Optional[float] = float(conc)
                if valor > MAXIMO:
                    raise PolenInvalido(
                        f"{ruta.name} fila {n}: concentración {g}={valor:g} fuera de rango 0..{MAXIMO:g}"
                    )
            else:
                valor = None
            if tm:
                if not _ENTERO.match(tm) or int(tm) <= 0:
                    raise PolenInvalido(
                        f"{ruta.name} fila {n}: tiempomuestreo inválido en {g}: {tm!r}; se esperaba un entero positivo"
                    )
                ventana: Optional[int] = int(tm)
                if valor is not None:
                    ventanas.add(ventana)
            else:
                ventana = None
            publicado = _nivel(niv, ruta, n, f"{g}_nivel")
            umbrales = UMBRALES.get(clave(nombre))
            calculado = nivel_de(nombre, valor) if (valor is not None and publicado is not None and umbrales) else None
            discrepancia = calculado is not None and calculado != publicado
            discrepantes += discrepancia
            if valor is None:
                sin_dato += 1
            else:
                con_dato += 1
            if publicado:
                niveles_grupo.append(publicado)
            mediciones.append(
                {
                    "fecha": fecha,
                    "tipo_muestra": tipo,
                    "grupo": g,
                    "taxon": nombre,
                    "concentracion": valor,
                    "unidad": TIPOS[tipo],
                    "ventana_min": ventana if valor is not None else None,
                    "ventana_horas": ventana / 60 if (ventana and valor is not None) else None,
                    "nivel_publicado": publicado,
                    "nivel_calculado": calculado,
                    "umbrales": umbrales,
                    "discrepancia": discrepancia,
                }
            )
        maximo = max(niveles_grupo, key=NIVELES.index) if niveles_grupo else None
        muestreos.append(
            {
                "fecha": fecha,
                "reportado": reportado,
                "tipo_muestra": tipo,
                "nivel": nivel_fila,
                "con_dato": con_dato,
                "sin_dato": sin_dato,
                "ventanas_min": tuple(sorted(ventanas)),
                "ventana_min": max(ventanas) if ventanas else None,
                "nivel_maximo_de_grupos": maximo,
                "nivel_distinto": maximo is not None and nivel_fila != maximo,
            }
        )
    if not muestreos:
        raise PolenInvalido(f"{ruta.name}: archivo sin filas de datos")
    muestreos.sort(key=lambda x: (x["fecha"], x["tipo_muestra"]))
    mediciones.sort(key=lambda x: (x["fecha"], x["tipo_muestra"]))
    return {
        "muestreos": muestreos,
        "mediciones": mediciones,
        "estacion": ESTACION,
        "unidades": dict(TIPOS),
        "aviso": AVISO,
        "sin_fecha": sin_fecha,
        "niveles_discrepantes": discrepantes,
        "desde": muestreos[0]["fecha"],
        "hasta": muestreos[-1]["fecha"],
    }


def _partes(entrada: Any) -> tuple[list[dict], list[dict]]:
    if isinstance(entrada, dict):
        return entrada["muestreos"], entrada.get("mediciones", [])
    return list(entrada), []


def huecos(entrada: Any) -> list[dict]:
    """Los días sin cobertura entre muestras consecutivas del mismo tipo, según la ventana de cada una.

    Una muestra del día `d` con ventana `w` cubre los `w` minutos anteriores: si la anterior fue antes de `d - w`,
    los días que quedan en el medio no se midieron. Acepta la salida de `leer()` o una lista de `muestreos`. Las
    filas sin ninguna concentración (sin ventana) no entran. Devuelve `{tipo_muestra, desde, hasta, dias}`.
    """
    muestreos, _ = _partes(entrada)
    por_tipo: dict[str, list[dict]] = {}
    for m in sorted(muestreos, key=lambda x: x["fecha"]):
        if m["ventana_min"]:
            por_tipo.setdefault(m["tipo_muestra"], []).append(m)
    salida = []
    for tipo, lista in por_tipo.items():
        for previa, actual in zip(lista, lista[1:]):
            dias_ventana = -(-actual["ventana_min"] // 1440)
            desde = previa["fecha"] + timedelta(days=1)
            hasta = actual["fecha"] - timedelta(days=dias_ventana)
            if hasta >= desde:
                salida.append({"tipo_muestra": tipo, "desde": desde, "hasta": hasta, "dias": (hasta - desde).days + 1})
    return sorted(salida, key=lambda x: (x["desde"], x["tipo_muestra"]))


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
        raise PolenInvalido(f"{nombre} {valor!r}: fecha ilegible, se espera AAAA-MM-DD") from None


def serie(res: dict, taxon: str, desde: Any = None, hasta: Any = None) -> list[dict]:
    """Las mediciones **con dato** de un taxón (sin acentos ni mayúsculas) entre dos fechas, de la más vieja a la nueva.

    Un taxón que figura en el archivo pero sin concentración no aparece: use `res["mediciones"]` para verlos."""
    taxones = {clave(m["taxon"]): m["taxon"] for m in res["mediciones"]}
    k = clave(taxon)
    if k not in taxones:
        raise PolenInvalido(f"taxón desconocido {taxon!r}; hay {sorted(taxones.values())}")
    ini, fin = _a_fecha(desde, "desde"), _a_fecha(hasta, "hasta")
    return [
        m
        for m in res["mediciones"]
        if clave(m["taxon"]) == k
        and m["concentracion"] is not None
        and (ini is None or m["fecha"] >= ini)
        and (fin is None or m["fecha"] <= fin)
    ]


def ultimos(res: dict, dias: int = 7) -> dict[str, dict]:
    """La última medición **con dato** de cada taxón en los `dias` días que terminan en la última fecha leída.

    Cada una trae su fecha: un taxón que no se midió esos días no aparece. No dice cuánto polen hay «hoy»: la
    última fecha leída puede ser de hace semanas.
    """
    if dias < 0:
        raise PolenInvalido(f"`dias` no puede ser negativo, llegó {dias!r}")
    limite = res["hasta"] - timedelta(days=dias)
    ultimos_: dict[str, dict] = {}
    for m in sorted(res["mediciones"], key=lambda x: x["fecha"]):
        if m["concentracion"] is not None and m["fecha"] >= limite:
            ultimos_[m["taxon"]] = m
    return ultimos_


def resumen(res: dict) -> dict:
    """Cobertura, tipos, discrepancias y extremos por taxón de lo leído."""
    if not res["muestreos"]:
        raise PolenInvalido("resumen() necesita al menos un muestreo: la serie vino vacía")
    taxones: dict[str, dict] = {}
    for m in res["mediciones"]:
        if m["concentracion"] is None:
            continue
        t = taxones.setdefault(
            m["taxon"], {"n": 0, "min": m["concentracion"], "max": m["concentracion"], "unidad": m["unidad"]}
        )
        t["n"] += 1
        t["min"], t["max"] = min(t["min"], m["concentracion"]), max(t["max"], m["concentracion"])
    return {
        "muestreos": len(res["muestreos"]),
        "fechas": len({m["fecha"] for m in res["muestreos"]}),
        "desde": res["desde"],
        "hasta": res["hasta"],
        "tipos": dict(Counter(m["tipo_muestra"] for m in res["muestreos"])),
        "sin_ninguna_concentracion": sum(1 for m in res["muestreos"] if m["con_dato"] == 0),
        "nivel_de_fila_distinto": sum(1 for m in res["muestreos"] if m["nivel_distinto"]),
        "niveles_discrepantes": res["niveles_discrepantes"],
        "taxones": taxones,
    }


def recursos_vigentes() -> dict:
    """Los metadatos y los años, con lo que el catálogo declara de cada uno. **Sale a la red.**

    El rol sale del nombre del recurso: `metadatos_datos`, `metadatos_estacion` y `anios` (lista ordenada por año).
    """
    paquete = catalogo.accion("package_show", base=ACCIONES, id=DATASET)
    unicos: dict[str, dict] = {}
    anios: list[dict] = []
    for r in paquete.get("resources") or []:
        nombre = (r.get("name") or "").strip()
        k = clave(nombre)
        ficha = {
            "recurso": r.get("id") or "",
            "nombre": nombre,
            "archivo": (r.get("url") or "").rsplit("/", 1)[-1],
            "url": r.get("url") or "",
            "bytes": r.get("size"),
            "modificado": r.get("last_modified") or r.get("metadata_modified") or "",
        }
        if k.startswith("metadatos de estacion"):
            rol = "metadatos_estacion"
        elif k.startswith("metadatos de datos"):
            rol = "metadatos_datos"
        elif (m := re.search(r"medidas de monitoreo\s+(\d{4})$", k)) and k.startswith("medidas de monitoreo"):
            if any(a["anio"] == int(m[1]) for a in anios):
                raise PolenInvalido(f"{DATASET}: el año {m[1]} figura dos veces")
            anios.append({**ficha, "anio": int(m[1])})
            continue
        else:
            continue
        if rol in unicos:
            raise PolenInvalido(f"{DATASET}: más de un recurso para {rol}")
        unicos[rol] = ficha
    faltan = sorted({"metadatos_datos", "metadatos_estacion"} - set(unicos))
    if faltan or not anios:
        raise PolenInvalido(f"{DATASET}: no se encontró {faltan or 'ningún año de datos'}")
    anios.sort(key=lambda a: a["anio"])
    return {**unicos, "anios": anios}


def anios_que_tocan(desde: Any, hasta: Any, vigentes: Optional[dict] = None) -> list[dict]:
    """Los años que se cruzan con `[desde, hasta]`. Un año que no se publica, en medio o en el borde, se rechaza."""
    ini, fin = _a_fecha(desde, "desde"), _a_fecha(hasta, "hasta")
    if ini is None or fin is None:
        raise PolenInvalido("anios_que_tocan necesita `desde` y `hasta`")
    if ini > fin:
        raise PolenInvalido(f"rango al revés: {ini} es posterior a {fin}")
    vigentes = vigentes if vigentes is not None else recursos_vigentes()
    por_anio = {a["anio"]: a for a in vigentes["anios"]}
    pedidos = list(range(ini.year, fin.year + 1))
    if any(y not in por_anio for y in pedidos):
        cobertura = f"{min(por_anio)} a {max(por_anio)}"
        raise PolenInvalido(f"{ini} a {fin}: fuera de lo que publica la fuente (años {cobertura})")
    return [por_anio[y] for y in pedidos]


def descargar(destino: Path, desde: Any, hasta: Any) -> dict[str, Path]:
    """Baja los dos metadatos y los años que tocan `[desde, hasta]` a `destino`. **Sale a la red.** Sin URL fija."""
    destino = Path(destino)
    v = recursos_vigentes()
    salida = {
        "metadatos_datos": red.bajar(v["metadatos_datos"]["url"], destino / "metadatos_datos.csv"),
        "metadatos_estacion": red.bajar(v["metadatos_estacion"]["url"], destino / "metadatos_estacion.csv"),
    }
    for a in anios_que_tocan(desde, hasta, v):
        salida[f"polen_{a['anio']}"] = red.bajar(a["url"], destino / f"polen_{a['anio']}.csv")
    return salida


def origen() -> dict:
    """Quién publica el dataset y bajo qué licencia, para `sello(..., origen=origen())`. **Sale a la red.**"""
    return catalogo.origen(DATASET)


def sello(
    ruta: Path, filas: Any = None, *, url: Optional[str] = None, origen: Optional[dict] = None
) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha, sha256, bytes y filas. Con `url` no sale a la red."""
    if filas is not None and not isinstance(filas, int):
        filas = len(filas["muestreos"] if isinstance(filas, dict) else filas)
    return procedencia.sello(
        "Intendencia de Montevideo y Facultad de Ciencias — polen y esporas",
        ruta=Path(ruta),
        url=url,
        filas=filas,
        **(origen or {}),
    )


REGISTRO: registro.Fuente = {
    "lector": "polen",
    "tipo": "catalogo",
    "datasets": (DATASET,),
    "recurso": None,
    "medido": "2026-12-18",
    "trampa": (
        "Una celda vacía no es cero, cada fecha cubre una ventana de 24 a 144 h con huecos de meses, la columna "
        "`otras` cambia de significado y el nivel de la fila no siempre es el máximo de sus grupos."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """El adaptador del informe semanal (`uydatos.verificar`): baja el año más reciente (150 KB) y lo valida."""
    ultimo = recursos_vigentes()["anios"][-1]
    ruta = red.bajar(ultimo["url"], Path(d) / "polen.csv")
    return {"ruta": ruta, **registro.forma(leer(ruta)["muestreos"])}


def _linea(m: dict) -> str:
    nivel = m["nivel_publicado"] or "—"
    return f"{m['fecha']}  {m['taxon']:<24} {m['concentracion']:>10.2f} {m['unidad']:<10} nivel {nivel}"


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.polen", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja los metadatos y los años que tocan un rango (sale a la red)")
    b.add_argument("destino", type=Path)
    b.add_argument("desde")
    b.add_argument("hasta")
    u = sub.add_parser("ultimos", help="la última medición de cada taxón en los últimos N días leídos")
    u.add_argument("archivo", type=Path)
    u.add_argument("dias", type=int, nargs="?", default=7)
    s = sub.add_parser("serie", help="las mediciones de un taxón")
    s.add_argument("archivo", type=Path)
    s.add_argument("taxon")
    s.add_argument("desde", nargs="?")
    s.add_argument("hasta", nargs="?")
    h = sub.add_parser("huecos", help="los días sin cobertura entre muestras consecutivas")
    h.add_argument("archivo", type=Path)
    args = ap.parse_args(argv)
    try:
        if args.orden == "bajar":
            for rol, ruta in descargar(args.destino, args.desde, args.hasta).items():
                print(f"{rol:20} {ruta}")
            return 0
        print(AVISO, file=sys.stderr)
        res = leer(args.archivo)
        if args.orden == "ultimos":
            for m in ultimos(res, args.dias).values():
                print(_linea(m))
        elif args.orden == "serie":
            for m in serie(res, args.taxon, args.desde, args.hasta):
                print(_linea(m))
        else:
            for x in huecos(res):
                print(f"{x['tipo_muestra']:<14} {x['desde']} a {x['hasta']} ({x['dias']} días sin cobertura)")
        return 0
    except (PolenInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(errores.correr(main))
