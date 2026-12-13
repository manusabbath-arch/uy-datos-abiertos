"""`rupe` sin red. Los números se calculan acá: el repo no versiona documentos que validen."""

from __future__ import annotations

import pytest

from uydatos import catalogo, errores, rupe, rut

RUT = next(b + str(rut.dv_rut(b)) for b in (f"2100000{n:02d}00"[:11] for n in range(1, 99)) if rut.dv_rut(b) < 10)
FILA = {
    "pais_prov": "URUGUAY",
    "identificacion_prov": RUT,
    "denominacion_social_prov": "EMPRESA DE PRUEBA",
    "localidad_prov": "SALTO",
    "departamento_prov": "SALTO",
    "estado_prov": "ACTIVO",
}


@pytest.fixture
def ckan(monkeypatch):
    estado = {
        "recursos": [
            {"id": "ene", "name": "Registro de Proveedores - Enero", "last_modified": "2026-12-12T00:00:00"},
            {"id": "set", "name": "Registro de Proveedores - Setiembre", "last_modified": "2026-10-02T00:00:00"},
            {"id": "dic", "name": "Diccionario de Datos", "last_modified": "2026-12-13T00:00:00"},
        ],
        "filas": [FILA],
        "consultados": [],
    }

    def accion(nombre, **kw):
        if not kw["id"].endswith("2026"):
            causa = OSError("404")
            causa.code = 404
            raise OSError("el servidor respondio 404") from causa
        return {"resources": estado["recursos"]}

    def datastore(recurso, *, limite=100, desde=0, filtros=None, **kw):
        estado["consultados"].append(recurso)
        filas = estado["filas"]
        if filtros:
            filas = [f for f in filas if f["identificacion_prov"] == filtros["identificacion_prov"]]
        return {"total": len(filas), "campos": list(FILA), "filas": filas[:limite]}

    monkeypatch.setattr(catalogo, "accion", accion)
    monkeypatch.setattr(catalogo, "datastore_search", datastore)
    return estado


def test_usa_el_mes_mas_reciente_por_nombre_y_no_por_fecha_de_subida(ckan):
    r = rupe.buscar(RUT, anio=2026)
    assert r["mes"] == "2026-09"
    assert set(ckan["consultados"]) == {"set"}
    assert r["figura"] is True
    assert r["proveedores"] == [
        {
            "denominacion": "EMPRESA DE PRUEBA",
            "estado": "ACTIVO",
            "localidad": "SALTO",
            "departamento": "SALTO",
            "pais": "URUGUAY",
        }
    ]


def test_en_enero_sin_dataset_del_anio_usa_el_anterior(ckan):
    assert rupe.buscar(RUT, anio=2027)["mes"] == "2026-09"


def test_solo_cedula_o_rut(ckan):
    with pytest.raises(rupe.RupeInvalido):
        rupe.buscar("ABC123", anio=2026)


def test_si_el_formato_cambia_no_se_contesta_no_figura(ckan):
    ckan["filas"] = [{**FILA, "identificacion_prov": "21.000.000-0001"}]
    with pytest.raises(rupe.RupeInvalido, match="formato"):
        rupe.buscar(RUT, anio=2026)


def test_sin_ningun_dataset_el_rechazo_es_del_catalogo(ckan):
    with pytest.raises(errores.DatosInvalidos):
        rupe.buscar(RUT, anio=2030)


def test_una_sola_identificacion_local_rara_ya_rechaza(ckan):
    """Si la fila rara fuera la consultada, el filtro exacto daría «no figura»."""
    ckan["filas"] = [FILA] * 9 + [{**FILA, "identificacion_prov": "21.000.000-0001"}]
    with pytest.raises(rupe.RupeInvalido, match="formato"):
        rupe.buscar(RUT, anio=2026)


def test_un_fallo_de_red_no_deja_el_documento_en_el_mensaje(ckan, monkeypatch):
    original = catalogo.datastore_search

    def cae(recurso, *, filtros=None, **kw):
        if filtros:
            raise OSError(f"https://catalogo/?filters={filtros}: el servidor respondio 500")
        return original(recurso, **kw)

    monkeypatch.setattr(catalogo, "datastore_search", cae)
    with pytest.raises(OSError) as e:
        rupe.buscar(RUT, anio=2026)
    assert RUT not in str(e.value) and e.value.__cause__ is None and e.value.__suppress_context__
