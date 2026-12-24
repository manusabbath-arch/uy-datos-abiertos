"""Genera los documentos derivados del repositorio: `llms.txt` y `docs/fallos.md`.

Uso:
    python scripts/generar_docs.py          # escribe los dos archivos
    python scripts/generar_docs.py --check  # sale 1 si alguno quedó desactualizado

`llms.txt` sale de la tabla de módulos de `README.md` (y se controla contra `fuentes.FUENTES`):
una línea por lector, con su fuente, lo que trae y su trampa principal. `docs/fallos.md` sale de
`docs/fallos.json`. Ninguno de los dos se edita a mano.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Optional, Sequence

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from uydatos import fuentes  # noqa: E402

BASE = "https://raw.githubusercontent.com/manusabbath-arch/uy-datos-abiertos/main"
# Una fila de la tabla de módulos del README: | `uydatos.<modulo>` | fuente | qué trae | trampa |
FILA_MODULO = re.compile(r"^\|\s*`uydatos\.([a-z0-9_]+)`\s*\|(.+?)\|(.+?)\|(.+?)\|$", re.MULTILINE)
CABECERA_GENERADA = "<!-- Generado por scripts/generar_docs.py; no editar a mano. -->"


def _filas_readme() -> list[dict[str, str]]:
    texto = (RAIZ / "README.md").read_text(encoding="utf-8")
    filas = []
    for modulo, fuente, trae, trampa in FILA_MODULO.findall(texto):
        filas.append(
            {
                "modulo": modulo,
                "fuente": fuente.strip(),
                "trae": trae.strip(),
                "trampa": trampa.strip(),
            }
        )
    faltan = sorted(set(fuentes.FUENTES) - {f["modulo"] for f in filas})
    if faltan:
        raise SystemExit(f"README.md no tiene fila para: {', '.join(faltan)}")
    return sorted(filas, key=lambda f: f["modulo"])


def generar_llms_txt() -> str:
    """El mapa compacto para agentes: qué es uydatos, dónde está cada documento y los lectores."""
    filas = _filas_readme()
    cantidad = len(fuentes.FUENTES)
    lineas = [
        "# uydatos",
        "",
        f"> Lectores estrictos de datos públicos de Uruguay y la región, en Python puro y sin "
        f"dependencias: {cantidad} lectores que rechazan en vez de arreglar.",
        "",
        "uydatos lee fuentes públicas de Uruguay y la región (BCU, INE, INUMET, OSE, Parlamento, "
        "compras del Estado, Intendencia de Montevideo, entre otras) y documenta las trampas de cada "
        "una: si el dato no cumple el contrato, levanta una excepción con el motivo en vez de "
        "devolver una serie creíble pero falsa. Un vacío es nulo, nunca cero.",
        "",
        "Los datos no son del paquete: cada fuente tiene su proveedor, su licencia y sus condiciones "
        "de uso. Para citar el paquete está `CITATION.cff`; para citar un dato, `python -m uydatos "
        "origen <lector> ...` lee proveedor y licencia de la fuente en el momento.",
        "",
        "## Documentación",
        "",
        f"- [README (español)]({BASE}/README.md): la idea, instalación, uso y la tabla de los "
        f"{cantidad} módulos con su trampa principal.",
        f"- [README (English)]({BASE}/README.en.md): the same overview in English.",
        f"- [Índice de documentos]({BASE}/docs/README.md): todas las mediciones (con fecha), guías, "
        "corpus de fallos, líneas de base y planes.",
        f"- [Línea de comandos]({BASE}/docs/cli.md): `python -m uydatos.<modulo>` con `bajar` y una "
        "orden de lectura o resumen; `python -m uydatos` lista los subcomandos.",
        f"- [Principios de diseño]({BASE}/docs/principios.md): las reglas del paquete con el motivo "
        "medido de cada una.",
        f"- [Rechazos y límites]({BASE}/docs/fallos.md): los casos del corpus de fallos, con "
        "contrato, cómo reproducirlo y lo que no cubre.",
        f"- [Tests y monitoreo semanal]({BASE}/docs/tests.md): cómo correr la suite sin red y con "
        "red, y qué avisa `uydatos.verificar`.",
        f"- [Plantilla de lector nuevo]({BASE}/docs/plantilla-lector.md): lista de control punto "
        "por punto.",
        f"- [Cómo contribuir]({BASE}/CONTRIBUTING.md): comandos, reglas de estilo y commits.",
        f"- [Demos]({BASE}/demos/README.md): cuatro recorridos completos con copia, sello y un "
        "caso de rechazo.",
        f"- [Seguridad]({BASE}/SECURITY.md): cómo reportar una vulnerabilidad en privado.",
        f"- [Cómo citar]({BASE}/CITATION.cff): metadatos de citación del paquete.",
        "",
        "## Módulos",
        "",
    ]
    for f in filas:
        trae = f["trae"].rstrip(".")
        lineas.append(
            f"- `uydatos.{f['modulo']}` — {f['fuente']}: {trae}. **Trampa:** {f['trampa']}"
        )
    return "\n".join(lineas) + "\n"


def _celda(texto: str) -> str:
    return texto.replace("|", "\\|").replace("\n", " ")


def generar_fallos_md() -> str:
    """La vista humana del corpus: categorías, los casos y cómo se reproduce cada uno."""
    corpus = json.loads((RAIZ / "docs" / "fallos.json").read_text(encoding="utf-8"))
    casos = sorted(corpus["casos"], key=lambda c: c["id"])
    lineas = [
        "# Rechazos y límites: los casos del corpus de fallos",
        "",
        CABECERA_GENERADA,
        "",
        "Cada caso es un defecto de datos que **no da error** y produce una respuesta creíble pero "
        "falsa: el lector promete un contrato, el caso lo rompe y un test sin red lo reproduce. La "
        "fuente es [`fallos.json`](fallos.json); qué es el corpus, cómo crece y qué no prueba está "
        "en [`2026-12-09-corpus-de-fallos.md`](2026-12-09-corpus-de-fallos.md).",
        "",
        f"Corpus versión {corpus['version']} · fecha de la medición: {corpus['fecha']}.",
        "",
        "## Las categorías",
        "",
        "| Categoría | Qué agarra |",
        "|---|---|",
    ]
    for nombre, definicion in corpus["categorias"].items():
        lineas.append(f"| `{nombre}` | {_celda(definicion)} |")
    lineas += [
        "",
        "## Los casos",
        "",
        "| Caso | Lector | Categoría |",
        "|---|---|---|",
    ]
    for c in casos:
        lineas.append(f"| [`{c['id']}`](#{c['id'].lower()}) | `uydatos.{c['lector']}` | `{c['categoria']}` |")
    for c in casos:
        lineas += [
            "",
            f"## `{c['id']}`",
            "",
            f"- **Categoría:** `{c['categoria']}` — {corpus['categorias'][c['categoria']]}",
            f"- **Lector:** `uydatos.{c['lector']}` · fuente: {c['fuente']}",
            f"- **Origen:** {c['origen']}",
            f"- **Entrada:** {c['entrada']}",
            f"- **Contrato:** {c['contrato']}",
            f"- **Esperado:** {c['esperado']}",
            f"- **Cómo se reproduce:** `{c['comando']}`",
            f"- **Test:** `{c['test']}`",
        ]
        for otro in c.get("tambien", []):
            lineas.append(f"  - también: `{otro}`")
        lineas.append(f"- **No cubre:** {c['limitaciones']}")
    return "\n".join(lineas) + "\n"


def _generados() -> dict[Path, str]:
    return {
        RAIZ / "llms.txt": generar_llms_txt(),
        RAIZ / "docs" / "fallos.md": generar_fallos_md(),
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="no escribe: sale 1 si hay algo desactualizado")
    args = ap.parse_args(argv)
    pendientes = []
    for ruta, contenido in _generados().items():
        actual = ruta.read_text(encoding="utf-8") if ruta.exists() else None
        if actual == contenido:
            continue
        if args.check:
            pendientes.append(str(ruta.relative_to(RAIZ)))
        else:
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_text(contenido, encoding="utf-8")
            print(f"escrito: {ruta.relative_to(RAIZ)}")
    if args.check:
        if pendientes:
            print(f"desactualizados: {', '.join(pendientes)} — corré `python scripts/generar_docs.py`")
            return 1
        print("docs generados al día")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
