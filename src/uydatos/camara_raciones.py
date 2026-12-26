"""Raciones de la Cámara Mercantil de Productos del País: USD/kg a retirar de planta.

La página <https://camaramercantil.com.uy/alimentos-balanceados/> enlaza un `.xlsx` por año.
El nombre vigente (medido 18/12/2026) es `AAAA.MM.DD.xlsx`; el de 2025 trae un guion colgando
(`2025.12.12-.xlsx`). No es el patrón de granos (`AAAA.MM.DD_MIERCOLES.xlsx`).

**Sale a la red:** `descargar()` y `url_vigente()`.

Contrato de `leer()` (una fila por producto y fecha, ordenadas por fecha y por el orden de la planilla):

    producto            str
    fecha               str ISO (`AAAA-MM-DD`)
    estado              `precio` | `cero` | `vacio`
    precio_usd_kg       float o `None`
    condicion           str (`criadero, a retirar de plantas` si la hoja lo dice)

Trampas (medidas el 2026-12-24; el GET directo del XLSX devolvió WAF HTML «One moment, please…»
de ~12 KB, `text/html`; el scraper sí abrió la hoja `ESPAÑOL`):

1. La celda es texto `USD 0.492`, no un número. A veces `USD 0,323` (coma decimal). A veces un float.
2. `USD 0.000` es un **cero publicado**, no un vacío: `estado=cero`, `precio_usd_kg=None`. No interpolar.
3. Hay celdas vacías (p. ej. iniciador lechones): `estado=vacio`.
4. `2026-09-25` aparece **dos columnas seguidas**. Se queda la de más a la derecha; no se duplica la fecha.
5. El calendario tiene huecos: no es un viernes sí y otro también.
6. La hoja `ENGLISH` duplica con traducciones flojas («Grill Terminator»). Solo se lee `ESPAÑOL`.
7. Un HTTP 200 no es el XLSX: el WAF sirve HTML. `descargar()` rechaza lo que no empieza con `PK`.
8. La Cámara no declara licencia: `licencia` queda en `None`.

El control semanal no baja esta fuente (`SIN_VERIFICAR`) hasta que un runner obtenga el ZIP real.

Uso::

    python -m uydatos.camara_raciones bajar datos/raciones.xlsx
    python -m uydatos.camara_raciones ver datos/raciones.xlsx 2026-12-18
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

PAGINA = "https://camaramercantil.com.uy/alimentos-balanceados/"
HOJA = "ESPAÑOL"
URL_RESPALDO = "https://camaramercantil.com.uy/wp-content/uploads/2026/12/2026.12.18.xlsx"
COLUMNAS = ("producto", "fecha", "estado", "precio_usd_kg", "condicion")
_DIA = re.compile(r"(?P<anio>\d{4})\.(?P<mes>\d{2})\.(?P<dia>\d{2})-?\.xlsx", re.I)
_ENLACE = re.compile(
    r'href="(?P<url>(?:https?://[^"]+)?/wp-content/uploads/\d{4}/\d{2}/\d{4}\.\d{2}\.\d{2}-?\.xlsx)"',
    re.I,
)
_USD = re.compile(r"(?i)^(?:USD\s*)?(?P<signo>-?)(\d+)[.,](\d+)$")


class CamaraInvalido(DatosInvalidos):
    """La planilla o la página no tienen la forma que el lector exige."""


SIN_VERIFICAR = (
    "el GET del XLSX desde este entorno devolvió WAF HTML («One moment, please…», ~12 KB, "
    "text/html) el 2026-12-24; el scraper sí leyó la hoja ESPAÑOL. Sin sha256 del archivo real "
    "no entra a docs/fuentes.json."
)


def _texto(celda: object) -> str:
    if celda is None:
        return ""
    return " ".join(str(celda).replace("\xa0", " ").split())


def _fecha(celda: object, donde: str) -> date:
    if isinstance(celda, datetime):
        return celda.date()
    if isinstance(celda, date) and not isinstance(celda, bool):
        return celda
    texto = _texto(celda)
    try:
        return date.fromisoformat(texto[:10])
    except ValueError:
        raise CamaraInvalido(f"{donde}: {celda!r} no es una fecha") from None


def _valor(celda: object, donde: str) -> tuple[str, Optional[float]]:
    """`(estado, precio)` de una celda de ración."""
    if celda is None or (isinstance(celda, str) and not celda.strip()):
        return ("vacio", None)
    if isinstance(celda, bool):
        raise CamaraInvalido(f"{donde}: {celda!r} es booleano, no un precio")
    if isinstance(celda, (int, float)):
        numero = float(celda)
        if not math.isfinite(numero):
            raise CamaraInvalido(f"{donde}: {celda!r} no es un número finito")
        if numero < 0:
            raise CamaraInvalido(f"{donde}: {celda!r} es negativo")
        if numero == 0:
            return ("cero", None)
        return ("precio", numero)
    if isinstance(celda, str):
        texto = " ".join(celda.split())
        m = _USD.fullmatch(texto)
        if m is None:
            raise CamaraInvalido(f"{donde}: el texto «{texto}» no es un precio en USD/kg")
        numero = float(f"{m[2]}.{m[3]}")
        if m["signo"] == "-":
            raise CamaraInvalido(f"{donde}: {texto} es negativo")
        if numero == 0:
            return ("cero", None)
        return ("precio", numero)
    raise CamaraInvalido(f"{donde}: la celda {celda!r} no es un precio")


def _condicion(filas: list[list[object]]) -> str:
    for fila in filas[:8]:
        texto = _texto(fila[0] if fila else None).lower()
        if "retirar de plantas" in texto:
            return "criadero, a retirar de plantas"
    return ""


def _fila_fechas(filas: list[list[object]], archivo: str) -> int:
    for i, fila in enumerate(filas):
        fechas = 0
        for celda in fila[1:]:
            if isinstance(celda, (datetime, date)) and not isinstance(celda, bool):
                fechas += 1
            else:
                texto = _texto(celda)
                if len(texto) >= 10:
                    try:
                        date.fromisoformat(texto[:10])
                        fechas += 1
                    except ValueError:
                        pass
        if fechas >= 3:
            return i
    raise CamaraInvalido(f"{archivo}: no hay una fila de fechas")


def leer(ruta: Path) -> list[dict]:
    """Los precios de ración: una fila por (producto, fecha). Ver trampas en el docstring del módulo."""
    ruta = Path(ruta)
    try:
        if HOJA not in hojas.nombres(ruta):
            raise CamaraInvalido(f"{ruta.name}: no tiene la hoja `{HOJA}`: {hojas.nombres(ruta)}")
        filas = hojas.leer(ruta, HOJA)
    except hojas.HojasInvalido as e:
        raise CamaraInvalido(str(e)) from None
    if len(filas) < 6:
        raise CamaraInvalido(f"{ruta.name}: trae {len(filas)} filas, no es la planilla de raciones")

    indice_fechas = _fila_fechas(filas, ruta.name)
    rotulos = filas[indice_fechas]
    columnas: list[int] = []
    fechas: list[date] = []
    for columna in range(1, len(rotulos)):
        celda = rotulos[columna]
        if celda is None or _texto(celda) == "":
            continue
        fechas.append(_fecha(celda, f"{ruta.name}: columna {columna + 1}"))
        columnas.append(columna)
    if len(fechas) < 3:
        raise CamaraInvalido(f"{ruta.name}: {len(fechas)} fechas, se esperaban al menos 3")
    for i in range(1, len(fechas)):
        if fechas[i] < fechas[i - 1]:
            raise CamaraInvalido(
                f"{ruta.name}: las fechas retroceden de {fechas[i - 1].isoformat()} a {fechas[i].isoformat()}"
            )

    # Fecha duplicada consecutiva: gana la columna de más a la derecha. Si se repite más tarde, se rechaza.
    elegidas: dict[date, int] = {}
    i = 0
    while i < len(fechas):
        j = i
        while j + 1 < len(fechas) and fechas[j + 1] == fechas[i]:
            if columnas[j + 1] != columnas[j] + 1:
                raise CamaraInvalido(
                    f"{ruta.name}: la fecha {fechas[i].isoformat()} se repite fuera de columnas seguidas"
                )
            j += 1
        if fechas[i] in elegidas:
            raise CamaraInvalido(f"{ruta.name}: la fecha {fechas[i].isoformat()} se repite fuera de columnas seguidas")
        elegidas[fechas[i]] = columnas[j]
        i = j + 1

    condicion = _condicion(filas)
    productos: list[tuple[str, list[tuple[str, Optional[float]]]]] = []
    for numero, fila in enumerate(filas[indice_fechas + 1 :], start=indice_fechas + 2):
        nombre = _texto(fila[0] if fila else None)
        if not nombre or nombre.lower().startswith("precios promedio") or nombre.lower() == "viernes":
            continue
        valores: list[tuple[str, Optional[float]]] = []
        for fecha in sorted(elegidas):
            col = elegidas[fecha]
            celda = fila[col] if col < len(fila) else None
            valores.append(_valor(celda, f"{ruta.name}: {nombre} {fecha.isoformat()}"))
        productos.append((nombre, valores))
    if len(productos) < 10:
        raise CamaraInvalido(f"{ruta.name}: trae {len(productos)} productos, no es la planilla de raciones")

    fechas_unicas = sorted(elegidas)
    salida: list[dict] = []
    for indice, fecha in enumerate(fechas_unicas):
        iso = fecha.isoformat()
        for nombre, valores in productos:
            estado, precio = valores[indice]
            salida.append(
                {
                    "producto": nombre,
                    "fecha": iso,
                    "estado": estado,
                    "precio_usd_kg": precio,
                    "condicion": condicion,
                }
            )
    return salida


def _enlaces(html: str, pagina: str) -> list[tuple[date, str]]:
    candidatos: list[tuple[date, str]] = []
    for url in sorted(set(_ENLACE.findall(html))):
        if url.startswith("/"):
            url = "https://camaramercantil.com.uy" + url
        nombre = _DIA.search(url)
        if nombre is None:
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


def url_vigente() -> str:
    """La URL del `.xlsx` fechado más reciente. **Sale a la red.**"""
    try:
        html = red.pedir(PAGINA).decode("utf-8", "replace")
    except OSError:
        return URL_RESPALDO
    candidatos = _enlaces(html, PAGINA)
    if not candidatos:
        return URL_RESPALDO
    ultima = max(fecha for fecha, _ in candidatos)
    elegidos = sorted({url for fecha, url in candidatos if fecha == ultima})
    if len(elegidos) != 1:
        raise CamaraInvalido(f"{PAGINA}: dos enlaces con la fecha {ultima.isoformat()}: {elegidos}")
    return elegidos[0]


def descargar(destino: Path, url: Optional[str] = None) -> Path:
    """Baja la planilla a `destino`. Rechaza el HTML del WAF. **Sale a la red.**"""
    destino = Path(destino)
    origen = url or url_vigente()
    red.bajar(origen, destino)
    cabeza = destino.read_bytes()[:64]
    if not cabeza.startswith(b"PK"):
        muestra = cabeza[:40].decode("utf-8", "replace").replace("\n", " ")
        raise CamaraInvalido(
            f"{origen}: no es un XLSX (firma {cabeza[:4]!r}; empieza {muestra!r}). "
            "Un HTTP 200 del WAF («One moment, please…») no es la planilla."
        )
    return destino


def sello(ruta: Path, *, url: Optional[str] = None, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia. La Cámara no declara licencia: `licencia` queda en `None`."""
    return procedencia.sello(
        "Cámara Mercantil de Productos del País, alimentos balanceados",
        ruta=Path(ruta),
        url=url,
        filas=filas,
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.camara_raciones", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la planilla de raciones (sale a la red)")
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="los precios de una fecha")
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
    cotizados = [f for f in dia if f["estado"] == "precio"]
    print(f"# {len(fechas)} fechas, {fechas[0]} a {fechas[-1]}")
    print(f"# {args.fecha}: {len(cotizados)} cotizados de {len(dia)} productos")
    for f in cotizados:
        print(f"{f['producto']} | {f['precio_usd_kg']:.3f} US$/kg")
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "camara_raciones",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-24",
    "trampa": (
        "La URL es AAAA.MM.DD.xlsx (2025 trae un guion colgando); las celdas son texto «USD 0.492» "
        "o coma decimal; USD 0.000 es cero publicado; 2026-09-25 está duplicada; la hoja ENGLISH "
        "no se lee; el GET puede devolver WAF HTML en vez del XLSX."
    ),
}
