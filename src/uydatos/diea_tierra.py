"""Precio de la tierra de DIEA (MGAP): compraventas y arrendamientos de campos por departamento y semestre.

Dos datasets del catálogo, `mgap-serie-precio-de-la-tierra-compraventas` (desde 2000) y
`mgap-serie-precio-de-la-tierra-arrendamientos` (desde 2000, con semestre desde 2007). Registran **todas las
operaciones de 10 o más hectáreas** inscriptas en la Dirección General de Registros: una operación menor no
está. Medido el 09/12/2026 y cruzado con el comunicado «Arrendamientos 2025» del MGAP (09/09/2026): los
totales del año (2.831 contratos, 900.696 ha, USD 119,9 millones, USD 133 por hectárea al año) y las filas de
los 18 departamentos coinciden con los del cuadro 3.

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **El CSV de compraventas no trae el departamento.** `compraventas-por-semestre-ao-y-departamento.csv` tiene
   las columnas `ano, Sem, montous_sum, suptran_sum, cuenta_sum`: 911 filas de 19 departamentos sin decir cuál
   es cuál. El XLSX y el XML sí traen `idDepto`. Se lee el XLSX, y el lector rechaza un archivo sin esa columna.
2. **El CSV usa la coma como separador de campos y de decimales**: `1,2000,"999",88950,00,7045,00,6` son 6
   valores en 8 campos. Una lectura estándar desplaza cada columna. Por eso se lee el XLSX, con los números ya
   tipados, y no el CSV.
3. **Los nombres de las columnas cambian entre los dos archivos** (`DEPCOD` y `idDepto`, `montot_sum` y
   `montous_sum`): se exige la cabecera exacta de cada uno.
4. **El semestre `999` es «sin dato de semestre», no un semestre.** Entre 2000 y 2006 solo hay filas `999`
   (el año entero), y en 2007 conviven `1`, `2` y `999`: las `999` son contratos aparte, sin semestre, que se
   suman al total del año (en Durazno, 2007: 84 + 102 contratos con semestre y 1 sin). Sale `semestre: None`.
5. **El código de departamento no trae el nombre.** Son 1 a 19 por orden alfabético (la codiguera de AGESIC
   que cita el metadato usa letras, `AR`, `CA`...), y la correspondencia se verificó con el cuadro del MGAP:
   18 de 18 departamentos coinciden en contratos, hectáreas y monto. **Montevideo (10) no tiene arrendamientos**
   y casi no tiene compraventas (USD 1 millón en 26 años).
6. **Una fila que falta no es un cero.** En compraventas faltan 77 combinaciones de departamento, año y
   semestre (Canelones y Maldonado en 13 semestres, Montevideo en 50): sin operaciones o sin dato, la fuente no
   lo dice. No se rellenan.
7. **El monto es USD corrientes, no constantes**, y en arrendamientos es el valor anual: el monto sobre la
   superficie es el precio por hectárea **al año**, el que publica el MGAP (133 en 2025). En compraventas es el
   precio por hectárea de la operación.
8. **El id del recurso cambia cuando DIEA vuelve a publicar**: se resuelve por el nombre del archivo en el
   catálogo y, si no responde, se usa la última URL conocida.

Uso:
    python -m uydatos.diea_tierra bajar arrendamientos arrendamientos.xlsx
    python -m uydatos.diea_tierra resumen arrendamientos arrendamientos.xlsx [DEPARTAMENTO]
"""

from __future__ import annotations

import argparse
import math
import sys
import warnings
from collections import defaultdict
from pathlib import Path
from typing import Optional, Sequence

from uydatos import errores, hojas, procedencia, red, registro
from uydatos.cobertura import Cobertura, calcular
from uydatos.errores import DatosInvalidos

DATASET_COMPRAVENTAS = "mgap-serie-precio-de-la-tierra-compraventas"
DATASET_ARRENDAMIENTOS = "mgap-serie-precio-de-la-tierra-arrendamientos"
NOMBRE_COMPRAVENTAS = "compraventas-por-semestre-ao-y-departamento.xlsx"
NOMBRE_ARRENDAMIENTOS = "arrendamientos-por-departamento.xlsx"
# La última URL conocida, por si el catálogo no responde. Cambia cada vez que DIEA republica.
URL_COMPRAVENTAS = (
    "https://catalogodatos.gub.uy/dataset/af9a3948-7b33-4862-b1ae-a11e2e43f277/resource/"
    "737b18cd-4be3-4dce-9d62-a3ae1c20dc90/download/compraventas-por-semestre-ao-y-departamento.xlsx"
)
URL_ARRENDAMIENTOS = (
    "https://catalogodatos.gub.uy/dataset/eea3836f-3e3e-493d-bc4b-c739506d5eab/resource/"
    "89dd6d67-2d50-443c-b2c0-855195083fb2/download/arrendamientos-por-departamento.xlsx"
)

DEPARTAMENTOS = {
    1: "Artigas",
    2: "Canelones",
    3: "Cerro Largo",
    4: "Colonia",
    5: "Durazno",
    6: "Flores",
    7: "Florida",
    8: "Lavalleja",
    9: "Maldonado",
    10: "Montevideo",
    11: "Paysandú",
    12: "Río Negro",
    13: "Rivera",
    14: "Rocha",
    15: "Salto",
    16: "San José",
    17: "Soriano",
    18: "Tacuarembó",
    19: "Treinta y Tres",
}

CABECERAS = {
    "arrendamientos": ["DEPCOD", "ano", "Sem", "montot_sum", "suptran_sum", "cuenta_sum"],
    "compraventas": ["idDepto", "ano", "Sem", "montous_sum", "suptran_sum", "cuenta_sum"],
}
_ORIGEN = {
    "arrendamientos": (DATASET_ARRENDAMIENTOS, NOMBRE_ARRENDAMIENTOS, URL_ARRENDAMIENTOS),
    "compraventas": (DATASET_COMPRAVENTAS, NOMBRE_COMPRAVENTAS, URL_COMPRAVENTAS),
}


class TierraInvalido(DatosInvalidos):
    """La planilla no tiene la forma que el lector exige."""


def _entero(valor: object, campo: str, donde: str) -> int:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not float(valor).is_integer():
        raise TierraInvalido(f"{donde}: `{campo}` {valor!r} no es un entero")
    return int(valor)


def _numero(valor: object, campo: str, donde: str) -> float:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor) or valor < 0:
        raise TierraInvalido(f"{donde}: `{campo}` {valor!r} no es un número finito y no negativo")
    return float(valor)


def _semestre(valor: object) -> str:
    """`1`, `2` o `999` como texto, venga como texto o como número entero (`1.0`)."""
    if isinstance(valor, bool):
        return "?"
    if isinstance(valor, (int, float)) and float(valor).is_integer():
        return str(int(valor))
    return str(valor).strip()


def leer(ruta: Path, tipo: str) -> list[dict]:
    """Las filas de la planilla: `depto`, `departamento`, `anio`, `semestre` (`None` si es 999), `monto_usd`,
    `hectareas` y `contratos`. `tipo` es `compraventas` o `arrendamientos`."""
    if tipo not in CABECERAS:
        raise TierraInvalido(f"tipo {tipo!r}: se esperaba compraventas o arrendamientos")
    ruta = Path(ruta)
    try:
        with warnings.catch_warnings():
            # openpyxl avisa que descarta la validación de datos de la planilla: no cambia ninguna celda.
            warnings.filterwarnings("ignore", message="Data Validation extension")
            filas = hojas.leer(ruta)
    except hojas.HojasInvalido as e:
        raise TierraInvalido(str(e)) from None
    if not filas:
        raise TierraInvalido(f"{ruta.name}: planilla vacía")
    cabecera = [str(c).strip() if c is not None else "" for c in filas[0]]
    if cabecera != CABECERAS[tipo]:
        extra = (
            " (el CSV de compraventas no trae el departamento: leer el XLSX)"
            if tipo == "compraventas" and "idDepto" not in cabecera
            else ""
        )
        raise TierraInvalido(f"{ruta.name}: la cabecera es {cabecera}, se esperaba {CABECERAS[tipo]}{extra}")
    salida: list[dict] = []
    vistas: set[tuple] = set()
    for n, f in enumerate(filas[1:], 2):
        if all(c is None for c in f):
            continue
        donde = f"{ruta.name}: fila {n}"
        if len(f) < 6 or any(c is None for c in f[:6]):
            raise TierraInvalido(f"{donde}: trae celdas vacías: {list(f)[:6]}")
        depto = _entero(f[0], "departamento", donde)
        if depto not in DEPARTAMENTOS:
            raise TierraInvalido(f"{donde}: el departamento {depto} no es un código de 1 a 19")
        anio = _entero(f[1], "ano", donde)
        if not 1990 <= anio <= 2100:
            raise TierraInvalido(f"{donde}: el año {anio} no es razonable")
        sem = _semestre(f[2])
        if sem not in ("1", "2", "999"):
            raise TierraInvalido(f"{donde}: el semestre {f[2]!r} no es 1, 2 ni 999")
        semestre = None if sem == "999" else int(sem)
        clave = (depto, anio, semestre)
        if clave in vistas:
            raise TierraInvalido(f"{donde}: {DEPARTAMENTOS[depto]} {anio} semestre {semestre} aparece dos veces")
        vistas.add(clave)
        contratos = _entero(f[5], "cuenta_sum", donde)
        if contratos <= 0:
            raise TierraInvalido(f"{donde}: {contratos} contratos no es positivo")
        salida.append(
            {
                "depto": depto,
                "departamento": DEPARTAMENTOS[depto],
                "anio": anio,
                "semestre": semestre,
                "monto_usd": _numero(f[3], "monto", donde),
                "hectareas": _numero(f[4], "superficie", donde),
                "contratos": contratos,
            }
        )
    if not salida:
        raise TierraInvalido(f"{ruta.name}: no trae ninguna fila")
    return salida


def precio_por_ha(monto_usd: float, hectareas: float) -> Optional[float]:
    """Monto sobre superficie: USD por hectárea (al año en arrendamientos). `None` con cero hectáreas."""
    return monto_usd / hectareas if hectareas > 0 else None


def por_anio(filas: Sequence[dict], depto: Optional[int] = None) -> list[dict]:
    """Suma de todas las filas de cada año (los semestres 1 y 2 y los contratos sin semestre), de un
    departamento o del país. Con `precio_usd_ha` y los semestres que aportaron (`None` es «sin semestre»)."""
    acumulado: dict[int, dict] = defaultdict(
        lambda: {"monto_usd": 0.0, "hectareas": 0.0, "contratos": 0, "semestres": set()}
    )
    for f in filas:
        if depto is not None and f["depto"] != depto:
            continue
        a = acumulado[f["anio"]]
        a["monto_usd"] += f["monto_usd"]
        a["hectareas"] += f["hectareas"]
        a["contratos"] += f["contratos"]
        a["semestres"].add(f["semestre"])
    return [
        {
            "anio": anio,
            "monto_usd": round(a["monto_usd"], 2),
            "hectareas": round(a["hectareas"], 2),
            "contratos": a["contratos"],
            "precio_usd_ha": (
                round(p, 2) if (p := precio_por_ha(a["monto_usd"], a["hectareas"])) is not None else None
            ),
            "semestres": sorted(a["semestres"], key=lambda s: (s is None, s)),
        }
        for anio, a in sorted(acumulado.items())
    ]


def url_vigente(tipo: str) -> str:
    """La URL del XLSX que el catálogo publica hoy, elegida por el nombre del archivo. **Sale a la red.**"""
    if tipo not in _ORIGEN:
        raise TierraInvalido(f"tipo {tipo!r}: se esperaba compraventas o arrendamientos")
    from uydatos.catalogo import recursos

    dataset, nombre, respaldo = _ORIGEN[tipo]
    try:
        todos = recursos(dataset)
    except OSError:
        return respaldo
    candidatos = [r["url"] for r in todos if r["url"].split("?")[0].rsplit("/", 1)[-1] == nombre]
    if len(candidatos) != 1:
        raise TierraInvalido(f"{dataset}: {len(candidatos)} recursos llamados {nombre}, se esperaba 1")
    return candidatos[0]


def descargar(tipo: str, destino: Path, url: Optional[str] = None) -> Path:
    """Baja el XLSX a `destino`. **Sale a la red.**"""
    return red.bajar(url or url_vigente(tipo), destino)


def origen(tipo: str) -> dict:
    """Quién publica el dataset de `tipo` y bajo qué licencia, para `sello(..., origen=...)`. **Sale a la red.**"""
    from uydatos import catalogo

    if tipo not in _ORIGEN:
        raise TierraInvalido(f"tipo desconocido {tipo!r}; hay {sorted(_ORIGEN)}")
    return catalogo.origen(_ORIGEN[tipo][0])


def sello(
    ruta: Path, tipo: str, *, url: Optional[str] = None, filas: Optional[int] = None, origen: Optional[dict] = None
) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    return procedencia.sello(
        f"MGAP-DIEA, precio de la tierra: {tipo}",
        ruta=Path(ruta),
        url=url or _ORIGEN[tipo][2],
        filas=filas,
        **(origen or {}),
    )


def cobertura_temporal(filas: Sequence[dict], tipo: str) -> Cobertura:
    """Hasta qué año llega la planilla de `leer()`. `parcial` es que el último año trae un semestre y no el otro;
    con contratos sin semestre no se sabe."""
    ultimo = max((f["anio"] for f in filas if f["monto_usd"] is not None), default=None)
    semestres = {f["semestre"] for f in filas if f["anio"] == ultimo} - {None}
    return calcular(
        f"MGAP-DIEA, precio de la tierra: {tipo}",
        "anual",
        ((f["anio"], f["monto_usd"]) for f in filas),
        parcial=semestres != {1, 2} if semestres else None,
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.diea_tierra", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja el XLSX (sale a la red)")
    b.add_argument("tipo", choices=sorted(CABECERAS))
    b.add_argument("destino", type=Path)
    r = sub.add_parser("resumen", help="totales por año de un archivo, del país o de un departamento")
    r.add_argument("tipo", choices=sorted(CABECERAS))
    r.add_argument("archivo", type=Path)
    r.add_argument("departamento", nargs="?")
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.tipo, args.destino))
        return 0
    try:
        filas = leer(args.archivo, args.tipo)
        depto = None
        if args.departamento:
            depto = next((c for c, n in DEPARTAMENTOS.items() if n.lower() == args.departamento.lower()), None)
            if depto is None:
                raise TierraInvalido(
                    f"departamento {args.departamento!r}: los de la fuente son {sorted(DEPARTAMENTOS.values())}"
                )
    except TierraInvalido as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    for a in por_anio(filas, depto)[-12:]:
        print(
            a["anio"], a["contratos"], "contratos", a["hectareas"], "ha", a["precio_usd_ha"], "USD/ha", a["semestres"]
        )
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "diea_tierra",
    "tipo": "catalogo",
    "datasets": (DATASET_COMPRAVENTAS, DATASET_ARRENDAMIENTOS),
    "recurso": {
        DATASET_COMPRAVENTAS: NOMBRE_COMPRAVENTAS,
        DATASET_ARRENDAMIENTOS: NOMBRE_ARRENDAMIENTOS,
    },
    "medido": "2026-12-09",
    "trampa": (
        "El CSV de compraventas no trae el departamento y parte los decimales (coma); el semestre 999 es sin "
        "dato y se suma al año; una fila que falta no es un cero; solo operaciones de 10 o más hectáreas."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """Los arrendamientos por departamento y semestre: más de ochocientas filas; cero no es una fuente sana."""
    ruta = descargar("arrendamientos", d / "arrendamientos.xlsx")
    return {"ruta": ruta, **registro.forma(leer(ruta, "arrendamientos"))}
