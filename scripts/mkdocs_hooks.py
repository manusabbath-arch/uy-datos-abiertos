"""Ajustes del Markdown al construir el sitio.

Los enlaces que en GitHub salen de `docs/` (`../README.md`) no existen dentro de `docs_dir`:
se reescriben a la copia canónica del repositorio. Las citas `[1]` de las mediciones las
toma mkdocstrings/autorefs como identificadores: se convierten en footnotes de Markdown
solo en el HTML generado. No cambia los archivos en disco.
"""

from __future__ import annotations

import re

from mkdocs.plugins import event_priority

REPO = "https://github.com/manusabbath-arch/uy-datos-abiertos/blob/main"

_ENLACE_PADRE = re.compile(r"\]\(\.\./([^)]+)\)")
_FUENTE_NUMERADA = re.compile(r"^\[(\d+)\] (https?://\S+)\s*$", re.MULTILINE)
_CITA = re.compile(r"(?<!\^)\[(\d+)\](?!\()")


def _citas(markdown: str) -> str:
    anterior = None
    while anterior != markdown:
        anterior = markdown
        markdown = _CITA.sub(r"[^\1]", markdown)
    return markdown


@event_priority(100)
def on_page_markdown(markdown: str, **kwargs) -> str:
    markdown = _ENLACE_PADRE.sub(lambda m: f"]({REPO}/{m.group(1)})", markdown)
    if _FUENTE_NUMERADA.search(markdown):
        markdown = _FUENTE_NUMERADA.sub(r"[^\1]: \2", markdown)
        markdown = _citas(markdown)
    return markdown
