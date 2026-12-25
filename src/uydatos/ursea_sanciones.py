"""Sanciones aplicadas por URSEA a empresas reguladas (catálogo de datos abiertos, CKAN).

Dataset `ursea-ursea_basesanciones2019` del catálogo nacional (`catalogodatos.gub.uy`). URSEA
publica el «Registro de sanciones» en cuatro recursos con el mismo nombre —XLSX, CSV, XML y JSON de
metadatos—; el lector usa el **único CSV** y resuelve su URL con `package_show`, nunca con una URL
fija.

La medición (2026-12-25, hora de Montevideo)
---------------------------------------------
- Recurso CSV `registro-de-sanciones-marzo-2025.csv` (el catálogo lo declara modificado el
  2026-12-24; el archivo se actualiza en el lugar aunque su nombre diga `marzo-2025` y ya trae
  resoluciones hasta el 2026-12-21).
- **285.680 bytes**, sha256 `301de4b0c3dd50786e4c9e84452232b7c5251ea892155ca2f15132bd92e2822f`,
  **2.685 filas de datos** (2.686 líneas con el encabezado), UTF-8 sin BOM, coma, LF.
- Columnas exactas: `Fecha`, `Empresa`, `Resolucion`, `Sancion aplicada`, `Importe `, `Moneda `,
  `Sector`, `Motivo`. Las dos últimas columnas de texto libre son `Motivo` y el nombre de la
  empresa; no se normalizan.
- Fechas válidas en ISO `AAAA-MM-DD`, de `2018-01-03` a `2026-12-21`.

Las trampas (medidas el 2026-12-25)
-----------------------------------
1. **El nombre del archivo miente y el recurso se actualiza en el lugar.** El CSV dice
   `marzo-2025` pero el catálogo lo modificó el 2026-12-24. Además, los recursos XLSX, CSV y XML
   comparten nombre («Registro de sanciones»): se elige por `formato == "CSV"`, no por nombre, y
   cero o dos CSV se rechazan.
2. **Dos encabezados traen espacio al final**: `"Importe "` y `"Moneda "`. Sin `.strip()` el
   encabezado no coincide y el archivo entero se rechaza.
3. **4 fechas malformadas o vacías** sobre 2.685 filas: `""` (res. 229/023), `"25/07/0202"`
   (res. 400/023), `"10/10/0023"` (res. 553/023) y `"39-04-2026"` (res. 153/026). No son un error
   del archivo: la fila se conserva con `fecha = None` y `fecha_cruda` guarda el texto original;
   `resumen()` las cuenta en `sin_fecha`.
4. **Variantes y typos en las categóricas.** `Moneda`: `"Unidades Indexadas"` (1.620),
   `"Unidades Idexadas"` (29, typo), `"-"` (1.021, centinela de apercibimientos con importe 0),
   `"UBT"` (11), `""` (3) y `"Dólares Norteamericanos"` (1). `Sector`: `"Combustibles líquidos"`
   (1.678), `"Combustibles Líquidos"` (10), `"Combustiles líquidos"` (5, typo), `"Generadores de
   Vapor"` (417), `"Energía Eléctrica"` (287), `"Electricidad"` (115, usado en 2025–2026),
   `"Eficiencia Energética"` (161), `""` (7), `"Agua y Saneamiento"` (4) e `"Institucional"` (1).
   `Sancion aplicada`: `"Apercibimiento"` (988), `"Multa"` (845), `"Monetaria"` (811), `"UBT"` (8),
   `"Observación"` (6) y variantes con `/sin efecto` o `/modificación de sanción` con espacios y
   mayúsculas distintas. Las funciones públicas devuelven el valor **normalizado** y el **crudo**
   (`moneda_cruda`, `sector_crudo`, `sancion_cruda`); un valor desconocido se devuelve tal cual.
5. **Duplicados y vacíos.** 9 filas son exactamente duplicadas y hay 18 celdas vacías en todo el
   archivo; `resumen()` cuenta `duplicadas` y `importe_sin_dato` (1 fila con `Importe` vacío), sin
   borrar ninguna. 0 importes son no numéricos; un importe con texto se rechaza.

Contrato
--------
Cada fila es un diccionario con estas claves, en este orden:

- `fecha`: `date` o `None` si `AAAA-MM-DD` no es una fecha válida; `fecha_cruda`: texto original.
- `empresa`, `resolucion`, `motivo`: texto sin espacios en los bordes.
- `sancion`: categoría normalizada o `None` para `"-"`/vacío; `sancion_cruda`: texto original.
- `importe`: entero, o `None` si la celda está vacía. No se le impone rango; `resumen()` declara
  los extremos medidos (0 a 2.315.539).
- `moneda`: `"Unidades Indexadas"`, `"UBT"`, `"Dólares Norteamericanos"`, o `None` para `"-"`/vacío;
  `moneda_cruda`: texto original.
- `sector`: `"Combustibles líquidos"`, `"Generadores de Vapor"`, `"Energía Eléctrica"`,
  `"Eficiencia Energética"`, `"Agua y Saneamiento"`, `"Institucional"`, o `None` para vacío;
  `sector_crudo`: texto original.

Se rechaza el archivo entero si el encabezado no es exactamente el esperado, si una fila no tiene
8 columnas, si un importe no es un entero, si no se puede leer como UTF-8 o si no tiene filas de
datos. El rechazo es `UrseaSancionesInvalido`, que hereda de `uydatos.errores.DatosInvalidos`.

Salida y red
------------
`origen()` devuelve la nota de origen del catálogo (`catalogo.origen(DATASET)`) y `sello()` acepta
`origen=`; `sello()` no consulta la licencia por su cuenta. `resumen()` declara extremos de fecha e
importe, cuentas por categoría, sin dato y duplicadas. La única salida a la red es
`uydatos.red` (`descargar` y `catalogo`).

Uso:
    python -m uydatos.ursea_sanciones bajar datos/ursea_sanciones.csv
    python -m uydatos.ursea_sanciones resumen datos/ursea_sanciones.csv
    python -m uydatos.ursea_sanciones filas datos/ursea_sanciones.csv --limite 20
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Optional, Sequence

from uydatos import catalogo, procedencia, red, registro
from uydatos.errores import DatosInvalidos

DATASET = "ursea-ursea_basesanciones2019"
CODIFICACION = "utf-8"
DELIMITADOR = ","
COLUMNAS = ["Fecha", "Empresa", "Resolucion", "Sancion aplicada", "Importe", "Moneda", "Sector", "Motivo"]
CAMPOS = [
    "fecha",
    "fecha_cruda",
    "empresa",
    "resolucion",
    "sancion",
    "sancion_cruda",
    "importe",
    "moneda",
    "moneda_cruda",
    "sector",
    "sector_crudo",
    "motivo",
]

_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_ENTERO = re.compile(r"^-?\d+$")

_MONEDA = {
    "unidades indexadas": "Unidades Indexadas",
    "unidades idexadas": "Unidades Indexadas",
    "ubt": "UBT",
    "dólares norteamericanos": "Dólares Norteamericanos",
}
_SECTOR = {
    "combustibles líquidos": "Combustibles líquidos",
    "combustiles líquidos": "Combustibles líquidos",
    "generadores de vapor": "Generadores de Vapor",
    "energía eléctrica": "Energía Eléctrica",
    "electricidad": "Energía Eléctrica",
    "eficiencia energética": "Eficiencia Energética",
    "agua y saneamiento": "Agua y Saneamiento",
    "institucional": "Institucional",
}
_SANCION = {
    "apercibimiento": "Apercibimiento",
    "multa": "Multa",
    "monetaria": "Monetaria",
    "ubt": "UBT",
    "observación": "Observación",
    "multa/sin efecto": "Multa/sin efecto",
    "multa/modificación de sanción": "Multa/modificación de sanción",
    "apercibimiento/sin efecto": "Apercibimiento/sin efecto",
    "apercibimiento/modificación de sanción": "Apercibimiento/modificación de sanción",
    "multa y apercibimiento": "Multa y Apercibimiento",
}


class UrseaSancionesInvalido(DatosInvalidos):
    """El archivo de sanciones de URSEA no cumple el contrato de la fuente."""


def url_vigente() -> str:
    """La URL del único CSV del dataset. **Sale a la red.** Cero o dos CSV se rechazan."""
    recursos = catalogo.recursos(DATASET)
    csv = [r for r in recursos if r["formato"] == "CSV"]
    if len(csv) != 1:
        raise UrseaSancionesInvalido(f"{DATASET}: {len(csv)} recursos CSV, se esperaba 1: {[r['nombre'] for r in csv]}")
    return csv[0]["url"]


def descargar(destino: Path, url: Optional[str] = None) -> Path:
    """Baja el CSV a `destino`. **Sale a la red.** Con `url` explícita no consulta el catálogo."""
    return red.bajar(url or url_vigente(), destino)


def _fecha(texto: str) -> Optional[date]:
    if not _FECHA.match(texto):
        return None
    try:
        return date.fromisoformat(texto)
    except ValueError:
        return None


def _categoria(texto: str, tabla: dict[str, str]) -> Optional[str]:
    limpio = texto.strip()
    if not limpio or limpio == "-":
        return None
    clave = " ".join(limpio.split()).casefold()
    return tabla.get(clave, limpio)


def _clave_sancion(texto: str) -> str:
    return re.sub(r"\s*/\s*", "/", " ".join(texto.split())).casefold()


def _sancion(texto: str) -> Optional[str]:
    limpio = texto.strip()
    if not limpio or limpio == "-":
        return None
    return _SANCION.get(_clave_sancion(limpio), limpio)


def _importe(texto: str, ruta: Path, fila: int) -> Optional[int]:
    if not texto:
        return None
    if not _ENTERO.match(texto):
        raise UrseaSancionesInvalido(f"{ruta.name} fila {fila}: importe ilegible {texto!r} (se esperaba un entero)")
    return int(texto)


def leer(ruta: Path) -> list[dict]:
    """Las sanciones, una por fila, con categorías normalizadas y su texto crudo al lado.

    `fecha` es `date` o `None` si el texto no es una fecha ISO válida; `importe` es `int` o `None`
    si la celda está vacía. El resto de las columnas de texto se devuelve sin espacios en los
    bordes.
    """
    ruta = Path(ruta)
    if not ruta.is_file():
        raise UrseaSancionesInvalido(f"{ruta}: el archivo no está en el disco")
    try:
        with ruta.open(encoding=CODIFICACION, newline="") as f:
            lector = csv.reader(f, delimiter=DELIMITADOR)
            try:
                encabezado = [c.replace("\ufeff", "").strip() for c in next(lector)]
            except StopIteration:
                raise UrseaSancionesInvalido(f"{ruta}: archivo vacío") from None
            if encabezado != COLUMNAS:
                raise UrseaSancionesInvalido(f"{ruta}: columnas inesperadas {encabezado}, se esperaban {COLUMNAS}")
            filas = []
            for n, campos in enumerate(lector, start=2):
                if not any(c.strip() for c in campos):
                    continue
                if len(campos) != len(COLUMNAS):
                    raise UrseaSancionesInvalido(
                        f"{ruta} fila {n}: {len(campos)} columnas, se esperaban {len(COLUMNAS)}"
                    )
                fecha_cruda, empresa, resolucion, sancion_cruda, importe_crudo, moneda_cruda, sector_crudo, motivo = (
                    c.strip() for c in campos
                )
                filas.append(
                    {
                        "fecha": _fecha(fecha_cruda),
                        "fecha_cruda": fecha_cruda,
                        "empresa": empresa,
                        "resolucion": resolucion,
                        "sancion": _sancion(sancion_cruda),
                        "sancion_cruda": sancion_cruda,
                        "importe": _importe(importe_crudo, ruta, n),
                        "moneda": _categoria(moneda_cruda, _MONEDA),
                        "moneda_cruda": moneda_cruda,
                        "sector": _categoria(sector_crudo, _SECTOR),
                        "sector_crudo": sector_crudo,
                        "motivo": motivo,
                    }
                )
    except UnicodeDecodeError as e:
        raise UrseaSancionesInvalido(f"{ruta.name}: no se puede leer como {CODIFICACION} ({e})") from None
    if not filas:
        raise UrseaSancionesInvalido(f"{ruta}: archivo sin filas de datos")
    return filas


def resumen(filas: list[dict]) -> dict:
    """Cuentas por categoría, sin dato, duplicadas y extremos de fecha e importe."""
    if not filas:
        raise UrseaSancionesInvalido("resumen() necesita al menos una fila: el archivo vino vacío")
    fechas = [f["fecha"] for f in filas if f["fecha"] is not None]
    importes = [f["importe"] for f in filas if f["importe"] is not None]
    claves = Counter(
        (
            f["fecha_cruda"],
            f["empresa"],
            f["resolucion"],
            f["sancion_cruda"],
            f["importe"],
            f["moneda_cruda"],
            f["sector_crudo"],
            f["motivo"],
        )
        for f in filas
    )
    return {
        "filas": len(filas),
        "por_sector": dict(Counter(f["sector"] for f in filas if f["sector"] is not None).most_common()),
        "sector_sin_dato": sum(1 for f in filas if f["sector"] is None),
        "por_moneda": dict(Counter(f["moneda"] for f in filas if f["moneda"] is not None).most_common()),
        "moneda_sin_dato": sum(1 for f in filas if f["moneda"] is None),
        "por_sancion": dict(Counter(f["sancion"] for f in filas if f["sancion"] is not None).most_common()),
        "sancion_sin_dato": sum(1 for f in filas if f["sancion"] is None),
        "sin_fecha": sum(1 for f in filas if f["fecha"] is None),
        "fecha_min": min(fechas).isoformat() if fechas else None,
        "fecha_max": max(fechas).isoformat() if fechas else None,
        "importe_min": min(importes) if importes else None,
        "importe_max": max(importes) if importes else None,
        "importe_sin_dato": sum(1 for f in filas if f["importe"] is None),
        "duplicadas": sum(v - 1 for v in claves.values() if v > 1),
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.ursea_sanciones", description=__doc__.splitlines()[0])
    ap.add_argument("accion", choices=["bajar", "resumen", "filas"])
    ap.add_argument("ruta", type=Path)
    ap.add_argument("--limite", type=int, default=10)
    args = ap.parse_args(argv)
    if args.accion == "bajar":
        print(descargar(args.ruta))
        return 0
    filas = leer(args.ruta)
    if args.accion == "filas":
        for f in filas[: args.limite]:
            fecha = f["fecha"].isoformat() if f["fecha"] else "????-??-??"
            importe = "—" if f["importe"] is None else str(f["importe"])
            print(f"{fecha} {f['empresa'][:36]:<36} {f['sancion'] or '—':<24} {f['sector'] or '—':<24} {importe}")
        return 0
    r = resumen(filas)
    print(
        f"{r['filas']} sanciones de {r['fecha_min']} a {r['fecha_max']} · sin fecha: {r['sin_fecha']}"
        f" · duplicadas: {r['duplicadas']} · importe sin dato: {r['importe_sin_dato']}"
    )
    print(
        f"  importe de {r['importe_min']} a {r['importe_max']} · moneda sin dato: {r['moneda_sin_dato']}"
        f" · sector sin dato: {r['sector_sin_dato']} · sanción sin dato: {r['sancion_sin_dato']}"
    )
    print("  por sector:", ", ".join(f"{k} {v}" for k, v in list(r["por_sector"].items())[:5]))
    print("  por moneda:", ", ".join(f"{k} {v}" for k, v in r["por_moneda"].items()))
    print("  por sanción:", ", ".join(f"{k} {v}" for k, v in list(r["por_sancion"].items())[:5]))
    return 0


if __name__ == "__main__":
    sys.exit(main())


def origen() -> dict:
    """Quién publica el dataset y bajo qué licencia, para `sello(..., origen=origen())`. **Sale a la red.**"""
    return catalogo.origen(DATASET)


def sello(
    ruta: Path, *, url: Optional[str] = None, filas: Optional[int] = None, origen: Optional[dict] = None
) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello("URSEA, registro de sanciones", ruta=Path(ruta), url=url, filas=filas, **(origen or {}))


REGISTRO: registro.Fuente = {
    "lector": "ursea_sanciones",
    "tipo": "catalogo",
    "datasets": (DATASET,),
    # El recurso se llama como el XLSX y el XML; el CSV se elige por formato, no por nombre.
    "recurso": None,
    "medido": "2026-12-25",
    "trampa": (
        "El archivo dice marzo-2025 pero el recurso se actualiza en el lugar (se elige el único CSV "
        "del dataset); dos encabezados traen espacio final, 4 fechas vienen ilegibles (`None` con el "
        "crudo aparte), `Moneda` mezcla `Unidades Idexadas`, `-` y vacíos, y hay 9 filas duplicadas."
    ),
}


def verificar_fuente(d: Path) -> dict:
    ruta = descargar(d / "ursea_sanciones.csv")
    return {"ruta": ruta, **registro.forma(leer(ruta))}
