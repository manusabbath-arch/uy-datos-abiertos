"""Los lectores del catalogo que sellan declaran proveedor y licencia.

Medido el 2026-12-17 con `package_show`: `odc-uy` en catalogodatos.gub.uy (MGAP, INIA, MIDES y las
reservas de OSE) y `dag-uy` en el CKAN propio de OSE (calidad de agua, consumo y conexiones). Son
dos identificadores de dos portales: el sello repite el que da cada fuente, sin unificarlos.
"""

from __future__ import annotations

from uydatos import diea_tierra, inia_grilla, mides, ose, ose_consumo, ose_reservas


def _copia(tmp_path):
    ruta = tmp_path / "copia.csv"
    ruta.write_bytes(b"a;b\n1;2\n")
    return ruta


def _origen(sello: dict) -> tuple:
    return sello["proveedor"], sello["licencia"], sello["modificaciones"]


def test_diea_tierra(tmp_path):
    assert _origen(diea_tierra.sello(_copia(tmp_path), "arrendamientos")) == ("MGAP", "odc-uy", None)


def test_inia_grilla(tmp_path):
    assert _origen(inia_grilla.sello(_copia(tmp_path), "ibh", 2024)) == ("INIA", "odc-uy", None)


def test_mides(tmp_path):
    s = mides.sello("mides-indicador-10745", _copia(tmp_path), filas=3)
    assert _origen(s) == ("MIDES", "odc-uy", None)
    assert s["fuente"] == "MIDES mides-indicador-10745" and s["filas"] == 3


def test_ose_calidad_usa_el_identificador_del_ckan_de_ose(tmp_path, monkeypatch):
    monkeypatch.setattr(ose, "recursos_vigentes", lambda: {})
    assert _origen(ose.sello("montevideo", _copia(tmp_path))) == ("OSE", "dag-uy", None)


def test_ose_consumo_usa_el_identificador_del_ckan_de_ose(tmp_path):
    s = ose_consumo.sello("consumo", _copia(tmp_path), url="https://datos.ose.com.uy/x.csv")
    assert _origen(s) == ("OSE", "dag-uy", None)


def test_ose_reservas_esta_en_el_catalogo_nacional(tmp_path):
    s = ose_reservas.sello("datos", _copia(tmp_path), url="https://catalogodatos.gub.uy/x.csv")
    assert _origen(s) == ("OSE", "odc-uy", None)
