"""Avisos de INUMET: el contrato del JSON, reproducido sobre la respuesta real del 09/12/2026.

`fixtures/inumet_avisos.json` es la respuesta de `https://www.inumet.gub.uy/tiempo/avisos` tal cual llegó.
No sale a la red.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from uydatos import inumet_avisos
from uydatos.inumet_avisos import AvisosInvalido

REAL = Path(__file__).parent / "fixtures" / "inumet_avisos.json"


def _aviso(**cambios):
    base = {
        "date": "2026-12-08",
        "due_date": "2026-12-10",
        "title": "Aviso",
        "description": "&nbsp;Uno.&nbsp;Dos.",
        "active": "1",
    }
    return {**base, **cambios}


def _escribir(tmp_path, contenido) -> Path:
    ruta = tmp_path / "avisos.json"
    ruta.write_text(contenido if isinstance(contenido, str) else json.dumps(contenido), encoding="utf-8")
    return ruta


def test_el_aviso_real_se_lee_con_sus_fechas_y_su_titulo():
    (a,) = inumet_avisos.leer(REAL)
    assert (a["emitido"], a["vence"]) == (date(2026, 12, 8), date(2026, 12, 10))
    assert a["titulo"] == "Precipitaciones puntualmente copiosas y vientos fuertes"
    assert a["activo"] is True


def test_el_texto_escapado_dos_veces_sale_sin_entidades_ni_espacios_de_no_separacion():
    """El JSON trae `\\u0026nbsp;`: sin `html.unescape` el cliente lee «&nbsp;Desde la tarde»."""
    (a,) = inumet_avisos.leer(REAL)
    assert "&nbsp;" not in a["texto"] and "\xa0" not in a["texto"] and "&" not in a["texto"].replace("&amp;", "")
    assert a["texto"].startswith("Desde la tarde del miércoles 9")
    assert "60 y 80 mm" in a["texto"]


def test_cada_parrafo_es_el_texto_entre_dos_espacios_de_no_separacion():
    (a,) = inumet_avisos.leer(REAL)
    assert len(a["parrafos"]) >= 2
    assert a["parrafos"][0].startswith("Desde la tarde del miércoles 9 y hasta la mañana del jueves 10:")
    assert all(p == p.strip() and "  " not in p for p in a["parrafos"])
    assert " ".join(a["parrafos"]) == a["texto"]


def test_no_se_deducen_zonas_ni_colores_que_la_fuente_no_declara():
    (a,) = inumet_avisos.leer(REAL)
    assert set(a) == {"emitido", "vence", "titulo", "parrafos", "texto", "activo"}


def test_la_ultima_fecha_cuenta_como_vigente_y_el_dia_siguiente_no():
    avisos = inumet_avisos.leer(REAL)
    assert inumet_avisos.vigentes(avisos, date(2026, 12, 10)) == avisos
    assert inumet_avisos.vigentes(avisos, date(2026, 12, 11)) == []


def test_un_aviso_inactivo_no_es_vigente_aunque_no_haya_vencido(tmp_path):
    avisos = inumet_avisos.leer(_escribir(tmp_path, [_aviso(active="0")]))
    assert avisos[0]["activo"] is False and inumet_avisos.vigentes(avisos, date(2026, 12, 9)) == []


@pytest.mark.parametrize(
    "valor, esperado", [("1", True), (1, True), (True, True), ("0", False), (0, False), (False, False)]
)
def test_active_acepta_texto_numero_o_booleano(tmp_path, valor, esperado):
    assert inumet_avisos.leer(_escribir(tmp_path, [_aviso(active=valor)]))[0]["activo"] is esperado


def test_una_lista_vacia_es_sin_avisos_y_no_un_error(tmp_path):
    assert inumet_avisos.leer(_escribir(tmp_path, "[]")) == []


def test_las_etiquetas_html_no_llegan_al_texto(tmp_path):
    (a,) = inumet_avisos.leer(_escribir(tmp_path, [_aviso(description="<p>&nbsp;Lluvia.</p><br>&nbsp;Viento.")]))
    assert a["parrafos"] == ["Lluvia.", "Viento."]


# --- rechazos -----------------------------------------------------------------------------------------------


def test_una_pagina_de_error_con_codigo_200_no_se_lee_como_sin_avisos(tmp_path):
    with pytest.raises(AvisosInvalido, match="no es JSON.*Just a moment"):
        inumet_avisos.leer(_escribir(tmp_path, "<html><title>Just a moment...</title></html>"))


def test_un_objeto_en_vez_de_una_lista_se_rechaza(tmp_path):
    with pytest.raises(AvisosInvalido, match="lista de avisos.*dict"):
        inumet_avisos.leer(_escribir(tmp_path, {"avisos": []}))


def test_un_aviso_que_no_es_objeto_se_rechaza(tmp_path):
    with pytest.raises(AvisosInvalido, match="aviso 1 no es un objeto"):
        inumet_avisos.leer(_escribir(tmp_path, ["texto"]))


def test_una_clave_que_falta_se_nombra(tmp_path):
    sin = _aviso()
    del sin["due_date"]
    with pytest.raises(AvisosInvalido, match="sin due_date"):
        inumet_avisos.leer(_escribir(tmp_path, [sin]))


@pytest.mark.parametrize("campo", ["date", "due_date"])
def test_una_fecha_que_no_es_iso_se_rechaza(tmp_path, campo):
    with pytest.raises(AvisosInvalido, match=f"`{campo}`.*no es una fecha"):
        inumet_avisos.leer(_escribir(tmp_path, [_aviso(**{campo: "10/12/2026"})]))


def test_un_active_raro_se_rechaza(tmp_path):
    with pytest.raises(AvisosInvalido, match="`active` 'quiza'"):
        inumet_avisos.leer(_escribir(tmp_path, [_aviso(active="quiza")]))


def test_un_titulo_que_no_es_texto_se_rechaza(tmp_path):
    with pytest.raises(AvisosInvalido, match="`title` no es texto"):
        inumet_avisos.leer(_escribir(tmp_path, [_aviso(title=None)]))


def test_la_cli_lista_los_avisos_sin_salir_a_la_red(capsys):
    assert inumet_avisos.main(["ver", str(REAL)]) == 0
    assert "Precipitaciones puntualmente copiosas" in capsys.readouterr().out


def test_la_cli_rechaza_un_archivo_roto(tmp_path, capsys):
    assert inumet_avisos.main(["ver", str(_escribir(tmp_path, "nada"))]) == 1
    assert "rechazado" in capsys.readouterr().err
