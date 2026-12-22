"""El sello que cierra un informe: de donde salio el numero y de cuando es.

Hoy la trazabilidad esta repartida: `fuente` y `bajado` escritos a mano en cada herramienta del
servidor MCP, el sha256 a mano en los tests de red, y `cache.sello()` en el propio servidor. Aca
se vuelve una sola cosa: el mismo sello para cualquier informe que use el paquete.
"""

from __future__ import annotations

import hashlib
from datetime import datetime
from pathlib import Path
from typing import Optional, TypedDict


class Sello(TypedDict):
    """Lo que hay que poder citar de un numero: quien lo publica y de cuando es la copia.

    `proveedor`, `licencia` y `licencia_url` son la nota de origen que pide la Licencia de Datos
    Abiertos de Uruguay (nombre del proveedor, referencia a la licencia, referencia al conjunto; el
    conjunto ya va en `fuente` y `url`). Valen lo que la fuente declara: `None` es «nadie lo leyó de
    la fuente», no «es libre». `catalogo.origen()` los lee de un dataset del catálogo.

    `transformacion` es la mención de cambios que pide la misma licencia: qué se calculó sobre la
    copia (una suma, un promedio, un cambio de base). El sello de una copia lo trae en `None`; una
    cifra calculada lo marca con `transformado()`."""

    fuente: str
    proveedor: Optional[str]
    licencia: Optional[str]
    licencia_url: Optional[str]
    url: Optional[str]
    bajado: Optional[str]
    sha256: Optional[str]
    bytes: Optional[int]
    filas: Optional[int]
    transformacion: Optional[str]


def sha256(ruta: Path) -> str:
    """El sha256 de un archivo, de a bloques para no cargar 12 MB en memoria."""
    h = hashlib.sha256()
    with Path(ruta).open("rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def sello(
    fuente: str,
    *,
    ruta: Optional[Path] = None,
    url: Optional[str] = None,
    filas: Optional[int] = None,
    bajado: Optional[datetime] = None,
    proveedor: Optional[str] = None,
    licencia: Optional[str] = None,
    licencia_url: Optional[str] = None,
) -> Sello:
    """Arma el sello. Con `ruta`, el sha256 y la fecha salen del archivo; `bajado` los puede pisar.

    Una `ruta` que no existe se rechaza: un sello sin sha256 de un archivo que se dijo tener no es un
    sello, es una cita sin respaldo.

    `proveedor`, `licencia` y `licencia_url` se copian tal cual: acá no se supone ninguna licencia."""
    origen = {"proveedor": proveedor, "licencia": licencia, "licencia_url": licencia_url}
    if ruta is not None:
        p = Path(ruta)
        if not p.is_file():
            raise FileNotFoundError(f"{p}: no se puede sellar un archivo que no está")
        bajado = bajado or datetime.fromtimestamp(p.stat().st_mtime)
        return {
            "fuente": fuente,
            **origen,
            "url": url,
            "bajado": bajado.isoformat(timespec="minutes"),
            "sha256": sha256(p),
            "bytes": p.stat().st_size,
            "filas": filas,
            "transformacion": None,
        }
    return {
        "fuente": fuente,
        **origen,
        "url": url,
        "bajado": bajado.isoformat(timespec="minutes") if bajado else None,
        "sha256": None,
        "bytes": None,
        "filas": filas,
        "transformacion": None,
    }


def transformado(s: Sello, como: str) -> Sello:
    """Un sello nuevo para una cifra calculada sobre la copia de `s`: dice qué se hizo con ella.

    `s` no se toca. Si ya traía una transformación, la nueva se agrega después (`a; b`). Una
    descripción vacía se rechaza: un sello que dice «transformado» sin decir cómo no cita nada."""
    if not isinstance(como, str) or not como.strip():
        raise ValueError("la transformación necesita una descripción")
    previa = s.get("transformacion")
    return {**s, "transformacion": f"{previa}; {como.strip()}" if previa else como.strip()}


def como_linea(s: Sello) -> str:
    """El sello en una linea, para el pie de un informe."""
    partes = [s["fuente"]]
    # `.get`: un sello armado antes de la nota de origen, o por otro programa, no trae estos campos.
    if s.get("proveedor") and s["proveedor"] not in s["fuente"]:
        partes.append(s["proveedor"])
    if s["bajado"]:
        partes.append(f"bajado {s['bajado'].replace('T', ' ')}")
    if s["filas"] is not None:
        partes.append(f"{s['filas']:,} filas".replace(",", "."))
    if s["sha256"]:
        partes.append(f"sha256:{s['sha256'][:12]}")
    if s["bytes"] is not None:
        partes.append(f"{s['bytes']:,} bytes".replace(",", "."))
    if s.get("transformacion"):
        partes.append(f"transformado: {s['transformacion']}")
    if s.get("licencia"):
        partes.append(f"licencia {s['licencia']}")
    if s["url"]:
        partes.append(s["url"])
    return " · ".join(partes)
