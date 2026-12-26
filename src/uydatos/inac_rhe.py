"""Relación Hacienda/Exportación (RHE) semanal de INAC: novillo y vaca en 4ta balanza sobre la exportación.

La planilla se publica en la página de precios de INAC
(<https://www.inac.uy/innovaportal/v/5541/37/innova.bs/precios>) con un enlace fechado
`serie-rhe-DD-MM-AAAA.xlsx`. La página propia de «RHE bovinos» no enlaza esta planilla: solo un iframe de
PowerBI y un PDF (medido el 24/12/2026); el XLSX semanal vive en la página de precios.

**Medido el 24/12/2026 (hora de Montevideo)** sobre
`https://www.inac.uy/innovaportal/file/11140/1/serie-rhe-12-12-2026.xlsx` (HTTP 200, 119.449 bytes, sha256
`04a1debd468089fa804f7c4af199a0ea44877a0b662720f5413aef01683d6702`): XLSX (ZIP OOXML, sin codificación ni
delimitador de texto), una sola hoja `Serie RHE` de 1.152 filas por 7 columnas. Las filas 1-4 son título y
explicación, la 6 agrupa las columnas con celdas combinadas y la 7 trae los nombres; los datos empiezan en la
fila 8. Trae **1.145 semanas seguidas**, de 2005-01-02 a 2026-12-12, todas de domingo a sábado, sin huecos y
sin una sola celda vacía.

Qué es el RHE
-------------
Es el cociente entre el **promedio móvil de 3 semanas** del precio de la hacienda gorda en 4ta balanza
(ponderado, USD/kg) y el ingreso promedio de exportación de carne bovina (IMEx, ponderado, USD/kg peso canal).
**No es el ACG** (el precio spot que publican los consignatarios) **ni el `inac_hacienda` mensual**: el RHE es
semanal y suavizado a tres semanas; las columnas `precio_novillo_usd_kg` y `precio_vaca_usd_kg` ya vienen
promediadas, no son el precio de esa semana suelta.

Las trampas, y por qué el lector las corta
------------------------------------------
1. **La URL cambia cada semana y el nombre es DD-MM-AAAA.** La página de precios tiene el enlace del archivo
   vigente (`serie-rhe-12-12-2026.xlsx` el 24/12/2026); si se ordenaran los nombres como texto, `31-12-2025`
   quedaría antes que `05-01-2026`. `url_vigente()` extrae todos los enlaces `serie-rhe-DD-MM-AAAA.xlsx`,
   parsea la fecha y elige la más reciente; rechaza fechas imposibles y dos enlaces con la misma fecha. Si la
   página no responde, usa `URL_RESPALDO`.
2. **La fecha del nombre es el fin de la semana, no el inicio.** `serie-rhe-12-12-2026.xlsx` termina el sábado
   12/12/2026; esa semana empieza el domingo 06/12/2026. El lector no deriva `semana_inicio` del nombre: la lee
   de la columna `INICIO`.
3. **La cabecera ocupa dos filas y tiene celdas combinadas.** La fila 6 dice `SEMANA` (dos columnas),
   `PROMEDIO MOVIL 3 SEMANAS` (tres) y `RELACIONES` (dos); la fila 7 nombra cada columna. Se verifica el texto
   exacto de ambas, incluida la asimetría medida `Relación` (con tilde) en novillo y `Relacion` (sin tilde) en
   vaca. Una columna que se corra o se renombre rechaza el archivo en lugar de poner la vaca bajo el novillo.
4. **El RHE es promedio móvil de 3 semanas, no un precio semanal ni el ACG spot.** Las columnas `rhe_novillo`
   y `rhe_vaca` se devuelven tal cual. Medido: coinciden con `precio / exportación` a precisión de coma
   flotante (diferencia máxima 7,3e-15 en las 1.145 filas), pero el lector no las recalcula ni exige la
   identidad: si la fuente redondea, el número publicado es el que vale.
5. **Las semanas son corridas, de domingo a sábado.** Medido: 1.145 semanas de 7 días exactos, cada una empieza
   el domingo y termina el sábado, y la siguiente empieza al día siguiente de la anterior. Un hueco, una semana
   repetida o una que no va de domingo a sábado rechazan la serie entera.
6. **Un vacío es `None`, nunca cero.** Medido: 0 celdas vacías en las 5 columnas numéricas de las 1.145 filas.
   Una celda en blanco queda en `None`; un valor no numérico, booleano, infinito, `NaN`, `<= 0` o fuera de
   rango rechaza. Rangos declarados: USD/kg entre 0 y 30 (medido: exportación 1,59 a 6,89; novillo 1,59 a 6,14;
   vaca 1,45 a 5,73) y relación entre 0 y 5 (medido: novillo 0,687 a 1,161; vaca 0,584 a 1,104).
7. **Términos de INAC: uso local, no distribución.** Los términos del portal
   (<https://www.inac.uy/innovaportal/v/14571/37/innova.bs/terminos-y-condiciones-de-uso-del-portal-del-instituto-nacional-de-carnes-inac>)
   prohíben cualquier distribución, publicación o explotación comercial o promocional de los contenidos sin
   permiso previo por escrito de INAC (medido el 24/12/2026). Por eso este lector queda **local**: no se
   publica en la URL pública del MCP. El sello lleva `licencia=None` y `licencia_url` con esos términos.

Contrato de `leer()`
--------------------
Devuelve una fila por semana, de menor a mayor:

- `semana_inicio`, `semana_fin`: `AAAA-MM-DD` (domingo y sábado).
- `ingreso_exportacion_usd_kg`: ingreso promedio de exportación de carne bovina, USD/kg peso canal.
- `precio_novillo_usd_kg`, `precio_vaca_usd_kg`: promedio móvil de 3 semanas en 4ta balanza, USD/kg.
- `rhe_novillo`, `rhe_vaca`: relación semanal publicada (adimensional).

Rechaza el archivo entero (`RheInvalido`) si falta la hoja `Serie RHE`, no es un XLSX, cambia el título de la
fila 2 o la cabecera de las filas 6-7, una fila tiene datos sin fecha, una fecha no es fecha, una semana no va
de domingo a sábado, una semana falta o se repite, o un valor no es un número positivo dentro de rango.

Uso:
    python -m uydatos.inac_rhe bajar datos/rhe.xlsx
    python -m uydatos.inac_rhe ver datos/rhe.xlsx 2026-11-01 2026-12-12
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional, Sequence

from uydatos import errores, hojas, procedencia, red, registro
from uydatos.errores import DatosInvalidos

PAGINA = "https://www.inac.uy/innovaportal/v/5541/37/innova.bs/precios"
HOJA = "Serie RHE"
# La última URL conocida, por si la página no responde. Cambia cada semana.
URL_RESPALDO = "https://www.inac.uy/innovaportal/file/11140/1/serie-rhe-12-12-2026.xlsx"
TERMINOS_URL = (
    "https://www.inac.uy/innovaportal/v/14571/37/innova.bs/"
    "terminos-y-condiciones-de-uso-del-portal-del-instituto-nacional-de-carnes-inac"
)
FILA_TITULO = 1  # 0-based: la fila 2 de la hoja
TITULO = "RELACION HACIENDA/EXPORTACION (RHE)"
FILA_GRUPOS = 5  # la fila 6, con celdas combinadas
GRUPOS = {0: "SEMANA", 2: "PROMEDIO MOVIL 3 SEMANAS", 5: "RELACIONES"}
FILA_CABECERA = 6  # la fila 7
PRIMERA_FILA_DE_DATOS = 7  # la fila 8

COLUMNAS = (
    "semana_inicio",
    "semana_fin",
    "ingreso_exportacion_usd_kg",
    "precio_novillo_usd_kg",
    "precio_vaca_usd_kg",
    "rhe_novillo",
    "rhe_vaca",
)
#: posición de la columna -> (clave, texto exacto de la fila 7, valor máximo del contrato)
_VALORES = {
    2: ("ingreso_exportacion_usd_kg", "Ingreso Promedio Exportación (USD/kg canal)", 30.0),
    3: ("precio_novillo_usd_kg", "Precio Novillo Gordo (USD/kg en 4ta.bal)", 30.0),
    4: ("precio_vaca_usd_kg", "Precio Vaca Gorda (USD/kg en 4ta.bal)", 30.0),
    5: ("rhe_novillo", "Relación Semanal NOVILLO/Exportación", 5.0),
    6: ("rhe_vaca", "Relacion Semanal VACA/Exportación", 5.0),
}
CABECERAS = ("INICIO", "FIN") + tuple(v[1] for _, v in sorted(_VALORES.items()))
_NOMBRE = re.compile(r"serie-rhe-(\d{2})-(\d{2})-(\d{4})\.xlsx$")
_ENLACE = re.compile(r'href="([^"]*serie-rhe-\d{2}-\d{2}-\d{4}\.xlsx)"')


class RheInvalido(DatosInvalidos):
    """La planilla o la página no tienen la forma que el lector exige."""


def _texto(celda: object) -> Optional[str]:
    return " ".join(str(celda).split()) if celda not in (None, "") else None


def _fecha(celda: object, donde: str, nombre: str) -> date:
    if isinstance(celda, bool) or not isinstance(celda, (datetime, date)):
        raise RheInvalido(f"{donde}: {nombre} {celda!r} no es una fecha")
    if isinstance(celda, datetime) and (celda.hour, celda.minute, celda.second, celda.microsecond) != (0, 0, 0, 0):
        raise RheInvalido(f"{donde}: {nombre} {celda!r} trae hora")
    return celda.date() if isinstance(celda, datetime) else celda


def _valor(celda: object, donde: str, clave: str, maximo: float) -> Optional[float]:
    if celda in (None, ""):
        return None
    if isinstance(celda, bool) or not isinstance(celda, (int, float)) or not math.isfinite(celda):
        raise RheInvalido(f"{donde}: {clave} {celda!r} no es un número")
    if not 0 < celda < maximo:
        raise RheInvalido(f"{donde}: {clave} {celda!r} no está entre 0 y {maximo}")
    return float(celda)


def leer(ruta: Path) -> list[dict]:
    """Las semanas de la hoja `Serie RHE`, de menor a mayor. Ver el contrato y las trampas en el docstring."""
    ruta = Path(ruta)
    try:
        if HOJA not in hojas.nombres(ruta):
            raise RheInvalido(f"{ruta.name}: no tiene la hoja `{HOJA}`")
        filas = hojas.leer(ruta, HOJA)
    except hojas.HojasInvalido as e:
        raise RheInvalido(str(e)) from None
    if len(filas) <= PRIMERA_FILA_DE_DATOS or any(len(f) < len(COLUMNAS) for f in filas[: PRIMERA_FILA_DE_DATOS + 1]):
        raise RheInvalido(f"{ruta.name}: la hoja `{HOJA}` no tiene la forma esperada")
    real_titulo = _texto(filas[FILA_TITULO][1])
    if real_titulo != TITULO:
        raise RheInvalido(f"{ruta.name}: la fila 2 dice {real_titulo!r} y se esperaba {TITULO!r}")
    for pos, esperado in GRUPOS.items():
        real = _texto(filas[FILA_GRUPOS][pos])
        if real != esperado:
            raise RheInvalido(f"{ruta.name}: la fila 6, columna {pos + 1}, dice {real!r} y se esperaba {esperado!r}")
    for pos, esperado in enumerate(CABECERAS):
        real = _texto(filas[FILA_CABECERA][pos])
        if real != esperado:
            raise RheInvalido(
                f"{ruta.name}: la columna {pos + 1} dice {real!r} y se esperaba {esperado!r} "
                f"({COLUMNAS[pos]}): la planilla cambió de forma"
            )

    semanas: dict[date, dict] = {}
    anterior: Optional[tuple[date, date]] = None
    for n, f in enumerate(filas[PRIMERA_FILA_DE_DATOS:], PRIMERA_FILA_DE_DATOS + 1):
        celdas = [f[i] if i < len(f) else None for i in range(len(COLUMNAS))]
        if all(_texto(c) is None for c in celdas):
            continue  # una fila vacía no es un dato
        donde = f"{ruta.name}: fila {n}"
        if _texto(celdas[0]) is None and _texto(celdas[1]) is None:
            raise RheInvalido(f"{donde}: tiene datos y no tiene fecha de inicio ni fin")
        inicio = _fecha(celdas[0], donde, "semana_inicio")
        fin = _fecha(celdas[1], donde, "semana_fin")
        if inicio.weekday() != 6 or fin.weekday() != 5 or (fin - inicio) != timedelta(days=6):
            raise RheInvalido(f"{donde}: la semana {inicio} a {fin} no va de domingo a sábado")
        if inicio in semanas:
            raise RheInvalido(f"{donde}: la semana {inicio} aparece dos veces")
        if anterior is not None:
            esperado_inicio = anterior[1] + timedelta(days=1)
            if inicio != esperado_inicio:
                raise RheInvalido(f"{donde}: falta la semana que empieza en {esperado_inicio} antes de {inicio}")
        fila: dict = {"semana_inicio": inicio.isoformat(), "semana_fin": fin.isoformat()}
        for pos, (clave, _, maximo) in _VALORES.items():
            fila[clave] = _valor(celdas[pos], donde, clave, maximo)
        semanas[inicio] = fila
        anterior = (inicio, fin)
    if len(semanas) < 52:
        raise RheInvalido(f"{ruta.name}: trae {len(semanas)} semanas, no es la serie semanal del RHE")
    return [semanas[k] for k in sorted(semanas)]


def _enlaces(html: str, pagina: str) -> list[tuple[date, str]]:
    """Los `.xlsx` del RHE enlazados, con la fecha DD-MM-AAAA de su nombre. Rechaza fechas imposibles."""
    candidatos: list[tuple[date, str]] = []
    for url in sorted(set(_ENLACE.findall(html))):
        if url.startswith("/"):
            url = "https://www.inac.uy" + url
        elif not url.startswith(("http://", "https://")):
            url = "https://www.inac.uy/" + url
        nombre = _NOMBRE.search(url)
        if nombre is None:  # el patrón del href ya lo exige; se deja por si cambia el recorte
            continue
        dia, mes, anio = int(nombre[1]), int(nombre[2]), int(nombre[3])
        try:
            fecha = date(anio, mes, dia)
        except ValueError:
            raise RheInvalido(
                f"{pagina}: el nombre {url.rsplit('/', 1)[-1]} no es una fecha: {nombre[1]}-{nombre[2]}-{nombre[3]}"
            ) from None
        candidatos.append((fecha, url))
    return candidatos


def url_vigente() -> str:
    """La URL del `.xlsx` fechado más reciente del RHE, sacada de la página de precios. **Sale a la red.**"""
    try:
        html = red.pedir(PAGINA).decode("utf-8", "replace")
    except OSError:
        return URL_RESPALDO
    candidatos = _enlaces(html, PAGINA)
    if not candidatos:
        raise RheInvalido(f"{PAGINA}: 0 enlaces a un XLSX del RHE (serie-rhe-DD-MM-AAAA.xlsx)")
    ultima = max(fecha for fecha, _ in candidatos)
    elegidos = sorted({url for fecha, url in candidatos if fecha == ultima})
    if len(elegidos) != 1:
        raise RheInvalido(f"{PAGINA}: dos enlaces con la fecha {ultima.isoformat()}: {elegidos}")
    return elegidos[0]


def descargar(destino: Path, url: Optional[str] = None) -> Path:
    """Baja la planilla del RHE a `destino`. **Sale a la red.**"""
    return red.bajar(url or url_vigente(), destino)


def sello(ruta: Path, *, url: Optional[str] = None, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas.

    Los términos de INAC restringen la distribución sin permiso: `licencia` queda en `None` y
    `licencia_url` apunta a esos términos. El lector es de uso local.
    """
    return procedencia.sello(
        "INAC, Relación Hacienda/Exportación (RHE) semanal",
        ruta=Path(ruta),
        url=url,
        filas=filas,
        proveedor="INAC",
        licencia=None,
        licencia_url=TERMINOS_URL,
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.inac_rhe", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la planilla semanal del RHE (sale a la red)")
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="las semanas del RHE entre dos fechas de inicio de un archivo")
    v.add_argument("archivo", type=Path)
    v.add_argument("desde")
    v.add_argument("hasta")
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.destino))
        return 0
    try:
        semanas = leer(args.archivo)
    except (RheInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    print(f"# {len(semanas)} semanas, {semanas[0]['semana_inicio']} a {semanas[-1]['semana_fin']}")
    for s in semanas:
        if args.desde <= s["semana_inicio"] <= args.hasta:
            novillo = "None" if s["rhe_novillo"] is None else f"{s['rhe_novillo']:.3f}"
            vaca = "None" if s["rhe_vaca"] is None else f"{s['rhe_vaca']:.3f}"
            print(f"{s['semana_inicio']} a {s['semana_fin']} RHE novillo {novillo} vaca {vaca}")
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "inac_rhe",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-24",
    "trampa": (
        "La URL fechada serie-rhe-DD-MM-AAAA.xlsx cambia cada semana (la fecha del nombre es el fin de semana, "
        "no el inicio); dos filas de cabecera con celdas combinadas; el RHE es promedio móvil de 3 semanas, no "
        "el ACG spot ni el inac_hacienda mensual."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """Las semanas del RHE: 1.145 seguidas desde el 02/01/2005, sin huecos; la URL se resuelve en la página."""
    ruta = descargar(d / "inac_rhe.xlsx")
    return {"ruta": ruta, **registro.forma(leer(ruta))}
