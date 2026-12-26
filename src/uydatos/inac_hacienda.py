"""Precios de la hacienda gorda de INAC, mes por mes desde noviembre de 1998: novillo, vaca, vaquillona y ovinos.

La serie mensual de INAC (`webinac - serie mensual precios de hacienda.xlsx`) tiene una hoja `HACIENDA` con la
tabla y otras cinco que son gráficos. Medido el 09/12/2026: 337 meses seguidos, de 1998-11 a 2026-11. Los precios
son **USD corrientes por kilo**, contado, puestos en frigorífico, y la planilla distingue «en pie», «en 4ta
balanza» y «en gancho» (los ovinos).

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **La columna `Fecha` miente.** Trae una fecha en 88 de las 337 filas y en 37 de ellas no coincide con `Año` y
   `Mes` (de abril a agosto de 2019 todas dicen 2019-03-05). Se ignora y el período sale solo de `Año` y `Mes`.
2. **El mes viene escrito a mano y no siempre igual**: `Set` en 27 años y `set` una vez (septiembre de 2026), el
   resto con mayúscula inicial. Se compara sin distinguir mayúsculas y se rechaza un mes que no sea uno de los
   doce abreviados.
3. **La cabecera tiene dos filas y celdas combinadas**: la primera nombra el producto solo en la primera de sus
   columnas (`NOVILLO GORDO(a)` cubre «en pie» y «en 4ta balanza»), y la segunda, la unidad. Las columnas se
   fijan por posición y se **verifica el texto exacto de ambas filas**: una columna que se corra o se renombre
   rechaza el archivo en lugar de poner un precio de vaca bajo el nombre del novillo.
4. **Las series empiezan en años distintos**: el novillo en pie en 1998, el precio en 4ta balanza en 2003, el
   novillo de campo en 2017, los plazos de «45 días a levantar» en 2019, el cordero en 2011 y las ovejas en 2017.
   Antes de eso la celda está vacía y sale `None`: no es cero.
5. **«En pie» y «en 4ta balanza» no son comparables**: el novillo en 4ta balanza cuesta entre 1,77 y 1,94
   veces el novillo en pie en toda la serie. La planilla no define «4ta balanza» (solo dice que equivale a la
   «2da. balanza» de publicaciones anteriores y al puesto 4 del SEIIC) y este lector no lo traduce a otra cosa.
6. **Son precios corrientes**: no descuentan la inflación de Estados Unidos ni son pesos.

Uso:
    python -m uydatos.inac_hacienda bajar hacienda.xlsx
    python -m uydatos.inac_hacienda ver hacienda.xlsx 2026-01 2026-11
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path
from typing import Optional, Sequence

from uydatos import errores, hojas, procedencia, red, registro
from uydatos.errores import DatosInvalidos

PAGINA = "https://www.inac.uy/innovaportal/v/5541/37/innova.bs/precios"
NOMBRE = "webinac---serie-mensual-precios-de-hacienda.xlsx"
# La última URL conocida, por si la página no responde.
URL_RESPALDO = "https://www.inac.uy/innovaportal/file/10953/1/" + NOMBRE
HOJA = "HACIENDA"
FILA_PRODUCTO = 10  # 0-based: la fila 11 de la hoja
FILA_UNIDAD = 11
PRIMERA_FILA_DE_DATOS = 12

#: posición de la columna -> (clave, producto de la fila 11, unidad de la fila 12), con el texto exacto de la planilla
COLUMNAS = {
    3: ("novillo_en_pie", "NOVILLO GORDO(a)", "USD/kg en pie"),
    4: ("novillo_4ta_balanza", None, "USD/kg en 4ta balanza(b)"),
    5: ("novillo_campo_4ta_balanza", "Novillo Campo(g)", "USD/kg en 4ta balanza(g)"),
    6: ("novillo_campo_45_dias_4ta_balanza", "Novillo Campo(g) 45 días a levantar", "USD/kg en 4ta balanza (h)"),
    7: ("vaca_en_pie", "VACA(c)", "USD/kg en pie"),
    8: ("vaca_4ta_balanza", None, "USD/kg en 4ta balanza(b)"),
    9: ("vaca_45_dias_4ta_balanza", "Vaca 45 días a levantar", "USD/kg en 4ta balanza(b)"),
    10: ("vaquillona_en_pie", "VAQUILLONA(d)", "USD/kg en pie"),
    11: ("vaquillona_4ta_balanza", None, "USD/kg en 4ta balanza(b)"),
    12: ("vaquillona_campo_4ta_balanza", "Vaquillona Campo(g)", "USD/kg en 4ta balanza(g)"),
    13: ("vaquillona_campo_45_dias_4ta_balanza", "Vaquillona Campo(g) 45 días a levantar", "USD/kg en 4ta balanza(h)"),
    14: ("cordero_en_gancho", "CORDERO(e)", "USD/kg en gancho"),
    15: ("oveja_en_gancho", "OVEJAS(f)", "USD/kg en gancho"),
}
_MESES = {
    m: i for i, m in enumerate(("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "set", "oct", "nov", "dic"), 1)
}
_ENLACE = re.compile(r'href="([^"]*serie-mensual-precios-de-hacienda\.xlsx)"')
PRECIO_MAXIMO = 30.0  # USD/kg: lo más caro de la serie es 6,70


class HaciendaInvalida(DatosInvalidos):
    """La planilla no tiene la forma que el lector exige."""


def _texto(celda: object) -> Optional[str]:
    return " ".join(str(celda).split()) if celda not in (None, "") else None


def leer(ruta: Path) -> list[dict]:
    """Los meses de la hoja `HACIENDA`: `mes` (`AAAA-MM`) y `precios` (`{clave: USD/kg o None}`), de menor a mayor."""
    ruta = Path(ruta)
    try:
        if HOJA not in hojas.nombres(ruta):
            raise HaciendaInvalida(f"{ruta.name}: no tiene la hoja `{HOJA}`")
        filas = hojas.leer(ruta, HOJA)
    except hojas.HojasInvalido as e:
        raise HaciendaInvalida(str(e)) from None
    if len(filas) <= PRIMERA_FILA_DE_DATOS or len(filas[FILA_UNIDAD]) < 16:
        raise HaciendaInvalida(f"{ruta.name}: la hoja `{HOJA}` no tiene la forma esperada")
    if [_texto(c) for c in filas[FILA_PRODUCTO][:3]] != ["Año", "Fecha", "Mes"]:
        raise HaciendaInvalida(f"{ruta.name}: la fila de cabecera no empieza con Año, Fecha, Mes")
    for pos, (clave, producto, unidad) in COLUMNAS.items():
        real_producto, real_unidad = _texto(filas[FILA_PRODUCTO][pos]), _texto(filas[FILA_UNIDAD][pos])
        if real_producto != producto or real_unidad != unidad:
            raise HaciendaInvalida(
                f"{ruta.name}: la columna {pos} dice {(real_producto, real_unidad)} y se esperaba {(producto, unidad)} "
                f"({clave}): la planilla cambió de forma"
            )
    meses: dict[str, dict] = {}
    for n, f in enumerate(filas[PRIMERA_FILA_DE_DATOS:], PRIMERA_FILA_DE_DATOS + 1):
        if isinstance(f[0], bool) or not isinstance(f[0], (int, float)):
            if _texto(f[2]) and any(isinstance(x, (int, float)) and not isinstance(x, bool) for x in f[3:16]):
                raise HaciendaInvalida(f"{ruta.name}: fila {n}, el año {f[0]!r} de un mes con precios no es un número")
            continue
        donde = f"{ruta.name}: fila {n}"
        if not math.isfinite(f[0]):
            raise HaciendaInvalida(f"{donde}: el año {f[0]!r} no es finito")
        if not 1900 <= f[0] <= 2100:
            raise HaciendaInvalida(f"{donde}: el año {f[0]!r} está fuera de 1900..2100")
        mes = _MESES.get((_texto(f[2]) or "").lower())
        if mes is None or f[0] != int(f[0]):
            raise HaciendaInvalida(f"{donde}: el período {f[0]!r} {f[2]!r} no es «Año» y un mes abreviado")
        clave = f"{int(f[0])}-{mes:02d}"
        if clave in meses:
            raise HaciendaInvalida(f"{donde}: {clave} aparece dos veces")
        precios: dict[str, Optional[float]] = {}
        for pos, (nombre, _, _) in COLUMNAS.items():
            v = f[pos] if pos < len(f) else None
            if v in (None, ""):
                precios[nombre] = None
                continue
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 < v < PRECIO_MAXIMO:
                raise HaciendaInvalida(
                    f"{donde}: {clave}, {nombre} {v!r} no es un precio entre 0 y {PRECIO_MAXIMO} USD/kg"
                )
            precios[nombre] = float(v)
        meses[clave] = {"mes": clave, "precios": precios}
    if len(meses) < 24:
        raise HaciendaInvalida(f"{ruta.name}: trae {len(meses)} meses, no es la serie de hacienda")
    orden = sorted(meses)
    a, m = map(int, orden[0].split("-"))
    for clave in orden:
        if clave != f"{a}-{m:02d}":
            raise HaciendaInvalida(f"{ruta.name}: falta {a}-{m:02d} antes de {clave}")
        a, m = a + (m == 12), m % 12 + 1
    return [meses[k] for k in orden]


def url_vigente() -> str:
    """La URL del XLSX que INAC publica hoy, sacada de su página de precios. **Sale a la red.**"""
    try:
        html = red.pedir(PAGINA).decode("utf-8", "replace")
    except OSError:
        return URL_RESPALDO
    enlaces = sorted(set(_ENLACE.findall(html)))
    if len(enlaces) != 1:
        raise HaciendaInvalida(f"{PAGINA}: {len(enlaces)} enlaces a la serie mensual de hacienda, se esperaba 1")
    return enlaces[0] if enlaces[0].startswith("http") else "https://www.inac.uy" + enlaces[0]


def descargar(destino: Path, url: Optional[str] = None) -> Path:
    """Baja la planilla a `destino`. **Sale a la red.**"""
    return red.bajar(url or url_vigente(), destino)


def sello(ruta: Path, *, url: Optional[str] = None, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello("INAC, serie mensual de precios de hacienda", ruta=Path(ruta), url=url, filas=filas)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.inac_hacienda", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la serie mensual de hacienda (sale a la red)")
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="los precios del novillo entre dos meses de un archivo")
    v.add_argument("archivo", type=Path)
    v.add_argument("desde")
    v.add_argument("hasta")
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.destino))
        return 0
    try:
        meses = leer(args.archivo)
    except (HaciendaInvalida, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    print(f"# {len(meses)} meses, {meses[0]['mes']} a {meses[-1]['mes']}")
    for m in meses:
        if args.desde <= m["mes"] <= args.hasta:
            p = m["precios"]
            print(m["mes"], "novillo en pie", p["novillo_en_pie"], "4ta balanza", p["novillo_4ta_balanza"])
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "inac_hacienda",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-09",
    "trampa": (
        "La columna Fecha no coincide con Año y Mes en 37 de 88 filas, el mes viene como «Set» y «set», la "
        "cabecera es de dos filas, y «en pie» y «en 4ta balanza» no son comparables."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """Los meses de la serie de hacienda: 337 desde 1998; un mes que falta rechaza la lectura."""
    ruta = descargar(d / "hacienda.xlsx")
    return {"ruta": ruta, **registro.forma([{"mes": m["mes"]} for m in leer(ruta)])}
