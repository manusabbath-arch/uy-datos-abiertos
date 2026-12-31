"""Bandas horarias y costo de energía de UTE para un consumo horario, sin red.

La fuente (medida el 2026-12-31, hora de Montevideo)
---------------------------------------------------
- **Precios:** «Pliego Tarifario. Vigente desde el 01/01/2026», UTE, Gerencia Análisis Tarifario.
  PDF de 22 páginas, 806.060 bytes, sha256
  `74622052465a9a43915fc4ca0e4cb99d9df5596563cefd4fc53d094dd8ddfa44`; las tarifas residenciales
  están en la página 3. URL original:
  https://www.ute.com.uy/sites/default/files/docs/Pliego%20Tarifario%20Enero%202026.pdf
  La copia medida es la del archivo de Internet Archive (2026-10-29) porque ute.com.uy no respondió
  desde este entorno (timeout); el mismo texto se leyó con el extractor web el 2026-12-31. Los
  precios no incluyen IVA; el cargo fijo residencial está exento por Decreto 070/014 (Ley 19.197).
- **Feriados sin horario Punta:** «Feriados 2026» de la página Plan Inteligente Hogares de UTE,
  https://www.ute.com.uy/clientes/soluciones-para-el-hogar/planes-hogar/plan-inteligente-hogares?tab=8,
  leída el 2026-12-31. Son 15 fechas: 1/1, 6/1, 16 y 17/2, 2 y 3/4, 19/4, 1/5, 18/5, 19/6, 18/7,
  25/8, 12/10, 2/11 y 25/12.
- **Formato del archivo:** la exportación «Curva de Consumo» del portal de UTE (rango de fechas,
  período de 1 hora, Descargar), tal como la documenta ute-visualizer (MIT) el 2026-12-31:
  encabezado `Fecha Hora;Energia Activa Entrante kWh;Tipo de medida;Energia Reactiva - Q1 kVArh;Tipo
  de medida`, filas `DD-MM-AAAA HH:00:00;0,33;Real;0;Real`. **Sin medir**: no se pudo bajar un CSV
  real del portal desde este entorno; se usó el formato publicado.

Las trampas
-----------
1. **La lista de feriados de UTE no es la de feriados pagos ni la de laborables.** La ley tiene 5
   pagos (1/1, 1/5, 18/7, 25/8 y 25/12) y varios laborables; UTE publica 15 fechas en las que quita
   la punta y ahí entran 6/1, Carnaval, 2 y 3 de abril, 19/4, 18/5, 19/6, 12/10 y 2/11. Usar los 5
   pagos (como `ha-ute-usage`) o la lista completa de `uydatos.feriados` —que además marca los 7
   días de la Semana de Turismo— asigna punta de más o de menos.
2. **La ventana de Punta se elige entre tres.** El pliego da cuatro horas consecutivas dentro de
   17:00 a 23:00: empiezan a las 17, 18 o 19. UTE asigna 18–22 por defecto (página Plan Inteligente,
   leída el 2026-12-31). Otra ventana se rechaza; la elección se mantiene doce meses.
3. **El pliego no incluye IVA.** La energía lleva 22 %; el cargo fijo residencial está exento. El
   cargo fijo difiere entre TRS (324,9) y TRD/TRT (488,0), y hay cargo por potencia (83,2 $/kW) que
   este lector no calcula: un «costo» que solo sume energía puede cambiar el orden entre tarifas.
4. **Los bloques de la TRS son por período de facturación, no por mes calendario.** El CSV no trae
   el período: se agrupa por mes calendario, se declara en `supuestos`, y un mes incompleto se
   rechaza porque subestimaría el costo. La TRS no tiene horario punta: sus bandas son informativas.
5. **Horas repetidas y huecos.** Una hora repetida se rechaza (contaría dos veces). Un hueco se
   informa en `huecos` con `completo: false` y nunca se rellena con cero.
6. **Solo hay edición 2026 medida.** Una hora de 2025 o 2027 se rechaza: no se aplican los precios
   de 2026 a otro año.

El contrato
-----------
- CSV del portal: 5 columnas separadas por `;`, UTF-8 (BOM aceptado), fecha `DD-MM-AAAA HH:MM:SS`
  en hora exacta, kWh con coma decimal, finito y no negativo. La fecha y hora tiene que caer entre
  el 2026-01-01 00:00 y el 2026-12-31 23:00. Fila fuera de contrato: `UteInvalido`, que hereda de
  `uydatos.errores.DatosInvalidos`, con archivo, fila y valor. Encabezado distinto o fila con otra
  cantidad de columnas: se rechaza el archivo entero. Las columnas de reactiva y tipo de medida no
  se usan. Los kWh no tienen tope superior (sin medir); un valor enorme se rechaza cuando el costo
  deja de ser representable.
- `bandas()` devuelve kWh por banda redondeados a dos decimales. `costo()` devuelve `tarifa`,
  `nombre`, `edicion`, `punta_inicio`, `horas`, `desde`, `hasta`, `huecos`, `completo`,
  `bandas_kwh`, `precios_sin_iva`, `costo_energia_sin_iva`, `iva`, `costo_energia_con_iva`,
  `cargo_fijo_sin_iva`, `cargo_potencia_sin_iva`, `supuestos` y `nota`; TRD agrega
  `fuera_de_punta_kwh`. El IVA se aplica sobre la energía ya redondeada (`sin IVA + IVA = con IVA`).

Uso:
    python -m uydatos.ute costo consumo.csv trt
    python -m uydatos.ute costo consumo.csv trd --punta-inicio 19 --formato json
"""

from __future__ import annotations

import argparse
import csv
import math
import re
import sys
from collections.abc import Iterable, Mapping, Sequence
from datetime import date, datetime
from pathlib import Path
from typing import Any, Optional

from uydatos import errores, procedencia, registro, salida
from uydatos.errores import DatosInvalidos, legible

EDICION = "2026-01-01"
DESDE = date(2026, 1, 1)
HASTA = date(2026, 12, 31)
IVA = 0.22
PUNTA_INICIOS = (17, 18, 19)
PUNTA_INICIO_UTE = 18
VALLE_HASTA = 7  # horas Valle: de 00:00 a 07:00 (hora < 7)

URL_PLIEGO = "https://www.ute.com.uy/sites/default/files/docs/Pliego%20Tarifario%20Enero%202026.pdf"
URL_PLIEGO_COPIA = (
    "https://web.archive.org/web/20261029010916/https://www.ute.com.uy/sites/default/files/docs/"
    "Pliego%20Tarifario%20Enero%202026.pdf"
)
SHA256_PLIEGO = "74622052465a9a43915fc4ca0e4cb99d9df5596563cefd4fc53d094dd8ddfa44"
BYTES_PLIEGO = 806060
PAGINAS_PLIEGO = 22
URL_FERIADOS = "https://www.ute.com.uy/clientes/soluciones-para-el-hogar/planes-hogar/plan-inteligente-hogares?tab=8"
MEDIDO = "2026-12-31"

FUENTE = "UTE, Pliego Tarifario vigente desde el 01/01/2026 y Feriados 2026"
NOTA = (
    "Energía calculada con los precios del pliego sin IVA (IVA 22 % sobre la energía; cargo fijo exento por "
    "Decreto 070/014). No suma cargo fijo, cargo por potencia, potencia excedentaria, mora ni bonificaciones, "
    "y no es una factura oficial de UTE."
)

COLUMNAS_CSV = [
    "Fecha Hora",
    "Energia Activa Entrante kWh",
    "Tipo de medida",
    "Energia Reactiva - Q1 kVArh",
    "Tipo de medida",
]

# Precios del pliego 2026, sin IVA, en $ por kWh (o $ por mes / $ por kW), tal como están en la página 3.
TARIFAS: dict[str, dict[str, Any]] = {
    "TRS": {
        "nombre": "Tarifa Residencial Simple",
        "bloques": (6.744, 8.452, 10.539),
        "cargo_fijo": 324.9,
        "cargo_potencia": 83.2,
    },
    "TRD": {
        "nombre": "Tarifa Residencial Doble Horario",
        "energia": {"punta": 12.034, "fuera_de_punta": 4.771},
        "cargo_fijo": 488.0,
        "cargo_potencia": 83.2,
    },
    "TRT": {
        "nombre": "Tarifa Residencial Triple Horario",
        "energia": {"punta": 12.034, "llano": 5.172, "valle": 2.443},
        "cargo_fijo": 488.0,
        "cargo_potencia": 83.2,
    },
}

# Las 15 fechas de «Feriados 2026» de UTE (días en que se elimina el horario Punta).
FERIADOS: dict[date, str] = {
    date(2026, 1, 1): "Año Nuevo",
    date(2026, 1, 6): "Día de Reyes",
    date(2026, 2, 16): "Carnaval",
    date(2026, 2, 17): "Carnaval",
    date(2026, 4, 2): "Semana de Turismo",
    date(2026, 4, 3): "Semana de Turismo",
    date(2026, 4, 19): "Desembarco de los Treinta y Tres Orientales",
    date(2026, 5, 1): "Día de los Trabajadores",
    date(2026, 5, 18): "Batalla de Las Piedras",
    date(2026, 6, 19): "Natalicio de Artigas",
    date(2026, 7, 18): "Jura de la Constitución",
    date(2026, 8, 25): "Declaratoria de la Independencia",
    date(2026, 10, 12): "12 de octubre",
    date(2026, 11, 2): "Día de los Difuntos",
    date(2026, 12, 25): "Navidad",
}

COLUMNAS = {
    "tarifa": "str",
    "punta_inicio": "int",
    "horas": "int",
    "huecos": "int",
    "desde": "datetime",
    "hasta": "datetime",
    "punta_kwh": "float",
    "llano_kwh": "float",
    "valle_kwh": "float",
    "costo_energia_sin_iva": "float",
    "iva": "float",
    "costo_energia_con_iva": "float",
    "cargo_fijo_sin_iva": "float",
}

_FECHA = "%d-%m-%Y %H:%M:%S"
_KWH = re.compile(r"-?[0-9]+(?:,[0-9]+)?")


class UteInvalido(DatosInvalidos):
    """El archivo o el pedido no cumplen el contrato de UTE."""


def _inicio_valido(punta_inicio: object) -> int:
    if isinstance(punta_inicio, bool) or not isinstance(punta_inicio, int) or punta_inicio not in PUNTA_INICIOS:
        raise ValueError(
            f"punta_inicio {punta_inicio!r}: las horas Punta son cuatro horas consecutivas y en el pliego 2026 "
            f"solo pueden empezar a las {PUNTA_INICIOS}"
        )
    return punta_inicio


def _fecha(texto: str, ruta: Path, fila: int) -> datetime:
    try:
        momento = datetime.strptime(texto, _FECHA)
    except ValueError:
        raise UteInvalido(f"{ruta} fila {fila}: fecha y hora ilegible {texto!r}") from None
    if momento.minute or momento.second or momento.microsecond:
        raise UteInvalido(f"{ruta} fila {fila}: fecha y hora {texto!r} no cae en la hora exacta")
    return momento


def _kwh(texto: str, ruta: Path, fila: int) -> float:
    if not _KWH.fullmatch(texto):
        raise UteInvalido(f"{ruta} fila {fila}: energía ilegible {texto!r}")
    try:
        valor = float(texto.replace(",", "."))
    except (ValueError, OverflowError):
        raise UteInvalido(f"{ruta} fila {fila}: energía ilegible {texto!r}") from None
    if not math.isfinite(valor):
        raise UteInvalido(f"{ruta} fila {fila}: energía no finita {texto!r}")
    if valor < 0:
        raise UteInvalido(f"{ruta} fila {fila}: energía negativa {texto!r}")
    return valor


def leer_horas(ruta: Path) -> list[dict]:
    """Lee el CSV horario del portal de UTE: una fila por hora, ordenadas por `fecha_hora`.

    Devuelve `[{"fecha_hora": datetime, "kwh": float}, ...]`. El encabezado tiene que ser el del
    portal y cada fila tiene que traer 5 columnas; las de reactiva y tipo de medida se ignoran.
    Las horas repetidas, ilegibles o fuera de contrato se rechazan con `UteInvalido`.
    """
    ruta = Path(ruta)
    if not ruta.is_file():
        raise UteInvalido(f"{ruta}: el archivo no está en el disco")
    filas: list[dict] = []
    vistos: dict[datetime, int] = {}
    with legible(UteInvalido, ruta), ruta.open(encoding="utf-8-sig", newline="") as f:
        lector = csv.reader(f, delimiter=";")
        try:
            encabezado = [c.replace("\ufeff", "").strip() for c in next(lector)]
        except StopIteration:
            raise UteInvalido(f"{ruta}: archivo vacío") from None
        if encabezado != COLUMNAS_CSV:
            raise UteInvalido(f"{ruta}: columnas inesperadas {encabezado}, se esperaban {COLUMNAS_CSV}")
        for n, campos in enumerate(lector, start=2):
            if not any(c.strip() for c in campos):
                continue
            if len(campos) != len(COLUMNAS_CSV):
                raise UteInvalido(f"{ruta} fila {n}: {len(campos)} columnas, se esperaban {len(COLUMNAS_CSV)}")
            momento = _fecha(campos[0].strip(), ruta, n)
            if momento in vistos:
                raise UteInvalido(
                    f"{ruta} fila {n}: la hora {momento.isoformat()} ya estaba en la fila {vistos[momento]}"
                )
            vistos[momento] = n
            filas.append({"fecha_hora": momento, "kwh": _kwh(campos[1].strip(), ruta, n)})
    if not filas:
        raise UteInvalido(f"{ruta}: sin filas de datos")
    return sorted(filas, key=lambda h: h["fecha_hora"])


def banda(fecha_hora: datetime, punta_inicio: int = PUNTA_INICIO_UTE) -> str:
    """La banda de una hora en hora local de Uruguay: `punta`, `llano` o `valle`.

    `valle` es de 00:00 a 07:00; `punta` son cuatro horas en días hábiles (lunes a viernes que no
    estén en la lista de feriados de UTE 2026) empezando en `punta_inicio` (17, 18 o 19); `llano`,
    el resto. En sábados, domingos y feriados de UTE no hay punta. Una fecha con zona horaria se
    rechaza: la fuente viene en hora local y no se convierte.
    """
    _inicio_valido(punta_inicio)
    if not isinstance(fecha_hora, datetime):
        raise ValueError(f"fecha_hora {fecha_hora!r}: se espera un datetime")
    if fecha_hora.tzinfo is not None:
        raise ValueError("fecha_hora con zona horaria: el CSV de UTE viene en hora local de Uruguay (UTC-3)")
    if fecha_hora.year != DESDE.year:
        raise UteInvalido(f"año {fecha_hora.year}: sin lista de feriados UTE medida (solo 2026); ver {URL_FERIADOS}")
    if fecha_hora.hour < VALLE_HASTA:
        return "valle"
    if (
        fecha_hora.weekday() < 5
        and fecha_hora.date() not in FERIADOS
        and punta_inicio <= fecha_hora.hour < punta_inicio + 4
    ):
        return "punta"
    return "llano"


def _validar_horas(horas: Iterable[Mapping[str, Any]]) -> list[dict]:
    """Las filas de consumo, ordenadas y validadas; una hora repetida o fuera de contrato se rechaza."""
    filas: list[dict] = []
    for i, h in enumerate(horas, 1):
        if not isinstance(h, Mapping) or "fecha_hora" not in h or "kwh" not in h:
            raise UteInvalido(f"hora {i}: se espera {{'fecha_hora': datetime, 'kwh': float}}")
        momento, kwh = h["fecha_hora"], h["kwh"]
        if not isinstance(momento, datetime) or momento.tzinfo is not None:
            raise UteInvalido(
                f"hora {i}: fecha_hora tiene que ser un datetime sin zona horaria (hora local de Uruguay)"
            )
        if momento.minute or momento.second or momento.microsecond:
            raise UteInvalido(f"hora {i}: fecha_hora {momento.isoformat()} no cae en la hora exacta")
        if isinstance(kwh, bool) or not isinstance(kwh, (int, float)) or not math.isfinite(float(kwh)):
            raise UteInvalido(f"hora {i}: kwh no es un número finito ({kwh!r})")
        if kwh < 0:
            raise UteInvalido(f"hora {i}: kwh negativo ({kwh!r})")
        filas.append({"fecha_hora": momento, "kwh": float(kwh)})
    if not filas:
        raise UteInvalido("no hay horas: la lista de consumo está vacía")
    filas.sort(key=lambda h: h["fecha_hora"])
    for a, b in zip(filas, filas[1:]):
        if a["fecha_hora"] == b["fecha_hora"]:
            raise UteInvalido(f"la hora {a['fecha_hora'].isoformat()} está repetida")
    return filas


def _verificar_edicion(filas: list[dict]) -> None:
    fuera = [h["fecha_hora"] for h in filas if not DESDE <= h["fecha_hora"].date() <= HASTA]
    if fuera:
        raise UteInvalido(
            f"hay horas fuera de la edición medida ({DESDE} a {HASTA}): la primera es {fuera[0].isoformat()}; "
            "no se aplican los precios de 2026 a otro año"
        )


def bandas(horas: Iterable[Mapping[str, Any]], punta_inicio: int = PUNTA_INICIO_UTE) -> dict[str, float]:
    """Los kWh de cada banda (`punta`, `llano`, `valle`), redondeados a dos decimales.

    `horas` es lo que devuelve `leer_horas()` o una lista de `{"fecha_hora": datetime, "kwh": float}`.
    Solo hay edición 2026 medida: una hora de otro año se rechaza.
    """
    _inicio_valido(punta_inicio)
    filas = _validar_horas(horas)
    _verificar_edicion(filas)
    total = {"punta": 0.0, "llano": 0.0, "valle": 0.0}
    for h in filas:
        total[banda(h["fecha_hora"], punta_inicio)] += h["kwh"]
    for nombre, valor in total.items():
        if not math.isfinite(valor):
            raise UteInvalido(f"la suma de {nombre} no es representable (kWh demasiado grandes)")
    return {k: round(v, 2) for k, v in total.items()}


def _costo_trs(filas: list[dict], bloques: tuple[float, float, float]) -> float:
    """Costo de energía de la TRS: bloques 1–100, 101–600 y 601+ por mes calendario completo."""
    por_mes: dict[str, list[dict]] = {}
    for h in filas:
        por_mes.setdefault(f"{h['fecha_hora']:%Y-%m}", []).append(h)
    total = 0.0
    for mes, horas in sorted(por_mes.items()):
        anio, m = (int(x) for x in mes.split("-"))
        primero = datetime(anio, m, 1)
        siguiente = datetime(anio + (m == 12), m % 12 + 1, 1)
        esperadas = int((siguiente - primero).total_seconds() // 3600)
        if len(horas) != esperadas:
            raise UteInvalido(
                f"TRS: {mes} está incompleto ({len(horas)} de {esperadas} horas); los bloques se aplican por mes "
                "calendario y un mes incompleto subestima el costo. Usá TRD o TRT, o un archivo con meses completos"
            )
        kwh = sum(h["kwh"] for h in horas)
        e1 = min(kwh, 100.0)
        e2 = min(max(kwh - 100.0, 0.0), 500.0)
        e3 = max(kwh - 600.0, 0.0)
        total += e1 * bloques[0] + e2 * bloques[1] + e3 * bloques[2]
    return total


def costo(horas: Iterable[Mapping[str, Any]], tarifa: str, punta_inicio: int = PUNTA_INICIO_UTE) -> dict:
    """El costo de energía (sin y con IVA) de un consumo horario para TRS, TRD o TRT.

    La tarifa no distingue mayúsculas. Para TRS los bloques van por mes calendario completo (se
    declara en `supuestos`); para TRD y TRT las bandas salen de `banda()`. Los huecos se informan
    en `huecos` y `completo`; no se rellenan. El cargo fijo y el cargo por potencia se devuelven
    como datos del pliego, pero no se suman (ver `nota`).
    """
    _inicio_valido(punta_inicio)
    nombre_tarifa = tarifa.strip().upper() if isinstance(tarifa, str) else tarifa
    if nombre_tarifa not in TARIFAS:
        raise ValueError(f"tarifa {tarifa!r}: hay {', '.join(TARIFAS)}")
    filas = _validar_horas(horas)
    _verificar_edicion(filas)
    tabla = TARIFAS[nombre_tarifa]
    b = bandas(filas, punta_inicio)
    inicio, fin = filas[0]["fecha_hora"], filas[-1]["fecha_hora"]
    huecos = int((fin - inicio).total_seconds() // 3600) + 1 - len(filas)
    supuestos: list[str] = []
    extra: dict[str, Any]
    if nombre_tarifa == "TRS":
        bruto = _costo_trs(filas, tabla["bloques"])
        precios = {f"bloque_{i}": p for i, p in enumerate(tabla["bloques"], 1)}
        supuestos.append(
            "TRS: bloques mensuales (1 a 100, 101 a 600 y 601 kWh en adelante) por mes calendario; "
            "el período de facturación de UTE no viene en el CSV"
        )
        extra = {}
    elif nombre_tarifa == "TRD":
        fuera = round(b["llano"] + b["valle"], 2)
        bruto = b["punta"] * tabla["energia"]["punta"] + fuera * tabla["energia"]["fuera_de_punta"]
        precios = dict(tabla["energia"])
        extra = {"fuera_de_punta_kwh": fuera}
    else:  # TRT
        bruto = (
            b["punta"] * tabla["energia"]["punta"]
            + b["llano"] * tabla["energia"]["llano"]
            + b["valle"] * tabla["energia"]["valle"]
        )
        precios = dict(tabla["energia"])
        extra = {}
    if not math.isfinite(bruto):
        raise UteInvalido("el costo no es representable (kWh demasiado grandes)")
    sin_iva = round(bruto, 2)
    con_iva = round(sin_iva * (1 + IVA), 2)
    return {
        "tarifa": nombre_tarifa,
        "nombre": tabla["nombre"],
        "edicion": EDICION,
        "punta_inicio": punta_inicio,
        "horas": len(filas),
        "desde": inicio,
        "hasta": fin,
        "huecos": huecos,
        "completo": huecos == 0,
        "bandas_kwh": b,
        **extra,
        "precios_sin_iva": precios,
        "costo_energia_sin_iva": sin_iva,
        "iva": round(con_iva - sin_iva, 2),
        "costo_energia_con_iva": con_iva,
        "cargo_fijo_sin_iva": tabla["cargo_fijo"],
        "cargo_potencia_sin_iva": tabla["cargo_potencia"],
        "supuestos": supuestos,
        "nota": NOTA,
    }


def _sello(horas: int) -> procedencia.Sello:
    base = procedencia.sello(FUENTE, url=URL_PLIEGO, filas=horas, bajado=datetime(2026, 12, 31))
    base = {**base, "sha256": SHA256_PLIEGO, "bytes": BYTES_PLIEGO}
    return procedencia.transformado(
        base, "bandas y costo de energía calculados con el pliego 2026 y los feriados UTE 2026"
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.ute", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    c = sub.add_parser("costo", help="bandas horarias y costo de energía de un CSV del portal de UTE")
    c.add_argument("archivo", type=Path)
    c.add_argument("tarifa", type=str.upper, choices=("TRS", "TRD", "TRT"))
    c.add_argument("--punta-inicio", type=int, choices=PUNTA_INICIOS, default=PUNTA_INICIO_UTE)
    salida.opciones(c)
    args = ap.parse_args(argv)
    en_tabla = salida.pide_tabla(c, args)
    try:
        r = costo(leer_horas(args.archivo), args.tarifa, args.punta_inicio)
    except (DatosInvalidos, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    if en_tabla:
        fila = {
            "tarifa": r["tarifa"],
            "punta_inicio": r["punta_inicio"],
            "horas": r["horas"],
            "huecos": r["huecos"],
            "desde": r["desde"],
            "hasta": r["hasta"],
            "punta_kwh": r["bandas_kwh"]["punta"],
            "llano_kwh": r["bandas_kwh"]["llano"],
            "valle_kwh": r["bandas_kwh"]["valle"],
            "costo_energia_sin_iva": r["costo_energia_sin_iva"],
            "iva": r["iva"],
            "costo_energia_con_iva": r["costo_energia_con_iva"],
            "cargo_fijo_sin_iva": r["cargo_fijo_sin_iva"],
        }
        salida.emitir(args, salida.tabla([fila], COLUMNAS), _sello(r["horas"]), lector="ute")
        return 0
    print(f"{r['desde']:%Y-%m-%d %H:%M} a {r['hasta']:%Y-%m-%d %H:%M} · {r['horas']} horas · {r['huecos']} huecos")
    print(f"{r['tarifa']} · {r['nombre']} · punta {r['punta_inicio']}–{r['punta_inicio'] + 4}")
    b = r["bandas_kwh"]
    print(f"kWh por banda: punta {b['punta']:.2f} · llano {b['llano']:.2f} · valle {b['valle']:.2f}")
    if "fuera_de_punta_kwh" in r:
        print(f"kWh fuera de punta: {r['fuera_de_punta_kwh']:.2f}")
    print(f"energía sin IVA: $ {r['costo_energia_sin_iva']:.2f}")
    print(f"IVA 22 %: $ {r['iva']:.2f}")
    print(f"energía con IVA: $ {r['costo_energia_con_iva']:.2f}")
    print(f"cargo fijo mensual (exento de IVA, no sumado): $ {r['cargo_fijo_sin_iva']:.2f}")
    print(f"cargo por potencia contratada (no calculado): $ {r['cargo_potencia_sin_iva']:.2f}/kW")
    for s in r["supuestos"]:
        print(f"supuesto: {s}")
    print(r["nota"])
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "ute",
    "tipo": "offline",
    "datasets": (),
    "recurso": None,
    "medido": MEDIDO,
    "trampa": (
        "Los feriados sin punta son los 15 días que publica UTE (incluye los laborables), no los 5 pagos; "
        "la punta se elige entre 17–21, 18–22 y 19–23 y el pliego no incluye IVA."
    ),
}

SIN_VERIFICAR = "no baja una fuente: calcula con el pliego y los feriados UTE medidos el 2026-12-31"
