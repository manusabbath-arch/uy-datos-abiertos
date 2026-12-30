"""Recursos del catálogo de datos abiertos de Uruguay (catalogodatos.gub.uy, CKAN).

Las URLs de descarga de un dataset cambian cuando el organismo vuelve a subir un archivo. En vez
de fijarlas, se le pregunta al catálogo con `package_show` cuáles son las vigentes.

Uso:
    python -m uydatos.catalogo inia-precipitacion-temps-extremas-sg
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Optional, Sequence

from uydatos import errores, red, registro
from uydatos.errores import DatosInvalidos

API = "https://catalogodatos.gub.uy/api/3/action/package_show"


class CatalogoInvalido(DatosInvalidos):
    """La respuesta del catálogo no cumple el contrato de CKAN."""


ACCIONES = "https://catalogodatos.gub.uy/api/3/action/"


def _pedir_json(url: str, nombre: str) -> dict:
    """El cuerpo de una acción como objeto JSON. **Sale a la red.** Lo que no lo es, se rechaza."""
    cuerpo = red.pedir(url)
    try:
        crudo = json.loads(cuerpo.decode("utf-8"))
    except ValueError:
        # CKAN en mantenimiento contesta 200 con HTML. Sin la URL: puede llevar un filtro con datos.
        raise CatalogoInvalido(f"{nombre}: el catalogo no respondio JSON") from None
    if not isinstance(crudo, dict):
        raise CatalogoInvalido(f"{nombre}: el catalogo no respondio un objeto JSON")
    return crudo


def accion(nombre: str, *, base: str = ACCIONES, **parametros) -> dict:
    """Llama una accion de la API de CKAN y devuelve `result`, o levanta si `success` es falso.

        accion("package_show", id="inia-precipitacion-temps-extremas-sg")

    **Sale a la red.** El `User-Agent` y los reintentos los pone `uydatos.red`. Se le pasan los
    parametros tal como los espera CKAN (`q`, `fq`, `rows`, `facet.field`, ...) en vez de armar la
    consulta a mano: la sintaxis de `q` es una trampa medida (ver `buscar()`).

    `base` es la raiz de acciones de un CKAN, con la barra final. El catalogo nacional no es el
    unico: OSE publica el suyo en `https://datos.ose.com.uy/api/3/action/` con 28 datasets que no
    estan en catalogodatos.gub.uy (medido el 2026-10-25). El parametro es keyword-only para que no
    choque con los de CKAN, que van por `**parametros`.
    """
    import urllib.parse

    url = f"{base}{nombre}?{urllib.parse.urlencode(parametros)}"
    crudo = _pedir_json(url, nombre)
    if not crudo.get("success"):
        raise CatalogoInvalido(
            f"{nombre}: el catalogo respondio success={crudo.get('success')!r}: {crudo.get('error')}"
        )
    return crudo["result"]


def parsear_busqueda(resultado: dict) -> dict:
    """De un `result` de `package_search`, el conteo, los facets y los datasets.

    El `count` es la cantidad de datasets que cumplen la consulta ENTERA, no los de esta pagina:
    es el unico numero de la respuesta que se puede citar. `facets` trae las organizaciones y los
    formatos de toda la busqueda, tambien completos.
    """
    return {
        "total": resultado["count"],
        "organizaciones": resultado.get("facets", {}).get("organization", {}),
        "formatos": resultado.get("facets", {}).get("res_format", {}),
        "datasets": [
            {
                "nombre": d["name"],
                "titulo": d.get("title", ""),
                "organizacion": (d.get("organization") or {}).get("name", ""),
                "modificado": d.get("metadata_modified", ""),
                "formatos": sorted({(r.get("format") or "").upper() for r in d.get("resources", [])}),
            }
            for d in resultado["results"]
        ],
    }


def variantes_de_formato(formato: str) -> list[str]:
    """Los valores de `res_format` del catálogo que son `formato` sin importar mayúsculas.

    **Sale a la red** (una búsqueda sin filas, solo con el facet). El filtro de CKAN distingue
    mayúsculas y el catálogo mezcla: medido el 10/10/2026, 21 recursos «GeoJSON» y ninguno «GEOJSON»;
    «csv zip» junto a «CSV ZIP». Si no aparece ninguno se devuelve el formato en mayúsculas, que es lo
    más común, y la búsqueda dará 0 por un motivo real.
    """
    r = accion("package_search", rows=0, **{"facet.field": '["res_format"]', "facet.limit": "-1"})
    existentes = (r.get("facets") or {}).get("res_format") or {}
    variantes = sorted(f for f in existentes if f.strip().lower() == formato.strip().lower())
    return variantes or [formato.upper()]


def _filtro_formato(variantes: list[str]) -> str:
    def citar(v: str) -> str:
        return f'"{v}"' if any(c in v for c in ' ():"') else v

    if len(variantes) == 1:
        return f"res_format:{citar(variantes[0])}"
    return "res_format:(" + " OR ".join(f'"{v}"' for v in variantes) + ")"


def formatos() -> dict[str, int]:
    """El histograma de `res_format` de TODO el catálogo. **Sale a la red.**

    El facet viene completo aunque `rows=0`, así que no hay que paginar para contar formatos: una
    sola petición. Medido el 2026-10-17 sobre 2.777 datasets.
    """
    r = accion(
        "package_search",
        q="*:*",
        rows=0,
        **{"facet.field": '["res_format"]', "facet.limit": "-1"},
    )
    return dict((r.get("facets") or {}).get("res_format") or {})


def nombres() -> list[str]:
    """Los nombres de dataset de `package_list`. **Sale a la red.**

    Medido el 2026-10-17: 2.777. El 2026-10-09 eran 2.779: el total **puede bajar**, así que un
    test que lo afirme como piso también envejece.
    """
    r = accion("package_list")
    if not isinstance(r, list) or not r:
        raise CatalogoInvalido(f"package_list devolvió {type(r).__name__} vacío, se esperaba una lista de nombres")
    return r


def todos(por_pagina: int = 1000) -> list[str]:
    """Los nombres de dataset que devuelve `package_search`, paginando. **Sale a la red.**

    Medido el 2026-10-17: 2.716, contra 2.777 de `package_list`. El buscador no ve el catálogo
    entero; la diferencia se pide con `faltantes()`.
    """
    nombres: list[str] = []
    anterior: Optional[list[str]] = None
    while True:
        r = accion("package_search", q="*:*", rows=por_pagina, start=len(nombres))
        total = r.get("count")
        if not isinstance(total, int):
            raise CatalogoInvalido(f"package_search sin un `count` entero: {total!r}")
        pagina = [d["name"] for d in r.get("results", [])]
        if not pagina:
            break
        if pagina == anterior:
            raise CatalogoInvalido(
                f"package_search devolvió la misma página dos veces en start={len(nombres)}: "
                f"{len(nombres)} nombres de {total}"
            )
        anterior = pagina
        nombres.extend(pagina)
        if len(nombres) >= total:
            break
    return nombres


def faltantes() -> dict:
    """Qué datasets de `package_list` no aparecen en `package_search`. **Sale a la red.**

    Los dos endpoints del mismo catálogo no cuentan lo mismo: medido el 2026-10-17, 2.777 contra
    2.716. Si la búsqueda devolviera un nombre que la lista no tiene, el catálogo cambió de forma y
    se rechaza en vez de devolver una diferencia con signo raro.
    """
    en_lista = set(nombres())
    en_busqueda = set(todos())
    sobra = sorted(en_busqueda - en_lista)
    if sobra:
        raise CatalogoInvalido(
            f"package_search devolvió {len(sobra)} datasets que no están en package_list: {sobra[:3]}"
        )
    return {
        "en_lista": len(en_lista),
        "en_busqueda": len(en_busqueda),
        "faltan": sorted(en_lista - en_busqueda),
    }


def buscar(
    texto: str = "",
    *,
    organizacion: Optional[str] = None,
    formato: Optional[str] = None,
    filas: int = 10,
    desde: int = 0,
) -> dict:
    """Busca datasets. `texto` es libre; `organizacion` y `formato` se filtran por campo.

    **Sale a la red.** No buscar por etiqueta con `texto`: medido el 2026-10-09,
    `fq=tags:clima` devuelve **0** (la etiqueta no existe, no es que no haya datos) mientras
    `fq=organization:inumet` devuelve **7**. Un 0 de una busqueda no es un dato hasta probarlo con
    otra consulta.
    """
    partes = []
    if organizacion:
        partes.append(f"organization:{organizacion}")
    if formato:
        partes.append(_filtro_formato(variantes_de_formato(formato)))
    parametros = {
        "q": texto,
        "rows": max(1, min(filas, 100)),
        "start": max(0, desde),
        "facet.field": '["organization", "res_format"]',
    }
    if partes:
        parametros["fq"] = " ".join(partes)
    return parsear_busqueda(accion("package_search", **parametros))


def datastore_search(
    recurso: str, *, limite: int = 100, desde: int = 0, base: str = ACCIONES, filtros: Optional[dict[str, str]] = None
) -> dict:
    """Consulta las filas de un recurso ya cargado en el datastore de CKAN. **Sale a la red.**

    Medido el 2026-10-09 sobre el recurso de temperatura de INUMET (`f800fc53...`): `total`
    332.071 y campos `_id`, `fecha`, `estacion_id`, `temp_aire`. **Todos los campos vuelven como
    texto** y `total` incluye la fila del encabezado: quien los use tiene que convertir y
    descontar. No todos los recursos estan cargados en el datastore.

    `filtros` es el `filters` de CKAN: columna -> valor exacto. **Los valores van como texto**,
    siempre: en el CKAN de OSE los campos estan tipados `text` incluso cuando son años, y filtrar
    `{"ANIO": 2025}` con un entero devuelve **HTTP 409**; con `"2025"` anda (medido el 2026-10-25).
    """
    extra = {"filters": json.dumps(filtros)} if filtros else {}
    r = accion(
        "datastore_search",
        base=base,
        resource_id=recurso,
        limit=max(1, min(limite, 1000)),
        offset=max(0, desde),
        **extra,
    )
    return {
        "total": r["total"],
        "campos": [f["id"] for f in r.get("fields", [])],
        "filas": r.get("records", []),
    }


def parsear_package_show(crudo: dict) -> list[dict]:
    """De una respuesta de `package_show`, la lista de recursos con `nombre`, `url`, `formato`
    y `modificado`. Rechaza una respuesta con `success` falso o sin recursos."""
    if not crudo.get("success"):
        raise CatalogoInvalido(f"el catálogo respondió success={crudo.get('success')!r}: {crudo.get('error')}")
    recursos = (crudo.get("result") or {}).get("resources") or []
    if not recursos:
        raise CatalogoInvalido("el dataset no tiene recursos")
    return [
        {
            "nombre": r.get("name") or "",
            "url": r.get("url") or "",
            "formato": (r.get("format") or "").upper(),
            "modificado": r.get("last_modified") or r.get("metadata_modified") or "",
        }
        for r in recursos
    ]


def _texto(donde: dict, campo: str) -> Optional[str]:
    valor = donde.get(campo)
    if valor is None:
        return None
    if not isinstance(valor, str):
        raise CatalogoInvalido(f"`{campo}` llegó como {type(valor).__name__}, no como texto")
    return valor.strip() or None


def parsear_origen(crudo: dict) -> dict:
    """De una respuesta de `package_show`, quién publica el dataset y bajo qué licencia:
    `proveedor`, `licencia` (el `license_id` de CKAN) y `licencia_url`.

    Devuelve lo que el catálogo declara, sin traducir: `notspecified` y `other` son licencias que el
    portal admite, y lo que falta queda en `None`. Rechaza `success` falso y un campo que no es texto.
    """
    if not crudo.get("success"):
        raise CatalogoInvalido(f"el catálogo respondió success={crudo.get('success')!r}: {crudo.get('error')}")
    resultado = crudo.get("result") or {}
    organizacion = resultado.get("organization") or {}
    if not isinstance(organizacion, dict):
        raise CatalogoInvalido(f"`organization` llegó como {type(organizacion).__name__}, no como objeto")
    return {
        "proveedor": _texto(organizacion, "title") or _texto(organizacion, "name"),
        "licencia": _texto(resultado, "license_id"),
        "licencia_url": _texto(resultado, "license_url"),
    }


def origen(dataset: str, *, base: str = ACCIONES, con_evidencia: bool = False) -> dict:
    """La nota de origen de un dataset, lista para `procedencia.sello(..., **origen)`. **Sale a la red.**

    La licencia se lee por dataset y no por lector: `ursea` usa un dataset que publica ANCAP.
    Para auditar la consulta, `con_evidencia=True` agrega la URL y fecha de revisión a la nota;
    no son la fecha de publicación ni la de descarga del recurso. Usá la nota básica para `sello`.
    """
    url = f"{base}package_show?{red.codificar({'id': dataset})}"
    nota = parsear_origen(_pedir_json(url, "package_show"))
    if con_evidencia:
        nota.update(evidencia=url, fecha_revision=date.today().isoformat())
    return nota


def recursos(dataset: str, *, base: str = ACCIONES) -> list[dict]:
    """Los recursos vigentes de un dataset. **Sale a la red.**

    `base` permite apuntar a otro CKAN (ver `accion()`). Quien necesite el `size` o el `hash` que
    declara CKAN por recurso —para no bajar un archivo que no cambió— los tiene en el `result`
    crudo de `accion("package_show", ...)`: acá se devuelven solo los cuatro campos del contrato.
    """
    url = f"{base}package_show?{red.codificar({'id': dataset})}"
    return parsear_package_show(_pedir_json(url, "package_show"))


def bajar_recurso(url: str, destino: Path) -> Path:
    """Baja un recurso a `destino`. **Sale a la red.**"""
    return red.bajar(url, destino)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.catalogo", description=__doc__.splitlines()[0])
    ap.add_argument("dataset", nargs="?", help="el id de un dataset, para ver sus recursos")
    ap.add_argument("--formatos", action="store_true", help="el histograma de formatos de todo el catálogo")
    ap.add_argument("--faltantes", action="store_true", help="los datasets que el buscador no ve")
    args = ap.parse_args(argv)
    if args.formatos:
        for formato, cuantos in sorted(formatos().items(), key=lambda kv: -kv[1]):
            print(f"{cuantos:>6}  {formato}")
        return 0
    if args.faltantes:
        r = faltantes()
        print(f"en_lista {r['en_lista']} · en_busqueda {r['en_busqueda']} · faltan {len(r['faltan'])}")
        print("\n".join(r["faltan"]))
        return 0
    if not args.dataset:
        ap.print_help()
        return 2
    for r in recursos(args.dataset):
        print(f"{r['formato']:5} {r['modificado'][:10]}  {r['nombre']}\n      {r['url']}")
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "catalogo",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-10-17",
    "trampa": "Las URLs de descarga cambian cuando el organismo resube un archivo.",
}


SIN_VERIFICAR = "no es una fuente: se mide con `python -m uydatos.catalogo --faltantes`"
