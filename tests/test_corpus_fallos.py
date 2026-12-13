"""El corpus de fallos: cada caso tiene que apuntar a un test que existe.

`docs/fallos.json` es la colección de fallos de datos reproducibles —la trampa, el contrato, lo
esperado, el comando y lo que el caso **no** prueba—. Este archivo es la guarda que impide que el
corpus se vuelva un documento: si un test se renombra, se mueve de clase, se borra una trampa o se
inventa una categoría, la suite lo dice.

No corre los casos: cada uno ya corre en su propio test, sin red. Acá se comprueba que el puntero
siga siendo válido y que el comando sea exactamente el que selecciona ese test y nada más.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from uydatos import fuentes

RAIZ = Path(__file__).resolve().parents[1]
CORPUS = RAIZ / "docs" / "fallos.json"
CAMPOS = (
    "id",
    "categoria",
    "lector",
    "fuente",
    "origen",
    "entrada",
    "contrato",
    "esperado",
    "test",
    "comando",
    "limitaciones",
)
# `red` y `revisiones` no leen una fuente propia: no están en el manifiesto de lectores.
SIN_MANIFIESTO = {"red", "revisiones"}


def _corpus() -> dict:
    return json.loads(CORPUS.read_text(encoding="utf-8"))


CASOS = _corpus()["casos"]
IDS = [c["id"] for c in CASOS]


def _partes(nodeid: str) -> tuple[Path, list[str], str]:
    """`tests/x.py::Clase::test_y[x]` → (ruta, [Clase], "test_y")."""
    ruta, *resto = nodeid.split("::")
    assert resto, f"{nodeid}: falta la función"
    nombre = resto[-1].split("[")[0]
    return RAIZ / ruta, resto[:-1], nombre


def _esta_el_metodo(texto: str, clase: str, nombre: str) -> bool:
    """Un `def` con ese nombre **dentro** de esa clase: moverlo de clase rompe el nodeid."""
    dentro = False
    for linea in texto.splitlines():
        if re.match(rf"^class {clase}\b", linea):
            dentro = True
            continue
        if dentro and linea[:1].strip():
            dentro = False  # una línea sin sangría cierra la clase
        if dentro and re.match(rf"^\s+def {nombre}\(", linea):
            return True
    return False


def _revisar_puntero(nodeid: str, etiqueta: str) -> None:
    ruta, clases, nombre = _partes(nodeid)
    assert ruta.is_file(), f"{etiqueta}: no está {ruta.relative_to(RAIZ)}"
    texto = ruta.read_text(encoding="utf-8")
    if not clases:
        assert re.search(rf"^def {nombre}\(", texto, re.M), f"{etiqueta}: no hay `def {nombre}` en {ruta.name}"
        return
    for clase in clases:
        assert re.search(rf"^class {clase}\b", texto, re.M), f"{etiqueta}: no hay `class {clase}` en {ruta.name}"
        assert _esta_el_metodo(texto, clase, nombre), f"{etiqueta}: `{nombre}` no está dentro de `{clase}`"


def test_el_corpus_declara_fecha_y_version():
    corpus = _corpus()
    assert corpus["version"] == 1
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", corpus["fecha"])
    assert corpus["nota"]
    assert corpus["categorias"], "una categoría sin definición no se puede usar"


def test_el_corpus_tiene_los_casos_del_piloto():
    """El piloto son 5-10 casos; crecer está bien, vaciarlo no."""
    assert 5 <= len(CASOS) <= 20
    assert len(set(IDS)) == len(IDS), f"ids repetidos: {sorted(IDS)}"


@pytest.mark.parametrize("caso", CASOS, ids=IDS)
def test_el_caso_tiene_los_campos_y_no_esta_vacio(caso: dict):
    for campo in CAMPOS:
        assert caso.get(campo), f"{caso['id']}: falta `{campo}`"
    assert caso["categoria"] in _corpus()["categorias"], f"{caso['id']}: categoría no declarada"


@pytest.mark.parametrize("caso", CASOS, ids=IDS)
def test_el_lector_del_caso_existe(caso: dict):
    assert caso["lector"] in set(fuentes.FUENTES) | SIN_MANIFIESTO, f"{caso['id']}: `{caso['lector']}` no es un lector"


@pytest.mark.parametrize("caso", CASOS, ids=IDS)
def test_el_test_del_caso_existe(caso: dict):
    _revisar_puntero(caso["test"], caso["id"])
    for otro in caso.get("tambien", []):
        _revisar_puntero(otro, f"{caso['id']} (también)")
    if caso.get("caso"):
        # Un caso parametrizado se nombra por su id de `pytest -k`; si se renombra la trampa, el
        # corpus apuntaría a algo que ya no existe.
        ruta, _, _ = _partes(caso["test"])
        assert caso["caso"] in ruta.read_text(encoding="utf-8"), (
            f"{caso['id']}: el caso `{caso['caso']}` no aparece en {ruta.name}"
        )


@pytest.mark.parametrize("caso", CASOS, ids=IDS)
def test_el_comando_es_exactamente_su_test(caso: dict):
    """El comando no puede tener un `-k` de más ni uno de menos: se compara entero."""
    ruta, _, _ = _partes(caso["test"])
    archivo = str(ruta.relative_to(RAIZ)).replace("\\", "/")
    if caso.get("k"):
        # El id de pytest escapa las tildes (`n\xfamero`), así que el caso se selecciona con `-k`.
        esperado = "pytest -q " + archivo + " -k " + '"' + caso["k"] + '"'
    else:
        esperado = "pytest -q " + caso["test"]
    assert caso["comando"] == esperado, f"{caso['id']}: el comando tiene que ser `{esperado}`"
