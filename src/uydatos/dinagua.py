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

El lector **rechaza en vez de arreglar** lo estructural: una sección que no es una lista, una estación sin
nombre, una lectura sin fecha o con una hora que no es hora, unidades distintas en una misma estación.

Uso:
    python -m uydatos.dinagua bajar datos/dinagua
    python -m uydatos.dinagua resumen datos/dinagua/datos.json "paso de los toros"
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import unicodedata
from datetime import date, time
from pathlib import Path
from typing import Any, Optional, Sequence

from uydatos import procedencia, red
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


def sello(ruta: Path, *, url: Optional[str] = None, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello("DINAGUA, Observatorio Hidrológico", ruta=Path(ruta), url=url, filas=filas)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.dinagua", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja datos.json y reservas.json a una carpeta (sale a la red)")
    b.add_argument("carpeta", type=Path)
    r = sub.add_parser("resumen", help="resume las estaciones de un datos.json")
    r.add_argument("archivo", type=Path)
    r.add_argument("texto", nargs="?", default="", help="parte del nombre de la estación")
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar_datos(args.carpeta / "datos.json"))
        print(descargar_reservas(args.carpeta / "reservas.json"))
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
