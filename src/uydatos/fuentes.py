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
"""

from __future__ import annotations

import argparse
import sys
from typing import Optional, Sequence

from uydatos import (
    catalogo,
    registro,
)
from uydatos.registro import Fuente

# Las filas de los lectores que todavía no se declaran en su módulo. Un lector nuevo no entra acá:
# declara `REGISTRO` en su archivo (ver `uydatos.registro`) y se suma solo, al final de esta tabla.
_CENTRALES: dict[str, Fuente] = {
    "catalogo": {
        "lector": "catalogo",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": "Las URLs de descarga cambian cuando el organismo resube un archivo.",
    },
    "hojas": {
        "lector": "hojas",
        "tipo": "archivo",
        "datasets": (),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": (
            "El formato que declara el catálogo miente: 23 de 24 recursos «XLS» son XLSX. El motor "
            "sale de la firma del archivo, no del metadato."
        ),
    },
    "ideuy": {
        "lector": "ideuy",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": (
            "Ante lo que no encuentra devuelve el centro de la localidad, una puerta vecina u otra calle, sin error."
        ),
    },
    "capas": {
        "lector": "capas",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-13",
        "trampa": (
            "La capa «balnearios» son 1.110 planos de fraccionamiento de 206 balnearios, con nombres de propietarios "
            "que no se piden. Los asentamientos son de 2014 y traen los departamentos mal codificados."
        ),
    },
    "limites": {
        "lector": "limites",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": (
            "Hay 20 polígonos de departamentos: uno es el límite contestado con Brasil, con el "
            "código de Artigas. Sin srsName=EPSG:4326 la capa llega en metros y ningún punto cae adentro."
        ),
    },
    "mides": {
        "lector": "mides",
        "tipo": "catalogo",
        "datasets": (),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": ("El CSV viene en cp1252, no en UTF-8: leerlo mal convierte la ñ en basura y no falla."),
    },
    "observatorio": {
        "lector": "observatorio",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": (
            "La copia del catálogo quedó en 2019; la página viva llega a 2024. Dos formatos de "
            "número (las páginas viejas usan punto decimal y se rechazan), `-` y `.` son «sin dato», "
            "las filas «Total» van mezcladas y los mapas por departamento muestran un solo año."
        ),
    },
    "opp_fdi": {
        "lector": "opp_fdi",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-14",
        "trampa": (
            "Un departamento o año sin datos devuelve una página válida con todo en 0; un mes que no terminó "
            "viene en 0 y no vacío; el financiamiento OPP no es el costo de la obra."
        ),
    },
    "arce_adjudicaciones": {
        "lector": "arce_adjudicaciones",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-14",
        "trampa": (
            "El RSS corta en 1.000 publicaciones sin avisar (sin inciso son cuatro días); el monto puede ser una "
            "tarifa (1,00 HORA) y no el contrato; un proveedor extranjero no trae RUT."
        ),
    },
}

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


def main(argv: Optional[Sequence[str]] = None) -> int:
    """`python -m uydatos.fuentes` lista el manifiesto; `... estado` pregunta al catálogo."""
    ap = argparse.ArgumentParser(prog="python -m uydatos.fuentes", description=__doc__.splitlines()[0])
    ap.add_argument("accion", nargs="?", default="lista", choices=["lista", "estado"])
    args = ap.parse_args(argv)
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
    sys.exit(main())
