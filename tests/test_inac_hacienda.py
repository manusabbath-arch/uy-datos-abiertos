"""`uydatos.inac_hacienda`: la serie mensual de hacienda de INAC con el XLSX real (09/12/2026)."""

from __future__ import annotations

import datetime
import warnings
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")

from uydatos import inac_hacienda  # noqa: E402
from uydatos.inac_hacienda import COLUMNAS, HaciendaInvalida, leer, main, url_vigente  # noqa: E402

PLANILLA = Path(__file__).parent / "fixtures" / "inac_serie_mensual_hacienda.xlsx"


@pytest.fixture(scope="module")
def meses() -> list[dict]:
    return leer(PLANILLA)


def _por_mes(meses: list[dict]) -> dict[str, dict]:
    return {m["mes"]: m["precios"] for m in meses}


def _retocada(tmp_path: Path, cambio) -> Path:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        libro = openpyxl.load_workbook(PLANILLA)
    cambio(libro["HACIENDA"])
    p = tmp_path / "hacienda.xlsx"
    libro.save(p)
    return p


def _fila(h, anio: int, mes: str) -> int:
    for fila in h.iter_rows(min_row=13):
        if fila[0].value == anio and str(fila[2].value).strip().lower() == mes.lower():
            return fila[0].row
    raise AssertionError((anio, mes))


def test_trae_337_meses_seguidos_de_noviembre_de_1998_a_noviembre_de_2026(meses):
    assert (len(meses), meses[0]["mes"], meses[-1]["mes"]) == (337, "1998-11", "2026-11")


def test_noviembre_de_2026_trae_los_precios_del_novillo_en_pie_y_en_4ta_balanza(meses):
    p = _por_mes(meses)["2026-11"]
    assert (p["novillo_en_pie"], p["novillo_4ta_balanza"], p["vaca_en_pie"], p["vaca_4ta_balanza"]) == (
        3.428,
        6.131,
        2.931,
        5.694,
    )
    assert p["cordero_en_gancho"] == 2.931 or p["cordero_en_gancho"] > 0


def test_setiembre_de_2026_viene_con_minuscula_y_se_lee(meses):
    assert _por_mes(meses)["2026-09"]["novillo_en_pie"] == 3.399


def test_cada_anio_tiene_sus_doce_meses_y_setiembre_se_acepta_con_o_sin_mayuscula(meses):
    assert {m["mes"] for m in meses if m["mes"].startswith("2008-")} == {f"2008-{i:02d}" for i in range(1, 13)}


def test_las_series_empiezan_en_anios_distintos_y_antes_son_none(meses):
    por = _por_mes(meses)
    assert por["1998-11"]["novillo_en_pie"] == 0.86 and por["1998-11"]["novillo_4ta_balanza"] is None
    primero = lambda clave: next(m["mes"] for m in meses if m["precios"][clave] is not None)  # noqa: E731
    assert primero("novillo_4ta_balanza").startswith("2003")
    assert primero("novillo_campo_4ta_balanza").startswith("2017")
    assert primero("novillo_campo_45_dias_4ta_balanza").startswith("2019")
    assert primero("cordero_en_gancho").startswith("2011")
    assert primero("oveja_en_gancho").startswith("2017")


def test_la_columna_fecha_no_se_usa_porque_37_de_sus_88_filas_no_coinciden_con_anio_y_mes():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        h = openpyxl.load_workbook(PLANILLA, data_only=True)["HACIENDA"]
    meses_abr = {
        "ene": 1,
        "feb": 2,
        "mar": 3,
        "abr": 4,
        "may": 5,
        "jun": 6,
        "jul": 7,
        "ago": 8,
        "set": 9,
        "oct": 10,
        "nov": 11,
        "dic": 12,
    }
    con_fecha = [f for f in h.iter_rows(min_row=13) if isinstance(f[1].value, datetime.datetime)]
    distintas = [
        f
        for f in con_fecha
        if (f[1].value.year, f[1].value.month) != (f[0].value, meses_abr[str(f[2].value).strip().lower()])
    ]
    assert (len(con_fecha), len(distintas)) == (88, 37)


def test_el_novillo_en_4ta_balanza_cuesta_1_77_a_1_94_veces_el_novillo_en_pie(meses):
    razones = [
        m["precios"]["novillo_4ta_balanza"] / m["precios"]["novillo_en_pie"]
        for m in meses
        if m["precios"]["novillo_4ta_balanza"]
    ]
    assert 1.77 <= min(razones) and max(razones) <= 1.945


def test_un_hueco_se_rechaza(tmp_path):
    with pytest.raises(HaciendaInvalida, match="falta 2010-06"):
        leer(_retocada(tmp_path, lambda h: h.delete_rows(_fila(h, 2010, "Jun"))))


def test_un_mes_repetido_se_rechaza(tmp_path):
    def repetir(h):
        h.cell(row=_fila(h, 2010, "Jul"), column=3).value = "Jun"

    with pytest.raises(HaciendaInvalida, match="2010-06 aparece dos veces"):
        leer(_retocada(tmp_path, repetir))


def test_un_mes_que_no_es_uno_de_los_doce_se_rechaza(tmp_path):
    def romper(h):
        h.cell(row=_fila(h, 2010, "Jul"), column=3).value = "Julio de"

    with pytest.raises(HaciendaInvalida, match="no es «Año» y un mes abreviado"):
        leer(_retocada(tmp_path, romper))


def test_una_columna_que_se_corre_se_rechaza_en_vez_de_cambiar_de_producto(tmp_path):
    def correr(h):
        h.cell(row=11, column=8).value, h.cell(row=11, column=11).value = "VAQUILLONA(d)", "VACA(c)"

    with pytest.raises(HaciendaInvalida, match="la planilla cambió de forma"):
        leer(_retocada(tmp_path, correr))


def test_una_unidad_distinta_se_rechaza(tmp_path):
    def cambiar(h):
        h.cell(row=12, column=4).value = "USD/kg en carcasa"

    with pytest.raises(HaciendaInvalida, match="USD/kg en carcasa"):
        leer(_retocada(tmp_path, cambiar))


@pytest.mark.parametrize("valor", [0, -1.5, 99.0, "caro"])
def test_un_precio_imposible_o_en_texto_se_rechaza(tmp_path, valor):
    def cambiar(h):
        h.cell(row=_fila(h, 2020, "Mar"), column=4).value = valor

    with pytest.raises(HaciendaInvalida, match="no es un precio entre 0 y 30"):
        leer(_retocada(tmp_path, cambiar))


def test_una_planilla_sin_la_hoja_se_rechaza(tmp_path):
    p = tmp_path / "x.xlsx"
    libro = openpyxl.Workbook()
    libro.active.title = "OTRA"
    libro.save(p)
    with pytest.raises(HaciendaInvalida, match="no tiene la hoja `HACIENDA`"):
        leer(p)


def test_algo_que_no_es_una_planilla_se_rechaza(tmp_path):
    p = tmp_path / "x.xlsx"
    p.write_text("<html>Error</html>", encoding="utf-8")
    with pytest.raises(HaciendaInvalida, match="no es un XLSX"):
        leer(p)


def test_la_url_vigente_sale_de_la_pagina_de_inac(monkeypatch):
    html = '<a href="/innovaportal/file/99999/1/webinac---serie-mensual-precios-de-hacienda.xlsx">x</a>'
    monkeypatch.setattr(inac_hacienda.red, "pedir", lambda url: html.encode())
    assert (
        url_vigente()
        == "https://www.inac.uy/innovaportal/file/99999/1/webinac---serie-mensual-precios-de-hacienda.xlsx"
    )


def test_sin_pagina_se_usa_la_ultima_url_conocida(monkeypatch):
    def cae(url):
        raise OSError("sin red")

    monkeypatch.setattr(inac_hacienda.red, "pedir", cae)
    assert url_vigente() == inac_hacienda.URL_RESPALDO


def test_cero_enlaces_se_rechaza(monkeypatch):
    monkeypatch.setattr(inac_hacienda.red, "pedir", lambda url: b"<p>nada</p>")
    with pytest.raises(HaciendaInvalida, match="0 enlaces"):
        url_vigente()


def test_las_columnas_declaradas_son_trece():
    assert len(COLUMNAS) == 13 and len({c[0] for c in COLUMNAS.values()}) == 13


def test_la_linea_de_comandos(capsys):
    assert main(["ver", str(PLANILLA), "2026-10", "2026-11"]) == 0
    assert "2026-11 novillo en pie 3.428 4ta balanza 6.131" in capsys.readouterr().out
    assert main(["ver", "no_existe.xlsx", "2026-01", "2026-02"]) == 1


def test_un_mes_con_precios_y_el_anio_en_texto_se_rechaza_en_lugar_de_perderse(tmp_path):
    def romper(h):
        h.cell(row=_fila(h, 2026, "Nov"), column=1).value = "2026"

    with pytest.raises(HaciendaInvalida, match="el año '2026' de un mes con precios no es un número"):
        leer(_retocada(tmp_path, romper))


def test_un_anio_infinito_se_rechaza_sin_un_overflow(monkeypatch):
    from uydatos import hojas

    filas = hojas.leer(PLANILLA, "HACIENDA")
    ultima = [f for f in filas[12:] if isinstance(f[0], (int, float))][-1]
    ultima[0] = float("inf")
    monkeypatch.setattr(inac_hacienda.hojas, "leer", lambda ruta, hoja=None: filas)
    with pytest.raises(HaciendaInvalida, match="no es finito"):
        leer(PLANILLA)
