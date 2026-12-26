"""¿Esta cédula figura en la lista de Personas Expuestas Políticamente de SENACLAFT?

La fuente es el dataset `senaclaft-personas_expuestas_politicamente` del catálogo de datos abiertos,
consultado fila a fila por su datastore. Medido el 13/12/2026, hora de Montevideo: 5.595 filas, campos
`CI`, `NOMBRE`, `CARGO` y `ORGANISMO`, recurso CSV modificado el 10/12/2026.

Las trampas, y por qué el lector las corta
------------------------------------------
1. **La cédula está guardada en solo dígitos** (5.573 de 8 y 22 de 7). El filtro del datastore compara
   texto exacto: buscar con puntos y guion devuelve cero filas aunque la persona esté, y eso se lee como
   «no es PEP». El lector normaliza antes de preguntar y valida el dígito verificador.
2. **Si la lista cambiara de formato, todo el mundo dejaría de figurar.** Antes de responder se miran
   filas reales: si sus cédulas no son solo dígitos, se rechaza.
3. «No figura» es de la copia publicada en la fecha que se devuelve. No es un certificado.
4. Son datos personales: el lector solo contesta por una cédula dada. No busca por nombre ni lista, y un
   fallo de red no repite la URL, que lleva la cédula.
5. La forma se mira sobre una muestra de 20 filas: «no figura» quiere decir que ninguna fila dice
   exactamente esa cédula.

Uso:
    python -m uydatos.senaclaft_pep <cédula>
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Optional, Sequence

from uydatos import catalogo, errores, registro, rut
from uydatos.errores import DatosInvalidos

DATASET = "senaclaft-personas_expuestas_politicamente"
CAMPOS = ("CI", "NOMBRE", "CARGO", "ORGANISMO")
_GUARDADA = re.compile(r"\d{7,8}")
_MUESTRA = 20


class PepInvalido(DatosInvalidos):
    """La cédula pedida no es una cédula, o la lista no tiene la forma que el lector exige."""


def normalizar_ci(documento: str) -> str:
    """La cédula como la guarda la lista: solo dígitos. Rechaza un dígito verificador que no cierra."""
    digitos = re.sub(r"[.\-\s]", "", str(documento))
    if not _GUARDADA.fullmatch(digitos):
        raise PepInvalido("se espera una cédula de 7 u 8 dígitos, con o sin puntos y guion")
    if not rut.es_ci_valida(digitos):
        raise PepInvalido("la cédula no pasa el dígito verificador: revisá el número antes de consultar")
    return str(int(digitos))


def recurso_vigente() -> dict:
    """El recurso CSV de la lista: `id` y `modificado`. **Sale a la red.**"""
    recursos = catalogo.accion("package_show", id=DATASET).get("resources") or []
    csv = [r for r in recursos if str(r.get("format", "")).upper() == "CSV"]
    if len(csv) != 1:
        raise PepInvalido(f"{DATASET}: {len(csv)} recursos CSV, se esperaba 1")
    modificado = str(csv[0].get("last_modified") or "")[:10]
    return {"id": csv[0]["id"], "modificado": modificado or None}


def comprobar(recurso: str) -> dict:
    """Rechaza un recurso que cambió de forma; devuelve `filas` y `columnas`, sin datos de nadie."""
    muestra = catalogo.datastore_search(recurso, limite=_MUESTRA)
    faltan = [c for c in CAMPOS if c not in muestra["campos"]]
    if faltan or not muestra["filas"]:
        raise PepInvalido(f"la lista llegó sin {', '.join(faltan) or 'filas'}: cambió de forma")
    if not all(_GUARDADA.fullmatch(str(f.get("CI") or "")) for f in muestra["filas"]):
        raise PepInvalido("las cédulas de la lista cambiaron de formato: no se puede afirmar que alguien no figure")
    return {"filas": muestra["total"], "columnas": muestra["campos"]}


def buscar(documento: str) -> dict:
    """Si una cédula figura en la lista, y con qué cargos. **Sale a la red.**"""
    ci = normalizar_ci(documento)
    recurso = recurso_vigente()
    comprobar(recurso["id"])
    try:
        filas = catalogo.datastore_search(recurso["id"], limite=100, filtros={"CI": ci})["filas"]
    except OSError:
        # El mensaje original trae la URL, y la URL trae la cédula consultada.
        raise OSError("no se pudo consultar la lista PEP en el catálogo") from None
    return {
        "figura": bool(filas),
        "cargos": [{"nombre": f["NOMBRE"], "cargo": f["CARGO"], "organismo": f["ORGANISMO"]} for f in filas],
        "recurso": recurso["id"],
        "modificado": recurso["modificado"],
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.senaclaft_pep", description=(__doc__ or "").split("\n")[0])
    ap.add_argument("cedula")
    args = ap.parse_args(argv)
    try:
        r = buscar(args.cedula)
    except (DatosInvalidos, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    print(f"{'figura' if r['figura'] else 'no figura'} en la lista modificada el {r['modificado']}")
    for c in r["cargos"]:
        print(f"{c['cargo']} - {c['organismo']}")
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


def origen() -> dict:
    """Quién publica la lista y bajo qué licencia. No hay sello de archivo: se consulta, no se baja.
    **Sale a la red.**"""
    return catalogo.origen(DATASET)


REGISTRO: registro.Fuente = {
    "lector": "senaclaft_pep",
    "tipo": "catalogo",
    "datasets": (DATASET,),
    "recurso": None,
    "medido": "2026-12-13",
    "trampa": (
        "La cédula está en solo dígitos: buscada con puntos y guion devuelve cero filas, que se lee como «no es PEP»."
    ),
}


def verificar_fuente(d: Path) -> dict:
    recurso = recurso_vigente()["id"]
    return registro.sin_personas(d / "pep.json", comprobar(recurso))
