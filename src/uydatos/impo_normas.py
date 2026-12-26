"""Normas de IMPO en JSON: el texto oficial de una ley por su tipo, año y número.

`impo.com.uy` publica desde julio de 2018 su Banco de Datos como datos abiertos: la página de
cualquier norma, con `?json=true` agregado a su URL, responde JSON con su metadata y el texto de
cada artículo. Medido el 13/12/2026, hora de Montevideo:

- La ley 19.850/2019 (`/bases/leyes/19850-2019?json=true`): 1.149 bytes, sha256
  `d0808c14c938a26073ecdd289bd041d317e1702aaef1f4c4ecd11d71cae983e6`, 19 líneas, `ISO-8859-1`.
- La Constitución de 1967 (`/bases/constitucion/1967-1967?json=true`): 351.208 bytes, con todo el
  articulado.
- El esquema de los campos se publica en `/resources/basesIMPO.json`.

Cada cuanto cambia: el Banco de Datos se actualiza con el Diario Oficial; la concordancia y las
notas de una norma vieja se revisan, y `leyenda` dice «Documento Actualizado» cuando la versión
publicada lo está. El lector devuelve lo que la fuente publica; no compara versiones.

Las trampas, y por qué el lector las corta
------------------------------------------
1. **Un número inexistente no da 404: da 200 con HTML.** `leyes/19999-2020?json=true` respondió
   `200` con la página de error del sitio (4.450 bytes); `decretos/2007-150` respondió `404` con
   otra página de 92 KB. El lector no mira el código: exige un cuerpo JSON con `tipoNorma` y lo
   rechaza mostrando el comienzo del cuerpo cuando no lo es.
2. **El JSON no es UTF-8.** La respuesta declara `ISO-8859-1`; decodificada como UTF-8 falla en el
   primer «í» («Artículo»). El lector intenta UTF-8 y cae a `ISO-8859-1`, el charset declarado: un
   cambio futuro de codificación no rompe la lectura y una latin-1 con acentos nunca pasa por UTF-8.
3. **La búsqueda por texto no existe como JSON.** `/bases/search` fue descontinuado (hoy redirige a
   Google CSE en HTML) y `/bases` devuelve HTML incluso con `Accept: application/json`. Por eso el
   lector recupera por número: buscar por texto sigue siendo `parlamento.leyes`, y este lector la
   complementa con el texto oficial.
4. **Títulos y notas traen HTML.** `titulosArticulo` usa `<br>` y `notasArticulo` trae `<b>` y
   enlaces: se desetiquetan y se normalizan los espacios, sin interpretar el HTML.
5. **No resuelve vigencia ni modificaciones.** Devuelve lo que IMPO publica en esa URL; no decide si
   la norma está vigente ni qué reformas le corresponden.
6. **La URL va número-año, al revés que los campos.** La forma medida es `leyes/19850-2019`;
   `leyes/2019-19850` contesta `200` con la misma página de error, sin JSON. El orden del path no
   sigue el de `tipoNorma`, `anioNorma` y `nroNorma`.
7. **Puede no ser JSON estricto.** El Código General del Proceso
   (`codigo-general-proceso/15982-1988`, medido el 26/12/2026: 829.529 bytes, 553 artículos) trae un
   `\\r` sin escapar dentro de `titulosArticulo`. Se aceptan saltos de línea y tabulaciones dentro de
   las cadenas, que terminan como un espacio; cualquier otro carácter de control se rechaza.

El contrato: `tipo`, `numero`, `anio`, `nombre`, `leyenda`, `promulgacion`, `publicacion`,
`firmantes`, `diario_oficial` y `articulos` (cada uno con `numero`, `titulo`, `texto`, `notas` y
`url` absoluta). Una norma sin articulado publicado se rechaza: es un lector de texto, no de
metadata.

Uso:
    python -m uydatos.impo_normas bajar datos/ley-19850.json leyes 2019 19850
    python -m uydatos.impo_normas leer datos/ley-19850.json
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
from typing import Any, Optional, Sequence

from uydatos import errores, red, registro
from uydatos.errores import DatosInvalidos

URL = "https://www.impo.com.uy/bases"
CHARSET = "iso-8859-1"
CAMPOS = ("tipoNorma", "nroNorma", "anioNorma", "nombreNorma")

_SLUG = re.compile(r"[a-z][a-z0-9-]*")
_CIERRES = re.compile(r"</[^>]*>")
_ETIQUETAS = re.compile(r"<[^>]*>")
#: Los caracteres de control que no son salto de línea ni tabulación.
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


class NormaInvalida(DatosInvalidos):
    """El archivo no es una norma JSON de IMPO."""


def _texto(valor: Any) -> str:
    """El texto sin etiquetas HTML y con los espacios normalizados.

    Las aperturas dejan su espacio (un `<br>` separa palabras); los cierres no (un `</a>` pegado a
    un punto no inventa «Internacional .»).
    """
    sin_cierres = _CIERRES.sub("", str(valor or ""))
    return " ".join(html.unescape(_ETIQUETAS.sub(" ", sin_cierres)).split())


def _url(tipo: str, anio: int, nro: str) -> str:
    """La URL de la norma. Rechaza una entrada que no puede ser una página del Banco de Datos."""
    if not isinstance(tipo, str) or not _SLUG.fullmatch(tipo):
        raise NormaInvalida(f"tipo {tipo!r}: se espera un nombre de base en minúsculas, como «leyes»")
    if isinstance(anio, bool) or not isinstance(anio, int) or not (1830 <= anio <= 2100):
        raise NormaInvalida(f"año {anio!r}: se espera un entero entre 1830 y 2100")
    numero = str(nro).strip()
    if not (numero.isascii() and numero.isdigit()):
        raise NormaInvalida(f"número {nro!r}: se espera solo dígitos, sin puntos ni guiones")
    return f"{URL}/{tipo}/{numero}-{anio}?json=true"


def pedido(tipo: str, anio: int, nro: str):
    """El pedido armado de la norma. Los tests miran su `User-Agent`; `descargar()` sale por `red.bajar()`."""
    return red.pedido(_url(tipo, anio, nro))


def descargar(destino: Path, tipo: str, anio: int, nro: str) -> Path:
    """Baja la norma a `destino`. **Única función que sale a la red.**"""
    return red.bajar(_url(tipo, anio, nro), destino)


def _decodificar(crudo: bytes) -> str:
    """UTF-8 si se puede; si no, el `ISO-8859-1` que declara la fuente."""
    try:
        return crudo.decode("utf-8")
    except UnicodeDecodeError:
        return crudo.decode(CHARSET)


def leer(ruta: Path) -> dict[str, Any]:
    """La norma del archivo, con su metadata y el texto de cada artículo. Rechaza en vez de arreglar."""
    ruta = Path(ruta)
    if not ruta.is_file():
        raise NormaInvalida(f"{ruta}: el archivo no está en el disco")
    crudo = ruta.read_bytes()
    texto = _decodificar(crudo)
    if texto.lstrip().startswith("<"):
        raise NormaInvalida(
            f"{ruta.name}: llegó HTML, no JSON (la fuente contesta 200 con una página de error): "
            f"{texto.lstrip()[:80]!r}"
        )
    control = _CONTROL.search(texto)
    if control:
        raise NormaInvalida(f"{ruta.name}: carácter de control {control.group()!r} en la posición {control.start()}")
    try:
        # `strict=False`: la fuente deja saltos sin escapar dentro de las cadenas (trampa 7).
        datos = errores.json_finito(texto, strict=False)
    except json.JSONDecodeError as e:
        raise NormaInvalida(f"{ruta.name}: JSON ilegible ({e})") from None
    if not isinstance(datos, dict):
        raise NormaInvalida(f"{ruta.name}: se esperaba un objeto y llegó {type(datos).__name__}")
    faltan = [c for c in CAMPOS if not str(datos.get(c) or "").strip()]
    if faltan:
        raise NormaInvalida(f"{ruta.name}: sin {', '.join(faltan)}; trae {sorted(datos)}")
    try:
        anio = int(datos["anioNorma"])
    except (TypeError, ValueError, OverflowError):
        raise NormaInvalida(f"{ruta.name}: `anioNorma` {datos['anioNorma']!r} no es un año") from None
    if not (1830 <= anio <= 2100):
        raise NormaInvalida(f"{ruta.name}: `anioNorma` {anio} está fuera de 1830-2100")

    articulos = []
    for n, articulo in enumerate(datos.get("articulos") or [], 1):
        if not isinstance(articulo, dict):
            raise NormaInvalida(f"{ruta.name}: artículo {n} no es un objeto ({type(articulo).__name__})")
        for campo in ("nroArticulo", "tituloArticulo", "textoArticulo"):
            if not str(articulo.get(campo) or "").strip():
                raise NormaInvalida(f"{ruta.name}: artículo {n} sin `{campo}`")
        relativa = str(articulo.get("urlArticulo") or "").strip()
        articulos.append(
            {
                "numero": str(articulo["nroArticulo"]).strip(),
                "titulo": _texto(articulo["tituloArticulo"]),
                "texto": _texto(articulo["textoArticulo"]),
                "notas": _texto(articulo.get("notasArticulo")),
                "url": f"https://www.impo.com.uy{relativa}" if relativa.startswith("/") else (relativa or None),
            }
        )
    if not articulos:
        raise NormaInvalida(f"{ruta.name}: sin articulado publicado; es un lector de texto, no de metadata")

    return {
        "tipo": str(datos["tipoNorma"]).strip(),
        "numero": str(datos["nroNorma"]).strip(),
        "anio": anio,
        "nombre": _texto(datos["nombreNorma"]),
        "leyenda": _texto(datos.get("leyenda")),
        "promulgacion": str(datos.get("fechaPromulgacion") or "").strip() or None,
        "publicacion": str(datos.get("fechaPublicacion") or "").strip() or None,
        "firmantes": _texto(datos.get("firmantes")) or None,
        "diario_oficial": str(datos.get("urlVerImagen") or "").strip() or None,
        "articulos": articulos,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.impo_normas", description=__doc__.splitlines()[0])
    ap.add_argument("orden", choices=["bajar", "leer"])
    ap.add_argument("archivo", type=Path)
    ap.add_argument("tipo", nargs="?", help="nombre de la base, por ejemplo leyes o constitucion")
    ap.add_argument("anio", nargs="?", type=int)
    ap.add_argument("nro", nargs="?", help="número de la norma o aviso")
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        if args.tipo is None or args.anio is None or args.nro is None:
            ap.error("bajar necesita tipo, año y número: bajar archivo.json leyes 2019 19850")
        print(f"bajado {descargar(args.archivo, args.tipo, args.anio, args.nro)}")
        return 0
    norma = leer(args.archivo)
    print(f"{norma['tipo']} {norma['numero']}/{norma['anio']}: {norma['nombre']}")
    print(f"{len(norma['articulos'])} artículos · publicado {norma['publicacion'] or 'sin fecha'}")
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "impo_normas",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-13",
    "trampa": (
        "Un número inexistente contesta 200 con HTML (no 404), el JSON no es UTF-8 sino ISO-8859-1, y la "
        "búsqueda por texto ya no existe como JSON: /bases/search redirige a Google CSE y /bases es HTML."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """La ley 19.850/2019 no cambia: la forma de su articulado sirve de referencia semana a semana."""
    ruta = descargar(d / "ley-19850.json", "leyes", 2019, "19850")
    return {"ruta": ruta, **registro.forma(leer(ruta)["articulos"])}
