"""Valores de la UR, la URA y el CRA que publica IMPO, mes por mes desde agosto de 1974.

`impo.com.uy/valores` es una sola página HTML con una tabla por año (53 tablas, 2026 a 1974). Es la serie
oficial de los decretos: la UR (unidad reajustable), la URA (unidad reajustable de alquileres) y el CRA
(coeficiente de reajuste de alquileres, el factor con que se ajusta un alquiler). Medido el 09/12/2026.

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **El HTML no está bien formado.** 3 celdas no cierran su `</td>` (jun/2016, oct/2015 y abr/2014) y 11
   `</td>` sobran. Un navegador las cierra solas; un lector que cuenta cierres pierde una columna y corre
   las demás una posición: la UR terminaría en el lugar de la URA. Se cierra la celda abierta al abrirse la
   siguiente, y una fila que no da el ancho de su encabezado se rechaza.
2. **No es UTF-8.** La página es `iso-8859-1`: leída como UTF-8, «AÑO» llega roto y no se encuentra el año.
3. **Los números van en formato uruguayo y los vacíos van como `$`.** `$ 1.847,96` es 1847,96 y `$ 7.040` es
   7040 (el punto es siempre de miles). Una celda que solo trae `$` es un valor que todavía no existe, no un
   cero: sale `None`. El 09/12/2026 diciembre de 2026 estaba entero vacío y noviembre no tenía URA.
4. **1974 tiene otra tabla.** Seis columnas y dos CRA (industria, comercio y otros, y casa habitación) y
   solo desde agosto. Las columnas se identifican por su encabezado y no por su posición: el CRA de 1974 no
   se mezcla con el de los demás años (`cra` queda `None` ahí).
5. **El decreto de la URA va corrido un mes respecto del de la UR y el CRA**: el decreto que fija la URA de
   un mes es el mismo que fija la UR y el CRA del mes siguiente. Se mide en el test y se devuelven los dos
   números tal como los publica la fuente, sin reasignarlos. Una cita del decreto de un mes debe decir de
   cuál de los dos habla.
6. **El valor de un mes es el de su mes de vigencia** (la nota `(*)` de la página), y el decreto que lo fija
   sale durante ese mes o después: no hay un valor «de hoy» seguro hasta que la fila está llena.

7. **El CRA no es siempre el cociente del IPC.** De febrero de 2023 a noviembre de 2026 (46 meses) coincide
   con IPC(mes−1) / IPC(mes−13) del INE a cuatro decimales, sin una excepción. Antes no: de 622 meses con
   IPC, 253 difieren, y entre agosto de 2018 y diciembre de 2022 la diferencia llega a 0,03. La página no
   declara la fórmula de cada época, así que el lector devuelve el CRA publicado y nunca lo recalcula con
   el IPC. `tests/test_impo_valores.py` fija la coincidencia de 2026 contra `uydatos.ine_ipc`.

Las celdas con un error de tipeo de la fuente salen `None` y se listan en `anomalias`, con el texto crudo:
`$ 1,198,81` (URA de enero de 2020), `$ 1,199,07` (UR de febrero de 2020), seis valores de 1987 a 1991 con un
punto donde va la coma (`N$ 11.313.98`) y un CRA de abril de 1980 con dos coeficientes y una llamada `(1)`.
No se adivina cuál era el número. Antes de marzo de 1993 los valores van en `N$` (nuevos pesos) y después en
`$`: la página no declara la equivalencia y el lector no convierte, así que `ur_moneda` y `ura_moneda` dicen
en qué moneda está cada valor y una serie que cruce 1993 no se puede restar sin mirarla.

Uso:
    python -m uydatos.impo_valores bajar valores.html
    python -m uydatos.impo_valores ver valores.html 2026
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Optional, Sequence

from uydatos import errores, procedencia, red, registro
from uydatos.cobertura import Cobertura, calcular
from uydatos.errores import DatosInvalidos

URL = "https://www.impo.com.uy/valores"

MESES = {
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

_MONEDAS = {"ur", "ura"}
_COEFICIENTES = {"cra", "cra_industria_comercio", "cra_casa_habitacion"}
_DECRETO = re.compile(r"^\d{1,4}/\d{3}$")
_ANIO = re.compile(r"^A\S{1,2}O\s+(\d{4})$")


class ImpoInvalido(DatosInvalidos):
    """La página no tiene la forma que el lector exige."""


class _Tablas(HTMLParser):
    """Tablas de la página como listas de filas de texto, cerrando las celdas que la fuente deja abiertas."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tablas: list[dict] = []
        self._fila: Optional[list[str]] = None
        self._celda: Optional[str] = None
        self._caption = False
        self.sin_cerrar = 0
        self.sobrantes = 0

    def _cerrar_celda(self) -> None:
        if self._celda is not None and self._fila is not None:
            self._fila.append(" ".join(self._celda.split()))
        self._celda = None

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag == "table":
            self.tablas.append({"caption": "", "filas": []})
        elif tag == "caption":
            self._caption = True
        elif tag == "tr":
            if self._celda is not None:
                self.sin_cerrar += 1
                self._cerrar_celda()
            self._fila = []
        elif tag in ("td", "th") and self._fila is not None:
            if self._celda is not None:
                self.sin_cerrar += 1
                self._cerrar_celda()
            self._celda = ""

    def handle_endtag(self, tag: str) -> None:
        if tag == "caption":
            self._caption = False
        elif tag in ("td", "th"):
            if self._celda is None:
                self.sobrantes += 1
            else:
                self._cerrar_celda()
        elif tag == "tr" and self._fila is not None:
            if self._celda is not None:
                self.sin_cerrar += 1
                self._cerrar_celda()
            if self.tablas:
                self.tablas[-1]["filas"].append(self._fila)
            self._fila = None

    def handle_data(self, data: str) -> None:
        if self._caption and self.tablas:
            self.tablas[-1]["caption"] += data
        elif self._celda is not None:
            self._celda += data


def _sin_tildes(texto: str) -> str:
    return texto.translate(str.maketrans("áéíóúÁÉÍÓÚ", "aeiouAEIOU")).lower()


def _campo(encabezado: str, donde: str) -> str:
    """El campo de una columna, por su encabezado: la posición cambia de un año a otro."""
    h = _sin_tildes(" ".join(encabezado.split()))
    if h.startswith("mes"):
        return "mes"
    if "decreto" in h:
        return "decreto_ura" if h.endswith("ura") else "decreto_ur"
    if "industria" in h:
        return "cra_industria_comercio"
    if "casa habitacion" in h:
        return "cra_casa_habitacion"
    if h.startswith("coeficiente"):
        return "cra"
    if h.startswith("u.r.a"):
        return "ura"
    if h.startswith("u.r."):
        return "ur"
    raise ImpoInvalido(f"{donde}: columna desconocida {encabezado!r}")


_PREFIJO = re.compile(r"^(N\$|\$)?\s*(.*)$")
_CIFRA = re.compile(r"^(\d{1,3}(\.\d{3})*|\d+)(,\d+)?$")


def _numero(texto: str, campo: str, donde: str) -> tuple[Optional[float], Optional[str]]:
    """`(valor, moneda)` de una celda; `(None, None)` si está vacía. La moneda es `$` o `N$` y no se convierte.

    Una celda que no es un número en formato uruguayo (`1,198,81`) se rechaza con `ImpoInvalido`.
    """
    prefijo, cuerpo = _PREFIJO.match(texto.strip()).groups()  # type: ignore[union-attr]
    cuerpo = cuerpo.strip()
    if not cuerpo:
        return None, None
    if not _CIFRA.match(cuerpo):
        raise ImpoInvalido(f"{donde}: `{campo}` {texto!r} no es un número en formato uruguayo")
    valor = float(cuerpo.replace(".", "").replace(",", "."))
    if not 0 < valor < math.inf:
        raise ImpoInvalido(f"{donde}: `{campo}` {texto[:40]!r} no es un número positivo y finito")
    return valor, prefijo or ("$" if campo in _MONEDAS else None)


def leer(ruta: Path) -> dict:
    """`{"filas": [...], "sin_publicar": ["AAAA-MM", ...], "tablas": n, "celdas_sin_cerrar": n}`.

    Cada fila trae `mes` (`AAAA-MM`), `ur`, `ura` y `cra` en números (o `None` si la fuente los deja
    vacíos) y los decretos `decreto_ur` (el de la UR y el CRA) y `decreto_ura` como lista de textos (casi siempre
    uno). Las filas de 1974 traen `cra_industria_comercio` y `cra_casa_habitacion` en lugar de `cra`. Un mes sin ningún
    valor va en `sin_publicar` y no en `filas`.
    """
    ruta = Path(ruta)
    pagina = _Tablas()
    pagina.feed(ruta.read_bytes().decode("iso-8859-1"))
    if not pagina.tablas:
        raise ImpoInvalido(f"{ruta.name}: no trae ninguna tabla; ¿es la página de valores?")
    filas: list[dict] = []
    sin_publicar: list[str] = []
    vistos: set[str] = set()
    anomalias: list[dict] = []
    for tabla in pagina.tablas:
        caption = " ".join(tabla["caption"].split())
        m = _ANIO.match(caption)
        if not m:
            raise ImpoInvalido(f"{ruta.name}: tabla con título {caption!r}, se esperaba «AÑO AAAA»")
        anio = int(m.group(1))
        if not tabla["filas"]:
            raise ImpoInvalido(f"{ruta.name}: la tabla de {anio} está vacía")
        encabezado, *cuerpo = tabla["filas"]
        campos = [_campo(h, f"{ruta.name}: año {anio}") for h in encabezado]
        if len(set(campos)) != len(campos):
            raise ImpoInvalido(f"{ruta.name}: año {anio}, encabezados repetidos {campos}")
        faltan = {"mes", "ur", "ura"} - set(campos)
        if faltan:
            raise ImpoInvalido(f"{ruta.name}: año {anio} sin las columnas {sorted(faltan)}")
        if not {"cra", "cra_industria_comercio", "cra_casa_habitacion"} & set(campos):
            raise ImpoInvalido(f"{ruta.name}: año {anio} sin ninguna columna del CRA: {campos}")
        for fila in cuerpo:
            if len(fila) != len(campos):
                raise ImpoInvalido(
                    f"{ruta.name}: año {anio}, la fila {fila!r} tiene {len(fila)} celdas y el encabezado {len(campos)}"
                )
            crudo = dict(zip(campos, fila))
            mes = MESES.get(_sin_tildes(crudo["mes"]))
            if mes is None:
                raise ImpoInvalido(f"{ruta.name}: año {anio}, mes desconocido {crudo['mes']!r}")
            clave = f"{anio}-{mes:02d}"
            if clave in vistos:
                raise ImpoInvalido(f"{ruta.name}: {clave} aparece dos veces")
            vistos.add(clave)
            donde = f"{ruta.name}: {clave}"
            salida: dict = {"mes": clave}
            for campo in campos:
                if campo == "mes":
                    continue
                if campo in _MONEDAS or campo in _COEFICIENTES:
                    try:
                        salida[campo], moneda = _numero(crudo[campo], campo, donde)
                    except ImpoInvalido:
                        salida[campo], moneda = None, None
                        anomalias.append({"mes": clave, "campo": campo, "crudo": crudo[campo]})
                    if campo in _MONEDAS:
                        salida[f"{campo}_moneda"] = moneda
                else:
                    # una celda puede traer dos decretos (abr/1980: «178/980 259/980»)
                    decretos = crudo[campo].split()
                    malos = [d for d in decretos if not _DECRETO.match(d)]
                    if malos:
                        raise ImpoInvalido(f"{donde}: `{campo}` {malos[0]!r} no es un número de decreto NNN/AAA")
                    salida[campo] = decretos
            if all(not v for k, v in salida.items() if k != "mes" and not k.endswith("_moneda")):
                sin_publicar.append(clave)
            else:
                filas.append(salida)
    filas.sort(key=lambda f: f["mes"])
    return {
        "filas": filas,
        "sin_publicar": sorted(sin_publicar),
        "anomalias": anomalias,
        "tablas": len(pagina.tablas),
        "celdas_sin_cerrar": pagina.sin_cerrar,
    }


def descargar(destino: Path) -> Path:
    """Baja la página a `destino`. **Sale a la red.**"""
    return red.bajar(URL, destino)


_FUENTE = "IMPO, valores de la UR, la URA y el CRA"


def sello(ruta: Path, *, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello(_FUENTE, ruta=Path(ruta), url=URL, filas=filas)


def _monto(fila: dict, campo: str) -> str:
    """El valor con su moneda (`$` o `N$`); un guion si la fuente no lo publicó ese mes."""
    if fila.get(campo) is None:
        return "—"
    return f"{fila[campo]} {fila.get(campo + '_moneda') or ''}".strip()


def cobertura_temporal(datos: dict) -> Cobertura:
    """Hasta qué mes hay algún valor en lo que devuelve `leer()`. `parcial` es que al último mes le falta alguno."""
    valores = {*_MONEDAS, *_COEFICIENTES}
    pares = [(f["mes"], v) for f in datos["filas"] for k, v in f.items() if k in valores]
    ultimo = max((mes for mes, v in pares if v is not None), default=None)
    parcial = any(v is None for mes, v in pares if mes == ultimo)
    return calcular(
        _FUENTE, "mensual", pares, parcial=parcial, motivo="al último mes le falta algún valor" if parcial else None
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.impo_valores", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la página de valores (sale a la red)")
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="lista los valores de un año de un archivo")
    v.add_argument("archivo", type=Path)
    v.add_argument("anio", type=int)
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.destino))
        return 0
    try:
        d = leer(args.archivo)
    except ImpoInvalido as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    print(f"# {len(d['filas'])} meses con valor, {d['filas'][0]['mes']} a {d['filas'][-1]['mes']}")
    if d["sin_publicar"]:
        print(f"# sin publicar: {', '.join(d['sin_publicar'])}")
    for f in d["filas"]:
        if f["mes"].startswith(f"{args.anio}-"):
            cra = (
                f["cra"]
                if "cra" in f
                else f"{f.get('cra_industria_comercio')}/{f.get('cra_casa_habitacion')} (industria/casa)"
            )
            print(f["mes"], _monto(f, "ur"), _monto(f, "ura"), cra, f.get("decreto_ur"), f.get("decreto_ura"))
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "impo_valores",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-09",
    "trampa": (
        "El HTML deja celdas sin cerrar (correrían las columnas), la página es iso-8859-1, hay 9 celdas con "
        "typos, los valores anteriores a 1993 están en N$ y el CRA no siempre es el cociente del IPC "
        "(sí desde 2023-02)."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """Los meses con valor de la UR, la URA y el CRA: 600 y pico filas desde 1974; cero no es una fuente sana."""
    ruta = descargar(d / "valores.html")
    datos = leer(ruta)
    return {"ruta": ruta, **registro.forma(datos["filas"])}
