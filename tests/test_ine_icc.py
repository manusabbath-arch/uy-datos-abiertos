"""`uydatos.ine_icc`: el ICCV del INE con el XLSX real (09/12/2026) y copias retocadas."""

from __future__ import annotations

import datetime
import warnings
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")

from uydatos.ine_icc import SERIES, IccInvalido, cociente, leer, main  # noqa: E402

PLANILLA = Path(__file__).parent / "fixtures" / "ine_icc_base_2023.xlsx"


@pytest.fixture(scope="module")
def datos() -> dict:
    return leer(PLANILLA)


def _retocada(tmp_path: Path, cambio) -> Path:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        libro = openpyxl.load_workbook(PLANILLA)
    cambio(libro[libro.sheetnames[0]])
    p = tmp_path / "icc.xlsx"
    libro.save(p)
    return p


def _fila(h, anio: int, mes: int) -> int:
    for fila in h.iter_rows():
        v = fila[0].value
        if isinstance(v, datetime.datetime) and (v.year, v.month) == (anio, mes):
            return fila[0].row
    raise AssertionError((anio, mes))


def test_trae_tres_series_con_su_cobertura_distinta(datos):
    s = datos["series"]
    assert datos["base"] == "Junio 2023 = 100"
    assert {k: (len(v), min(v), max(v)) for k, v in s.items()} == {
        "iccv": (41, "2023-06", "2026-10"),
        "iccv_pu": (610, "1976-01", "2026-10"),
        "iccv_pr": (41, "2023-06", "2026-10"),
    }


def test_junio_de_2023_es_cien_en_las_tres_series(datos):
    assert {k: datos["series"][k]["2023-06"] for k in SERIES} == {"iccv": 100.0, "iccv_pu": 100.0, "iccv_pr": 100.0}


def test_la_serie_anterior_a_2023_es_la_de_participacion_publica_y_no_el_indice_general(datos):
    assert "2020-01" in datos["series"]["iccv_pu"] and "2020-01" not in datos["series"]["iccv"]


def test_es_la_serie_oficial_y_no_la_recalculada_del_laudo(datos):
    """Abril de 2026: 114,43 oficial; el recálculo teórico del 09/09/2026 daba 117,71."""
    s = datos["series"]["iccv"]
    assert round(s["2026-04"], 2) == 114.43
    assert round(cociente(s, "2026-07", "2026-06") - 1, 4) == pytest.approx(0.0297, abs=1e-4)  # el laudo entra en julio


def test_el_cociente_de_12_meses_coincide_con_el_acumulado_que_publica_la_hoja(datos):
    assert (cociente(datos["series"]["iccv_pu"], "2026-10", "2025-10") - 1) * 100 == pytest.approx(
        5.107415984, abs=0.01
    )
    assert (cociente(datos["series"]["iccv"], "2026-10", "2025-10") - 1) * 100 == pytest.approx(5.088022623, abs=0.01)


def test_los_meses_corregidos_de_2017_traen_el_texto_de_su_nota(datos):
    assert datos["corregidos"] == {
        "2017-06": "Datos corregidos a Octubre 2017.",
        "2017-07": "Datos corregidos a Octubre 2017.",
        "2017-08": "Datos corregidos a Octubre 2017.",
        "2017-10": "Datos corregidos a Diciembre 2017.",
    }


def test_enero_de_1976_es_un_numero_minusculo_por_el_cambio_de_base(datos):
    assert datos["series"]["iccv_pu"]["1976-01"] < 0.001


def test_un_mes_fuera_de_la_serie_se_rechaza(datos):
    with pytest.raises(IccInvalido, match="no tiene 2023-05"):
        cociente(datos["series"]["iccv"], "2023-05", "2022-05")


def test_un_hueco_en_la_serie_larga_se_rechaza(tmp_path):
    with pytest.raises(IccInvalido, match="falta 2000-06"):
        leer(_retocada(tmp_path, lambda h: h.delete_rows(_fila(h, 2000, 6))))


def test_otra_base_se_rechaza(tmp_path):
    def rebasar(h):
        h.cell(row=3, column=1).value = "Base Diciembre 1999 = 100"

    with pytest.raises(IccInvalido, match="Diciembre 1999"):
        leer(_retocada(tmp_path, rebasar))


def test_una_serie_con_otro_nombre_se_rechaza(tmp_path):
    def cambiar(h):
        h.cell(row=6, column=8).value = "ICCVPx"

    with pytest.raises(IccInvalido, match="se esperaba 'ICCVPu'"):
        leer(_retocada(tmp_path, cambiar))


def test_una_subcabecera_corrida_se_rechaza(tmp_path):
    def cambiar(h):
        h.cell(row=8, column=5).value = "Acum. mes"

    with pytest.raises(IccInvalido, match="la cabecera es"):
        leer(_retocada(tmp_path, cambiar))


def test_una_variacion_que_no_es_la_del_indice_se_rechaza(tmp_path):
    def romper(h):
        h.cell(row=_fila(h, 2010, 3), column=9).value = 9.99

    with pytest.raises(IccInvalido, match="2010-03.*no coincide"):
        leer(_retocada(tmp_path, romper))


def test_una_marca_sin_nota_se_rechaza(tmp_path):
    def romper(h):
        h.cell(row=_fila(h, 2017, 6), column=2).value = "(9)"

    with pytest.raises(IccInvalido, match="no tiene nota al pie"):
        leer(_retocada(tmp_path, romper))


def test_un_indice_no_positivo_se_rechaza(tmp_path):
    def cero(h):
        h.cell(row=_fila(h, 2010, 3), column=8).value = 0

    with pytest.raises(IccInvalido, match="no es un número positivo"):
        leer(_retocada(tmp_path, cero))


def test_las_series_que_terminan_en_meses_distintos_se_rechazan(tmp_path):
    def cortar(h):
        r = _fila(h, 2026, 10)
        for col in (3, 4, 5, 6):
            h.cell(row=r, column=col).value = None

    with pytest.raises(IccInvalido, match="terminan en meses distintos"):
        leer(_retocada(tmp_path, cortar))


def test_algo_que_no_es_una_planilla_se_rechaza(tmp_path):
    p = tmp_path / "icc.xlsx"
    p.write_text("<html>Error</html>", encoding="utf-8")
    with pytest.raises(IccInvalido, match="no es un XLSX"):
        leer(p)


def test_la_linea_de_comandos(capsys):
    assert main(["ver", str(PLANILLA), "iccv_pu", "2025-10", "2026-10"]) == 0
    assert "cociente 1.0511" in capsys.readouterr().out
    assert main(["ver", str(PLANILLA), "iccv", "2020-01", "2026-10"]) == 1
    assert "rechazado" in capsys.readouterr().err


def test_una_planilla_de_una_sola_columna_se_rechaza_sin_un_indexerror(tmp_path):
    p = tmp_path / "angosta.xlsx"
    libro = openpyxl.Workbook()
    h = libro.active
    for fila in (
        "Índice del Costo de la Construcción de Vivienda.",
        "Nivel General",
        "Base Junio 2023 = 100",
        "Período: Enero 1976 -",
    ):
        h.append([fila])
    h.append(["Mes y año"])
    libro.save(p)
    with pytest.raises(IccInvalido):
        leer(p)


def _filas(monkeypatch, cambio):
    from uydatos import hojas, ine_icc

    filas = hojas.leer(PLANILLA)
    cambio(filas)
    monkeypatch.setattr(ine_icc.hojas, "leer", lambda ruta, hoja=None: filas)


def _ultima(filas) -> list:
    return [f for f in filas if f and isinstance(f[0], datetime.datetime)][-1]


@pytest.mark.parametrize("valor", [float("inf"), float("nan")])
def test_un_indice_infinito_o_nan_se_rechaza(monkeypatch, valor):
    _filas(monkeypatch, lambda filas: _ultima(filas).__setitem__(7, valor))
    with pytest.raises(IccInvalido, match="no es un número positivo"):
        leer(PLANILLA)


@pytest.mark.parametrize("valor", ["oops", float("inf")])
def test_una_variacion_con_algo_que_no_es_un_numero_se_rechaza(monkeypatch, valor):
    _filas(monkeypatch, lambda filas: _ultima(filas).__setitem__(8, valor))
    with pytest.raises(IccInvalido, match="la variación .* no es un número"):
        leer(PLANILLA)


def test_un_zip_roto_se_rechaza_como_planilla_y_no_con_un_badzipfile(tmp_path):
    p = tmp_path / "roto.xlsx"
    p.write_bytes(b"PK\x03\x04" + b"basura" * 20)
    with pytest.raises(IccInvalido, match="el XLSX está roto"):
        leer(p)
