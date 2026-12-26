"""Balance de ejecución de la Intendencia de Montevideo, formato del ejercicio 2025.

Medido el 2026-12-18: ZIP de 399.012 bytes, SHA-256
2b4690619073bae5295f77ddcdeb628c1031a9b555886c1b89605e9a699ff575. Dos CSV
(UTF-8, coma): 242 ingresos y 20.949 egresos. El diccionario «desde 2022»
no coincide con todos los nombres de 2025; se conservan las columnas publicadas.
Los importes son decimales con signo, nunca se interpretan como pagos.
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
import zipfile
import zlib
from decimal import Decimal
from pathlib import Path
from typing import Optional, Sequence

from uydatos import catalogo, errores, procedencia, red, registro
from uydatos.errores import DatosInvalidos

FUENTE = "Intendencia de Montevideo — Balance de ejecución presupuestal"
FICHA = "https://ckan.montevideo.gub.uy/dataset/balance-de-ejecucion-presupuestal"
URL_ZIP = (
    "https://ckan-data.montevideo.gub.uy/dataset/bc456d93-857e-4d27-b170-8c1a6580c8e8/"
    "resource/60548bde-8956-4525-9368-6ce67d33ac3e/download/balancepresupuesto2025.zip"
)
REGISTRO: registro.Fuente = {
    "lector": "presupuesto_montevideo",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-18",
    "trampa": "Autorizado y recaudado no son equivalentes; incorporado no acredita pago; hay importes negativos.",
}
_ARCHIVOS = {"ingresos": "ingresos_2025.csv", "egresos": "egresos_2025v2.csv"}
_IMPORTES = {
    "ingresos": ("monto_autorizado", "monto_recaudado"),
    "egresos": ("monto_autorizado", "monto_incorporado"),
}
_DECIMAL = re.compile(r"-?[0-9]+(?:\.[0-9]+)?")


class PresupuestoMontevideoInvalido(DatosInvalidos):
    """El balance no cumple el contrato del archivo 2025."""


def _tabla(archivo: zipfile.ZipFile, tipo: str) -> list[dict]:
    nombre = _ARCHIVOS[tipo]
    if archivo.namelist().count(nombre) != 1:
        raise PresupuestoMontevideoInvalido(f"{nombre}: se esperaba exactamente un miembro en el ZIP")
    salida = []
    obligatorias = {"ejercicio", "balance", *_IMPORTES[tipo]}
    obligatorias.add("cuenta" if tipo == "ingresos" else "pos_presupuestaria")
    with archivo.open(nombre) as miembro, io.TextIOWrapper(miembro, encoding="utf-8-sig", newline="") as texto:
        lector = csv.DictReader(texto, strict=True)
        campos = lector.fieldnames or []
        if "" in campos or len(campos) != len(set(campos)):
            raise PresupuestoMontevideoInvalido(f"{nombre}: encabezado inválido: hay columnas vacías o repetidas")
        if faltan := obligatorias - set(campos):
            raise PresupuestoMontevideoInvalido(f"{nombre}: encabezado inválido: faltan {sorted(faltan)}")
        for fila in lector:
            lugar = f"{nombre}:{lector.line_num}"
            if None in fila or None in fila.values():
                raise PresupuestoMontevideoInvalido(f"{lugar}: ancho de fila distinto del encabezado")
            if fila["ejercicio"] != "2025":
                raise PresupuestoMontevideoInvalido(f"{lugar}: ejercicio distinto de 2025: {fila['ejercicio']!r}")
            normalizada = dict(fila)
            for campo in _IMPORTES[tipo]:
                valor = fila[campo]
                if not _DECIMAL.fullmatch(valor):
                    raise PresupuestoMontevideoInvalido(f"{lugar}: {campo} no es un decimal publicado: {valor!r}")
                normalizada[campo] = Decimal(valor)
            salida.append(normalizada)
    if not salida:
        raise PresupuestoMontevideoInvalido(f"{nombre}: tabla sin filas")
    return salida


ACCIONES = "https://ckan.montevideo.gub.uy/api/3/action/"
DATASET = "balance-de-ejecucion-presupuestal"


def origen() -> dict:
    """Quién publica el dataset y bajo qué licencia, para `sello(..., origen=origen())`. **Sale a la red.**

    Medido el 2026-12-21: el CKAN de la Intendencia declara `dag-uy`, sin URL de la licencia.
    """
    return catalogo.origen(DATASET, base=ACCIONES)


def sello(ruta: Path, *, filas: Optional[int] = None, origen: Optional[dict] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello(FUENTE, ruta=Path(ruta), url=FICHA, filas=filas, **(origen or {}))


def leer(ruta: Path) -> dict:
    """Lee sin red. Conserva las columnas originales y separa ingresos de egresos."""
    ruta = Path(ruta)
    try:
        with zipfile.ZipFile(ruta) as archivo:
            ingresos = _tabla(archivo, "ingresos")
            egresos = _tabla(archivo, "egresos")
    except (zipfile.BadZipFile, UnicodeError, csv.Error, zlib.error) as exc:
        raise PresupuestoMontevideoInvalido(f"{ruta.name}: ZIP o CSV inválido: {exc}") from exc
    return {
        "ejercicio": 2025,
        "moneda": "UYU",
        "ingresos": ingresos,
        "egresos": egresos,
        "procedencia": sello(ruta, filas=len(ingresos) + len(egresos)),
    }


_CUENTAS_NACIONALES = frozenset({"11200008", "11200009", "11200017"})  # Rendición 2025, estado 3.4.1, B.
_SHA256_CONCILIADO = "2b4690619073bae5295f77ddcdeb628c1031a9b555886c1b89605e9a699ff575"


def ingresos_gobierno_nacional(ruta: Path) -> dict:
    """Calcula el subtotal del ZIP provisto; solo marca como conciliada la copia cotejada (Rendición, p. 586)."""
    balance = leer(ruta)
    rubro = "ING_GOB"
    origen = "Provenientes del Gobierno Nacional"
    por_cuenta = {}
    for fila in balance["ingresos"]:
        cuenta = fila["cuenta"]
        en_rubro = fila.get("capitulo_agrup") == rubro
        en_origen = fila.get("financiamiento") == origen
        if not (cuenta in _CUENTAS_NACIONALES or en_rubro or en_origen):
            continue
        if cuenta not in _CUENTAS_NACIONALES or not (en_rubro and en_origen) or cuenta in por_cuenta:
            raise PresupuestoMontevideoInvalido(f"{rubro}: cuenta inesperada, duplicada o mal clasificada: {cuenta!r}")
        por_cuenta[cuenta] = fila
    if faltan := _CUENTAS_NACIONALES - por_cuenta.keys():
        raise PresupuestoMontevideoInvalido(
            f"{rubro}: faltan cuentas {sorted(faltan)}; no se devuelve un subtotal parcial"
        )
    return {
        "ejercicio": balance["ejercicio"],
        "moneda": balance["moneda"],
        "rubro": rubro,
        "cuentas": sorted(por_cuenta),
        "conciliado_con_rendicion": balance["procedencia"]["sha256"] == _SHA256_CONCILIADO,
        **{campo: sum((fila[campo] for fila in por_cuenta.values()), Decimal(0)) for campo in _IMPORTES["ingresos"]},
        "procedencia": procedencia.transformado(
            balance["procedencia"],
            "suma de los ingresos de las cuentas "
            + ", ".join(sorted(_CUENTAS_NACIONALES)[:-1])
            + f" y {sorted(_CUENTAS_NACIONALES)[-1]} ({rubro}, {origen})",
        ),
    }


def verificar_fuente(d: Path) -> dict:
    ruta = red.bajar(URL_ZIP, d / "balancepresupuesto2025.zip")
    balance = leer(ruta)
    columnas = [f"{tipo}.{campo}" for tipo in _ARCHIVOS for campo in balance[tipo][0]]
    return {"ruta": ruta, "filas": balance["procedencia"]["filas"], "columnas": columnas}


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.presupuesto_montevideo", description=f"{FUENTE} 2025")
    sub = ap.add_subparsers(dest="orden", required=True)
    resumen = sub.add_parser("resumen", help="muestra las filas y la procedencia, sin sumar importes")
    resumen.add_argument("archivo", type=Path)
    args = ap.parse_args(argv)
    balance = leer(args.archivo)
    print(
        f"{balance['ejercicio']} · {balance['moneda']} · filas de ingresos: {len(balance['ingresos'])}"
        f" · filas de egresos: {len(balance['egresos'])}"
    )
    print(procedencia.como_linea(balance["procedencia"]))
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))
