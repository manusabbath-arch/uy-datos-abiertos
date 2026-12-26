"""Núcleo común de los lectores de «nivel» de la Intendencia de Montevideo (tanques, limnígrafos, aliviaderos).

No es un lector: no se declara en el registro. Los tres datasets publican el mismo esquema, medido el
2026-12-18: `fecha,nombre,longitud,latitud,nivel`, UTF-8 sin BOM, coma, LF, una lectura por estación y por
momento, con el instante más reciente primero. Cada lector (`tanques_im`, ...) fija en una `Especificacion` lo
que cambia entre ellos (el dataset, cómo se nombran sus recursos, qué estaciones espera) y expone la API.

Lo que este núcleo garantiza, para los tres:

- **Streaming.** Un semestre pesa 47 MB y 853.000 filas. `iterar()` produce una fila a la vez y el uso de
  memoria no depende del tamaño del archivo; `leer()` junta solo lo que se filtra y `resumen_archivo()` mide
  el archivo entero sin guardarlo.
- **Orden exigido.** El archivo debe venir ordenado por instante, de más nuevo a más viejo o al revés, por
  estación. Es lo que permite detectar un repetido mirando solo la fila anterior; un archivo desordenado se
  rechaza en vez de leerse mal.
- **Un repetido idéntico se descarta y se cuenta.** Si uno de los dos está vacío y el otro tiene valor, se
  queda el valor (medido en 2022: tres casos, siempre con el vacío primero). **Dos valores distintos para el
  mismo instante se rechazan** (o, si el dataset lo declara, se anulan: ver `repetidos_distintos`).
- **Una estación nueva o una celda con algo que no es un número se rechazan**: cambian el dominio.
- **Vacío es `None`, nunca 0.** `null` (texto) vale como vacío.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Iterator, Optional

from uydatos import catalogo, procedencia, red
from uydatos.errores import DatosInvalidos, legible

ACCIONES = catalogo.ACCIONES
CODIFICACION = "utf-8"
COLUMNAS = ["fecha", "nombre", "longitud", "latitud", "nivel"]
NULOS = ("", "null")
RANGO_LON = (-56.5, -55.9)
RANGO_LAT = (-35.1, -34.6)
TOLERANCIA_REFERENCIA = timedelta(
    minutes=30
)  # para `cambio_reciente`: cuánto antes de lo pedido se acepta una referencia
TOLERANCIA_COORDENADAS = 1e-4  # grados: la vista de 24 h trae 13 decimales y los archivos 6 a 9; coinciden a 1e-7

_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")
_NUMERO = re.compile(r"^-?\d+(?:\.\d+)?$")
_PERIODO_SEMESTRE = re.compile(r"(\d{2})-(\d{4})\s*-\s*(\d{2})-(\d{4})")
_PERIODO_ANIO = re.compile(r"-\s*(\d{4})\s*$")
_VISTA = re.compile(r"24\s*h", re.IGNORECASE)


class NivelesInvalido(DatosInvalidos):
    """Base de los rechazos de los lectores de nivel; cada lector tiene la suya con el nombre de su dominio."""


@dataclass(frozen=True)
class Especificacion:
    """Lo que cambia entre los datasets de nivel."""

    dataset: str
    titulo: str  # para el sello de procedencia
    periodo: str  # `semestre` o `anio`: cómo se parte la historia en recursos
    estaciones: Optional[frozenset]  # las que existen; una distinta se rechaza. `None` no valida
    nivel: tuple  # (mínimo, máximo) aceptados; muy amplio: atrapa lo imposible, no lo raro
    error: type = NivelesInvalido
    # `(roto, bueno)`: un error de tipeo del catálogo en la URL de la vista de 24 h. Se corrige y la original
    # queda en `url_declarada`. Medido con aliviaderos: `?format?csv` responde 200 pero con JSON, no CSV.
    reparar_url: Optional[tuple] = None
    # Qué hacer con un instante que trae dos valores distintos: `rechazar` (el archivo entero, por defecto) o
    # `anular` (el instante queda vacío, se cuenta en `conflictos` y se guardan ejemplos). Elegir uno de los dos
    # sería inventar; se anula solo donde la fuente los trae de verdad (aliviaderos: 2022, 2023 y 2026).
    repetidos_distintos: str = "rechazar"


def _periodo(nombre: str, tipo: str) -> Optional[tuple[str, str]]:
    if tipo == "semestre":
        m = _PERIODO_SEMESTRE.search(nombre)
        if m:
            return f"{m[2]}-{m[1]}", f"{m[4]}-{m[3]}"
    else:
        m = _PERIODO_ANIO.search(nombre.strip())
        if m:
            return f"{m[1]}-01", f"{m[1]}-12"
    return None


def recursos_vigentes(spec: Especificacion) -> dict:
    """La vista de 24 h y los recursos por período, con lo que el catálogo declara. **Sale a la red.**

    Devuelve `ultimas_24h` y `periodos` (ordenados, con `desde` y `hasta` como `AAAA-MM`). El rol sale del
    nombre del recurso. Uno desconocido se ignora; la vista repetida, la vista ausente o un período
    repetido se rechazan.
    """
    paquete = catalogo.accion("package_show", base=ACCIONES, id=spec.dataset)
    vista: Optional[dict] = None
    periodos: list[dict] = []
    for r in paquete.get("resources") or []:
        nombre = (r.get("name") or "").strip()
        ficha = {
            "recurso": r.get("id") or "",
            "nombre": nombre,
            "archivo": (r.get("url") or "").split("?")[0].rsplit("/", 1)[-1],
            "url": r.get("url") or "",
            "bytes": r.get("size"),
            "modificado": r.get("last_modified") or r.get("metadata_modified") or "",
        }
        if _VISTA.search(nombre):
            if spec.reparar_url and spec.reparar_url[0] in ficha["url"]:
                ficha["url_declarada"] = ficha["url"]
                ficha["url"] = ficha["url"].replace(*spec.reparar_url)
            if vista is not None:
                raise spec.error(f"{spec.dataset}: más de una vista de 24 h: {vista['nombre']!r} y {nombre!r}")
            vista = ficha
            continue
        p = _periodo(nombre, spec.periodo)
        if p is None:
            continue
        ficha["desde"], ficha["hasta"] = p
        if any(x["desde"] == p[0] and x["hasta"] == p[1] for x in periodos):
            raise spec.error(f"{spec.dataset}: el período {p[0]} a {p[1]} figura dos veces")
        periodos.append(ficha)
    if vista is None or not periodos:
        raise spec.error(f"{spec.dataset}: no se encontró {'la vista de 24 h' if vista is None else 'ningún período'}")
    periodos.sort(key=lambda x: x["desde"])
    return {"ultimas_24h": vista, "periodos": periodos}


def _a_fecha(valor: Any, nombre: str, spec: Especificacion) -> Optional[date]:
    if valor is None:
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    try:
        return date.fromisoformat(str(valor).strip())
    except ValueError:
        raise spec.error(f"{nombre} {valor!r}: fecha ilegible, se espera AAAA-MM-DD") from None


def periodos_que_tocan(spec: Especificacion, desde: Any, hasta: Any, vigentes: Optional[dict] = None) -> list[dict]:
    """Los recursos por período que se cruzan con `[desde, hasta]`, del más viejo al más nuevo. **Sale a la red.**

    Un rango que no toca ningún período, o que queda a medias fuera de la cobertura, se rechaza diciendo
    qué cubre la fuente: una lista vacía parecería «sin datos».
    """
    inicio, fin = _a_fecha(desde, "desde", spec), _a_fecha(hasta, "hasta", spec)
    if inicio is None or fin is None:
        raise spec.error("periodos_que_tocan necesita `desde` y `hasta`")
    if inicio > fin:
        raise spec.error(f"rango al revés: {inicio} es posterior a {fin}")
    vigentes = vigentes if vigentes is not None else recursos_vigentes(spec)
    cobertura = (vigentes["periodos"][0]["desde"], vigentes["periodos"][-1]["hasta"])
    a, b = f"{inicio:%Y-%m}", f"{fin:%Y-%m}"
    tocan = [p for p in vigentes["periodos"] if p["desde"] <= b and p["hasta"] >= a]
    if not tocan or a < cobertura[0] or b > cobertura[1]:
        raise spec.error(f"{inicio} a {fin}: fuera de lo que publica la fuente ({cobertura[0]} a {cobertura[1]})")
    return tocan


def descargar(spec: Especificacion, destino: Path) -> dict[str, Path]:
    """Baja la vista de 24 h y el período más reciente. **Sale a la red.** Sin URL fija."""
    destino = Path(destino)
    v = recursos_vigentes(spec)
    return {
        "ultimas_24h": red.bajar(v["ultimas_24h"]["url"], destino / "ultimas_24h.csv"),
        "periodo": red.bajar(v["periodos"][-1]["url"], destino / "periodo.csv"),
    }


def _numero(crudo: str, ruta: Path, n: int, columna: str, lo: float, hi: float) -> float:
    if not _NUMERO.match(crudo):
        raise ValueError(f"{ruta.name} fila {n}: valor no numérico en {columna}: {crudo!r}")
    v = float(crudo)
    if not lo <= v <= hi:
        raise ValueError(f"{ruta.name} fila {n}: {columna}={v:g} fuera de rango {lo:g}..{hi:g}")
    return v


def _emitir(fila: dict, cuentas: dict) -> dict:
    fila.pop("_anulada", None)
    cuentas["lecturas"] += 1
    cuentas["sin_dato"] += fila["nivel"] is None
    return fila


def iterar(spec: Especificacion, ruta: Path, cuentas: Optional[dict] = None) -> Iterator[dict]:
    """Produce las filas del CSV de a una, validadas y sin repetidos. Memoria constante.

    Cada fila: `fecha` (`datetime`, hora local de Montevideo), `estacion`, `lon`, `lat` y `nivel`
    (`float` o `None`). Si se pasa `cuentas`, se le suman `repetidas` (descartadas), `sin_fecha`
    (líneas saltadas), `sin_dato` (nivel vacío) y `lecturas`.

    Rechaza: columnas distintas, fila con otro ancho si trae fecha, fecha ilegible o imposible, estación
    desconocida, coordenadas fuera de Montevideo o que se mueven, nivel ilegible o fuera de rango, un
    repetido con dos valores distintos y un archivo desordenado.
    """
    ruta = Path(ruta)
    if not ruta.is_file():
        raise spec.error(f"{ruta}: el archivo no está en el disco")
    cuentas = cuentas if cuentas is not None else {}
    for k in ("repetidas", "sin_fecha", "sin_dato", "lecturas", "conflictos"):
        cuentas.setdefault(k, 0)
    cuentas.setdefault("ejemplos_de_conflicto", [])
    # La última fila de cada estación queda **pendiente** hasta ver la siguiente: así un repetido se resuelve
    # (un vacío pierde contra un valor) antes de emitir nada. Memoria: una fila por estación.
    pendiente: dict[str, dict] = {}
    sentido: dict[str, int] = {}
    coordenadas: dict[str, tuple[float, float]] = {}
    with legible(spec.error, ruta), ruta.open(encoding=CODIFICACION, newline="") as f:
        lector = csv.reader(f)
        try:
            encabezado = [c.replace("﻿", "").strip() for c in next(lector)]
        except StopIteration:
            raise spec.error(f"{ruta.name}: archivo vacío") from None
        if encabezado != COLUMNAS:
            raise spec.error(f"{ruta.name}: columnas inesperadas {encabezado}, se esperaban {COLUMNAS}")
        for n, c in enumerate(lector, start=2):
            if not c or not c[0].strip():
                cuentas["sin_fecha"] += 1
                continue
            if len(c) != len(COLUMNAS):
                raise spec.error(f"{ruta.name} fila {n}: {len(c)} columnas, se esperaban {len(COLUMNAS)}")
            texto = c[0].strip()
            if not _FECHA.match(texto):
                raise spec.error(f"{ruta.name} fila {n}: fecha ilegible {texto!r}; se esperaba AAAA-MM-DD HH:MM:SS")
            try:
                fecha = datetime.strptime(texto, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                raise spec.error(f"{ruta.name} fila {n}: fecha imposible {texto!r}") from None
            nombre = c[1].strip()
            if spec.estaciones is not None and nombre not in spec.estaciones:
                raise spec.error(
                    f"{ruta.name} fila {n}: estación desconocida {nombre!r}; hay {sorted(spec.estaciones)}"
                )
            try:
                lon = _numero(c[2].strip(), ruta, n, "longitud", *RANGO_LON)
                lat = _numero(c[3].strip(), ruta, n, "latitud", *RANGO_LAT)
                crudo = c[4].strip()
                nivel = None if crudo.lower() in NULOS else _numero(crudo, ruta, n, "nivel", *spec.nivel)
            except ValueError as e:
                raise spec.error(str(e)) from None
            vistas = coordenadas.setdefault(nombre, (lon, lat))
            if abs(vistas[0] - lon) > TOLERANCIA_COORDENADAS or abs(vistas[1] - lat) > TOLERANCIA_COORDENADAS:
                raise spec.error(f"{ruta.name} fila {n}: {nombre!r} cambió de posición ({vistas} y {(lon, lat)})")
            fila = {"fecha": fecha, "estacion": nombre, "lon": lon, "lat": lat, "nivel": nivel}
            anterior = pendiente.get(nombre)
            if anterior is not None:
                if fecha == anterior["fecha"]:
                    cuentas["repetidas"] += 1
                    if anterior.get("_anulada"):
                        continue  # ya estaba en conflicto: otra lectura del mismo instante no lo resuelve
                    if nivel is not None and anterior["nivel"] is not None and nivel != anterior["nivel"]:
                        if spec.repetidos_distintos != "anular":
                            raise spec.error(
                                f"{ruta.name} fila {n}: {nombre!r} a las {texto} repetido con otro valor "
                                f"({anterior['nivel']} y {nivel})"
                            )
                        cuentas["conflictos"] += 1
                        if len(cuentas["ejemplos_de_conflicto"]) < 20:
                            cuentas["ejemplos_de_conflicto"].append((fecha, nombre, anterior["nivel"], nivel))
                        pendiente[nombre] = {**anterior, "nivel": None, "_anulada": True}
                    elif anterior["nivel"] is None and nivel is not None:
                        pendiente[nombre] = fila  # el valor reemplaza al vacío
                    continue
                paso = 1 if fecha > anterior["fecha"] else -1
                if sentido.setdefault(nombre, paso) != paso:
                    raise spec.error(f"{ruta.name} fila {n}: {nombre!r} no viene ordenado por fecha")
                yield _emitir(anterior, cuentas)
            pendiente[nombre] = fila
    for fila in pendiente.values():
        yield _emitir(fila, cuentas)


def leer(
    spec: Especificacion,
    ruta: Path,
    *,
    desde: Any = None,
    hasta: Any = None,
    estacion: Optional[str] = None,
) -> dict:
    """Lee el CSV y devuelve las filas pedidas, de la más vieja a la más nueva.

    Se recorre el archivo entero (para validarlo) pero solo se guarda lo que cae en `[desde, hasta]` y, si
    se pide, en una `estacion`: sin filtros, un semestre ocupa cientos de MB; con ellos, solo lo elegido.
    `estaciones` trae la posición de cada una; `repetidas`, `sin_fecha`, `sin_dato` y `lecturas` son las
    cuentas del archivo entero.
    """
    inicio, fin = _a_fecha(desde, "desde", spec), _a_fecha(hasta, "hasta", spec)
    if inicio is not None and fin is not None and inicio > fin:
        raise spec.error(f"rango al revés: {inicio} es posterior a {fin}")
    if estacion is not None and spec.estaciones is not None and estacion not in spec.estaciones:
        raise spec.error(f"estación desconocida {estacion!r}; hay {sorted(spec.estaciones)}")
    cuentas: dict = {}
    filas: list[dict] = []
    posiciones: dict[str, tuple[float, float]] = {}
    for x in iterar(spec, ruta, cuentas):
        posiciones[x["estacion"]] = (x["lon"], x["lat"])
        if estacion is not None and x["estacion"] != estacion:
            continue
        d = x["fecha"].date()
        if (inicio is not None and d < inicio) or (fin is not None and d > fin):
            continue
        filas.append(x)
    if not cuentas["lecturas"]:
        raise spec.error(f"{Path(ruta).name}: archivo sin filas de datos")
    filas.sort(key=lambda x: (x["fecha"], x["estacion"]))
    return {"filas": filas, "estaciones": posiciones, **cuentas}


class _Acumulador:
    """Estadísticas por estación en memoria constante."""

    def __init__(self) -> None:
        self.por: dict[str, dict] = {}

    def sumar(self, x: dict) -> None:
        s = self.por.setdefault(
            x["estacion"],
            {"filas": 0, "sin_dato": 0, "ceros": 0, "negativos": 0, "min": None, "max": None, "desde": x["fecha"],
             "hasta": x["fecha"], "_ultima": None, "mayor_hueco_s": 0.0},
        )  # fmt: skip
        s["filas"] += 1
        s["desde"], s["hasta"] = min(s["desde"], x["fecha"]), max(s["hasta"], x["fecha"])
        if s["_ultima"] is not None:
            s["mayor_hueco_s"] = max(s["mayor_hueco_s"], abs((x["fecha"] - s["_ultima"]).total_seconds()))
        s["_ultima"] = x["fecha"]
        v = x["nivel"]
        if v is None:
            s["sin_dato"] += 1
            return
        s["ceros"] += v == 0  # aquí `v` nunca es None: el vacío ya salió arriba
        s["negativos"] += v < 0
        s["min"] = v if s["min"] is None else min(s["min"], v)
        s["max"] = v if s["max"] is None else max(s["max"], v)

    def cerrar(self) -> dict[str, dict]:
        salida = {}
        for nombre, s in sorted(self.por.items()):
            con_valor = s["filas"] - s["sin_dato"]
            salida[nombre] = {k: v for k, v in s.items() if not k.startswith("_")} | {
                "con_valor": con_valor,
                "fraccion_ceros": (s["ceros"] / con_valor) if con_valor else None,
                "solo_ceros": bool(con_valor) and s["ceros"] == con_valor,
                "constante": bool(con_valor) and s["min"] == s["max"],
            }
        return salida


def resumen(spec: Especificacion, filas: Any) -> dict:
    """Cobertura y estadísticas por estación de una lista de filas o de la salida de `leer()`."""
    lista = filas["filas"] if isinstance(filas, dict) and "filas" in filas else list(filas)
    if not lista:
        raise spec.error("resumen() necesita al menos una fila: la serie vino vacía")
    acc = _Acumulador()
    for x in sorted(lista, key=lambda x: x["fecha"]):
        acc.sumar(x)
    return _armar(acc.cerrar(), len(lista), {})


def resumen_archivo(spec: Especificacion, ruta: Path) -> dict:
    """Lo mismo que `resumen()` sobre un archivo, **sin guardar las filas**: sirve para un semestre entero."""
    cuentas: dict = {}
    acc = _Acumulador()
    for x in iterar(spec, ruta, cuentas):
        acc.sumar(x)
    if not cuentas["lecturas"]:
        raise spec.error(f"{Path(ruta).name}: archivo sin filas de datos")
    return _armar(acc.cerrar(), cuentas["lecturas"], cuentas)


def _armar(por: dict, filas: int, cuentas: dict) -> dict:
    return {
        "filas": filas,
        "desde": min(s["desde"] for s in por.values()),
        "hasta": max(s["hasta"] for s in por.values()),
        "estaciones": por,
        "solo_ceros": sorted(k for k, s in por.items() if s["solo_ceros"]),
        "constantes": sorted(k for k, s in por.items() if s["constante"]),
        "sin_valores": sorted(k for k, s in por.items() if s["con_valor"] == 0),
        "repetidas": cuentas.get("repetidas", 0),
        "conflictos": cuentas.get("conflictos", 0),
        "ejemplos_de_conflicto": cuentas.get("ejemplos_de_conflicto", []),
        "sin_fecha": cuentas.get("sin_fecha", 0),
    }


def ultimo_por_estacion(filas: Any) -> dict[str, dict]:
    """La última lectura **con valor** de cada estación. Cada una trae su fecha: una caída se ve en la fecha."""
    lista = filas["filas"] if isinstance(filas, dict) and "filas" in filas else list(filas)
    ultimos: dict[str, dict] = {}
    for x in sorted(lista, key=lambda x: x["fecha"]):
        if x["nivel"] is not None:
            ultimos[x["estacion"]] = x
    return ultimos


def cambio_reciente(spec: Especificacion, filas: Any, horas: float = 3.0) -> dict[str, dict]:
    """Cuánto cambió el nivel de cada estación respecto de **su propia** lectura de `horas` antes.

    Por estación con alguna lectura con valor: `ahora` (su última), `antes` (la última lectura con valor en
    la media hora anterior a `ahora - horas`, o `None`), `cambio` (`ahora - antes`, o `None`) y `horas_reales`
    (lo que separa de verdad las dos lecturas). No dice «sube», «baja» ni «alerta» y no compara una estación
    con otra. Sin lectura de referencia (un hueco, o una vista que no llega tan atrás) `antes`, `cambio` y
    `horas_reales` son `None`. Una estación sin ninguna lectura con valor no aparece.
    """
    if horas <= 0:
        raise spec.error(f"`horas` debe ser positivo, llegó {horas!r}")
    lista = filas["filas"] if isinstance(filas, dict) and "filas" in filas else list(filas)
    por: dict[str, list[dict]] = {}
    for x in sorted(lista, key=lambda x: x["fecha"]):
        if x["nivel"] is not None:
            por.setdefault(x["estacion"], []).append(x)
    salida = {}
    for nombre, lecturas in por.items():
        ahora = lecturas[-1]
        objetivo = ahora["fecha"] - timedelta(hours=horas)
        candidatas = [x for x in lecturas if objetivo - TOLERANCIA_REFERENCIA <= x["fecha"] <= objetivo]
        antes = candidatas[-1] if candidatas else None
        salida[nombre] = {
            "ahora": ahora,
            "antes": antes,
            "cambio": None if antes is None else ahora["nivel"] - antes["nivel"],
            "horas_reales": None if antes is None else (ahora["fecha"] - antes["fecha"]).total_seconds() / 3600,
        }
    return salida


def origen(spec: Especificacion) -> dict:
    """Quién publica el dataset y bajo qué licencia, para `sello(..., origen=origen())`. **Sale a la red.**"""
    return catalogo.origen(spec.dataset, base=ACCIONES)


def sello(
    spec: Especificacion,
    rol: str,
    ruta: Path,
    filas: Any = None,
    *,
    url: Optional[str] = None,
    origen: Optional[dict] = None,
) -> procedencia.Sello:
    """El sello de procedencia de una copia (`ultimas_24h` o `periodo`)."""
    if rol not in ("ultimas_24h", "periodo"):
        raise spec.error(f"rol desconocido {rol!r}; hay ultimas_24h y periodo")
    if url is None:
        v = recursos_vigentes(spec)
        url = v["ultimas_24h"]["url"] if rol == "ultimas_24h" else v["periodos"][-1]["url"]
    if filas is not None and not isinstance(filas, int):
        filas = len(filas)
    return procedencia.sello(f"{spec.titulo} ({rol})", ruta=Path(ruta), url=url, filas=filas, **(origen or {}))
