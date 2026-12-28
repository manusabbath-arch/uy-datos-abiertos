"""Pizarra de granos de la Cámara Mercantil de Productos del País: precio por tonelada en US$ dos veces por semana.

La Cámara Mercantil publica, en <https://camaramercantil.com.uy/cereales-y-oleaginosas/>, un `.xlsx` con la
pizarra de cereales y oleaginosas: una fila por producto (trigo, maíz, sorgo, avena, cebada, girasol, soja,
canola y sus derivados) y una columna por fecha de publicación, con el precio puesto en Montevideo, en Nueva
Palmira o en establecimiento. **Medido el 24/12/2026** sobre el archivo del 23/12/2026
(`https://camaramercantil.com.uy/wp-content/uploads/2026/12/2026.12.23_MIERCOLES.xlsx`, 49.254 bytes,
sha256 `3c66c74f33fadf9b70112fc5d776fdbc734c86562f26d98973534d67e86ee5b6`): XLSX (ZIP OOXML, sin codificación ni
delimitador de texto), dos hojas (`ESPAÑOL`, `ENGLISH`), 45 filas x 96 columnas en la hoja `ESPAÑOL`; 95 fechas de
2025-12-19 a 2026-12-23, 9 filas de grupo y **34 productos**: 3.230 celdas de precio, de las cuales 587 son un
número, 642 un rango en texto, 1.561 dicen «Nominal» y 440 son asteriscos. El archivo anterior, del 19/12/2025
(45.709 bytes, sha256 `3360890191ae91744d88ab3d506970345c808fd9d932d2969e99b5daa41375b9`), trae 32 productos,
96 fechas y 6 celdas vacías.

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **La URL cambia dos veces por semana y la página apila todos los años.** Los archivos fechados siguen
   `wp-content/uploads/AAAA/MM/AAAA.MM.DD_MIERCOLES.xlsx` (o `_VIERNES`), junto a los viejos
   (`WEB-CEREALES-2024-7.xlsx`, `Cereales-y-Oleaginosas-2021-1.xlsx`, `.xls` de 2014 a 2019). Una URL fija se
   rompe el miércoles siguiente: `url_vigente` los saca de la página y elige **el más reciente por la fecha del
   nombre**, no por el orden del HTML; rechaza si no hay ninguno, si la fecha del nombre no existe (2026.13.40) o si
   dos enlaces traen la misma fecha. Si la página no responde, queda la última URL medida. Si responde el
   cortafuegos del sitio («One moment, please…», con HTTP 200), levanta `red.ErrorDeRed`: no es la fuente.
2. **El día de la semana del nombre (y de la fila 1) no es el día real.** Medido en el archivo del 23/12/2026:
   2026-02-17 (martes) está rotulado «Miércoles», 2026-07-16 (jueves) «Viernes» y 2026-09-15 (martes)
   «Miércoles». La fecha es la de la **fila 2**; la etiqueta de la fila 1 se valida (`viernes`/`miércoles`, con
   espacios recortados: el archivo del 19/12/2025 trae un «Miércoles » con cola) y no se usa para nada.
3. **Dos hojas que no dicen lo mismo.** `ENGLISH` repite la pizarra traducida con dos celdas distintas (BW12 y
   BX12 del maíz: rango en castellano y número en inglés) y un «Viernes» suelto en CA1. Se lee solo `ESPAÑOL`.
4. **No es una tabla: es una matriz con filas de grupo.** La columna A trae 9 filas de grupo sin precios
   (`Trigo`, `Maíz`, `Sorgo`, `Avena`, `Alpiste…`, `Cebada`, `Girasol`, `Soja`, `Canola`) y 34 filas de producto
   con la descripción reglamentaria larga (grado, humedad, decreto, zafra). **Alpiste es grupo sin ningún producto
   debajo** (medido): no aporta filas y el lector no le inventa una. El grupo se arrastra como `rubro`; un producto
   antes de cualquier grupo, sin nombre o repetido rechaza. La posición **no es una columna**: está en el texto
   (`MONTEVIDEO`, `Nueva Palmira`, `Establecimiento`) y 9 productos no la nombran (`posicion` es `None`); un texto
   que nombrara dos se rechaza. **El producto solo no identifica la fila**: la descripción «Exportación: Puesta en
   Nueva Palmira o su equivalente a levantar - Compradores - ZAFRA NUEVA 2026/2027» aparece igual bajo Soja y bajo
   Canola (33 textos distintos para 34 filas); la clave es `(rubro, producto)`.
5. **La pizarra no tiene celdas vacías para decir «no hay precio».** Escribe «Nominal» (1.561) o asteriscos
   (270 con `*****` y 170 con `******`: el número cambia y no significa otra cosa), y los rangos van en texto
   (`180/190`, 642). Una celda vacía —medido: 0 en el archivo del 23/12/2026 y 6 en el del 19/12/2025— es `vacio`
   con precio `None`, nunca 0. Ningún estado sin precio devuelve un número.
6. **Un precio imposible publicado: 180190.** U6 (trigo exportación granel, Nueva Palmira, 2026-03-18) dice
   `180190`, probable concatenación de 180 y 190; todos los demás precios medidos van de 170 a 575 y los rangos
   de 160 a 550. El lector **no lo corrige ni le pone tope**: lo devuelve tal cual (el máximo de la serie son
   estos 180190) y lo documenta acá. Solo rechaza un precio no positivo, infinito, `NaN` o booleano.
7. **No hay decimales: ni coma ni punto.** Medido en los dos archivos: 0 celdas con decimales; los precios son
   enteros y los rangos, enteros en texto. Un «180,5» se rechaza en vez de adivinar si la coma es decimal o de
   miles; si la fuente empieza a publicar decimales, el rechazo lo avisa.
8. **La zafra es texto libre dentro del producto** (`DISPONIBLE`, `ZAFRA NUEVA 2026/2027`, `Zafra 2024`): el
   lector conserva la descripción normalizada (sin `\xa0` ni espacios dobles) y no la parsea. Tampoco inventa
   «sin cambios»: no existe esa marca en la planilla.
9. **La Cámara no declara licencia ni términos de uso** (medido el 24/12/2026: la página y el pie no enlazan
   términos, condiciones ni licencia). El sello queda con `licencia=None`: no se le atribuye la de otros sitios.

Contrato de `leer()`
--------------------
Devuelve una fila por (producto, fecha), ordenadas por fecha y, dentro de cada fecha, en el orden de la pizarra:

- `rubro`: el grupo de la columna A (`Trigo`, `Maíz`, …).
- `producto`: la descripción del producto, con espacios colapsados y sin `\xa0`.
- `posicion`: `montevideo`, `nueva_palmira`, `establecimiento` o `None` si el texto no la declara.
- `fecha`: `AAAA-MM-DD`, de la fila 2.
- `estado`: `precio` (un número), `rango` (texto `a/b`), `nominal` («Nominal»), `sin_precio` (asteriscos) o
  `vacio` (celda en blanco).
- `precio_usd_t`: el precio por tonelada en US$ cuando `estado` es `precio`; si no, `None`. **Sin rango**: el
  180190 medido y la serie de 30 años no dejan un tope honesto.
- `minimo_usd_t`, `maximo_usd_t`: los extremos del rango cuando `estado` es `rango` (se exige `minimo <= maximo`
  y ambos positivos); si no, `None`.

Rechaza el archivo entero (`CamaraInvalido`) si falta la hoja `ESPAÑOL`, cambia A1, una columna no es viernes
ni miércoles (también si hay una columna de más, porque no trae etiqueta), una fecha no es fecha o viene repetida
o fuera de orden, un precio es `<= 0`/infinito/`NaN`/booleano, un texto no es precio, rango, «Nominal» ni
asteriscos, un rango está invertido, o una fila trae precios sin producto o con producto repetido.

Uso:
    python -m uydatos.camara_granos bajar datos/granos.xlsx
    python -m uydatos.camara_granos ver datos/granos.xlsx 2026-12-23
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Optional, Sequence

from uydatos import errores, hojas, procedencia, red, registro
from uydatos.errores import DatosInvalidos

PAGINA = "https://camaramercantil.com.uy/cereales-y-oleaginosas/"
HOJA = "ESPAÑOL"
CABECERA = "Producto por tonelada en U$S"
# La fila 1 rotula el día de la semana; se valida que sea uno de estos dos y no se usa como fecha.
ETIQUETAS = ("viernes", "miércoles")
# La última URL medida, por si la página no responde. Cambia dos veces por semana.
URL_RESPALDO = "https://camaramercantil.com.uy/wp-content/uploads/2026/12/2026.12.23_MIERCOLES.xlsx"
COLUMNAS = (
    "rubro",
    "producto",
    "posicion",
    "fecha",
    "estado",
    "precio_usd_t",
    "minimo_usd_t",
    "maximo_usd_t",
)
POSICIONES = (
    ("montevideo", "montevideo"),
    ("nueva palmira", "nueva_palmira"),
    ("establecimiento", "establecimiento"),
)
_DIA = re.compile(r"(?P<anio>\d{4})\.(?P<mes>\d{2})\.(?P<dia>\d{2})_(?P<dia_semana>MIERCOLES|VIERNES)\.xlsx")
_ENLACE = re.compile(
    r'href="(?P<url>(?:https?://[^"]+)?/wp-content/uploads/\d{4}/\d{2}/\d{4}\.\d{2}\.\d{2}_(?:MIERCOLES|VIERNES)\.xlsx)"'
)
# La página de espera del cortafuegos del sitio, medida el 24/12/2026 en `camara_raciones`: HTTP 200 y HTML.
_CORTAFUEGOS = b"one moment, please"
_TITULO = re.compile(r"<title[^>]*>(.*?)</title>", re.S | re.I)
_RANGO = re.compile(r"(\d+)/(\d+)")


class CamaraInvalido(DatosInvalidos):
    """La planilla o la página no tienen la forma que el lector exige."""


def _texto(celda: object) -> str:
    """La celda como texto: `\\xa0` a espacio y espacios colapsados (`None` es texto vacío)."""
    if celda is None:
        return ""
    return " ".join(str(celda).replace("\xa0", " ").split())


def _posicion(producto: str, archivo: str, fila: int) -> Optional[str]:
    """Dónde se pone el producto, leído del texto de la descripción; `None` si no lo dice."""
    bajo = producto.lower()
    halladas = [nombre for patron, nombre in POSICIONES if patron in bajo]
    if len(halladas) > 1:
        raise CamaraInvalido(
            f"{archivo}: fila {fila}: el producto {producto!r} nombra dos posiciones ({', '.join(halladas)})"
        )
    return halladas[0] if halladas else None


def _valor(celda: object, donde: str) -> tuple[str, Optional[float], Optional[float], Optional[float]]:
    """El estado y los números de una celda de la pizarra: `(estado, precio, minimo, maximo)`."""
    if celda is None:
        return ("vacio", None, None, None)
    if isinstance(celda, bool):
        raise CamaraInvalido(f"{donde}: {celda!r} es booleano, no un precio")
    if isinstance(celda, (int, float)):
        valor = float(celda)
        if not math.isfinite(valor) or not valor > 0:
            raise CamaraInvalido(f"{donde}: {celda!r} no es un número positivo")
        return ("precio", valor, None, None)
    if isinstance(celda, str):
        texto = " ".join(celda.split())
        if texto.lower() == "nominal":
            return ("nominal", None, None, None)
        if texto and set(texto) == {"*"}:
            return ("sin_precio", None, None, None)
        rango = _RANGO.fullmatch(texto)
        if rango:
            minimo, maximo = float(rango[1]), float(rango[2])
            if not (minimo > 0 and maximo > 0):
                raise CamaraInvalido(f"{donde}: el rango {texto} no trae dos números positivos")
            if minimo > maximo:
                raise CamaraInvalido(f"{donde}: el rango {texto} está invertido")
            return ("rango", None, minimo, maximo)
        raise CamaraInvalido(f"{donde}: el texto «{texto}» no es un precio, un rango ni «Nominal»")
    raise CamaraInvalido(f"{donde}: la celda {celda!r} no es un precio")


def leer(ruta: Path) -> list[dict]:
    """Los precios de la pizarra de granos: una fila por (producto, fecha), ordenadas por fecha y en el orden de
    la planilla. Ver el contrato y las trampas en el docstring del módulo."""
    ruta = Path(ruta)
    try:
        if HOJA not in hojas.nombres(ruta):
            raise CamaraInvalido(f"{ruta.name}: no tiene la hoja `{HOJA}`: {hojas.nombres(ruta)}")
        filas = hojas.leer(ruta, HOJA)
    except hojas.HojasInvalido as e:
        raise CamaraInvalido(str(e)) from None
    if len(filas) < 3:
        raise CamaraInvalido(f"{ruta.name}: trae {len(filas)} filas, no es la pizarra de granos")
    cabecera = filas[0]
    if _texto(cabecera[0] if cabecera else None) != CABECERA:
        raise CamaraInvalido(
            f"{ruta.name}: la celda A1 es {_texto(cabecera[0] if cabecera else None)!r}, se esperaba {CABECERA!r}"
        )
    fechas: list[date] = []
    rotulos = filas[1]
    for columna in range(1, len(cabecera)):
        etiqueta = _texto(cabecera[columna]).lower()
        if etiqueta not in ETIQUETAS:
            raise CamaraInvalido(
                f"{ruta.name}: la columna {columna + 1} no declara viernes ni miércoles sino {etiqueta!r}"
            )
        celda = rotulos[columna] if columna < len(rotulos) else None
        if not isinstance(celda, (datetime, date)) or isinstance(celda, bool):
            raise CamaraInvalido(f"{ruta.name}: la fecha de la columna {columna + 1} {celda!r} no es una fecha")
        if isinstance(celda, datetime) and (celda.hour, celda.minute, celda.second) != (0, 0, 0):
            raise CamaraInvalido(f"{ruta.name}: la fecha {celda!r} de la columna {columna + 1} trae hora")
        fecha = celda.date() if isinstance(celda, datetime) else celda
        if fechas:
            if fecha == fechas[-1]:
                raise CamaraInvalido(f"{ruta.name}: {fecha.isoformat()} aparece dos veces")
            if fecha < fechas[-1]:
                raise CamaraInvalido(
                    f"{ruta.name}: las fechas no están en orden: {fecha.isoformat()} después de "
                    f"{fechas[-1].isoformat()}"
                )
        fechas.append(fecha)
    if len(fechas) < 20:
        raise CamaraInvalido(f"{ruta.name}: trae {len(fechas)} fechas, no es la pizarra semanal de granos")

    rubro: Optional[str] = None
    productos: list[dict] = []
    vistos: set[tuple[str, str]] = set()
    for numero, fila in enumerate(filas[2:], 3):
        nombre = _texto(fila[0] if fila else None)
        celdas = list(fila[1 : 1 + len(fechas)])
        celdas += [None] * (len(fechas) - len(celdas))
        if all(c is None for c in celdas):
            if nombre:
                rubro = nombre  # fila de grupo: no es un producto
            continue
        if not nombre:
            raise CamaraInvalido(f"{ruta.name}: fila {numero}: tiene precios y no dice el producto")
        if rubro is None:
            raise CamaraInvalido(f"{ruta.name}: fila {numero}: el producto {nombre!r} aparece antes de cualquier grupo")
        if (rubro, nombre) in vistos:
            raise CamaraInvalido(f"{ruta.name}: fila {numero}: {rubro} / {nombre!r} aparece dos veces")
        vistos.add((rubro, nombre))
        valores = []
        for fecha, celda in zip(fechas, celdas):
            donde = f"{ruta.name}: fila {numero}, columna {fecha.isoformat()}, {nombre!r}"
            valores.append(_valor(celda, donde))
        productos.append(
            {
                "rubro": rubro,
                "producto": nombre,
                "posicion": _posicion(nombre, ruta.name, numero),
                "valores": valores,
            }
        )
    if len(productos) < 10:
        raise CamaraInvalido(f"{ruta.name}: trae {len(productos)} productos, no es la pizarra de granos")

    salida: list[dict] = []
    for indice, fecha in enumerate(fechas):
        iso = fecha.isoformat()
        for producto in productos:
            estado, precio, minimo, maximo = producto["valores"][indice]
            salida.append(
                {
                    "rubro": producto["rubro"],
                    "producto": producto["producto"],
                    "posicion": producto["posicion"],
                    "fecha": iso,
                    "estado": estado,
                    "precio_usd_t": precio,
                    "minimo_usd_t": minimo,
                    "maximo_usd_t": maximo,
                }
            )
    return salida


def _enlaces(html: str, pagina: str) -> list[tuple[date, str]]:
    """Los `.xlsx` fechados de la página, con la fecha que sale de su nombre. Rechaza fechas imposibles."""
    candidatos: list[tuple[date, str]] = []
    for url in sorted(set(_ENLACE.findall(html))):
        if url.startswith("/"):
            url = "https://camaramercantil.com.uy" + url
        nombre = _DIA.search(url)
        if nombre is None:  # el patrón del href ya lo exige; se deja por si cambia el recorte
            continue
        try:
            fecha = date(int(nombre["anio"]), int(nombre["mes"]), int(nombre["dia"]))
        except ValueError:
            raise CamaraInvalido(
                f"{pagina}: el nombre {url.rsplit('/', 1)[-1]} no es una fecha: "
                f"{nombre['anio']}-{nombre['mes']}-{nombre['dia']}"
            ) from None
        candidatos.append((fecha, url))
    return candidatos


def _exigir_respuesta(cuerpo: bytes, url: str) -> None:
    """Levanta `red.ErrorDeRed` si `cuerpo` es la página de espera del cortafuegos, que llega con HTTP 200."""
    if _CORTAFUEGOS in cuerpo.lower():
        raise red.ErrorDeRed(f"{url}: respondio el cortafuegos («One moment, please…»), no la Cámara")


def url_vigente() -> str:
    """La URL del `.xlsx` fechado más reciente que publica la Cámara, sacada de su página. **Sale a la red.**"""
    try:
        cuerpo = red.pedir(PAGINA)
    except OSError:
        return URL_RESPALDO
    _exigir_respuesta(cuerpo, PAGINA)
    html = cuerpo.decode("utf-8", "replace")
    candidatos = _enlaces(html, PAGINA)
    if not candidatos:
        titulo = _TITULO.search(html)
        llego = " ".join(titulo[1].split())[:80] if titulo else "sin título"
        raise CamaraInvalido(
            f"{PAGINA}: 0 enlaces a un .xlsx fechado (AAAA.MM.DD_MIERCOLES|VIERNES.xlsx); "
            f"llegó {llego!r}, {len(cuerpo)} bytes"
        )
    ultima = max(fecha for fecha, _ in candidatos)
    elegidos = sorted({url for fecha, url in candidatos if fecha == ultima})
    if len(elegidos) != 1:
        raise CamaraInvalido(f"{PAGINA}: dos enlaces con la fecha {ultima.isoformat()}: {elegidos}")
    return elegidos[0]


def descargar(destino: Path, url: Optional[str] = None) -> Path:
    """Baja la pizarra a `destino`. Si llega la página del cortafuegos, la borra y avisa. **Sale a la red.**"""
    url = url or url_vigente()
    ruta = red.bajar(url, destino)
    if ruta.exists():
        with ruta.open("rb") as f:
            inicio = f.read(20_000)
        if not inicio.startswith(b"PK"):
            try:
                _exigir_respuesta(inicio, url)
            except red.ErrorDeRed:
                ruta.unlink()
                raise
    return ruta


def sello(ruta: Path, *, url: Optional[str] = None, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas.

    La Cámara no declara licencia: `licencia` queda en `None`."""
    return procedencia.sello(
        "Cámara Mercantil de Productos del País, pizarra de granos", ruta=Path(ruta), url=url, filas=filas
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.camara_granos", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la pizarra de granos (sale a la red)")
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="los precios cotizados de una fecha")
    v.add_argument("archivo", type=Path)
    v.add_argument("fecha")
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.destino))
        return 0
    try:
        filas = leer(args.archivo)
    except (CamaraInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    fechas = sorted({f["fecha"] for f in filas})
    dia = [f for f in filas if f["fecha"] == args.fecha]
    if not dia:
        print(f"rechazado: la fecha {args.fecha} no está en el archivo ({fechas[0]} a {fechas[-1]})", file=sys.stderr)
        return 1
    cotizados = [f for f in dia if f["estado"] in ("precio", "rango")]
    print(f"# {len(fechas)} fechas, {fechas[0]} a {fechas[-1]}")
    print(f"# {args.fecha}: {len(cotizados)} cotizados de {len(dia)} productos")
    for f in cotizados:
        if f["estado"] == "precio":
            valor = f"{f['precio_usd_t']:.0f}"
        else:
            valor = f"{f['minimo_usd_t']:.0f}/{f['maximo_usd_t']:.0f}"
        print(f"{f['rubro']} | {f['producto']} | {valor} US$/t")
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "camara_granos",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-24",
    "trampa": (
        "La URL cambia dos veces por semana y la página apila todos los años; la fila 2 trae las fechas y la "
        "etiqueta del día de la semana miente (2026-02-17 es martes y dice Miércoles); los precios son enteros, "
        "rangos «a/b» en texto, «Nominal» o asteriscos de 5 y 6, y un 180190 en U6 no se corrige."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """La pizarra de granos: 34 productos por 95 fechas (3.230 filas); la URL fechada se resuelve en la página."""
    ruta = descargar(d / "camara_granos.xlsx")
    return {"ruta": ruta, **registro.forma(leer(ruta))}
