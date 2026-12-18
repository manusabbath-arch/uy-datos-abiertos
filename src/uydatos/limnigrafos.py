"""Nivel de agua medido por los limnígrafos de la Intendencia de Montevideo (dos estaciones).

## 1. La fuente

Dataset `intendencia-montevideo-limnigrafo` del catálogo nacional («Datos de niveles de agua medidos con
limnígrafos desde 2022 a la fecha»), publicado por la Intendencia en `ckan-data.montevideo.gub.uy`. Recursos,
resueltos por catálogo y por nombre: una **vista de las últimas 24 h** (`/vistas/limnigrafos`, la única que
acepta `Range`) y un CSV **por año** (2022 a 2026). **No tiene metadato**: la ficha no declara unidad, ni zona
horaria, ni a qué arroyo corresponde cada estación. Comparte esquema con `tanques_im` y se lee con el mismo
núcleo (`niveles_im`).

## 2. La medición (2026-12-18, hora de Montevideo)

Cada año se bajó entero y coincide con el tamaño que declara el catálogo. UTF-8, sin BOM, coma, LF, columnas
`fecha,nombre,longitud,latitud,nivel`, lo más nuevo primero en los cinco.

| año | bytes | lecturas | repetidas | vacíos |
|---|---|---|---|---|
| 2022 | 13.139.866 | 223.501 | 4 | 8 |
| 2023 | 9.725.664 | 166.679 | 0 | 13 |
| 2024 | 9.508.868 | 163.000 | 4 | 0 |
| 2025 | 10.043.327 | 169.978 | 0 | 154 |
| 2026 | 9.694.206 | 163.718 | 0 | 1 |

El de 2026 (a las 06:53 hora local del 18/12) tiene sha256
`f4e4a3f7a8f2e529f613c89db7e9be9cb58f6917bb85e51cde79df9a49c52109` y llega al 2026-12-17 23:59:40. La vista de
24 h pesaba 14.419 bytes y 191 filas (hasta las 09:35:13). Son **dos estaciones, en los cinco años**: `Amezaga`
y `Ejido y La Paz`. Sus nombres son calles, no arroyos: la ficha no dice qué curso mide cada una.

## 3. Las trampas

- **El «cero» de cada estación es un piso, y el piso de una de ellas cambió.** El mínimo de `Amezaga` es
  8,545 en los cinco años. El de `Ejido y La Paz` fue 2,69 a 2,70 de 2022 a 2024 y **2,47 en 2025 y 2026**: su
  nivel no se compara entre esos períodos. Medido: con 2026 y la vista de 24 h, `Ejido y La Paz` pasa el 99 %
  del tiempo en 2,47. Hoy el nivel de dos estaciones no se compara entre sí: cada una se mide contra sí misma.
- **Años enteros con una línea plana.** `Ejido y La Paz` marca 2,7 en el 100 % de sus lecturas de 2023 y 2024
  (máximo igual al mínimo) y `Amezaga` marca 8,545 en el 100 % de 2025. La fuente no dice si el arroyo estuvo
  seco todo el año o el sensor no variaba. `resumen()` lo lista en `constantes`.
- **Hay huecos de semanas**: `Amezaga` no reportó del 2026-03-03 11:56 al 2026-04-21 10:29 (48,9 días) ni
  durante 31 días de 2025; `Ejido y La Paz` 29 días en 2022. La cadencia normal es de 300 s (`Ejido y La
  Paz`) y de unos 303 s en `Amezaga`, donde el 5 % de los intervalos pasa de 1.100 s. Un hueco no es «no hubo cambios».
- **Los repetidos de 2022 no son todos idénticos**: tres tienen un valor y un vacío en el mismo instante
  (`Ejido y La Paz`, enero de 2022, siempre con el vacío primero). Se queda el valor y se cuenta en
  `repetidas`; dos valores distintos para el mismo instante se rechazan (no apareció ninguno).
- **La unidad no está declarada**: el campo se llama `nivel` y `UNIDAD_SUPUESTA` es `m`, sin confirmar.
- **La hora parece local, sin confirmar** (la fuente no declara zona): con la vista de 24 h bajada a las 09:42
  locales, la última lectura era de las 09:35:13, 7 minutos antes si es hora local y 3 horas y 7 minutos si es
  UTC. No se convierte.
- **No hay valores negativos ni ceros** en los cinco años (el mínimo más bajo es 2,47). Máximo por año, todos de
  `Amezaga`: 14,61 (2022), 10,64 (2023), 10,92 (2024), 8,545 (2025, su piso) y 14,61 (2026). El mayor de
  `Ejido y La Paz` es 13,02 (2026).
- **El año en curso se regenera a diario**: el sello (sha256) distingue una copia de otra.

## 4. El contrato

Una estación nueva, una fila con otro ancho o una fecha ilegible se rechazan con `LimnigrafosInvalido`, igual
que un nivel que no es un número o fuera de -10 a 100, una posición que se mueve más de 1e-4 grados, dos
valores distintos para un mismo instante y un archivo desordenado. Una línea sin fecha se saltea y se cuenta.

## 5. La salida

`iterar()` y `leer()` (con filtros) en streaming, `resumen_archivo()`, `ultimo_por_estacion()` con la fecha de
cada una y `cambio_reciente()`, que **compara cada estación consigo misma** (cuánto cambió en las últimas
horas) y no dice «sube» ni «baja» ni «alerta»: la fuente no define umbrales.

    python -m uydatos.limnigrafos bajar datos/limnigrafos
    python -m uydatos.limnigrafos ultimo datos/limnigrafos/ultimas_24h.csv
    python -m uydatos.limnigrafos cambio datos/limnigrafos/ultimas_24h.csv 3
    python -m uydatos.limnigrafos resumen datos/limnigrafos/periodo.csv
"""

from __future__ import annotations

import argparse
import sys
from datetime import timedelta
from pathlib import Path
from typing import Any, Iterator, Optional, Sequence

from uydatos import niveles_im as _n
from uydatos import registro
from uydatos.niveles_im import NivelesInvalido

DATASET = "intendencia-montevideo-limnigrafo"
ESTACIONES = frozenset({"Amezaga", "Ejido y La Paz"})
UNIDAD_SUPUESTA = "m"
UNIDAD_NOTA = "no declarada por la fuente: el orden de magnitud admite metros, sin confirmar"
TOLERANCIA_REFERENCIA = timedelta(minutes=30)


class LimnigrafosInvalido(NivelesInvalido):
    """Los limnígrafos de la Intendencia no tienen la forma medida o un dato no cumple el contrato."""


ESPECIFICACION = _n.Especificacion(
    dataset=DATASET,
    titulo="Intendencia de Montevideo — limnígrafos",
    periodo="anio",
    estaciones=ESTACIONES,
    nivel=(-10.0, 100.0),
    error=LimnigrafosInvalido,
)


def recursos_vigentes() -> dict:
    """La vista de 24 h y los años, con lo que el catálogo declara de cada uno. **Sale a la red.**"""
    return _n.recursos_vigentes(ESPECIFICACION)


def anios_que_tocan(desde: Any, hasta: Any, vigentes: Optional[dict] = None) -> list[dict]:
    """Los años que se cruzan con `[desde, hasta]`. Un rango fuera de lo publicado se rechaza."""
    return _n.periodos_que_tocan(ESPECIFICACION, desde, hasta, vigentes)


def descargar(destino: Path) -> dict[str, Path]:
    """Baja la vista de 24 h y el año en curso (10 MB). **Sale a la red.** Sin URL fija."""
    return _n.descargar(ESPECIFICACION, destino)


def descargar_historico(desde: Any, hasta: Any, destino: Path) -> list[Path]:
    """Baja los años que tocan el rango a `destino/anio_AAAA.csv` (9 a 13 MB c/u). **Sale a la red.**"""
    destino = Path(destino)
    return [_n.red.bajar(p["url"], destino / f"anio_{p['desde'][:4]}.csv") for p in anios_que_tocan(desde, hasta)]


def iterar(ruta: Path, cuentas: Optional[dict] = None) -> Iterator[dict]:
    """Las filas del CSV de a una, en memoria constante. Ver `niveles_im.iterar`."""
    return _n.iterar(ESPECIFICACION, ruta, cuentas)


def leer(ruta: Path, *, desde: Any = None, hasta: Any = None, estacion: Optional[str] = None) -> dict:
    """Lee el CSV y devuelve `filas` (más vieja primero) con `fecha`, `estacion`, `lon`, `lat` y `nivel`.

    Recorre el archivo entero para validarlo pero guarda solo lo que cae en `[desde, hasta]` y en `estacion`.
    `repetidas`, `sin_dato`, `sin_fecha` y `lecturas` son las cuentas del archivo entero.
    """
    r = _n.leer(ESPECIFICACION, ruta, desde=desde, hasta=hasta, estacion=estacion)
    return {**r, "unidad_supuesta": UNIDAD_SUPUESTA, "unidad_nota": UNIDAD_NOTA}


def resumen(filas: Any) -> dict:
    """Cobertura y estadísticas por estación; `constantes` lista las que marcan siempre el mismo valor."""
    return _n.resumen(ESPECIFICACION, filas)


def resumen_archivo(ruta: Path) -> dict:
    """Lo mismo que `resumen()` sobre un archivo, sin guardar las filas: sirve para un año entero."""
    return _n.resumen_archivo(ESPECIFICACION, ruta)


def ultimo_por_estacion(filas: Any) -> dict[str, dict]:
    """La última lectura con valor de cada estación, con su fecha: una estación caída se ve en la fecha."""
    return _n.ultimo_por_estacion(filas)


def cambio_reciente(filas: Any, horas: float = 3.0) -> dict[str, dict]:
    """Cuánto cambió el nivel de cada estación respecto de **su propia** lectura de `horas` antes.

    Por estación: `ahora` (su última lectura con valor), `antes` (la última lectura con valor en la media hora
    anterior a `ahora - horas`, o `None`), `cambio` (`ahora - antes`, en la unidad de la fuente, o `None`) y
    `horas_reales` (el tiempo que separa de verdad las dos lecturas). **No dice «sube», «baja» ni «alerta»** y
    no compara una estación con otra: cada una tiene su propio piso (ver «Las trampas»). Sin lectura de
    referencia (un hueco, o una vista que no llega tan atrás) devuelve `antes` y `cambio` en `None`.
    """
    if horas <= 0:
        raise LimnigrafosInvalido(f"`horas` debe ser positivo, llegó {horas!r}")
    lista = filas["filas"] if isinstance(filas, dict) and "filas" in filas else list(filas)
    por: dict[str, list[dict]] = {}
    for x in sorted(lista, key=lambda x: x["fecha"]):
        if x["nivel"] is not None:
            por.setdefault(x["estacion"], []).append(x)
    salida = {}
    for nombre, lecturas in por.items():
        ahora = lecturas[-1]
        objetivo = ahora["fecha"] - timedelta(hours=horas)
        candidatas = [x for x in lecturas if objetivo - TOLERANCIA_REFERENCIA <= x["fecha"] <= objetivo]
        antes = candidatas[-1] if candidatas else None
        salida[nombre] = {
            "ahora": ahora,
            "antes": antes,
            "cambio": None if antes is None else ahora["nivel"] - antes["nivel"],
            "horas_reales": None if antes is None else (ahora["fecha"] - antes["fecha"]).total_seconds() / 3600,
        }
    return salida


def sello(rol: str, ruta: Path, filas: Any = None, *, url: Optional[str] = None):
    """El sello de procedencia de una copia (`ultimas_24h` o `periodo`)."""
    return _n.sello(ESPECIFICACION, rol, ruta, filas, url=url)


REGISTRO: registro.Fuente = {
    "lector": "limnigrafos",
    "tipo": "catalogo",
    "datasets": (DATASET,),
    "recurso": None,
    "medido": "2026-12-18",
    "trampa": (
        "El cero de cada estación es un piso (el de Ejido y La Paz cambió en 2025), hay años enteros con una línea "
        "plana y huecos de semanas; la unidad no está declarada."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """El adaptador del informe semanal (`uydatos.verificar`): baja la vista de 24 h (la liviana) y la valida."""
    ruta = _n.red.bajar(recursos_vigentes()["ultimas_24h"]["url"], Path(d) / "ultimas_24h.csv")
    return {"ruta": ruta, **registro.forma(leer(ruta)["filas"])}


def _linea(x: dict) -> str:
    return f"{x['fecha']:%Y-%m-%d %H:%M:%S}  {x['estacion']:<15} nivel {x['nivel']:g}"


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.limnigrafos", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la vista de 24 h y el año en curso (sale a la red)")
    b.add_argument("destino", type=Path)
    u = sub.add_parser("ultimo", help="la última lectura con valor de cada estación")
    u.add_argument("archivo", type=Path)
    c = sub.add_parser("cambio", help="cuánto cambió cada estación respecto de sí misma hace N horas")
    c.add_argument("archivo", type=Path)
    c.add_argument("horas", type=float, nargs="?", default=3.0)
    r = sub.add_parser("resumen", help="estadísticas por estación, en streaming")
    r.add_argument("archivo", type=Path)
    args = ap.parse_args(argv)
    try:
        if args.orden == "bajar":
            for rol, ruta in sorted(descargar(args.destino).items()):
                print(f"{rol:12} {ruta}")
            return 0
        print(f"nivel: {UNIDAD_NOTA}", file=sys.stderr)
        if args.orden == "resumen":
            res = resumen_archivo(args.archivo)
            print(
                f"{res['filas']} lecturas de {res['desde']:%Y-%m-%d %H:%M} a {res['hasta']:%Y-%m-%d %H:%M} · "
                f"repetidas {res['repetidas']}"
            )
            for nombre, s in res["estaciones"].items():
                print(
                    f"  {nombre:<15} n={s['con_valor']:>6} vacíos={s['sin_dato']:>3} min={s['min']:g} "
                    f"max={s['max']:g} hueco mayor={s['mayor_hueco_s'] / 86400:.1f} d"
                )
            if res["constantes"]:
                print(f"  siempre el mismo valor: {', '.join(res['constantes'])} (la fuente no dice si es sensor fijo)")
            return 0
        datos = leer(args.archivo)
        if args.orden == "ultimo":
            for x in ultimo_por_estacion(datos).values():
                print(_linea(x))
        else:
            for nombre, v in cambio_reciente(datos, args.horas).items():
                if v["cambio"] is None:
                    print(f"{nombre:<15} sin lectura de referencia {args.horas:g} h antes")
                else:
                    hasta = f"{v['ahora']['fecha']:%H:%M}"
                    print(f"{nombre:<15} {v['cambio']:+.3f} en {v['horas_reales']:.2f} h (hasta {hasta})")
        return 0
    except (NivelesInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
