"""Calendario de vencimientos de la DGI: las fechas de cada obligación del año, con sus prórrogas.

La DGI publica el calendario general como una página (`gub.uy/direccion-general-impositiva`, «Vencimientos
2026. Calendario general actualizado»): 28 ordinales y 23 tablas, de las más generales (CEDE, NO CEDE, entes
autónomos) a las de un solo impuesto (IVA mínimo, IMESI, ANCAP, enseñanza primaria). Medido el 09/12/2026.

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **Las tablas mensuales no traen el mes en cada celda.** Dicen «22», y el mes está en la columna (`E F M A M
   J J A S O N D`). Las tablas CEDE y NO CEDE agregan una primera columna «Dígitos» con la fila «TODOS».
   Se arman las fechas por posición y se rechaza una cabecera que no sea esa secuencia o una fila que no
   dé 12 columnas.
2. **El atributo `data-title` de las celdas está corrido una columna.** En CEDE y NO CEDE la primera celda
   de datos (enero) viene rotulada «Dígitos» y diciembre se queda sin rótulo propio. Quien lea las
   etiquetas de las celdas en vez de la posición de la cabecera pone cada fecha un mes antes. No se usa.
3. **La fecha con asterisco es una prórroga.** `23(*)` o `25 de febrero (*)` remite a una nota al pie con
   el número de la resolución de la DGI que la fija (`956/2026`). Los asteriscos se reinician en cada
   ordinal: `(*)` de CEDE no es el `(*)` de NO CEDE. Una marca sin nota se rechaza. La página no dice si
   la fecha de la celda ya es la prorrogada: se devuelve la que muestra y la resolución, sin deducir la
   original.
4. **El mes de la columna es el del vencimiento, no el del período.** La fuente no dice a qué períodos
   corresponde cada columna de las tablas generales (eso lo fija la norma de cada impuesto); las tablas que
   sí lo dicen (`IVA mínimo`: «Diciembre 2025» vence «20 de enero») traen período y fecha por separado.
5. **No todo es una fecha.** Hay rangos («15 de abril al 31 de agosto», «Entre el 2 de enero y el 29 de mayo
   de 2026»), cuotas, dígitos de RUC («0-1-2-3», «4-5-6») y un cuadro residual sin rótulos de mes. Lo que no
   es una fecha única sale con `fecha: None` y su texto intacto; no se interpreta.
6. **Una tabla no dice a quién aplica; lo dice el párrafo anterior.** En el ordinal 18 hay dos cuadros con
   fechas distintas, y el segundo es de las instituciones de asistencia médica colectiva. Cada tabla trae su
   `contexto` (el párrafo que la precede), para no asociar un calendario con el grupo equivocado.
7. **La página no trae fecha de actualización**: la copia vale desde que se bajó (la DGI prorroga por
   resolución a lo largo del año).

Uso:
    python -m uydatos.dgi_vencimientos bajar vencimientos.html
    python -m uydatos.dgi_vencimientos ver vencimientos.html 3
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Optional, Sequence

from uydatos import errores, procedencia, red, registro
from uydatos.cobertura import Cobertura, calcular
from uydatos.errores import DatosInvalidos

URL = (
    "https://www.gub.uy/direccion-general-impositiva/comunicacion/publicaciones/"
    "vencimientos-2026-calendario-general-actualizado"
)
MESES_LETRA = ("E", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D")
_MESES = {
    "enero": 1,
    "febrero": 2,
    "marzo": 3,
    "abril": 4,
    "mayo": 5,
    "junio": 6,
    "julio": 7,
    "agosto": 8,
    "setiembre": 9,
    "septiembre": 9,
    "octubre": 10,
    "noviembre": 11,
    "diciembre": 12,
}
_MARCA = re.compile(r"\(\s*(\*+)\s*\)")
_NOTA = re.compile(r"^\(\s*(\*+)\s*\)\s*(.+)$")
_RESOLUCION = re.compile(r"[Rr]esoluci[oó]n(?:\s+DGI)?\s+N[º°o.]*\s*(\d+/\d{4})")
_ORDINAL = re.compile(r"^(\d{1,2})\.\s*(.+)$")
_SOLO_DIA = re.compile(r"^(\d{1,2})$")
_DIA_MES = re.compile(r"^(\d{1,2}) de ([a-záéíóú]+)(?: de (\d{4}))?$", re.I)
_BARRAS = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_TITULO = re.compile(r"^Vencimientos (\d{4})$")


class VencimientosInvalido(DatosInvalidos):
    """La página no tiene la forma que el lector exige."""


class _Pagina(HTMLParser):
    """Eventos en orden: títulos, párrafos y tablas (con sus filas de celdas `th`/`td`)."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.eventos: list[tuple[str, Any]] = []
        self._buf: Optional[str] = None
        self._tag = ""
        self._tabla: Optional[dict] = None
        self._fila: Optional[list[dict]] = None
        self._celda: Optional[dict] = None

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag == "table":
            self._tabla = {"caption": "", "filas": []}
        elif tag == "caption" and self._tabla is not None:
            self._buf, self._tag = "", "caption"
        elif tag == "tr" and self._tabla is not None:
            self._fila = []
        elif tag in ("td", "th") and self._fila is not None:
            self._celda = {"es_th": tag == "th", "texto": ""}
        elif tag in ("h1", "h2", "h3", "h4", "h5", "p") and self._tabla is None:
            self._buf, self._tag = "", tag

    def handle_endtag(self, tag: str) -> None:
        if tag == "caption" and self._tag == "caption" and self._tabla is not None:
            self._tabla["caption"] = " ".join((self._buf or "").split())
            self._buf, self._tag = None, ""
        elif tag in ("td", "th") and self._celda is not None and self._fila is not None:
            self._celda["texto"] = " ".join(self._celda["texto"].split())
            self._fila.append(self._celda)
            self._celda = None
        elif tag == "tr" and self._fila is not None and self._tabla is not None:
            self._tabla["filas"].append(self._fila)
            self._fila = None
        elif tag == "table" and self._tabla is not None:
            self.eventos.append(("tabla", self._tabla))
            self._tabla = None
        elif tag == self._tag and self._buf is not None and tag in ("h1", "h2", "h3", "h4", "h5", "p"):
            texto = " ".join(self._buf.split())
            if texto:
                self.eventos.append((tag, texto))
            self._buf, self._tag = None, ""

    def handle_data(self, data: str) -> None:
        if self._celda is not None:
            self._celda["texto"] += data
        elif self._buf is not None:
            self._buf += data


def _celda(texto: str, anio: int, mes_de_columna: Optional[int], donde: str, notas: dict[str, str]) -> dict:
    """`{texto, fecha, resolucion}`: la fecha solo si es una fecha única; la resolución si trae marca."""
    marcas = _MARCA.findall(texto)
    limpio = " ".join(_MARCA.sub("", texto).split())
    resolucion = None
    if marcas:
        if len(marcas) > 1:
            raise VencimientosInvalido(f"{donde}: la celda {texto!r} trae más de una marca")
        if marcas[0] not in notas:
            raise VencimientosInvalido(f"{donde}: la marca ({marcas[0]}) de {texto!r} no tiene nota al pie")
        resolucion = notas[marcas[0]]
    fecha: Optional[date] = None
    try:
        if (m := _SOLO_DIA.match(limpio)) and mes_de_columna:
            fecha = date(anio, mes_de_columna, int(m.group(1)))
        elif m := _DIA_MES.match(limpio):
            mes = _MESES.get(m.group(2).lower())
            if mes is not None:
                fecha = date(int(m.group(3)) if m.group(3) else anio, mes, int(m.group(1)))
        elif m := _BARRAS.match(limpio):
            fecha = date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    except ValueError:
        raise VencimientosInvalido(f"{donde}: {texto!r} no es una fecha que exista") from None
    return {"texto": texto, "fecha": fecha.isoformat() if fecha else None, "resolucion": resolucion}


def _notas(parrafos: list[str], donde: str) -> dict[str, str]:
    """`{'*': '956/2026', ...}` de las notas al pie que siguen a una tabla."""
    notas: dict[str, str] = {}
    for p in parrafos:
        m = _NOTA.match(p)
        if not m:
            continue
        r = _RESOLUCION.search(m.group(2))
        if not r:
            raise VencimientosInvalido(f"{donde}: la nota ({m.group(1)}) {m.group(2)[:60]!r} no cita una resolución")
        if m.group(1) in notas and notas[m.group(1)] != r.group(1):
            raise VencimientosInvalido(f"{donde}: la marca ({m.group(1)}) remite a dos resoluciones distintas")
        notas[m.group(1)] = r.group(1)
    return notas


def _tabla(crudo: dict, anio: int, notas: dict[str, str], donde: str, contexto: Optional[str] = None) -> dict:
    filas = crudo["filas"]
    if not filas:
        raise VencimientosInvalido(f"{donde}: tabla vacía")
    primera = [c["texto"] for c in filas[0]]
    letras = [t for t in primera if t in MESES_LETRA]
    es_mensual = len(primera) in (12, 13) and letras == list(MESES_LETRA)
    salida: list[dict] = []
    if es_mensual:
        con_etiqueta = len(primera) == 13
        if con_etiqueta and primera[0] in MESES_LETRA:
            raise VencimientosInvalido(f"{donde}: cabecera de 13 columnas que empieza con un mes: {primera}")
        for fila in filas[1:]:
            if len(fila) != len(primera):
                raise VencimientosInvalido(f"{donde}: fila de {len(fila)} celdas bajo una cabecera de {len(primera)}")
            datos = fila[1:] if con_etiqueta else fila
            salida.append(
                {
                    "etiqueta": fila[0]["texto"] if con_etiqueta else None,
                    "celdas": [
                        {"columna": MESES_LETRA[i], "mes": i + 1, **_celda(c["texto"], anio, i + 1, donde, notas)}
                        for i, c in enumerate(datos)
                    ],
                }
            )
        encabezado: Optional[list[str]] = primera
    else:
        tiene_cabecera = bool(filas[0]) and all(c["es_th"] for c in filas[0])
        encabezado = primera if tiene_cabecera else None
        for fila in filas[1 if tiene_cabecera else 0 :]:
            if not fila:
                raise VencimientosInvalido(f"{donde}: fila sin celdas")
            resto = fila[1:] if len(fila) > 1 else fila
            salida.append(
                {
                    "etiqueta": fila[0]["texto"] if len(fila) > 1 else None,
                    "celdas": [
                        {"columna": None, "mes": None, **_celda(c["texto"], anio, None, donde, notas)} for c in resto
                    ],
                }
            )
    return {
        "caption": crudo["caption"],
        "contexto": contexto,
        "mensual": es_mensual,
        "encabezado": encabezado,
        "filas": salida,
    }


def _anio(eventos: list[tuple[str, Any]]) -> Optional[int]:
    for clase, valor in eventos:
        if clase == "h3" and (m := _TITULO.match(valor)):
            return int(m.group(1))
    return None


def leer(ruta: Path) -> dict:
    """`{"anio": 2026, "secciones": [{"ordinal", "titulo", "tablas": [...], "notas": [...]}]}`.

    Cada tabla trae `filas` de `{"etiqueta", "celdas": [{"columna", "mes", "texto", "fecha", "resolucion"}]}`.
    En las tablas mensuales `mes` es el número del mes de la columna y `fecha` la fecha completa.
    """
    ruta = Path(ruta)
    try:
        texto = ruta.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        raise VencimientosInvalido(f"{ruta.name}: no es UTF-8; la página de la DGI lo es") from None
    pagina = _Pagina()
    pagina.feed(texto)
    anio = _anio(pagina.eventos)
    if anio is None:
        raise VencimientosInvalido(f"{ruta.name}: no trae el título «Vencimientos AAAA»; ¿es la página del calendario?")
    secciones: list[dict] = []
    actual: Optional[dict] = None
    for clase, valor in pagina.eventos:
        if clase in ("h4", "h5"):
            m = _ORDINAL.match(valor)
            if m and clase == "h4":
                actual = {"ordinal": int(m.group(1)), "titulo": m.group(2), "_crudas": [], "_parrafos": []}
                secciones.append(actual)
            elif actual is not None:
                actual["titulo"] += f" / {valor}"
        elif clase == "tabla" and actual is not None:
            actual["_crudas"].append({"tabla": valor, "notas": [], "contexto": actual.pop("_ultimo_p", None)})
        elif clase == "p" and actual is not None:
            actual["_parrafos"].append(valor)
            if not _NOTA.match(valor):
                actual["_ultimo_p"] = valor  # lo que dice a quién aplica la tabla que viene
            if actual["_crudas"] and _NOTA.match(valor):
                actual["_crudas"][-1]["notas"].append(valor)
    if not secciones:
        raise VencimientosInvalido(f"{ruta.name}: no trae ningún ordinal")
    ordinales = [s["ordinal"] for s in secciones]
    if len(set(ordinales)) != len(ordinales):
        raise VencimientosInvalido(f"{ruta.name}: ordinales repetidos {ordinales}")
    for s in secciones:
        donde = f"{ruta.name}: ordinal {s['ordinal']}"
        s["tablas"] = [
            _tabla(c["tabla"], anio, _notas(c["notas"], donde), donde, c["contexto"]) for c in s.pop("_crudas")
        ]
        s.pop("_ultimo_p", None)
        s["notas"] = [p for p in s.pop("_parrafos") if not _NOTA.match(p)]
    return {"anio": anio, "secciones": secciones}


def descargar(destino: Path) -> Path:
    """Baja la página a `destino`. **Sale a la red.**"""
    return red.bajar(URL, destino)


def _resumen(celda: dict) -> str:
    return (celda["fecha"] or celda["texto"]) + (f" [{celda['resolucion']}]" if celda["resolucion"] else "")


_FUENTE = "DGI, calendario general de vencimientos"


def sello(ruta: Path, *, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello(_FUENTE, ruta=Path(ruta), url=URL, filas=filas)


def cobertura_temporal(calendario: dict) -> Cobertura:
    """Entre qué fechas vencen las obligaciones del calendario de `leer()`. Es prospectivo: no es un último dato."""
    fechas = (c["fecha"] for s in calendario["secciones"] for t in s["tablas"] for f in t["filas"] for c in f["celdas"])
    return calcular(
        _FUENTE,
        "diaria",
        ((date.fromisoformat(f), True) for f in fechas if f is not None),
        tipo="prospectivo",
        motivo=f"vencimientos con fecha del calendario {calendario['anio']}; los rangos en texto no cuentan",
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.dgi_vencimientos", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la página del calendario (sale a la red)")
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="lista las fechas de un ordinal de un archivo")
    v.add_argument("archivo", type=Path)
    v.add_argument("ordinal", type=int, nargs="?")
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.destino))
        return 0
    try:
        d = leer(args.archivo)
    except VencimientosInvalido as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    print(f"# calendario {d['anio']}: {len(d['secciones'])} ordinales")
    for s in d["secciones"]:
        if args.ordinal is not None and s["ordinal"] != args.ordinal:
            continue
        print(f"{s['ordinal']}. {s['titulo']} ({len(s['tablas'])} tablas)")
        for t in s["tablas"]:
            if t["contexto"]:
                print("   >", t["contexto"][:140])
            if t["caption"]:
                print("   -", t["caption"])
            for f in t["filas"]:
                print("   ", f["etiqueta"] or "-", [_resumen(c) for c in f["celdas"]])
        for nota in s["notas"]:
            print("   nota:", nota[:200])
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "dgi_vencimientos",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-09",
    "trampa": (
        "Las celdas dicen «22» y el mes está en la columna; el `data-title` de CEDE y NO CEDE está corrido una "
        "columna; el asterisco es una prórroga con su resolución y se reinicia en cada ordinal; la página no "
        "trae fecha de actualización."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """Los ordinales del calendario: 28 en 2026; una página sin ninguno no es el calendario."""
    ruta = descargar(d / "vencimientos.html")
    datos = leer(ruta)
    return {
        "ruta": ruta,
        **registro.forma([{"ordinal": s["ordinal"], "titulo": s["titulo"]} for s in datos["secciones"]]),
    }
