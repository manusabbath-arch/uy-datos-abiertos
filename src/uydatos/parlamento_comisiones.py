"""Las comisiones del Parlamento: cuándo se reúnen, qué estudian y qué quedó asentado de cada sesión.

Es la otra mitad de `uydatos.parlamento`, que lee lo que entró y lo que salió. Todo es de
`parlamento.gub.uy`: datos abiertos en JSON (comisiones, citaciones, asuntos a estudio) y los fragmentos
HTML que la propia ficha de la comisión carga (correo y días de reunión, actas), más la página de cada
citación (orden del día). Medido el 13/12/2026, hora de Montevideo:

- `camarasycomisiones/comisiones/general/json?Cms_Cpo_Codigo=S|D`: 373 y 498 comisiones de todas las
  legislaturas, con `Creacion` y `Cese`.
- `documentosyleyes/datos-abiertos/actividad/json` con fechas y cámara: 44 citaciones de Diputados en
  diciembre de 2026, **8 anuladas**.
- `comisiones/{nodo}/actividad/export/json`: los asuntos a estudio.
- `comisiones/ajax/{nodo}/actuacion`: las actas, de a 10 por página, con «Mostrando 10 de 28».

Las trampas, y por qué el lector las corta
------------------------------------------
1. **A quién recibió la comisión no está en el export de actas.** La columna `Invitados` venía vacía o con
   legisladores, y las notas «Asistieron por…» estaban en el JSON en 2 de 18 casos. Están en el HTML, como
   «Tratamiento en comisión» de cada asunto o en «Temas tratados»: **texto libre**, sin campo estructurado.
   Que una organización no aparezca no prueba que no haya sido recibida.
2. **Una citación anulada sigue en la lista**, con `CC_Anulada = 1`.
3. **«Vigente» no es «sin cese»**: las especiales traen el fin de la legislatura como `Cese`.
4. **El número de la comisión no es el de sus páginas**: los exports usan el nodo del sitio, que sale de la
   ficha (`data-comision-tab-url`).
5. **Una comisión sin actas lo dice en una frase.** Una página sin actas y sin esa frase cambió de forma, y
   se rechaza: si no, parecería una comisión que no se reunió.

Uso:
    python -m uydatos.parlamento_comisiones agenda diputados 2026-12-01 2026-12-31
    python -m uydatos.parlamento_comisiones ver diputados 1278
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Iterator, Optional, Sequence

from uydatos import catalogo, errores, red, registro
from uydatos.errores import DatosInvalidos

BASE = "https://parlamento.gub.uy"
CAMARAS = {"senado": ("S", "senadores"), "diputados": ("D", "representantes")}
_MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre")
_MESES += ("noviembre", "diciembre")
_SIN_ACTIVIDAD = "No se encontró actividad"
_VACIOS = {"br", "img", "input", "meta", "link", "hr", "source", "path", "circle", "rect", "line", "polyline"}


class ComisionInvalida(DatosInvalidos):
    """La fuente no tiene la forma que el lector exige, o el pedido no es de una comisión."""


# --- un árbol mínimo sobre html.parser ----------------------------------------------------------------


class _Nodo:
    def __init__(self, etiqueta: str, atributos: dict[str, str]):
        self.etiqueta = etiqueta
        self.atributos = atributos
        self.hijos: list[Any] = []

    def clases(self) -> list[str]:
        return (self.atributos.get("class") or "").split()

    def todos(self, clase: str = "", etiqueta: str = "") -> Iterator["_Nodo"]:
        for hijo in self.hijos:
            if not isinstance(hijo, _Nodo):
                continue
            if (not clase or clase in hijo.clases()) and (not etiqueta or hijo.etiqueta == etiqueta):
                yield hijo
            yield from hijo.todos(clase, etiqueta)

    def primero(self, clase: str = "", etiqueta: str = "") -> Optional["_Nodo"]:
        return next(self.todos(clase, etiqueta), None)

    def crudo(self) -> str:
        partes = []
        for hijo in self.hijos:
            if isinstance(hijo, str):
                partes.append(hijo)
            elif hijo.etiqueta == "br":
                partes.append("\n")
            else:
                partes.append(f" {hijo.crudo()} " if hijo.etiqueta in ("div", "p", "li") else hijo.crudo())
        return "".join(partes)

    def texto(self) -> str:
        return " ".join(self.crudo().split())


class _Arbol(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.raiz = _Nodo("", {})
        self.pila = [self.raiz]

    def handle_starttag(self, tag, attrs):
        nodo = _Nodo(tag, {k: v or "" for k, v in attrs})
        self.pila[-1].hijos.append(nodo)
        if tag not in _VACIOS:
            self.pila.append(nodo)

    def handle_startendtag(self, tag, attrs):
        self.pila[-1].hijos.append(_Nodo(tag, {k: v or "" for k, v in attrs}))

    def handle_endtag(self, tag):
        for i in range(len(self.pila) - 1, 0, -1):
            if self.pila[i].etiqueta == tag:
                del self.pila[i:]
                return

    def handle_data(self, data):
        self.pila[-1].hijos.append(data)


def _arbol(cuerpo: bytes) -> _Nodo:
    arbol = _Arbol()
    arbol.feed(cuerpo.decode("utf-8", "replace"))
    arbol.close()
    return arbol.raiz


def _json_lista(cuerpo: bytes, que: str) -> list[dict]:
    try:
        datos = json.loads(cuerpo.decode("utf-8"))
    except ValueError:
        raise ComisionInvalida(f"{que}: la respuesta no es JSON") from None
    if not isinstance(datos, list) or not all(isinstance(x, dict) for x in datos):
        raise ComisionInvalida(f"{que}: se esperaba una lista de filas")
    return datos


def _campo(fila: dict, nombre: str, que: str) -> Any:
    if nombre not in fila:
        raise ComisionInvalida(f"{que}: falta la columna `{nombre}`")
    return fila[nombre]


def _texto(valor: Any) -> Optional[str]:
    return " ".join(html.unescape(str(valor or "")).split()) or None


def _url_absoluta(href: str) -> str:
    href = href.strip()
    if href.startswith("http://"):
        return "https://" + href[len("http://") :]
    return BASE + href if href.startswith("/") else href


# --- comisiones y citaciones (JSON) -------------------------------------------------------------------


def _camara(camara: str) -> tuple[str, str]:
    if camara not in CAMARAS:
        raise ComisionInvalida(f"cámara {camara!r}: se espera senado o diputados")
    return CAMARAS[camara]


# Lo que el catálogo nacional publica con `odc-uy`: los mismos endpoints de datos abiertos, un dataset
# por cámara (medido el 2026-12-21). La ficha, la citación, los asuntos y las actas se leen del sitio y
# no tienen dataset: rige el aviso de parlamento.gub.uy/condiciones, que reserva todos los derechos.
_DATASETS = {
    "comisiones": {
        "senado": "parlamento-del-uruguay-comisiones-de-la-camara-de-senadores",
        "diputados": "parlamento-del-uruguay-comisiones-de-la-camara-de-representantes",
    },
    "citaciones": {
        "senado": "parlamento-del-uruguay-actividades-del-senado",
        "diputados": "parlamento-del-uruguay-actividades-de-la-camara-de-representantes",
    },
}


def origen(que: str, camara: str) -> dict:
    """Quién publica `comisiones` o `citaciones` de una cámara y bajo qué licencia, leído del catálogo.
    **Sale a la red.** Lo demás no está en el catálogo y se rechaza: no se le presta otra licencia."""
    if que not in _DATASETS:
        raise ComisionInvalida(f"{que!r} no está en el catálogo: se lee del sitio, bajo el aviso de {BASE}/condiciones")
    _camara(camara)
    return catalogo.origen(_DATASETS[que][camara])


def url_comisiones(camara: str) -> str:
    return f"{BASE}/camarasycomisiones/comisiones/general/json?Cms_Cpo_Codigo={_camara(camara)[0]}"


def leer_comisiones(cuerpo: bytes, hoy: Optional[date] = None) -> list[dict]:
    hoy = hoy or date.today()
    salida = []
    for f in _json_lista(cuerpo, "comisiones"):
        try:
            codigo = int(_campo(f, "Codigo", "comisiones"))
            cese = str(_campo(f, "Cese", "comisiones") or "").strip()
            vigente = not cese or date.fromisoformat(cese) >= hoy
        except ValueError as e:
            raise ComisionInvalida(f"comisiones: fila ilegible ({e})") from None
        salida.append(
            {
                "codigo": codigo,
                "nombre": _texto(_campo(f, "Comision", "comisiones")),
                "tipo": _texto(_campo(f, "Tipo", "comisiones")),
                "creacion": str(f.get("Creacion") or "") or None,
                "vigente": vigente,
            }
        )
    if not salida:
        raise ComisionInvalida("comisiones: la lista llegó vacía")
    return salida


def comisiones(camara: str) -> list[dict]:
    """Todas las comisiones de una cámara, con `vigente`. **Sale a la red.**"""
    return leer_comisiones(red.pedir(url_comisiones(camara)))


def url_citaciones(camara: str, desde: date, hasta: date) -> str:
    parametros = {
        "Fechacit[date]": desde.isoformat(),
        "Fechacit[time]": "00:00:00",
        "Fechahasta[date]": hasta.isoformat(),
        "Fechahasta[time]": "23:59:00",
        "Cpo_Codigo": _camara(camara)[0],
        "Tipo": "All",
        "_format": "json",
    }
    return f"{BASE}/documentosyleyes/datos-abiertos/actividad/json?{red.codificar(parametros)}"


def leer_citaciones(cuerpo: bytes) -> list[dict]:
    salida = []
    for f in _json_lista(cuerpo, "citaciones"):
        fecha = str(_campo(f, "FechaHora", "citaciones"))
        try:
            cuando = datetime.strptime(fecha[:16], "%Y-%m-%dT%H:%M")
        except ValueError:
            raise ComisionInvalida(f"citaciones: fecha u hora ilegible {fecha!r}") from None
        codigo = str(_campo(f, "Cms_Codigo", "citaciones") or "").strip()
        enlace = str(f.get("link_citacion") or "").strip()
        salida.append(
            {
                "fecha_hora": cuando.strftime("%Y-%m-%dT%H:%M"),
                "comision_codigo": int(codigo) if codigo.isdigit() and codigo != "0" else None,
                "comision": _texto(f.get("Cms_Nombre")) or _texto(f.get("Actividad")),
                "sala": _texto(f.get("Sala")),
                "anulada": str(_campo(f, "CC_Anulada", "citaciones")).strip() == "1",
                "url": _url_absoluta(enlace) if enlace else None,
            }
        )
    return sorted(salida, key=lambda c: (c["fecha_hora"], c["comision"] or ""))


def citaciones(camara: str, desde: date, hasta: date) -> list[dict]:
    """Las citaciones de una cámara entre dos fechas, la más próxima primero. **Sale a la red.**"""
    return leer_citaciones(red.pedir(url_citaciones(camara, desde, hasta)))


def leer_citacion(cuerpo: bytes) -> dict:
    raiz = _arbol(cuerpo)
    bloque = raiz.primero("views-field-OrdenDelDia")
    if bloque is None:
        if raiz.primero("views-field-CC-fecha") is None:
            raise ComisionInvalida("citación: la página no tiene la forma de una citación")
        return {"orden_del_dia": None}
    parrafo = bloque.primero("field-content")
    if parrafo is None:
        raise ComisionInvalida("citación: el orden del día cambió de forma")
    renglones = [" ".join(r.split()) for r in parrafo.crudo().split("\n")]
    return {"orden_del_dia": "\n".join(r for r in renglones if r) or None}


def citacion(url: str) -> dict:
    """El orden del día de una citación, por la URL que dio `citaciones()`. **Sale a la red.**"""
    if not url.startswith(f"{BASE}/") or "/comision-citaciones/" not in url:
        raise ComisionInvalida("la URL no es de una citación del Parlamento")
    return leer_citacion(red.pedir(url))


# --- una comisión -------------------------------------------------------------------------------------


def url_ficha(camara: str, codigo: int) -> str:
    return f"{BASE}/camarasycomisiones/{_camara(camara)[1]}/comisiones/{int(codigo)}"


def leer_nodo(cuerpo: bytes, codigo: int) -> int:
    encontrados = set(re.findall(r'data-comision-tab-url="/comisiones/ajax/(\d+)/', cuerpo.decode("utf-8", "replace")))
    if len(encontrados) != 1:
        raise ComisionInvalida(f"comisión {codigo}: la ficha no identifica una sola comisión")
    return int(encontrados.pop())


def nodo(camara: str, codigo: int) -> int:
    """El número con que el sitio publica las páginas de una comisión. **Sale a la red.**"""
    return leer_nodo(red.pedir(url_ficha(camara, codigo)), codigo)


def leer_ficha(cuerpo: bytes) -> dict:
    lineas: list[str] = []

    def juntar(n: _Nodo) -> None:
        for hijo in n.hijos:
            if isinstance(hijo, str):
                if hijo.strip():
                    lineas.append(" ".join(hijo.split()))
            else:
                juntar(hijo)

    juntar(_arbol(cuerpo))

    def despues(etiqueta: str) -> Optional[str]:
        for i, linea in enumerate(lineas[:-1]):
            if linea.startswith(etiqueta):
                return lineas[i + 1]
        return None

    tipo = despues("Tipo de Comisión")
    if tipo is None:
        raise ComisionInvalida("ficha: falta «Tipo de Comisión»; la página cambió de forma")
    correo = despues("Correo Electrónico")
    return {
        "tipo": tipo,
        "correo": correo if correo and "@" in correo else None,
        "se_reune": despues("Se Reúne Los"),
    }


def url_de_ficha(nodo_: int) -> str:
    return f"{BASE}/comisiones/ajax/{int(nodo_)}/ficha"


def ficha(nodo_: int) -> dict:
    """Tipo, correo y días de reunión. **Sale a la red.**"""
    return leer_ficha(red.pedir(url_de_ficha(nodo_)))


def _fecha_dmy(texto: Any) -> Optional[str]:
    """«24/11/2026» -> «2026-11-24»; vacío es `None`, y lo que no es una fecha se rechaza."""
    crudo = str(texto or "").strip()
    if not crudo:
        return None
    try:
        return datetime.strptime(crudo, "%d/%m/%Y").date().isoformat()
    except ValueError:
        raise ComisionInvalida(f"asuntos: fecha ilegible {crudo!r}") from None


def url_asuntos(nodo_: int) -> str:
    return f"{BASE}/comisiones/{int(nodo_)}/actividad/export/json"


def leer_asuntos(cuerpo: bytes) -> list[dict]:
    salida = []
    for f in _json_lista(cuerpo, "asuntos"):
        codigo = _campo(f, "Código asunto", "asuntos")
        if not str(codigo).isdigit():
            raise ComisionInvalida(f"asuntos: código ilegible {codigo!r}")
        salida.append(
            {
                "asunto": int(codigo),
                "tipo": _texto(_campo(f, "Tipo", "asuntos")),
                "titulo": _texto(_campo(f, "Título", "asuntos")),
                "carpeta": _texto(_campo(f, "Carpeta", "asuntos")),
                "iniciantes": _texto(f.get("Iniciantes")),
                "destinado": _fecha_dmy(f.get("Destinado")),
                "ultima_actuacion": _texto(f.get("Última actuación")),
            }
        )
    return salida


def asuntos(nodo_: int) -> list[dict]:
    """Los asuntos a estudio de una comisión. **Sale a la red.**"""
    return leer_asuntos(red.pedir(url_asuntos(nodo_)))


def _fecha_larga(texto: str) -> str:
    """«Martes, Diciembre 8, 2026 - 09:15 - 09:21» -> «2026-12-08»."""
    m = re.search(r"([A-Za-zé]+)\s+(\d{1,2}),\s*(\d{4})", texto)
    mes = m[1].lower().replace("setiembre", "septiembre") if m else ""
    if not m or mes not in _MESES:
        raise ComisionInvalida(f"actuación: fecha ilegible {texto!r}")
    try:
        return date(int(m[3]), _MESES.index(mes) + 1, int(m[2])).isoformat()
    except ValueError:
        raise ComisionInvalida(f"actuación: fecha imposible {texto!r}") from None


def _asunto_de_actuacion(li: _Nodo) -> dict:
    # Las notas traen dos rótulos: «Asunto Nro. 175031 -» y «NOTA |». El tipo es el que no es el número.
    rotulos = [s.texto() for s in li.todos("fw-semibold", "span")]
    tipo = next((r.rstrip(" |") for r in rotulos if not r.startswith("Asunto Nro")), None)
    enlace = next((a for a in li.todos(etiqueta="a") if "/ficha-asunto/" in a.atributos.get("href", "")), None)
    carpeta = next((s.texto() for s in li.todos("text-muted", "span") if re.fullmatch(r"\(.+\)", s.texto())), None)
    titulo = enlace.texto() if enlace else li.texto()
    if not titulo:
        raise ComisionInvalida("actuación: un asunto sin texto")
    numero = re.search(r"/ficha-asunto/(\d+)", enlace.atributos["href"]) if enlace else None
    tratamiento = None
    for div in li.todos(etiqueta="div"):
        if (rotulo := div.primero(etiqueta="strong")) is not None and rotulo.texto().startswith("Tratamiento"):
            cuerpo = div.primero(etiqueta="div")
            tratamiento = cuerpo.texto() if cuerpo else None
            break
    return {
        "tipo": tipo or None,
        "titulo": titulo,
        "carpeta": carpeta[1:-1] if carpeta else None,
        "asunto": int(numero[1]) if numero else None,
        "tratamiento": tratamiento or None,
    }


def leer_actuaciones(cuerpo: bytes) -> dict:
    """`total` de actas de la legislatura y las de esta página, la más reciente primero."""
    raiz = _arbol(cuerpo)
    if raiz.primero("comision-actuacion-wrapper") is None:
        raise ComisionInvalida("actuación: la página no tiene la forma esperada")
    items = list(raiz.todos("actuacion-item"))
    completo = raiz.texto()
    if not items:
        if _SIN_ACTIVIDAD not in completo:
            raise ComisionInvalida("actuación: sin actas y sin decir que no hay: la página cambió de forma")
        return {"total": 0, "actuaciones": []}
    total = re.search(r"Mostrando\s+\d+\s+de\s+(\d+)\s+resultados", completo)
    salida = []
    for item in items:
        fecha = item.primero("fw-bold")
        if fecha is None:
            raise ComisionInvalida("actuación: un acta sin fecha")
        insignia = item.primero("badge")
        acta = re.search(r"\d+", insignia.texto()) if insignia else None
        version = next(
            (
                a.atributos["href"]
                for a in item.todos(etiqueta="a")
                if "versiones-taquigraficas" in a.atributos.get("href", "")
            ),
            None,
        )
        tratados: list[dict] = []
        entrados: list[dict] = []
        temas = None
        for rotulo in item.todos("text-uppercase", "span"):
            bloque = next((d for d in item.todos(etiqueta="div") if rotulo in d.hijos), None)
            if bloque is None:
                continue
            if rotulo.texto().startswith("Asuntos tratados"):
                tratados = [_asunto_de_actuacion(li) for li in bloque.todos(etiqueta="li")]
            elif rotulo.texto().startswith("Asuntos entrados"):
                entrados = [_asunto_de_actuacion(li) for li in bloque.todos(etiqueta="li")]
            elif rotulo.texto().startswith("Temas tratados"):
                parrafo = bloque.primero(etiqueta="p")
                temas = parrafo.texto() if parrafo else None
        salida.append(
            {
                "fecha": _fecha_larga(fecha.texto()),
                "acta": int(acta[0]) if acta else None,
                "version_taquigrafica": _url_absoluta(version) if version else None,
                "asuntos": tratados,
                "entrados": entrados,
                "temas": temas or None,
            }
        )
    return {"total": int(total[1]) if total else len(salida), "actuaciones": salida}


def url_actuaciones(nodo_: int, pagina: int = 0) -> str:
    return f"{BASE}/comisiones/ajax/{int(nodo_)}/actuacion" + (f"?acom_page={int(pagina)}" if pagina else "")


def actuaciones(nodo_: int, pagina: int = 0) -> dict:
    """Las actas de la legislatura en curso, 10 por página desde la más reciente. **Sale a la red.**"""
    return leer_actuaciones(red.pedir(url_actuaciones(nodo_, pagina)))


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        prog="python -m uydatos.parlamento_comisiones", description=(__doc__ or "").split("\n")[0]
    )
    sub = ap.add_subparsers(dest="orden", required=True)
    a = sub.add_parser("agenda", help="citaciones de una cámara entre dos fechas (sale a la red)")
    a.add_argument("camara", choices=sorted(CAMARAS))
    a.add_argument("desde", type=date.fromisoformat)
    a.add_argument("hasta", type=date.fromisoformat)
    v = sub.add_parser("ver", help="ficha y asuntos de una comisión (sale a la red)")
    v.add_argument("camara", choices=sorted(CAMARAS))
    v.add_argument("codigo", type=int)
    args = ap.parse_args(argv)
    try:
        if args.orden == "agenda":
            for c in citaciones(args.camara, args.desde, args.hasta):
                print(c["fecha_hora"], "ANULADA" if c["anulada"] else "", c["comision"])
            return 0
        n = nodo(args.camara, args.codigo)
        print(ficha(n))
        for x in asuntos(n):
            print(x["carpeta"], x["titulo"])
    except (DatosInvalidos, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "parlamento_comisiones",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-13",
    "trampa": (
        "A quién recibió una comisión no está en el export: está en el HTML, en texto libre. Una citación anulada "
        "sigue en la lista, las especiales tienen fecha de cese futura y los exports usan el nodo del sitio."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """El recorrido entero sobre una comisión permanente (Diputados, Ganadería): catálogo, ficha y actas."""
    codigo = 212
    comision = nodo("diputados", codigo)
    ruta = d / "actuacion.html"
    ruta.write_bytes(red.pedir(url_actuaciones(comision)))
    ficha(comision)
    return {"ruta": ruta, **registro.forma(leer_actuaciones(ruta.read_bytes())["actuaciones"])}
