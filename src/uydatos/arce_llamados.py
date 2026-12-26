"""Llamados vigentes de compras del Estado, con su plazo, desde el RSS de ARCE.

La fuente es `https://www.comprasestatales.gub.uy/consultas/rss`; por organismo,
`.../consultas/rss/tipo-pub/VIG/inciso/{n}`. Cambia con cada publicación. Medido el 13/12/2026, hora
de Montevideo: el RSS general trae 711 llamados en 678.478 bytes, UTF-8, todos con plazo y con cierres
entre el 14/12/2026 y el 18/03/2027; el inciso 3 trae 74.

Es la otra mitad de `uydatos.compras`: aquel lee lo adjudicado y este lo que todavía se puede ofertar.

Las trampas, y por qué el lector las corta
------------------------------------------
1. **El plazo no es un campo del RSS**: viene escrito dentro de `description`, «Recepción de ofertas
   hasta: 26/02/2027 10:00hs», con entidades HTML adentro del XML. Un llamado sin plazo legible rechaza
   el archivo: la lista ordenada por cierre lo dejaría fuera sin avisar.
2. **`pubDate` no es el plazo** ni siempre la fecha de publicación que muestra la página: se usa la del
   texto («Publicado»), y falta se devuelve `None`.
3. **Un organismo inexistente contesta un RSS válido y vacío**, así que una lista vacía no prueba que el
   número de inciso esté bien.
4. Los horarios son los de Uruguay y van sin zona.
5. **ARCE responde 403 a un `User-Agent` que trae la URL del proyecto** (`uydatos/x (+https://…)`) y 200 al
   nombre y la versión, que es lo que manda este lector.

Uso:
    python -m uydatos.arce_llamados bajar llamados.xml [inciso]
    python -m uydatos.arce_llamados ver llamados.xml
"""

from __future__ import annotations

import argparse
import html
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from typing import Optional, Sequence

from uydatos import __version__, errores, red, registro
from uydatos.errores import DatosInvalidos

URL = "https://www.comprasestatales.gub.uy/consultas/rss"

_FECHA = r"(\d{2}/\d{2}/\d{4} \d{2}:\d{2})"
_CIERRA = re.compile(r"Recepci[oó]n de ofertas hasta:\s*" + _FECHA)
_PUBLICADO = re.compile(r"Publicado:\s*" + _FECHA)
_MODIFICADO = re.compile(r"Modificaci[oó]n:\s*" + _FECHA)


class LlamadoInvalido(DatosInvalidos):
    """El archivo no es el RSS de llamados de ARCE, o un llamado no dice lo que se exige."""


def url(inciso: Optional[int] = None) -> str:
    """La URL del RSS de todos los llamados vigentes, o de los de un `inciso`."""
    if inciso is None:
        return URL
    if isinstance(inciso, bool) or not isinstance(inciso, int) or inciso <= 0:
        raise LlamadoInvalido(f"inciso {inciso!r}: se espera el número del organismo, un entero positivo")
    return f"{URL}/tipo-pub/VIG/inciso/{inciso}"


def descargar(destino: Path, inciso: Optional[int] = None) -> Path:
    """Baja el RSS a `destino`. **Sale a la red.**"""
    return red.bajar(url(inciso), destino, cabeceras={"User-Agent": f"uydatos/{__version__}"})


def _fecha(patron: re.Pattern, texto: str, donde: str) -> Optional[str]:
    encontrada = patron.search(texto)
    if not encontrada:
        return None
    try:
        return datetime.strptime(encontrada.group(1), "%d/%m/%Y %H:%M").strftime("%Y-%m-%dT%H:%M")
    except ValueError:
        raise LlamadoInvalido(f"{donde}: fecha imposible {encontrada.group(1)!r}") from None


def leer(ruta: Path) -> list[dict]:
    """Los llamados del archivo, los que cierran primero adelante. Rechaza en vez de arreglar."""
    ruta = Path(ruta)
    try:
        raiz = ET.fromstring(ruta.read_bytes())
    except (ET.ParseError, LookupError, ValueError, OSError) as e:
        raise LlamadoInvalido(f"{ruta.name}: no es el RSS ({e})") from None
    canal = raiz.find("channel")
    if raiz.tag != "rss" or canal is None:
        raise LlamadoInvalido(f"{ruta.name}: se esperaba un RSS y la raíz es <{raiz.tag}>")
    llamados = []
    for n, item in enumerate(canal.findall("item"), 1):
        donde = f"{ruta.name}: llamado {n}"
        titulo = " ".join((item.findtext("title") or "").split())
        enlace = (item.findtext("link") or "").strip()
        if not titulo or not enlace.startswith("https://www.comprasestatales.gub.uy/"):
            raise LlamadoInvalido(f"{donde}: sin título o sin enlace a la publicación")
        descripcion = item.findtext("description") or ""
        objeto, _, resto = descripcion.partition("<br/>")
        texto = html.unescape(resto or descripcion).replace("\xa0", " ")
        cierra = _fecha(_CIERRA, texto, donde)
        if cierra is None:
            raise LlamadoInvalido(f"{donde}: sin plazo de recepción de ofertas legible")
        _, _, comprador = titulo.partition(" - ")
        organismo, _, unidad = comprador.partition(" | ")
        llamados.append(
            {
                "id": enlace.rstrip("/").rsplit("/", 1)[-1],
                "titulo": titulo,
                "organismo": organismo or None,
                "unidad": unidad or None,
                "objeto": " ".join(html.unescape(objeto).split()) or None,
                "cierra": cierra,
                "publicado": _fecha(_PUBLICADO, texto, donde),
                "modificado": _fecha(_MODIFICADO, texto, donde),
                "url": enlace,
            }
        )
    return sorted(llamados, key=lambda x: (x["cierra"], x["id"]))


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.arce_llamados", description=(__doc__ or "").split("\n")[0])
    ap.add_argument("orden", choices=["bajar", "ver"])
    ap.add_argument("archivo", type=Path)
    ap.add_argument("inciso", nargs="?", type=int)
    args = ap.parse_args(argv)
    try:
        if args.orden == "bajar":
            print(descargar(args.archivo, args.inciso))
            return 0
        llamados = leer(args.archivo)
    except (LlamadoInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    print(f"# {len(llamados)} llamados")
    for x in llamados[:10]:
        print(x["cierra"], x["titulo"])
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "arce_llamados",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-13",
    "trampa": (
        "El plazo no es un campo del RSS: va escrito en `description` con entidades HTML; un organismo "
        "inexistente contesta un RSS válido y vacío."
    ),
}


def verificar_fuente(d: Path) -> dict:
    ruta = descargar(d / "llamados.xml")
    return {"ruta": ruta, **registro.forma(leer(ruta))}
