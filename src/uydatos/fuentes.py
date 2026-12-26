"""El manifiesto de las fuentes: una fila por lector, y si la fuente se movió desde la medición.

Los ids de dataset no se escriben dos veces: se importan de la constante del módulo que ya los
declara (`ancap.DATASET`, `inumet.DATASETS`, `elecciones.ELECCIONES`, ...). Los lectores que no
pasan por el catálogo declaran `datasets=()` y su `deriva()` dice «se mide a mano»; `mides` también,
porque el dataset lo elige quien llama (`mides-indicador-NNNNN`) y no hay uno fijo que vigilar.

Medido el 2026-10-17 con `package_show`: de los ocho lectores con datasets fijos, cinco declaran
varios recursos por dataset — INIA 57 CSV (uno por año), Compras 24 ZIP que el catálogo declara
JSON, Parlamento hasta 10 CSV (uno por legislatura), Elecciones 4, URSEA 3. Por eso, cuando la fila
no nombra un archivo, la fecha que se mira es la del recurso más nuevo del dataset. La deriva avisa
que hay que mirar, no que el dato cambió.

Uso:
    python -m uydatos.fuentes            # el manifiesto, sin red
    python -m uydatos.fuentes estado     # el catálogo, lector por lector
    python -m uydatos.fuentes licencias --baseline docs/licencias.json   # ¿cambió proveedor o licencia?
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Optional, Sequence

from uydatos import (
    catalogo,
    errores,
    registro,
)
from uydatos.registro import Fuente

# Las filas de los lectores que todavía no se declaran en su módulo. Un lector nuevo no entra acá:
# declara `REGISTRO` en su archivo (ver `uydatos.registro`) y se suma solo, al final de esta tabla.
_CENTRALES: dict[str, Fuente] = {}

FUENTES: dict[str, Fuente] = registro.unir(
    _CENTRALES, {nombre: d["fuente"] for nombre, d in registro.descubrir().items()}, "el manifiesto"
)


# Las fuentes que se republican solas: su fecha cambia todos los días y no dice nada. El aviso del
# lunes tiene que distinguirlas, porque un aviso que grita todas las semanas se ignora —y con él, las
# fuentes que sí importan. Medido el 17/10: los seis CSV de INUMET ya declaraban el 18/10.
CADENCIA: dict[str, str] = {"inumet": "diaria"}


def deriva(lector: str) -> dict:
    """¿El recurso que este lector usa se modificó después de la última medición? **Sale a la red.**

    No compara URLs: compara la fecha que el catálogo declara hoy contra `medido`. Una URL se
    pregunta al catálogo (lección de ANCAP 0.12.1: la republicación del 12/10 cambió el id) y una
    fecha no. `movido` significa «hay que volver a medir», no «el dato cambió»: el catálogo mueve
    `last_modified` cuando alguien vuelve a subir el mismo archivo.
    """
    f = FUENTES.get(lector)
    if f is None:
        raise KeyError(f"{lector}: no está en el manifiesto")
    if not f["datasets"]:
        return {"lector": lector, "movido": False, "motivo": "sin datasets fijos: se mide a mano", "detalle": []}

    def fecha(r: dict) -> str:
        return (r["modificado"] or "")[:10]

    detalle, movido = [], False
    for dataset in f["datasets"]:
        try:
            lista = catalogo.recursos(dataset)
        except catalogo.CatalogoInvalido as e:
            raise catalogo.CatalogoInvalido(f"{lector}/{dataset}: {e}") from e
        nombre = f["recurso"].get(dataset) if isinstance(f["recurso"], dict) else f["recurso"]
        if nombre:
            # El lector reconoce su archivo por el nombre: exigir exactamente uno es lo que ya
            # hace `ancap.descargar()`, y dos candidatos significan que la fuente cambió.
            elegidos = [r for r in lista if r["url"].split("?")[0].rsplit("/", 1)[-1] == nombre]
            if len(elegidos) != 1:
                raise catalogo.CatalogoInvalido(
                    f"{lector}/{dataset}: {len(elegidos)} recursos para {nombre}, se esperaba 1"
                )
            elegido = elegidos[0]
        else:
            # Sin nombre de archivo, la unidad es el dataset: el lector que no filtra por nombre
            # consume varios recursos (inia: 57 CSV, uno por año; compras: 24 ZIP que el catálogo
            # declara JSON; parlamento: 6 CSV, uno por legislatura). Se mira el CSV más nuevo —es
            # lo que el lector lee— y, si el dataset no declara ningún CSV (compras), todo recurso.
            candidatos = [r for r in lista if r["formato"] == "CSV"] or lista
            elegido = max(candidatos, key=fecha)
        modificado = fecha(elegido)
        cambio = bool(modificado) and modificado > f["medido"]
        detalle.append(
            {
                "dataset": dataset,
                "recurso": elegido["nombre"],
                "modificado": modificado,
                "cambio": cambio,
                "recursos": len(lista),
            }
        )
        movido = movido or cambio
    return {"lector": lector, "movido": movido, "motivo": "", "detalle": detalle}


_CAMPOS = ("proveedor", "licencia", "licencia_url")


def licencias() -> list[dict]:
    """Proveedor y licencia que el catálogo declara hoy para cada dataset del manifiesto. **Sale a la red.**

    Un dataset que no responde queda con `error` y no corta el resto: es un aviso semanal, no un test.
    """
    filas = []
    for lector, dataset in sorted({(n, d) for n, f in FUENTES.items() for d in f["datasets"]}):
        try:
            o = catalogo.origen(dataset)
        except (catalogo.CatalogoInvalido, OSError) as e:
            filas.append({"lector": lector, "dataset": dataset, "error": f"{type(e).__name__}: {e}"})
            continue
        filas.append({"lector": lector, "dataset": dataset, **{c: o.get(c) for c in _CAMPOS}})
    return filas


def cambios_de_licencia(antes: list[dict], ahora: list[dict]) -> list[dict]:
    """Qué cambió entre dos lecturas de `licencias()`. Un dataset que hoy no respondió no es un cambio."""
    viejo = {(r["lector"], r["dataset"]): r for r in antes}
    nuevo = {(r["lector"], r["dataset"]): r for r in ahora}
    cambios = []
    for clave in sorted(viejo.keys() | nuevo.keys()):
        lector, dataset = clave
        a, b = viejo.get(clave), nuevo.get(clave)
        if a is None:
            cambios.append({"lector": lector, "dataset": dataset, "campo": "dataset", "antes": None, "ahora": "nuevo"})
        elif b is None:
            cambios.append({"lector": lector, "dataset": dataset, "campo": "dataset", "antes": "medido", "ahora": None})
        elif "error" not in a and "error" not in b:
            for c in _CAMPOS:
                if a.get(c) != b.get(c):
                    cambios.append(
                        {"lector": lector, "dataset": dataset, "campo": c, "antes": a.get(c), "ahora": b.get(c)}
                    )
    return cambios


def _informe_de_licencias(baseline: Optional[Path], salida: Optional[Path]) -> int:
    hoy = licencias()
    for r in hoy:
        if "error" in r:
            print(f"{r['lector']:<14} ERROR {r['dataset']}: {r['error']}")
    if salida:
        salida.parent.mkdir(parents=True, exist_ok=True)
        cuerpo = {"fecha": date.today().isoformat(), "licencias": hoy}
        salida.write_text(json.dumps(cuerpo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    if baseline:
        base = json.loads(baseline.read_text(encoding="utf-8"))
        cambios = cambios_de_licencia(base["licencias"], hoy)
        for c in cambios:
            print(f"{c['lector']}  {c['dataset']}  {c['campo']}: {c['antes']} → {c['ahora']}")
        print(f"{len(cambios)} cambio(s) contra la medición del {base['fecha']}" if cambios else "sin cambios")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    """`python -m uydatos.fuentes` lista el manifiesto; `estado` y `licencias` preguntan al catálogo."""
    ap = argparse.ArgumentParser(prog="python -m uydatos.fuentes", description=__doc__.splitlines()[0])
    ap.add_argument("accion", nargs="?", default="lista", choices=["lista", "estado", "licencias"])
    ap.add_argument("--baseline", type=Path, help="licencias: compara contra este informe y escribe qué cambió")
    ap.add_argument("--salida", type=Path, help="licencias: deja la lectura de hoy en este archivo")
    args = ap.parse_args(argv)
    if args.accion != "licencias" and (args.baseline or args.salida):
        ap.error("--baseline y --salida son de `licencias`")
    if args.accion == "licencias":
        return _informe_de_licencias(args.baseline, args.salida)
    if args.accion == "lista":
        for nombre in sorted(FUENTES):
            f = FUENTES[nombre]
            print(f"{nombre:<14} {f['tipo']:<9} {len(f['datasets']):>2} datasets  medido {f['medido']}")
        return 0
    for nombre in sorted(FUENTES):
        try:
            r = deriva(nombre)
        except (catalogo.CatalogoInvalido, OSError) as e:
            print(f"{nombre:<14} ERROR {e}")
            continue
        marca = "SE MOVIÓ" if r["movido"] else "igual"
        if r["movido"] and nombre in CADENCIA:
            marca = f"se movió ({CADENCIA[nombre]}, esperado)"
        print(f"{nombre:<14} {marca:<9} {r['motivo']}".rstrip())
        for d in r["detalle"]:
            if d["cambio"]:
                print(f"    {d['dataset']}  catálogo dice {d['modificado']}, medido {FUENTES[nombre]['medido']}")
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))
