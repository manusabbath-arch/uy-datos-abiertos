"""IPCA de Brasil (IBGE), número-índice, desde la API SIDRA (tabla 1737, variable 2266).

Base diciembre 1993 = 100. Sin clave.

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **La tabla 1737 trae varias variables** (variación mensual 63, acumulada en 12 meses 2265,
   número-índice 2266...). Una variación leída como índice no da error. Se exige 2266 y la
   unidad `Número-índice`.
2. **El dato faltante es `...` o `-`**: un nulo, no un cero.
3. **La primera fila es el diccionario de columnas**, no un dato.
4. Un **índice no es una inflación**: el lector devuelve el índice.

Uso:
    python -m uydatos.ibge bajar ipca.json
    python -m uydatos.ibge leer ipca.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Optional, Sequence

from uydatos import errores, red, registro
from uydatos.cobertura import Cobertura, calcular
from uydatos.errores import DatosInvalidos

URL = "https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/2266/p/all"
VARIABLE = "2266"
UNIDAD = "Número-índice"
SIN_DATO = ("...", "-", "..", "X", "")


_PERIODO = re.compile(r"[0-9]{4}(0[1-9]|1[0-2])")
_NUMERO = re.compile(r"[0-9]+(\.[0-9]+)?")  # no `float()` a secas: acepta «NaN» e «inf»


class IpcaInvalido(DatosInvalidos):
    """La respuesta de SIDRA no cumple el contrato de la fuente."""


def leer(ruta: Path) -> list[dict]:
    """[{periodo: 'AAAA-MM', valor: float}] del número-índice. Rechaza en vez de arreglar."""
    ruta = Path(ruta)
    try:
        filas = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise IpcaInvalido(f"{ruta}: ilegible ({e})") from None
    if not isinstance(filas, list) or len(filas) < 2:
        raise IpcaInvalido(f"{ruta}: sin filas de datos (la primera es el diccionario de columnas)")
    serie = []
    for f in filas[1:]:
        if not isinstance(f, dict):
            raise IpcaInvalido(f"{ruta}: una fila es {type(f).__name__}, no un objeto")
        if f.get("D2C") != VARIABLE or f.get("MN") != UNIDAD:
            raise IpcaInvalido(
                f"{ruta}: fila de la variable {f.get('D2C')} ({f.get('MN')}); se exige {VARIABLE} ({UNIDAD})"
            )
        p = f.get("D3C")
        if not isinstance(p, str) or not _PERIODO.fullmatch(p):
            raise IpcaInvalido(f"{ruta}: período {p!r}; se esperaba AAAAMM")
        crudo = f.get("V")
        if crudo is None or (isinstance(crudo, str) and crudo.strip() in SIN_DATO):
            continue
        if not isinstance(crudo, str) or not _NUMERO.fullmatch(crudo.strip()):
            raise IpcaInvalido(f"{ruta}: {p}: el valor {crudo!r} no es un número")
        serie.append({"periodo": f"{p[:4]}-{p[4:6]}", "valor": float(crudo)})
    if not serie:
        raise IpcaInvalido(f"{ruta}: ninguna fila con valor")
    return serie


def _pedido():
    """El pedido armado. Los tests miran su `User-Agent`; `descargar()` sale por `red.bajar()`."""
    return red.pedido(URL)


def descargar(destino: Path) -> Path:
    """Baja la serie completa a `destino`. **Única función que sale a la red.**"""
    return red.bajar(URL, destino)


REGISTRO: registro.Fuente = {
    "lector": "ibge",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-10-17",
    "trampa": "La tabla trae varias variables; una variación leída como índice no da error.",
}


def verificar_fuente(d: Path) -> dict:
    """El adaptador del informe semanal (`uydatos.verificar`): baja la serie y devuelve su forma."""
    ruta = descargar(d / "ipca.csv")
    return {"ruta": ruta, **registro.forma(leer(ruta))}


def cobertura_temporal(filas: list[dict]) -> Cobertura:
    """Hasta qué mes llega la serie de `leer()`."""
    return calcular("IBGE, IPCA número-índice", "mensual", ((f["periodo"], f["valor"]) for f in filas))


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.ibge", description=__doc__.splitlines()[0])
    ap.add_argument("orden", choices=["bajar", "leer"])
    ap.add_argument("archivo", type=Path)
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(f"bajado {descargar(args.archivo)}")
        return 0
    serie = leer(args.archivo)
    print(f"IPCA número-índice: {len(serie)} meses, {serie[0]['periodo']} a {serie[-1]['periodo']}")
    for s in serie[-3:]:
        print(f"  {s['periodo']}: {s['valor']}")
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))
