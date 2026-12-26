"""Índice de poder de compra de la leche de INALE: en pesos y en dólares, con base marzo 2014 y marzo 2024.

El INALE publica, en la página «Poder de compra de la leche», un `.xlsx` llamado
«Poder-de-Compra-de-la-Leche_Base_marzo-2024-1.xlsx» con cinco hojas. La que sirve es `Poder de Compra`:
dos bloques lado a lado, uno en pesos y otro en dólares, cada uno con la serie base marzo 2014 y la serie
base marzo 2024. Medido el 24/12/2026: la hoja trae **153 meses seguidos**, de 2014-03 a 2026-11, con la
cabecera en la fila 11 y los datos desde la fila 12 hasta la 164 (la hoja declara 186 filas por formato).

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **La URL del archivo cambia con el año y el mes de subida.** Está bajo `wp-content/uploads/AAAA/MM/`, con
   el año y el mes de la subida (`.../2026/10/Poder-de-Compra-de-la-Leche_Base_marzo-2024-1.xlsx`). Una URL
   fija se rompe en silencio. `url_vigente` la saca de la página de INALE y rechaza si hay cero o más de un
   enlace.
2. **La tabla no está al principio.** La cabecera está en la **fila 11** (las diez primeras son título, avisos
   y filas vacías) y los datos arrancan en la fila 12; al final hay filas vacías hasta la 186, que no son
   datos. Una fila sin fecha se saltea; una con números y sin fecha se rechaza en lugar de perderse.
3. **Dos bloques lado a lado que no se pueden confundir.** Las columnas B–D son el bloque en **pesos** y
   G–I el bloque en **dólares** (E y F separan). En `Poder de Compra` la cabecera de los dos bloques es
   idéntica (`Mes/Año`, `Poder Compra marzo 2014`, `Poder Compra marzo 2024`), **no dice ($) ni (US$)**; las
   hojas hermanas `Indice de Costos` e `Indice de Precio` sí los etiquetan así en el mismo orden, y la fila 9
   aclara «en base a valores en pesos y dólares». El lector toma el bloque izquierdo como pesos y el derecho
   como dólares, y exige que las fechas de los dos bloques coincidan.
4. **Los dos bloques son casi iguales, pero no idénticos.** Medido: en 143 de los 153 meses los valores en
   pesos y en dólares coinciden al decimal; en **10 meses difieren**, con un máximo de 0,0124 (2022-06:
   98,8473 en pesos contra 98,8349 en dólares, base 2024; 2015-10 base 2014: 63,3553 contra 63,3575). No se
   supone igualdad ni se copia un bloque sobre el otro: cada uno se lee de su columna.
5. **Dos bases en la misma tabla.** Cada bloque trae `… marzo 2014` y `… marzo 2024`. Medido: marzo 2014 vale
   100 en la base 2014 y 120,5603 en la base 2024; marzo 2024 vale 82,9461 en la base 2014 y 100 en la base
   2024. Las columnas base 2024 son fórmulas (`=C12*$D$132/$C$132`, con la fila 132 = 2024-03) y algunas
   celdas base 2014 son la fórmula inversa; se leen los valores calculados que trae el archivo, sin recalcular.
6. **Hojas que no son la serie.** El libro trae también `Indice de Costos` (181×13), `Indice de Precio`
   (164×10) y dos restos de plantilla, `ModelRiskDSN` (1×2) y `ModelRiskSYS1` (1×1). Se lee únicamente
   `Poder de Compra`.
7. **Un mes que falta, repetido o con fecha que no es el primero del mes** rompe la serie y rechaza el
   archivo; un valor vacío, no numérico, infinito o no positivo también se rechaza (medido: los 153 meses
   tienen los cuatro valores completos, entre 59,49 y 121,50).
8. **Es un índice, no un monto en pesos ni en dólares.** Los valores son números índice con base 100 en el
   mes indicado; no se convierten a precios ni se comparan con unidades monetarias.

Uso:
    python -m uydatos.inale_poder_compra bajar poder_compra.xlsx
    python -m uydatos.inale_poder_compra ver poder_compra.xlsx 2026-01 2026-11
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

PAGINA = "https://www.inale.org/estadisticas/poder-de-compra-de-la-leche/"
NOMBRE = "Poder-de-Compra-de-la-Leche_Base_marzo-2024-1.xlsx"
# La última URL conocida, por si la página no responde. Cambia cada vez que INALE republica.
URL_RESPALDO = "https://www.inale.org/wp-content/uploads/2026/10/" + NOMBRE
HOJA = "Poder de Compra"
FILA_CABECERA = 11
# La cabecera cruda de B–I: dos bloques con las mismas etiquetas, separados por dos columnas vacías.
CABECERA = [
    "Mes/Año",
    "Poder Compra marzo 2014",
    "Poder Compra marzo 2024",
    "",
    "",
    "Mes/Año",
    "Poder Compra marzo 2014",
    "Poder Compra marzo 2024",
]
CAMPOS = (
    "poder_compra_pesos_2014",
    "poder_compra_pesos_2024",
    "poder_compra_usd_2014",
    "poder_compra_usd_2024",
)
_ENLACE = re.compile(r'href="([^"]*' + re.escape(NOMBRE) + r')"')


class PoderCompraInvalido(DatosInvalidos):
    """La planilla no tiene la forma que el lector exige."""


def _texto(celda: object) -> str:
    """La celda como texto con los espacios internos colapsados (`None` es texto vacío)."""
    return " ".join(str(celda).split()) if celda is not None else ""


def leer(ruta: Path) -> list[dict]:
    """Los meses de la hoja `Poder de Compra`: `mes` (`AAAA-MM`) y el poder de compra en pesos y en dólares
    con base marzo 2014 y marzo 2024, de menor a mayor. Un mes que falta, repetido o con un valor no positivo
    rechaza el archivo."""
    ruta = Path(ruta)
    try:
        if HOJA not in hojas.nombres(ruta):
            raise PoderCompraInvalido(f"{ruta.name}: no tiene la hoja `{HOJA}`: {hojas.nombres(ruta)}")
        filas = hojas.leer(ruta, HOJA)
    except hojas.HojasInvalido as e:
        raise PoderCompraInvalido(str(e)) from None
    cabecera = None
    if len(filas) >= FILA_CABECERA and len(filas[FILA_CABECERA - 1]) >= 9:
        cabecera = [_texto(c) for c in filas[FILA_CABECERA - 1][1:9]]
    if cabecera != CABECERA:
        raise PoderCompraInvalido(
            f"{ruta.name}: la cabecera es {cabecera}, se esperaba {CABECERA} (fila {FILA_CABECERA})"
        )
    meses: dict[str, dict] = {}
    for n, f in enumerate(filas, 1):
        if n <= FILA_CABECERA:
            continue
        if len(f) < 9:
            if len(f) > 1 and isinstance(f[1], (datetime, date)):
                raise PoderCompraInvalido(f"{ruta.name}: fila {n}, el bloque en pesos está truncado")
            continue
        donde = f"{ruta.name}: fila {n}"
        if isinstance(f[1], (datetime, date)):
            d = f[1]
            if d.day != 1:
                raise PoderCompraInvalido(f"{donde}: {d:%Y-%m-%d} no es un primero de mes")
            clave = f"{d.year}-{d.month:02d}"
            if clave in meses:
                raise PoderCompraInvalido(f"{donde}: {clave} aparece dos veces")
            g = f[6]
            if not isinstance(g, (datetime, date)):
                raise PoderCompraInvalido(f"{donde}: {clave}, el bloque en dólares no tiene fecha: {g!r}")
            if g.day != 1:
                raise PoderCompraInvalido(f"{donde}: {g:%Y-%m-%d} no es un primero de mes")
            if (g.year, g.month) != (d.year, d.month):
                raise PoderCompraInvalido(
                    f"{donde}: los bloques no tienen el mismo mes: pesos {clave}, dólares {g.year}-{g.month:02d}"
                )
            valores = []
            for k, campo in zip((2, 3, 7, 8), CAMPOS):
                v = f[k]
                if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not v > 0:
                    raise PoderCompraInvalido(f"{donde}: {clave}, {campo} {v!r} no es un número positivo")
                valores.append(float(v))
            meses[clave] = {"mes": clave, **dict(zip(CAMPOS, valores))}
        elif any(isinstance(f[k], (int, float)) and not isinstance(f[k], bool) for k in (2, 3, 7, 8)):
            raise PoderCompraInvalido(
                f"{ruta.name}: fila {n}, la fecha {f[1]!r} de un mes con mediciones no es una fecha"
            )
    if len(meses) < 24:
        raise PoderCompraInvalido(f"{ruta.name}: trae {len(meses)} meses, no es la serie de poder de compra")
    orden = sorted(meses)
    a, m = map(int, orden[0].split("-"))
    for clave in orden:
        if clave != f"{a}-{m:02d}":
            raise PoderCompraInvalido(f"{ruta.name}: falta {a}-{m:02d} antes de {clave}")
        a, m = a + (m == 12), m % 12 + 1
    return [meses[k] for k in orden]


def url_vigente() -> str:
    """La URL del `.xlsx` que INALE publica hoy, sacada de su página. **Sale a la red.**"""
    try:
        html = red.pedir(PAGINA).decode("utf-8", "replace")
    except OSError:
        return URL_RESPALDO
    enlaces = sorted(set(_ENLACE.findall(html)))
    if len(enlaces) != 1:
        raise PoderCompraInvalido(f"{PAGINA}: {len(enlaces)} enlaces a {NOMBRE}, se esperaba 1")
    return enlaces[0]


def descargar(destino: Path, url: Optional[str] = None) -> Path:
    """Baja la planilla a `destino`. **Sale a la red.**"""
    return red.bajar(url or url_vigente(), destino)


def sello(ruta: Path, *, url: Optional[str] = None, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello("INALE, índice de poder de compra de la leche", ruta=Path(ruta), url=url, filas=filas)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.inale_poder_compra", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la planilla de poder de compra (sale a la red)")
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="el poder de compra entre dos meses de un archivo")
    v.add_argument("archivo", type=Path)
    v.add_argument("desde")
    v.add_argument("hasta")
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.destino))
        return 0
    try:
        meses = leer(args.archivo)
    except (PoderCompraInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    elegidos = [m for m in meses if args.desde <= m["mes"] <= args.hasta]
    print(f"# {len(meses)} meses, {meses[0]['mes']} a {meses[-1]['mes']}")
    for m in elegidos:
        print(
            m["mes"],
            f"pesos 2014 {m['poder_compra_pesos_2014']:.4f}",
            f"2024 {m['poder_compra_pesos_2024']:.4f}",
            f"US$ 2014 {m['poder_compra_usd_2014']:.4f}",
            f"2024 {m['poder_compra_usd_2024']:.4f}",
        )
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "inale_poder_compra",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-24",
    "trampa": (
        "La URL del .xlsx cambia con el año y mes de subida; la hoja Poder de Compra tiene dos bloques lado a "
        "lado (pesos y dólares) con cabecera idéntica y dos bases (marzo 2014 y marzo 2024), casi iguales pero "
        "distintos en 10 meses; la cabecera está en la fila 11."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """Los meses de poder de compra: 153 desde 2014-03; la URL cambia y se resuelve en la página."""
    ruta = descargar(d / "poder_compra.xlsx")
    return {"ruta": ruta, **registro.forma(leer(ruta))}
