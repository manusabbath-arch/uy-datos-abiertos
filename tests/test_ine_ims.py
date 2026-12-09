"""`uydatos.ine_ims`: el IMS del INE con el `.xls` real (09/12/2026) y copias retocadas en XLSX."""

from __future__ import annotations

import warnings
from datetime import date
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")
pytest.importorskip("xlrd")

from uydatos.ine_ims import ImsInvalido, _fecha, cociente, leer, main  # noqa: E402

PLANILLA = Path(__file__).parent / "fixtures" / "ine_ims_base_2008.xls"


@pytest.fixture(scope="module")
def datos() -> dict:
    return leer(PLANILLA)


def _copia(tmp_path: Path, cambio) -> Path:
    """La misma hoja en XLSX (las fechas seriales pasan a ser numeros de celda) con un cambio."""
    import xlrd

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        origen = xlrd.open_workbook(PLANILLA).sheet_by_index(0)
        libro = openpyxl.Workbook()
        hoja = libro.active
        for r in range(origen.nrows):
            hoja.append([c.value for c in origen.row(r)])
    cambio(hoja)
    p = tmp_path / "ims.xlsx"
    libro.save(p)
    return p


def _fila(hoja, mes: str) -> int:
    for fila in hoja.iter_rows():
        v = fila[0].value
        if isinstance(v, (int, float)) and not isinstance(v, bool) and f"{_fecha(float(v)):%Y-%m}" == mes:
            return fila[0].row
    raise AssertionError(mes)


def test_trae_706_meses_seguidos_con_su_base(datos):
    assert datos["base"] == "Julio 2008 = 100"
    assert (len(datos["indice"]), min(datos["indice"]), max(datos["indice"])) == (706, "1968-01", "2026-10")


def test_julio_de_2008_es_cien(datos):
    assert datos["indice"]["2008-07"] == pytest.approx(100.0, abs=1e-3)


def test_las_fechas_seriales_de_excel_se_convierten_a_primeros_de_mes():
    assert _fecha(24838.0) == date(1968, 1, 1)
    assert _fecha(46296.0) == date(2026, 10, 1)
    with pytest.raises(ImsInvalido, match="no es un día entero"):
        _fecha(24838.5)


def test_el_cociente_de_12_meses_es_la_variacion_que_publica_el_ine(datos):
    c = cociente(datos["indice"], "2026-10", "2025-10")
    assert (c - 1) * 100 == pytest.approx(5.943188359767371, abs=0.01)  # «Acum. 12 meses» de la hoja


def test_los_ultimos_meses_vienen_redondeados_y_se_aceptan(datos):
    assert datos["indice"]["2026-09"] == 533.15 and datos["variacion_mensual"]["2026-09"] == pytest.approx(
        0.1, abs=1e-9
    )


def test_un_mes_fuera_de_la_serie_se_rechaza_en_vez_de_estimarse(datos):
    with pytest.raises(ImsInvalido, match="no tiene 2026-11"):
        cociente(datos["indice"], "2026-11", "2025-11")


def test_un_hueco_se_rechaza(tmp_path):
    with pytest.raises(ImsInvalido, match="falta 2000-06"):
        leer(_copia(tmp_path, lambda h: h.delete_rows(_fila(h, "2000-06"))))


def test_un_mes_repetido_se_rechaza(tmp_path):
    def repetir(h):
        h.cell(row=_fila(h, "2000-06"), column=1).value = h.cell(row=_fila(h, "2000-05"), column=1).value

    with pytest.raises(ImsInvalido, match="2000-05 aparece dos veces"):
        leer(_copia(tmp_path, repetir))


def test_otra_base_se_rechaza(tmp_path):
    def rebasar(h):
        h.cell(row=3, column=1).value = "Base Diciembre 2010 = 100"

    with pytest.raises(ImsInvalido, match="Diciembre 2010"):
        leer(_copia(tmp_path, rebasar))


def test_una_variacion_que_no_es_la_del_indice_se_rechaza(tmp_path):
    def correr(h):
        h.cell(row=_fila(h, "2010-03"), column=3).value = 9.99

    with pytest.raises(ImsInvalido, match="2010-03.*no coincide"):
        leer(_copia(tmp_path, correr))


def test_una_fecha_que_no_es_primero_de_mes_se_rechaza(tmp_path):
    def mover(h):
        c = h.cell(row=_fila(h, "2010-03"), column=1)
        c.value = c.value + 1

    with pytest.raises(ImsInvalido, match="no es un primero de mes"):
        leer(_copia(tmp_path, mover))


def test_un_indice_no_positivo_se_rechaza(tmp_path):
    def cero(h):
        h.cell(row=_fila(h, "2010-03"), column=2).value = 0

    with pytest.raises(ImsInvalido, match="no es un número positivo"):
        leer(_copia(tmp_path, cero))


def test_algo_que_no_es_una_planilla_se_rechaza(tmp_path):
    p = tmp_path / "ims.xls"
    p.write_text("<html>Error 503</html>", encoding="utf-8")
    with pytest.raises(ImsInvalido, match="no es un XLSX"):
        leer(p)


def test_la_linea_de_comandos(capsys):
    assert main(["ver", str(PLANILLA), "2025-10", "2026-10"]) == 0
    assert "cociente 1.0594" in capsys.readouterr().out
    assert main(["ver", str(PLANILLA), "2025-10", "2031-01"]) == 1
    assert "rechazado" in capsys.readouterr().err


def _filas_retocadas(monkeypatch, cambio):
    from uydatos import hojas, ine_ims

    filas = hojas.leer(PLANILLA)
    cambio(filas)
    monkeypatch.setattr(ine_ims.hojas, "leer", lambda ruta, hoja=None: filas)


def _ultima(filas) -> list:
    return next(f for f in filas if f and f[0] == 46296.0)  # 2026-10-01


def test_la_variacion_de_febrero_de_2000_viene_como_texto_con_coma_y_se_lee_como_numero(datos):
    assert datos["variacion_mensual"]["2000-02"] == pytest.approx(-0.02)


@pytest.mark.parametrize("texto", ["oops", "1.5", "5%", "-"])
def test_una_variacion_que_es_otro_texto_se_rechaza(monkeypatch, texto):
    def cambiar(filas):
        _ultima(filas)[2] = texto

    _filas_retocadas(monkeypatch, cambiar)
    with pytest.raises(ImsInvalido, match="no es un número"):
        leer(PLANILLA)


@pytest.mark.parametrize("valor", [float("inf"), float("nan")])
def test_un_indice_infinito_o_nan_se_rechaza(monkeypatch, valor):
    _filas_retocadas(monkeypatch, lambda filas: _ultima(filas).__setitem__(1, valor))
    with pytest.raises(ImsInvalido, match="no es un número positivo"):
        leer(PLANILLA)


@pytest.mark.parametrize("serial", [1e9, 1e20, float("inf")])
def test_un_serial_que_no_es_una_fecha_se_rechaza_sin_un_overflow(monkeypatch, serial):
    _filas_retocadas(monkeypatch, lambda filas: _ultima(filas).__setitem__(0, serial))
    with pytest.raises(ImsInvalido, match="no es una fecha"):
        leer(PLANILLA)
