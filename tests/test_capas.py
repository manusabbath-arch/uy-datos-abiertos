"""Tests de `uydatos.capas`: capas sintéticas con la forma de las reales, y las reales marcadas `red`.

Ningún nombre de persona ni de lugar de las fixtures sale de la fuente.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from uydatos import limites
from uydatos.capas import CAPAS, CapasInvalido, descargar, leer, main

CUADRADO = [[[-57.0, -32.0], [-56.0, -32.0], [-56.0, -31.0], [-57.0, -31.0], [-57.0, -32.0]]]


def _capa(tmp_path: Path, *elementos: tuple[dict, str, object], total: object = None) -> Path:
    features = [
        {"type": "Feature", "properties": props, "geometry": {"type": tipo, "coordinates": coords}}
        for props, tipo, coords in elementos
    ]
    p = tmp_path / "capa.geojson"
    cuerpo = {"type": "FeatureCollection", "features": features}
    cuerpo["totalFeatures"] = len(features) if total is None else total
    p.write_text(json.dumps(cuerpo), encoding="utf-8")
    return p


def _cuenca(codigo: int = 10, **cambios) -> tuple[dict, str, object]:
    props = {"codcuenca": codigo, "area": 100, "nombre_cuenca": "CUENCA DE PRUEBA", "cabecera": codigo}
    return {**props, **cambios}, "MultiPolygon", [CUADRADO]


def _playa(gid: int = 1, **cambios) -> tuple[dict, str, object]:
    return {"gid": gid, "nombre": "Playa de prueba", "depto": "ROCHA", **cambios}, "Point", [-54.0, -34.5]


def _asentamiento(**cambios) -> tuple[dict, str, object]:
    props = {
        "cod_ast": 1,
        "nom_ast": "BARRIO DE PRUEBA",
        "tipo": "AI",
        "nombdepto": "RÃƒÂ\x8dO NEGRO",
        "coddepto": 12,
        "nombloc": "LOCALIDAD DE PRUEBA",
        "area": 1000,
        "obs": None,
    }
    return {**props, **cambios}, "MultiPolygon", [CUADRADO]


class TestContrato:
    def test_una_cuenca_trae_codigo_nombre_area_y_poligonos(self, tmp_path):
        (e,) = leer("cuencas_2", _capa(tmp_path, _cuenca()))
        assert (e["codigo"], e["nombre"], e["departamento"]) == (10, "CUENCA DE PRUEBA", None)
        assert e["datos"] == {"area_km2": 100, "cabecera": 10}
        assert e["bbox"] == (-57.0, -32.0, -56.0, -31.0)
        assert limites.ubicar([e], -31.5, -56.5) is e

    def test_el_codigo_de_cuenca_tiene_tantos_digitos_como_su_nivel(self, tmp_path):
        with pytest.raises(CapasInvalido, match="nivel"):
            leer("cuencas_3", _capa(tmp_path, _cuenca(10, nombrec3="CUENCA DE PRUEBA")))

    def test_una_descarga_recortada_se_rechaza(self, tmp_path):
        with pytest.raises(CapasInvalido, match="recortada"):
            leer("cuencas_2", _capa(tmp_path, _cuenca(), total=47))

    def test_una_capa_sin_elementos_se_rechaza(self, tmp_path):
        with pytest.raises(CapasInvalido):
            leer("playas", _capa(tmp_path))

    def test_el_error_del_wfs_en_xml_se_rechaza(self, tmp_path):
        p = tmp_path / "x.geojson"
        p.write_text("<ServiceExceptionReport>error</ServiceExceptionReport>", encoding="utf-8")
        with pytest.raises(CapasInvalido, match="XML"):
            leer("playas", p)

    def test_un_codigo_repetido_se_rechaza(self, tmp_path):
        with pytest.raises(CapasInvalido, match="repetido"):
            leer("playas", _capa(tmp_path, _playa(1), _playa(1)))

    def test_un_campo_que_falta_se_rechaza(self, tmp_path):
        props, tipo, coords = _playa()
        del props["depto"]
        with pytest.raises(CapasInvalido, match="depto"):
            leer("playas", _capa(tmp_path, (props, tipo, coords)))

    def test_un_nombre_vacio_se_rechaza(self, tmp_path):
        with pytest.raises(CapasInvalido, match="nombre"):
            leer("playas", _capa(tmp_path, _playa(nombre="  ")))

    def test_otra_geometria_se_rechaza(self, tmp_path):
        props, _, _ = _playa()
        with pytest.raises(CapasInvalido, match="punto"):
            leer("playas", _capa(tmp_path, (props, "MultiPolygon", [CUADRADO])))

    def test_coordenadas_en_metros_se_rechazan(self, tmp_path):
        props, tipo, _ = _playa()
        with pytest.raises(CapasInvalido, match="4326"):
            leer("playas", _capa(tmp_path, (props, tipo, [580000.0, 6140000.0])))

    def test_una_capa_desconocida_se_rechaza(self, tmp_path):
        with pytest.raises(CapasInvalido, match="playas"):
            leer("no_existe", _capa(tmp_path, _playa()))


class TestTrampas:
    def test_el_departamento_del_asentamiento_sale_del_codigo_y_no_del_texto_roto(self, tmp_path):
        (e,) = leer("asentamientos", _capa(tmp_path, _asentamiento()))
        assert e["departamento"] == "RÍO NEGRO"

    def test_un_codigo_de_departamento_imposible_se_rechaza(self, tmp_path):
        with pytest.raises(CapasInvalido, match="departamento"):
            leer("asentamientos", _capa(tmp_path, _asentamiento(coddepto=0)))

    def test_los_datos_personales_de_los_planos_no_salen(self, tmp_path):
        props = {
            "gid": 7,
            "balneario": "BALNEARIO DE PRUEBA",
            "departamento": "ROCHA          ",
            "fecha_reg": "1961-05-11Z",
            "area_has": None,
            "propietario": "PERSONA FICTICIA",
            "agrimensor": "OTRA PERSONA FICTICIA",
        }
        (e,) = leer("planos_balnearios", _capa(tmp_path, (props, "MultiPolygon", [CUADRADO])))
        assert e["departamento"] == "ROCHA"
        assert e["datos"] == {"fecha_registro": "1961-05-11", "area_ha": None}
        assert "FICTICIA" not in json.dumps(e, ensure_ascii=False)

    def test_los_datos_personales_ni_se_piden_al_servidor(self):
        url = CAPAS["planos_balnearios"]["url"]
        assert "propertyName=" in url
        for campo in ("propietario", "agrimensor", "padron", "carpeta", "link", "nota", "num_reg"):
            assert campo not in url

    def test_una_fecha_con_otro_formato_se_rechaza(self, tmp_path):
        props = {"nam": "Laguna de prueba", "regimen": "De hecho", "fc_res": "14/10/1986"}
        with pytest.raises(CapasInvalido, match="fecha"):
            leer("lagunas", _capa(tmp_path, (props, "MultiPolygon", [CUADRADO])))

    def test_la_categoria_n_a_es_nula_y_la_altura_se_descarta(self, tmp_path):
        anillo = [[lon, lat, 0.0] for lon, lat in CUADRADO[0]]
        props = {
            "idap": 1,
            "nombre": "Área de prueba",
            "categoria": "N/A",
            "estadoavan": "Ingresada al SNAP",
            "supofha": 10,
            "decreto": "1/010",
            "fechaingre": None,
        }
        (e,) = leer("areas_protegidas", _capa(tmp_path, (props, "MultiPolygon", [[anillo]])))
        assert e["datos"]["categoria"] is None
        assert e["datos"]["fecha_ingreso"] is None
        assert e["poligonos"][0][0][0] == (-57.0, -32.0)

    def test_un_curso_de_agua_es_una_linea_sin_codigo(self, tmp_path):
        props = {"nombre": "ARROYO DE PRUEBA", "regimen": "De hecho", "fc_res": "1989-11-08T02:00:00Z"}
        linea = [[[-57.0, -32.0], [-56.0, -31.0]]]
        (e,) = leer("cursos_navegables", _capa(tmp_path, (props, "MultiLineString", linea)))
        assert e["codigo"] is None
        assert e["lineas"] == [[(-57.0, -32.0), (-56.0, -31.0)]]
        assert e["datos"]["fecha_resolucion"] == "1989-11-08"


class TestSalida:
    def test_descargar_una_capa_desconocida_no_sale_a_la_red(self, tmp_path):
        with pytest.raises(CapasInvalido):
            descargar("no_existe", tmp_path / "x")

    def test_ver_filtra_por_departamento_sin_tildes_ni_mayusculas(self, tmp_path, capsys):
        p = _capa(tmp_path, _playa(1, depto="RÍO NEGRO"), _playa(2, nombre="Otra"))
        assert main(["ver", "playas", str(p), "--departamento", "rio negro"]) == 0
        assert capsys.readouterr().out.splitlines() == ["Playa de prueba (RÍO NEGRO)"]

    def test_ubicar_dice_en_que_cuenca_cae(self, tmp_path, capsys):
        p = _capa(tmp_path, _cuenca())
        assert main(["ubicar", "cuencas_2", str(p), "-31.5", "-56.5"]) == 0
        assert "CUENCA DE PRUEBA" in capsys.readouterr().out


#: Elementos de cada capa, medidos el 2026-12-13. Un número distinto es una fuente que se movió.
MEDIDO = {
    "cuencas_1": 6,
    "cuencas_2": 47,
    "cuencas_3": 298,
    "cuencas_4": 917,
    "cuencas_5": 1426,
    "areas_protegidas": 23,
    "playas": 237,
    "planos_balnearios": 1110,
    "cursos_navegables": 52,
    "lagunas": 7,
    "asentamientos": 607,
}


def test_cada_capa_tiene_su_numero_medido():
    assert set(MEDIDO) == set(CAPAS)


@pytest.mark.red
@pytest.mark.parametrize("capa", sorted(MEDIDO))
def test_la_capa_real_cumple_el_contrato(capa, tmp_path):
    elementos = leer(capa, descargar(capa, tmp_path / f"{capa}.geojson"))
    assert len(elementos) == MEDIDO[capa]


@pytest.mark.red
def test_las_cuencas_reales_estan_anidadas_y_cubren_el_pais(tmp_path):
    """Medido el 2026-12-13: cada nivel suma unos 176.260 km² y cada código cuelga de uno del anterior."""
    anterior: set[int] = set()
    for nivel in range(1, 6):
        capa = f"cuencas_{nivel}"
        cuencas = leer(capa, descargar(capa, tmp_path / capa))
        assert 176_000 < sum(c["datos"]["area_km2"] for c in cuencas) < 176_500, capa
        assert not anterior or {c["codigo"] // 10 for c in cuencas} <= anterior, capa
        anterior = {c["codigo"] for c in cuencas}


@pytest.mark.parametrize("coordenadas", [[], [[]], [[[]]]])
def test_una_geometria_sin_coordenadas_es_un_rechazo_de_la_capa(tmp_path, coordenadas):
    """Antes salía como `ValueError: min() arg is an empty sequence`, que nadie atrapa como dato malo."""
    props, _, _ = _cuenca()
    with pytest.raises(CapasInvalido):
        leer("cuencas_2", _capa(tmp_path, (props, "MultiPolygon", coordenadas)))
