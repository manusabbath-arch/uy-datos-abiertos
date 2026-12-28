"""La salida uniforme: columnas declaradas, CSV y JSON que se leen con la biblioteca estándar. Sin red."""

from __future__ import annotations

import csv
import io
import json
from datetime import date, datetime

import pytest

from uydatos import procedencia, salida
from uydatos.errores import DatosInvalidos

COLUMNAS = {"dia": "date", "nombre": "str", "n": "int", "valor": "float", "activo": "bool"}
FILA = {"dia": date(2026, 12, 28), "nombre": 'Río "Negro", sur', "n": 3, "valor": 1.5, "activo": True}


def _csv(tabla: salida.Tabla) -> list[dict]:
    return list(csv.DictReader(io.StringIO(salida.a_csv(tabla), newline="")))


def test_una_serie_sale_en_forma_larga():
    t = salida.series({"dólar": {date(2026, 12, 2): 41.3, date(2026, 12, 1): 41.0}, "euro": {date(2026, 12, 1): 48.0}})
    assert list(t.columnas) == ["fecha", "serie", "valor"]
    assert _csv(t) == [
        {"fecha": "2026-12-01", "serie": "dólar", "valor": "41.0"},
        {"fecha": "2026-12-02", "serie": "dólar", "valor": "41.3"},
        {"fecha": "2026-12-01", "serie": "euro", "valor": "48.0"},
    ]


def test_una_serie_mensual_declara_mes_y_no_inventa_un_dia():
    t = salida.series({"ipc": {"2026-11": 120.18}}, fecha="mes")
    assert json.loads(salida.a_json(t))["columnas"][0] == {"nombre": "fecha", "tipo": "mes"}
    assert _csv(t)[0]["fecha"] == "2026-11"


def test_una_lista_de_filas_en_csv_y_json():
    t = salida.tabla([FILA], COLUMNAS)
    assert _csv(t) == [{"dia": "2026-12-28", "nombre": 'Río "Negro", sur', "n": "3", "valor": "1.5", "activo": "true"}]
    d = json.loads(salida.a_json(t))
    assert d["columnas"] == [{"nombre": c, "tipo": x} for c, x in COLUMNAS.items()]
    assert d["filas"] == [{**FILA, "dia": "2026-12-28"}]


def test_el_csv_es_rfc_4180_con_un_solo_encabezado_y_sin_comentarios():
    texto = salida.a_csv(salida.tabla([FILA], COLUMNAS))
    assert texto.startswith("dia,nombre,n,valor,activo\r\n")
    assert texto.count("\r\n") == 2 and "#" not in texto


def test_un_texto_con_salto_de_linea_no_rompe_el_csv():
    t = salida.tabla([{"nombre": "uno\ndos"}], {"nombre": "str"})
    assert _csv(t) == [{"nombre": "uno\ndos"}]


def test_none_sale_vacio_o_null_y_nunca_cero():
    t = salida.series({"lluvia": {date(2026, 12, 1): None, date(2026, 12, 2): 0.0}})
    assert [f["valor"] for f in _csv(t)] == ["", "0.0"]
    assert [f["valor"] for f in json.loads(salida.a_json(t))["filas"]] == [None, 0.0]


def test_una_tabla_de_una_columna_con_none_no_pierde_la_fila():
    assert _csv(salida.tabla([{"v": None}, {"v": 1}], {"v": "int"})) == [{"v": ""}, {"v": "1"}]


@pytest.mark.parametrize(
    "columna,malo",
    [
        ("n", "3"),
        ("n", 3.0),
        ("n", True),
        ("valor", "1.5"),
        ("valor", True),
        ("valor", float("nan")),
        ("valor", float("inf")),
        ("nombre", 5),
        ("activo", 1),
        ("dia", "2026-12-28"),
        ("dia", datetime(2026, 12, 28, 10, 0)),
    ],
)
def test_un_valor_que_no_es_del_tipo_declarado_se_rechaza(columna, malo):
    with pytest.raises(DatosInvalidos, match=f"fila 2, columna '{columna}'"):
        salida.tabla([FILA, {**FILA, columna: malo}], COLUMNAS)


@pytest.mark.parametrize("malo", ["2026-13", "2026-1", "2026-12-01", 202612])
def test_un_mes_mal_escrito_se_rechaza(malo):
    with pytest.raises(DatosInvalidos, match="mes"):
        salida.series({"x": {malo: 1.0}}, fecha="mes")


def test_un_entero_vale_en_una_columna_float_y_no_se_convierte():
    assert json.loads(salida.a_json(salida.series({"x": {date(2026, 1, 1): 5}})))["filas"][0]["valor"] == 5


def test_una_columna_que_falta_o_sobra_se_rechaza():
    with pytest.raises(DatosInvalidos, match="faltan.*'n'"):
        salida.tabla([{k: v for k, v in FILA.items() if k != "n"}], COLUMNAS)
    with pytest.raises(DatosInvalidos, match="sobran.*'extra'"):
        salida.tabla([{**FILA, "extra": 1}], COLUMNAS)


def test_un_tipo_desconocido_es_un_error_de_programa():
    with pytest.raises(ValueError, match="decimal") as e:
        salida.tabla([], {"x": "decimal"})
    assert not isinstance(e.value, DatosInvalidos)


def test_datetime_sale_en_iso_8601():
    t = salida.tabla([{"hora": datetime(2026, 12, 28, 9, 5)}], {"hora": "datetime"})
    assert _csv(t) == [{"hora": "2026-12-28T09:05:00"}]


def test_cero_filas_deja_el_encabezado():
    t = salida.tabla([], {"a": "int", "b": "str"})
    assert salida.a_csv(t) == "a,b\r\n"
    assert json.loads(salida.a_json(t))["filas"] == []


def test_el_sello_va_en_el_json_y_sin_sello_es_null():
    t = salida.tabla([FILA], COLUMNAS)
    s = procedencia.sello("INE", url="https://example.org", filas=1)
    assert json.loads(salida.a_json(t, s))["sello"] == s
    assert json.loads(salida.a_json(t))["sello"] is None
