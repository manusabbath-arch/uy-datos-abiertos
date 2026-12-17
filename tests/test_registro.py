"""Tests de `uydatos.registro`: el lector se declara en su módulo y las tablas se arman solas, sin red."""

from __future__ import annotations

import importlib
import textwrap

import pytest

from uydatos import ancap, errores, fuentes, ibge, registro, semanas, verificar
from uydatos.__main__ import LECTORES

FILA = """
REGISTRO = {{
    "lector": "{lector}",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-17",
    "trampa": "Una trampa de prueba.",
}}
"""


def _paquete(tmp_path, monkeypatch, nombre: str, **modulos: str):
    """Un paquete de mentira en disco: el descubrimiento se prueba sin tocar el paquete real."""
    raiz = tmp_path / nombre
    raiz.mkdir()
    (raiz / "__init__.py").write_text("", encoding="utf-8")
    for modulo, fuente in modulos.items():
        (raiz / f"{modulo}.py").write_text(textwrap.dedent(fuente), encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))
    return importlib.import_module(nombre)


def test_descubre_un_lector_con_su_fila_y_su_adaptador(tmp_path, monkeypatch):
    paquete = _paquete(
        tmp_path,
        monkeypatch,
        "paq_adaptador",
        uno=FILA.format(lector="uno")
        + "\ndef verificar_fuente(d):\n    return {'ruta': d, 'filas': 1, 'columnas': ['a']}\n",
    )
    declarados = registro.descubrir(paquete)
    assert list(declarados) == ["uno"]
    assert declarados["uno"]["fuente"]["trampa"] == "Una trampa de prueba."
    assert declarados["uno"]["verificar"] is declarados["uno"]["modulo"].verificar_fuente
    assert declarados["uno"]["pendiente"] is None


def test_descubre_un_lector_que_declara_por_que_no_se_verifica(tmp_path, monkeypatch):
    paquete = _paquete(
        tmp_path,
        monkeypatch,
        "paq_pendiente",
        dos=FILA.format(lector="dos") + "\nSIN_VERIFICAR = 'necesita un parámetro'\n",
    )
    declarado = registro.descubrir(paquete)["dos"]
    assert declarado["verificar"] is None
    assert declarado["pendiente"] == "necesita un parámetro"


def test_un_modulo_sin_declaracion_no_entra(tmp_path, monkeypatch):
    paquete = _paquete(tmp_path, monkeypatch, "paq_ajeno", ayuda="def sumar(a, b):\n    return a + b\n")
    assert registro.descubrir(paquete) == {}


def test_no_importa_los_modulos_de_infraestructura(tmp_path, monkeypatch):
    """`fuentes` y `verificar` llaman a `descubrir` al importarse: importarlos desde acá sería un ciclo."""
    paquete = _paquete(tmp_path, monkeypatch, "paq_infra", verificar="raise RuntimeError('no se importa')\n")
    assert registro.descubrir(paquete) == {}


@pytest.mark.parametrize(
    ("nombre", "fuente", "motivo"),
    [
        ("otro_nombre", FILA.format(lector="uno") + "\nSIN_VERIFICAR = 'x'\n", "no coincide con el módulo"),
        ("sin_nada", FILA.format(lector="sin_nada"), "ni `verificar_fuente` ni `SIN_VERIFICAR`"),
        (
            "con_las_dos",
            FILA.format(lector="con_las_dos") + "\nSIN_VERIFICAR = 'x'\ndef verificar_fuente(d):\n    return {}\n",
            "las dos",
        ),
        ("motivo_vacio", FILA.format(lector="motivo_vacio") + "\nSIN_VERIFICAR = ''\n", "motivo"),
        ("sin_fila", "SIN_VERIFICAR = 'x'\n", "sin `REGISTRO`"),
        ("fila_corta", "REGISTRO = {'lector': 'fila_corta'}\nSIN_VERIFICAR = 'x'\n", "faltan"),
        (
            "tipo_raro",
            FILA.format(lector="tipo_raro").replace('"url"', '"ftp"') + "\nSIN_VERIFICAR = 'x'\n",
            "tipo",
        ),
    ],
)
def test_rechaza_una_declaracion_a_medias(tmp_path, monkeypatch, nombre, fuente, motivo):
    paquete = _paquete(tmp_path, monkeypatch, f"paq_{nombre}", **{nombre: fuente})
    with pytest.raises(registro.RegistroInvalido, match=motivo):
        registro.descubrir(paquete)


def test_unir_rechaza_un_lector_declarado_en_los_dos_lados():
    """Dos filas para el mismo lector son dos verdades: no se elige una, se rechaza."""
    with pytest.raises(registro.RegistroInvalido, match="ancap.*dos veces"):
        registro.unir({"ancap": 1, "bcu": 2}, {"ancap": 3}, "el manifiesto")


def test_unir_suma_lo_declarado_a_la_tabla_central():
    assert registro.unir({"bcu": 2}, {"ancap": 3}, "el manifiesto") == {"bcu": 2, "ancap": 3}


def test_forma_rechaza_cero_filas():
    with pytest.raises(errores.DatosInvalidos, match="cero filas"):
        registro.forma([])
    assert registro.forma([{"a": 1, "b": 2}]) == {"filas": 1, "columnas": ["a", "b"]}


def test_los_lectores_migrados_salen_de_su_modulo():
    """Los tres de prueba: uno por URL, uno del catálogo y uno sin fuente que verificar."""
    assert fuentes.FUENTES["ibge"] is ibge.REGISTRO
    assert fuentes.FUENTES["ancap"] is ancap.REGISTRO
    assert fuentes.FUENTES["ancap"]["datasets"] == (ancap.DATASET,)
    assert fuentes.FUENTES["semanas"] is semanas.REGISTRO
    assert verificar.VERIFICAR["ibge"] is ibge.verificar_fuente
    assert verificar.VERIFICAR["ancap"] is ancap.verificar_fuente
    assert verificar.PENDIENTES["semanas"] == semanas.SIN_VERIFICAR
    assert LECTORES["ibge"] is ibge and LECTORES["ancap"] is ancap
    assert "semanas" not in LECTORES  # no tiene `main`: es un módulo de biblioteca


def test_cada_fila_del_manifiesto_tiene_la_misma_forma():
    """Las filas centrales y las declaradas en el módulo se leen igual: quien consume no distingue."""
    for lector, fila in fuentes.FUENTES.items():
        assert set(fila) == set(registro.Fuente.__required_keys__), lector
        assert fila["lector"] == lector
