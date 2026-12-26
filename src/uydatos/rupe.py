"""¿Este RUT o esta cédula está en el Registro Único de Proveedores del Estado (RUPE)?

La fuente es el dataset `arce-registro-unico-de-proveedores-del-estado-rupe-AAAA` del catálogo de datos
abiertos: un recurso por mes, consultado por su datastore. Medido el 13/12/2026, hora de Montevideo: el
recurso de noviembre de 2026 tiene 118.749 filas, con `identificacion_prov`, `denominacion_social_prov`,
`localidad_prov`, `departamento_prov`, `pais_prov` y `estado_prov` (`EN INGRESO`, `ACTIVO`, `BAJA DGI`,
entre otros).

Las trampas, y por qué el lector las corta
------------------------------------------
1. **Un dataset por año y un recurso por mes.** El vigente es el mes más alto **por el nombre**: la fecha de
   subida no sirve, porque un mes viejo se puede volver a subir. En enero el año nuevo puede no existir.
2. **La identificación está en solo dígitos** (RUT de 12, cédulas de 7 u 8; los proveedores del exterior
   traen letras). El filtro compara texto exacto: con puntos o guion daría cero filas. Si las filas
   uruguayas dejaran de ser dígitos, se rechaza antes de contestar «no figura».
3. **`estado_prov` es parte de la respuesta**: figurar no es estar habilitado.
4. Puede haber personas físicas: el lector solo contesta por un número dado. Un fallo de red no repite
   la URL, que lleva el número.
5. La forma se mira sobre una muestra de 100 filas: «no figura» quiere decir que ninguna fila dice
   exactamente ese número.

Uso:
    python -m uydatos.rupe <rut-o-cedula>
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from pathlib import Path
from typing import Optional, Sequence

from uydatos import catalogo, errores, registro, rut
from uydatos.errores import DatosInvalidos

DATASET = "arce-registro-unico-de-proveedores-del-estado-rupe-{anio}"
CAMPOS = ("identificacion_prov", "denominacion_social_prov", "estado_prov", "pais_prov")
_MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "setiembre", "octubre")
_MESES += ("noviembre", "diciembre")
_NOMBRE = re.compile(r"^Registro de Proveedores\s*-\s*(\w+)$", re.IGNORECASE)
_MUESTRA = 100


class RupeInvalido(DatosInvalidos):
    """El número pedido no es un RUT ni una cédula, o el registro no tiene la forma que el lector exige."""


def normalizar_documento(documento: str) -> str:
    """El número como lo guarda el registro. Rechaza uno cuyo dígito verificador no cierra."""
    digitos = re.sub(r"[.\-\s]", "", str(documento))
    if re.fullmatch(r"\d{12}", digitos) and rut.es_rut_valido(digitos):
        return digitos
    if re.fullmatch(r"\d{7,8}", digitos) and rut.es_ci_valida(digitos):
        return str(int(digitos))
    raise RupeInvalido("se espera un RUT de 12 dígitos o una cédula de 7 u 8, con el dígito verificador correcto")


def _mes(nombre: str) -> Optional[int]:
    encontrado = _NOMBRE.match(nombre.strip())
    if not encontrado:
        return None
    mes = encontrado.group(1).lower().replace("septiembre", "setiembre")
    return _MESES.index(mes) + 1 if mes in _MESES else None


def recurso_vigente(anio: Optional[int] = None) -> dict:
    """El recurso del último mes publicado: `id` y `mes` (`AAAA-MM`). **Sale a la red.**"""
    pedido = anio or date.today().year
    for a in (pedido, pedido - 1):
        try:
            recursos = catalogo.accion("package_show", id=DATASET.format(anio=a)).get("resources") or []
        except OSError as e:
            if getattr(e.__cause__, "code", None) != 404:
                raise
            continue
        meses = [(m, r["id"]) for r in recursos if (m := _mes(str(r.get("name") or "")))]
        if meses:
            mes, recurso = max(meses)
            return {"id": recurso, "mes": f"{a}-{mes:02d}"}
    raise RupeInvalido(f"el catálogo no publica el registro de {pedido} ni de {pedido - 1}")


def comprobar(recurso: str) -> dict:
    """Rechaza un recurso que cambió de forma; devuelve `filas` y `columnas`, sin datos de nadie."""
    muestra = catalogo.datastore_search(recurso, limite=_MUESTRA)
    faltan = [c for c in CAMPOS if c not in muestra["campos"]]
    if faltan or not muestra["filas"]:
        raise RupeInvalido(f"el registro llegó sin {', '.join(faltan) or 'filas'}: cambió de forma")
    locales = [str(f.get("identificacion_prov") or "") for f in muestra["filas"] if f.get("pais_prov") == "URUGUAY"]
    if not locales or not all(re.fullmatch(r"\d{7,12}", x) for x in locales):
        raise RupeInvalido("las identificaciones cambiaron de formato: no se puede afirmar que alguien no figure")
    return {"filas": muestra["total"], "columnas": muestra["campos"]}


def buscar(documento: str, anio: Optional[int] = None) -> dict:
    """Si un RUT o una cédula figura en el último mes publicado, y con qué estado. **Sale a la red.**"""
    numero = normalizar_documento(documento)
    recurso = recurso_vigente(anio)
    comprobar(recurso["id"])
    try:
        filas = catalogo.datastore_search(recurso["id"], limite=100, filtros={"identificacion_prov": numero})["filas"]
    except OSError:
        # El mensaje original trae la URL, y la URL trae el número consultado.
        raise OSError("no se pudo consultar el registro de proveedores en el catálogo") from None
    return {
        "figura": bool(filas),
        "proveedores": [
            {
                "denominacion": f.get("denominacion_social_prov"),
                "estado": f.get("estado_prov"),
                "localidad": f.get("localidad_prov") or None,
                "departamento": f.get("departamento_prov") or None,
                "pais": f.get("pais_prov"),
            }
            for f in filas
        ],
        "recurso": recurso["id"],
        "mes": recurso["mes"],
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.rupe", description=(__doc__ or "").split("\n")[0])
    ap.add_argument("documento")
    args = ap.parse_args(argv)
    try:
        r = buscar(args.documento)
    except (DatosInvalidos, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    print(f"{'figura' if r['figura'] else 'no figura'} en el registro de {r['mes']}")
    for p in r["proveedores"]:
        print(f"{p['estado']}: {p['denominacion']}")
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


def origen(anio: int) -> dict:
    """Quién publica el registro de `anio` y bajo qué licencia. No hay sello de archivo: se consulta, no se baja.
    **Sale a la red.**"""
    return catalogo.origen(DATASET.format(anio=anio))


REGISTRO: registro.Fuente = {
    "lector": "rupe",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-13",
    "trampa": (
        "Un dataset por año y un recurso por mes: el vigente es el mes más alto por el nombre, no el último "
        "subido. La identificación va en solo dígitos y con puntos el filtro devuelve cero filas."
    ),
}


def verificar_fuente(d: Path) -> dict:
    return registro.sin_personas(d / "json", comprobar(recurso_vigente()["id"]))
