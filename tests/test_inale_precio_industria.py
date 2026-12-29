"""`uydatos.inale_precio_industria`: el archivo de INALE con el `.xlsx` real (24/12/2026) y copias retocadas."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")

from uydatos import inale_precio_industria  # noqa: E402
from uydatos.inale_precio_industria import PrecioInvalido, leer, main, url_vigente  # noqa: E402

PLANILLA = Path(__file__).parent / "fixtures" / "inale_precio_industria.xlsx"
CAMPOS_PESOS = (
    ("promedio_pesos", "promedio_usd"),
    ("interno_pesos", "interno_usd"),
    ("exportacion_pesos", "exportacion_usd"),
)


@pytest.fixture(scope="module")
def meses() -> list[dict]:
    return leer(PLANILLA)


def _copia(tmp_path: Path, cambio) -> Path:
    """La planilla real con un cambio en `Listado Datos`."""
    libro = openpyxl.load_workbook(PLANILLA, data_only=True)
    cambio(libro["Listado Datos"])
    p = tmp_path / "precio.xlsx"
    libro.save(p)
    return p


def _fila(h, fecha: datetime) -> int:
    for fila in h.iter_rows():
        if fila[1].value == fecha:
            return fila[1].row
    raise AssertionError(fecha)


def test_trae_130_meses_seguidos_de_2016_a_2026(meses):
    assert (len(meses), meses[0]["mes"], meses[-1]["mes"]) == (130, "2016-01", "2026-10")


def test_enero_de_2016_es_el_primer_mes_de_la_serie(meses):
    assert meses[0] == {
        "mes": "2016-01",
        "tipo_cambio": pytest.approx(30.818),
        "promedio_usd": pytest.approx(0.5299476947210516),
        "promedio_pesos": pytest.approx(16.33192805591337),
        "interno_usd": pytest.approx(0.769674111780596),
        "interno_pesos": pytest.approx(23.719816776854408),
        "exportacion_usd": pytest.approx(0.3628673435530687),
        "exportacion_pesos": pytest.approx(11.182845793618473),
    }


def test_octubre_de_2026_cierra_la_serie(meses):
    assert meses[-1] == {
        "mes": "2026-10",
        "tipo_cambio": pytest.approx(40.17),
        "promedio_usd": pytest.approx(0.6126126825041558),
        "promedio_pesos": pytest.approx(24.60865145619194),
        "interno_usd": pytest.approx(1.0834829317804524),
        "interno_pesos": pytest.approx(43.523509369620776),
        "exportacion_usd": pytest.approx(0.5229505238977199),
        "exportacion_pesos": pytest.approx(21.00692254497141),
    }


def test_el_precio_en_pesos_cierra_con_el_tipo_de_cambio_en_casi_todos_los_meses(meses):
    """Las columnas en $ son `=US$*$TC`; medido: 99 % de las celdas cierran dentro del 1 %."""
    total = cierran = 0
    for m in meses:
        for pesos, usd in CAMPOS_PESOS:
            total += 1
            if abs(m[pesos] / (m[usd] * m["tipo_cambio"]) - 1) <= 0.01:
                cierran += 1
    assert cierran / total > 0.98


def test_abril_de_2021_es_la_excepcion_medida_del_mercado_interno(meses):
    """El archivo trae 22,76 escrito a mano donde la fórmula daría 0,6373 × 44,09 = 28,10: no se corrige."""
    abril = next(m for m in meses if m["mes"] == "2021-04")
    assert abril["interno_pesos"] == pytest.approx(22.758681326460696)
    assert abs(abril["interno_pesos"] / (abril["interno_usd"] * abril["tipo_cambio"]) - 1) > 0.15


def test_un_hueco_se_rechaza(tmp_path):
    p = _copia(tmp_path, lambda h: h.delete_rows(_fila(h, datetime(2021, 4, 1))))
    with pytest.raises(PrecioInvalido, match="falta 2021-04"):
        leer(p)


def test_un_mes_repetido_se_rechaza(tmp_path):
    def repetir(h):
        h.cell(row=_fila(h, datetime(2021, 5, 1)), column=2).value = datetime(2021, 4, 1)

    with pytest.raises(PrecioInvalido, match="2021-04 aparece dos veces"):
        leer(_copia(tmp_path, repetir))


def test_una_fecha_que_no_es_primero_de_mes_se_rechaza(tmp_path):
    def mover(h):
        h.cell(row=_fila(h, datetime(2021, 4, 1)), column=2).value = datetime(2021, 4, 2)

    with pytest.raises(PrecioInvalido, match="no es un primero de mes"):
        leer(_copia(tmp_path, mover))


def test_un_precio_no_positivo_se_rechaza(tmp_path):
    def cero(h):
        h.cell(row=_fila(h, datetime(2021, 4, 1)), column=4).value = 0

    with pytest.raises(PrecioInvalido, match="promedio_usd 0"):
        leer(_copia(tmp_path, cero))


def test_una_planilla_sin_la_hoja_de_datos_se_rechaza(tmp_path):
    p = tmp_path / "sin_hoja.xlsx"
    libro = openpyxl.Workbook()
    libro.active.title = "Precios"
    libro.save(p)
    with pytest.raises(PrecioInvalido, match="no tiene la hoja `Listado Datos`"):
        leer(p)


def test_una_cabecera_distinta_se_rechaza(tmp_path):
    def cambiar(h):
        for fila in h.iter_rows():
            if fila[2].value == "Tipo de cambio ($/US$)":
                fila[2].value = "Tipo de cambio ($/EU$)"

    with pytest.raises(PrecioInvalido, match="la cabecera es"):
        leer(_copia(tmp_path, cambiar))


def test_algo_que_no_es_una_planilla_se_rechaza(tmp_path):
    p = tmp_path / "x.xls"
    p.write_text("<html>Error</html>", encoding="utf-8")
    with pytest.raises(PrecioInvalido, match="no es un XLSX"):
        leer(p)


def test_un_mes_con_mediciones_y_la_fecha_en_texto_se_rechaza_en_lugar_de_perderse(tmp_path):
    def romper(h):
        h.cell(row=_fila(h, datetime(2026, 10, 1)), column=2).value = "2026-10-01"

    with pytest.raises(PrecioInvalido, match="la fecha '2026-10-01' de un mes con mediciones no es una fecha"):
        leer(_copia(tmp_path, romper))


def test_la_url_vigente_sale_de_la_pagina_de_inale(monkeypatch):
    html = (
        '<a href="https://www.inale.org/wp-content/uploads/2027/01/'
        'Precios-por-litro-LE-Industria-revision-2018.xlsx">x</a>'
    )
    monkeypatch.setattr(inale_precio_industria.red, "pedir", lambda url: html.encode())
    assert url_vigente().endswith("/2027/01/Precios-por-litro-LE-Industria-revision-2018.xlsx")


def test_el_enlace_se_busca_en_la_pagina_de_la_industria(monkeypatch):
    """Hasta el 28/12/2026 se leía la página del precio en tambo, que enlazaba este archivo por error."""
    pedidas = []

    def pedir(url):
        pedidas.append(url)
        return f'<a href="{inale_precio_industria.URL_RESPALDO}">x</a>'.encode()

    monkeypatch.setattr(inale_precio_industria.red, "pedir", pedir)
    url_vigente()
    assert pedidas == [
        "https://www.inale.org/estadisticas/precios-recibidos-por-la-industria-por-leche-comercializada/"
    ]


def test_sin_pagina_se_usa_la_ultima_url_conocida(monkeypatch):
    def cae(url):
        raise OSError("sin red")

    monkeypatch.setattr(inale_precio_industria.red, "pedir", cae)
    assert url_vigente() == inale_precio_industria.URL_RESPALDO


@pytest.mark.parametrize(
    "html, cuantos",
    [
        ("<p>sin enlaces</p>", 0),
        (
            '<a href="https://x/2026/12/Precios-por-litro-LE-Industria-revision-2018.xlsx"></a>'
            '<a href="https://x/2027/01/Precios-por-litro-LE-Industria-revision-2018.xlsx"></a>',
            2,
        ),
    ],
)
def test_cero_o_dos_enlaces_se_rechazan(monkeypatch, html, cuantos):
    monkeypatch.setattr(inale_precio_industria.red, "pedir", lambda url: html.encode())
    with pytest.raises(PrecioInvalido, match=f"{cuantos} enlaces"):
        url_vigente()


def test_la_linea_de_comandos(capsys):
    assert main(["ver", str(PLANILLA), "2026-09", "2026-10"]) == 0
    salida = capsys.readouterr().out
    assert "# 130 meses, 2016-01 a 2026-10" in salida and "2026-10" in salida
    assert main(["ver", "no_existe.xlsx", "2026-01", "2026-02"]) == 1


@pytest.mark.red
def test_la_fuente_real_conserva_la_forma_medida(verificar_real):
    """Contra el archivo que publica INALE: 129 meses desde 2016-01, medido el 29/12/2026; crece cada mes."""
    r = verificar_real("inale_precio_industria")
    assert r["filas"] >= 129
    assert r["columnas"] == ["mes", "tipo_cambio", *inale_precio_industria.CAMPOS]
