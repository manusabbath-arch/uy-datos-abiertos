"""Observatorio Hidrológico de DINAGUA: nivel y caudal de los ríos de todo el país, y las reservas de OSE.

La API que usa el visor (`ambiente.gub.uy/dinagua-obh/api`) junta estaciones de seis proveedores
(DINAGUA, CTM, UTE, ANA de Brasil, INA de Argentina y OSE, más `cessHQ` y `cessQ`, que la fuente no
explica). No tiene contrato publicado, ni esquema, ni historia: **cada estación trae unos 6 días**. Es la
única fuente que cubre los ríos Negro, Santa Lucía, Cuareim, Tacuarembó y Yí y los embalses, y eso es lo que
justifica leerla. Medido el 09/12/2026 sobre `/api/datos` (4,3 MB, 662 series de nivel y 371 de caudal) y
`/api/reservas` (36 filas):

1. **Una estación no es una serie, son varias.** Cada estación llega partida en trozos de un día (25
   lecturas de 00:00 a 00:00), y el mismo trozo cubre la medianoche de los dos días. 662 series de nivel
   son **106 estaciones**: sin fusionar, un recuento por serie multiplica por seis y una «última lectura»
   toma el trozo equivocado. Se fusionan por `(proveedor, locationId, nombre)` y se ordenan por instante.
2. **Los trozos se repiten y no siempre coinciden.** 803 lecturas aparecen en dos trozos; **3 con valor
   distinto**, todas del proveedor `cessQ` (1,22 contra 1,24 m³/s a las 10:00 del 04/12). La fuente no dice
   cuál vale; se toma el trozo posterior como la corrección, gana el último y la cuenta va en `conflictos`.
3. **`-999.0` es «sin dato», no un valor.** `/api/reservas` lo trae como último punto de cada serie del
   día en curso (Paso Severino, 09/12: `-999.0` junto a `36`). Sumarlo o graficarlo da un embalse a -999 m.
   Se devuelve `None` y se cuenta (`sin_dato`).
4. **Los niveles no son comparables entre estaciones.** La unidad es `m` en las 662 series, pero el cero
   cambia: hay mínimos de -2,41 y máximos de 478,15 m. Es una cota de escala o de embalse según quién
   publica. Comparar la altura de dos estaciones, o de dos proveedores, no dice cuál está más alta.
5. **Ninguna estación se llama «río Negro».** Se llaman «PASO DE LOS TOROS (RHT)» o «SARANDI DEL YI (RHT)»; el
   río no es un campo. Buscar por río es buscar por nombre de lugar o por coordenadas (`cerca_de`).
6. **La hora no está declarada** (`time`, cada 15 minutos a cada hora según el proveedor). Se devuelve tal
   cual la publica la fuente: el lector no la convierte ni dice si es local.
7. **`value` llega como texto y `flag` es siempre `'0'`** en nivel y caudal: el lector no le da significado
   al flag. Un valor que no se lee como número es `None` y se cuenta (`ilegibles`).
8. **La API tiene otras secciones** (`estadoHidrologicoEstaciones`, `escorrentia`, `cuencas`) **que este
   lector no lee**: su `ultima_fecha` es de 2025 para un mes de 2026 y no declaran qué significa cada
   categoría. Leerlas sería inventar su semántica.

9. **La ventana rueda: lo que no se copia se pierde.** Cada descarga trae unos 6 días y no hay historia. Por eso
   `acumular` guarda en un solo archivo lo que ya se vio y no se repite, y `serie` lo lee de vuelta: la serie que
   crece es la de este acumulador, no la de la fuente. Una lectura que llega distinta para un instante que ya estaba
   **también se actualiza** (el posterior es la corrección, como al fusionar los trozos) y queda anotada en la tabla
   `revisiones`, con lo que decía antes: un cambio de la fuente no se borra, se declara. Los días sin ninguna
   lectura entre la primera y la última van en `huecos`: no se rellenan.

**Reservas de OSE: cada fuente cubre otra cosa.** `/api/reservas` de esta API es la lectura **en vivo**, de una
ventana corta de unos 6 días por estación; `leer_reservas` no tiene historia. Para la **historia diaria** de las
reservas del Sistema Metropolitano —Paso Severino desde 2012, Canelón Grande y el total metropolitano desde 2022—
está `uydatos.ose_reservas`, que lee el dataset del catálogo nacional. Una no reemplaza a la otra.

El lector **rechaza en vez de arreglar** lo estructural: una sección que no es una lista, una estación sin
nombre, una lectura sin fecha o con una hora que no es hora, unidades distintas en una misma estación.

Uso:
    python -m uydatos.dinagua bajar datos/dinagua
    python -m uydatos.dinagua resumen datos/dinagua/datos.json "paso de los toros"
    python -m uydatos.dinagua capturar datos/serie
    python -m uydatos.dinagua serie datos/serie "paso de los toros"
"""

from __future__ import annotations

import argparse
import json
import math
import sqlite3
import sys
import unicodedata
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any, Optional, Sequence

from uydatos import procedencia, red, registro
from uydatos.errores import DatosInvalidos
from uydatos.salto_grande import distancia_km

BASE = "https://www.ambiente.gub.uy/dinagua-obh/api"
URL_DATOS = f"{BASE}/datos"
URL_RESERVAS = f"{BASE}/reservas"
SIN_DATO = -999.0

#: Sección de la API -> variable que devuelve este lector.
SECCIONES = {"nivelRio": "nivel", "caudales": "caudal"}
#: Unidad que declara la propia API para cada variable: si llega otra, se rechaza.
UNIDADES = {"nivel": "m", "caudal": "m3/s"}


class DinaguaInvalido(DatosInvalidos):
    """La respuesta de la API no tiene la forma que el lector exige."""


def _numero(texto: Any) -> Optional[float]:
    try:
        v = float(texto)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None  # NaN e Infinity no son una medición


def _cargar(ruta: Path) -> Any:
    ruta = Path(ruta)
    crudo = ruta.read_bytes()
    try:
        return json.loads(crudo.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise DinaguaInvalido(f"{ruta.name}: no es JSON (empieza con {crudo[:60]!r})") from None


def _lectura(ev: Any, donde: str) -> tuple[dict, bool, bool]:
    """`(lectura, es_sin_dato, es_ilegible)`; rechaza una lectura sin fecha u hora válidas."""
    if not isinstance(ev, dict):
        raise DinaguaInvalido(f"{donde}: una lectura no es un objeto ({type(ev).__name__})")
    try:
        fecha = date.fromisoformat(str(ev["date"]))
        hora = time.fromisoformat(str(ev["time"]))
    except (KeyError, ValueError):
        raise DinaguaInvalido(
            f"{donde}: lectura sin fecha u hora válidas ({ev.get('date')!r} {ev.get('time')!r})"
        ) from None
    if hora.second or hora.microsecond:
        raise DinaguaInvalido(f"{donde}: la hora {ev['time']!r} trae segundos y la lectura se fusiona por minuto")
    valor = _numero(ev.get("value"))
    sin_dato = valor == SIN_DATO
    ilegible = valor is None
    return (
        {
            "fecha": fecha.isoformat(),
            "hora": hora.strftime("%H:%M"),
            "valor": None if sin_dato or ilegible else valor,
            "flag": str(ev.get("flag", "")),
        },
        sin_dato,
        ilegible,
    )


def leer_datos(ruta: Path) -> dict:
    """Las estaciones de nivel y de caudal, fusionadas: `{"nivel": [...], "caudal": [...], ...contadores}`.

    Cada estación trae `proveedor`, `id`, `nombre`, `lat`, `lon`, `unidad` y `lecturas` ordenadas por
    `(fecha, hora)`, sin repetir. Los contadores (`conflictos`, `sin_dato`, `ilegibles`, `series`) dicen lo que
    se fusionó o se anuló: no se descarta nada en silencio.
    """
    datos = _cargar(ruta)
    nombre = Path(ruta).name
    if not isinstance(datos, dict):
        raise DinaguaInvalido(f"{nombre}: se esperaba un objeto y llegó {type(datos).__name__}")
    salida: dict[str, Any] = {"conflictos": 0, "sin_dato": 0, "ilegibles": 0, "series": 0}
    for seccion, variable in SECCIONES.items():
        series = datos.get(seccion)
        if not isinstance(series, list):
            raise DinaguaInvalido(f"{nombre}: falta la sección `{seccion}` o no es una lista")
        estaciones: dict[tuple, dict] = {}
        for n, s in enumerate(series, 1):
            donde = f"{nombre} {seccion}[{n}]"
            est = s.get("estacion") if isinstance(s, dict) else None
            if (
                not isinstance(est, dict)
                or not isinstance(est.get("stationName"), str)
                or not est["stationName"].strip()
            ):
                raise DinaguaInvalido(f"{donde}: serie sin `estacion.stationName`")
            if not isinstance(s.get("events"), list):
                raise DinaguaInvalido(f"{donde}: `events` no es una lista")
            unidad = str(s.get("units") or "")
            if unidad != UNIDADES[variable]:
                raise DinaguaInvalido(
                    f"{donde}: unidad {unidad!r} y se esperaba {UNIDADES[variable]!r} para {variable}"
                )
            clave = (str(s.get("proveedor") or ""), str(s.get("locationId") or ""), est["stationName"].strip())
            destino = estaciones.setdefault(
                clave,
                {
                    "proveedor": clave[0],
                    "id": clave[1],
                    "nombre": clave[2],
                    "lat": _numero(est.get("lat")),
                    "lon": _numero(est.get("lon")),
                    "unidad": unidad,
                    "_por_instante": {},
                },
            )
            salida["series"] += 1
            for ev in s["events"]:
                lectura, sin_dato, ilegible = _lectura(ev, donde)
                salida["sin_dato"] += sin_dato
                salida["ilegibles"] += ilegible and not sin_dato
                instante = (lectura["fecha"], lectura["hora"])
                previa = destino["_por_instante"].get(instante)
                if previa is not None and previa["valor"] != lectura["valor"]:
                    salida["conflictos"] += 1  # la fuente no dice cuál vale: se toma el trozo posterior
                destino["_por_instante"][instante] = lectura
        lista = []
        for est in estaciones.values():
            por_instante = est.pop("_por_instante")
            est["lecturas"] = [por_instante[k] for k in sorted(por_instante)]
            lista.append(est)
        salida[variable] = sorted(lista, key=lambda e: (e["nombre"], e["proveedor"]))
    return salida


def leer_reservas(ruta: Path) -> list[dict]:
    """Las reservas de OSE: `[{id, nombre, parametros: {param: [{fecha, valor}]}}]`, con `-999.0` como `None`.

    Los parámetros (`H.obs`, `V.cal`, `V.val`) los publica la fuente sin unidad ni definición: `H.obs` calza con
    una cota en metros (36,0 en Paso Severino) y los volúmenes con metros cúbicos, pero eso no está declarado y el
    lector no lo afirma.
    """
    datos = _cargar(ruta)
    nombre = Path(ruta).name
    if not isinstance(datos, list):
        raise DinaguaInvalido(f"{nombre}: se esperaba una lista de filas y llegó {type(datos).__name__}")
    por_id: dict[str, dict] = {}
    for n, fila in enumerate(datos, 1):
        if not isinstance(fila, dict) or not all(c in fila for c in ("id", "param", "fecha", "valor", "nombre")):
            raise DinaguaInvalido(f"{nombre}: fila {n} sin id, param, fecha, valor o nombre")
        try:
            fecha = date.fromisoformat(str(fila["fecha"]))
        except ValueError:
            raise DinaguaInvalido(f"{nombre}: fila {n}, fecha {fila['fecha']!r} no es AAAA-MM-DD") from None
        valor = _numero(fila["valor"])
        res = por_id.setdefault(
            str(fila["id"]), {"id": str(fila["id"]), "nombre": str(fila["nombre"]).strip(), "parametros": {}}
        )
        res["parametros"].setdefault(str(fila["param"]), []).append(
            {"fecha": fecha.isoformat(), "valor": None if valor is None or valor == SIN_DATO else valor}
        )
    for res in por_id.values():
        for serie in res["parametros"].values():
            serie.sort(key=lambda p: p["fecha"])
    return sorted(por_id.values(), key=lambda r: r["id"])


def _sin_tildes(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()


def buscar(estaciones: Sequence[dict], texto: str) -> list[dict]:
    """Las estaciones cuyo nombre contiene `texto`, sin importar tildes ni mayúsculas."""
    pedido = _sin_tildes(texto).strip()
    return [e for e in estaciones if pedido in _sin_tildes(e["nombre"])]


def cerca_de(estaciones: Sequence[dict], lat: float, lon: float, cantidad: int = 5) -> list[tuple[dict, float]]:
    """Las `cantidad` estaciones más cercanas a un punto, con su distancia en km. Sin coordenadas, no entran."""
    if not (math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180):
        raise DinaguaInvalido(f"({lat}, {lon}) no son coordenadas geográficas válidas")
    con_punto = [e for e in estaciones if e["lat"] is not None and e["lon"] is not None]
    cerca = sorted(((e, distancia_km(lat, lon, e["lat"], e["lon"])) for e in con_punto), key=lambda p: p[1])
    return cerca[:cantidad]


def resumen(estacion: dict) -> dict:
    """La ventana de una estación: cuántas lecturas, cuántas con valor, la última, el mínimo y el máximo."""
    con_valor = [x for x in estacion["lecturas"] if x["valor"] is not None]
    return {
        "lecturas": len(estacion["lecturas"]),
        "con_valor": len(con_valor),
        "desde": estacion["lecturas"][0]["fecha"] if estacion["lecturas"] else None,
        "hasta": estacion["lecturas"][-1]["fecha"] if estacion["lecturas"] else None,
        "ultima": con_valor[-1] if con_valor else None,
        "minimo": min((x["valor"] for x in con_valor), default=None),
        "maximo": max((x["valor"] for x in con_valor), default=None),
    }


def descargar_datos(destino: Path) -> Path:
    """Baja `/api/datos` (unos 4 MB). **Sale a la red.**"""
    return red.bajar(URL_DATOS, destino)


def descargar_reservas(destino: Path) -> Path:
    """Baja `/api/reservas`. **Sale a la red.**"""
    return red.bajar(URL_RESERVAS, destino)


# --- la serie propia: la ventana de 6 días no es historia ----------------------------------------------

#: El acumulador es un SQLite (stdlib): una fila por lectura, así el archivo crece con el dato y no se reescribe
#: entero cada día. Medido el 09/12/2026 sobre seis días (44.854 lecturas): 6,2 MB con la tabla normal, 2,4 MB con
#: `WITHOUT ROWID` y el instante como entero (`AAAAMMDDHHMM`), que es la forma elegida. Un año son ~165 MB.
SERIE = "serie.db"
_ESQUEMA = """
CREATE TABLE IF NOT EXISTS estaciones (
    clave TEXT PRIMARY KEY, variable TEXT NOT NULL, proveedor TEXT NOT NULL, id TEXT NOT NULL,
    nombre TEXT NOT NULL, lat REAL, lon REAL, unidad TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS lecturas (
    clave TEXT NOT NULL, instante INTEGER NOT NULL, valor REAL, flag TEXT, PRIMARY KEY (clave, instante))
    WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS revisiones (
    clave TEXT NOT NULL, instante INTEGER NOT NULL, antes REAL, ahora REAL, captura TEXT NOT NULL,
    PRIMARY KEY (clave, instante, captura)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS capturas (
    id INTEGER PRIMARY KEY AUTOINCREMENT, captura TEXT NOT NULL, nuevas INTEGER NOT NULL,
    revisadas INTEGER NOT NULL, estaciones INTEGER NOT NULL, desde TEXT, hasta TEXT);
"""


def _conectar(directorio: Path) -> sqlite3.Connection:
    directorio = Path(directorio)
    directorio.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(directorio / SERIE)
    con.execute("PRAGMA journal_mode=WAL")  # una lectura no espera a la captura
    con.executescript(_ESQUEMA)
    return con


def _instante(fecha: str, hora: str) -> int:
    """`AAAAMMDDHHMM` como entero: la forma más chica de guardar un instante (medido: 56 contra 128 bytes por fila)."""
    return int(fecha.replace("-", "") + hora.replace(":", ""))


def _iso(instante: int) -> str:
    """`AAAAMMDDHHMM` de vuelta a `AAAA-MM-DD HH:MM`."""
    s = f"{instante:012d}"
    return f"{s[:4]}-{s[4:6]}-{s[6:8]} {s[8:10]}:{s[10:12]}"


def _clave_estacion(variable: str, e: dict) -> str:
    """La identidad de una estación, que no cambia entre capturas: variable, proveedor, id y nombre."""
    return f"{variable}|{e['proveedor']}|{e['id']}|{e['nombre']}"


def acumular(directorio: Path, datos: dict, *, cuando: Optional[datetime] = None) -> dict:
    """Suma a la serie de `directorio` lo que trae una copia de `/api/datos` y devuelve qué agregó.

    Cada lectura se guarda una vez; una que llega con otro valor para un instante ya guardado reemplaza al anterior
    (el posterior es la corrección, como al fusionar los trozos) y queda en la tabla `revisiones` con lo que decía
    antes: un cambio de la fuente se declara, no se borra. No se pierde nada de lo que ya estaba.
    """
    cuando = cuando or datetime.now()
    captura = cuando.isoformat(timespec="seconds")
    nuevas = revisadas = 0
    estaciones = 0
    extremos: list[str] = []
    con = _conectar(directorio)
    try:
        with con:  # una transacción: o entra la captura entera o no entra
            for variable in SECCIONES.values():
                for e in datos[variable]:
                    clave = _clave_estacion(variable, e)
                    estaciones += 1
                    (unidad,) = con.execute("SELECT unidad FROM estaciones WHERE clave = ?", (clave,)).fetchone() or (
                        e["unidad"],
                    )
                    if unidad != e["unidad"]:
                        raise DinaguaInvalido(f"{e['nombre']}: la unidad cambió de {unidad!r} a {e['unidad']!r}")
                    con.execute(
                        "INSERT INTO estaciones (clave, variable, proveedor, id, nombre, lat, lon, unidad) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(clave) DO UPDATE SET "
                        "lat = excluded.lat, lon = excluded.lon, unidad = excluded.unidad",
                        (clave, variable, e["proveedor"], e["id"], e["nombre"], e["lat"], e["lon"], e["unidad"]),
                    )
                    previas = dict(con.execute("SELECT instante, valor FROM lecturas WHERE clave = ?", (clave,)))
                    for x in e["lecturas"]:
                        instante = _instante(x["fecha"], x["hora"])
                        extremos.append(instante)
                        if instante not in previas:
                            con.execute(
                                "INSERT INTO lecturas (clave, instante, valor, flag) VALUES (?, ?, ?, ?)",
                                (clave, instante, x["valor"], x["flag"]),
                            )
                            nuevas += 1
                        elif previas[instante] != x["valor"]:
                            con.execute(
                                "INSERT INTO revisiones (clave, instante, antes, ahora, captura) "
                                "VALUES (?, ?, ?, ?, ?)",
                                (clave, instante, previas[instante], x["valor"], captura),
                            )
                            con.execute(
                                "UPDATE lecturas SET valor = ?, flag = ? WHERE clave = ? AND instante = ?",
                                (x["valor"], x["flag"], clave, instante),
                            )
                            revisadas += 1
            resumen_ = {
                "captura": captura,
                "nuevas": nuevas,
                "revisadas": revisadas,
                "estaciones": estaciones,
                "desde": _iso(min(extremos)) if extremos else None,
                "hasta": _iso(max(extremos)) if extremos else None,
            }
            con.execute(
                "INSERT INTO capturas (captura, nuevas, revisadas, estaciones, desde, hasta) VALUES (?, ?, ?, ?, ?, ?)",
                (captura, nuevas, revisadas, estaciones, resumen_["desde"], resumen_["hasta"]),
            )
    finally:
        con.close()
    return resumen_


def _literal_like(texto: str) -> str:
    return texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def serie(directorio: Path, texto: str = "", *, variable: str = "", proveedor: str = "") -> dict:
    """La serie acumulada de una estación (clave exacta o la primera que contenga `texto` en el nombre).

    `variable` (`nivel` o `caudal`) y `proveedor` acotan la búsqueda por nombre.

    Trae las `lecturas` ordenadas, las `revisiones` que anotó el acumulador y `huecos`: los días sin ninguna
    lectura entre la primera y la última, que no se rellenan. Sin `texto`, solo cuántas estaciones hay.
    """
    con = _conectar(directorio)
    try:
        total = con.execute("SELECT COUNT(*) FROM estaciones").fetchone()[0]
        if not total:
            raise DinaguaInvalido(f"{Path(directorio) / SERIE}: la serie está vacía: correr `capturar` primero")
        if not texto.strip():
            (ultima,) = con.execute("SELECT MAX(captura) FROM capturas").fetchone()
            return {
                "capturas": con.execute("SELECT COUNT(*) FROM capturas").fetchone()[0],
                "estaciones": total,
                "actualizado": ultima,
            }
        fila = con.execute(
            "SELECT clave, proveedor, id, nombre, unidad FROM estaciones WHERE clave = ?", (texto,)
        ).fetchone()
        if fila is None:
            # `%` y `_` del texto son literales, no comodines; `variable` y `proveedor` desempatan una estación
            # que figura como nivel y como caudal, o con el mismo nombre en dos proveedores.
            filtros, params = ["nombre LIKE ? ESCAPE '\\'"], [f"%{_literal_like(texto)}%"]
            if variable:
                filtros.append("variable = ?")
                params.append(variable)
            if proveedor:
                filtros.append("proveedor = ? COLLATE NOCASE")
                params.append(proveedor)
            fila = con.execute(
                "SELECT clave, proveedor, id, nombre, unidad FROM estaciones WHERE "
                + " AND ".join(filtros)
                + " ORDER BY nombre, proveedor LIMIT 1",
                params,
            ).fetchone()
        if fila is None:
            nombres = [n for (n,) in con.execute("SELECT nombre FROM estaciones ORDER BY nombre LIMIT 8")]
            raise DinaguaInvalido(
                f"{texto!r} no coincide con ninguna estación de la serie. Algunas: {', '.join(nombres)}"
            )
        clave, prov, ident, nombre, unidad = fila
        lecturas = [
            {"fecha": _iso(i)[:10], "hora": _iso(i)[11:], "valor": v, "flag": f}
            for i, v, f in con.execute(
                "SELECT instante, valor, flag FROM lecturas WHERE clave = ? ORDER BY instante", (clave,)
            )
        ]
        revisiones = [
            {"instante": _iso(i), "antes": a, "ahora": n, "captura": c}
            for i, a, n, c in con.execute(
                "SELECT instante, antes, ahora, captura FROM revisiones WHERE clave = ? ORDER BY instante", (clave,)
            )
        ]
        (ultima,) = con.execute("SELECT MAX(captura) FROM capturas").fetchone()
    finally:
        con.close()
    dias = {x["fecha"] for x in lecturas if x["valor"] is not None}
    huecos: list[str] = []
    if dias:
        desde, hasta = date.fromisoformat(min(dias)), date.fromisoformat(max(dias))
        huecos = [
            (desde + timedelta(days=n)).isoformat()
            for n in range((hasta - desde).days + 1)
            if (desde + timedelta(days=n)).isoformat() not in dias
        ]
    return {
        "actualizado": ultima,
        "variable": clave.split("|", 1)[0],
        "proveedor": prov,
        "id": ident,
        "nombre": nombre,
        "unidad": unidad,
        "lecturas": lecturas,
        "revisiones": revisiones,
        "dias_con_lectura": len(dias),
        "huecos": huecos,
    }


def capturar(directorio: Path, *, cuando: Optional[datetime] = None) -> dict:
    """Baja `/api/datos` a `directorio` y lo suma a la serie. **Sale a la red.** Es lo que corre a diario."""
    directorio = Path(directorio)
    copia = descargar_datos(directorio / "ultima" / "datos.json")
    return {**acumular(directorio, leer_datos(copia), cuando=cuando), "copia": str(copia)}


def sello(ruta: Path, *, url: Optional[str] = None, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello("DINAGUA, Observatorio Hidrológico", ruta=Path(ruta), url=url, filas=filas)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.dinagua", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja datos.json y reservas.json a una carpeta (sale a la red)")
    b.add_argument("carpeta", type=Path)
    c = sub.add_parser("capturar", help="baja datos.json y lo suma a la serie de una carpeta (sale a la red)")
    c.add_argument("carpeta", type=Path)
    s = sub.add_parser("serie", help="la serie acumulada de una estación (sin texto: cuántas hay)")
    s.add_argument("carpeta", type=Path)
    s.add_argument("texto", nargs="?", default="")
    r = sub.add_parser("resumen", help="resume las estaciones de un datos.json")
    r.add_argument("archivo", type=Path)
    r.add_argument("texto", nargs="?", default="", help="parte del nombre de la estación")
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar_datos(args.carpeta / "datos.json"))
        print(descargar_reservas(args.carpeta / "reservas.json"))
        return 0
    if args.orden == "capturar":
        try:
            r = capturar(args.carpeta)
        except (DinaguaInvalido, OSError) as e:
            print(f"rechazado: {e}", file=sys.stderr)
            return 1
        print(
            f"captura {r['captura']}: {r['nuevas']} nuevas, {r['revisadas']} revisadas, "
            f"{r['estaciones']} estaciones, {r['desde']} a {r['hasta']}"
        )
        return 0
    if args.orden == "serie":
        try:
            d = serie(args.carpeta, args.texto)
        except (DinaguaInvalido, OSError) as e:
            print(f"rechazado: {e}", file=sys.stderr)
            return 1
        if "nombre" not in d:
            print(f"# {d['estaciones']} estaciones, actualizada {d['actualizado']}")
            return 0
        cabecera = f"# {d['nombre']} ({d['proveedor']}, {d['unidad']})"
        print(f"{cabecera}: {len(d['lecturas'])} lecturas, {d['dias_con_lectura']} días")
        if d["huecos"]:
            resto = "..." if len(d["huecos"]) > 10 else ""
            print(f"# huecos ({len(d['huecos'])} días): {', '.join(d['huecos'][:10])}{resto}")
        for x in d["lecturas"][-10:]:
            print(x["fecha"], x["hora"], x["valor"], d["unidad"])
        return 0
    try:
        datos = leer_datos(args.archivo)
    except DinaguaInvalido as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    print(
        f"{len(datos['nivel'])} de nivel, {len(datos['caudal'])} de caudal; {datos['series']} series, "
        f"{datos['conflictos']} conflictos, {datos['sin_dato']} sin dato, {datos['ilegibles']} ilegibles"
    )
    for variable in ("nivel", "caudal"):
        for e in buscar(datos[variable], args.texto) if args.texto else datos[variable][:5]:
            u = resumen(e)["ultima"]
            valor, cuando = (u["valor"], u["fecha"]) if u else (None, "-")
            print(f"  {variable:6} {e['proveedor']:8} {e['nombre']}: {valor} {e['unidad']} ({cuando})")
    return 0


if __name__ == "__main__":
    sys.exit(main())


REGISTRO: registro.Fuente = {
    "lector": "dinagua",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-09",
    "trampa": (
        "Cada estación llega partida en trozos de un día que se repiten (3 de 803 lecturas con valor "
        "distinto), el -999.0 es sin dato, y la altura no es comparable entre estaciones: el cero cambia."
    ),
}

# medir_desde_uruguay(d) conserva la medición de antes: el registro no la ve (no entra al CI),
# se corre a mano desde una conexión uruguaya.
SIN_VERIFICAR = (
    "la API del Observatorio Hidrológico (ambiente.gub.uy) responde 403 Forbidden desde esta "
    "red (medido el 20/12/2026): no se verifica hasta tener acceso a ese host"
)


def medir_desde_uruguay(d: Path) -> dict:
    """Las estaciones de nivel: una respuesta sin ninguna no es una fuente sana, y se mide sobre lo fusionado.

    Cuenta estaciones y no series: 662 series de nivel son 106 estaciones, y si el lector dejara de fusionar el
    número se multiplicaría por seis sin que ningún campo cambiara de nombre."""
    ruta = descargar_datos(d / "datos.json")
    datos = leer_datos(ruta)
    return {
        "ruta": ruta,
        **registro.forma([{"nombre": e["nombre"], "proveedor": e["proveedor"]} for e in datos["nivel"]]),
    }
