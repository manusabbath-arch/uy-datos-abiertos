"""Sensores de nivel de los aliviaderos de Punta Carretas, Montevideo (Intendencia de Montevideo).

**Esto no es un registro de descargas.** El dataset se llama «Aliviaderos» pero publica el nivel de **tres
sensores** (`Nivel Marea Pta Carretas`, `Nivel Pta Carretas Este` y `Nivel Pta Carretas Oeste`) y nada más: ni
eventos, ni horas de descarga, ni qué nivel significa «descargando». Esa regla no está en la fuente y este lector
**no la inventa**: ninguna función dice «hubo descarga».

## 1. La fuente

Dataset `intendencia-montevideo-aliviaderos` del catálogo nacional («Históricos de los aliviaderos del año 2022
hasta la fecha»), publicado por la Intendencia en `ckan-data.montevideo.gub.uy`. Recursos, resueltos por catálogo
y por nombre: una **vista de las últimas 24 h** y un CSV **por año** (2022 a 2026). **No tiene metadato**: la
ficha no declara unidad, zona horaria, ni qué miden los sensores. Comparte esquema con `tanques_im` y
`limnigrafos` y se lee con el mismo núcleo (`niveles_im`).

**La URL de la vista tiene un error de tipeo en el catálogo**: dice `.../vistas/aliviaderos?format?csv` (sin el
`=`). El servidor la acepta, responde 200 y **devuelve JSON, no CSV** (297 KB de una lista de objetos, medido el
2026-12-17). El lector la corrige a `?format=csv` y deja la original en `url_declarada`.

## 2. La medición (2026-12-18, hora de Montevideo)

Cada año se bajó entero. UTF-8, sin BOM, coma, LF, columnas `fecha,nombre,longitud,latitud,nivel`, lo más
nuevo primero. El tamaño del catálogo de 2026 (63.101.729 bytes) quedó desactualizado: tres bajadas dieron
63.290.251.

| año | bytes | lecturas | repetidas | en conflicto | vacíos |
|---|---|---|---|---|---|
| 2022 | 54.557.372 | 762.759 | 5 | 4 | 2.320 (0,3 %) |
| 2023 | 55.892.980 | 781.328 | 7 | 3 | 3.460 (0,4 %) |
| 2024 | 55.398.336 | 782.106 | 2 | 0 | 116.188 (15 %) |
| 2025 | 55.822.048 | 781.572 | 5 | 0 | 21.341 (3 %) |
| 2026 | 63.290.251 | 849.862 | 57.593 | 2 | 257.077 (30 %) |

El sha256 de 2026 es `6f70377903e63e8298393d2421a6c0a77488c3357f8c910e4d06926c5e143663`. Son los **mismos tres
sensores en los cinco años**, en tres posiciones casi iguales (a unos 30 a 50 m una de otra). Una lectura cada 120 s
(mediana 120 s en la vista de 24 h). La vista de 24 h pesaba 98.512 bytes y 1.126 filas, hasta las 09:50:01.

## 3. Las trampas

- **`Nivel Marea Pta Carretas` dejó de reportar a mediados de 2026.** Sus vacíos por mes: de 2 a 6 % de enero a
  abril, 35 % en mayo, 71 % en junio y **98,7 % de julio a diciembre** (de 97,5 a 99,8 % según el mes).
  En la vista de 24 h es `null` en el 100 % de sus
  lecturas (568 de 568). Con ese sensor sin dato, el nivel de Este y Oeste no se puede comparar con la marea.
  `resumen()` lo lista en `sin_valores` cuando un archivo no trae ni una lectura con valor.
- **En 2024 hubo un corte parcial en los tres sensores a la vez**: 2 % de vacíos en enero, 26 a 29 % de abril a
  julio y 2 % en diciembre, con los tres sumando casi los mismos vacíos (38.727, 38.728 y 38.733). Parece una falla
  de registro y no de un sensor, pero la fuente no lo dice.
- **Hay instantes con dos valores distintos**: 4 en 2022 (diferencia mediana de 0,54 y máxima de 0,69, por
  ejemplo `0,038` y `0,489`), 3 en 2023 (de 0,017 a 0,197) y 2 en 2026
  (`1,8` y `1,801`, `2,001` y `2`). La fuente no dice cuál vale.
  **No se elige uno**: el instante queda vacío (`None`), se cuenta en `conflictos` y los primeros 20 van a
  `ejemplos_de_conflicto`. (`tanques_im` y `limnigrafos` no tienen ninguno y rechazan el archivo si aparece.)
- **2026 trae 57.593 repetidos**: 56.715 son lecturas **vacías** de `Marea` escritas dos veces, 10 son de `Oeste`,
  866 tienen un vacío y un valor (se queda el valor) y 2 están en conflicto. Un repetido idéntico se descarta y
  se cuenta en `repetidas`.
- **La vista de 24 h no se actualiza de forma continua**: dos bajadas con unos 20 minutos de diferencia dieron el
  mismo archivo byte a byte (sha256 `cd7124d2...`, última lectura 09:50:01 en las dos). A las 10:26 locales
  tenía 36 minutos de antigüedad y a las 10:47 seguía pesando lo mismo (98.512 bytes): 57 minutos.
- **La unidad no está declarada** (`UNIDAD_SUPUESTA = "m"`, sin confirmar) y **la hora parece local, sin
  confirmar**: leída como local la última lectura tenía 36 minutos de antigüedad, leída como UTC 3 h 36 min. No se
  convierte.
- **No hay ceros ni negativos** en los cinco años: el mínimo más bajo es 0,001 (`Marea`, 2026), los máximos de
  Este y Oeste van de 3,6 a 4,06 y el de `Marea` de 1,26 a 2,93.
- **El año en curso se regenera a diario**: el sello (sha256) distingue una copia de otra.

## 4. El contrato

Una estación nueva, una fila con otro ancho, una fecha ilegible, un nivel que no es un número o fuera de -10 a
100, una posición que se mueve más de 1e-4 grados y un archivo desordenado se rechazan con `AliviaderosInvalido`.
Una línea sin fecha se saltea y se cuenta. El texto `null` es un vacío.

## 5. La salida

`iterar()` y `leer()` (con filtros) en streaming, `resumen_archivo()` (un año son 55 a 63 MB), `ultimo_por_sensor()`,
`cambio_reciente()` (cada sensor contra sí mismo) y `sello()`. **Ninguna función dice «descarga», «alerta» ni
compara los sensores entre sí.**

    python -m uydatos.aliviaderos bajar datos/aliviaderos
    python -m uydatos.aliviaderos ultimo datos/aliviaderos/ultimas_24h.csv
    python -m uydatos.aliviaderos resumen datos/aliviaderos/periodo.csv
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Iterator, Optional, Sequence

from uydatos import errores, registro
from uydatos import niveles_im as _n
from uydatos.niveles_im import NivelesInvalido

DATASET = "intendencia-montevideo-aliviaderos"
SENSORES = frozenset({"Nivel Marea Pta Carretas", "Nivel Pta Carretas Este", "Nivel Pta Carretas Oeste"})
UNIDAD_SUPUESTA = "m"
UNIDAD_NOTA = "no declarada por la fuente: el orden de magnitud admite metros, sin confirmar"
AVISO = "Son sensores de nivel, no un registro de descargas: la fuente no dice cuándo hubo una."


class AliviaderosInvalido(NivelesInvalido):
    """Los aliviaderos de la Intendencia no tienen la forma medida o un dato no cumple el contrato."""


ESPECIFICACION = _n.Especificacion(
    dataset=DATASET,
    titulo="Intendencia de Montevideo — aliviaderos",
    periodo="anio",
    estaciones=SENSORES,
    nivel=(-10.0, 100.0),
    error=AliviaderosInvalido,
    reparar_url=("?format?csv", "?format=csv"),
    repetidos_distintos="anular",
)


def recursos_vigentes() -> dict:
    """La vista de 24 h (con su URL corregida) y los años, con lo que declara el catálogo. **Sale a la red.**"""
    return _n.recursos_vigentes(ESPECIFICACION)


def anios_que_tocan(desde: Any, hasta: Any, vigentes: Optional[dict] = None) -> list[dict]:
    """Los años que se cruzan con `[desde, hasta]`. Un rango fuera de lo publicado se rechaza."""
    return _n.periodos_que_tocan(ESPECIFICACION, desde, hasta, vigentes)


def descargar(destino: Path) -> dict[str, Path]:
    """Baja la vista de 24 h y el año en curso (63 MB). **Sale a la red.** Sin URL fija."""
    return _n.descargar(ESPECIFICACION, destino)


def descargar_historico(desde: Any, hasta: Any, destino: Path) -> list[Path]:
    """Baja los años que tocan el rango a `destino/anio_AAAA.csv` (55 a 63 MB c/u). **Sale a la red.**"""
    destino = Path(destino)
    return [_n.red.bajar(p["url"], destino / f"anio_{p['desde'][:4]}.csv") for p in anios_que_tocan(desde, hasta)]


def iterar(ruta: Path, cuentas: Optional[dict] = None) -> Iterator[dict]:
    """Las filas del CSV de a una, en memoria constante. Ver `niveles_im.iterar`."""
    return _n.iterar(ESPECIFICACION, ruta, cuentas)


def leer(ruta: Path, *, desde: Any = None, hasta: Any = None, sensor: Optional[str] = None) -> dict:
    """Lee el CSV y devuelve `filas` (más vieja primero) con `fecha`, `estacion` (el sensor), `lon`, `lat`, `nivel`.

    Recorre el archivo entero para validarlo pero guarda solo lo que cae en `[desde, hasta]` y en `sensor`: un
    año sin filtros son 760.000 a 850.000 filas. `repetidas`, `conflictos`, `ejemplos_de_conflicto`, `sin_dato`,
    `sin_fecha` y `lecturas` son las cuentas del archivo entero. `aviso` recuerda que no hay descargas.
    """
    r = _n.leer(ESPECIFICACION, ruta, desde=desde, hasta=hasta, estacion=sensor)
    return {**r, "unidad_supuesta": UNIDAD_SUPUESTA, "unidad_nota": UNIDAD_NOTA, "aviso": AVISO}


def resumen(filas: Any) -> dict:
    """Cobertura y estadísticas por sensor; `sin_valores` lista los que no tienen ni una lectura con valor."""
    return _n.resumen(ESPECIFICACION, filas)


def resumen_archivo(ruta: Path) -> dict:
    """Lo mismo que `resumen()` sobre un archivo, sin guardar las filas: sirve para un año entero."""
    return _n.resumen_archivo(ESPECIFICACION, ruta)


def ultimo_por_sensor(filas: Any) -> dict[str, dict]:
    """La última lectura con valor de cada sensor, con su fecha. Uno sin ninguna lectura con valor no aparece."""
    return _n.ultimo_por_estacion(filas)


def cambio_reciente(filas: Any, horas: float = 3.0) -> dict[str, dict]:
    """Cuánto cambió cada sensor respecto de **su propia** lectura de `horas` antes. Ver `niveles_im.cambio_reciente`.

    No compara un sensor con otro ni dice «descarga», «sube» o «alerta».
    """
    return _n.cambio_reciente(ESPECIFICACION, filas, horas)


def origen() -> dict:
    """Quién publica el dataset y bajo qué licencia, para `sello(..., origen=origen())`. **Sale a la red.**"""
    return _n.origen(ESPECIFICACION)


def sello(rol: str, ruta: Path, filas: Any = None, *, url: Optional[str] = None, origen: Optional[dict] = None):
    """El sello de procedencia de una copia (`ultimas_24h` o `periodo`)."""
    return _n.sello(ESPECIFICACION, rol, ruta, filas, url=url, origen=origen)


REGISTRO: registro.Fuente = {
    "lector": "aliviaderos",
    "tipo": "catalogo",
    "datasets": (DATASET,),
    "recurso": None,
    "medido": "2026-12-18",
    "trampa": (
        "No son descargas sino tres sensores de nivel; la marea dejó de reportar en 2026, hay instantes con dos "
        "valores distintos y la URL de la vista de 24 h está mal escrita en el catálogo (devuelve JSON)."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """El adaptador del informe semanal (`uydatos.verificar`): baja la vista de 24 h (la liviana) y la valida."""
    ruta = _n.red.bajar(recursos_vigentes()["ultimas_24h"]["url"], Path(d) / "ultimas_24h.csv")
    return {"ruta": ruta, **registro.forma(registro.por_estacion(leer(ruta)["filas"]))}


def _linea(x: dict) -> str:
    return f"{x['fecha']:%Y-%m-%d %H:%M:%S}  {x['estacion']:<26} nivel {x['nivel']:g}"


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.aliviaderos", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la vista de 24 h y el año en curso (sale a la red)")
    b.add_argument("destino", type=Path)
    u = sub.add_parser("ultimo", help="la última lectura con valor de cada sensor")
    u.add_argument("archivo", type=Path)
    c = sub.add_parser("cambio", help="cuánto cambió cada sensor respecto de sí mismo hace N horas")
    c.add_argument("archivo", type=Path)
    c.add_argument("horas", type=float, nargs="?", default=3.0)
    r = sub.add_parser("resumen", help="estadísticas por sensor, en streaming")
    r.add_argument("archivo", type=Path)
    args = ap.parse_args(argv)
    try:
        if args.orden == "bajar":
            for rol, ruta in sorted(descargar(args.destino).items()):
                print(f"{rol:12} {ruta}")
            return 0
        print(f"{AVISO} Nivel: {UNIDAD_NOTA}.", file=sys.stderr)
        if args.orden == "resumen":
            res = _n.resumen_archivo(ESPECIFICACION, args.archivo)
            print(
                f"{res['filas']} lecturas de {res['desde']:%Y-%m-%d %H:%M} a {res['hasta']:%Y-%m-%d %H:%M} · "
                f"repetidas {res['repetidas']} · en conflicto {res['conflictos']}"
            )
            for nombre, s in res["estaciones"].items():
                rango = "sin ningún valor" if s["min"] is None else f"min={s['min']:g} max={s['max']:g}"
                print(f"  {nombre:<26} n={s['con_valor']:>6} vacíos={s['sin_dato']:>6} {rango}")
            if res["sin_valores"]:
                print(f"  sin ninguna lectura con valor: {', '.join(res['sin_valores'])}")
            return 0
        datos = leer(args.archivo)
        if args.orden == "ultimo":
            for x in ultimo_por_sensor(datos).values():
                print(_linea(x))
        else:
            for nombre, v in cambio_reciente(datos, args.horas).items():
                if v["cambio"] is None:
                    print(f"{nombre:<26} sin lectura de referencia {args.horas:g} h antes")
                else:
                    print(f"{nombre:<26} {v['cambio']:+.3f} en {v['horas_reales']:.2f} h")
        return 0
    except (NivelesInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(errores.correr(main))
