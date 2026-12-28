"""Los documentos generados y los de GitHub no se editan a mano sin guarda.

- `llms.txt` y `docs/fallos.md` salen de `scripts/generar_docs.py`; si alguien cambia la tabla del
  README o `docs/fallos.json` y no los regenera, esto se cae.
- `llms.txt` tiene que nombrar a todos los lectores del manifiesto.
- `docs/README.md` tiene que listar todos los archivos de `docs/`.
- `CITATION.cff` tiene que coincidir en versión con `pyproject.toml` y en fecha con el último
  release del `CHANGELOG.md`.

Todo sin red.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

from uydatos import fuentes

RAIZ = Path(__file__).resolve().parents[1]
GENERADOR = RAIZ / "scripts" / "generar_docs.py"


def test_los_documentos_generados_estan_al_dia():
    resultado = subprocess.run(
        [sys.executable, str(GENERADOR), "--check"],
        cwd=RAIZ,
        capture_output=True,
        text=True,
    )
    assert resultado.returncode == 0, (
        f"documentos generados desactualizados:\n{resultado.stdout}{resultado.stderr}"
        "corré `python scripts/generar_docs.py` y commiteá el resultado"
    )


def test_llms_txt_nombra_todos_los_lectores():
    texto = (RAIZ / "llms.txt").read_text(encoding="utf-8")
    assert texto.startswith("# uydatos\n")
    nombrados = set(re.findall(r"^- `uydatos\.([a-z0-9_]+)`", texto, re.MULTILINE))
    assert nombrados == set(fuentes.FUENTES)


def test_el_indice_de_docs_lista_todos_los_archivos():
    indice = (RAIZ / "docs" / "README.md").read_text(encoding="utf-8")
    archivos = [
        p.name
        for carpeta in ("docs", "docs/research")
        for p in sorted((RAIZ / carpeta).iterdir())
        if p.is_file() and p.name != "README.md" and p.suffix in (".md", ".json")
    ]
    faltan = [nombre for nombre in archivos if nombre not in indice]
    assert not faltan, f"docs/README.md no lista: {faltan}"


def test_citation_cff_coincide_con_pyproject_y_changelog():
    citation = (RAIZ / "CITATION.cff").read_text(encoding="utf-8")
    pyproject = (RAIZ / "pyproject.toml").read_text(encoding="utf-8")
    changelog = (RAIZ / "CHANGELOG.md").read_text(encoding="utf-8")

    version_pyproject = re.search(r'^version = "([^"]+)"', pyproject, re.MULTILINE)
    version_citation = re.search(r"^version: ([\d.]+)$", citation, re.MULTILINE)
    assert version_pyproject and version_citation
    assert version_citation.group(1) == version_pyproject.group(1), (
        "CITATION.cff y pyproject.toml declaran versiones distintas"
    )

    release = re.search(r"^## (\S+) — (\d{4}-\d{2}-\d{2})$", changelog, re.MULTILINE)
    fecha_citation = re.search(r"^date-released: (\d{4}-\d{2}-\d{2})$", citation, re.MULTILINE)
    assert release and fecha_citation
    assert release.group(1) == version_pyproject.group(1), (
        "el último release del CHANGELOG no es la versión del paquete"
    )
    assert fecha_citation.group(1) == release.group(2), (
        "date-released de CITATION.cff no es la fecha del último release del CHANGELOG"
    )

    for campo in ("cff-version: 1.2.0", "type: software", "license: MIT", "family-names:", "given-names:"):
        assert campo in citation, f"CITATION.cff no declara `{campo}`"
