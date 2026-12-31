"""Ventas mensuales de gas natural por zona geográfica de ANCAP (catálogo de datos abiertos, CKAN).

Dataset `ancap-ventas-gas-natural-por-zona` del catálogo nacional (`catalogodatos.gub.uy`). ANCAP
publica el mismo contenido en CSV, JSON y XML, y el lector usa el **único CSV** del dataset:
resuelve su URL con `package_show` y nunca corre columnas en silencio.

La medición (2026-12-28, hora de Montevideo)
--------------------------------------------
- Recurso CSV `datos-ventas-gas-natural.csv` (el catálogo lo declara modificado el 2026-10-12; el
  último dato es 2026-09).
- **8.745 bytes**, sha256 `1a40253b23891528b6283a087ae998e41ea3f4caa16f9d0a101b837e5ddcbf20`,
  **186 filas de datos** (187 líneas con el encabezado), UTF-8 sin BOM, delimitador `;`, fin de
  línea CRLF, todos los campos entre comillas dobles.
- Columnas exactas: `Mes`, `Año`, `Zona`, `TransporteFirme`, `TransporteInterrumpible`,
  `GasConsumido`.
- 93 meses × 2 zonas (`LITORAL`, `SUR`), de 2019-01 a 2026-09, sin meses faltantes ni
  duplicados; volúmenes enteros en m³, sin separador de miles, decimales ni negativos.

Las trampas (medidas el 2026-12-28)
-----------------------------------
1. **Dos filas traen 5 campos en vez de 6** (2023-02 y 2023-03, `LITORAL`): falta
   `TransporteInterrumpible` —la clave no existe en el JSON del dataset—, así que el 5.º campo es
   `GasConsumido`. El lector las reconoce explícitamente y deja `transporte_interrumpible_m3` en
   `None`. Cualquier otra fila de 5 campos es un error: no se sabe qué campo falta.
2. **Un `"0"` en `TransporteInterrumpible` es un cero real**, no un nulo: se conserva como `0`
   (ocurre 78 veces, frecuentemente en `LITORAL`). Sólo la ausencia del campo produce `None`.
3. **El id del recurso puede cambiar cuando ANCAP republica** (pasó con `ancap` y `ancap_ventas`
   el 2026-10-12): `descargar()` pregunta al catálogo y usa `URL_CSV` sólo como respaldo si la
   consulta no responde.

Contrato
--------
Cada fila es un diccionario con estas claves, en este orden:

- `anio` (int), `mes` (int de 1 a 12), `zona` (str).
- `transporte_firme_m3` (int), `transporte_interrumpible_m3` (int o `None` cuando falta el campo),
  `gas_consumido_m3` (int).

Se rechaza el archivo entero si el encabezado no es exactamente el esperado, si una fila no
tiene 6 campos (o 5 en las dos filas documentadas), si un mes está fuera de 1 a 12, si un número no es
un entero ASCII no negativo, si hay una clave `anio`+`mes`+`zona` duplicada, si no se puede leer
como UTF-8 o si no tiene filas de datos. El rechazo es `AncapGasInvalido`, que hereda de
`uydatos.errores.DatosInvalidos`.

Salida y red
------------
`origen()` devuelve la nota de origen del catálogo (`catalogo.origen(DATASET)`) y `sello()` acepta
`origen=`; `sello()` no consulta la licencia por su cuenta. `resumen()` declara filas, zonas,
cobertura de meses, cuántas filas no traen interrumpible y los totales de los tres volúmenes.
`cobertura_temporal()` dice hasta qué mes hay algún volumen: no es el `desde`/`hasta` de
`resumen()`, porque un mes sin ningún volumen no cuenta. La única salida a la red es
`uydatos.red` (`descargar` y `catalogo`).

Uso:
    python -m uydatos.ancap_gas bajar datos/ancap_gas.csv
    python -m uydatos.ancap_gas resumen datos/ancap_gas.csv
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path
from typing import Optional, Sequence

from uydatos import catalogo, errores, procedencia, red, registro
from uydatos.cobertura import Cobertura, calcular
from uydatos.errores import DatosInvalidos, legible

DATASET = "ancap-ventas-gas-natural-por-zona"
# URL de respaldo, por si el catálogo no responde. **El id del recurso cambia cuando ANCAP
# republica**: `descargar()` pregunta al catálogo.
URL_CSV = (
    "https://catalogodatos.gub.uy/dataset/27cfa7ee-6772-4ddb-bedc-b6c9d8b3201e/resource/"
    "e29ae33b-35a6-49d2-a802-60c4c243eb70/download/datos-ventas-gas-natural.csv"
)
NOMBRE_CSV = "datos-ventas-gas-natural.csv"
COLUMNAS = ["Mes", "Año", "Zona", "TransporteFirme", "TransporteInterrumpible", "GasConsumido"]
CAMPOS = [
    "anio",
    "mes",
    "zona",
    "transporte_firme_m3",
    "transporte_interrumpible_m3",
    "gas_consumido_m3",
]

# (año, mes, zona) de las únicas filas de 5 campos medidas: en el JSON del dataset les falta
# `TransporteInterrumpible`. En cualquier otra no se sabe qué campo falta, y se rechaza.
SIN_INTERRUMPIBLE = {("2023", "2", "LITORAL"), ("2023", "3", "LITORAL")}

_ENTERO = re.compile(r"[0-9]{1,18}")  # ASCII y con tope: `int()` se cae con miles de dígitos


class AncapGasInvalido(DatosInvalidos):
    """El archivo de ventas de gas natural de ANCAP no cumple el contrato de la fuente."""


def url_vigente() -> str:
    """La URL del CSV de datos que el catálogo publica hoy. **Sale a la red.**

    Se elige por el nombre del archivo: el dataset publica lo mismo en CSV, JSON y XML. Cero o dos
    candidatos es un cambio que hay que ver, no adivinar. Si el catálogo no responde se usa
    `URL_CSV`, la última conocida.
    """
    from uydatos.catalogo import recursos

    try:
        todos = recursos(DATASET)
    except OSError:
        return URL_CSV
    candidatos = [r["url"] for r in todos if r["url"].split("?")[0].rsplit("/", 1)[-1] == NOMBRE_CSV]
    if len(candidatos) != 1:
        raise AncapGasInvalido(f"{DATASET}: {len(candidatos)} recursos llamados {NOMBRE_CSV}, se esperaba 1")
    return candidatos[0]


def descargar(destino: Path, url: Optional[str] = None) -> Path:
    """Baja el CSV del catálogo a `destino`. **Sale a la red.**

    Sin `url`, la vigente según el catálogo: el id del recurso cambia cuando ANCAP republica.
    """
    return red.bajar(url or url_vigente(), destino)


def _entero(texto: str, campo: str, ruta: Path, fila: int) -> int:
    if not _ENTERO.fullmatch(texto):
        raise AncapGasInvalido(f"{ruta} fila {fila}: {campo} ilegible {texto!r} (se esperaba un entero no negativo)")
    return int(texto)


def leer(ruta: Path) -> list[dict]:
    """Las ventas mensuales por zona, una fila por registro, en el orden del archivo.

    Devuelve diccionarios con `anio`, `mes`, `zona`, `transporte_firme_m3`,
    `transporte_interrumpible_m3` y `gas_consumido_m3`. Las dos filas de 5 campos medidas (2023-02
    y 2023-03, `LITORAL`) traen el gas consumido en el 5.º campo y dejan el interrumpible en `None`; otra
    fila de 5 campos se rechaza.
    Rechaza duplicados de `anio`+`mes`+`zona` y todo valor que no sea un entero no negativo.
    """
    ruta = Path(ruta)
    if not ruta.is_file():
        raise AncapGasInvalido(f"{ruta}: el archivo no está en el disco")
    with legible(AncapGasInvalido, ruta), ruta.open(encoding="utf-8-sig", newline="") as f:
        lector = csv.reader(f, delimiter=";")
        try:
            encabezado = [c.lstrip("\ufeff") for c in next(lector)]
        except StopIteration:
            raise AncapGasInvalido(f"{ruta}: archivo vacío") from None
        if encabezado != COLUMNAS:
            raise AncapGasInvalido(f"{ruta}: columnas inesperadas {encabezado}, se esperaban {COLUMNAS}")
        filas = []
        vistos: set[tuple[int, int, str]] = set()
        for n, campos in enumerate(lector, start=2):
            if not any(c.strip() for c in campos):
                continue
            campos = [c.strip() for c in campos]
            if len(campos) == 6:
                mes_crudo, anio_crudo, zona, firme_crudo, interrumpible_crudo, gas_crudo = campos
                interrumpible = _entero(interrumpible_crudo, "TransporteInterrumpible", ruta, n)
            elif len(campos) == 5 and (campos[1], campos[0], campos[2]) in SIN_INTERRUMPIBLE:
                mes_crudo, anio_crudo, zona, firme_crudo, gas_crudo = campos
                interrumpible = None
            else:
                raise AncapGasInvalido(
                    f"{ruta} fila {n}: {len(campos)} columnas, se esperaban 6 (5 sólo en 2023-02 y 2023-03, LITORAL)"
                )
            mes = _entero(mes_crudo, "Mes", ruta, n)
            if not 1 <= mes <= 12:
                raise AncapGasInvalido(f"{ruta} fila {n}: mes fuera de 1 a 12: {mes_crudo!r}")
            anio = _entero(anio_crudo, "Año", ruta, n)
            firme = _entero(firme_crudo, "TransporteFirme", ruta, n)
            gas = _entero(gas_crudo, "GasConsumido", ruta, n)
            clave = (anio, mes, zona)
            if clave in vistos:
                raise AncapGasInvalido(f"{ruta} fila {n}: año+mes+zona duplicados: {clave!r}")
            vistos.add(clave)
            filas.append(
                {
                    "anio": anio,
                    "mes": mes,
                    "zona": zona,
                    "transporte_firme_m3": firme,
                    "transporte_interrumpible_m3": interrumpible,
                    "gas_consumido_m3": gas,
                }
            )
    if not filas:
        raise AncapGasInvalido(f"{ruta}: archivo sin filas de datos")
    return filas


def resumen(filas: list[dict]) -> dict:
    """Filas, zonas, cobertura y totales; los nulos de interrumpible se cuentan aparte."""
    if not filas:
        raise AncapGasInvalido("resumen() necesita al menos una fila: el archivo vino vacío")
    zonas = sorted({f["zona"] for f in filas})
    meses = sorted({(f["anio"], f["mes"]) for f in filas})
    return {
        "filas": len(filas),
        "zonas": zonas,
        "meses": len(meses),
        "desde": f"{meses[0][0]:04d}-{meses[0][1]:02d}",
        "hasta": f"{meses[-1][0]:04d}-{meses[-1][1]:02d}",
        "sin_interrumpible": sum(1 for f in filas if f["transporte_interrumpible_m3"] is None),
        "interrumpible_cero": sum(1 for f in filas if f["transporte_interrumpible_m3"] == 0),
        "transporte_firme_m3": sum(f["transporte_firme_m3"] for f in filas),
        "transporte_interrumpible_m3": sum(
            f["transporte_interrumpible_m3"] for f in filas if f["transporte_interrumpible_m3"] is not None
        ),
        "gas_consumido_m3": sum(f["gas_consumido_m3"] for f in filas),
    }


_FUENTE = "ANCAP, ventas de gas natural"
_VOLUMENES = ("transporte_firme_m3", "transporte_interrumpible_m3", "gas_consumido_m3")


def cobertura_temporal(filas: list[dict]) -> Cobertura:
    """Hasta qué mes llega la copia, sobre todas las filas de `leer()`.

    Un mes cuenta si alguna zona trae algún volumen. Un 0 cuenta; `None` no.
    """
    return calcular(
        _FUENTE,
        "mensual",
        ((f"{f['anio']:04d}-{f['mes']:02d}", f[campo]) for f in filas for campo in _VOLUMENES),
        si_vacia="la copia no trae ningún mes con volumen",
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.ancap_gas", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar")
    b.add_argument("archivo", type=Path)
    r = sub.add_parser("resumen")
    r.add_argument("archivo", type=Path)
    args = ap.parse_args(argv)

    if args.orden == "bajar":
        print(f"bajado {descargar(args.archivo)}")
        return 0

    r_ = resumen(leer(args.archivo))
    print(
        f"{r_['filas']} filas · {r_['meses']} meses ({r_['desde']} a {r_['hasta']}) · zonas: {', '.join(r_['zonas'])}"
    )
    print(f"  sin interrumpible: {r_['sin_interrumpible']} · ceros en interrumpible: {r_['interrumpible_cero']}")
    print(
        f"  transporte firme: {r_['transporte_firme_m3']} m3 · "
        f"interrumpible: {r_['transporte_interrumpible_m3']} m3 · "
        f"gas consumido: {r_['gas_consumido_m3']} m3"
    )
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


def origen() -> dict:
    """Quién publica el dataset y bajo qué licencia, para `sello(..., origen=origen())`. **Sale a la red.**"""
    return catalogo.origen(DATASET)


def sello(
    ruta: Path, *, url: Optional[str] = None, filas: Optional[int] = None, origen: Optional[dict] = None
) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello(_FUENTE, ruta=Path(ruta), url=url, filas=filas, **(origen or {}))


REGISTRO: registro.Fuente = {
    "lector": "ancap_gas",
    "tipo": "catalogo",
    "datasets": (DATASET,),
    "recurso": NOMBRE_CSV,
    "medido": "2026-12-28",
    "trampa": (
        "Dos filas (2023-02 y 2023-03, LITORAL) vienen con 5 campos: falta TransporteInterrumpible y "
        'el 5.º es GasConsumido (se lee como None); un "0" en TransporteInterrumpible es un cero real.'
    ),
}


def verificar_fuente(d: Path) -> dict:
    ruta = descargar(d / "ancap_gas.csv")
    return {"ruta": ruta, **registro.forma(leer(ruta))}
