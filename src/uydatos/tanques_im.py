"""Nivel de los tanques de la red de saneamiento de Montevideo (Intendencia de Montevideo).

## 1. La fuente

Dataset `intendencia-montevideo-nivel-de-tanques` del catálogo nacional («Nivel histórico de los tanques
del año 2022 hasta la fecha de publicación»), publicado por la Intendencia en `ckan-data.montevideo.gub.uy`.
Recursos, resueltos por catálogo y por nombre: una **vista de las últimas 24 h** (`/vistas/nivel_tanques_agua`,
la única que acepta `Range`) y un CSV por **semestre** (el vigente es de 2026-07 a 2026-12). **No tiene
metadato**: la ficha no declara unidad, ni zona horaria, ni qué significa un `0`. Ver «Las trampas».

## 2. La medición (2026-12-18, hora de Montevideo)

- Semestre 2026-07 a 2026-12: **46.932.351 bytes, sha256
  `d6769f30d09fbe7ec5a271d9b0873eb3407131e1c28f2cc0e81acac383730404`, 852.916 filas** del 2026-07-01 00:00:00
  al 2026-12-17 23:58:00. Bajado entero, sin cortes. Se regeneró ese día a las 06:57 hora local.
- Últimas 24 h: 121.578 bytes, 1.728 filas, del 2026-12-18 00:00:00 a las 08:42:00.
- UTF-8, sin BOM, coma, LF. Columnas `fecha,nombre,longitud,latitud,nivel`. El instante más reciente primero.
- **Siete tanques**, los del issue: Cufré, Diamantis, Goes, Liceo 26, Matteotti, Quijote y Viera. Una lectura
  cada 120 s por tanque, con huecos de hasta 3.960 s (medido en tres tanques).

## 3. Las trampas

- **Un `0` no es «tanque vacío».** Viera marca 0 en **el 100 % de sus lecturas** del semestre (121.749 de
  121.749), Matteotti en todas menos 15 (121.808 de 121.823) y Diamantis en el 39 % (47.275 de 121.791, de
  un 16 a un 52 % según el mes). Goes, Liceo 26 y Quijote no tienen ningún 0 y Cufré 26 de 121.360. La fuente no dice
  si un `0` es un tanque seco o un sensor sin señal, y desde afuera no se puede distinguir. **Las únicas 15
  lecturas positivas de Matteotti** son del 2026-12-15 entre las 01:58 y las 02:26, subiendo a 0,11 y bajando:
  ese día algún pluviómetro de `lluvia_montevideo` ya había acumulado más de 20 mm a las 08:54, así que
  Matteotti parece responder a la lluvia fuerte, pero un solo episodio no prueba qué pasa el resto del año.
  `resumen()` lista los tanques de solo ceros en `solo_ceros`.
- **La unidad no está declarada.** El issue dice metros y el orden de magnitud (de 0 a 4,5) lo admite, pero
  la fuente no lo confirma: el campo se llama `nivel`, sin unidad, y `UNIDAD_SUPUESTA` lo dice.
- **La hora parece local de Montevideo, pero no está confirmada.** El servidor respondió a las 12:15 GMT
  (09:15 local) y la última lectura de la vista de 24 h era de las 08:42: leída como hora local tiene 33
  minutos de antigüedad; leída como UTC, 3 horas y 33 minutos. Las dos son posibles; la primera es más
  natural para siete tanques que reportan cada 120 s. La fuente no declara zona horaria y no se convierte.
- **Hay valores negativos**: -2,52 (Goes, 2026-08-29 08:34) y -0,04 (Quijote, 2026-08-22 09:52). Con una mediana
  de 1,13 en Goes, el primero es un valor imposible para un nivel. No se corrigen ni se rechazan: el
  rango aceptado es de -10 a 100 y `negativos` los cuenta por tanque.
- **Vacíos**: 4.169 lecturas sin nivel (Quijote 2.723, Liceo 26 773, Cufré 485), concentradas en cortes: el
  13/09 llegó a 719 en un día (del 12 al 15 fueron más de 450 por día) y el 12/12 a 603.
  Un vacío es `None`, no 0 ni «sin cambio».
- **Siete repetidos** `(instante, tanque)`, **todos con el mismo valor** (Goes tres veces). Se descartan y se
  cuentan en `repetidas`; uno con otro valor se rechaza.
- **Las coordenadas tienen más decimales en la vista de 24 h** (13 contra 6 a 9) pero coinciden a 1e-7 grados.
- **El semestre se regenera a diario**: el sello (sha256) distingue una copia de otra.

## 4. El contrato

Un tanque nuevo, una fila con otro ancho o una fecha ilegible se rechazan con `TanquesInvalido`, igual que un
nivel que no es un número o fuera de -10 a 100, una posición que se mueve más de 1e-4 grados, un repetido con
otro valor y un archivo desordenado (se exige el orden para descartar repetidos con memoria constante). Una
línea sin fecha se saltea y se cuenta.

## 5. La salida

`iterar()` y `leer()` (con filtros) en streaming, `resumen_archivo()` para medir un semestre entero sin
guardarlo, `ultimo_por_tanque()` con la fecha de cada uno, y `sello()`. **Ninguna función dice «lleno», «vacío»
ni «alerta»**: la fuente no define umbrales.

    python -m uydatos.tanques_im bajar datos/tanques
    python -m uydatos.tanques_im ultimo datos/tanques/ultimas_24h.csv
    python -m uydatos.tanques_im resumen datos/tanques/periodo.csv
    python -m uydatos.tanques_im tanque datos/tanques/periodo.csv Goes 2026-12-01 2026-12-17
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Iterator, Optional, Sequence

from uydatos import errores, registro
from uydatos import niveles_im as _n
from uydatos.niveles_im import NivelesInvalido

DATASET = "intendencia-montevideo-nivel-de-tanques"
TANQUES = frozenset({"Cufré", "Diamantis", "Goes", "Liceo 26", "Matteotti", "Quijote", "Viera"})
UNIDAD_SUPUESTA = "m"
UNIDAD_NOTA = "no declarada por la fuente: el orden de magnitud admite metros, sin confirmar"


class TanquesInvalido(NivelesInvalido):
    """Los tanques de la Intendencia no tienen la forma medida o un dato no cumple el contrato."""


ESPECIFICACION = _n.Especificacion(
    dataset=DATASET,
    titulo="Intendencia de Montevideo — nivel de tanques de agua",
    periodo="semestre",
    estaciones=TANQUES,
    nivel=(-10.0, 100.0),
    error=TanquesInvalido,
)


def recursos_vigentes() -> dict:
    """La vista de 24 h y los semestres, con lo que el catálogo declara de cada uno. **Sale a la red.**"""
    return _n.recursos_vigentes(ESPECIFICACION)


def semestres_que_tocan(desde: Any, hasta: Any, vigentes: Optional[dict] = None) -> list[dict]:
    """Los semestres que se cruzan con `[desde, hasta]`. Un rango fuera de lo publicado se rechaza."""
    return _n.periodos_que_tocan(ESPECIFICACION, desde, hasta, vigentes)


def descargar(destino: Path) -> dict[str, Path]:
    """Baja la vista de 24 h y el semestre en curso (47 MB). **Sale a la red.** Sin URL fija."""
    return _n.descargar(ESPECIFICACION, destino)


def descargar_historico(desde: Any, hasta: Any, destino: Path) -> list[Path]:
    """Baja los semestres que tocan el rango a `destino/semestre_AAAA-MM.csv` (35 a 50 MB c/u). **Sale a la red.**"""
    destino = Path(destino)
    rutas = []
    for p in semestres_que_tocan(desde, hasta):
        rutas.append(_n.red.bajar(p["url"], destino / f"semestre_{p['desde']}.csv"))
    return rutas


def iterar(ruta: Path, cuentas: Optional[dict] = None) -> Iterator[dict]:
    """Las filas del CSV de a una, en memoria constante. Ver `niveles_im.iterar`."""
    return _n.iterar(ESPECIFICACION, ruta, cuentas)


def leer(ruta: Path, *, desde: Any = None, hasta: Any = None, tanque: Optional[str] = None) -> dict:
    """Lee el CSV y devuelve `filas` (más vieja primero) con `fecha`, `estacion` (el tanque), `lon`, `lat` y `nivel`.

    Recorre el archivo entero para validarlo pero guarda solo lo que cae en `[desde, hasta]` y en `tanque`:
    sin filtros, un semestre son 853.000 filas y cientos de MB. `repetidas`, `sin_dato`, `sin_fecha` y
    `lecturas` son las cuentas del archivo entero; `unidad_supuesta` y `unidad_nota` recuerdan que la unidad
    no está declarada.
    """
    r = _n.leer(ESPECIFICACION, ruta, desde=desde, hasta=hasta, estacion=tanque)
    return {**r, "unidad_supuesta": UNIDAD_SUPUESTA, "unidad_nota": UNIDAD_NOTA}


def resumen(filas: Any) -> dict:
    """Cobertura y estadísticas por tanque (`ceros`, `negativos`, `fraccion_ceros`, `mayor_hueco_s`, ...)."""
    return _n.resumen(ESPECIFICACION, filas)


def resumen_archivo(ruta: Path) -> dict:
    """Lo mismo que `resumen()` sobre un archivo, sin guardar las filas: sirve para un semestre entero."""
    return _n.resumen_archivo(ESPECIFICACION, ruta)


def ultimo_por_tanque(filas: Any) -> dict[str, dict]:
    """La última lectura con valor de cada tanque, con su fecha. Un `0` es lo que reporta la fuente, no «vacío»."""
    return _n.ultimo_por_estacion(filas)


def origen() -> dict:
    """Quién publica el dataset y bajo qué licencia, para `sello(..., origen=origen())`. **Sale a la red.**"""
    return _n.origen(ESPECIFICACION)


def sello(rol: str, ruta: Path, filas: Any = None, *, url: Optional[str] = None, origen: Optional[dict] = None):
    """El sello de procedencia de una copia (`ultimas_24h` o `periodo`)."""
    return _n.sello(ESPECIFICACION, rol, ruta, filas, url=url, origen=origen)


REGISTRO: registro.Fuente = {
    "lector": "tanques_im",
    "tipo": "catalogo",
    "datasets": (DATASET,),
    "recurso": None,
    "medido": "2026-12-18",
    "trampa": (
        "Un 0 no es tanque vacío (Viera marca 0 en todas sus lecturas), la unidad no está declarada y el semestre "
        "pesa 47 MB: se lee en streaming."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """El adaptador del informe semanal (`uydatos.verificar`): baja la vista de 24 h (la liviana) y la valida."""
    ruta = _n.red.bajar(recursos_vigentes()["ultimas_24h"]["url"], Path(d) / "ultimas_24h.csv")
    return {"ruta": ruta, **registro.forma(registro.por_estacion(leer(ruta)["filas"]))}


def _linea(x: dict) -> str:
    return f"{x['fecha']:%Y-%m-%d %H:%M:%S}  {x['estacion']:<10} nivel {x['nivel']:g}"


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.tanques_im", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la vista de 24 h y el semestre en curso (sale a la red)")
    b.add_argument("destino", type=Path)
    u = sub.add_parser("ultimo", help="la última lectura con valor de cada tanque")
    u.add_argument("archivo", type=Path)
    r = sub.add_parser("resumen", help="estadísticas por tanque, en streaming")
    r.add_argument("archivo", type=Path)
    t = sub.add_parser("tanque", help="las lecturas de un tanque, con rango opcional")
    t.add_argument("archivo", type=Path)
    t.add_argument("tanque")
    t.add_argument("desde", nargs="?")
    t.add_argument("hasta", nargs="?")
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
                f"{res['filas']} filas de {res['desde']:%Y-%m-%d %H:%M} a {res['hasta']:%Y-%m-%d %H:%M} · "
                f"repetidas {res['repetidas']}"
            )
            for nombre, s in res["estaciones"].items():
                print(
                    f"  {nombre:<10} n={s['con_valor']:>6} vacíos={s['sin_dato']:>5} ceros={s['fraccion_ceros']:.0%} "
                    f"min={s['min']:g} max={s['max']:g} negativos={s['negativos']}"
                )
            if res["solo_ceros"]:
                print(f"  solo ceros: {', '.join(res['solo_ceros'])} (la fuente no dice si es sensor sin señal)")
            return 0
        if args.orden == "ultimo":
            for x in ultimo_por_tanque(leer(args.archivo)).values():
                print(_linea(x))
        else:
            for x in leer(args.archivo, desde=args.desde, hasta=args.hasta, tanque=args.tanque)["filas"]:
                print(
                    _linea(x)
                    if x["nivel"] is not None
                    else f"{x['fecha']:%Y-%m-%d %H:%M:%S}  {x['estacion']:<10} sin dato"
                )
        return 0
    except (NivelesInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(errores.correr(main))
