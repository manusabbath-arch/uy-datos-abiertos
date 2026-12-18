"""Demo del agua: un lector que pierde dos tercios de Montevideo sin dar un solo error.

Qué se demuestra: en el archivo fisicoquímico de OSE el **punto decimal aparece solo en algunas
localidades**. Un lector que aplica la convención uruguaya —coma decimal, punto de miles— lee `7.5`
como setenta y cinco, lo descarta por no ser un pH posible y sigue como si nada. Pierde el 26 % de
las lecturas de pH del país y el **64,5 % de las de Montevideo**, sin una excepción y sin un
mensaje. El promedio nacional casi no se mueve: por eso nadie lo nota.

`uydatos.ose` acepta los dos separadores, cuenta cuántos vio de cada uno y devuelve el valor con su
condición. No corrige nada más.

Y está el otro extremo: hay un pH de **251,0** en una escala de 0 a 14, una sola fila de 133.287. Un
lector que filtre «pH fuera de 0-14» lo descarta con el mismo movimiento con que descarta los
decimales de Montevideo. Este lector no lo descarta: lo declara como extremo y deja la columna sin
rango a propósito, porque rechazar 531.679 filas por una sería peor que avisar.

Códigos de salida: 0 con la comparación, 1 si falta el archivo, si el lector rechaza la copia o si
la localidad pedida no tiene lecturas.

`bajar` deja las URLs de CKAN en `datos/demos/ose/recursos.json`, así `trampa` cita el sello completo
sin salir a la red: la latencia de CKAN no puede decidir si el demo cumple el minuto. Los dos comandos
son separados, como en los otros demos: uno baja, el otro lee.

Uso:
    python demos/agua.py bajar
    python demos/agua.py trampa
    python demos/agua.py trampa --localidad Montevideo
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from uydatos import ose, procedencia

AREA = "fisicoquimico"


def _carpeta() -> Path:
    return Path("datos/demos/ose")


def _archivo(area: str = AREA) -> Path:
    return _carpeta() / f"{area}.csv"


def _n(entero: int) -> str:
    """Un entero con punto de miles, como se escribe acá."""
    return f"{entero:,}".replace(",", ".")


def _d(valor: float, decimales: int = 3) -> str:
    """Un decimal con coma, sin tocar el texto de alrededor."""
    return f"{valor:,.{decimales}f}".replace(",", "\x00").replace(".", ",").replace("\x00", ".")


def _recursos() -> Path:
    return _carpeta() / "recursos.json"


def bajar() -> int:
    """Baja los dos CSV y deja las URLs de CKAN al lado, para que `trampa` no tenga que salir a la red."""
    vigentes = ose.recursos_vigentes()
    destino = ose.descargar(_carpeta())
    metadatos = {
        "bajado": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "recursos": {area: {"url": v.get("url"), "bytes": v.get("bytes")} for area, v in vigentes.items()},
    }
    _recursos().write_text(json.dumps(metadatos, ensure_ascii=False, indent=2), encoding="utf-8")
    for area, ruta in sorted(destino.items()):
        print(f"{area:15} {ruta} ({_n(ruta.stat().st_size)} bytes)")
        print(f"                {vigentes.get(area, {}).get('url') or 'sin URL declarada'}")
    print(f"metadatos: {_recursos()}")
    return 0


def _url(area: str = AREA) -> str | None:
    """La URL que `bajar` dejó anotada. Sin ese archivo, el sello va sin URL y no se inventa ninguna."""
    try:
        return json.loads(_recursos().read_text(encoding="utf-8"))["recursos"][area]["url"]
    except (OSError, KeyError, ValueError):
        return None


def _ingenuo(ruta: Path) -> tuple[list[dict], list[dict]]:
    """El lector que escribe cualquiera: coma decimal, punto de miles, y fuera de 0-14 se descarta.

    No es una caricatura: es la convención correcta en Uruguay y en casi todo el archivo. El error
    está en aplicarla sin mirar si el archivo la cumple en todas las filas.
    """
    leidos: list[dict] = []
    descartados: list[dict] = []
    with ruta.open(encoding="utf-8", newline="") as f:
        for fila in csv.DictReader(f, delimiter=";"):
            if fila["PARAMETRO"] != "PH":
                continue
            localidad = fila["LOCALIDAD"]
            crudo = fila["VALOR"].strip().lstrip("<>").strip()
            try:
                valor = float(crudo.replace(".", "").replace(",", "."))
            except ValueError:
                descartados.append({"localidad": localidad, "motivo": "no es un número"})
                continue
            if not 0 <= valor <= 14:
                descartados.append({"localidad": localidad, "motivo": "fuera de 0-14", "crudo": crudo})
                continue
            leidos.append({"localidad": localidad, "valor": valor})
    return leidos, descartados


def _sello(ruta: Path, filas: list[dict]) -> str:
    """El sello de la copia, con la URL que dejó `bajar`. No sale a la red: la latencia de CKAN no
    puede decidir si el demo cumple el minuto."""
    return procedencia.como_linea(
        procedencia.sello(f"OSE — calidad de agua potable ({AREA})", ruta=ruta, url=_url(), filas=len(filas))
    )


def trampa(localidad: str = "") -> int:
    ruta = _archivo()
    if not ruta.is_file():
        print(f"falta {ruta}: correr primero `python demos/agua.py bajar`", file=sys.stderr)
        return 1

    filas = ose.leer(ruta)
    leidos, descartados = _ingenuo(ruta)
    if localidad:
        buscada = localidad.lower()
        filas = [f for f in filas if f["parametro"] == "PH" and f["localidad"].lower() == buscada]
        leidos = [x for x in leidos if x["localidad"].lower() == buscada]
        descartados = [x for x in descartados if x["localidad"].lower() == buscada]
        if not filas:
            print(f"{localidad!r}: sin lecturas de pH en {ruta.name}", file=sys.stderr)
            return 1
    else:
        filas = [f for f in filas if f["parametro"] == "PH"]

    total = len(filas)
    con_punto = sum(1 for f in filas if f["punto_decimal"])
    perdidos = len(descartados)
    por_localidad = Counter(f["localidad"] for f in filas)
    punto_por_localidad = Counter(f["localidad"] for f in filas if f["punto_decimal"])

    encabezado = f"# {ruta.name}: {_n(len(filas))} lecturas de pH"
    if localidad:
        encabezado += f" en {filas[0]['localidad']}"
    print(encabezado)
    print(_sello(ruta, filas))
    print()
    print(f"pH, regla estricta: {_n(total)} lecturas")
    print(f"  con coma decimal:  {_n(total - con_punto)}")
    print(f"  con punto decimal: {_n(con_punto)}")
    print()
    print("pH, lector que asume coma decimal y descarta fuera de 0-14:")
    print(f"  lecturas:    {_n(len(leidos))}")
    print(f"  descartadas: {_n(perdidos)} ({_d(perdidos / total * 100, 1)} %)")
    if perdidos:
        print("  sin una excepción, sin un aviso.")
    print()

    if not localidad:
        print("Dónde duele:")
        peores = sorted(punto_por_localidad, key=lambda loc: -punto_por_localidad[loc])[:2]
        for loc in peores:
            perdida = punto_por_localidad[loc]
            cuenta = por_localidad[loc]
            print(f"  {loc:15} pierde {_n(perdida)} de {_n(cuenta)} ({_d(perdida / cuenta * 100, 1)} %)")
        print()

    if filas and leidos:
        medio_estricto = sum(f["valor"] for f in filas) / total
        medio_ingenuo = sum(x["valor"] for x in leidos) / len(leidos)
        print(f"Media: {_d(medio_estricto)} con la regla estricta, {_d(medio_ingenuo)} con el lector ingenuo.")
        if localidad:
            print("El promedio casi no se mueve; lo que cambia es la cantidad de lecturas que lo sostiene.")
        else:
            print(f"Se movió {_d(abs(medio_ingenuo - medio_estricto))}: el agregado casi no lo muestra.")
            print("El daño aparece al abrir por localidad, que es donde cambia la cantidad de datos.")
        print()

    for f in filas:
        if f["valor"] > 14:
            print(
                f"Valor imposible: pH {_d(f['valor'], 1)} en {f['anio']}-T{f['trimestre']}, "
                f"{f['localidad']} ({f['laboratorio']}). Es 1 fila de {_n(total)}."
            )
            print("  El lector estricto no la descarta: la declara como extremo y deja la columna sin rango.")
            print("  El ingenuo la descarta por «fuera de 0-14», con el mismo movimiento que los decimales.")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python demos/agua.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    sub.add_parser("bajar", help="baja los dos CSV de calidad de agua de OSE (sale a la red)")
    t = sub.add_parser("trampa", help="compara el lector estricto con uno que asume solo coma decimal")
    t.add_argument("--localidad", default="")
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        return bajar()
    return trampa(args.localidad)


if __name__ == "__main__":
    sys.exit(main())
