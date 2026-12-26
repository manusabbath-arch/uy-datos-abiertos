"""Consumo de agua y conexiones de agua y saneamiento de OSE por departamento y tarifa.

Tres datasets del CKAN propio de OSE (`https://datos.ose.com.uy/api/3/action/`), cosechados por el
catálogo nacional pero publicados en el CKAN de OSE:

- `facturacion-y-consumo`, recurso «Consumos en m3 por departamento»
  (`consumos_m3_departamento.csv`): agua potable facturada en metros cúbicos por mes,
  departamento y tarifa, de 2017-01 a 2026-11.
- `conexiones-de-agua` (`conexiones_uh_agua.csv`): conexiones activas y unidades habitacionales de
  agua por mes, departamento y tarifa, de 2019-01 a 2026-11.
- `conexiones-de-saneamiento` (`conexiones_uh_saneamiento.csv`): lo mismo para saneamiento, de
  2019-01 a 2026-11.

Cada dataset trae además su CSV de metadatos. El del consumo está en ISO-8859-1 (no UTF-8) y el de
conexiones en UTF-8; hay que leerlos para la unidad y el significado de cada conteo: `CONSUMO` son
metros cúbicos (M3), `CANT_CONEX_ACTIVAS` son conexiones activas y `CANT_UNID_HABITACIONALES` son
las unidades habitacionales vinculadas a esas conexiones. No son lo mismo y el lector no las suma.

Medido el 2026-12-17 (hora de Montevideo)
-----------------------------------------
- `consumos_m3_departamento.csv`: 9.045 líneas (9.044 filas), 372.773 bytes, sha256
  `c8b82037e12e4bbb66ed6de90ac420ece912b4527ecf1568f6ee211f418b0448`. 119 meses, 19 departamentos,
  4 tarifas (Comercial, Industrial, Oficial, Residencial).
- `conexiones_uh_agua.csv`: 7.462 líneas (7.461 filas), 411.663 bytes, sha256
  `94b7faf0c87ced1cd2f5773827b85a5f598920d096e539890e55741fdbaca997`. 95 meses, 19 departamentos,
  5 tarifas (incluye «Otros»).
- `conexiones_uh_saneamiento.csv`: 6.927 líneas (6.926 filas), 379.604 bytes, sha256
  `4b0c21ba41d74625eb0d1887bf0388c180eaf0cff280ada09ee19d8ddaa5f168`. 95 meses, 18 departamentos
  (no publica Montevideo), 5 tarifas (incluye «Otros»).
- Los tres archivos son CSV UTF-8, delimitador `;`, encabezados entrecomillados y fechas
  `YYYY/MM/DD`. El último mes publicado en los tres es 2026-11.

Las trampas, y por qué el lector las corta
------------------------------------------
1. **El consumo tiene valores negativos y ceros.** En 9.044 filas hay 7 negativos (por ejemplo
   Canelones Oficial 2017-10: -118.033 m3) y 2 ceros (Artigas y Río Negro Industrial 2021-02). El
   lector los conserva tal cual y `resumen()` los cuenta y declara los extremos; convertirlos a cero
   o rechazar el archivo entero escondería la serie real.
2. **Las conexiones tienen una quinta tarifa, «Otros».** No está en las cuatro que enumera el issue:
   aparece en 241 filas de agua (15 departamentos) y 86 de saneamiento (11 departamentos, desde
   2025-01). Rechazarla rompería la lectura; aceptarla sin declararla mezclaría una tarifa más con
   las cuatro principales. Se acepta en el dominio medido y se documenta.
3. **Saneamiento no publica Montevideo.** El archivo tiene 18 departamentos, no 19. La ausencia de
   Montevideo no se rellena con ceros.
4. **Las combinaciones mes × departamento × tarifa son incompletas.** Agua trae 77 a 81 filas por
   mes y saneamiento 72 a 83, no las 76 (consumo) ni 95 de un producto cartesiano completo. Una
   combinación que falta es ausencia de dato, nunca cero.
5. **`FECHA_FOTO` no es el mes de referencia.** Es el día en que se extrajo la información: 2019-02-02
   para enero de 2019 y 2026-12-01 para noviembre de 2026. Se devuelve como `fecha_foto`, separada de
   `mes`.
6. **El dataset de consumo trae ~86 zips mensuales «Facturación y consumo – <mes> <año>» y un
   metadato de facturación a nivel factura.** El recurso se elige por el nombre exacto del archivo,
   así que no entran; tampoco el `metadatos_facturacion_y_consumo.csv` ajeno a este recurso.
7. **El metadato de consumo está en ISO-8859-1.** Leerlo como UTF-8 falla en «día» y «emisión»; los
   de conexiones sí están en UTF-8. La codificación se declara por archivo.

Uso:
    python -m uydatos.ose_consumo bajar datos/ose_consumo
    python -m uydatos.ose_consumo recursos
    python -m uydatos.ose_consumo resumen datos/ose_consumo/consumos_m3_departamento.csv
    python -m uydatos.ose_consumo filas datos/ose_consumo/conexiones_uh_agua.csv --departamento SALTO \
--tarifa Residencial
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Optional, Sequence

from uydatos import catalogo, errores, procedencia, red, registro
from uydatos.errores import DatosInvalidos

ACCIONES = "https://datos.ose.com.uy/api/3/action/"

DATASETS = {
    "consumo": "facturacion-y-consumo",
    "agua": "conexiones-de-agua",
    "saneamiento": "conexiones-de-saneamiento",
}
ARCHIVOS = {
    "consumo": "consumos_m3_departamento.csv",
    "agua": "conexiones_uh_agua.csv",
    "saneamiento": "conexiones_uh_saneamiento.csv",
}
METADATOS = {
    "consumo": "metadatos_consumos_m3_departamento.csv",
    "agua": "metadatos_conexiones_agua.csv",
    "saneamiento": "metadatos_conexiones_saneamiento.csv",
}
CLAVES = (
    "consumo",
    "agua",
    "saneamiento",
    "consumo_metadatos",
    "agua_metadatos",
    "saneamiento_metadatos",
)

COLUMNAS_CONSUMO = ["FECHA_MES", "DEPARTAMENTO", "TARIFA", "CONSUMO"]
COLUMNAS_CONEXIONES = [
    "FECHA_MES",
    "DEPARTAMENTO",
    "TARIFA",
    "CANT_CONEX_ACTIVAS",
    "CANT_UNID_HABITACIONALES",
    "FECHA_FOTO",
]
COLUMNAS_METADATOS_CONSUMO = ["nombre_de_atributo", "descripcion", "tipo_de_dato", "recurso_relacionado"]
COLUMNAS_METADATOS_CONEXIONES = [
    "nombre_de_atributo",
    "descripcion",
    "tipo_de_dato",
    "informacion_adicional",
    "recurso_relacionado",
]

SALIDA_CONSUMO = ["mes", "departamento", "tarifa", "consumo_m3"]
SALIDA_CONEXIONES = [
    "mes",
    "departamento",
    "tarifa",
    "conexiones_activas",
    "unidades_habitacionales",
    "fecha_foto",
]

CODIFICACION_DATOS = "utf-8"
CODIFICACION_METADATOS = {
    "consumo": "latin-1",
    "agua": "utf-8",
    "saneamiento": "utf-8",
}
DELIMITADOR = ";"

DEPARTAMENTOS = frozenset(
    {
        "ARTIGAS",
        "CANELONES",
        "CERRO LARGO",
        "COLONIA",
        "DURAZNO",
        "FLORES",
        "FLORIDA",
        "LAVALLEJA",
        "MALDONADO",
        "MONTEVIDEO",
        "PAYSANDU",
        "RIO NEGRO",
        "RIVERA",
        "ROCHA",
        "SALTO",
        "SAN JOSE",
        "SORIANO",
        "TACUAREMBO",
        "TREINTA Y TRES",
    }
)
TARIFAS_CONSUMO = frozenset({"Comercial", "Industrial", "Oficial", "Residencial"})
TARIFAS_CONEXIONES = TARIFAS_CONSUMO | {"Otros"}

UNIDAD_CONSUMO = "m3"
MEDIDAS = {
    "consumo_m3": "Consumo de agua potable expresado en metros cúbicos (M3), según la fecha de emisión de la factura.",
    "conexiones_activas": "Total de conexiones activas para el mes, departamento y tarifa informados.",
    "unidades_habitacionales": (
        "Total de unidades habitacionales vinculadas a las conexiones para el mes, departamento y tarifa informados."
    ),
    "fecha_foto": "Fecha en la que se extrajo la información; corresponde al día en que se extrajo el dato.",
}

_FECHA = re.compile(r"^([0-9]{4})/([0-9]{2})/([0-9]{2})$")
_MES_TEXTO = re.compile(r"^([0-9]{4})[-/]([0-9]{2})(?:[-/]([0-9]{2}))?$")
_ENTERO = re.compile(r"^-?[0-9]+$")


class OseConsumoInvalido(DatosInvalidos):
    """El archivo, el recurso o el metadato no cumple el contrato medido de OSE."""


def _nombre_archivo(recurso: dict) -> str:
    return (recurso.get("url") or "").split("?", 1)[0].rsplit("/", 1)[-1]


def _datos_recurso(recurso: dict, archivo: str) -> dict:
    return {
        "recurso": recurso.get("id") or "",
        "nombre": recurso.get("name") or "",
        "archivo": archivo,
        "url": recurso.get("url") or "",
        "bytes": recurso.get("size"),
        "hash": recurso.get("hash") or "",
        "modificado": recurso.get("last_modified") or recurso.get("metadata_modified") or "",
    }


def _elegir_recurso(recursos: Sequence[dict], archivo: str, slug: str) -> dict:
    encontrados = [r for r in recursos if _nombre_archivo(r) == archivo]
    if len(encontrados) != 1:
        nombres = sorted(_nombre_archivo(r) for r in recursos)
        raise OseConsumoInvalido(
            f"{slug}: {len(encontrados)} recursos con el archivo {archivo}, se esperaba 1; "
            f"los {len(nombres)} archivos del dataset son {nombres}"
        )
    return _datos_recurso(encontrados[0], archivo)


def recursos_vigentes() -> dict[str, dict]:
    """Los tres CSV de datos y sus tres metadatos, con lo que CKAN declara de cada uno. **Sale a la red.**

    Resuelve cada archivo por su nombre exacto en el `package_show` del CKAN de OSE. El dataset de
    consumo trae además ~86 zips mensuales y un metadato de facturación; el nombre exacto los deja
    afuera. Devuelve un dict con las claves `consumo`, `agua`, `saneamiento` y sus `*_metadatos`.
    `bytes`, `hash` y `modificado` son lo que declara CKAN; la huella que vale es el sha256 del
    archivo bajado (`procedencia.sello`).
    """
    vigentes: dict[str, dict] = {}
    for clave, slug in DATASETS.items():
        paquete = catalogo.accion("package_show", base=ACCIONES, id=slug)
        recursos = paquete.get("resources") or []
        vigentes[clave] = {
            "dataset": slug,
            **_elegir_recurso(recursos, ARCHIVOS[clave], slug),
        }
        vigentes[f"{clave}_metadatos"] = {
            "dataset": slug,
            **_elegir_recurso(recursos, METADATOS[clave], slug),
        }
    return vigentes


def descargar(destino: Path) -> dict[str, Path]:
    """Baja los tres CSV y sus tres metadatos a `destino`, con el nombre de archivo de la fuente. **Sale a la red.**

    Devuelve un dict con las seis rutas, por las mismas claves que `recursos_vigentes()`. Los
    archivos son chicos (menos de 0,5 MB cada uno de datos).
    """
    destino = Path(destino)
    vigentes = recursos_vigentes()
    return {clave: red.bajar(vigentes[clave]["url"], destino / vigentes[clave]["archivo"]) for clave in CLAVES}


def _fecha(texto: str, campo: str, ruta: Path, n: int) -> date:
    m = _FECHA.match(texto)
    if not m:
        raise OseConsumoInvalido(f"{ruta.name} fila {n}: {campo} {texto!r} no tiene el formato YYYY/MM/DD")
    anio, mes, dia = (int(g) for g in m.groups())
    try:
        d = date(anio, mes, dia)
    except ValueError:
        raise OseConsumoInvalido(f"{ruta.name} fila {n}: {campo} {texto!r} no es una fecha válida") from None
    if not 2000 <= d.year <= 2100:
        raise OseConsumoInvalido(f"{ruta.name} fila {n}: {campo} {texto!r} tiene un año fuera de 2000-2100")
    return d


def _mes(texto: str, ruta: Path, n: int) -> date:
    d = _fecha(texto, "FECHA_MES", ruta, n)
    if d.day != 1:
        raise OseConsumoInvalido(f"{ruta.name} fila {n}: FECHA_MES {texto!r} no es el primer día del mes")
    return d


def _entero(crudo: str, campo: str, ruta: Path, n: int) -> int:
    if not _ENTERO.match(crudo):
        raise OseConsumoInvalido(f"{ruta.name} fila {n}: {campo} {crudo!r} no es un entero")
    return int(crudo)


def _departamento(crudo: str, ruta: Path, n: int) -> str:
    if crudo not in DEPARTAMENTOS:
        raise OseConsumoInvalido(
            f"{ruta.name} fila {n}: departamento desconocido {crudo!r}; los medidos son {sorted(DEPARTAMENTOS)}"
        )
    return crudo


def _tarifa(crudo: str, dominio: frozenset[str], ruta: Path, n: int) -> str:
    if crudo not in dominio:
        raise OseConsumoInvalido(
            f"{ruta.name} fila {n}: tarifa desconocida {crudo!r}; las medidas para este archivo son {sorted(dominio)}"
        )
    return crudo


def _fila_consumo(cruda: dict[str, str], ruta: Path, n: int) -> dict:
    return {
        "mes": _mes(cruda["FECHA_MES"], ruta, n),
        "departamento": _departamento(cruda["DEPARTAMENTO"], ruta, n),
        "tarifa": _tarifa(cruda["TARIFA"], TARIFAS_CONSUMO, ruta, n),
        "consumo_m3": _entero(cruda["CONSUMO"], "CONSUMO", ruta, n),
    }


def _fila_conexiones(cruda: dict[str, str], ruta: Path, n: int) -> dict:
    conexiones = _entero(cruda["CANT_CONEX_ACTIVAS"], "CANT_CONEX_ACTIVAS", ruta, n)
    unidades = _entero(cruda["CANT_UNID_HABITACIONALES"], "CANT_UNID_HABITACIONALES", ruta, n)
    if conexiones < 0:
        raise OseConsumoInvalido(f"{ruta.name} fila {n}: CANT_CONEX_ACTIVAS negativa ({conexiones})")
    if unidades < 0:
        raise OseConsumoInvalido(f"{ruta.name} fila {n}: CANT_UNID_HABITACIONALES negativa ({unidades})")
    return {
        "mes": _mes(cruda["FECHA_MES"], ruta, n),
        "departamento": _departamento(cruda["DEPARTAMENTO"], ruta, n),
        "tarifa": _tarifa(cruda["TARIFA"], TARIFAS_CONEXIONES, ruta, n),
        "conexiones_activas": conexiones,
        "unidades_habitacionales": unidades,
        "fecha_foto": _fecha(cruda["FECHA_FOTO"], "FECHA_FOTO", ruta, n),
    }


def _encabezado(ruta: Path) -> list[str]:
    ruta = Path(ruta)
    if not ruta.is_file():
        raise OseConsumoInvalido(f"{ruta}: el archivo no está en el disco")
    try:
        with ruta.open(encoding=CODIFICACION_DATOS, newline="") as f:
            lector = csv.reader(f, delimiter=DELIMITADOR)
            try:
                return [c.replace("\ufeff", "").strip() for c in next(lector)]
            except StopIteration:
                raise OseConsumoInvalido(f"{ruta}: archivo vacío") from None
    except UnicodeDecodeError as e:
        raise OseConsumoInvalido(f"{ruta.name}: no es UTF-8 ({e})") from None


def _como_mes(valor: Optional[date | str], nombre: str) -> Optional[date]:
    if valor is None:
        return None
    if isinstance(valor, date):
        return date(valor.year, valor.month, 1)
    if isinstance(valor, str):
        m = _MES_TEXTO.match(valor.strip())
        if not m:
            raise OseConsumoInvalido(f"{nombre} {valor!r}: se esperaba un mes AAAA-MM, AAAA-MM-DD o AAAA/MM/DD")
        anio, mes, dia = int(m.group(1)), int(m.group(2)), int(m.group(3) or 1)
        try:
            d = date(anio, mes, dia)
        except ValueError:
            raise OseConsumoInvalido(f"{nombre} {valor!r} no es una fecha válida") from None
        return date(d.year, d.month, 1)
    raise OseConsumoInvalido(f"{nombre} {valor!r}: se esperaba un mes como texto o una fecha")


def _filtro_departamento(valor: Optional[str]) -> Optional[str]:
    if valor is None:
        return None
    if not isinstance(valor, str):
        raise OseConsumoInvalido(f"departamento {valor!r}: se esperaba un nombre")
    nombre = valor.strip().upper()
    if nombre not in DEPARTAMENTOS:
        raise OseConsumoInvalido(f"departamento {valor!r} desconocido; los medidos son {sorted(DEPARTAMENTOS)}")
    return nombre


def _filtro_tarifa(valor: Optional[str], dominio: frozenset[str]) -> Optional[str]:
    if valor is None:
        return None
    if not isinstance(valor, str):
        raise OseConsumoInvalido(f"tarifa {valor!r}: se esperaba un nombre")
    por_minuscula = {t.lower(): t for t in dominio}
    nombre = por_minuscula.get(valor.strip().lower())
    if nombre is None:
        raise OseConsumoInvalido(f"tarifa {valor!r} desconocida; las de este archivo son {sorted(dominio)}")
    return nombre


def _leer(
    ruta: Path,
    columnas: list[str],
    tipo: str,
    *,
    departamento: Optional[str] = None,
    tarifa: Optional[str] = None,
    desde: Optional[date | str] = None,
    hasta: Optional[date | str] = None,
) -> list[dict]:
    ruta = Path(ruta)
    if not ruta.is_file():
        raise OseConsumoInvalido(f"{ruta}: el archivo no está en el disco")
    dominio_tarifas = TARIFAS_CONSUMO if tipo == "consumo" else TARIFAS_CONEXIONES
    filtro_depto = _filtro_departamento(departamento)
    filtro_tarifa = _filtro_tarifa(tarifa, dominio_tarifas)
    limite_desde = _como_mes(desde, "desde")
    limite_hasta = _como_mes(hasta, "hasta")
    if limite_desde and limite_hasta and limite_desde > limite_hasta:
        raise OseConsumoInvalido(
            f"rango al revés: desde {limite_desde:%Y-%m} es posterior a hasta {limite_hasta:%Y-%m}"
        )

    filas: list[dict] = []
    vistas: set[tuple[date, str, str]] = set()
    parsear = _fila_consumo if tipo == "consumo" else _fila_conexiones
    try:
        with ruta.open(encoding=CODIFICACION_DATOS, newline="") as f:
            lector = csv.reader(f, delimiter=DELIMITADOR)
            try:
                encabezado = [c.replace("\ufeff", "").strip() for c in next(lector)]
            except StopIteration:
                raise OseConsumoInvalido(f"{ruta}: archivo vacío") from None
            if encabezado != columnas:
                raise OseConsumoInvalido(f"{ruta}: columnas inesperadas {encabezado}, se esperaban {columnas}")
            for n, campos in enumerate(lector, start=2):
                if not any(c.strip() for c in campos):
                    continue
                if len(campos) != len(columnas):
                    raise OseConsumoInvalido(f"{ruta} fila {n}: {len(campos)} columnas, se esperaban {len(columnas)}")
                cruda = dict(zip(columnas, (c.strip() for c in campos)))
                fila = parsear(cruda, ruta, n)
                clave = (fila["mes"], fila["departamento"], fila["tarifa"])
                if clave in vistas:
                    raise OseConsumoInvalido(
                        f"{ruta.name} fila {n}: {fila['departamento']} {fila['tarifa']} "
                        f"{fila['mes']:%Y-%m} aparece dos veces"
                    )
                vistas.add(clave)
                if filtro_depto is not None and fila["departamento"] != filtro_depto:
                    continue
                if filtro_tarifa is not None and fila["tarifa"] != filtro_tarifa:
                    continue
                if limite_desde is not None and fila["mes"] < limite_desde:
                    continue
                if limite_hasta is not None and fila["mes"] > limite_hasta:
                    continue
                filas.append(fila)
    except UnicodeDecodeError as e:
        raise OseConsumoInvalido(f"{ruta.name}: no es UTF-8 ({e})") from None
    if not filas:
        detalle = []
        if filtro_depto is not None:
            detalle.append(f"departamento {filtro_depto}")
        if filtro_tarifa is not None:
            detalle.append(f"tarifa {filtro_tarifa}")
        if limite_desde is not None or limite_hasta is not None:
            detalle.append(
                f"meses {limite_desde.isoformat() if limite_desde else '...'} a "
                f"{limite_hasta.isoformat() if limite_hasta else '...'}"
            )
        extra = f" para {' / '.join(detalle)}" if detalle else ""
        raise OseConsumoInvalido(f"{ruta.name}: ninguna fila de datos{extra}")
    return filas


@errores.lectura(OseConsumoInvalido)
def leer_consumo(
    ruta: Path,
    *,
    departamento: Optional[str] = None,
    tarifa: Optional[str] = None,
    desde: Optional[date | str] = None,
    hasta: Optional[date | str] = None,
) -> list[dict]:
    """El consumo facturado en m3, con las columnas `mes, departamento, tarifa, consumo_m3`.

    `mes` es el primer día del mes (date), tal como lo declara el metadato. Filtra por
    departamento, tarifa y rango de meses inclusivo (`desde`/`hasta`: `AAAA-MM`, `AAAA-MM-DD` o
    `AAAA/MM/DD`; también acepta `date`). Conserva los valores negativos medidos y los declara en
    `resumen()`; no los corrige.
    """
    return _leer(
        ruta,
        COLUMNAS_CONSUMO,
        "consumo",
        departamento=departamento,
        tarifa=tarifa,
        desde=desde,
        hasta=hasta,
    )


@errores.lectura(OseConsumoInvalido)
def leer_conexiones(
    ruta: Path,
    *,
    departamento: Optional[str] = None,
    tarifa: Optional[str] = None,
    desde: Optional[date | str] = None,
    hasta: Optional[date | str] = None,
) -> list[dict]:
    """Las conexiones y unidades habitacionales, con `mes, departamento, tarifa, conexiones_activas,
    unidades_habitacionales, fecha_foto`.

    Los dos conteos van en columnas separadas y no se suman: son conexiones activas y unidades
    habitacionales vinculadas a esas conexiones. `fecha_foto` es el día de extracción, no el mes de
    referencia. Acepta las cinco tarifas medidas, incluida «Otros».
    """
    return _leer(
        ruta,
        COLUMNAS_CONEXIONES,
        "conexiones",
        departamento=departamento,
        tarifa=tarifa,
        desde=desde,
        hasta=hasta,
    )


@errores.lectura(OseConsumoInvalido)
def leer(
    ruta: Path,
    *,
    departamento: Optional[str] = None,
    tarifa: Optional[str] = None,
    desde: Optional[date | str] = None,
    hasta: Optional[date | str] = None,
) -> list[dict]:
    """Lee consumo o conexiones según las columnas exactas del archivo (mismo parser para los tres)."""
    encabezado = _encabezado(ruta)
    if encabezado == COLUMNAS_CONSUMO:
        return leer_consumo(ruta, departamento=departamento, tarifa=tarifa, desde=desde, hasta=hasta)
    if encabezado == COLUMNAS_CONEXIONES:
        return leer_conexiones(ruta, departamento=departamento, tarifa=tarifa, desde=desde, hasta=hasta)
    raise OseConsumoInvalido(
        f"{Path(ruta).name}: columnas inesperadas {encabezado}, se esperaban {COLUMNAS_CONSUMO} o {COLUMNAS_CONEXIONES}"
    )


def leer_metadatos(area: str, ruta: Path) -> dict[str, dict]:
    """Los atributos del CSV de metadatos oficial de `area` (`consumo`, `agua` o `saneamiento`).

    Devuelve `{atributo en minúscula: {nombre, descripcion, tipo_de_dato, informacion_adicional}}`.
    El metadato de consumo está en ISO-8859-1; los de conexiones, en UTF-8. Valida que declare la
    unidad (M3) y el significado de cada conteo: el lector no inventa esas definiciones.
    """
    if area not in DATASETS:
        raise OseConsumoInvalido(f"área desconocida {area!r}; hay {sorted(DATASETS)}")
    ruta = Path(ruta)
    if not ruta.is_file():
        raise OseConsumoInvalido(f"{ruta}: el archivo no está en el disco")
    columnas = COLUMNAS_METADATOS_CONSUMO if area == "consumo" else COLUMNAS_METADATOS_CONEXIONES
    try:
        with ruta.open(encoding=CODIFICACION_METADATOS[area], newline="") as f:
            lector = csv.reader(f, delimiter=DELIMITADOR)
            try:
                encabezado = [c.replace("\ufeff", "").strip() for c in next(lector)]
            except StopIteration:
                raise OseConsumoInvalido(f"{ruta}: archivo vacío") from None
            if encabezado != columnas:
                raise OseConsumoInvalido(f"{ruta}: columnas inesperadas {encabezado}, se esperaban {columnas}")
            atributos: dict[str, dict] = {}
            for n, campos in enumerate(lector, start=2):
                if not any(c.strip() for c in campos):
                    continue
                if len(campos) != len(columnas):
                    raise OseConsumoInvalido(f"{ruta} fila {n}: {len(campos)} columnas, se esperaban {len(columnas)}")
                cruda = dict(zip(columnas, (c.strip() for c in campos)))
                nombre = cruda["nombre_de_atributo"]
                if not nombre:
                    raise OseConsumoInvalido(f"{ruta.name} fila {n}: nombre_de_atributo vacío")
                clave = nombre.lower()
                if clave in atributos:
                    raise OseConsumoInvalido(f"{ruta.name} fila {n}: atributo {nombre!r} repetido")
                if not cruda["descripcion"]:
                    raise OseConsumoInvalido(f"{ruta.name} fila {n}: atributo {nombre!r} sin descripción")
                atributos[clave] = {
                    "nombre": nombre,
                    "descripcion": cruda["descripcion"],
                    "tipo_de_dato": cruda["tipo_de_dato"],
                    "informacion_adicional": cruda.get("informacion_adicional", ""),
                }
    except csv.Error as e:
        raise OseConsumoInvalido(f"{ruta.name}: CSV ilegible ({e})") from None
    except UnicodeDecodeError as e:
        raise OseConsumoInvalido(f"{ruta.name}: no se pudo leer como {CODIFICACION_METADATOS[area]} ({e})") from None

    requeridos = {
        "consumo": {"fecha_mes", "departamento", "tarifa", "consumo"},
        "agua": {"fecha_mes", "departamento", "tarifa", "cant_conex_activas", "cant_unid_habitacionales", "fecha_foto"},
        "saneamiento": {
            "fecha_mes",
            "departamento",
            "tarifa",
            "cant_conex_activas",
            "cant_unid_habitacionales",
            "fecha_foto",
        },
    }[area]
    faltan = sorted(requeridos - set(atributos))
    if faltan:
        raise OseConsumoInvalido(f"{ruta.name}: faltan atributos {faltan} en el metadato de {area}")
    if area == "consumo":
        descripcion = atributos["consumo"]["descripcion"].lower()
        if "metros cúbicos" not in descripcion or "m3" not in descripcion:
            raise OseConsumoInvalido(
                f"{ruta.name}: el metadato de CONSUMO no declara metros cúbicos (M3): "
                f"{atributos['consumo']['descripcion']!r}"
            )
    else:
        if "conexiones activas" not in atributos["cant_conex_activas"]["descripcion"].lower():
            raise OseConsumoInvalido(f"{ruta.name}: cant_conex_activas no se declara como conexiones activas")
        if "unidades habitacionales" not in atributos["cant_unid_habitacionales"]["descripcion"].lower():
            raise OseConsumoInvalido(
                f"{ruta.name}: cant_unid_habitacionales no se declara como unidades habitacionales"
            )
        if "extrajo" not in atributos["fecha_foto"]["descripcion"].lower():
            raise OseConsumoInvalido(f"{ruta.name}: fecha_foto no se declara como fecha de extracción")
    return atributos


def resumen(filas: list[dict]) -> dict:
    """Las cuentas y extremos que declaran las trampas sin corregir ni mezclar los datos.

    En consumo: unidad m3, extremos de `consumo_m3`, negativos y ceros. En conexiones: extremos
    separados de conexiones activas y unidades habitacionales, con la definición oficial de cada
    conteo, y la fecha de extracción. Nunca suma conexiones con unidades habitacionales.
    """
    if not filas:
        raise OseConsumoInvalido("resumen() necesita al menos una fila: el archivo vino vacío")
    claves = set(filas[0])
    if claves == set(SALIDA_CONSUMO):
        consumos = [f["consumo_m3"] for f in filas]
        return {
            "filas": len(filas),
            "meses": len({f["mes"] for f in filas}),
            "mes_min": min(f["mes"] for f in filas).isoformat(),
            "mes_max": max(f["mes"] for f in filas).isoformat(),
            "departamentos": len({f["departamento"] for f in filas}),
            "tarifas": dict(sorted(Counter(f["tarifa"] for f in filas).items())),
            "unidad": UNIDAD_CONSUMO,
            "medida": MEDIDAS["consumo_m3"],
            "extremos": {
                "consumo_m3": {
                    "min": min(consumos),
                    "max": max(consumos),
                    "n": len(consumos),
                    "unidad": UNIDAD_CONSUMO,
                }
            },
            "negativos": sum(1 for v in consumos if v < 0),
            "ceros": sum(1 for v in consumos if v == 0),
        }
    if claves == set(SALIDA_CONEXIONES):
        conexiones = [f["conexiones_activas"] for f in filas]
        unidades = [f["unidades_habitacionales"] for f in filas]
        return {
            "filas": len(filas),
            "meses": len({f["mes"] for f in filas}),
            "mes_min": min(f["mes"] for f in filas).isoformat(),
            "mes_max": max(f["mes"] for f in filas).isoformat(),
            "departamentos": len({f["departamento"] for f in filas}),
            "tarifas": dict(sorted(Counter(f["tarifa"] for f in filas).items())),
            "fecha_foto_min": min(f["fecha_foto"] for f in filas).isoformat(),
            "fecha_foto_max": max(f["fecha_foto"] for f in filas).isoformat(),
            "extremos": {
                "conexiones_activas": {
                    "min": min(conexiones),
                    "max": max(conexiones),
                    "n": len(conexiones),
                    "unidad": "conexiones activas",
                },
                "unidades_habitacionales": {
                    "min": min(unidades),
                    "max": max(unidades),
                    "n": len(unidades),
                    "unidad": "unidades habitacionales",
                },
            },
            "medidas": {
                "conexiones_activas": MEDIDAS["conexiones_activas"],
                "unidades_habitacionales": MEDIDAS["unidades_habitacionales"],
                "fecha_foto": MEDIDAS["fecha_foto"],
            },
            "filas_sin_unidades_habitacionales": sum(1 for v in unidades if v == 0),
        }
    raise OseConsumoInvalido(
        f"filas con columnas inesperadas {sorted(claves)}; se esperaban {SALIDA_CONSUMO} o {SALIDA_CONEXIONES}"
    )


def origen(clave: str) -> dict:
    """Quién publica el dataset de `clave` y bajo qué licencia, para `sello(..., origen=...)`. **Sale a la red.**

    Los metadatos son un recurso del mismo dataset que sus datos: `agua_metadatos` responde lo de `agua`.
    """
    if clave not in CLAVES:
        raise OseConsumoInvalido(f"clave desconocida {clave!r}; hay {list(CLAVES)}")
    return catalogo.origen(DATASETS[clave.removesuffix("_metadatos")], base=ACCIONES)


def sello(
    clave: str, ruta: Path, filas: Optional[int] = None, *, url: Optional[str] = None, origen: Optional[dict] = None
):
    """El sello de procedencia de una copia: fuente, URL, fecha, sha256, bytes y filas.

    `clave` es una de `consumo`, `agua`, `saneamiento` y sus `*_metadatos`. Si no se pasa `url`, se
    resuelve la vigente en el CKAN de OSE (**sale a la red**).
    """
    if clave not in CLAVES:
        raise OseConsumoInvalido(f"clave desconocida {clave!r}; hay {list(CLAVES)}")
    if url is None:
        url = recursos_vigentes()[clave]["url"]
    nombres = {
        "consumo": "consumo de agua potable en m3 por departamento y tarifa",
        "consumo_metadatos": "metadatos del consumo de agua potable en m3",
        "agua": "conexiones de agua y unidades habitacionales por departamento y tarifa",
        "agua_metadatos": "metadatos de las conexiones de agua",
        "saneamiento": "conexiones de saneamiento y unidades habitacionales por departamento y tarifa",
        "saneamiento_metadatos": "metadatos de las conexiones de saneamiento",
    }
    return procedencia.sello(f"OSE — {nombres[clave]}", ruta=Path(ruta), url=url, filas=filas, **(origen or {}))


REGISTRO: registro.Fuente = {
    "lector": "ose_consumo",
    "tipo": "catalogo",
    # Los tres datasets viven en el CKAN propio de OSE, no en catalogodatos.gub.uy: `deriva()`
    # consulta el catálogo nacional y no los encontraría. Quedan sin datasets a propósito, como
    # `ose`; los vigila el test `red` de `test_ose_consumo.py`, que le pregunta a su CKAN por los
    # seis nombres de archivo.
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-17",
    "trampa": (
        "Siete consumos negativos y dos ceros; las conexiones traen una quinta tarifa «Otros»; "
        "saneamiento no publica Montevideo; faltan combinaciones mes × departamento × tarifa y "
        "«fecha_foto» es el día de extracción, no el mes."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """Baja los tres CSV y sus tres metadatos, y valida las tres formas y los tres metadatos.

    La forma que se informa es la del consumo (9.044 filas el 17/12/2026); el sello es del conjunto de
    seis archivos, así que un cambio en conexiones o en un metadato también mueve el sha256.
    """
    rutas = descargar(d)
    consumo = leer_consumo(rutas["consumo"])
    leer_conexiones(rutas["agua"])
    leer_conexiones(rutas["saneamiento"])
    for area in ("consumo", "agua", "saneamiento"):
        leer_metadatos(area, rutas[f"{area}_metadatos"])
    return {"ruta": d, **registro.forma(consumo)}


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.ose_consumo", description=(__doc__ or "").splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja los tres CSV y sus tres metadatos (sale a la red)")
    b.add_argument("destino", type=Path)
    sub.add_parser("recursos", help="los recursos vigentes y lo que declara CKAN (sale a la red)")
    v = sub.add_parser("filas", help="las filas de un CSV de consumo o conexiones")
    v.add_argument("archivo", type=Path)
    v.add_argument("--departamento")
    v.add_argument("--tarifa")
    v.add_argument("--desde")
    v.add_argument("--hasta")
    v.add_argument("--limite", type=int, default=10)
    r = sub.add_parser("resumen", help="las cuentas y extremos de un CSV")
    r.add_argument("archivo", type=Path)
    r.add_argument("--departamento")
    r.add_argument("--tarifa")
    r.add_argument("--desde")
    r.add_argument("--hasta")
    m = sub.add_parser("metadatos", help="los atributos de un CSV de metadatos")
    m.add_argument("area", choices=sorted(DATASETS))
    m.add_argument("archivo", type=Path)
    args = ap.parse_args(argv)

    try:
        if args.orden == "recursos":
            for clave, r_ in sorted(recursos_vigentes().items()):
                print(f"{clave:22} {str(r_['bytes'] or '?'):>10} bytes  {r_['modificado'][:10]}  {r_['archivo']}")
            return 0
        if args.orden == "bajar":
            for clave, ruta in sorted(descargar(args.destino).items()):
                print(f"{clave:22} {ruta}")
            return 0
        if args.orden == "metadatos":
            for clave, atributo in sorted(leer_metadatos(args.area, args.archivo).items()):
                print(f"{clave:24} {atributo['descripcion']}")
            return 0
        filas = leer(
            args.archivo,
            departamento=args.departamento,
            tarifa=args.tarifa,
            desde=args.desde,
            hasta=args.hasta,
        )
    except (OseConsumoInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    if args.orden == "filas":
        for f in filas[: args.limite]:
            if "consumo_m3" in f:
                print(f"{f['mes']:%Y-%m} {f['departamento']:<12} {f['tarifa']:<12} {f['consumo_m3']:>9} m3")
            else:
                print(
                    f"{f['mes']:%Y-%m} {f['departamento']:<12} {f['tarifa']:<12} "
                    f"conexiones={f['conexiones_activas']:>7} uh={f['unidades_habitacionales']:>7} "
                    f"foto={f['fecha_foto']:%Y-%m-%d}"
                )
        return 0
    s = resumen(filas)
    print(
        f"{s['filas']} filas · {s['meses']} meses ({s['mes_min'][:7]} a {s['mes_max'][:7]}) · "
        f"{s['departamentos']} departamentos · tarifas {s['tarifas']}"
    )
    if "consumo_m3" in s["extremos"]:
        e = s["extremos"]["consumo_m3"]
        print(
            f"  {s['unidad']}: min {e['min']} · max {e['max']} · negativos {s['negativos']} · ceros {s['ceros']} · "
            f"{s['medida']}"
        )
    else:
        for nombre, e in s["extremos"].items():
            print(f"  {nombre}: min {e['min']} · max {e['max']} ({e['unidad']})")
        print(f"  foto min {s['fecha_foto_min']} · max {s['fecha_foto_max']} · {s['medidas']}")
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))
