"""Red de pluviómetros de la Intendencia de Montevideo (Red Meteorológica de Montevideo).

**Aviso de la fuente: son datos crudos y el único organismo oficial es INUMET.** La ficha del catálogo
lo dice y esta herramienta lo repite: `AVISO`.

## 1. La fuente

Dataset `intendencia-montevideo-informacion-pluviometrica` del catálogo nacional, publicado por la
Intendencia en `ckan-data.montevideo.gub.uy` (Servicio de Estudios y Proyectos de Saneamiento). Recursos,
resueltos por catálogo y por nombre: una **vista de las últimas 24 h** (`/vistas/pluviometros_dia_actual`,
la única que acepta `Range`), un CSV por **cuatrimestre** desde 2024-01, el metadato (TXT) y, de 2019 a
2023, un archivo por año que es **`.rar`** aunque el catálogo lo marca ZIP: no se lee (`rar_anuales`).

## 2. La medición (2026-12-18, hora de Montevideo)

- Cuatrimestre 2026-09 a 2026-12: 54.268.211 bytes declarados, **se leyeron 53.006.107 (98 %)**; 471.960
  filas, del 2026-09-01 00:00:00 al 2026-12-15 08:54:54.
- Últimas 24 h: 204.440 bytes, 1.525 filas, del 2026-12-18 00:00:00 a las 08:53:04.

El sha256 de la parte leída del cuatrimestre es `14ddd2936aeb64ac78b351f52a7801af7ab18cd147edc25437b9f836631e560b`.
**No se midió el archivo completo**: la bajada con `curl` se cortó al 98 % y un reintento con `red.bajar` falló
con un timeout de conexión a los 337 s; el archivo se había regenerado ese día a las 04:00. Lo que se afirma del
cuatrimestre es sobre esas 471.960 filas. UTF-8, sin BOM, coma, LF, fechas `AAAA-MM-DD HH:MM:SS`.
Sobre esas filas: 18 estaciones (5 `Estación Meteorológica` y 13 `Pluviómetro`), ninguna lectura duplicada, ninguna
celda de precipitación vacía, ninguna `DESCARTADA`, 2.310 filas corregidas (crudo distinto del validado), 1.666
estación-días, 61 con un reinicio de equipo y 210 con algún hueco de más de 10 minutos, y un máximo de 86,614.
La vista de 24 h trae 15 estaciones. `leer()` procesó las 471.960 filas reales sin rechazar ninguna (41 s).

## 3. Las trampas

- **`precipitacion` es un acumulado diario, no una lectura por intervalo.** El metadato no lo dice; sale
  de los datos. La serie de una estación solo sube y queda plana cuando para de llover (el 29/09/2026,
  Prado: 0 hasta las 04:30, 24,9 a las 09:30 y 24,9 hasta las 23:31). **Sumarla o promediarla da
  disparates**: la suma diaria dio de 592 a 4.884 contra 27 a 34 mm de INUMET (Aeropuerto Melilla).
  El total de un día es su **máximo**, y `totales_diarios()` lo calcula así.
- **Se reinicia a las 00:00**: 519 de las ~580 bajadas medidas ocurren en la lectura de las 00h. La lectura
  sellada exactamente `00:00:00` es el **cierre del día anterior** (7 al 8/10/2026: `86,614` a las
  00:00:00 y `0,762` a las 00:03), y se le atribuye a ese día.
- **Hay otros reinicios, de equipo, en medio del día** (~60 de ~580 bajadas): `tareas de reubicación del
  equipo`, o un `0` suelto después de un valor alto. Un día con un reinicio no tiene total confiable:
  `totales_diarios()` lo marca en `reinicios` y el máximo pasa a ser una **cota inferior**.
- **La unidad no está declarada.** Los valores son múltiplos de 0,254 (0,01 pulgada, típico de un
  pluviómetro de balancín) y su orden de magnitud coincide con INUMET en milímetros: la mediana de
  máximo IM / total de INUMET en 9 días de más de 8 mm fue 1,03. **Pero hay mucha dispersión** (de
  0,09 a 3,83): el 10/12/2026 INUMET midió 34,3 mm en Melilla y los pluviómetros del oeste 2,5 a 24,9.
  La unidad se devuelve como `mm` con la aclaración de que es inferida, y no es una medida oficial.
- **`precipitacion` es el valor validado; `precipitacion_crudo` es el original.** Difieren cuando la
  Intendencia lo corrige: `observacion` `No Lluvia` o `No lluvia` (dos escrituras: 1.003 y 1.019 filas) lo lleva
  a 0 (el crudo marcaba hasta 1,27), o `El valor registrado corresponde a tareas de mantenimiento` (y una
  variante en plural), o `Corresponde a tareas de reubicación del equipo`. `estado_medida` puede ser `VALIDADA` o
  `DESCARTADA` según el metadato; **no se vio ninguna `DESCARTADA`** y su tratamiento (se excluye de los
  totales) no está medido contra datos reales.
- **No hay cadencia fija**: 300 s por estación, con un desfase de segundos propio de cada una, huecos de
  600 y 900 s, y lecturas irregulares. Un hueco no es «no llovió».
- **No son todas «estaciones»**: son 5 `Estación Meteorológica - X` y 13 `Pluviómetro - X`. La vista de
  24 h trae menos (15 el 18/12) y puede traer coordenadas con más decimales que los cuatrimestrales.
- **El cuatrimestral vigente se vuelve a subir**: el recurso se regeneró el 18/12 a las 04:00 con un
  tamaño distinto al del catálogo; el sello (sha256) distingue una copia de otra.

## 4. El contrato

`fecha` es hora local de Montevideo, sin zona en el archivo (el metadato dice «America/Montevideo»);
no se convierte. `acumulado_mm` de 0 a 1000 (medido: hasta 86,614). Longitud de -56,5 a -55,9 y latitud de
-35,1 a -34,6. Rechaza con `LluviaInvalido`: columnas distintas, fila con otro ancho si trae fecha,
fecha ilegible, número ilegible o fuera de rango, `estado_medida` desconocido, estación con dos
lecturas en el mismo instante, coordenadas fuera de Montevideo y archivo sin filas. Una línea sin fecha
se saltea y se cuenta; una celda de precipitación vacía es `None`, nunca 0.

## 5. La salida

`leer()` da las filas ordenadas, `estaciones` y las cuentas de lo salteado. `sello()` cierra con la
procedencia. Ninguna función devuelve «cuánto llovió en las últimas horas»: con un acumulado diario no se
puede sin inventar; `ultimo_por_estacion()` dice el acumulado **del día en curso**.

    python -m uydatos.lluvia_montevideo bajar datos/lluvia
    python -m uydatos.lluvia_montevideo ahora datos/lluvia/ultimas_24h.csv
    python -m uydatos.lluvia_montevideo dias datos/lluvia/cuatrimestre.csv 2026-09-29
"""

from __future__ import annotations

import argparse
import csv
import math
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Optional, Sequence

from uydatos import catalogo, errores, procedencia, red, registro
from uydatos.errores import DatosInvalidos, legible

ACCIONES = catalogo.ACCIONES
DATASET = "intendencia-montevideo-informacion-pluviometrica"
CODIFICACION = "utf-8"
AVISO = (
    "Datos crudos de la Red Meteorológica de Montevideo, sin procesamiento previo. El único organismo "
    "oficial de datos meteorológicos en Uruguay es INUMET."
)
UNIDAD = "mm"
UNIDAD_NOTA = "inferida: el metadato no declara la unidad; coincide en orden de magnitud con INUMET en mm"

COLUMNAS = [
    "estacion_id",
    "estacion_descripcion",
    "fecha_medida",
    "ubicacion_lon",
    "ubicacion_lat",
    "precipitacion_crudo",
    "precipitacion",
    "estado_medida",
    "observacion",
]
ESTADOS = ("VALIDADA", "DESCARTADA")
RANGO_MM = (0.0, 1000.0)
RANGO_LON = (-56.5, -55.9)
RANGO_LAT = (-35.1, -34.6)
HUECO_S = 600  # una lectura cada 300 s: más de 600 s entre dos es un hueco

_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")
_NUMERO = re.compile(r"^-?\d+(?:\.\d+)?$")
_CUATRIMESTRE = re.compile(r"(\d{6})\s*-\s*(\d{6})")


class LluviaInvalido(DatosInvalidos):
    """Los pluviómetros de la Intendencia no tienen la forma medida o un dato no cumple el contrato."""


def _tipo_y_nombre(descripcion: str) -> tuple[str, str]:
    d = descripcion.strip()
    for prefijo, tipo in (("Estación Meteorológica - ", "estacion"), ("Pluviómetro - ", "pluviometro")):
        if d.startswith(prefijo):
            return tipo, d[len(prefijo) :].strip()
    return "otro", d


def _rol(recurso: dict) -> Optional[str]:
    nombre = (recurso.get("name") or "").strip().casefold()
    url = (recurso.get("url") or "").split("?")[0]
    if nombre.startswith("metadatos"):
        return "metadatos"
    if "24 h" in nombre:
        return "ultimas_24h"
    if url.lower().endswith(".rar"):
        return "rar"
    if _CUATRIMESTRE.search(nombre):
        return "cuatrimestre"
    return None


def recursos_vigentes() -> dict:
    """Los recursos del dataset, con lo que el catálogo declara de cada uno. **Sale a la red.**

    Devuelve `ultimas_24h` y `metadatos` (uno cada uno), `cuatrimestres` (lista, con `desde` y `hasta` como
    `AAAA-MM`) y `rar_anuales` (los de 2019 a 2023, que no se leen). El rol sale del nombre del recurso. Uno
    desconocido se ignora; uno repetido o faltante se rechaza.
    """
    paquete = catalogo.accion("package_show", base=ACCIONES, id=DATASET)
    unicos: dict[str, dict] = {}
    cuatrimestres: list[dict] = []
    rar: list[dict] = []
    for r in paquete.get("resources") or []:
        rol = _rol(r)
        if rol is None:
            continue
        ficha = {
            "recurso": r.get("id") or "",
            "nombre": r.get("name") or "",
            "archivo": (r.get("url") or "").split("?")[0].rsplit("/", 1)[-1],
            "url": r.get("url") or "",
            "bytes": r.get("size"),
            "modificado": r.get("last_modified") or r.get("metadata_modified") or "",
        }
        if rol == "cuatrimestre":
            m = _CUATRIMESTRE.search(ficha["nombre"])
            assert m is not None
            ficha["desde"], ficha["hasta"] = (f"{x[:4]}-{x[4:]}" for x in m.groups())
            cuatrimestres.append(ficha)
        elif rol == "rar":
            rar.append(ficha)
        else:
            if rol in unicos:
                raise LluviaInvalido(
                    f"{DATASET}: más de un recurso para {rol}: {unicos[rol]['nombre']!r} y {ficha['nombre']!r}"
                )
            unicos[rol] = ficha
    faltan = sorted({"ultimas_24h", "metadatos"} - set(unicos))
    if faltan or not cuatrimestres:
        raise LluviaInvalido(f"{DATASET}: no se encontró {faltan or 'ningún cuatrimestre'}")
    cuatrimestres.sort(key=lambda x: x["desde"])
    return {**unicos, "cuatrimestres": cuatrimestres, "rar_anuales": rar}


def cuatrimestre_de(fecha: Any, vigentes: Optional[dict] = None) -> dict:
    """El recurso cuatrimestral que cubre `fecha` (`date`, `datetime` o `AAAA-MM-DD`). Rechaza una fecha sin recurso.

    Una fecha de 2023 o anterior cae en un `.rar` anual, que no se lee, y se rechaza con ese motivo.
    """
    if isinstance(fecha, datetime):
        fecha = fecha.date()
    if not isinstance(fecha, date):
        try:
            fecha = date.fromisoformat(str(fecha).strip())
        except ValueError:
            raise LluviaInvalido(f"fecha ilegible {fecha!r}; se espera AAAA-MM-DD") from None
    vigentes = vigentes if vigentes is not None else recursos_vigentes()
    mes = f"{fecha:%Y-%m}"
    for c in vigentes["cuatrimestres"]:
        if c["desde"] <= mes <= c["hasta"]:
            return c
    if fecha.year <= 2023:
        raise LluviaInvalido(f"{fecha}: de 2019 a 2023 la fuente publica un `.rar` por año, que no se lee")
    desde, hasta = vigentes["cuatrimestres"][0]["desde"], vigentes["cuatrimestres"][-1]["hasta"]
    raise LluviaInvalido(f"{fecha}: sin cuatrimestre; la fuente cubre de {desde} a {hasta}")


def descargar(destino: Path) -> dict[str, Path]:
    """Baja la vista de 24 h, el cuatrimestre en curso y el metadato. **Sale a la red.** Sin URL fija."""
    destino = Path(destino)
    v = recursos_vigentes()
    ultimo = v["cuatrimestres"][-1]
    return {
        "ultimas_24h": red.bajar(v["ultimas_24h"]["url"], destino / "ultimas_24h.csv"),
        "cuatrimestre": red.bajar(ultimo["url"], destino / "cuatrimestre.csv"),
        "metadatos": red.bajar(v["metadatos"]["url"], destino / "metadatos.txt"),
    }


def descargar_cuatrimestre(fecha: Any, destino: Path) -> Path:
    """Baja el cuatrimestre que cubre `fecha` a `destino`. **Sale a la red.**"""
    return red.bajar(cuatrimestre_de(fecha)["url"], Path(destino))


def _numero(crudo: str, ruta: Path, n: int, columna: str, lo: float, hi: float) -> Optional[float]:
    if crudo == "":
        return None
    if not _NUMERO.match(crudo):
        raise LluviaInvalido(f"{ruta.name} fila {n}: valor no numérico en {columna}: {crudo!r}")
    v = float(crudo)
    if not lo <= v <= hi:
        raise LluviaInvalido(f"{ruta.name} fila {n}: {columna}={v:g} fuera de rango {lo:g}..{hi:g}")
    return v


def leer(ruta: Path) -> dict:
    """Lee un CSV de la vista de 24 h o de un cuatrimestre (mismo esquema) y devuelve las filas ordenadas.

    Cada fila: `estacion_id`, `estacion` (nombre), `tipo` (`estacion` o `pluviometro`), `fecha` (`datetime`
    local), `lon`, `lat`, `acumulado_mm` (el valor validado, **acumulado del día**: ver «Las trampas»),
    `crudo_mm`, `estado` (`VALIDADA` o `DESCARTADA`) y `observacion`. `estaciones` da, por id, el nombre,
    el tipo y las coordenadas de la última fila; `sin_fecha` y `sin_dato` cuentan lo salteado y los
    vacíos de `acumulado_mm`.
    """
    ruta = Path(ruta)
    if not ruta.is_file():
        raise LluviaInvalido(f"{ruta}: el archivo no está en el disco")
    filas: list[dict] = []
    vistas: set[tuple] = set()
    sin_fecha = sin_dato = 0
    with legible(LluviaInvalido, ruta), ruta.open(encoding=CODIFICACION, newline="") as f:
        lector = csv.reader(f)
        try:
            encabezado = [c.replace("﻿", "").strip() for c in next(lector)]
        except StopIteration:
            raise LluviaInvalido(f"{ruta.name}: archivo vacío") from None
        if encabezado != COLUMNAS:
            raise LluviaInvalido(f"{ruta.name}: columnas inesperadas {encabezado}, se esperaban {COLUMNAS}")
        for n, c in enumerate(lector, start=2):
            if len(c) < 3 or not c[2].strip():  # una línea vacía o sin fecha no es un dato
                sin_fecha += 1
                continue
            if len(c) != len(COLUMNAS):
                raise LluviaInvalido(f"{ruta.name} fila {n}: {len(c)} columnas, se esperaban {len(COLUMNAS)}")
            texto = c[2].strip()
            if not _FECHA.match(texto):
                raise LluviaInvalido(f"{ruta.name} fila {n}: fecha ilegible {texto!r}; se esperaba AAAA-MM-DD HH:MM:SS")
            try:
                fecha = datetime.strptime(texto, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                raise LluviaInvalido(f"{ruta.name} fila {n}: fecha imposible {texto!r}") from None
            eid = c[0].strip()
            if not eid:
                raise LluviaInvalido(f"{ruta.name} fila {n}: fila con fecha y sin estación")
            if (eid, fecha) in vistas:
                raise LluviaInvalido(f"{ruta.name} fila {n}: lectura duplicada de {eid} a las {texto}")
            vistas.add((eid, fecha))
            estado = c[7].strip()
            if estado not in ESTADOS:
                raise LluviaInvalido(f"{ruta.name} fila {n}: estado_medida desconocido {estado!r}; hay {list(ESTADOS)}")
            lon = _numero(c[3].strip(), ruta, n, "ubicacion_lon", *RANGO_LON)
            lat = _numero(c[4].strip(), ruta, n, "ubicacion_lat", *RANGO_LAT)
            if lon is None or lat is None:
                raise LluviaInvalido(f"{ruta.name} fila {n}: estación sin coordenadas")
            acumulado = _numero(c[6].strip(), ruta, n, "precipitacion", *RANGO_MM)
            sin_dato += acumulado is None
            tipo, nombre = _tipo_y_nombre(c[1])
            filas.append(
                {
                    "estacion_id": eid,
                    "estacion": nombre,
                    "tipo": tipo,
                    "fecha": fecha,
                    "lon": lon,
                    "lat": lat,
                    "acumulado_mm": acumulado,
                    "crudo_mm": _numero(c[5].strip(), ruta, n, "precipitacion_crudo", *RANGO_MM),
                    "estado": estado,
                    "observacion": c[8].strip(),
                }
            )
    if not filas:
        raise LluviaInvalido(f"{ruta.name}: archivo sin filas de datos")
    filas.sort(key=lambda x: (x["fecha"], x["estacion_id"]))
    estaciones = {x["estacion_id"]: {k: x[k] for k in ("estacion", "tipo", "lon", "lat")} for x in filas}
    return {
        "filas": filas,
        "estaciones": estaciones,
        "unidad": UNIDAD,
        "unidad_nota": UNIDAD_NOTA,
        "aviso": AVISO,
        "sin_fecha": sin_fecha,
        "sin_dato": sin_dato,
        "desde": filas[0]["fecha"],
        "hasta": filas[-1]["fecha"],
    }


def _filas(serie: Any) -> list[dict]:
    return serie["filas"] if isinstance(serie, dict) and "filas" in serie else list(serie)


def _es_medianoche(fecha: datetime) -> bool:
    return fecha.hour == fecha.minute == fecha.second == 0


def _dia(fecha: datetime) -> date:
    """El día al que pertenece una lectura: la sellada `00:00:00` cierra el día anterior."""
    if _es_medianoche(fecha):
        return (fecha - timedelta(seconds=1)).date()
    return fecha.date()


def totales_diarios(serie: Any) -> list[dict]:
    """El acumulado final de cada (estación, día): `{estacion_id, estacion, dia, total_mm, lecturas, ...}`.

    **El total es el máximo del día, no una suma** (la serie ya es un acumulado). La lectura sellada
    `00:00:00` cuenta para el día anterior. `reinicios` cuenta las bajadas dentro del día que no son el
    cierre de medianoche; con `reinicios > 0` el total es una **cota inferior** (el equipo se reinició y
    lo acumulado antes no se recupera). `mayor_hueco_s` es el mayor salto entre lecturas, y
    `con_huecos` dice si alguno pasa de 600 s. Las lecturas `DESCARTADA` y las sin valor quedan afuera y
    se cuentan en `excluidas`. Un día sin ninguna lectura utilizable no aparece.
    """
    grupos: dict[tuple, list[dict]] = {}
    excluidas: dict[tuple, int] = {}
    for x in _filas(serie):
        clave = (x["estacion_id"], _dia(x["fecha"]))
        if x["estado"] != "VALIDADA" or x["acumulado_mm"] is None:
            excluidas[clave] = excluidas.get(clave, 0) + 1
            continue
        grupos.setdefault(clave, []).append(x)
    salida = []
    for (eid, dia), lecturas in sorted(grupos.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        lecturas.sort(key=lambda x: x["fecha"])
        sin_cierre = [x for x in lecturas if not _es_medianoche(x["fecha"])]
        reinicios = sum(1 for a, b in zip(sin_cierre, sin_cierre[1:]) if b["acumulado_mm"] < a["acumulado_mm"])
        huecos = [(b["fecha"] - a["fecha"]).total_seconds() for a, b in zip(lecturas, lecturas[1:])]
        salida.append(
            {
                "estacion_id": eid,
                "estacion": lecturas[0]["estacion"],
                "dia": dia,
                "total_mm": max(x["acumulado_mm"] for x in lecturas),
                "lecturas": len(lecturas),
                "reinicios": reinicios,
                "mayor_hueco_s": max(huecos) if huecos else 0.0,
                "con_huecos": any(h > HUECO_S for h in huecos),
                "excluidas": excluidas.get((eid, dia), 0),
            }
        )
    return salida


def ultimo_por_estacion(serie: Any) -> dict[str, dict]:
    """La última lectura utilizable de cada estación: `{estacion_id: fila}`.

    **`acumulado_mm` es lo llovido desde las 00:00 de ese día, no en la última hora.** Cada estación trae
    su propia fecha: una que dejó de reportar aparece con una fecha vieja, y la lectura de las 00:00:00 es
    el cierre del día anterior.
    """
    ultimos: dict[str, dict] = {}
    for x in sorted(_filas(serie), key=lambda x: x["fecha"]):
        if x["estado"] == "VALIDADA" and x["acumulado_mm"] is not None:
            ultimos[x["estacion_id"]] = x
    return ultimos


def mas_cercana(serie: Any, lon: float, lat: float) -> dict:
    """La estación más cercana a un punto, con la distancia en km (haversine). No sale a la red.

    Sale de las coordenadas de las filas leídas. Una estación que no figura en la serie no se considera.
    """
    est: dict[str, dict] = {}
    for x in _filas(serie):
        est[x["estacion_id"]] = x
    if not est:
        raise LluviaInvalido("mas_cercana() necesita al menos una fila: la serie vino vacía")
    if not (RANGO_LON[0] <= lon <= RANGO_LON[1] and RANGO_LAT[0] <= lat <= RANGO_LAT[1]):
        raise LluviaInvalido(f"el punto ({lon}, {lat}) está fuera de Montevideo")

    def km(x: dict) -> float:
        p1, p2 = math.radians(lat), math.radians(x["lat"])
        a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(x["lon"] - lon) / 2) ** 2
        return 2 * 6371.0088 * math.asin(math.sqrt(a))

    mejor = min(est.values(), key=km)
    return {
        "estacion_id": mejor["estacion_id"],
        "estacion": mejor["estacion"],
        "tipo": mejor["tipo"],
        "distancia_km": km(mejor),
    }


def resumen(serie: Any) -> dict:
    """Cobertura, estaciones, estados y reinicios de la serie leída."""
    filas = _filas(serie)
    if not filas:
        raise LluviaInvalido("resumen() necesita al menos una fila: la serie vino vacía")
    valores = [x["acumulado_mm"] for x in filas if x["acumulado_mm"] is not None]
    return {
        "filas": len(filas),
        "desde": min(x["fecha"] for x in filas),
        "hasta": max(x["fecha"] for x in filas),
        "estaciones": len({x["estacion_id"] for x in filas}),
        "descartadas": sum(1 for x in filas if x["estado"] != "VALIDADA"),
        "corregidas": sum(1 for x in filas if x["crudo_mm"] != x["acumulado_mm"]),
        "sin_dato": len(filas) - len(valores),
        "max_acumulado_mm": max(valores) if valores else None,
        "dias_con_reinicio": sum(1 for t in totales_diarios(filas) if t["reinicios"]),
    }


def origen() -> dict:
    """Quién publica el dataset y bajo qué licencia, para `sello(..., origen=origen())`. **Sale a la red.**"""
    return catalogo.origen(DATASET, base=ACCIONES)


def sello(
    rol: str, ruta: Path, filas: Any = None, *, url: Optional[str] = None, origen: Optional[dict] = None
) -> procedencia.Sello:
    """El sello de procedencia de una copia (`ultimas_24h`, `cuatrimestre` o `metadatos`)."""
    if rol not in ("ultimas_24h", "cuatrimestre", "metadatos"):
        raise LluviaInvalido(f"rol desconocido {rol!r}; hay ultimas_24h, cuatrimestre y metadatos")
    if url is None:
        v = recursos_vigentes()
        url = v["cuatrimestres"][-1]["url"] if rol == "cuatrimestre" else v[rol]["url"]
    if filas is not None and not isinstance(filas, int):
        filas = len(filas)
    return procedencia.sello(
        f"Intendencia de Montevideo — información pluviométrica ({rol})",
        ruta=Path(ruta),
        url=url,
        filas=filas,
        **(origen or {}),
    )


REGISTRO: registro.Fuente = {
    "lector": "lluvia_montevideo",
    "tipo": "catalogo",
    "datasets": (DATASET,),
    "recurso": None,
    "medido": "2026-12-18",
    "trampa": (
        "El valor es un acumulado diario que se reinicia a las 00:00 (no se suma), la unidad no está declarada "
        "y los años 2019 a 2023 son .rar."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """El adaptador del informe semanal (`uydatos.verificar`): baja la vista de 24 h (la liviana) y la valida."""
    v = recursos_vigentes()
    ruta = red.bajar(v["ultimas_24h"]["url"], Path(d) / "ultimas_24h.csv")
    return {"ruta": ruta, **registro.forma(registro.por_estacion(leer(ruta)["filas"]))}


def _linea(x: dict) -> str:
    valor = "—" if x["acumulado_mm"] is None else f"{x['acumulado_mm']:g}"
    return f"{x['fecha']:%Y-%m-%d %H:%M:%S}  {x['tipo']:<11} {x['estacion']:<24} {valor:>8} {UNIDAD} acumulados del día"


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.lluvia_montevideo", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la vista de 24 h, el cuatrimestre en curso y el metadato (sale a la red)")
    b.add_argument("destino", type=Path)
    a = sub.add_parser("ahora", help="el acumulado del día en curso de cada estación")
    a.add_argument("archivo", type=Path)
    d = sub.add_parser("dias", help="los totales diarios de un día (o de todos)")
    d.add_argument("archivo", type=Path)
    d.add_argument("dia", nargs="?")
    c = sub.add_parser("cercana", help="la estación más cercana a un punto")
    c.add_argument("archivo", type=Path)
    c.add_argument("lon", type=float)
    c.add_argument("lat", type=float)
    args = ap.parse_args(argv)
    try:
        if args.orden == "bajar":
            for rol, ruta in sorted(descargar(args.destino).items()):
                print(f"{rol:14} {ruta}")
            return 0
        leido = leer(args.archivo)
        print(AVISO, file=sys.stderr)
        if args.orden == "ahora":
            for x in ultimo_por_estacion(leido).values():
                print(_linea(x))
        elif args.orden == "cercana":
            r = mas_cercana(leido, args.lon, args.lat)
            print(f"{r['estacion']} ({r['tipo']}) a {r['distancia_km']:.1f} km")
        else:
            dia = date.fromisoformat(args.dia) if args.dia else None
            for t in totales_diarios(leido):
                if dia is None or t["dia"] == dia:
                    aviso = " (cota inferior: hubo reinicio)" if t["reinicios"] else ""
                    print(f"{t['dia']}  {t['estacion']:<24} {t['total_mm']:>7g} {UNIDAD}{aviso}")
        return 0
    except (LluviaInvalido, OSError, ValueError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(errores.correr(main))
