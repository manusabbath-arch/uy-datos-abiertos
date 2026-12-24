"""CKAN en mantenimiento contesta 200 con HTML: es un rechazo de la fuente, no un `JSONDecodeError` suelto."""

from __future__ import annotations

import pytest

from uydatos import catalogo, red


@pytest.mark.parametrize(
    "cuerpo", [b"<!DOCTYPE html><html>mantenimiento</html>", b"\xff\xfe", b"[]", b"null", b"1", b'"ok"']
)
def test_una_respuesta_que_no_es_json_se_rechaza_como_fuente_invalida(monkeypatch, cuerpo):
    monkeypatch.setattr(red, "pedir", lambda url, **kw: cuerpo)
    with pytest.raises(catalogo.CatalogoInvalido, match="package_show") as e:
        catalogo.accion("package_show", id="x")
    assert "id=x" not in str(e.value)


@pytest.mark.parametrize("cuerpo", [b"<!DOCTYPE html><html>mantenimiento</html>", b"\xff\xfe", b"", b"[]", b"null"])
@pytest.mark.parametrize("lee", [catalogo.recursos, catalogo.origen])
def test_recursos_y_origen_rechazan_una_respuesta_ilegible(monkeypatch, lee, cuerpo):
    monkeypatch.setattr(red, "pedir", lambda url, **kw: cuerpo)
    with pytest.raises(catalogo.CatalogoInvalido, match="package_show"):
        lee("x")
