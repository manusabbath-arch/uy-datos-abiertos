"""Remisión de leche a plantas industriales de INALE: litros, sólidos, grasa y proteína, mes por mes desde 2002.

El INALE publica un `.xls` («Remisión a planta y composición de la leche») con cinco hojas, de las cuales la que
sirve es `Listado Datos`: una fila por mes. Medido el 09/12/2026: 298 meses seguidos, de 2002-01 a 2026-10.
**Remisión** es la leche cruda que los tambos mandan a las plantas; no es la producción total (excluye lo que se
consume o industrializa en el propio establecimiento).

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **La URL del archivo cambia cada mes.** Está bajo `wp-content/uploads/AAAA/MM/`, con el año y el mes de la
   subida (`.../2026/10/Remision-a-planta-y-composicion.xls`). Una URL fija se rompe en silencio. `url_vigente`
   la saca de la página de INALE y rechaza si hay cero o más de un enlace.
2. **Es un `.xls` y las fechas son seriales de Excel** (`37257.0` es 2002-01-01). Se convierten y se exige
   un primero de mes.
3. **Hay 5 hojas y solo una es la tabla.** La primera es una matriz de años por meses para mirar, y
   `ModelRiskDSN` y `ModelRiskSYS1` son restos del modelo de planilla: se leen únicamente `Listado Datos`.
4. **Los kilos de sólidos no son una medición: son una cuenta.** La nota de la hoja lo dice y se verificó:
   litros × 1,03 × (grasa + proteína) da el valor publicado con un desvío menor a 0,001% en los 298 meses. El lector
   rechaza una fila donde no se cumple (hasta 0,5%).
5. **Una parte de la serie es estimada y la planilla no dice qué meses.** La fuente declara que 2015, 2016 y 2018
   a 2023 se estiman a partir de FFDSAL y que 2002 a 2014 y 2017 son de DIEA; 51 meses traen decimales en los litros
   (de 2015 a 2026), el resto son enteros. No se marca ningún mes como «estimado» ni «oficial»: no se puede probar.
6. **Un valor repetido.** Abril y mayo de 2002 traen los mismos 77.630.000 litros: no es un error de lectura, es
   lo que publica la fuente.
7. **Grasa y proteína son fracciones, no porcentajes** (`0,0352` es 3,52%) aunque el encabezado diga `(%)`. Un
   valor mayor que 1 rechaza la fila: sería otra unidad.

Uso:
    python -m uydatos.inale_leche bajar remision.xls
    python -m uydatos.inale_leche ver remision.xls 2025-10 2026-10
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Optional, Sequence

from uydatos import errores, hojas, procedencia, red, registro
from uydatos.errores import DatosInvalidos

PAGINA = "https://www.inale.org/estadisticas/remision-a-planta/"
NOMBRE = "Remision-a-planta-y-composicion.xls"
# La última URL conocida, por si la página no responde. Cambia cada mes.
URL_RESPALDO = "https://www.inale.org/wp-content/uploads/2026/10/" + NOMBRE
HOJA = "Listado Datos"
CABECERA = [
    "Fecha",
    "Remisión (litros)",
    "Remisión (kilos sólidos)",
    "Contenido de Grasa (%)",
    "Contenido de Proteína (%)",
]
TOLERANCIA_SOLIDOS = 0.005
_ORIGEN_EXCEL = date(1899, 12, 30)
_ENLACE = re.compile(r'href="([^"]*' + re.escape(NOMBRE) + r')"')


class LecheInvalida(DatosInvalidos):
    """La planilla no tiene la forma que el lector exige."""


def leer(ruta: Path) -> list[dict]:
    """Los meses de la hoja `Listado Datos`: `mes` (`AAAA-MM`), `litros`, `solidos_kg`, `grasa` y `proteina`
    (fracciones), de menor a mayor. Un mes que falta, repetido o que no cierra la cuenta de sólidos rechaza el
    archivo."""
    ruta = Path(ruta)
    try:
        if HOJA not in hojas.nombres(ruta):
            raise LecheInvalida(f"{ruta.name}: no tiene la hoja `{HOJA}`: {hojas.nombres(ruta)}")
        filas = hojas.leer(ruta, HOJA)
    except hojas.HojasInvalido as e:
        raise LecheInvalida(str(e)) from None
    cab = next(([str(c).strip() for c in f[1:6]] for f in filas if len(f) > 1 and str(f[1]).strip() == "Fecha"), None)
    if cab != CABECERA:
        raise LecheInvalida(f"{ruta.name}: la cabecera es {cab}, se esperaba {CABECERA}")
    meses: dict[str, dict] = {}
    for n, f in enumerate(filas, 1):
        if len(f) < 6:
            continue
        if isinstance(f[1], bool) or not isinstance(f[1], (int, float)):
            if any(isinstance(x, (int, float)) and not isinstance(x, bool) for x in f[2:6]):
                raise LecheInvalida(
                    f"{ruta.name}: fila {n}, la fecha {f[1]!r} de un mes con mediciones no es un serial"
                )
            continue
        donde = f"{ruta.name}: fila {n}"
        try:
            d = _ORIGEN_EXCEL + timedelta(days=int(f[1]))
        except (OverflowError, ValueError):
            raise LecheInvalida(f"{donde}: el serial de fecha {f[1]!r} no es una fecha") from None
        if d.day != 1 or f[1] != int(f[1]):
            raise LecheInvalida(f"{donde}: {d} no es un primero de mes")
        clave = f"{d.year}-{d.month:02d}"
        if clave in meses:
            raise LecheInvalida(f"{donde}: {clave} aparece dos veces")
        valores = []
        for k, campo in zip((2, 3, 4, 5), ("litros", "sólidos", "grasa", "proteína")):
            v = f[k]
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not v > 0:
                raise LecheInvalida(f"{donde}: {clave}, {campo} {v!r} no es un número positivo")
            valores.append(float(v))
        litros, solidos, grasa, proteina = valores
        if grasa >= 1 or proteina >= 1:
            raise LecheInvalida(
                f"{donde}: {clave}, grasa {grasa} o proteína {proteina} no son fracciones menores que 1"
            )
        esperado = litros * 1.03 * (grasa + proteina)
        if abs(solidos / esperado - 1) > TOLERANCIA_SOLIDOS:
            raise LecheInvalida(
                f"{donde}: {clave}, los sólidos {solidos:.0f} no son litros x 1,03 x (grasa + proteína) = "
                f"{esperado:.0f}"
            )
        meses[clave] = {"mes": clave, "litros": litros, "solidos_kg": solidos, "grasa": grasa, "proteina": proteina}
    if len(meses) < 24:
        raise LecheInvalida(f"{ruta.name}: trae {len(meses)} meses, no es la serie de remisión")
    orden = sorted(meses)
    a, m = map(int, orden[0].split("-"))
    for clave in orden:
        if clave != f"{a}-{m:02d}":
            raise LecheInvalida(f"{ruta.name}: falta {a}-{m:02d} antes de {clave}")
        a, m = a + (m == 12), m % 12 + 1
    return [meses[k] for k in orden]


def url_vigente() -> str:
    """La URL del `.xls` que INALE publica hoy, sacada de su página. **Sale a la red.**"""
    try:
        html = red.pedir(PAGINA).decode("utf-8", "replace")
    except OSError:
        return URL_RESPALDO
    enlaces = sorted(set(_ENLACE.findall(html)))
    if len(enlaces) != 1:
        raise LecheInvalida(f"{PAGINA}: {len(enlaces)} enlaces a {NOMBRE}, se esperaba 1")
    return enlaces[0]


def descargar(destino: Path, url: Optional[str] = None) -> Path:
    """Baja la planilla a `destino`. **Sale a la red.**"""
    return red.bajar(url or url_vigente(), destino)


def sello(ruta: Path, *, url: Optional[str] = None, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello(
        "INALE, remisión a planta y composición de la leche", ruta=Path(ruta), url=url, filas=filas
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.inale_leche", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la planilla de remisión (sale a la red)")
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="la remisión entre dos meses de un archivo")
    v.add_argument("archivo", type=Path)
    v.add_argument("desde")
    v.add_argument("hasta")
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.destino))
        return 0
    try:
        meses = leer(args.archivo)
    except (LecheInvalida, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    elegidos = [m for m in meses if args.desde <= m["mes"] <= args.hasta]
    print(f"# {len(meses)} meses, {meses[0]['mes']} a {meses[-1]['mes']}")
    for m in elegidos:
        print(
            m["mes"],
            f"{m['litros']:.0f} L",
            f"{m['solidos_kg']:.0f} kg sólidos",
            f"grasa {m['grasa']:.4f}",
            f"prot {m['proteina']:.4f}",
        )
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "inale_leche",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-09",
    "trampa": (
        "La URL del .xls lleva el año y mes de subida y cambia cada mes; los sólidos son una cuenta (litros x "
        "1,03 x (grasa + proteína)); una parte de la serie es estimada y no dice qué meses."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """Los meses de remisión de leche: casi trescientos desde 2002; la URL cambia y se resuelve en la página."""
    ruta = descargar(d / "remision.xls")
    return {"ruta": ruta, **registro.forma(leer(ruta))}
