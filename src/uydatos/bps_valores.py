"""Valores históricos del BPS: el salario mínimo nacional, la BPC, la BFC y otras unidades, mes por mes.

Es el endpoint que usa la página «Valores históricos» (`bps.gub.uy/bps/uy.gub.bps.valores.ProcesoValores`,
`getValoresHistoricos`): un POST con el indicador y el año devuelve un fragmento HTML con la tabla. No tiene
contrato publicado. Medido el 09/12/2026: el salario mínimo vale 25.383 desde julio de 2026, la BPC 6.864 desde
enero y la UR de diciembre (1.951,01) ya está, antes que en IMPO.

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **Un año sin datos devuelve la tabla actual, sin error.** Pedir el salario mínimo de 1991 devuelve julio de
   2026. La respuesta dice qué año tiene seleccionado: si no es el pedido, se rechaza. Sin eso, el salario
   mínimo de 1991 sería 25.383.
2. **La respuesta es el indicador que dice ser, no el que se pidió.** El fragmento marca el indicador
   elegido; se compara con el pedido y con el nombre esperado y se rechaza una respuesta que no coincide.
3. **El servidor responde gzip aunque no se lo pidan.** Un lector que decodifica como texto lee basura:
   `leer` mira la firma del archivo y descomprime.
4. **`anio=0` es «Todos».** Trae toda la historia del indicador en una sola llamada (salario mínimo desde 1992,
   BPC desde 2005, UR desde 1993): es lo que usa `descargar` por defecto.
5. **Antes de 1993 los valores están en `N$` (nuevos pesos)** y no se convierten: `moneda` dice `N$` o `$` en
   cada fila y la página no declara la equivalencia.
6. **La vigencia es un mes con el nombre en español y sin día** («Julio/2026», «Setiembre/1994»): vale desde ese
   mes hasta la vigencia siguiente. El salario mínimo y la BPC cambian una o dos veces por año; entre una fila
   y la siguiente el valor sigue siendo el de la anterior, y eso lo decide quien consulta.
7. **Los nombres de los indicadores traen aclaraciones que cambian** («Salario mínimo Servicio Doméstico
   (hasta 06/2026)»): solo se aceptan los indicadores de `INDICADORES`, con el nombre que la fuente declara.
8. **La UR del BPS y la de IMPO no siempre coinciden.** De 405 meses que tienen las dos (1993 a 2026), 397 son
   iguales y 8 difieren: seis por centésimas o décimas (`36.544,49` contra `36.544,39` en enero de 1993) y dos
   por mucho (septiembre de 2004: `242,88` contra `202,18`; septiembre de 2007: `335,93` contra `328,31`). La fuente
   no dice cuál vale y el lector no lo decide: cada uno devuelve lo que publica. La UR de diciembre de 2026 solo
   está en el BPS (y en el BCU).

9. **El indicador 31 (Unidad Indexada) no se soporta**: publica vigencias diarias (`09/12/2026`) y no «Mes/AAAA». Se
   deja afuera de `INDICADORES` en lugar de bajar un archivo que `leer` no puede leer.
10. **Una fila con otro espaciado no se pierde en silencio**: se cuentan las filas de datos de la tabla y se
    rechaza la respuesta si alguna no se puede leer.

Uso:
    python -m uydatos.bps_valores bajar 21 salario_minimo.html
    python -m uydatos.bps_valores ver 21 salario_minimo.html
"""

from __future__ import annotations

import argparse
import gzip
import math
import re
import sys
import zlib
from pathlib import Path
from typing import Optional, Sequence

from uydatos import errores, procedencia, red, registro
from uydatos.cobertura import Cobertura, calcular
from uydatos.errores import DatosInvalidos

URL = "https://www.bps.gub.uy/bps/uy.gub.bps.valores.ProcesoValores"

#: id del indicador en la página -> el nombre que la fuente declara (se compara en cada lectura)
INDICADORES = {
    20: "Base de Prestaciones y Contribuciones (BPC)",
    21: "Salario mínimo nacional",
    29: "Base Ficta de Contribución (BFC)",
    9: "Unidad Reajustable (UR)",
}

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
_SELECT = r'<select id="{}"[^>]*>(.*?)</select>'
_OPCION = re.compile(r'<option value="(\d+)"\s*selected="selected"\s*>([^<]*)', re.S)
_FILA = re.compile(r'<tr>\s*<td align="left">([^<]*)</td>\s*<td class="celda-numero">([^<]*)</td>\s*</tr>')
_FILA_DE_DATOS = re.compile(r"<tr>\s*<td")
_VIGENCIA = re.compile(r"^([A-Za-zñÑáéíóú]+)/(\d{4})$")
_VALOR = re.compile(r"^(N\$|\$)\s*(\d{1,3}(?:\.\d{3})*|\d+)(?:,(\d+))?$")


class BpsInvalido(DatosInvalidos):
    """El fragmento no tiene la forma que el lector exige, o no es el que se pidió."""


def _texto(ruta: Path) -> str:
    crudo = Path(ruta).read_bytes()
    if crudo[:2] == b"\x1f\x8b":
        try:
            crudo = gzip.decompress(crudo)
        except (OSError, EOFError, zlib.error) as e:
            raise BpsInvalido(f"{Path(ruta).name}: gzip roto ({e})") from None
    try:
        return crudo.decode("utf-8")
    except UnicodeDecodeError:
        raise BpsInvalido(f"{Path(ruta).name}: no es UTF-8 ni gzip (empieza con {crudo[:40]!r})") from None


def _elegida(html: str, id_select: str, donde: str) -> tuple[int, str]:
    m = re.search(_SELECT.format(id_select), html, re.S)
    if not m:
        raise BpsInvalido(f"{donde}: no trae el selector `{id_select}`; ¿es la respuesta de valores históricos?")
    elegidas = _OPCION.findall(m.group(1))
    if len(elegidas) != 1:
        raise BpsInvalido(f"{donde}: el selector `{id_select}` tiene {len(elegidas)} opciones elegidas, se esperaba 1")
    return int(elegidas[0][0]), " ".join(elegidas[0][1].split())


def _valor(texto: str, donde: str) -> tuple[float, str]:
    m = _VALOR.match(" ".join(texto.split()))
    if not m:
        raise BpsInvalido(f"{donde}: el valor {texto!r} no es un número en formato uruguayo")
    entero = m.group(2).replace(".", "")
    valor = float(f"{entero}.{m.group(3)}" if m.group(3) else entero)
    if not math.isfinite(valor):
        raise BpsInvalido(f"{donde}: el valor {texto[:40]!r}… no entra en un número")
    return valor, m.group(1)


def leer(ruta: Path, indicador: int, anio: int = 0) -> dict:
    """`{"indicador", "nombre", "anio", "filas": [{"vigencia": "AAAA-MM", "valor", "moneda"}]}`, de menor a mayor.

    `anio=0` es «Todos». Se rechaza una respuesta que no es el indicador ni el año pedidos.
    """
    ruta = Path(ruta)
    donde = f"{ruta.name}"
    if indicador not in INDICADORES:
        raise BpsInvalido(f"indicador {indicador}: se esperaba uno de {sorted(INDICADORES)}")
    html = _texto(ruta)
    id_elegido, nombre = _elegida(html, "valores", donde)
    if id_elegido != indicador:
        raise BpsInvalido(f"{donde}: se pidió el indicador {indicador} y la respuesta es el {id_elegido} ({nombre})")
    if nombre != INDICADORES[indicador]:
        raise BpsInvalido(
            f"{donde}: el indicador {indicador} se llama {nombre!r}, se esperaba {INDICADORES[indicador]!r}"
        )
    anio_elegido, _ = _elegida(html, "anio", donde)
    if anio_elegido != anio:
        raise BpsInvalido(
            f"{donde}: se pidió el año {anio} y la respuesta es la del {anio_elegido}: un año sin datos devuelve "
            "la tabla actual sin error"
        )
    filas: list[dict] = []
    vistas: set[str] = set()
    legibles = _FILA.findall(html)
    if len(_FILA_DE_DATOS.findall(html)) != len(legibles):
        trae = len(_FILA_DE_DATOS.findall(html))
        raise BpsInvalido(f"{donde}: la tabla trae {trae} filas de datos y solo {len(legibles)} se pueden leer")
    for vigencia, valor in legibles:
        m = _VIGENCIA.match(vigencia.strip())
        mes = _MESES.get(m.group(1).lower()) if m else None
        if not m or mes is None:
            raise BpsInvalido(f"{donde}: la vigencia {vigencia!r} no es «Mes/AAAA»")
        clave = f"{m.group(2)}-{mes:02d}"
        if clave in vistas:
            raise BpsInvalido(f"{donde}: {clave} aparece dos veces")
        vistas.add(clave)
        if anio and int(m.group(2)) != anio:
            raise BpsInvalido(f"{donde}: {clave} no es del año pedido ({anio})")
        v, moneda = _valor(valor, f"{donde}: {clave}")
        if v <= 0:
            raise BpsInvalido(f"{donde}: {clave}, el valor {valor!r} no es positivo")
        filas.append({"vigencia": clave, "valor": v, "moneda": moneda})
    if not filas:
        raise BpsInvalido(f"{donde}: la tabla no trae ninguna fila")
    filas.sort(key=lambda f: f["vigencia"])
    return {"indicador": indicador, "nombre": nombre, "anio": anio, "filas": filas}


def descargar(indicador: int, destino: Path, anio: int = 0) -> Path:
    """Baja el fragmento del indicador a `destino` (tal como llega, gzip incluido). **Sale a la red.**

    **Términos de BPS** (https://bps.gub.uy/uso_internet): prohíben cualquier mecanismo automático de
    consulta o extracción de datos. Usarla en un script o en un proceso programado choca con eso; por la
    misma razón el lector no está en el control semanal (`SIN_VERIFICAR`).
    """
    if indicador not in INDICADORES:
        raise BpsInvalido(f"indicador {indicador}: se esperaba uno de {sorted(INDICADORES)}")
    cuerpo = red.pedir(
        URL,
        datos=f"cmdaction=getValoresHistoricos&id={indicador}&anio={anio}&incluirsuspendidos=0".encode(),
        cabeceras={"Content-Type": "application/x-www-form-urlencoded"},
    )
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(cuerpo)
    return destino


def sello(ruta: Path, indicador: int, *, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello(
        f"BPS, valores históricos: {INDICADORES[indicador]}", ruta=Path(ruta), url=URL, filas=filas
    )


def cobertura_temporal(datos: dict) -> Cobertura:
    """La primera y la última vigencia de lo que devuelve `leer()`."""
    return calcular(
        f"BPS, valores históricos: {datos['nombre']}",
        "mensual",
        ((f["vigencia"], f["valor"]) for f in datos["filas"]),
        motivo="`hasta` es la última vigencia publicada: ese valor sigue vigente hasta la siguiente, y la copia "
        "no dice hasta qué mes se comprobó",
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.bps_valores", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja un indicador (sale a la red)")
    b.add_argument("indicador", type=int, choices=sorted(INDICADORES))
    b.add_argument("destino", type=Path)
    b.add_argument("--anio", type=int, default=0, help="0 = todos")
    v = sub.add_parser("ver", help="lista los valores de un archivo")
    v.add_argument("indicador", type=int, choices=sorted(INDICADORES))
    v.add_argument("archivo", type=Path)
    v.add_argument("--anio", type=int, default=0)
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.indicador, args.destino, args.anio))
        return 0
    try:
        d = leer(args.archivo, args.indicador, args.anio)
    except BpsInvalido as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    print(f"# {d['nombre']}: {len(d['filas'])} vigencias, {d['filas'][0]['vigencia']} a {d['filas'][-1]['vigencia']}")
    for f in d["filas"][-12:]:
        print(f["vigencia"], f["moneda"], f["valor"])
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "bps_valores",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-09",
    "trampa": (
        "Un año sin datos devuelve la tabla actual sin error (el salario mínimo de 1991 sería el de 2026), el "
        "servidor responde gzip sin que se lo pidan, antes de 1993 los valores están en N$ y la UR del BPS "
        "difiere de la de IMPO en 8 meses."
    ),
}


SIN_VERIFICAR = (
    "los términos de BPS (https://bps.gub.uy/uso_internet, leídos el 21/12/2026) prohíben cualquier mecanismo "
    "automático de consulta o extracción de datos, y el control de los lunes es eso: no se corre hasta tener "
    "autorización de BPS"
)
