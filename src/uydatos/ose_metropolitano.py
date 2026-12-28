"""Conductividad, cloruros y sodio del agua del Sistema Metropolitano de OSE, día por día desde 2023.

**La conductividad se mide; los cloruros y el sodio se estiman** a partir de ella, y OSE lo dice en la ficha:
«corresponden a estimaciones y no a mediciones directas». Los campos lo llevan en el nombre
(`conductividad_medida_4lb`, `sodio_estimado_4lb`): un sodio de este lector no es un análisis de agua.

## 1. La fuente

Dataset `ose-cloruros-y-sodio-en-agua-potable-sistema-metropolitano` del catálogo nacional, licencia `odc-uy`,
cosechado del CKAN de OSE. Frecuencia diaria. El recurso se elige por su nombre, no por una URL fija. Los puntos son
4LB, 5LB y 6LB; **ni la ficha ni el metadato explican qué son**.

## 2. La medición (28/12/2026, 06:20, hora de Montevideo)

`cond_clo_sod_prom_diario.csv`: 61.876 bytes, 1.438 líneas (1.437 días), sha256
`8a32b58ab4b034998499f5f059380627e8acd2405dfb841804f825d44e31679`. ASCII, CRLF, `;`, encabezado entre comillas, fechas
`AAAA/MM/DD` y enteros. Del 2023-01-01 al 2026-12-23, en orden y sin repetidas. Faltan 16 días: 14 de 2023 y 2 de 2024.

## 3. Las trampas

1. **Hay sodios negativos publicados: 9 valores.** La correlación da negativo por debajo de unos 143 µS/cm. Un sodio
   negativo no existe: se devuelve `None` y queda en `sodio_negativo` con lo publicado y su conductividad.
2. **Entre el 2026-01-01 y el 2026-04-02 los cloruros publicados no salen de la fórmula de la ficha** (214 valores en 76
   días), y del 2026-01-01 al 2026-02-24 tampoco el sodio (165 en 55 días). El 2026-01-04 en 6LB, con 738 µS/cm, se
   publicaron 39 mg/L de cloruros y la fórmula da 88. La ficha no lo explica. El lector devuelve lo publicado y lo
   lista en `fuera_de_formula`: comparar ese verano con otro exige mirar la conductividad.
3. **Recalcular los cloruros altos no da el número publicado**: a 3.418 µS/cm la fórmula da 1.091 y OSE publica 970. Los
   coeficientes de la ficha tienen dos cifras y ese redondeo alcanza para explicarlo. Por eso la tolerancia se calcula
   con el error de cada coeficiente y no se elige a ojo.
4. **La conductividad de 6LB es 7 µS/cm el 2026-11-15 y el 16**, entre 391 el día anterior y 467 el siguiente. Parece un
   sensor fuera de servicio, pero la fuente no lo dice: se devuelve y se ve en los extremos del resumen.
5. **Un día que falta no es un día sin sal**: `saltos` los lista y no se completan.

## 4. El contrato

Rangos amplios: conductividad de 0 a 60.000 µS/cm (el agua de mar ronda 50.000), cloruros y sodio hasta 30.000 mg/L.
El sodio se acepta hasta -23, que es lo mínimo que puede dar la correlación, para poder contarlo. Rechaza con
`OseMetropolitanoInvalido` columnas distintas, una fila sin fecha o con otro ancho, una fecha ilegible o repetida, un
número que no es entero y un valor fuera de rango. No hay celdas vacías en lo medido; una vacía se lee como `None`.

    python -m uydatos.ose_metropolitano bajar datos/ose_metropolitano.csv
    python -m uydatos.ose_metropolitano ultimo datos/ose_metropolitano.csv
    python -m uydatos.ose_metropolitano resumen datos/ose_metropolitano.csv
    python -m uydatos.ose_metropolitano ver datos/ose_metropolitano.csv --desde 2023-05-01 --formato csv
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from datetime import date
from pathlib import Path
from typing import Optional, Sequence

from uydatos import catalogo, errores, procedencia, red, registro, salida
from uydatos.errores import DatosInvalidos

DATASET = "ose-cloruros-y-sodio-en-agua-potable-sistema-metropolitano"
RECURSO = "Conductividad y concentraciones estimadas"  # el principio del nombre del recurso
PUNTOS = ("4LB", "5LB", "6LB")

# columna de la fuente -> (parámetro, punto, campo, unidad, mínimo, máximo)
_COLUMNAS: dict[str, tuple[str, str, str, str, int, int]] = {}
for _p in PUNTOS:
    _COLUMNAS[f"C_PROM_{_p}"] = ("conductividad", _p, f"conductividad_medida_{_p.lower()}", "µS/cm", 0, 60_000)
for _p in PUNTOS:
    _COLUMNAS[f"CL_{_p}"] = ("cloruros", _p, f"cloruros_estimados_{_p.lower()}", "mg/L", 0, 30_000)
    _COLUMNAS[f"NA_{_p}"] = ("sodio", _p, f"sodio_estimado_{_p.lower()}", "mg/L", -23, 30_000)

UNIDADES = {campo: unidad for _, _, campo, unidad, _, _ in _COLUMNAS.values()}

# Las correlaciones de la ficha: (coeficiente, media unidad de su última cifra, potencia de la conductividad).
_CLORUROS_HASTA_750 = ((0.1074, 0.00005, 1), (-3.3e-4, 0.05e-4, 2), (4.7e-7, 0.05e-7, 3))
_CLORUROS_DESDE_750 = ((-4.8e-2, 0.05e-2, 1), (2.9e-4, 0.05e-4, 2), (-9.1e-8, 0.05e-8, 3), (1.1e-11, 0.05e-11, 4))
_SODIO = ((0.155177, 0.0000005, 1), (-22.260465, 0.0000005, 0))

_FECHA = re.compile(r"[0-9]{4}/[0-9]{2}/[0-9]{2}")
_ENTERO = re.compile(r"-?[0-9]{1,9}")


class OseMetropolitanoInvalido(DatosInvalidos):
    """El archivo de conductividad, cloruros y sodio de OSE no tiene la forma medida."""


def _estimar(terminos: tuple, c: float) -> tuple[float, float]:
    """El valor y cuánto puede apartarse lo publicado por redondeos: el de cada coeficiente, el de la
    conductividad (un entero) y el del resultado (otro entero)."""
    valor = sum(k * c**n for k, _, n in terminos)
    pendiente = sum(k * n * c ** (n - 1) for k, _, n in terminos if n)
    return valor, 0.5 + abs(pendiente) * 0.5 + sum(e * c**n for _, e, n in terminos)


def estimar_cloruros(conductividad: float) -> tuple[float, float]:
    """Cloruros (mg/L) con la correlación de la ficha de OSE, y la tolerancia por redondeo."""
    return _estimar(_CLORUROS_HASTA_750 if conductividad <= 750 else _CLORUROS_DESDE_750, conductividad)


def estimar_sodio(conductividad: float) -> tuple[float, float]:
    """Sodio (mg/L) con la correlación de la ficha de OSE, y la tolerancia por redondeo. Puede dar negativo."""
    return _estimar(_SODIO, conductividad)


def _fecha(texto: str, donde: str) -> date:
    if not texto:
        raise OseMetropolitanoInvalido(f"{donde}: fila sin fecha")
    if not _FECHA.fullmatch(texto):
        raise OseMetropolitanoInvalido(f"{donde}: fecha ilegible {texto!r}, se espera AAAA/MM/DD")
    try:
        return date(*map(int, texto.split("/")))
    except ValueError:
        raise OseMetropolitanoInvalido(f"{donde}: fecha imposible {texto!r}") from None


def _valor(texto: str, donde: str, columna: str) -> Optional[int]:
    if not texto:
        return None
    if not _ENTERO.fullmatch(texto):
        raise OseMetropolitanoInvalido(f"{donde}: {columna}={texto!r} no es un entero")
    v = int(texto)
    *_, minimo, maximo = _COLUMNAS[columna]
    if not minimo <= v <= maximo:
        raise OseMetropolitanoInvalido(f"{donde}: {columna}={v} fuera de rango {minimo}..{maximo}")
    return v


@errores.lectura(OseMetropolitanoInvalido)
def leer(ruta: Path) -> dict:
    """La serie diaria y lo que hay que saber antes de usarla.

    `filas` (por fecha) trae `fecha` y, para 4LB, 5LB y 6LB, `conductividad_medida_*`, `cloruros_estimados_*` y
    `sodio_estimado_*` (`int | None`); `unidades` declara la unidad de cada campo. Además:

    - `sodio_negativo`: los sodios negativos publicados, que en `filas` son `None`;
    - `fuera_de_formula`: estimaciones publicadas que no salen de la fórmula de la ficha, ni con la tolerancia
      por redondeo. En `filas` está lo publicado, sin corregir;
    - `saltos`: los huecos de fecha, con cuántos días faltan;
    - `sin_dato`: celdas vacías por campo.
    """
    ruta = Path(ruta)
    esperadas = ["FECHA", *_COLUMNAS]
    filas: list[dict] = []
    vistas: set[date] = set()
    negativos, fuera = [], []
    sin_dato = dict.fromkeys(UNIDADES, 0)
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        lector = csv.reader(f, delimiter=";")
        encabezado = [c.strip() for c in next(lector, [])]
        if encabezado != esperadas:
            raise OseMetropolitanoInvalido(f"{ruta.name}: columnas inesperadas {encabezado}, se esperaban {esperadas}")
        for n, celdas in enumerate(lector, start=2):
            if not celdas:
                continue
            donde = f"{ruta.name} fila {n}"
            if len(celdas) != len(esperadas):
                raise OseMetropolitanoInvalido(f"{donde}: {len(celdas)} columnas, se esperaban {len(esperadas)}")
            fecha = _fecha(celdas[0].strip(), donde)
            if fecha in vistas:
                raise OseMetropolitanoInvalido(f"{donde}: fecha repetida {fecha}")
            vistas.add(fecha)
            fila: dict = {"fecha": fecha}
            medida: dict[str, Optional[int]] = {}  # la conductividad de cada punto: sus columnas vienen primero
            for columna, texto in zip(_COLUMNAS, celdas[1:]):
                parametro, punto, campo, *_ = _COLUMNAS[columna]
                v = _valor(texto.strip(), donde, columna)
                sin_dato[campo] += v is None
                if parametro == "conductividad":
                    medida[punto] = v
                elif v is not None:
                    c = medida[punto]
                    if c is not None:
                        esperado, tolerancia = (estimar_cloruros if parametro == "cloruros" else estimar_sodio)(c)
                        if abs(v - esperado) > tolerancia:
                            fuera.append(
                                {
                                    "fecha": fecha,
                                    "punto": punto,
                                    "parametro": parametro,
                                    "conductividad": c,
                                    "publicado": v,
                                    "recalculado": round(esperado, 1),
                                }
                            )
                    if parametro == "sodio" and v < 0:
                        negativos.append({"fecha": fecha, "punto": punto, "publicado": v, "conductividad": c})
                        v = None
                fila[campo] = v
            filas.append(fila)
    if not filas:
        raise OseMetropolitanoInvalido(f"{ruta.name}: archivo sin filas de datos")
    filas.sort(key=lambda x: x["fecha"])
    saltos = [
        {"desde": a["fecha"], "hasta": b["fecha"], "dias": (b["fecha"] - a["fecha"]).days - 1}
        for a, b in zip(filas, filas[1:])
        if (b["fecha"] - a["fecha"]).days > 1
    ]
    return {
        "filas": filas,
        "unidades": dict(UNIDADES),
        "desde": filas[0]["fecha"],
        "hasta": filas[-1]["fecha"],
        "saltos": saltos,
        "sin_dato": sin_dato,
        "sodio_negativo": negativos,
        "fuera_de_formula": fuera,
    }


def entre(filas: list[dict], desde: Optional[date] = None, hasta: Optional[date] = None) -> list[dict]:
    """Lo que tenga `fecha` entre `desde` y `hasta`, incluidos. Un rango al revés se rechaza."""
    if desde and hasta and desde > hasta:
        raise OseMetropolitanoInvalido(f"rango al revés: {desde} es posterior a {hasta}")
    return [f for f in filas if (not desde or f["fecha"] >= desde) and (not hasta or f["fecha"] <= hasta)]


def extremos(filas: list[dict]) -> dict[str, dict]:
    """Mínimo y máximo de cada campo, con su fecha: ahí se ven los 7 µS/cm de noviembre de 2026."""
    r = {}
    for campo in UNIDADES:
        con_valor = [f for f in filas if f[campo] is not None]
        if con_valor:
            menor, mayor = (g(con_valor, key=lambda f: f[campo]) for g in (min, max))
            r[campo] = {
                "min": menor[campo],
                "min_fecha": menor["fecha"],
                "max": mayor[campo],
                "max_fecha": mayor["fecha"],
            }
    return r


def recurso_vigente() -> dict:
    """El recurso de datos según el catálogo (no el de metadatos). **Sale a la red.**"""
    recursos = catalogo.accion("package_show", id=DATASET).get("resources") or []
    candidatos = [
        r for r in recursos if (r.get("format") or "").upper() == "CSV" and (r.get("name") or "").startswith(RECURSO)
    ]
    if len(candidatos) != 1:
        raise OseMetropolitanoInvalido(
            f"{DATASET}: {len(candidatos)} CSV cuyo nombre empieza con {RECURSO!r}, se esperaba 1; "
            f"los recursos son {[r.get('name') for r in recursos]}"
        )
    return candidatos[0]


def descargar(destino: Path) -> Path:
    """Baja el CSV de datos. **Sale a la red.**"""
    return red.bajar(recurso_vigente()["url"], Path(destino))


def origen() -> dict:
    """Quién publica el dataset y bajo qué licencia, para `sello(..., origen=origen())`. **Sale a la red.**"""
    return catalogo.origen(DATASET)


def sello(
    ruta: Path, *, url: Optional[str] = None, filas: Optional[int] = None, origen: Optional[dict] = None
) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256 y filas."""
    fuente = "OSE, conductividad medida y cloruros y sodio estimados del Sistema Metropolitano"
    return procedencia.sello(fuente, ruta=Path(ruta), url=url, filas=filas, **(origen or {}))


def _nombre(campo: str) -> str:
    """`sodio_estimado_4lb` -> `sodio estimado 4LB (mg/L)`: el nombre de la serie dice si se midió."""
    texto, punto = campo.replace("_", " ").rsplit(" ", 1)
    return f"{texto} {punto.upper()} ({UNIDADES[campo]})"


def _linea(f: dict) -> str:
    def v(campo: str) -> str:
        return "sin dato" if f[campo] is None else str(f[campo])

    puntos = (
        f"  {p}: conductividad medida {v(f'conductividad_medida_{p.lower()}')} µS/cm · "
        f"cloruros estimados {v(f'cloruros_estimados_{p.lower()}')} mg/L · "
        f"sodio estimado {v(f'sodio_estimado_{p.lower()}')} mg/L"
        for p in PUNTOS
    )
    return "\n".join([f["fecha"].isoformat(), *puntos])


def _avisos(d: dict, desde: Optional[date] = None, hasta: Optional[date] = None) -> list[str]:
    avisos = []
    negativos, fuera = entre(d["sodio_negativo"], desde, hasta), entre(d["fuera_de_formula"], desde, hasta)
    if negativos:
        avisos.append(f"{len(negativos)} con sodio negativo en la fuente: salen sin dato")
    if fuera:
        avisos.append(
            f"{len(fuera)} estimaciones no salen de la fórmula publicada ({fuera[0]['fecha']} a {fuera[-1]['fecha']}): "
            "salen como las publicó OSE"
        )
    return avisos


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.ose_metropolitano", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la serie vigente")
    b.add_argument("destino", type=Path)
    for orden, ayuda in (("ultimo", "el último día publicado"), ("resumen", "cobertura, extremos y avisos")):
        sub.add_parser(orden, help=ayuda).add_argument("archivo", type=Path)
    ver = sub.add_parser("ver", help="los días de un período")
    ver.add_argument("archivo", type=Path)
    ver.add_argument("--desde", type=date.fromisoformat)
    ver.add_argument("--hasta", type=date.fromisoformat)
    salida.opciones(ver)
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(f"bajado {descargar(args.destino)}")
        return 0
    en_tabla = args.orden == "ver" and salida.pide_tabla(ver, args)
    d = leer(args.archivo)
    if args.orden == "ver":
        filas = entre(d["filas"], args.desde, args.hasta)
        if not filas:
            raise OseMetropolitanoInvalido(f"sin días en ese período; hay de {d['desde']} a {d['hasta']}")
        for aviso in _avisos(d, args.desde, args.hasta):
            print(aviso, file=sys.stderr)
        if en_tabla:
            t = salida.series({_nombre(c): {f["fecha"]: f[c] for f in filas} for c in UNIDADES})
            salida.emitir(args, t, sello(args.archivo, filas=len(d["filas"])), lector="ose_metropolitano")
        else:
            print("\n".join(map(_linea, filas)))
        return 0
    if args.orden == "ultimo":
        print(_linea(d["filas"][-1]))
        return 0
    faltan = sum(s["dias"] for s in d["saltos"])
    print(f"{len(d['filas'])} días, {d['desde']} a {d['hasta']}; faltan {faltan} días en {len(d['saltos'])} huecos")
    for campo, e in extremos(d["filas"]).items():
        print(f"  {_nombre(campo)}: {e['min']} ({e['min_fecha']}) a {e['max']} ({e['max_fecha']})")
    for aviso in _avisos(d):
        print(aviso)
    return 0


REGISTRO: registro.Fuente = {
    "lector": "ose_metropolitano",
    "tipo": "catalogo",
    "datasets": (DATASET,),
    "recurso": None,
    "medido": "2026-12-28",
    "trampa": (
        "La conductividad se mide; los cloruros y el sodio se estiman con ella. Hay sodios negativos publicados, "
        "y entre enero y abril de 2026 las estimaciones no salen de la fórmula de la ficha."
    ),
}


def verificar_fuente(d: Path) -> dict:
    ruta = descargar(d / "ose_metropolitano.csv")
    return {"ruta": ruta, **registro.forma(leer(ruta)["filas"])}


if __name__ == "__main__":
    sys.exit(errores.correr(main))
