"""Estadísticas del Observatorio del BPS ("BPS en Cifras"): menú, paneles e indicadores.

`https://observatorio.bps.gub.uy/DashboardNegocioWebRest/api/wsDashboardWeb` es la API JSON que
consume el tablero del BPS: POST con cuerpo JSON, sin clave. Medido el 13/12/2026, hora de Montevideo:

- `menu` (cuerpo `{}`): 91 nodos (16.000 bytes, sha256 `05d008f9…`), con `id`, `id_padre`, `orden`,
  `nombre` y, en algunos, `path`. Incluye días conmemorativos y nodos de prueba. **El menú crece**: el
  26/12/2026 eran 92, los mismos más el 92, «Trayectoria laboral migrantes».
- `panel` (cuerpo `{}`): 12 paneles (4.672 bytes, sha256 `05d466cc…`), con `bloques` (ids enteros) y
  el campo `previsualizaion`, con la errata de la API.
- `instancia_de_indicador` (cuerpo `{"pagina": N, "bloque": B, "filtro": null}`): una lista con un
  hit; el indicador vive en `_source`: `nombre`, `descripcion`, `datos` (filas) y `archivosSeries`
  (con `fechaUpload` en dd/mm/aaaa). De los 118 bloques que listan los paneles, 16 devolvieron datos;
  el resto, `[]` (medido el 13/12/2026). El bloque 2 se llama «Jubilciones» (así, con la errata) y
  trae 20 filas con Departamento, Valor, Importe $, Dólar, IPC e IMS; su `fechaUpload` es 06/03/2024.
  El fixture versionado conserva 18: se quitaron Colonia y San José porque sus importes en dólares
  validan como cédula por azar y `test_privacidad` no versiona eso.
- `series_por_paginas?paginas=N` devuelve `{"zip": "<base64>"}`: para N=1, 545.210 bytes de JSON y
  408.900 de ZIP, con archivos `.csv` que son XLSX (magic `PK`). El lector no lo baja: el tablero
  entrega los datos armados y el ZIP es la descarga completa de la página, para otro consumidor.

Las trampas, y por qué el lector las corta
------------------------------------------
1. **Una lista vacía no es un error**, pero tampoco un dato: un bloque sin datos devuelve `[]`. El
   lector devuelve `None` para un indicador vacío y no inventa filas.
2. **La respuesta es de Elasticsearch**: el payload está en `_source`; un hit sin `_source` se rechaza
   con su posición.
3. **`pagina` no siempre pagina**: en el bloque 2, la página 2 devuelve `[]`; el lector no deduce
   paginación ni la recorre.
4. **Los valores de `datos` son heterogéneos**: enteros, texto y `None` en la misma tabla (bloque 2:
   `Total` con 526.587 y `Treinta y Tres` con 7.268). El lector no convierte ni imputa.
5. **El menú trae días conmemorativos y de prueba**: el lector no filtra por nombre; filtrar es
   decisión de quien consulta.

Uso:
    python -m uydatos.bps_observatorio bajar menu.json menu
    python -m uydatos.bps_observatorio bajar jubilaciones.json instancia_de_indicador 2
    python -m uydatos.bps_observatorio leer jubilaciones.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Optional, Sequence

from uydatos import errores, red, registro
from uydatos.errores import DatosInvalidos

URL = "https://observatorio.bps.gub.uy/DashboardNegocioWebRest/api/wsDashboardWeb"
ENDPOINTS = ("menu", "panel", "instancia_de_indicador")
CHARSET = "utf-8"

_FECHA = re.compile(r"^\d{2}/\d{2}/\d{4}$")


class BpsObservatorioInvalido(DatosInvalidos):
    """La respuesta del Observatorio del BPS no tiene la forma que el lector exige."""


def _armar(endpoint: str, bloque: Optional[int], pagina: int) -> tuple[str, bytes]:
    """La URL y el cuerpo del pedido. Rechaza un endpoint o unos ids que no son del contrato."""
    if endpoint not in ENDPOINTS:
        raise BpsObservatorioInvalido(f"endpoint {endpoint!r}: los medidos son {', '.join(ENDPOINTS)}")
    cuerpo: dict[str, Any] = {}
    if endpoint == "instancia_de_indicador":
        if isinstance(bloque, bool) or not isinstance(bloque, int) or bloque < 0:
            raise BpsObservatorioInvalido(f"bloque {bloque!r}: se espera un entero de 0 en adelante")
        if isinstance(pagina, bool) or not isinstance(pagina, int) or pagina < 1:
            raise BpsObservatorioInvalido(f"pagina {pagina!r}: se espera un entero desde 1")
        cuerpo = {"pagina": pagina, "bloque": bloque, "filtro": None}
    return f"{URL}/{endpoint}", json.dumps(cuerpo).encode()


def pedido(endpoint: str = "menu", *, bloque: Optional[int] = None, pagina: int = 1):
    """El pedido armado. Los tests miran su `User-Agent`; `descargar()` sale por `red.pedir()`."""
    url, datos = _armar(endpoint, bloque, pagina)
    return red.pedido(url, datos=datos, cabeceras={"Content-Type": "application/json"})


def descargar(destino: Path, endpoint: str = "menu", *, bloque: Optional[int] = None, pagina: int = 1) -> Path:
    """POST a la API y guarda la respuesta cruda. **Única función que sale a la red.**

    **Términos de BPS** (https://bps.gub.uy/uso_internet): prohíben cualquier mecanismo automático de
    consulta o extracción de datos. Usarla en un script o en un proceso programado choca con eso; por la
    misma razón el lector no está en el control semanal (`SIN_VERIFICAR`).

    `endpoint` es uno de `menu`, `panel` e `instancia_de_indicador`; el último exige `bloque` y
    acepta `pagina`. El cuerpo de `instancia_de_indicador` manda `filtro: null`, como el tablero.
    """
    url, datos = _armar(endpoint, bloque, pagina)
    crudo = red.pedir(url, datos=datos, cabeceras={"Content-Type": "application/json"})
    destino = Path(destino)
    destino.write_bytes(crudo)
    return destino


def leer(ruta: Path) -> list[dict[str, Any]]:
    """Los `_source` de una respuesta guardada. Rechaza en vez de arreglar.

    Una página de error que llegue con código 200 no es JSON y se rechaza con su comienzo; un
    sobre de error (`{"error": ...}`) también.
    """
    ruta = Path(ruta)
    crudo = ruta.read_bytes()
    try:
        datos = errores.json_finito(crudo.decode(CHARSET))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise BpsObservatorioInvalido(
            f"{ruta.name}: no es JSON (empieza con {crudo[:60]!r}); una página de error llega con código 200"
        ) from None
    if isinstance(datos, dict) and "error" in datos:
        raise BpsObservatorioInvalido(f"{ruta.name}: la API respondió un error: {datos['error']!r}")
    if not isinstance(datos, list):
        raise BpsObservatorioInvalido(f"{ruta.name}: se esperaba una lista de hits y llegó {type(datos).__name__}")
    hits = []
    for n, hit in enumerate(datos, 1):
        if not isinstance(hit, dict) or not isinstance(hit.get("_source"), dict):
            raise BpsObservatorioInvalido(f"{ruta.name}: hit {n} sin `_source` ({type(hit).__name__})")
        hits.append(hit["_source"])
    return hits


def _entero(valor: Any, campo: str, n: int) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise BpsObservatorioInvalido(f"nodo {n}, `{campo}` {valor!r} no es un entero")
    return valor


def _texto(valor: Any, campo: str, n: int) -> str:
    if not isinstance(valor, str) or not valor.strip():
        raise BpsObservatorioInvalido(f"nodo {n}, `{campo}` {valor!r} no es texto")
    return " ".join(valor.split())


def menu(hits: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Los nodos del menú: `id`, `padre`, `orden`, `nombre` y `path` cuando la fuente lo trae.

    No filtra días conmemorativos ni nodos de prueba: son parte de lo que publica el tablero.
    """
    nodos = []
    for n, s in enumerate(hits, 1):
        nodo = {
            "id": _entero(s.get("id"), "id", n),
            "padre": _entero(s.get("id_padre"), "id_padre", n),
            "orden": _entero(s.get("orden"), "orden", n),
            "nombre": _texto(s.get("nombre"), "nombre", n),
        }
        if isinstance(s.get("path"), str) and s["path"]:
            nodo["path"] = s["path"]
        nodos.append(nodo)
    return nodos


def paneles(hits: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Los paneles: `id`, `nombre` y `bloques` (ids de indicador). La errata `previsualizaion` no se
    devuelve: es un campo del tablero, no un dato."""
    tableros = []
    for n, s in enumerate(hits, 1):
        bloques = s.get("bloques")
        if not isinstance(bloques, list) or not all(isinstance(b, int) and not isinstance(b, bool) for b in bloques):
            raise BpsObservatorioInvalido(f"panel {n}: `bloques` no es una lista de enteros ({bloques!r})")
        tableros.append(
            {
                "id": _entero(s.get("id"), "id", n),
                "nombre": _texto(s.get("nombre"), "nombre", n),
                "bloques": bloques,
            }
        )
    return tableros


def _fecha(valor: Any, n: int) -> str:
    if not isinstance(valor, str) or not _FECHA.match(valor):
        raise BpsObservatorioInvalido(f"archivo {n}: `fechaUpload` {valor!r} no es dd/mm/aaaa")
    return valor


def indicador(hits: list[dict[str, Any]]) -> Optional[dict[str, Any]]:
    """El indicador de una respuesta de `instancia_de_indicador`, o `None` si la lista vino vacía.

    Devuelve `nombre`, `descripcion`, `columnas`, `filas` (tal como vienen: los valores son
    heterogéneos y no se convierten), `id_pagina`, `id_bloque`, `filtro_sexo`, `filtro_departamento`,
    `fecha_upload` (la más nueva de `archivosSeries`) y `archivos` (`nombre`, `fecha`, `tamanio`).
    """
    if not hits:
        return None
    s = hits[0]
    for campo in ("nombre", "datos", "archivosSeries"):
        if campo not in s:
            raise BpsObservatorioInvalido(f"indicador sin `{campo}`; trae {sorted(s)}")
    nombre = _texto(s.get("nombre"), "nombre", 1)
    datos = s.get("datos")
    if not isinstance(datos, list) or not all(isinstance(fila, dict) for fila in datos):
        raise BpsObservatorioInvalido(f"indicador {nombre!r}: `datos` no es una lista de objetos")
    archivos_crudos = s.get("archivosSeries")
    if not isinstance(archivos_crudos, list):
        raise BpsObservatorioInvalido(f"indicador {nombre!r}: `archivosSeries` no es una lista")
    archivos = []
    for n, a in enumerate(archivos_crudos, 1):
        if not isinstance(a, dict) or not isinstance(a.get("nombre"), str) or not a["nombre"].strip():
            raise BpsObservatorioInvalido(f"indicador {nombre!r}, archivo {n}: sin `nombre`")
        archivo = {
            "nombre": a["nombre"],
            "fecha": _fecha(a.get("fechaUpload"), n),
            "tamanio": a.get("tamanio") if isinstance(a.get("tamanio"), int) else None,
        }
        archivos.append(archivo)
    fechas = [a["fecha"] for a in archivos]
    fecha_upload = max(fechas, key=lambda f: (f[6:], f[3:5], f[:2])) if fechas else None
    return {
        "nombre": nombre,
        "descripcion": " ".join(str(s.get("descripcion") or "").split()) or None,
        "columnas": list(datos[0]) if datos else [],
        "filas": datos,
        "id_pagina": s.get("id_pagina"),
        "id_bloque": s.get("id_bloque"),
        "filtro_sexo": bool(s.get("filtroDatosSexo")),
        "filtro_departamento": bool(s.get("filtroDatosDepartamento")),
        "fecha_upload": fecha_upload,
        "archivos": archivos,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.bps_observatorio", description=__doc__.splitlines()[0])
    ap.add_argument("orden", choices=["bajar", "leer"])
    ap.add_argument("archivo", type=Path)
    ap.add_argument("endpoint", nargs="?", default="menu", help="menu, panel o instancia_de_indicador")
    ap.add_argument("bloque", nargs="?", type=int, help="id de bloque para instancia_de_indicador")
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        if args.endpoint == "instancia_de_indicador" and args.bloque is None:
            ap.error("instancia_de_indicador necesita el id de bloque: bajar ind.json instancia_de_indicador 2")
        print(f"bajado {descargar(args.archivo, args.endpoint, bloque=args.bloque)}")
        return 0
    hits = leer(args.archivo)
    if args.endpoint == "panel":
        for p in paneles(hits):
            print(f"panel {p['id']}: {p['nombre']} · bloques {p['bloques']}")
    elif args.endpoint == "instancia_de_indicador":
        ind = indicador(hits)
        if ind is None:
            print("sin datos: ese bloque no publica un indicador")
            return 0
        print(f"{ind['nombre']} · {len(ind['filas'])} filas · fecha de subida {ind['fecha_upload'] or 'sin dato'}")
    else:
        nodos = menu(hits)
        print(f"{len(nodos)} nodos")
        for nodo in nodos[:10]:
            print(f"  {nodo['id']:>3} · {nodo['nombre']}")
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "bps_observatorio",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-13",
    "trampa": (
        "El menú trae días conmemorativos y nodos de prueba; de los 118 bloques de los paneles solo 16 "
        "devuelven datos (el resto, lista vacía) y la página 2 del bloque 2 también viene vacía; las "
        "respuestas son de Elasticsearch y el payload está en `_source`."
    ),
}


SIN_VERIFICAR = (
    "los términos de BPS (https://bps.gub.uy/uso_internet, leídos el 21/12/2026) prohíben cualquier mecanismo "
    "automático de consulta o extracción de datos, y el control de los lunes es eso: no se corre hasta tener "
    "autorización de BPS"
)
