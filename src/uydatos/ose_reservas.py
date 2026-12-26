"""Reservas de agua diarias del Sistema Metropolitano de OSE (Paso Severino y Canelón Grande).

Dataset `ose-reservas-de-agua-y-agua-elevada-diaria-sistema-metropolitano` del catálogo nacional de
datos abiertos, cosechado del CKAN de OSE (`datos.ose.com.uy`). Lo publica OSE con frecuencia diaria:
el recurso de datos se modificó por última vez el 2026-12-15 y la copia medida el 2026-12-17 ya llegaba
al 2026-12-16.

Recursos vigentes (se resuelven por `package_show`, no por URL fija):

- Datos: «Niveles y volúmenes diarios de reservas - Sistema Metropolitano» (`reservas_agua.csv` el
  2026-12-17; el 2026-12-15 se llamaba `reservas_diarias_sistema_metro.csv`: por eso se elige por el
  nombre del recurso y no por el nombre del archivo).
- Metadatos: «Metadatos de Niveles y volúmenes diarios de reservas - Sistema Metropolitano»
  (`metadata_reservas_sistema_metro.csv`).

Medido el 2026-12-17, hora de Montevideo
----------------------------------------
- `reservas_agua.csv`: 5.158 líneas (5.157 filas de datos), 210.245 bytes, sha256
  `52cbfcc56171de7071d13d4c7cb8ce2ae3c3339b523d93eb0be578a21a307e45`; ASCII con CRLF, delimitador `;`,
  encabezado entrecomillado. Fechas `AAAA/MM/DD`, niveles con coma decimal (`37,78`), volúmenes enteros.
  De 2012-11-01 a 2026-12-16, sin fechas duplicadas y con **2 saltos**: faltan el 2016-02-29 y el
  2020-02-29.
- `metadata_reservas_sistema_metro.csv`: 7 líneas, 1.525 bytes, sha256
  `5daa54ab5b14d20e752d5372092bbd9d64ef3bdcf225b12a25854808c99787a7`, UTF-8 con BOM y CRLF. Declara que
  `-1` es «no hay dato disponible para la fecha informada».
- La serie de Paso Severino existe en las 5.157 filas (nivel 22,22 a 42,40 m; volumen 1.117.485 a
  253.608.331 m3). Canelón Grande y el total metropolitano solo desde **2022-01-01** (1.811 filas): antes,
  las tres columnas traen `-1` (3.346 filas con `-1` en cada una; la última es 2021-12-31).
- El mínimo del total metropolitano es **1.117.485 m3 el 2023-07-05** (Canelón Grande con volumen 0) y el
  máximo 282.581.997 m3 el 2024-03-21; al 2026-12-16, 80.795.876 m3.

Las trampas, medidas
--------------------
1. **`-1` es sin dato, no un número ni un cero.** Se devuelve `None` y se cuenta en `sin_dato` por
   columna. Un `0` real existe (Canelón Grande vacío en 2023) y se conserva como `0.0`.
2. **Canelón Grande y el total no existen antes de 2022.** Sus `None` no se suman ni se comparan con
   Paso Severino; `series` declara desde qué fecha existe cada columna. El total no se recalcula: se lee
   el que publica OSE.
3. **Coma decimal y fechas con barra.** Un punto decimal o una fecha `AAAA-MM-DD` se rechazan en vez de
   adivinar el formato.
4. **El nombre del archivo de datos cambió** (`reservas_diarias_sistema_metro.csv` →
   `reservas_agua.csv`): el recurso se identifica por el nombre del recurso en el catálogo, no por el
   nombre del archivo.
5. **Una fila sin fecha no es una fila de dato**: se saltea y se cuenta en `sin_fecha`; una fila con
   fecha y fuera de contrato (columnas, número ilegible, fecha imposible, duplicada o valor fuera de
   rango) se rechaza con `OseReservasInvalido`.

Uso:
    python -m uydatos.ose_reservas bajar datos/ose_reservas
    python -m uydatos.ose_reservas resumen datos/ose_reservas/datos.csv
    python -m uydatos.ose_reservas rango datos/ose_reservas/datos.csv 2023-06-20 2023-07-15
    python -m uydatos.ose_reservas ultimo datos/ose_reservas/datos.csv
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any, Optional, Sequence

from uydatos import catalogo, errores, procedencia, red, registro
from uydatos.errores import DatosInvalidos, legible

ACCIONES = catalogo.ACCIONES
DATASET = "ose-reservas-de-agua-y-agua-elevada-diaria-sistema-metropolitano"
CODIFICACION = "utf-8-sig"
DELIMITADOR = ";"

COLUMNAS = ["FECHA", "NIVEL_PS", "VOLUMEN_PS", "NIVEL_CG", "VOLUMEN_CG", "RES_METROPOLITANA"]
CAMPOS = [
    "fecha",
    "nivel_ps_m",
    "volumen_ps_m3",
    "nivel_cg_m",
    "volumen_cg_m3",
    "reserva_metropolitana_m3",
]
NUMERICOS = CAMPOS[1:]
UNIDADES = {
    "nivel_ps_m": "m",
    "volumen_ps_m3": "m3",
    "nivel_cg_m": "m",
    "volumen_cg_m3": "m3",
    "reserva_metropolitana_m3": "m3",
}
ROLES = ("datos", "metadatos")

# Rangos físicos amplios: atrapan un dato imposible, no uno raro. Medido: niveles de 15 a 43 m y
# volúmenes de 0 a 283 millones de m3.
RANGOS = {
    "nivel_ps_m": (0.0, 200.0),
    "volumen_ps_m3": (0.0, 1_000_000_000.0),
    "nivel_cg_m": (0.0, 200.0),
    "volumen_cg_m3": (0.0, 1_000_000_000.0),
    "reserva_metropolitana_m3": (0.0, 1_000_000_000.0),
}

_FECHA = re.compile(r"^\d{4}/\d{2}/\d{2}$")
_NUMERO = re.compile(r"^-?\d+(?:,\d+)?$")


class OseReservasInvalido(DatosInvalidos):
    """Los recursos de reservas de OSE no tienen la forma medida o un dato no cumple el contrato."""


def _es_csv(recurso: dict, archivo: str) -> bool:
    formato = (recurso.get("format") or "").strip().upper()
    if formato:
        return formato == "CSV"
    return archivo.lower().endswith(".csv")


def _rol(recurso: dict, archivo: str) -> str:
    nombre = (recurso.get("name") or "").strip().lower()
    archivo_min = archivo.lower()
    if nombre.startswith(("metadato", "metadata")) or archivo_min.startswith(("metadato", "metadata")):
        return "metadatos"
    return "datos"


def recursos_vigentes() -> dict[str, dict]:
    """Los dos CSV del dataset, con lo que el catálogo declara de cada uno. **Sale a la red.**

    Devuelve `{"datos": {...}, "metadatos": {...}}`. Cada uno trae `recurso`, `nombre`, `archivo`, `url`,
    `bytes`, `hash` y `modificado`; `bytes`, `hash` y `modificado` son lo que **declara** el catálogo, no
    lo medido. La huella que vale es el sha256 del archivo bajado (`procedencia.sello()`).

    El rol se decide por el nombre del recurso y el prefijo del archivo, no por una URL fija: el
    archivo de datos pasó de `reservas_diarias_sistema_metro.csv` a `reservas_agua.csv` entre el
    2026-12-15 y el 2026-12-17.
    """
    paquete = catalogo.accion("package_show", base=ACCIONES, id=DATASET)
    vigentes: dict[str, dict] = {}
    for r in paquete.get("resources") or []:
        archivo = (r.get("url") or "").rsplit("/", 1)[-1]
        if not _es_csv(r, archivo):
            continue
        rol = _rol(r, archivo)
        if rol in vigentes:
            raise OseReservasInvalido(
                f"{DATASET}: más de un CSV para {rol}: {vigentes[rol]['archivo']!r} y {archivo!r}"
            )
        vigentes[rol] = {
            "recurso": r.get("id") or "",
            "nombre": r.get("name") or "",
            "archivo": archivo,
            "url": r.get("url") or "",
            "bytes": r.get("size"),
            "hash": r.get("hash") or "",
            "modificado": r.get("last_modified") or r.get("metadata_modified") or "",
        }
    faltan = sorted(set(ROLES) - set(vigentes))
    if faltan:
        nombres = [(r.get("url") or "").rsplit("/", 1)[-1] for r in paquete.get("resources") or []]
        raise OseReservasInvalido(f"{DATASET}: no se encontró el CSV de {faltan}; los archivos son {nombres}")
    return vigentes


def descargar(destino: Path) -> dict[str, Path]:
    """Baja los CSV de datos y de metadatos a `destino/<rol>.csv`. **Sale a la red.**

    Las URLs se resuelven por el catálogo en `recursos_vigentes()`; no hay URL fija en el código.
    """
    destino = Path(destino)
    vigentes = recursos_vigentes()
    return {rol: red.bajar(vigentes[rol]["url"], destino / f"{rol}.csv") for rol in ROLES}


def _fecha(texto: str, ruta: Path, n: int) -> date:
    if not _FECHA.match(texto):
        raise OseReservasInvalido(f"{ruta.name} fila {n}: fecha ilegible {texto!r}; se esperaba AAAA/MM/DD")
    try:
        return date(int(texto[:4]), int(texto[5:7]), int(texto[8:10]))
    except ValueError:
        raise OseReservasInvalido(f"{ruta.name} fila {n}: fecha imposible {texto!r}") from None


def _numero(crudo: str, ruta: Path, n: int, campo: str) -> tuple[Optional[float], bool]:
    """`(valor, es_sin_dato)`; `-1` es `None` y se cuenta, nunca un número."""
    if not _NUMERO.match(crudo):
        raise OseReservasInvalido(
            f"{ruta.name} fila {n}: número ilegible en {campo}: {crudo!r}; se esperaba coma decimal"
        )
    valor = float(crudo.replace(",", "."))
    if valor == -1.0:
        return None, True
    lo, hi = RANGOS[campo]
    if not lo <= valor <= hi:
        raise OseReservasInvalido(f"{ruta.name} fila {n}: {campo}={valor} fuera de rango {lo:g}..{hi:g}")
    return valor, False


def leer(ruta: Path) -> dict:
    """Lee el CSV de reservas diarias y devuelve la serie, las unidades y las cuentas de lo salteado.

    Cada fila de `filas` (ordenada por `fecha`) es un diccionario con las claves de `CAMPOS`:
    `fecha` (`date`), `nivel_ps_m`, `volumen_ps_m3`, `nivel_cg_m`, `volumen_cg_m3` y
    `reserva_metropolitana_m3` (`float | None`). `unidades` declara la unidad de cada campo numérico.

    `series` declara, por columna, `desde`, `hasta` y `filas` contando solo los valores no nulos:
    Canelón Grande y el total metropolitano empiezan el 2022-01-01, y antes vienen como `None`, no como
    cero; no se suman ni se comparan con Paso Severino. `sin_fecha` cuenta las líneas salteadas por no
    traer fecha y `sin_dato` cuenta los `-1` convertidos en `None` por columna. `saltos` lista los
    huecos de fecha del archivo, que no se rellenan.

    Rechaza: columnas distintas, fila con otro número de columnas si trae fecha, fecha ilegible o
    imposible, fecha duplicada, número ilegible (incluido punto decimal), valor fuera de rango y
    archivo sin filas de datos.
    """
    ruta = Path(ruta)
    if not ruta.is_file():
        raise OseReservasInvalido(f"{ruta}: el archivo no está en el disco")
    filas: list[dict] = []
    vistas: set[date] = set()
    sin_fecha = 0
    sin_dato = {campo: 0 for campo in NUMERICOS}
    with legible(OseReservasInvalido, ruta), ruta.open(encoding=CODIFICACION, newline="") as f:
        lector = csv.reader(f, delimiter=DELIMITADOR)
        try:
            encabezado = [c.replace("\ufeff", "").strip() for c in next(lector)]
        except StopIteration:
            raise OseReservasInvalido(f"{ruta.name}: archivo vacío") from None
        if encabezado != COLUMNAS:
            raise OseReservasInvalido(f"{ruta.name}: columnas inesperadas {encabezado}, se esperaban {COLUMNAS}")
        for n, campos in enumerate(lector, start=2):
            if not campos or not campos[0].strip():
                sin_fecha += 1
                continue
            if len(campos) != len(COLUMNAS):
                raise OseReservasInvalido(f"{ruta.name} fila {n}: {len(campos)} columnas, se esperaban {len(COLUMNAS)}")
            fecha = _fecha(campos[0].strip(), ruta, n)
            if fecha in vistas:
                raise OseReservasInvalido(f"{ruta.name} fila {n}: fecha duplicada {fecha.isoformat()}")
            vistas.add(fecha)
            fila: dict[str, Any] = {"fecha": fecha}
            for campo, crudo in zip(NUMERICOS, campos[1:]):
                valor, es_sin_dato = _numero(crudo.strip(), ruta, n, campo)
                fila[campo] = valor
                sin_dato[campo] += es_sin_dato
            filas.append(fila)
    if not filas:
        raise OseReservasInvalido(f"{ruta.name}: archivo sin filas de datos")
    filas.sort(key=lambda x: x["fecha"])
    saltos = []
    for previa, actual in zip(filas, filas[1:]):
        if (actual["fecha"] - previa["fecha"]).days > 1:
            saltos.append({"desde": previa["fecha"], "hasta": actual["fecha"]})
    series = {}
    for campo in NUMERICOS:
        con_valor = [f for f in filas if f[campo] is not None]
        series[campo] = {
            "desde": con_valor[0]["fecha"] if con_valor else None,
            "hasta": con_valor[-1]["fecha"] if con_valor else None,
            "filas": len(con_valor),
        }
    return {
        "filas": filas,
        "unidades": dict(UNIDADES),
        "series": series,
        "sin_fecha": sin_fecha,
        "sin_dato": sin_dato,
        "desde": filas[0]["fecha"],
        "hasta": filas[-1]["fecha"],
        "saltos": saltos,
    }


def _partes(serie: Any) -> tuple[list[dict], dict]:
    if isinstance(serie, dict) and "filas" in serie:
        return serie["filas"], serie
    return list(serie), {}


def _a_fecha(valor: Any, nombre: str) -> Optional[date]:
    if valor is None:
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    texto = str(valor).strip()
    if _FECHA.match(texto):
        try:
            return date(int(texto[:4]), int(texto[5:7]), int(texto[8:10]))
        except ValueError:
            pass
    else:
        try:
            return date.fromisoformat(texto)
        except ValueError:
            pass
    raise OseReservasInvalido(f"{nombre} {valor!r}: fecha ilegible, se espera AAAA-MM-DD o AAAA/MM/DD")


def entre(serie: Any, desde: Any = None, hasta: Any = None) -> list[dict]:
    """Las filas con fecha entre `desde` y `hasta`, ambos incluidos.

    Acepta la salida de `leer()` o una lista de filas, y fechas `date` o texto `AAAA-MM-DD` (también
    `AAAA/MM/DD`). Un extremo en `None` no acota de ese lado; un rango al revés se rechaza.
    """
    filas, _ = _partes(serie)
    inicio = _a_fecha(desde, "desde")
    fin = _a_fecha(hasta, "hasta")
    if inicio is not None and fin is not None and inicio > fin:
        raise OseReservasInvalido(f"rango al revés: {inicio} es posterior a {fin}")
    return [f for f in filas if (inicio is None or f["fecha"] >= inicio) and (fin is None or f["fecha"] <= fin)]


def rango(serie: Any, desde: Any = None, hasta: Any = None) -> list[dict]:
    """Alias de `entre(serie, desde, hasta)`."""
    return entre(serie, desde, hasta)


def ultimo(serie: Any) -> Optional[dict]:
    """La última fila de la serie (por fecha), o `None` si no hay filas."""
    filas, _ = _partes(serie)
    return filas[-1] if filas else None


def ultimo_dato(serie: Any) -> Optional[dict]:
    """Alias de `ultimo(serie)`."""
    return ultimo(serie)


def resumen(serie: Any) -> dict:
    """Cobertura por columna, extremos, nulos y saltos de la serie leída.

    Los extremos se calculan solo sobre valores no nulos: el total metropolitano y Canelón Grande no
    tienen mínimo ni máximo antes de 2022 porque no existen, y no se reemplazan por cero.
    """
    filas, leido = _partes(serie)
    if not filas:
        raise OseReservasInvalido("resumen() necesita al menos una fila: la serie vino vacía")
    extremos = {}
    for campo in NUMERICOS:
        valores = [f[campo] for f in filas if f[campo] is not None]
        if valores:
            extremos[campo] = {
                "min": min(valores),
                "max": max(valores),
                "n": len(valores),
                "unidad": UNIDADES[campo],
            }
    series = leido.get("series")
    if series is None:
        series = {}
        for campo in NUMERICOS:
            con_valor = [f for f in filas if f[campo] is not None]
            series[campo] = {
                "desde": con_valor[0]["fecha"] if con_valor else None,
                "hasta": con_valor[-1]["fecha"] if con_valor else None,
                "filas": len(con_valor),
            }
    sin_dato = leido.get("sin_dato")
    if sin_dato is None:
        sin_dato = {campo: sum(1 for f in filas if f[campo] is None) for campo in NUMERICOS}
    saltos = leido.get("saltos")
    if saltos is None:
        saltos = [
            {"desde": previa["fecha"], "hasta": actual["fecha"]}
            for previa, actual in zip(filas, filas[1:])
            if (actual["fecha"] - previa["fecha"]).days > 1
        ]
    return {
        "filas": len(filas),
        "desde": filas[0]["fecha"],
        "hasta": filas[-1]["fecha"],
        "unidades": dict(leido.get("unidades") or UNIDADES),
        "series": series,
        "sin_fecha": int(leido.get("sin_fecha", 0)),
        "sin_dato": sin_dato,
        "saltos": saltos,
        "extremos": extremos,
    }


def origen() -> dict:
    """Quién publica el dataset y bajo qué licencia, para `sello(..., origen=origen())`. **Sale a la red.**"""
    return catalogo.origen(DATASET, base=ACCIONES)


def sello(
    area: str, ruta: Path, filas: Any = None, *, url: Optional[str] = None, origen: Optional[dict] = None
) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha, sha256, bytes y filas.

    `area` es `datos` o `metadatos`. Con `url` no sale a la red; sin `url` resuelve la vigente por el
    catálogo. `filas` puede ser la lista de filas o su cantidad.
    """
    if area not in ROLES:
        raise OseReservasInvalido(f"área desconocida {area!r}; hay {list(ROLES)}")
    if url is None:
        url = recursos_vigentes().get(area, {}).get("url")
    if filas is not None and not isinstance(filas, int):
        filas = len(filas)
    return procedencia.sello(
        f"OSE — reservas de agua diarias del Sistema Metropolitano ({area})",
        ruta=Path(ruta),
        url=url,
        filas=filas,
        **(origen or {}),
    )


def _linea(fila: dict) -> str:
    def mostrar(campo: str) -> str:
        valor = fila[campo]
        return "sin dato" if valor is None else f"{valor:g}"

    return (
        f"{fila['fecha'].isoformat()}  PS {mostrar('nivel_ps_m')} m / {mostrar('volumen_ps_m3')} m3  "
        f"CG {mostrar('nivel_cg_m')} m / {mostrar('volumen_cg_m3')} m3  "
        f"total {mostrar('reserva_metropolitana_m3')} m3"
    )


REGISTRO: registro.Fuente = {
    "lector": "ose_reservas",
    "tipo": "catalogo",
    "datasets": (DATASET,),
    "recurso": None,
    "medido": "2026-12-17",
    "trampa": (
        "`-1` es sin dato (no cero ni número), Canelón Grande y el total metropolitano no existen "
        "antes de 2022 y el nombre del archivo de datos cambió entre el 15 y el 17/12."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """El adaptador del informe semanal (`uydatos.verificar`): las filas diarias; cero no es una fuente sana."""
    ruta = descargar(d)["datos"]
    return {"ruta": ruta, **registro.forma(leer(ruta)["filas"])}


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.ose_reservas", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja datos.csv y metadatos.csv a una carpeta (sale a la red)")
    b.add_argument("destino", type=Path)
    r = sub.add_parser("resumen", help="cobertura, extremos y cuentas de un datos.csv")
    r.add_argument("archivo", type=Path)
    q = sub.add_parser("rango", help="las filas entre dos fechas, incluidas")
    q.add_argument("archivo", type=Path)
    q.add_argument("desde")
    q.add_argument("hasta")
    u = sub.add_parser("ultimo", help="la última fila de la serie")
    u.add_argument("archivo", type=Path)
    args = ap.parse_args(argv)

    try:
        if args.orden == "bajar":
            for rol, ruta in sorted(descargar(args.destino).items()):
                print(f"{rol:10} {ruta}")
            return 0
        leido = leer(args.archivo)
        if args.orden == "rango":
            for fila in entre(leido, args.desde, args.hasta):
                print(_linea(fila))
            return 0
        if args.orden == "ultimo":
            fila = ultimo(leido)
            if fila is not None:
                print(_linea(fila))
            return 0
        res = resumen(leido)
        print(
            f"{res['filas']} filas de {res['desde']} a {res['hasta']} · "
            f"sin fecha {res['sin_fecha']} · sin dato {res['sin_dato']} · saltos {len(res['saltos'])}"
        )
        for campo, s in res["series"].items():
            print(f"  {campo:<26} desde {s['desde']} hasta {s['hasta']} · {s['filas']} filas")
        for campo, e in res["extremos"].items():
            print(f"  {campo:<26} min {e['min']} · max {e['max']} {e['unidad']}")
        return 0
    except (OseReservasInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(errores.correr(main))
