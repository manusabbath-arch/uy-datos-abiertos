"""Egresados de educación pública por departamento (ANEP, Observatorio de la Educación).

## 1. La fuente

Los publica la ANEP (Sectorial de Planificación Educativa — División de Investigación, Evaluación y
Estadística, DIEE) en el Observatorio de la Educación, `https://observatorio.anep.edu.uy/resultados/egreso`.
Son tres XLSX de descarga directa (HTTP 200, sin autenticación):

- **6.° de Primaria común**: `https://observatorio.anep.edu.uy/sites/default/files/arch/Resul_Eg_Indi1.xlsx`
- **Ciclo Básico de Secundaria**: `https://observatorio.anep.edu.uy/sites/default/files/arch/Resul_Eg_Indi2.xlsx`
- **Bachillerato de Secundaria**: `https://observatorio.anep.edu.uy/sites/default/files/arch/Resul_Eg_Indi4.xlsx`

No están en el catálogo nacional: es una URL directa, así que `datasets=()` y la vigilancia de
cambios se mide a mano. Los tres declaran actualización `Ago 26` (`Last-Modified` del 10/09/2026).

## 2. La medicion

Medido el 2026-12-24 (hora de Montevideo), descargando los tres archivos:

- `primaria_6to` — `Resul_Eg_Indi1.xlsx`, 61.875 bytes, hoja `Resul_Eg_Indi1`, 30×22, 11 años (2015–2025);
  sha256 `c42e5f09f52fef5a4f60ce2899f5d63e36bc7ee2640c7cdf3935426f64aebf2b`.
- `ciclo_basico` — `Resul_Eg_Indi2.xlsx`, 61.986 bytes, hoja `Resul_Eg_Indi2`, 34×20, 9 años (2017–2025);
  sha256 `dfa2cba4664df54a6eda244740a117a66abdedd226ee44c81114be96a604a9fc`.
- `bachillerato` — `Resul_Eg_Indi4.xlsx`, 62.611 bytes, hoja `Resul_Eg_Indi4`, 34×29, 8 años (2018–2025);
  sha256 `4c643009a30851dccba26ab320c01338c22de7c60ce75d0b1bcc812dcd18cbd2`.

Las tres hojas tienen la misma forma: fila 1 con `Fecha actualización Ago 26`, fila 2 con el título,
fila 4 con los años, filas 5–25 con **21 filas de datos** (`Total ...`, `MONTEVIDEO`, `INTERIOR` y los
18 departamentos del interior en orden alfabético), la fila 26 con `Fuente: ...` y las siguientes con
`Nota:`/`notas:`. Después de las notas y el pie institucional la hoja sigue con ~90 filas vacías.
Hay **0 nulos** y **0 `s/d`** en las tres. Cifras medidas: Primaria 2015 Total 41.993 y 2025 39.575;
Ciclo Básico 2017 Total 24.456 y 2025 27.084; Bachillerato 2018 Total 9.738 y 2025 13.836.

## 3. Las trampas

1. **Artefactos de punto flotante de Excel en Primaria**: 89 celdas vienen como `float` por fórmulas
   (`39462.99999999999`, `12398.999999999998`, `7048.000000000004`), todas a menos de `7.3e-12` de un
   entero. Se redondean a `int` sólo si están a `1e-6` o menos; un `12.5` o un texto se rechazan.
2. **Sufijos de nota en los encabezados de año**: Ciclo Básico y Bachillerato traen `"2020 (b)"` y
   `"2021 (b)"`. El año sale como `2020`/`2021` y el sufijo va a `nota_anio` (`"b"`).
3. **`MONTEVIDEO` en mayúsculas y agregados mezclados**: se normaliza a `Montevideo`; `Total ...` e
   `INTERIOR` se marcan con `es_total=True` (como `"Total"` e `"Interior"`). Por defecto no se devuelven.
4. **Fórmulas con valor cacheado**: en Ciclo Básico y Bachillerato las celdas de Total e Interior son
   fórmulas (`=F6+F7`, `=SUM(F8:F25)`). `hojas.leer` usa `data_only=True` y lee el valor cacheado; sin
   él quedarían vacías.
5. **Filas que no son datos**: después de la fila 25 aparecen `Fuente:`, `Nota:` o `notas:` y un pie
   institucional, más filas vacías hasta `max_row`. La lectura corta en `Fuente:`/`Nota:`/`notas:`.
6. **Coherencia obligatoria**: en todos los años y niveles se comprobó `Total == Montevideo + Interior`
   e `Interior == suma de los 18 departamentos`. Si no cierra, el archivo se rechaza en vez de devolver
   dos totales distintos. Los agregados tienen nombres fijos (`Total`, `Interior`) y las 19 columnas
   departamentales se validan completas.

## 4. El contrato

Tabla larga, una fila por `(nivel, anio, departamento)` con exactamente estas columnas:

    {"nivel": "primaria_6to", "anio": 2015, "departamento": "Montevideo",
     "es_total": False, "egresados": 12399, "nota_anio": None}

`nivel` es `primaria_6to`, `ciclo_basico` o `bachillerato`; `anio` es un entero del encabezado;
`departamento` es uno de los 19 departamentos normalizados o los agregados `Total` e `Interior`;
`es_total` indica agregados; `egresados` es un entero no negativo; `nota_anio` es el sufijo del
encabezado (`"b"`) o `None`. Se rechazan: una hoja sin encabezado de años, años repetidos o no
correlativos, filas con departamentos desconocidos o faltantes, valores no numéricos, no enteros o
negativos, columnas inesperadas y totales incoherentes. La excepción es `AnepEgresosInvalido`, que
hereda de `DatosInvalidos`.

`leer()` acepta la carpeta que deja `descargar()`, un dict `{nivel: ruta}` o un solo archivo (si el
nombre o `nivel=` lo identifican), y filtra por `nivel`, `departamento`, `anio` o rango
`desde`/`hasta` (inclusivo); `incluir_totales=False` deja afuera `Total` e `Interior`. Devuelve
`{"filas": [...], "procedencia": {nivel: Sello}}`.

## 5. La salida y el sello

`leer()` cierra con la procedencia completa: un sello de `uydatos.procedencia` por archivo leído
(fuente, URL, fecha de la copia, bytes, sha256 y filas). `sello(ruta, nivel=...)` arma el de una copia;
si el nombre del archivo es el de la fuente (`Resul_Eg_IndiN.xlsx`) o el canónico
(`anep_egresos_indiN.xlsx`), el nivel se infiere.

## 6. La red

Sólo por `uydatos.red.bajar`; `descargar(destino)` baja los tres archivos a la carpeta `destino` con
nombres canónicos `anep_egresos_indi{1,2,4}.xlsx` y devuelve `{nivel: ruta}`.

## 7. Los tests

`tests/test_anep_egresos.py` usa los tres XLSX reales en `tests/fixtures/` (los hashes y tamaños de la
tabla), copias retocadas en `tmp_path` para los rechazos y un test `red` contra la fuente.

## 8. El registro

Se declara en `REGISTRO` en este módulo, con `verificar_fuente`, para que `fuentes`, `verificar` y
`python -m uydatos` lo descubran sin tocar tablas centrales.

Uso:
    python -m uydatos.anep_egresos bajar datos/anep_egresos
    python -m uydatos.anep_egresos resumen datos/anep_egresos --totales
    python -m uydatos.anep_egresos ver datos/anep_egresos --nivel bachillerato --departamento Salto
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence

from uydatos import errores, hojas, procedencia, red, registro
from uydatos.errores import DatosInvalidos

NIVELES = ("primaria_6to", "ciclo_basico", "bachillerato")
URLS = {
    "primaria_6to": "https://observatorio.anep.edu.uy/sites/default/files/arch/Resul_Eg_Indi1.xlsx",
    "ciclo_basico": "https://observatorio.anep.edu.uy/sites/default/files/arch/Resul_Eg_Indi2.xlsx",
    "bachillerato": "https://observatorio.anep.edu.uy/sites/default/files/arch/Resul_Eg_Indi4.xlsx",
}
ARCHIVOS = {
    "primaria_6to": "anep_egresos_indi1.xlsx",
    "ciclo_basico": "anep_egresos_indi2.xlsx",
    "bachillerato": "anep_egresos_indi4.xlsx",
}
ORIGINALES = {
    "primaria_6to": "Resul_Eg_Indi1.xlsx",
    "ciclo_basico": "Resul_Eg_Indi2.xlsx",
    "bachillerato": "Resul_Eg_Indi4.xlsx",
}
HOJAS = {
    "primaria_6to": "Resul_Eg_Indi1",
    "ciclo_basico": "Resul_Eg_Indi2",
    "bachillerato": "Resul_Eg_Indi4",
}

INTERIOR = (
    "Artigas",
    "Canelones",
    "Cerro Largo",
    "Colonia",
    "Durazno",
    "Flores",
    "Florida",
    "Lavalleja",
    "Maldonado",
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
DEPARTAMENTOS = ("Montevideo", *INTERIOR)
AGREGADOS = ("Total", "Interior")
COLUMNAS = ["nivel", "anio", "departamento", "es_total", "egresados", "nota_anio"]
FUENTE = "ANEP, Observatorio de la Educación — egresados de educación pública por departamento"

_POR_NOMBRE: dict[str, str] = {}
for _nivel in NIVELES:
    _POR_NOMBRE[ARCHIVOS[_nivel].casefold()] = _nivel
    _POR_NOMBRE[ORIGINALES[_nivel].casefold()] = _nivel
_DEPTO_POR_CASEFOLD = {d.casefold(): d for d in DEPARTAMENTOS}
_TOLERANCIA = 1e-6
_PIE = re.compile(r"^(fuente|notas?)\s*:", re.IGNORECASE)
_ANIO_TEXTO = re.compile(r"^(\d{4})(?:\s*\(([^()]*)\))?$")


class AnepEgresosInvalido(DatosInvalidos):
    """La planilla o la consulta no cumplen el contrato medido de ANEP."""


def _vacia(celda: object) -> bool:
    return celda is None or (isinstance(celda, str) and not celda.strip())


def _nivel_de_ruta(ruta: Path, nivel: Optional[str]) -> str:
    if nivel is not None:
        if nivel not in NIVELES:
            raise AnepEgresosInvalido(f"nivel desconocido {nivel!r}; hay {list(NIVELES)}")
        return nivel
    inferido = _POR_NOMBRE.get(Path(ruta).name.casefold())
    if inferido is None:
        raise AnepEgresosInvalido(f"{ruta}: no se reconoce el nivel por el nombre; indique nivel=")
    return inferido


def _clasificar(etiqueta: str, ruta: Path, fila: int) -> tuple[str, bool]:
    texto = " ".join(etiqueta.split())
    clave = texto.casefold()
    if clave == "total" or clave.startswith("total "):
        return "Total", True
    if clave == "interior":
        return "Interior", True
    if clave in _DEPTO_POR_CASEFOLD:
        return _DEPTO_POR_CASEFOLD[clave], False
    raise AnepEgresosInvalido(f"{ruta.name} fila {fila}: departamento o agregado desconocido {etiqueta!r}")


def _egresados(celda: object, donde: str) -> int:
    if isinstance(celda, bool) or not isinstance(celda, (int, float)):
        raise AnepEgresosInvalido(f"{donde}: el valor {celda!r} no es un número entero")
    if isinstance(celda, float):
        if not math.isfinite(celda):
            raise AnepEgresosInvalido(f"{donde}: el valor {celda!r} no es un número entero")
        redondeado = round(celda)
        if abs(celda - redondeado) > _TOLERANCIA:
            raise AnepEgresosInvalido(f"{donde}: el valor {celda!r} no es un número entero")
        valor = int(redondeado)
    else:
        valor = celda
    if valor < 0:
        raise AnepEgresosInvalido(f"{donde}: el valor {celda!r} es negativo")
    return valor


def _parece_anio(celda: object) -> bool:
    if isinstance(celda, bool):
        return False
    if isinstance(celda, (int, float)):
        return 1900 <= celda <= 2100
    if isinstance(celda, str):
        return bool(_ANIO_TEXTO.match(celda.strip()))
    return False


def _anio_celda(celda: object, ruta: Path, fila: int, columna: int) -> tuple[int, Optional[str]]:
    donde = f"{ruta.name} fila {fila} columna {columna}"
    if isinstance(celda, bool):
        raise AnepEgresosInvalido(f"{donde}: el encabezado trae {celda!r} donde se esperaba un año")
    if isinstance(celda, int):
        anio, nota = celda, None
    elif isinstance(celda, float):
        if not math.isfinite(celda) or abs(celda - round(celda)) > _TOLERANCIA:
            raise AnepEgresosInvalido(f"{donde}: el encabezado trae {celda!r} donde se esperaba un año")
        anio, nota = int(round(celda)), None
    elif isinstance(celda, str):
        texto = celda.strip()
        m = _ANIO_TEXTO.match(texto)
        if not m:
            raise AnepEgresosInvalido(f"{donde}: el encabezado trae {celda!r} donde se esperaba un año")
        anio = int(m.group(1))
        sufijo = m.group(2)
        nota = sufijo.strip() if sufijo is not None else None
        if sufijo is not None and not nota:
            raise AnepEgresosInvalido(f"{donde}: el sufijo de {celda!r} está vacío")
    else:
        raise AnepEgresosInvalido(f"{donde}: el encabezado trae {celda!r} donde se esperaba un año")
    if not 1900 <= anio <= 2100:
        raise AnepEgresosInvalido(f"{donde}: el año {anio} está fuera de 1900..2100")
    return anio, nota


def _encabezado(filas: list[list], ruta: Path) -> tuple[int, list[tuple[int, int, Optional[str]]]]:
    for i, fila in enumerate(filas[:15]):
        inicio = next((j for j, c in enumerate(fila) if j >= 1 and _parece_anio(c)), None)
        if inicio is None:
            continue
        años: list[tuple[int, int, Optional[str]]] = []
        for j in range(inicio, len(fila)):
            celda = fila[j]
            if _vacia(celda):
                break
            anio, nota = _anio_celda(celda, ruta, i + 1, j + 1)
            años.append((j, anio, nota))
        anios = [a for _, a, _ in años]
        vistos: set[int] = set()
        for anio in anios:
            if anio in vistos:
                raise AnepEgresosInvalido(f"{ruta.name} fila {i + 1}: el encabezado repite el año {anio}")
            vistos.add(anio)
        for anterior, siguiente in zip(anios, anios[1:]):
            if siguiente != anterior + 1:
                raise AnepEgresosInvalido(
                    f"{ruta.name} fila {i + 1}: los años del encabezado no son correlativos ({anterior} y {siguiente})"
                )
        for j in range(años[-1][0] + 1, len(fila)):
            if not _vacia(fila[j]):
                raise AnepEgresosInvalido(
                    f"{ruta.name} fila {i + 1}: el encabezado trae {fila[j]!r} después de los años"
                )
        return i, años
    raise AnepEgresosInvalido(f"{ruta.name}: no se encuentra el encabezado con los años")


def _es_pie(fila: list) -> bool:
    return any(isinstance(c, str) and _PIE.match(c.strip()) for c in fila)


def _leer_nivel(nivel: str, ruta: Path) -> list[dict]:
    ruta = Path(ruta)
    if not ruta.is_file():
        raise AnepEgresosInvalido(f"{ruta}: el archivo no está en el disco")
    try:
        filas = hojas.leer(ruta, hoja=HOJAS[nivel])
    except hojas.HojasInvalido as e:
        raise AnepEgresosInvalido(str(e)) from None
    cabecera, años = _encabezado(filas, ruta)
    por_clave: dict[str, list[int]] = {}
    orden: list[tuple[str, bool, list[int]]] = []
    for indice in range(cabecera + 1, len(filas)):
        fila = filas[indice]
        n = indice + 1
        if all(_vacia(c) for c in fila):
            continue
        if _es_pie(fila):
            break
        etiqueta = fila[0] if fila else None
        if not isinstance(etiqueta, str) or not etiqueta.strip():
            raise AnepEgresosInvalido(f"{ruta.name} fila {n}: falta el nombre del departamento o agregado")
        for j in range(años[-1][0] + 1, len(fila)):
            if not _vacia(fila[j]):
                raise AnepEgresosInvalido(f"{ruta.name} fila {n}: valor inesperado en la columna {j + 1} ({fila[j]!r})")
        clave, es_total = _clasificar(etiqueta, ruta, n)
        if clave in por_clave:
            raise AnepEgresosInvalido(f"{ruta.name} fila {n}: {clave!r} aparece dos veces")
        valores = []
        for col, anio, _nota in años:
            celda = fila[col] if col < len(fila) else None
            valores.append(_egresados(celda, f"{ruta.name} fila {n} columna {col + 1} ({anio})"))
        por_clave[clave] = valores
        orden.append((clave, es_total, valores))
    if not orden:
        raise AnepEgresosInvalido(f"{ruta.name}: no hay filas de datos después del encabezado")
    faltan = [d for d in DEPARTAMENTOS if d not in por_clave]
    if faltan:
        raise AnepEgresosInvalido(f"{ruta.name}: faltan departamentos {faltan}; se esperaban los 19")
    if "Interior" not in por_clave:
        raise AnepEgresosInvalido(f"{ruta.name}: falta la fila del agregado Interior")
    if "Total" not in por_clave:
        raise AnepEgresosInvalido(f"{ruta.name}: falta la fila del agregado Total")
    for i, (_col, anio, _nota) in enumerate(años):
        total = por_clave["Total"][i]
        montevideo = por_clave["Montevideo"][i]
        interior = por_clave["Interior"][i]
        if total != montevideo + interior:
            raise AnepEgresosInvalido(
                f"{ruta.name} ({nivel}, {anio}): el Total {total} no coincide con "
                f"Montevideo {montevideo} + Interior {interior}"
            )
        suma = sum(por_clave[d][i] for d in INTERIOR)
        if interior != suma:
            raise AnepEgresosInvalido(
                f"{ruta.name} ({nivel}, {anio}): el Interior {interior} no coincide con "
                f"la suma de los 18 departamentos ({suma})"
            )
    salida: list[dict] = []
    for i, (_col, anio, nota) in enumerate(años):
        for clave, es_total, valores in orden:
            salida.append(
                {
                    "nivel": nivel,
                    "anio": anio,
                    "departamento": clave,
                    "es_total": es_total,
                    "egresados": valores[i],
                    "nota_anio": nota,
                }
            )
    return salida


def _resolver_rutas(rutas: Path | Mapping[str, Path], nivel: Optional[str]) -> dict[str, Path]:
    if nivel is not None and nivel not in NIVELES:
        raise AnepEgresosInvalido(f"nivel desconocido {nivel!r}; hay {list(NIVELES)}")
    if isinstance(rutas, Mapping):
        for clave in rutas:
            if clave not in NIVELES:
                raise AnepEgresosInvalido(f"nivel desconocido {clave!r}; hay {list(NIVELES)}")
        necesarios = (nivel,) if nivel is not None else NIVELES
        faltan = [n for n in necesarios if n not in rutas]
        if faltan:
            raise AnepEgresosInvalido(f"faltan niveles en las rutas: {faltan}")
        resultado = {n: Path(rutas[n]) for n in necesarios}
    else:
        ruta = Path(rutas)
        if ruta.is_file():
            inferido = nivel if nivel is not None else _nivel_de_ruta(ruta, None)
            resultado = {inferido: ruta}
        elif ruta.is_dir():
            necesarios = (nivel,) if nivel is not None else NIVELES
            resultado = {}
            for n in necesarios:
                candidatos = (ruta / ARCHIVOS[n], ruta / ORIGINALES[n])
                elegida = next((c for c in candidatos if c.is_file()), None)
                if elegida is None:
                    raise AnepEgresosInvalido(f"{ruta}: falta el archivo de {n} ({ARCHIVOS[n]})")
                resultado[n] = elegida
        else:
            raise AnepEgresosInvalido(f"{ruta}: el archivo o la carpeta no está en el disco")
    for n, ruta in resultado.items():
        if not ruta.is_file():
            raise AnepEgresosInvalido(f"{ruta}: el archivo de {n} no está en el disco")
    return resultado


def _validar_anio(valor: Any, nombre: str) -> None:
    if valor is not None and (isinstance(valor, bool) or not isinstance(valor, int)):
        raise AnepEgresosInvalido(f"{nombre} {valor!r} no es un año entero")


def _departamento_filtro(valor: str) -> str:
    if not isinstance(valor, str) or not valor.strip():
        raise AnepEgresosInvalido(f"departamento desconocido {valor!r}; hay {list(DEPARTAMENTOS)}")
    clave = " ".join(valor.split()).casefold()
    if clave in _DEPTO_POR_CASEFOLD:
        return _DEPTO_POR_CASEFOLD[clave]
    if clave == "total":
        return "Total"
    if clave == "interior":
        return "Interior"
    raise AnepEgresosInvalido(
        f"departamento desconocido {valor!r}; hay {list(DEPARTAMENTOS)} y los agregados Total/Interior"
    )


def leer(
    rutas: Path | Mapping[str, Path],
    *,
    nivel: Optional[str] = None,
    departamento: Optional[str] = None,
    anio: Optional[int] = None,
    desde: Optional[int] = None,
    hasta: Optional[int] = None,
    incluir_totales: bool = False,
) -> dict:
    """Lee los tres XLSX (o el pedido) y devuelve `{"filas": [...], "procedencia": {...}}`.

    `rutas` puede ser la carpeta que deja `descargar()`, un dict `{nivel: ruta}` o un archivo solo.
    Filtra por `nivel`, `departamento`, `anio` o rango inclusivo `desde`/`hasta`. Por defecto
    `incluir_totales=False` deja afuera los agregados `Total` e `Interior`.
    """
    _validar_anio(anio, "anio")
    _validar_anio(desde, "desde")
    _validar_anio(hasta, "hasta")
    if anio is not None and (desde is not None or hasta is not None):
        raise AnepEgresosInvalido("no se combina anio con desde/hasta")
    if desde is not None and hasta is not None and desde > hasta:
        raise AnepEgresosInvalido(f"rango al revés: desde {desde} es posterior a hasta {hasta}")
    if not isinstance(incluir_totales, bool):
        raise AnepEgresosInvalido(f"incluir_totales tiene que ser bool, llegó {incluir_totales!r}")
    filtro_departamento = _departamento_filtro(departamento) if departamento is not None else None
    if filtro_departamento in AGREGADOS and not incluir_totales:
        raise AnepEgresosInvalido(f"{filtro_departamento!r} es un agregado: use incluir_totales=True para verlo")
    resueltas = _resolver_rutas(rutas, nivel)
    filas: list[dict] = []
    procedencia_por_nivel: dict[str, procedencia.Sello] = {}
    for nombre_nivel, ruta in resueltas.items():
        filas_nivel = _leer_nivel(nombre_nivel, ruta)
        procedencia_por_nivel[nombre_nivel] = sello(ruta, nivel=nombre_nivel, filas=len(filas_nivel))
        filas.extend(filas_nivel)
    if not incluir_totales:
        filas = [f for f in filas if not f["es_total"]]
    if filtro_departamento is not None:
        filas = [f for f in filas if f["departamento"] == filtro_departamento]
    if anio is not None:
        filas = [f for f in filas if f["anio"] == anio]
    if desde is not None:
        filas = [f for f in filas if f["anio"] >= desde]
    if hasta is not None:
        filas = [f for f in filas if f["anio"] <= hasta]
    if not filas:
        raise AnepEgresosInvalido(
            f"sin filas para los filtros pedidos: nivel={nivel!r}, departamento={filtro_departamento!r}, "
            f"anio={anio!r}, desde={desde!r}, hasta={hasta!r}"
        )
    return {"filas": filas, "procedencia": procedencia_por_nivel}


def resumen(leido: Any) -> dict:
    """Filas, rango de años, departamentos y extremos de egresados por nivel."""
    filas = leido["filas"] if isinstance(leido, dict) and "filas" in leido else list(leido)
    if not filas:
        raise AnepEgresosInvalido("resumen() necesita al menos una fila: la tabla vino vacía")
    por_nivel: dict[str, dict] = {}
    for fila in filas:
        info = por_nivel.setdefault(
            fila["nivel"],
            {"filas": 0, "anios": set(), "departamentos": set(), "min": None, "max": None},
        )
        info["filas"] += 1
        info["anios"].add(fila["anio"])
        info["departamentos"].add(fila["departamento"])
        valor = fila["egresados"]
        info["min"] = valor if info["min"] is None else min(info["min"], valor)
        info["max"] = valor if info["max"] is None else max(info["max"], valor)
    orden = sorted(
        por_nivel,
        key=lambda n: NIVELES.index(n) if n in NIVELES else len(NIVELES),
    )
    salida: dict[str, Any] = {
        "filas": len(filas),
        "niveles": {
            n: {
                "filas": por_nivel[n]["filas"],
                "desde": min(por_nivel[n]["anios"]),
                "hasta": max(por_nivel[n]["anios"]),
                "departamentos": len(por_nivel[n]["departamentos"]),
                "min_egresados": por_nivel[n]["min"],
                "max_egresados": por_nivel[n]["max"],
            }
            for n in orden
        },
    }
    if isinstance(leido, dict) and "procedencia" in leido:
        salida["procedencia"] = leido["procedencia"]
    return salida


def descargar(destino: Path) -> dict[str, Path]:
    """Baja los tres XLSX de ANEP a la carpeta `destino`. **Sale a la red.**"""
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    return {nivel: red.bajar(URLS[nivel], destino / ARCHIVOS[nivel]) for nivel in NIVELES}


def sello(ruta: Path, *, nivel: Optional[str] = None, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256, bytes y filas."""
    elegido = _nivel_de_ruta(ruta, nivel)
    return procedencia.sello(FUENTE, ruta=Path(ruta), url=URLS[elegido], filas=filas)


REGISTRO: registro.Fuente = {
    "lector": "anep_egresos",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-24",
    "trampa": (
        "Primaria trae decimales de Excel, los años 2020 y 2021 vienen como «2020 (b)» y «2021 (b)», "
        "MONTEVIDEO está en mayúsculas y los totales se mezclan con los 19 departamentos."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """El adaptador del informe semanal (`uydatos.verificar`): baja los tres XLSX y devuelve su forma."""
    rutas = descargar(d)
    datos = leer(rutas, incluir_totales=True)
    return {"ruta": d, **registro.forma(datos["filas"])}


def _agregar_filtros(p: argparse.ArgumentParser) -> None:
    p.add_argument("--nivel", default=None, help=f"uno de {list(NIVELES)}")
    p.add_argument("--departamento", default=None, help="departamento normalizado o Total/Interior")
    p.add_argument("--anio", type=int, default=None, help="un año (no se combina con --desde/--hasta)")
    p.add_argument("--desde", type=int, default=None, help="primer año del rango, incluido")
    p.add_argument("--hasta", type=int, default=None, help="último año del rango, incluido")
    p.add_argument("--totales", action="store_true", help="incluye los agregados Total e Interior")


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.anep_egresos", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja los tres XLSX de ANEP (sale a la red)")
    b.add_argument("destino", type=Path)
    for nombre, ayuda in (
        ("ver", "imprime las filas largas que cumplen los filtros"),
        ("resumen", "muestra filas, años, departamentos y extremos por nivel"),
    ):
        p = sub.add_parser(nombre, help=ayuda)
        p.add_argument("rutas", type=Path, help="carpeta con los tres XLSX o un archivo")
        _agregar_filtros(p)
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        for nivel, ruta in descargar(args.destino).items():
            print(f"{nivel}: {ruta}")
        return 0
    try:
        datos = leer(
            args.rutas,
            nivel=args.nivel,
            departamento=args.departamento,
            anio=args.anio,
            desde=args.desde,
            hasta=args.hasta,
            incluir_totales=args.totales,
        )
        if args.orden == "ver":
            for fila in datos["filas"]:
                print(
                    f"{fila['nivel']};{fila['anio']};{fila['departamento']};"
                    f"{fila['es_total']};{fila['egresados']};{fila['nota_anio'] or ''}"
                )
            for s in datos["procedencia"].values():
                print(procedencia.como_linea(s))
        else:
            r = resumen(datos)
            print(f"# ANEP egresados: {r['filas']} filas")
            for nivel, info in r["niveles"].items():
                print(
                    f"{nivel}: {info['filas']} filas, {info['desde']}-{info['hasta']}, "
                    f"{info['departamentos']} departamentos, "
                    f"egresados {info['min_egresados']}..{info['max_egresados']}"
                )
            for s in datos["procedencia"].values():
                print(procedencia.como_linea(s))
    except (AnepEgresosInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))
