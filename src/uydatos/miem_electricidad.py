"""Generación de electricidad por fuente del Balance Energético Nacional (MIEM, Dirección Nacional de Energía).

## 1. La fuente

Dataset `miem-generacion-de-electricidad-por-fuente` del catálogo nacional de datos abiertos
(`https://catalogodatos.gub.uy/dataset/miem-generacion-de-electricidad-por-fuente`), publicado por la Dirección
Nacional de Energía del Ministerio de Industria, Energía y Minería. Serie histórica anual del Balance Energético
Nacional (BEN): generación por fuente en GWh, incluyendo la volcada al SIN y la autoproducción. Frecuencia anual.
Recursos: XLSX, CSV, XML y un JSON de metadatos con la unidad y el significado de cada columna.

## 2. La medición (2026-12-20, hora de Montevideo)

CSV de 2.581 bytes (el catálogo declara el mismo tamaño), sha256
`a56aebaef96b15cb76641a717130ec1f514d0fac9d172217ec9ee53506950130`, 62 líneas (1 encabezado y **61 filas**),
CRLF, delimitador `;`, separador decimal `.`. 1965 a 2025, año a año, sin repetidos. El recurso se modificó el
2026-07-31; el paquete, el 2026-11-16.

| columna | campos | unidad | vacíos | arranca |
|---|---|---|---|---|
| `AÑO` | `anio` | año | 0 | 1965 |
| `EE_F` | `fosil_gwh` | GWh | 0 | 1965 |
| `EE_B` | `biomasa_gwh` | GWh | 35 | 2000 |
| `EE_H` | `hidraulica_gwh` | GWh | 0 | 1965 |
| `EE_Eo` | `eolica_gwh` | GWh | 43 | 2008 |
| `EE_S` | `solar_gwh` | GWh | 49 | 2014 |
| `TOTAL` | `total_gwh` | GWh | 0 | 1965 |

La suma de las fuentes con dato coincide con `TOTAL` en las 61 filas. Extremos medidos: fósil 6,604 a 3.748,241;
hidráulica 610,465 a 9.649,13; total 1.715,116 a 17.204,27.

## 3. Las trampas

- **El archivo está en `latin-1`, no UTF-8.** La `Ñ` de `AÑO` es el byte `D1` (binario `41 D1 4F`), que no es UTF-8
  válido: decodificar como UTF-8 falla o, si se reemplaza, rompe el nombre de la columna. Se decodifica `latin-1`.
- **Un vacío es `None`, nunca cero.** Biomasa falta en 35 años (antes de 2000), eólica en 43 (antes de 2008) y solar
  en 49 (antes de 2014). El metadato lo dice: «una celda vacía significa que no hay dato para ese año». Leerlas
  como 0 metería esas fuentes en el sistema décadas antes de que existieran.
- **Los tres recursos de datos se llaman igual.** XLSX, CSV y XML comparten el nombre «Generación de electricidad
  por fuente»: el recurso se elige por nombre **y formato CSV**, no solo por nombre.
- **Separador `;`, coma decimal no, CRLF.** Un CSV con coma o con coma decimal se rechaza en vez de adivinar.
- Un año repetido, una fila con otro ancho, un número ilegible o negativo y un año imposible se rechazan; una línea
  sin año se saltea y se cuenta en `sin_anio`.

## 4. El contrato

Columnas exactas `AÑO;EE_F;EE_B;EE_H;EE_Eo;EE_S;TOTAL`. `anio` entero de 1900 a 2100, único; cada fuente y total
`float | None` (vacío = `None`) en `0..1.000.000` GWh. Cualquier otro caso levanta `MiemElectricidadInvalido`.

## 5. La salida

`leer(ruta, desde=None, hasta=None)` devuelve `filas` (ordenadas por `anio`, de la más vieja a la más nueva, con
`anio`, `fosil_gwh`, `biomasa_gwh`, `hidraulica_gwh`, `eolica_gwh`, `solar_gwh`, `total_gwh`), `unidades`, `vacios`,
`desde`, `hasta` y `sin_anio`. El filtro por rango de años es opcional e inclusivo. `resumen()` da extremos y
vacíos, y `sello()` cierra con la procedencia.

    python -m uydatos.miem_electricidad bajar datos/miem
    python -m uydatos.miem_electricidad resumen datos/miem/miem_electricidad.csv
    python -m uydatos.miem_electricidad resumen datos/miem/miem_electricidad.csv 2020 2025
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Optional, Sequence

from uydatos import catalogo, errores, procedencia, red, registro
from uydatos.errores import DatosInvalidos

DATASET = "miem-generacion-de-electricidad-por-fuente"
NOMBRE_RECURSO = "Generación de electricidad por fuente"
NOMBRE_ARCHIVO = "generacion-electricidad-por-fuente.csv"
CODIFICACION = "latin-1"
DELIMITADOR = ";"

COLUMNAS = ["AÑO", "EE_F", "EE_B", "EE_H", "EE_Eo", "EE_S", "TOTAL"]
CAMPOS = [
    "anio",
    "fosil_gwh",
    "biomasa_gwh",
    "hidraulica_gwh",
    "eolica_gwh",
    "solar_gwh",
    "total_gwh",
]
NUMERICOS = CAMPOS[1:]
UNIDADES = {campo: "GWh" for campo in NUMERICOS}
# rango físico muy amplio: el máximo medido es el total de 2024 (17.204,27 GWh)
RANGOS = {campo: (0.0, 1_000_000.0) for campo in NUMERICOS}
ANIO_MIN, ANIO_MAX = 1900, 2100

_ANIO = re.compile(r"^\d{4}$")
_NUMERO = re.compile(r"^\d+(?:\.\d+)?$")


class MiemElectricidadInvalido(DatosInvalidos):
    """El CSV del MIEM no tiene la forma medida o un dato no cumple el contrato."""


def _clave(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", "", t)).strip()


def recursos_vigentes() -> dict:
    """El recurso CSV del dataset, tal como lo declara el catálogo. **Sale a la red.**

    XLSX, CSV y XML comparten el nombre del recurso: se filtra además por el formato CSV.
    """
    hallados = [
        r
        for r in catalogo.recursos(DATASET)
        if _clave(r.get("nombre") or "") == _clave(NOMBRE_RECURSO) and (r.get("formato") or "").upper() == "CSV"
    ]
    if not hallados:
        raise MiemElectricidadInvalido(f"{DATASET}: no se encontró el recurso CSV {NOMBRE_RECURSO!r}")
    if len(hallados) > 1:
        raise MiemElectricidadInvalido(f"{DATASET}: más de un recurso CSV llamado {NOMBRE_RECURSO!r}")
    return hallados[0]


def descargar(destino: Path) -> Path:
    """Baja el CSV a `destino/miem_electricidad.csv`. **Sale a la red.** Sin URL fija: se la pregunta al catálogo."""
    destino = Path(destino)
    return red.bajar(recursos_vigentes()["url"], destino / "miem_electricidad.csv")


def _anio(texto: str, ruta: Path, n: int) -> int:
    if not _ANIO.match(texto):
        raise MiemElectricidadInvalido(f"{ruta.name} fila {n}: año ilegible {texto!r}; se esperaba AAAA")
    anio = int(texto)
    if not ANIO_MIN <= anio <= ANIO_MAX:
        raise MiemElectricidadInvalido(f"{ruta.name} fila {n}: año {anio} fuera de rango {ANIO_MIN}..{ANIO_MAX}")
    return anio


def _valor(crudo: str, campo: str, ruta: Path, n: int) -> Optional[float]:
    texto = crudo.strip()
    if not texto:
        return None
    if not _NUMERO.match(texto):
        raise MiemElectricidadInvalido(f"{ruta.name} fila {n}: {campo} no numérico: {crudo!r}")
    valor = float(texto)
    lo, hi = RANGOS[campo]
    if not lo <= valor <= hi:
        raise MiemElectricidadInvalido(f"{ruta.name} fila {n}: {campo}={valor:g} fuera de rango {lo:g}..{hi:g}")
    return valor


def _validar_limite(valor: Any, nombre: str) -> None:
    if valor is not None and (isinstance(valor, bool) or not isinstance(valor, int)):
        raise MiemElectricidadInvalido(f"{nombre} {valor!r}: tiene que ser un año entero")


@errores.lectura(MiemElectricidadInvalido)
def leer(
    ruta: Path,
    desde: Optional[int] = None,
    hasta: Optional[int] = None,
) -> dict:
    """Lee el CSV del BEN y devuelve las filas ordenadas por año (ver el docstring del módulo).

    Cada fila: `anio` (`int`) y las seis fuentes en GWh (`float`, o `None` si la celda viene vacía).
    `desde` y `hasta` acotan el rango de años, ambos incluidos.
    """
    ruta = Path(ruta)
    _validar_limite(desde, "desde")
    _validar_limite(hasta, "hasta")
    if desde is not None and hasta is not None and desde > hasta:
        raise MiemElectricidadInvalido(f"rango al revés: desde {desde} es posterior a hasta {hasta}")
    if not ruta.is_file():
        raise MiemElectricidadInvalido(f"{ruta}: el archivo no está en el disco")
    texto = ruta.read_bytes().decode(CODIFICACION)
    lector = csv.reader(io.StringIO(texto, newline=""), delimiter=DELIMITADOR)
    try:
        encabezado = [c.strip() for c in next(lector)]
    except StopIteration:
        raise MiemElectricidadInvalido(f"{ruta.name}: archivo vacío") from None
    if encabezado != COLUMNAS:
        raise MiemElectricidadInvalido(
            f"{ruta.name}: columnas inesperadas {encabezado}, se esperaban {COLUMNAS} (el archivo medido es latin-1)"
        )
    filas: list[dict] = []
    vistos: set[int] = set()
    sin_anio = 0
    for n, c in enumerate(lector, start=2):
        if not c or not c[0].strip():
            sin_anio += 1
            continue
        if len(c) != len(COLUMNAS):
            raise MiemElectricidadInvalido(f"{ruta.name} fila {n}: {len(c)} columnas, se esperaban {len(COLUMNAS)}")
        anio = _anio(c[0].strip(), ruta, n)
        if anio in vistos:
            raise MiemElectricidadInvalido(f"{ruta.name} fila {n}: año duplicado {anio}")
        vistos.add(anio)
        fila: dict[str, Any] = {"anio": anio}
        for campo, crudo in zip(NUMERICOS, c[1:]):
            fila[campo] = _valor(crudo, campo, ruta, n)
        filas.append(fila)
    if not filas:
        raise MiemElectricidadInvalido(f"{ruta.name}: archivo sin filas de datos")
    filas.sort(key=lambda x: x["anio"])
    if desde is not None or hasta is not None:
        filas = [f for f in filas if (desde is None or f["anio"] >= desde) and (hasta is None or f["anio"] <= hasta)]
        if not filas:
            raise MiemElectricidadInvalido(f"{ruta.name}: sin filas para el rango {desde}..{hasta}")
    return {
        "filas": filas,
        "unidades": dict(UNIDADES),
        "vacios": {campo: sum(1 for f in filas if f[campo] is None) for campo in NUMERICOS},
        "desde": filas[0]["anio"],
        "hasta": filas[-1]["anio"],
        "sin_anio": sin_anio,
    }


def resumen(leido: dict) -> dict:
    """Filas, rango de años, vacíos y extremos por fuente de lo leído."""
    filas = leido["filas"] if isinstance(leido, dict) else list(leido)
    if not filas:
        raise MiemElectricidadInvalido("resumen() necesita al menos una fila: la serie vino vacía")
    extremos = {}
    for campo in NUMERICOS:
        con_valor = [f[campo] for f in filas if f[campo] is not None]
        extremos[campo] = {
            "min": min(con_valor) if con_valor else None,
            "max": max(con_valor) if con_valor else None,
        }
    return {
        "filas": len(filas),
        "desde": filas[0]["anio"],
        "hasta": filas[-1]["anio"],
        "vacios": {campo: sum(1 for f in filas if f[campo] is None) for campo in NUMERICOS},
        "extremos": extremos,
    }


def sello(ruta: Path, filas: Any = None, *, url: Optional[str] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha, sha256, bytes y filas. Con `url` no sale a la red."""
    if filas is not None and not isinstance(filas, int):
        filas = len(filas["filas"] if isinstance(filas, dict) else filas)
    return procedencia.sello(
        "MIEM, Dirección Nacional de Energía — generación de electricidad por fuente",
        ruta=Path(ruta),
        url=url,
        filas=filas,
    )


REGISTRO: registro.Fuente = {
    "lector": "miem_electricidad",
    "tipo": "catalogo",
    "datasets": (DATASET,),
    "recurso": NOMBRE_ARCHIVO,
    "medido": "2026-12-20",
    "trampa": (
        "El CSV está en latin-1 (`AÑO`), las celdas vacías de biomasa, eólica y solar son `None` y no cero, "
        "y XLSX, CSV y XML comparten el nombre del recurso."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """El adaptador del informe semanal (`uydatos.verificar`): baja el CSV (2,6 KB) y lo valida."""
    ruta = descargar(d)
    return {"ruta": ruta, **registro.forma(leer(ruta)["filas"])}


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.miem_electricidad", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja el CSV a una carpeta (sale a la red)")
    b.add_argument("destino", type=Path)
    r = sub.add_parser("resumen", help="filas, rango de años, vacíos y extremos en GWh")
    r.add_argument("archivo", type=Path)
    r.add_argument("desde", nargs="?", type=int)
    r.add_argument("hasta", nargs="?", type=int)
    args = ap.parse_args(argv)
    try:
        if args.orden == "bajar":
            print(descargar(args.destino))
            return 0
        res = resumen(leer(args.archivo, args.desde, args.hasta))
        print(f"{res['filas']} filas de {res['desde']} a {res['hasta']}")
        print("  vacíos: " + ", ".join(f"{k}={v}" for k, v in res["vacios"].items()))
        for campo, e in res["extremos"].items():
            print(f"  {campo:<16} {e['min']} .. {e['max']} GWh")
        return 0
    except (MiemElectricidadInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(errores.correr(main))
