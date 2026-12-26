"""Adjudicaciones de compras del Estado del año en curso, desde el RSS y la página de detalle de ARCE.

`uydatos.compras` lee el archivo anual del catálogo, que se publica cuando el año termina: medido el
14/12/2026, el dataset `arce-datos-historicos-de-compras` se modificó por última vez el 19/01/2026 y no
hay «Compras 2026». En ese archivo, además, no figuran en 2025 las intendencias de Durazno, Lavalleja,
Maldonado, Rocha y Soriano. Este lector cubre ese hueco con dos fuentes de ARCE:

- El RSS de publicaciones de adjudicación:
  `https://www.comprasestatales.gub.uy/consultas/rss/tipo-pub/ADJ/inciso/{n}/rango-fecha/{desde}_{hasta}`.
- La página de detalle de cada una: `https://www.comprasestatales.gub.uy/consultas/detalle/id/{id}`, con
  el estado de la resolución, el monto total, los proveedores participantes y, por ítem, el adjudicatario,
  la cantidad con su unidad, el precio unitario sin impuestos y el total con impuestos.
- El número de cada organismo (`inciso`) sale del formulario de `https://www.comprasestatales.gub.uy/consultas/`.

Medido el 14/12/2026, hora de Montevideo
----------------------------------------
- El RSS sin `inciso` ni rango trae **1.000** publicaciones, que eran solo las del 09 al 12/12/2026. Con
  `inciso` y sin rango, una ventana corta (Maldonado, 88: 13 publicaciones del 30/11 al 11/12). Con
  `inciso=88` y `rango-fecha` de todo 2026: 68, del 16/01 al 11/12. Con `inciso=3` (Defensa) y el mismo
  rango: **1.000** otra vez, del 11/08 al 11/12. Mil es un tope de la fuente: el lector lo declara.
- 60 páginas de detalle: estados «Adjudicada totalmente» (48), «Adjudicada parcialmente» (8),
  «Declarada sin efecto» (3) y «Todas las ofertas rechazadas» (1); las dos últimas no traen ítems. Monedas
  `$` y `U$S`. Hasta 49 ítems en una página, sin paginación del lado del servidor.
- Las intendencias son los incisos 80 (Artigas) a 98 (Montevideo); el 79 es «Intendencias Municipales
  (sin discriminar)». 74 opciones en total.

Las trampas, y por qué el lector las corta
------------------------------------------
1. **El monto puede ser una tarifa, no el total del contrato.** Una vigilancia de la Intendencia de
   Maldonado (id 1375153) figura con «Monto Total de la Compra: $ 361,45»: es 1,00 HORA a $ 296,2704 sin
   impuestos. El lector devuelve la cantidad con su unidad en cada ítem; quien sume montos tiene que mirarla.
2. **El tope de 1.000 del RSS no avisa.** `leer` devuelve la lista y `TOPE_RSS`; un largo igual al tope
   es una lista que puede estar cortada.
3. **Licitaciones y compras directas traen fechas distintas**: «Fecha Resolución» o «Fecha de Compra».
   Se devuelve la que haya, con su nombre, y `None` si no hay ninguna.
4. **Mojibake de origen**: ARCE publica «tipo ¿H¿» donde iban comillas. Se conserva tal cual.
5. Una moneda que no sea `$` ni `U$S` rechaza la página: no se adivina.
6. **Un proveedor extranjero no trae RUT**: «(Empresa Extranjera USA26-4955000)». El tipo puede tener
   varias palabras y el documento no es un RUT: no se valida como tal.
7. **ARCE responde 403 a un `User-Agent` con la URL del proyecto** (ver `arce_llamados`).

Uso:
    python -m uydatos.arce_adjudicaciones bajar adj.xml 88 2026-01-01 2026-12-14
    python -m uydatos.arce_adjudicaciones ver adj.xml
    python -m uydatos.arce_adjudicaciones detalle 1371708 detalle.html
"""

from __future__ import annotations

import argparse
import html
import re
import sys
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional, Sequence
from urllib.parse import quote

from uydatos import __version__, errores, red, registro
from uydatos.errores import DatosInvalidos, legible

BASE = "https://www.comprasestatales.gub.uy/consultas"
URL_INCISOS = f"{BASE}/"
#: El RSS de ARCE no devuelve más de mil publicaciones: una lista de ese largo puede estar cortada.
TOPE_RSS = 1000
MONEDAS = {"$": "UYU", "U$S": "USD"}

_ID = re.compile(r"^i?\d+$")
_FECHA = r"(\d{2}/\d{2}/\d{4} \d{2}:\d{2})"
_PUBLICADO = re.compile(r"Publicado:\s*" + _FECHA)
_MONTO = re.compile(r"^(\S+)\s+(-?[\d.]+,\d+)$")
_CANTIDAD = re.compile(r"^([\d.]+,\d+)\s+(.+)$")


class AdjudicacionInvalida(DatosInvalidos):
    """El RSS o la página de detalle no tienen la forma medida, o un dato no cumple el contrato."""


def _cabeceras() -> dict:
    return {"User-Agent": f"uydatos/{__version__}"}


def _id(id_compra: str) -> str:
    id_compra = str(id_compra).strip()
    if not _ID.match(id_compra):
        raise AdjudicacionInvalida(f"id {id_compra!r}: se espera el número de ARCE (1371708 o i492735)")
    return id_compra


def url(inciso: Optional[int] = None, desde: Optional[date] = None, hasta: Optional[date] = None) -> str:
    """El RSS de publicaciones de adjudicación, de un `inciso` y entre dos fechas de publicación."""
    partes = [f"{BASE}/rss/tipo-pub/ADJ"]
    if inciso is not None:
        if isinstance(inciso, bool) or not isinstance(inciso, int) or inciso <= 0:
            raise AdjudicacionInvalida(f"inciso {inciso!r}: se espera el número del organismo, un entero positivo")
        partes.append(f"inciso/{inciso}")
    if (desde is None) != (hasta is None):
        raise AdjudicacionInvalida("desde y hasta van juntos: el rango de ARCE tiene los dos extremos")
    if desde is not None and hasta is not None:
        if desde > hasta:
            raise AdjudicacionInvalida(f"rango al revés: {desde} es posterior a {hasta}")
        rango = f"{desde.isoformat()} 00:00:00_{hasta.isoformat()} 23:59:59"
        partes.append(f"tipo-fecha/PUB/rango-fecha/{quote(rango, safe='_')}")
    return "/".join(partes)


def descargar(
    destino: Path, inciso: Optional[int] = None, desde: Optional[date] = None, hasta: Optional[date] = None
) -> Path:
    """Baja el RSS a `destino`. **Sale a la red.**"""
    return red.bajar(url(inciso, desde, hasta), destino, cabeceras=_cabeceras())


def leer(ruta: Path) -> list[dict]:
    """Las publicaciones del RSS, la más reciente primero. Si son `TOPE_RSS`, la lista puede estar cortada."""
    ruta = Path(ruta)
    try:
        raiz = ET.fromstring(ruta.read_bytes())
    except (ET.ParseError, LookupError, ValueError, OSError) as e:
        raise AdjudicacionInvalida(f"{ruta.name}: no es el RSS ({e})") from None
    canal = raiz.find("channel")
    if raiz.tag != "rss" or canal is None:
        raise AdjudicacionInvalida(f"{ruta.name}: se esperaba un RSS y la raíz es <{raiz.tag}>")
    salida = []
    for n, item in enumerate(canal.findall("item"), 1):
        donde = f"{ruta.name}: publicación {n}"
        titulo = " ".join((item.findtext("title") or "").split())
        enlace = (item.findtext("link") or "").strip()
        if not titulo or not enlace.startswith(f"{BASE}/detalle/id/"):
            raise AdjudicacionInvalida(f"{donde}: sin título o sin enlace a la publicación")
        procedimiento, _, comprador = titulo.partition(" - ")
        organismo, _, unidad = comprador.partition(" | ")
        objeto, _, resto = (item.findtext("description") or "").partition("<br/>")
        texto = html.unescape(resto).replace("\xa0", " ")
        salida.append(
            {
                "id": _id(enlace.rstrip("/").rsplit("/", 1)[-1]),
                "procedimiento": procedimiento,
                "organismo": organismo or None,
                "unidad": unidad or None,
                "objeto": " ".join(html.unescape(objeto).split()) or None,
                "publicado": _fecha_hora(_PUBLICADO, texto, donde),
                "url": enlace,
            }
        )
    return sorted(salida, key=lambda x: (x["publicado"] or "", x["id"]), reverse=True)


def _fecha_hora(patron: re.Pattern, texto: str, donde: str) -> Optional[str]:
    m = patron.search(texto)
    if not m:
        return None
    try:
        return datetime.strptime(m.group(1), "%d/%m/%Y %H:%M").strftime("%Y-%m-%dT%H:%M")
    except ValueError:
        raise AdjudicacionInvalida(f"{donde}: fecha imposible {m.group(1)!r}") from None


def url_detalle(id_compra: str) -> str:
    return f"{BASE}/detalle/id/{_id(id_compra)}"


def descargar_detalle(id_compra: str, destino: Path) -> Path:
    """Baja la página de detalle de una compra. **Sale a la red.**"""
    return red.bajar(url_detalle(id_compra), destino, cabeceras=_cabeceras())


def _texto(fragmento: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragmento)).replace("\xa0", " ").split())


def _numero(texto: str, donde: str) -> float:
    try:
        return float(texto.replace(".", "").replace(",", "."))
    except ValueError:
        raise AdjudicacionInvalida(f"{donde}: {texto!r} no es un número") from None


def _monto(texto: str, donde: str) -> dict:
    m = _MONTO.match(texto)
    if not m:
        raise AdjudicacionInvalida(f"{donde}: {texto!r} no es un monto «moneda número»")
    if m.group(1) not in MONEDAS:
        raise AdjudicacionInvalida(f"{donde}: moneda {m.group(1)!r} desconocida (se conocen {', '.join(MONEDAS)})")
    return {"moneda": MONEDAS[m.group(1)], "importe": _numero(m.group(2), donde)}


def _fecha(texto: str, donde: str) -> str:
    try:
        return datetime.strptime(texto.removesuffix("hs").strip()[:10], "%d/%m/%Y").date().isoformat()
    except ValueError:
        raise AdjudicacionInvalida(f"{donde}: fecha imposible {texto!r}") from None


def _pares(bloque: str) -> dict[str, str]:
    """Las parejas «Etiqueta:» / «<strong>valor</strong>» de un bloque, por etiqueta."""
    return {
        _texto(k).rstrip(":").strip(): _texto(v)
        for k, v in re.findall(r"<li[^>]*>([^<]*?):\s*</li>\s*<li[^>]*>\s*<strong>(.*?)</strong>", bloque, re.S)
    }


def leer_detalle(ruta: Path) -> dict:
    """La compra de una página de detalle: cabecera, proveedores participantes e ítems adjudicados.

    Cada ítem trae su adjudicatario, `cantidad` y `unidad` (una HORA no es un contrato), el precio
    unitario sin impuestos y el total con impuestos. Rechaza una página que no tenga la forma medida.
    """
    ruta = Path(ruta)
    try:
        h = ruta.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        raise AdjudicacionInvalida(f"{ruta.name}: ilegible ({e})") from None
    donde = ruta.name
    titulo = re.search(r"<title>\s*ARCE \| (.*?)\s*</title>", h, re.S)
    if not titulo:
        raise AdjudicacionInvalida(f"{donde}: no es una página de detalle de ARCE")
    cabecera = dict(
        (_texto(k).rstrip(":").strip(), _texto(v))
        for k, v in re.findall(
            r'<ul class="list-inline buy-detail-list">\s*<li[^>]*>(.*?)</li>\s*<li[^>]*>(.*?)</li>', h, re.S
        )
    )
    for campo in ("Fecha Publicación", "Resolución", "Monto Total de la Compra"):
        if campo not in cabecera:
            raise AdjudicacionInvalida(f"{donde}: falta «{campo}»: la página cambió de forma")
    paginacion = re.search(r'<div id="pagination">(.*?)</div>', h, re.S)
    if paginacion and "href" in re.sub(r"<!--.*?-->", "", paginacion.group(1), flags=re.S):
        raise AdjudicacionInvalida(f"{donde}: los ítems vienen en varias páginas y este lector lee una")
    if "Fecha Resolución" in cabecera:
        fecha_tipo, fecha = "resolucion", _fecha(cabecera["Fecha Resolución"], donde)
    elif "Fecha de Compra" in cabecera:
        fecha_tipo, fecha = "compra", _fecha(cabecera["Fecha de Compra"], donde)
    else:
        fecha_tipo, fecha = None, None
    participantes = []
    tabla = re.search(r"<caption[^>]*>Proveedores participantes</caption>.*?<tbody>(.*?)</tbody>", h, re.S)
    cuerpo = tabla.group(1) if tabla else ""
    filas = re.findall(r"<tr\b[^>]*>(.*?)</tr>", cuerpo, re.S)
    if len(filas) != len(re.findall(r"<tr\b", cuerpo)):
        raise AdjudicacionInvalida(f"{donde}: una fila de participantes sin cerrar")
    for fila in filas:
        celdas = [_texto(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", fila, re.S)]
        if len(celdas) != 3:
            raise AdjudicacionInvalida(f"{donde}: un participante sin tipo, documento y nombre")
        participantes.append({"tipo": celdas[0], "documento": celdas[1], "nombre": celdas[2]})
    items = []
    for bloque in h.split('<div class="desc-item">')[1:]:
        bloque = bloque.split('<div class="row item paginator-items">')[0]
        numero = re.search(r"Ítem Nº&nbsp;(\d+)", bloque)
        cabeza = re.search(r"buy-item-title-small\">.*?</span>(.*?)</h3>", bloque, re.S)
        prov = re.search(r"Proveedor:&nbsp;<strong>(.*?)</strong>&nbsp;<span>\(([^()]+) (\S+)\)</span>", bloque, re.S)
        if not (numero and cabeza and prov):
            raise AdjudicacionInvalida(f"{donde}: un ítem sin número, descripción o proveedor")
        d_item = f"{donde}: ítem {numero.group(1)}"
        pares = _pares(bloque)
        for campo in ("Cantidad", "Precio unitario sin impuestos", "Monto total con impuestos"):
            if campo not in pares:
                raise AdjudicacionInvalida(f"{d_item}: falta «{campo}»")
        cantidad = _CANTIDAD.match(pares["Cantidad"])
        if not cantidad:
            raise AdjudicacionInvalida(f"{d_item}: cantidad {pares['Cantidad']!r} sin número y unidad")
        articulo = re.search(r"\(Cód\. Artículo (\d+)\)", _texto(cabeza.group(1)))
        precio = _monto(pares["Precio unitario sin impuestos"], d_item)
        total = _monto(pares["Monto total con impuestos"], d_item)
        if precio["moneda"] != total["moneda"]:
            raise AdjudicacionInvalida(f"{d_item}: precio en {precio['moneda']} y total en {total['moneda']}")
        items.append(
            {
                "numero": int(numero.group(1)),
                "descripcion": re.sub(r"\s*\(Cód\. Artículo \d+\)$", "", _texto(cabeza.group(1))),
                "articulo": articulo.group(1) if articulo else None,
                "proveedor": {"nombre": _texto(prov.group(1)), "tipo": prov.group(2), "documento": prov.group(3)},
                "variacion": pares.get("Variación"),
                "cantidad": _numero(cantidad.group(1), d_item),
                "unidad": cantidad.group(2),
                "moneda": total["moneda"],
                "precio_unitario_sin_impuestos": precio["importe"],
                "total_con_impuestos": total["importe"],
            }
        )
    procedimiento = _texto(titulo.group(1))
    id_pagina = re.search(r"/consultas/detalle/id/(i?\d+)", h)
    # El encabezado repite el procedimiento y sigue con «Organismo | Unidad».
    encabezado = re.search(r"<h2[^>]*>(.*?)</h2>", h, re.S)
    comprador = _texto(encabezado.group(1)).removeprefix(procedimiento).strip() if encabezado else ""
    organismo, _, unidad = comprador.partition(" | ")
    return {
        "id": _id(id_pagina.group(1)) if id_pagina else None,
        "procedimiento": procedimiento or None,
        "organismo": organismo or None,
        "unidad": unidad or None,
        "publicado": _fecha(cabecera["Fecha Publicación"], donde),
        "resolucion": cabecera["Resolución"],
        "resolucion_numero": cabecera.get("Resolución Nro"),
        "fecha": fecha,
        "fecha_tipo": fecha_tipo,
        "monto_total": _monto(cabecera["Monto Total de la Compra"], donde),
        "participantes": participantes,
        "items": items,
    }


def descargar_incisos(destino: Path) -> Path:
    """Baja el formulario de consultas, que trae la lista de incisos. **Sale a la red.**"""
    return red.bajar(URL_INCISOS, destino, cabeceras=_cabeceras())


def leer_incisos(ruta: Path) -> dict[int, str]:
    """Número de inciso → nombre del organismo, del `<select name="inciso">` del formulario de ARCE."""
    ruta = Path(ruta)
    with legible(AdjudicacionInvalida, ruta):
        h = ruta.read_text(encoding="utf-8")
    select = re.search(r'<select[^>]*name="inciso"[^>]*>(.*?)</select>', h, re.S)
    if not select:
        raise AdjudicacionInvalida(f"{ruta.name}: no trae el selector de incisos: la página cambió de forma")
    incisos = {}
    for valor, nombre in re.findall(r'<option[^>]*value="(\d+)"[^>]*>(.*?)</option>', select.group(1), re.S):
        numero, _, texto = _texto(nombre).partition(" - ")
        if numero != valor or not texto:
            raise AdjudicacionInvalida(f"{ruta.name}: inciso {valor} con nombre {_texto(nombre)!r}")
        incisos[int(valor)] = texto
    if not incisos:
        raise AdjudicacionInvalida(f"{ruta.name}: el selector de incisos llegó vacío")
    return incisos


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        prog="python -m uydatos.arce_adjudicaciones", description=(__doc__ or "").split("\n")[0]
    )
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar")
    b.add_argument("archivo", type=Path)
    b.add_argument("inciso", nargs="?", type=int)
    b.add_argument("desde", nargs="?", type=date.fromisoformat)
    b.add_argument("hasta", nargs="?", type=date.fromisoformat)
    v = sub.add_parser("ver")
    v.add_argument("archivo", type=Path)
    d = sub.add_parser("detalle")
    d.add_argument("id")
    d.add_argument("archivo", type=Path)
    args = ap.parse_args(argv)
    try:
        if args.orden == "bajar":
            print(descargar(args.archivo, args.inciso, args.desde, args.hasta))
            return 0
        if args.orden == "detalle":
            compra = leer_detalle(descargar_detalle(args.id, args.archivo))
            print(compra["procedimiento"], compra["resolucion"], compra["monto_total"])
            for it in compra["items"]:
                cuanto = f"{it['cantidad']} {it['unidad']} = {it['moneda']} {it['total_con_impuestos']}"
                print(f"  {it['numero']} {it['proveedor']['nombre']}: {cuanto}")
            return 0
        publicaciones = leer(args.archivo)
    except (AdjudicacionInvalida, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    aviso = " (el tope de ARCE: puede estar cortada)" if len(publicaciones) >= TOPE_RSS else ""
    print(f"# {len(publicaciones)} publicaciones{aviso}")
    for x in publicaciones[:10]:
        print(x["publicado"], x["procedimiento"], x["organismo"])
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "arce_adjudicaciones",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-14",
    "trampa": (
        "El RSS corta en 1.000 publicaciones sin avisar (sin inciso son cuatro días); el monto puede ser una "
        "tarifa (1,00 HORA) y no el contrato; un proveedor extranjero no trae RUT."
    ),
}


def verificar_fuente(d: Path) -> dict:
    # Noventa días de un inciso chico (Maldonado): el RSS general corta en 1.000, que son cuatro días, y solo el
    # mes en curso puede venir vacío el día 1 sin que la fuente falle.
    hoy = date.today()
    ruta = descargar(d / "adjudicaciones.xml", 88, hoy - timedelta(days=90), hoy)
    return {"ruta": ruta, **registro.forma(leer(ruta))}
