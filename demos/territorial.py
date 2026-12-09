"""Demo territorial: nivel del río Uruguay en Salto Grande, con la fecha de carga a la vista.

Qué se demuestra: una lectura observada con su antigüedad explícita. No hay pronóstico ni
interpolación: se muestran las filas que la fuente tiene, los días con más de una lectura y
los extremos de la ventana. Si la fuente cargó el dato hace días, se dice.

La altura de una estación **no es comparable con la de otra**: cada cero es distinto y la
fuente no lo publica. Por eso se muestra una serie sola y su unidad.

La ventana bajada se guarda en `datos/demos/ina/ventana.json`: `ver` lee esa ventana y no el
reloj, así la copia se puede revisar al día siguiente sin que las filas dejen de caer adentro.

Códigos de salida: 0 con lecturas, 1 rechazo (copia, serie, rango), 3 sin lecturas.

Uso:
    python demos/territorial.py bajar
    python demos/territorial.py ver 77
    python demos/territorial.py ver 928
    python demos/territorial.py bajar --dias -1     # rechazo: el rango se invierte
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from uydatos import ina, procedencia

DIR = Path("datos/demos/ina")


def _ruta_ventana() -> Path:
    return DIR / "ventana.json"


def bajar(dias: int) -> int:
    hasta = ina.dia_local(datetime.now(timezone.utc))
    desde = hasta - timedelta(days=dias)
    try:
        rutas = ina.descargar(DIR, dias=dias)
    except (OSError, ina.InaInvalido) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    _ruta_ventana().write_text(
        json.dumps(
            {
                "desde": desde.isoformat(),
                "hasta": hasta.isoformat(),
                "bajado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "series": sorted(rutas),
            }
        ),
        encoding="utf-8",
    )
    for sid, ruta in sorted(rutas.items()):
        print(f"{sid} {ina.SERIES[sid]['nombre']}: {ruta} ({ruta.stat().st_size:,} bytes)".replace(",", "."))
    print(f"ventana: {desde} a {hasta} ({dias} días)")
    return 0


def _ventana() -> dict:
    """La ventana de la copia, o un motivo. No se recalcula con el reloj: cambia cada día."""
    ruta = _ruta_ventana()
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ValueError(f"falta {ruta}: corré antes `bajar`") from None
    except json.JSONDecodeError as e:
        raise ValueError(f"{ruta}: no se puede leer ({e})") from None


def ver(serie: int) -> int:
    if serie not in ina.SERIES:
        print(f"rechazado: {serie} no es una serie declarada: {sorted(ina.SERIES)}", file=sys.stderr)
        return 1
    try:
        ventana = _ventana()
        if serie not in ventana["series"]:
            raise ValueError(f"la copia de {ventana['desde']} a {ventana['hasta']} no trae la serie {serie}")
        desde = date.fromisoformat(ventana["desde"])
        hasta = date.fromisoformat(ventana["hasta"])
        filas = ina.observaciones(serie, desde, hasta, crudo=DIR / f"serie_{serie}.csv")
        resumen = ina.resumen(filas)
    except (OSError, ValueError, KeyError, ina.InaInvalido) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1

    s = ina.SERIES[serie]
    r = resumen["series"][serie]
    ultima = filas[-1]
    atraso = (ina.dia_local(datetime.now(timezone.utc)) - ina.dia_local(ultima["carga"])).days
    print(f"# {s['nombre']} ({s['var']}): {r['unidad']}, {r['n']} lecturas de {desde} a {hasta}")
    print(f"última: {ultima['instancia']:%Y-%m-%d %H:%M} UTC = {ultima['valor']} {r['unidad']}")
    print(
        f"extremos: {r['min']} a {r['max']} {r['unidad']}; "
        f"{r['dias_con_mas_de_una_lectura']} día(s) con más de una lectura"
    )
    print(f"fecha de carga del dato: {ultima['carga']:%Y-%m-%d %H:%M} UTC (hace {atraso} día(s) locales)")
    print(
        procedencia.como_linea(ina.sello(serie, DIR / f"serie_{serie}.csv", desde=desde, hasta=hasta, filas=len(filas)))
    )
    print()
    print("Límites:")
    print("- Es un dato observado, no un pronóstico: no se proyecta el nivel ni se rellena un hueco.")
    print("- La altura no es comparable entre estaciones: el cero de cada escala es distinto.")
    print("- El caudal de Concordia (serie 928) llega con meses de atraso; la fecha de carga lo dice.")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python demos/territorial.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la ventana de las series de la INA (sale a la red)")
    b.add_argument("--dias", type=int, default=30)
    b.set_defaults(func=lambda a: bajar(a.dias))
    v = sub.add_parser("ver", help="resume la ventana ya bajada de una serie")
    v.add_argument("serie", type=int)
    v.set_defaults(func=lambda a: ver(a.serie))
    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
