"""`senaclaft_pep` sin red. Las cédulas se calculan acá: el repo no versiona ninguna que valide."""

from __future__ import annotations

import pytest

from uydatos import catalogo, rut, senaclaft_pep

CI = "1234567" + str(rut.dv_ci("1234567"))
OTRA = "7654321" + str(rut.dv_ci("7654321"))


def _con_puntos(ci: str) -> str:
    return f"{ci[:-7]}.{ci[-7:-4]}.{ci[-4:-1]}-{ci[-1]}"


@pytest.fixture
def ckan(monkeypatch):
    estado = {"filas": [{"CI": CI, "NOMBRE": "PERSONA DE PRUEBA", "CARGO": "CARGO", "ORGANISMO": "ORGANISMO"}]}

    def accion(nombre, **kw):
        assert nombre == "package_show"
        return {"resources": [{"id": "abc", "format": "CSV", "last_modified": "2026-12-10T13:52:58"}]}

    def datastore(recurso, *, limite=100, desde=0, filtros=None, **kw):
        filas = estado["filas"]
        if filtros:
            filas = [f for f in filas if f["CI"] == filtros["CI"]]
        return {"total": len(filas), "campos": ["_id", "CI", "NOMBRE", "CARGO", "ORGANISMO"], "filas": filas[:limite]}

    monkeypatch.setattr(catalogo, "accion", accion)
    monkeypatch.setattr(catalogo, "datastore_search", datastore)
    return estado


@pytest.mark.parametrize("escrita", [CI, _con_puntos(CI)])
def test_la_cedula_se_encuentra_como_sea_que_se_escriba(ckan, escrita):
    r = senaclaft_pep.buscar(escrita)
    assert r["figura"] is True
    assert r["cargos"] == [{"nombre": "PERSONA DE PRUEBA", "cargo": "CARGO", "organismo": "ORGANISMO"}]
    assert r["modificado"] == "2026-12-10"


def test_no_figura_no_trae_a_nadie(ckan):
    r = senaclaft_pep.buscar(OTRA)
    assert r["figura"] is False and r["cargos"] == []


def test_una_cedula_con_digito_verificador_mal_se_rechaza(ckan):
    mala = CI[:-1] + str((int(CI[-1]) + 1) % 10)
    with pytest.raises(senaclaft_pep.PepInvalido, match="verificador"):
        senaclaft_pep.buscar(mala)


def test_si_la_lista_cambia_de_formato_no_se_contesta_no_figura(ckan):
    """Con las cédulas guardadas con puntos, el filtro de solo dígitos daría cero para todos."""
    ckan["filas"][0]["CI"] = _con_puntos(CI)
    with pytest.raises(senaclaft_pep.PepInvalido, match="formato"):
        senaclaft_pep.buscar(OTRA)


def test_una_lista_vacia_se_rechaza(ckan):
    ckan["filas"].clear()
    with pytest.raises(senaclaft_pep.PepInvalido):
        senaclaft_pep.buscar(CI)


def test_un_fallo_de_red_no_deja_la_cedula_en_el_mensaje(ckan, monkeypatch):
    original = catalogo.datastore_search

    def cae(recurso, *, filtros=None, **kw):
        if filtros:
            raise OSError(f"https://catalogo/?filters={filtros}: el servidor respondio 500")
        return original(recurso, **kw)

    monkeypatch.setattr(catalogo, "datastore_search", cae)
    with pytest.raises(OSError) as e:
        senaclaft_pep.buscar(CI)
    assert CI not in str(e.value) and e.value.__cause__ is None and e.value.__suppress_context__
