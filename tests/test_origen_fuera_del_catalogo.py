"""T3 de la nota de origen: las fuentes que no pasan por el catálogo nacional y declaran su licencia en
algo que se puede leer. Sin red.

Medido el 2026-12-21: el WFS de IDEuy declara la Licencia de Datos Abiertos en `AccessConstraints`; el
WFS del MIDES dice `NONE`; el CKAN de la Intendencia declara `dag-uy` sin URL; la API de series de
Argentina declara la licencia del dataset del IPC solo con `metadata=full`. El resto de las fuentes
`url` no declara licencia y queda en `None` (ver `docs/2026-12-21-licencias-medicion.md`).
"""

from __future__ import annotations

import json

import pytest

from uydatos import catalogo, indec, limites, presupuesto_montevideo, red

ORIGEN = {"proveedor": "Quien publica", "licencia": "una-licencia", "licencia_url": "https://ejemplo.invalid/l.pdf"}
PDF = "https://www.gub.uy/agencia/licencia_de_datos_abiertos_0.pdf"


def _capacidades(proveedor: str | None, restricciones: str | None) -> bytes:
    partes = []
    if proveedor is not None:
        partes.append(f"<ows:ServiceProvider><ows:ProviderName>{proveedor}</ows:ProviderName></ows:ServiceProvider>")
    if restricciones is not None:
        partes.append(
            f"<ows:ServiceIdentification><ows:AccessConstraints>{restricciones}</ows:AccessConstraints>"
            "</ows:ServiceIdentification>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<wfs:WFS_Capabilities xmlns:wfs="http://www.opengis.net/wfs/2.0" xmlns:ows="http://www.opengis.net/ows/1.1">'
        + "".join(partes)
        + "</wfs:WFS_Capabilities>"
    ).encode("utf-8")


# --- limites: WFS GetCapabilities -------------------------------------------------------------


def test_ideuy_declara_la_licencia_y_su_url():
    o = limites.parsear_capacidades(
        _capacidades("Presidencia de la República", f"Licencia de Datos Abiertos Uruguay: {PDF}")
    )
    assert o == {
        "proveedor": "Presidencia de la República",
        "licencia": "Licencia de Datos Abiertos Uruguay",
        "licencia_url": PDF,
    }


def test_none_en_access_constraints_no_es_una_licencia():
    """`NONE` es «no declara restricciones», no una licencia: queda en None."""
    assert limites.parsear_capacidades(_capacidades("MIDES", "NONE")) == {
        "proveedor": "MIDES",
        "licencia": None,
        "licencia_url": None,
    }


def test_sin_campos_queda_todo_en_none():
    assert limites.parsear_capacidades(_capacidades(None, None)) == {
        "proveedor": None,
        "licencia": None,
        "licencia_url": None,
    }


def test_una_licencia_sin_url_se_copia_tal_cual():
    o = limites.parsear_capacidades(_capacidades("X", "Uso libre citando la fuente"))
    assert o["licencia"] == "Uso libre citando la fuente" and o["licencia_url"] is None


def test_capacidades_ilegibles_se_rechazan():
    with pytest.raises(limites.LimitesInvalido):
        limites.parsear_capacidades(b"<html>no es XML")


def test_origen_de_limites_pide_las_capacidades_del_servicio_de_la_capa(monkeypatch):
    pedidos = []

    def pedir(url, **_):
        pedidos.append(url)
        return _capacidades("Presidencia de la República", f"Licencia de Datos Abiertos Uruguay: {PDF}")

    monkeypatch.setattr(red, "pedir", pedir)
    assert limites.origen("departamentos")["licencia"] == "Licencia de Datos Abiertos Uruguay"
    assert pedidos == [
        "https://mapas.ide.uy/geoserver-vectorial/INE_NO_SEGURO/wfs?service=WFS&request=GetCapabilities&version=2.0.0"
    ]


def test_una_capa_desconocida_se_rechaza_antes_de_salir_a_la_red(monkeypatch, tmp_path):
    monkeypatch.setattr(red, "pedir", lambda *a, **k: pytest.fail("no debía salir a la red"))
    ruta = tmp_path / "c.json"
    ruta.write_bytes(b"{}")
    with pytest.raises(limites.LimitesInvalido):
        limites.origen("barrios")
    with pytest.raises(limites.LimitesInvalido):
        limites.sello("barrios", ruta)


def test_el_sello_de_limites_lleva_el_origen_que_le_pasan(tmp_path, monkeypatch):
    monkeypatch.setattr(red, "pedir", lambda *a, **k: pytest.fail("sello() no consulta la licencia solo"))
    ruta = tmp_path / "c.json"
    ruta.write_bytes(b"{}")
    s = limites.sello("departamentos", ruta, filas=19, origen=ORIGEN)
    assert {k: s[k] for k in ORIGEN} == ORIGEN
    assert s["fuente"] == limites.CAPAS["departamentos"]["fuente"]
    assert s["url"] == limites.CAPAS["departamentos"]["url"] and s["filas"] == 19
    sin = limites.sello("localidades", ruta)
    assert sin["proveedor"] is None and sin["licencia"] is None and sin["licencia_url"] is None


# --- indec: API de series con metadata=full ---------------------------------------------------


def _meta_full(licencia="Creative Commons Attribution 4.0", publicador="Subsecretaría de Programación Macroeconómica"):
    dataset = {"source": "Instituto Nacional de Estadística y Censos (INDEC)"}
    if licencia is not None:
        dataset["license"] = licencia
    if publicador is not None:
        dataset["publisher"] = {"name": publicador, "mbox": "x@ejemplo.invalid"}
    return {
        "data": [["2016-12-01", 100.0]],
        "meta": [{"frequency": "month"}, {"dataset": dataset, "field": {"id": indec.ID_NACIONAL_VIVA}}],
    }


def test_indec_lee_licencia_y_publicador_del_dataset():
    assert indec.parsear_origen(_meta_full(), indec.ID_NACIONAL_VIVA) == {
        "proveedor": "Subsecretaría de Programación Macroeconómica",
        "licencia": "Creative Commons Attribution 4.0",
        "licencia_url": None,
    }


def test_indec_sin_licencia_declarada_queda_en_none():
    o = indec.parsear_origen(_meta_full(licencia=None, publicador=None), indec.ID_NACIONAL_VIVA)
    assert o == {"proveedor": None, "licencia": None, "licencia_url": None}


def test_indec_rechaza_metadatos_de_otra_serie():
    with pytest.raises(indec.IpcInvalido):
        indec.parsear_origen(_meta_full(), indec.ID_GBA)


def test_indec_rechaza_una_respuesta_sin_meta():
    with pytest.raises(indec.IpcInvalido):
        indec.parsear_origen({"data": []}, indec.ID_NACIONAL_VIVA)


def test_origen_de_indec_pide_metadata_full_de_la_serie(monkeypatch):
    pedidos = []

    def pedir(url, **_):
        pedidos.append(url)
        return json.dumps(_meta_full()).encode("utf-8")

    monkeypatch.setattr(red, "pedir", pedir)
    assert indec.origen()["licencia"] == "Creative Commons Attribution 4.0"
    assert pedidos == [f"{indec.URL}?ids={indec.ID_NACIONAL_VIVA}&format=json&limit=1&metadata=full"]


def test_el_sello_de_indec_lleva_el_origen_que_le_pasan(tmp_path, monkeypatch):
    monkeypatch.setattr(red, "pedir", lambda *a, **k: pytest.fail("sello() no consulta la licencia solo"))
    ruta = tmp_path / "ipc.json"
    ruta.write_bytes(b"{}")
    s = indec.sello(ruta, filas=119, origen=ORIGEN)
    assert {k: s[k] for k in ORIGEN} == ORIGEN and s["filas"] == 119
    assert indec.ID_NACIONAL_VIVA in s["fuente"] and indec.ID_NACIONAL_VIVA in s["url"]
    assert indec.sello(ruta)["licencia"] is None


# --- presupuesto_montevideo: CKAN de la Intendencia -------------------------------------------


def test_origen_del_presupuesto_pregunta_al_ckan_de_la_intendencia(monkeypatch):
    pedidos = []

    def origen(dataset, *, base=catalogo.ACCIONES):
        pedidos.append((dataset, base))
        return dict(ORIGEN)

    monkeypatch.setattr(catalogo, "origen", origen)
    assert presupuesto_montevideo.origen() == ORIGEN
    assert pedidos == [("balance-de-ejecucion-presupuestal", "https://ckan.montevideo.gub.uy/api/3/action/")]


def test_el_sello_del_presupuesto_lleva_el_origen_que_le_pasan(tmp_path, monkeypatch):
    monkeypatch.setattr(catalogo, "origen", lambda *a, **k: pytest.fail("sello() no consulta la licencia solo"))
    ruta = tmp_path / "b.zip"
    ruta.write_bytes(b"PK")
    s = presupuesto_montevideo.sello(ruta, filas=3, origen=ORIGEN)
    assert {k: s[k] for k in ORIGEN} == ORIGEN
    assert s["fuente"] == presupuesto_montevideo.FUENTE and s["url"] == presupuesto_montevideo.FICHA
    assert presupuesto_montevideo.sello(ruta)["licencia"] is None
