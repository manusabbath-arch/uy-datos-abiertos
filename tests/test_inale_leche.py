"""`uydatos.inale_leche`: la remisión de leche de INALE con el `.xls` real (09/12/2026) y copias retocadas."""

from __future__ import annotations

import warnings
from datetime import date
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")
xlrd = pytest.importorskip("xlrd")

from uydatos import inale_leche  # noqa: E402
from uydatos.inale_leche import LecheInvalida, leer, main, url_vigente  # noqa: E402

PLANILLA = Path(__file__).parent / "fixtures" / "inale_remision_a_planta.xls"


@pytest.fixture(scope="module")
def meses() -> list[dict]:
    return leer(PLANILLA)


def _copia(tmp_path: Path, cambio, hoja: str = "Listado Datos") -> Path:
    """La hoja `Listado Datos` en un XLSX, con un cambio."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        libro = xlrd.open_workbook(PLANILLA)
        origen = libro.sheet_by_name(hoja)
        nuevo = openpyxl.Workbook()
        h = nuevo.active
        h.title = hoja
        for r in range(origen.nrows):
            h.append([c.value for c in origen.row(r)])
    cambio(h)
    p = tmp_path / "leche.xlsx"
    nuevo.save(p)
    return p


def _serial(anio: int, mes: int) -> float:
    return float((date(anio, mes, 1) - date(1899, 12, 30)).days)


def _fila(h, serial: float) -> int:
    for fila in h.iter_rows():
        if fila[1].value == serial:
            return fila[1].row
    raise AssertionError(serial)


def test_trae_298_meses_seguidos_de_2002_a_2026(meses):
    assert (len(meses), meses[0]["mes"], meses[-1]["mes"]) == (298, "2002-01", "2026-10")


def test_enero_de_2002_es_el_primer_mes_de_la_serie(meses):
    assert meses[0] == {
        "mes": "2002-01",
        "litros": 105355000.0,
        "solidos_kg": pytest.approx(7075220.38),
        "grasa": 0.0352,
        "proteina": 0.03,
    }


def test_octubre_de_2026_trae_decimales_en_los_litros_y_no_se_marca_como_estimado(meses):
    ultimo = meses[-1]
    assert ultimo["litros"] != int(ultimo["litros"])
    assert "estimado" not in ultimo  # la planilla no dice qué meses lo son


def test_los_solidos_son_litros_por_1_03_por_grasa_mas_proteina_en_todos_los_meses(meses):
    for m in meses:
        assert m["solidos_kg"] == pytest.approx(m["litros"] * 1.03 * (m["grasa"] + m["proteina"]), rel=1e-4), m["mes"]


def test_grasa_y_proteina_son_fracciones(meses):
    assert all(0.02 < m["grasa"] < 0.06 and 0.02 < m["proteina"] < 0.06 for m in meses)


def test_abril_y_mayo_de_2002_repiten_el_mismo_valor_tal_como_lo_publica_la_fuente(meses):
    por_mes = {m["mes"]: m["litros"] for m in meses}
    assert por_mes["2002-04"] == pytest.approx(por_mes["2002-05"])


def test_el_ultimo_anio_crece_contra_el_anterior(meses):
    por_mes = {m["mes"]: m["litros"] for m in meses}
    assert 0.9 < por_mes["2026-10"] / por_mes["2025-10"] < 1.3


def test_un_hueco_se_rechaza(tmp_path):
    p = _copia(tmp_path, lambda h: h.delete_rows(_fila(h, _serial(2004, 6))))  # 2004-06
    with pytest.raises(LecheInvalida, match="falta 2004-06"):
        leer(p)


def test_un_mes_repetido_se_rechaza(tmp_path):
    def repetir(h):
        h.cell(row=_fila(h, _serial(2004, 7)), column=2).value = _serial(2004, 6)

    with pytest.raises(LecheInvalida, match="2004-06 aparece dos veces"):
        leer(_copia(tmp_path, repetir))


def test_una_fecha_que_no_es_primero_de_mes_se_rechaza(tmp_path):
    def mover(h):
        h.cell(row=_fila(h, _serial(2004, 6)), column=2).value = _serial(2004, 6) + 1

    with pytest.raises(LecheInvalida, match="no es un primero de mes"):
        leer(_copia(tmp_path, mover))


def test_unos_solidos_que_no_cierran_la_cuenta_se_rechazan(tmp_path):
    def romper(h):
        c = h.cell(row=_fila(h, _serial(2004, 6)), column=4)
        c.value = c.value * 1.2

    with pytest.raises(LecheInvalida, match="no son litros x 1,03"):
        leer(_copia(tmp_path, romper))


def test_una_grasa_en_porcentaje_en_lugar_de_fraccion_se_rechaza(tmp_path):
    def porcentaje(h):
        h.cell(row=_fila(h, _serial(2004, 6)), column=5).value = 3.6

    with pytest.raises(LecheInvalida, match="no son fracciones"):
        leer(_copia(tmp_path, porcentaje))


def test_un_valor_no_positivo_o_ilegible_se_rechaza(tmp_path):
    def cero(h):
        h.cell(row=_fila(h, _serial(2004, 6)), column=3).value = 0

    with pytest.raises(LecheInvalida, match="litros 0"):
        leer(_copia(tmp_path, cero))


def test_una_planilla_sin_la_hoja_de_datos_se_rechaza(tmp_path):
    p = tmp_path / "sin_hoja.xlsx"
    libro = openpyxl.Workbook()
    libro.active.title = "Remisión a planta"
    libro.save(p)
    with pytest.raises(LecheInvalida, match="no tiene la hoja `Listado Datos`"):
        leer(p)


def test_una_cabecera_distinta_se_rechaza(tmp_path):
    def cambiar(h):
        for fila in h.iter_rows():
            if fila[2].value == "Remisión (litros)":
                fila[2].value = "Remisión (hectolitros)"

    with pytest.raises(LecheInvalida, match="la cabecera es"):
        leer(_copia(tmp_path, cambiar))


def test_algo_que_no_es_una_planilla_se_rechaza(tmp_path):
    p = tmp_path / "x.xls"
    p.write_text("<html>Error</html>", encoding="utf-8")
    with pytest.raises(LecheInvalida, match="no es un XLSX"):
        leer(p)


def test_la_url_vigente_sale_de_la_pagina_de_inale(monkeypatch):
    html = '<a href="https://www.inale.org/wp-content/uploads/2026/11/Remision-a-planta-y-composicion.xls">x</a>'
    monkeypatch.setattr(inale_leche.red, "pedir", lambda url: html.encode())
    assert url_vigente().endswith("/2026/11/Remision-a-planta-y-composicion.xls")


def test_sin_pagina_se_usa_la_ultima_url_conocida(monkeypatch):
    def cae(url):
        raise OSError("sin red")

    monkeypatch.setattr(inale_leche.red, "pedir", cae)
    assert url_vigente() == inale_leche.URL_RESPALDO


@pytest.mark.parametrize(
    "html, cuantos",
    [
        ("<p>sin enlaces</p>", 0),
        (
            '<a href="https://x/2026/10/Remision-a-planta-y-composicion.xls"></a><a href="https://x/2026/11/Remision-a-planta-y-composicion.xls"></a>',
            2,
        ),
    ],
)
def test_cero_o_dos_enlaces_se_rechazan(monkeypatch, html, cuantos):
    monkeypatch.setattr(inale_leche.red, "pedir", lambda url: html.encode())
    with pytest.raises(LecheInvalida, match=f"{cuantos} enlaces"):
        url_vigente()


def test_la_linea_de_comandos(capsys):
    assert main(["ver", str(PLANILLA), "2026-09", "2026-10"]) == 0
    salida = capsys.readouterr().out
    assert "# 298 meses, 2002-01 a 2026-10" in salida and "2026-10" in salida
    assert main(["ver", "no_existe.xls", "2026-01", "2026-02"]) == 1


def test_un_mes_con_mediciones_y_la_fecha_en_texto_se_rechaza_en_lugar_de_perderse(tmp_path):
    def romper(h):
        h.cell(row=_fila(h, _serial(2026, 10)), column=2).value = "2026-10-01"

    with pytest.raises(LecheInvalida, match="la fecha '2026-10-01' de un mes con mediciones no es un serial"):
        leer(_copia(tmp_path, romper))


def _filas(monkeypatch, cambio):
    from uydatos import hojas

    filas = hojas.leer(PLANILLA, "Listado Datos")
    cambio(filas)
    monkeypatch.setattr(inale_leche.hojas, "leer", lambda ruta, hoja=None: filas)


def _ultima(filas) -> list:
    return [f for f in filas if len(f) > 1 and isinstance(f[1], float)][-1]


@pytest.mark.parametrize("serial", [1e20, 1e9, float("inf")])
def test_un_serial_que_no_es_una_fecha_se_rechaza_sin_un_overflow(monkeypatch, serial):
    _filas(monkeypatch, lambda filas: _ultima(filas).__setitem__(1, serial))
    with pytest.raises(LecheInvalida, match="no es una fecha"):
        leer(PLANILLA)


def test_unas_mediciones_infinitas_se_rechazan_aunque_los_solidos_sean_infinitos_tambien(monkeypatch):
    def cambiar(filas):
        f = _ultima(filas)
        f[2] = f[3] = float("inf")

    _filas(monkeypatch, cambiar)
    with pytest.raises(LecheInvalida, match="no es un número positivo"):
        leer(PLANILLA)
