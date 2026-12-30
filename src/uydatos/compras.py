"""Compras del Estado (ARCE), en el estándar internacional OCDS 1.1: qué compró cada organismo.

La ARCE publica un archivo por año (2002 en adelante) en el catálogo de datos abiertos, con un JSON
por mes de llamados (`l-MM-AAAA.json`) y de adjudicaciones (`a-MM-AAAA.json`). Este módulo lee las
adjudicaciones. La medición completa está en `docs/2026-10-10-datos-civicos.md`.

Las trampas, medidas el 10/10/2026 sobre 2024 y 2025
---------------------------------------------------
1. **El catálogo lo declara JSON y es un ZIP.** Un archivo que no es ZIP se rechaza.
2. **La estructura del ZIP cambia entre años**: en 2025 los JSON están en una carpeta `2025/`, en
   2024 sueltos. Buscar `/a-` en la ruta lee 2025 y en 2024 da cero compras sin error. Los archivos
   se eligen por su nombre base.
3. **El importe es el precio unitario, no el total**: el total es cantidad × precio, y 222.616 ítems
   de 2025 tienen cantidad distinta de 1. Ninguna adjudicación trae un total; los únicos totales
   del archivo son los montos **estimados** de los llamados.
4. **El total del año está dominado por registros imposibles.** Un solo ítem de UTE («colocación de
   alambrado de ley 7 hilos», 850.000 × 461.611) es el **77%** de lo adjudicado en pesos en 2024;
   otro («suministro, obra civil, montaje…», 798.848,2 × 88.760,8) el **53%** en 2025. Hay ítems con
   el monto en la cantidad y precio 1, y unidades «%». No se corrigen ni se descartan —no se sabe cuál
   es el valor real—: `resumen()` devuelve siempre los mayores ítems con su peso y su `ocid`, y la
   concentración. **Un total de este archivo no se cita sin mirarlos.**
5. **El archivo de adjudicaciones trae también llamados (1.005 en 2025) y anulaciones (3.146).**
   No son compras. Las anulaciones **no** apuntan a una adjudicación publicada (ninguna comparte
   `ocid` con una, ni en 2024 ni en 2025): son procedimientos que terminaron sin adjudicar.
6. **Las adjudicaciones tienen estado**: solo las `active` son gasto. En 2025 hay además 3
   `cancelled`, 5 `unsuccessful` y 8 `pending` (de 140.144 adjudicaciones, 140.128 activas; medido el
   14/10/2026 sobre el archivo bajado el 11/10). La primera versión de esta nota decía 360 y 110 para
   las dos primeras y no se pudo reproducir: la cifra que vale es la medida sobre el archivo.
7. **Las monedas están mezcladas**: pesos, dólares, euros, Unidades Indexadas (`UYI`), reales,
   francos suizos, rands, y 11.221 ítems de 2025 sin moneda. Cada moneda se suma aparte;
   `convertir()` las lleva a pesos con una cotización que le da quien llama.
8. **Hay adjudicaciones sin el campo `buyer`**: el comprador sale de `parties`. Algunas no lo traen
   en ningún lugar (96 en 2024, 53 en 2025) y otras no traen proveedor (4.151 en 2025): se leen, se
   suman y se cuentan aparte, en vez de rechazar el año entero por unos registros.
9. **La modalidad (compra directa, licitación…) no está en la adjudicación sino en el llamado**, y
   la mayoría de las adjudicaciones no tiene llamado en el archivo: sin modalidad quedan 92.246 de
   140.128 activas en 2025 (65,8 %) y 114.036 de 165.915 en 2024 (68,7 %); medido el 2026-11-27.
   Solo 2.281 de los procedimientos de 2025 sin llamado lo tienen en el archivo de 2024. Que falte el
   llamado **no prueba** que sea compra directa: `modalidad` es `None` y `resumen()` las cuenta en
   `sin_modalidad`. Un «X % fue compra directa» calculado con este archivo omite dos tercios.
10. **El mismo producto se compra en unidades distintas y a veces mal declaradas.** «Guantes de
   látex descartable no estéril» (catálogo 37021, 2025) aparece por UNIDAD (mediana $1,13, 72
   ítems) y por CAJA (mediana $113, 63 ítems), con una «caja» a $0,14; hay precios 0, ítems sin
   moneda y unidades «-----». `precios_de_referencia()` no mezcla unidades ni monedas, excluye
   con motivo lo que no tiene precio comparable y señala (sin borrar) los precios que se alejan
   diez veces de la mediana de su grupo. Medido el 2026-11-28.

Sobre los proveedores: las adjudicaciones traen nombre e identificación de cada proveedor, que puede
ser una persona física. Este módulo los devuelve como los publica la ARCE; qué se expone de una
persona física es una decisión de quien los use.

Uso:
    python -m uydatos.compras bajar 2025 datos/compras2025.zip
    python -m uydatos.compras resumen datos/compras2025.zip --buscar ambulancia
    python -m uydatos.compras resumen datos/compras2025.zip --formato csv
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import unicodedata
import zipfile
import zlib
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path
from typing import Callable, Iterable, Iterator, Optional, Sequence

from uydatos import catalogo, errores, procedencia, red, registro, salida
from uydatos.errores import DatosInvalidos

DATASET = "arce-datos-historicos-de-compras"
_ADJUDICACIONES = re.compile(r"^a-(\d{2})-(\d{4})\.json$")
_LLAMADOS = re.compile(r"^l-(\d{2})-(\d{4})\.json$")

# Código ISO de la moneda en OCDS -> código de la cotización del BCU (consultado en awsbcumonedas el
# 10/10/2026). Dólar y real: el billete, que es la serie que usa el resto del paquete; qué cotización
# corresponde para valuar un contrato no lo decide este módulo.
BCU_POR_MONEDA = {
    "USD": 2225,
    "EUR": 1111,
    "BRL": 1001,
    "UYI": 9800,
    "CHF": 5900,
    "ZAR": 1620,
}


class ComprasInvalido(DatosInvalidos):
    """El archivo no cumple el contrato de la ARCE."""


def _sin_tildes(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode().upper().strip()


def _numero(valor, donde: str) -> float:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ComprasInvalido(f"{donde}: {valor!r} no es un número")
    return float(valor)


def _comprador(r: dict) -> Optional[dict]:
    """El comprador, de `buyer` o de `parties`. Algunas adjudicaciones solo traen al proveedor (96 en
    2024, 53 en 2025): devuelven None y `resumen()` las cuenta."""
    b = r.get("buyer") or next((p for p in r.get("parties", []) if "buyer" in (p.get("roles") or [])), None)
    return {"id": str(b.get("id", "")), "nombre": str(b.get("name", "")).strip()} if b else None


def _items(award: dict, donde: str) -> tuple[list[dict], dict[str, float], float]:
    items, importes, sin_moneda = [], defaultdict(float), 0.0
    for it in award.get("items") or []:
        valor = (it.get("unit") or {}).get("value") or {}
        cantidad = _numero(it.get("quantity", 1), f"{donde} cantidad")
        precio = _numero(valor.get("amount", 0), f"{donde} precio")
        moneda = valor.get("currency")
        clas = it.get("classification") or {}
        importe = round(cantidad * precio, 2)
        items.append(
            {
                "descripcion": str(clas.get("description") or "").strip(),
                "catalogo": str(clas.get("id") or ""),
                "esquema": str(clas.get("scheme") or ""),
                "unidad": str((it.get("unit") or {}).get("name") or "").strip(),
                "cantidad": cantidad,
                "precio_unitario": precio,
                "moneda": moneda,
                "importe": importe,
            }
        )
        if moneda:
            importes[moneda] += importe
        else:
            sin_moneda += importe
    return items, {m: round(v, 2) for m, v in importes.items()}, round(sin_moneda, 2)


def _fecha_iso(valor: object) -> Optional[date]:
    """Una fecha ISO 8601 del archivo (`2025-01-21T00:00:00Z`) o None si falta o no se puede leer.

    El OCDS no obliga a que `awards[].date` esté: en los archivos de la ARCE aparece en la mayoría
    de las adjudicaciones y en algunas no. Un valor ilegible tampoco es motivo para rechazar el
    archivo entero: se pierde ese dato y la fecha de publicación sigue estando.
    """
    if not valor:
        return None
    try:
        return datetime.fromisoformat(str(valor).replace("Z", "+00:00")).date()
    except ValueError:
        return None


def leer_adjudicaciones(ruta: Path) -> list[dict]:
    """Las adjudicaciones de un archivo anual. Una por proveedor adjudicado: `ocid`, `fecha`
    (la del registro publicado), `fecha_adjudicacion` (la del award, o None si el archivo no la
    trae), `comprador`, `proveedor` (o None), `estado`, `modalidad` (del llamado, o None si el
    archivo no trae llamado para ese `ocid`), `items`, `importes` (por moneda) y `sin_moneda`.

    Las dos fechas no son lo mismo y no siempre coinciden: medido el 09/12/2026, cinco ambulancias
    del Comando General del Ejército se adjudicaron el 21/01/2025 y su registro se publicó el
    27/02/2025. Para convertir un importe con la cotización del día conviene `fecha_adjudicacion`
    cuando está; quien compare series por fecha de publicación sigue usando `fecha`.

    Saltea los llamados y las anulaciones, que no son compras. Devuelve todas las adjudicaciones
    con su estado: `resumen()` suma solo las activas.
    """
    return list(iterar_adjudicaciones(ruta))


def iterar_adjudicaciones(ruta: Path) -> Iterator[dict]:
    """Lo mismo que `leer_adjudicaciones`, una adjudicación por vez y un JSON mensual en memoria.

    El año 2025 leído entero ocupa 343 MB (medido el 2026-11-27): quien resume o compacta no
    necesita la lista. Los rechazos (no es un ZIP, un JSON ilegible) se levantan **al iterar**, y uno
    del mes 7 llega después de haber entregado los meses anteriores: no usar un resultado parcial.
    Cada adjudicación trae `fecha` (la del registro publicado) y `fecha_adjudicacion` (la del award,
    o None).
    """
    ruta = Path(ruta)
    if not zipfile.is_zipfile(ruta):
        raise ComprasInvalido(
            f"{ruta.name}: no es un ZIP. El catálogo lo declara JSON y es un ZIP con un JSON por mes."
        )
    with zipfile.ZipFile(ruta) as z:
        nombres = sorted(n for n in z.namelist() if _ADJUDICACIONES.match(n.rsplit("/", 1)[-1]))
        if not nombres:
            raise ComprasInvalido(f"{ruta.name}: ningún archivo a-MM-AAAA.json de adjudicaciones adentro")
        vistas = _modalidades(z, ruta.name)
        for nombre in nombres:
            releases = _releases(z, nombre, ruta.name)
            _anotar_modalidades(releases, vistas)  # los llamados que trae el propio archivo `a-`
            modalidades = {ocid: m for ocid, (_, m) in vistas.items()}
            for r in releases:
                if "award" not in (r.get("tag") or []):
                    continue
                fecha = _fecha_iso(r.get("date"))
                if fecha is None:
                    raise ComprasInvalido(f"{nombre} {r.get('ocid')}: fecha de publicación ilegible {r.get('date')!r}")
                comprador = _comprador(r)
                for a in r.get("awards") or []:
                    items, importes, sin_moneda = _items(a, f"{nombre} {r.get('ocid')}")
                    sup = (a.get("suppliers") or [None])[0]
                    yield (
                        {
                            "ocid": r["ocid"],
                            "fecha": fecha,
                            "fecha_adjudicacion": _fecha_iso(a.get("date")),
                            "comprador": comprador,
                            "proveedor": {"id": sup.get("id"), "nombre": sup.get("name")} if sup else None,
                            "estado": a.get("status"),
                            "modalidad": modalidades.get(r["ocid"]),
                            "items": items,
                            "importes": importes,
                            "sin_moneda": sin_moneda,
                        }
                    )


def _releases(z: zipfile.ZipFile, nombre: str, archivo: str) -> list[dict]:
    try:
        datos = errores.json_finito(z.read(nombre).decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError, zipfile.BadZipFile, zlib.error) as e:
        raise ComprasInvalido(f"{archivo}/{nombre}: JSON ilegible ({e})") from None
    releases = (datos.get("releases") or []) if isinstance(datos, dict) else None
    if not isinstance(releases, list) or not all(isinstance(r, dict) for r in releases):
        raise ComprasInvalido(f"{archivo}/{nombre}: no es un paquete OCDS con su lista `releases`")
    return releases


def _anotar_modalidades(releases: list[dict], vistas: dict[str, tuple[str, str]]) -> None:
    """Agrega a `vistas` (`ocid` -> (fecha, modalidad)) la modalidad de cada llamado o actualización
    de llamado (`tender.procurementMethodDetails`). Si un llamado se actualizó, vale el más nuevo."""
    for r in releases:
        modalidad = str((r.get("tender") or {}).get("procurementMethodDetails") or "").strip()
        if not modalidad or "award" in (r.get("tag") or []):
            continue
        fecha = str(r.get("date") or "")
        if r["ocid"] not in vistas or fecha >= vistas[r["ocid"]][0]:
            vistas[r["ocid"]] = (fecha, modalidad)


def _modalidades(z: zipfile.ZipFile, archivo: str) -> dict[str, tuple[str, str]]:
    """Las modalidades de los archivos de llamados (`l-MM-AAAA.json`). Los llamados que vienen dentro
    de los archivos `a-` se agregan al recorrerlos, para no parsear dos veces los JSON más pesados:
    ninguno de esos llamados tiene una adjudicación en el mismo año (0 en 2024 y 2025, medido el
    2026-11-27), pero si apareciera en su mismo archivo se vería."""
    vistas: dict[str, tuple[str, str]] = {}
    for nombre in sorted(n for n in z.namelist() if _LLAMADOS.match(n.rsplit("/", 1)[-1])):
        _anotar_modalidades(_releases(z, nombre, archivo), vistas)
    return vistas


def resumen(adjudicaciones: list[dict], organismo: str = "", buscar: str = "", modalidad: str = "") -> dict:
    """Totales por moneda de las adjudicaciones activas, opcionalmente de un organismo (por nombre o
    id), de los ítems cuya descripción contiene `buscar` y de una modalidad («compra directa»), sin
    importar tildes ni mayúsculas. Las adjudicaciones de modalidad desconocida se cuentan en
    `sin_modalidad` aunque se filtre por modalidad: no se sabe si eran de esa."""
    org, txt, mod = _sin_tildes(organismo), _sin_tildes(buscar), _sin_tildes(modalidad)
    por_modalidad: Counter = Counter()
    sin_modalidad = 0
    sin_modalidad_por_comprador: Counter = Counter()
    excluidas: Counter = Counter()
    importes: dict[str, float] = defaultdict(float)
    por_comprador: dict[str, dict] = {}
    n, n_items, sin_moneda, sin_proveedor, sin_comprador = 0, 0, 0.0, 0, 0
    en_pesos: list[tuple[float, dict, dict, str]] = []
    for a in adjudicaciones:
        comp = a["comprador"] or {"id": "", "nombre": "(sin comprador en el archivo)"}
        if org and org not in (_sin_tildes(comp["nombre"]), _sin_tildes(comp["id"])):
            continue
        items = [i for i in a["items"] if not txt or txt in _sin_tildes(i["descripcion"])]
        if not items:
            continue
        if a["estado"] != "active":
            excluidas[a["estado"]] += 1
            continue
        m = a.get("modalidad")
        if m is None:
            sin_modalidad += 1
            sin_modalidad_por_comprador[comp["id"]] += 1
            if mod:
                continue
        elif mod and _sin_tildes(m) != mod:
            continue
        else:
            por_modalidad[m] += 1
        n += 1
        n_items += len(items)
        sin_proveedor += a["proveedor"] is None
        sin_comprador += a["comprador"] is None
        clave = comp["id"]
        if clave not in por_comprador:
            por_comprador[clave] = {
                "id": clave,
                "nombre": comp["nombre"],
                "adjudicaciones": 0,
                "importes": defaultdict(float),
            }
        c = por_comprador[clave]
        c["adjudicaciones"] += 1
        for i in items:
            if i["moneda"] == "UYU":
                en_pesos.append((i["importe"], i, comp, a["ocid"]))
            if i["moneda"]:
                importes[i["moneda"]] += i["importe"]
                c["importes"][i["moneda"]] += i["importe"]
            else:
                sin_moneda += i["importe"]
    compradores = sorted(por_comprador.values(), key=lambda c: -c["importes"].get("UYU", 0.0))
    en_pesos.sort(key=lambda x: -x[0])
    total_uyu = importes.get("UYU", 0.0)
    mayores = [
        {
            "ocid": ocid,
            "comprador": comp["nombre"],
            "descripcion": i["descripcion"],
            "cantidad": i["cantidad"],
            "precio_unitario": i["precio_unitario"],
            "importe": i["importe"],
            "pct_del_total": round(100 * imp / total_uyu, 2),
        }
        for imp, i, comp, ocid in en_pesos[:5]
    ] if total_uyu else []  # fmt: skip
    concentracion = (
        {
            "mayor_item_pct": round(100 * en_pesos[0][0] / total_uyu, 2),
            "diez_mayores_pct": round(100 * sum(x[0] for x in en_pesos[:10]) / total_uyu, 2),
        }
        if total_uyu
        else None
    )
    return {
        "adjudicaciones": n,
        "items": n_items,
        "importes": {m: round(v, 2) for m, v in sorted(importes.items(), key=lambda kv: -kv[1])},
        "sin_moneda": round(sin_moneda, 2),
        "excluidas_por_estado": dict(excluidas),
        "por_modalidad": dict(por_modalidad.most_common()),
        "sin_modalidad": sin_modalidad,
        "sin_proveedor": sin_proveedor,
        "sin_comprador": sin_comprador,
        "mayores_items": mayores,
        "concentracion_uyu": concentracion,
        "por_comprador": [
            {
                **c,
                "importes": {m: round(v, 2) for m, v in c["importes"].items()},
                "sin_modalidad": sin_modalidad_por_comprador[c["id"]],
            }
            for c in compradores
        ],
    }


#: Un precio que se aleja más de estas veces de la mediana de su grupo se señala como atípico.
VECES_ATIPICO = 10.0
#: Con menos precios que esto la mediana no alcanza para llamar atípico a nadie.
MINIMO_PARA_ATIPICOS = 5
_SIN_UNIDAD = re.compile(r"^[-\s.]*$")


def precios_de_referencia(
    adjudicaciones: Iterable[dict], buscar: str, organismo: str = "", modalidad: str = "", atipicos: int = 5
) -> dict:
    """Precios unitarios adjudicados de un producto, para usar como antecedente de una compra.

    Toma los ítems de adjudicaciones activas cuya descripción contiene `buscar` (sin tildes ni
    mayúsculas), opcionalmente de un `organismo` (nombre o id) y una `modalidad`. Los agrupa por
    (catálogo, unidad, moneda): nunca compara una caja con una unidad ni pesos con dólares. Excluye,
    contando el motivo, los ítems con precio 0 o negativo, sin moneda o sin unidad. En cada grupo
    devuelve n, organismos distintos, mínimo, cuartiles, máximo, fechas y hasta `atipicos` precios
    que se alejan `VECES_ATIPICO` veces de la mediana (con su `ocid`, para revisarlos): se señalan,
    no se descartan, porque no se sabe cuál es el precio real. Grupos ordenados por n.
    """
    txt = _sin_tildes(buscar)
    if not txt:
        raise ValueError("buscar: hace falta un producto; un precio de referencia de todo no existe")
    org, mod = _sin_tildes(organismo), _sin_tildes(modalidad)
    excluidos: Counter = Counter()
    grupos: dict[tuple[str, str, str], dict] = {}
    for a in adjudicaciones:
        if a["estado"] != "active":
            continue
        comp = a["comprador"] or {"id": "", "nombre": "(sin comprador en el archivo)"}
        if org and org not in (_sin_tildes(comp["nombre"]), _sin_tildes(comp["id"])):
            continue
        if mod and _sin_tildes(a.get("modalidad") or "") != mod:
            continue
        for i in a["items"]:
            if txt not in _sin_tildes(i["descripcion"]):
                continue
            if not i["moneda"]:
                excluidos["sin_moneda"] += 1
            elif i["precio_unitario"] <= 0:
                excluidos["precio_cero"] += 1
            elif _SIN_UNIDAD.match(i.get("unidad") or ""):
                excluidos["sin_unidad"] += 1
            else:
                g = grupos.setdefault(
                    (i.get("catalogo", ""), i["unidad"], i["moneda"]),
                    {"descripcion": i["descripcion"], "precios": [], "organismos": set(), "fechas": []},
                )
                g["precios"].append((i["precio_unitario"], i["cantidad"], a["ocid"], comp["nombre"]))
                g["organismos"].add(comp["id"])
                g["fechas"].append(a["fecha"])
    salida = []
    for (cat, unidad, moneda), g in grupos.items():
        valores = sorted(p[0] for p in g["precios"])
        mediana = statistics.median(valores)
        if len(valores) >= 2:
            p25, _, p75 = statistics.quantiles(valores, n=4, method="inclusive")
        else:
            p25 = p75 = mediana
        raros = []
        if len(valores) >= MINIMO_PARA_ATIPICOS:
            for precio, cantidad, ocid, comprador in g["precios"]:
                veces = precio / mediana
                if veces > VECES_ATIPICO or veces < 1 / VECES_ATIPICO:
                    raro = {
                        "ocid": ocid,
                        "comprador": comprador,
                        "precio_unitario": precio,
                        "cantidad": cantidad,
                        # Un precio ínfimo da 0 con cuatro decimales, y no es cero: ahí van cifras significativas.
                        "veces_la_mediana": round(veces, 4) or float(f"{veces:.4g}"),
                    }
                    raros.append((max(veces, 1 / veces), raro))
            raros.sort(key=lambda x: -x[0])
        salida.append(
            {
                "catalogo": cat,
                "descripcion": g["descripcion"],
                "unidad": unidad,
                "moneda": moneda,
                "n": len(valores),
                "organismos": len(g["organismos"]),
                "minimo": valores[0],
                "p25": round(p25, 4),
                "mediana": round(mediana, 4),
                "p75": round(p75, 4),
                "maximo": valores[-1],
                "desde": min(g["fechas"]).isoformat(),
                "hasta": max(g["fechas"]).isoformat(),
                "n_atipicos": len(raros),
                "atipicos": [raro for _, raro in raros[: max(0, atipicos)]],
            }
        )
    salida.sort(key=lambda x: (-x["n"], x["catalogo"], x["unidad"], x["moneda"]))
    return {"buscar": buscar, "grupos": salida, "excluidos": dict(excluidos)}


def convertir(importes: dict[str, float], fecha: date, cotizar: Callable[[int, date], Optional[float]]) -> dict:
    """Lleva importes por moneda a pesos uruguayos. `cotizar(codigo_bcu, fecha)` da la cotización (por
    ejemplo `bcu.cotizacion_del_dia(serie, fecha, hacia_atras=True)`). Lo que no tiene cotización queda
    en `sin_convertir`, sin inventarle un valor."""
    pesos, sin = 0.0, {}
    for moneda, monto in importes.items():
        if moneda == "UYU":
            pesos += monto
            continue
        codigo = BCU_POR_MONEDA.get(moneda)
        cot = cotizar(codigo, fecha) if codigo else None
        if cot is None:
            sin[moneda] = monto
        else:
            pesos += monto * cot
    return {"pesos": round(pesos, 2), "sin_convertir": sin}


def descargar(anio: int, destino: Path) -> Path:
    """Baja el archivo de un año (un ZIP de unos 30 MB). **Sale a la red.**"""
    destino = Path(destino)
    if destino.is_dir():
        raise IsADirectoryError(f"{destino}: es una carpeta; `destino` tiene que ser la ruta del archivo")
    recursos = {r["nombre"].strip(): r["url"] for r in catalogo.recursos(DATASET)}
    nombre = f"Compras {anio}"
    if nombre not in recursos:
        raise ComprasInvalido(f"{DATASET}: no hay «{nombre}». Hay: {sorted(recursos)}")
    p = red.bajar(recursos[nombre], destino)
    if not zipfile.is_zipfile(p):
        with open(p, "rb") as f:
            primeros = f.read(32)
        raise ComprasInvalido(f"{p.name}: lo bajado no es un ZIP ({p.stat().st_size} bytes; empieza {primeros!r})")
    return p


def _emitir_por_comprador(args: argparse.Namespace, s: dict) -> int:
    """Una fila por comprador y moneda: `adjudicaciones` es del comprador y se repite, no se suma entre filas."""
    filas = [
        {
            "comprador_id": c["id"],
            "comprador": c["nombre"],
            "adjudicaciones": c["adjudicaciones"],
            "moneda": moneda,
            "importe": importe,
        }
        for c in s["por_comprador"]
        for moneda, importe in (c["importes"] or {None: None}).items()
    ]
    columnas = {
        "comprador_id": "str",
        "comprador": "str",
        "adjudicaciones": "int",
        "moneda": "str",
        "importe": "float",
    }
    # La tabla no tiene dónde decirlo: son importes que nadie puede sumar a una moneda.
    print(f"excluidas: {s['excluidas_por_estado']}; sin moneda: {s['sin_moneda']}", file=sys.stderr)
    como = "importes (cantidad por precio) de las adjudicaciones activas, sumados por comprador y moneda"
    if args.organismo or args.buscar:
        como += f"; organismo {args.organismo!r}, búsqueda {args.buscar!r}"
    copia = sello(args.archivo, filas=s["adjudicaciones"])
    salida.emitir(args, salida.tabla(filas, columnas), procedencia.transformado(copia, como), lector="compras")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.compras", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar")
    b.add_argument("anio", type=int)
    b.add_argument("destino", type=Path)
    r = sub.add_parser("resumen")
    r.add_argument("archivo", type=Path)
    r.add_argument("--organismo", default="")
    r.add_argument("--buscar", default="")
    salida.opciones(r)
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(f"bajado {descargar(args.anio, args.destino)}")
        return 0
    en_tabla = salida.pide_tabla(r, args)
    s = resumen(leer_adjudicaciones(args.archivo), args.organismo, args.buscar)
    if en_tabla:
        return _emitir_por_comprador(args, s)
    print(f"{s['adjudicaciones']} adjudicaciones activas, {s['items']} ítems; excluidas: {s['excluidas_por_estado']}")
    print(f"importes por moneda: {s['importes']}; sin moneda: {s['sin_moneda']}")
    for c in s["por_comprador"][:10]:
        print(f"  {c['nombre'][:50]:50} {c['adjudicaciones']:>6}  {c['importes']}")
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


def origen() -> dict:
    """Quién publica el dataset y bajo qué licencia, para `sello(..., origen=origen())`. **Sale a la red.**"""
    return catalogo.origen(DATASET)


def sello(
    ruta: Path, *, url: Optional[str] = None, filas: Optional[int] = None, origen: Optional[dict] = None
) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello("ARCE, compras estatales", ruta=Path(ruta), url=url, filas=filas, **(origen or {}))


REGISTRO: registro.Fuente = {
    "lector": "compras",
    "tipo": "catalogo",
    "datasets": (DATASET,),
    "recurso": None,
    "medido": "2026-10-17",
    "trampa": (
        "Un solo ítem es el 77% de lo adjudicado en pesos en 2024 (y otro el 53% en 2025), con "
        "cantidad × precio imposible. El total es cantidad × precio; hay llamados y anulaciones "
        "mezclados; el ZIP cambia de estructura entre años."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """El año más nuevo que el catálogo declara, no el corriente.

    Medido el 2026-10-19: el dataset llega a «Compras 2025» y `date.today().year` da
    `ComprasInvalido: no hay «Compras 2026»`, un rojo del calendario y no de la fuente.
    """
    nombres = [r["nombre"].strip() for r in catalogo.recursos(DATASET)]
    anios = sorted(int(n.split()[-1]) for n in nombres if n.startswith("Compras ") and n.split()[-1].isdigit())
    if not anios:
        raise DatosInvalidos(f"{DATASET}: el catálogo no declara ningún «Compras AAAA»")
    ruta = descargar(anios[-1], d / "zip")
    return {"ruta": ruta, **registro.forma(leer_adjudicaciones(ruta))}
