"""`uydatos.inale_poder_compra`: el archivo de INALE con el `.xlsx` real (24/12/2026) y copias retocadas."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")

from uydatos import inale_poder_compra  # noqa: E402
from uydatos.inale_poder_compra import PoderCompraInvalido, leer, main, url_vigente  # noqa: E402

PLANILLA = Path(__file__).parent / "fixtures" / "inale_poder_compra.xlsx"
CAMPOS = ("poder_compra_pesos_2014", "poder_compra_pesos_2024", "poder_compra_usd_2014", "poder_compra_usd_2024")


@pytest.fixture(scope="module")
def meses() -> list[dict]:
    return leer(PLANILLA)


def _copia(tmp_path: Path, cambio) -> Path:
    """La planilla real con un cambio en `Poder de Compra`."""
    libro = openpyxl.load_workbook(PLANILLA, data_only=True)
    cambio(libro["Poder de Compra"])
    p = tmp_path / "poder_compra.xlsx"
    libro.save(p)
    return p


def _fila(h, fecha: datetime) -> int:
    for fila in h.iter_rows():
        if fila[1].value == fecha:
            return fila[1].row
    raise AssertionError(fecha)


def test_trae_153_meses_seguidos_de_2014_a_2026(meses):
    assert (len(meses), meses[0]["mes"], meses[-1]["mes"]) == (153, "2014-03", "2026-11")


def test_marzo_de_2014_es_la_base_100_en_pesos_y_en_dolares(meses):
    assert meses[0] == {
        "mes": "2014-03",
        "poder_compra_pesos_2014": pytest.approx(100.00000000000001),
        "poder_compra_pesos_2024": pytest.approx(120.56029164796117),
        "poder_compra_usd_2014": pytest.approx(100.00000000000003),
        "poder_compra_usd_2024": pytest.approx(120.56029164796125),
    }


def test_marzo_de_2024_es_la_base_100_de_las_columnas_base_2024(meses):
    marzo = next(m for m in meses if m["mes"] == "2024-03")
    assert marzo == {
        "mes": "2024-03",
        "poder_compra_pesos_2014": pytest.approx(82.9460501738021),
        "poder_compra_pesos_2024": pytest.approx(100.0),
        "poder_compra_usd_2014": pytest.approx(82.94605017380206),
        "poder_compra_usd_2024": pytest.approx(100.0),
    }


def test_noviembre_de_2026_cierra_la_serie(meses):
    assert meses[-1] == {
        "mes": "2026-11",
        "poder_compra_pesos_2014": pytest.approx(73.31583839759301),
        "poder_compra_pesos_2024": pytest.approx(88.38978859628602),
        "poder_compra_usd_2014": pytest.approx(73.31583839759301),
        "poder_compra_usd_2024": pytest.approx(88.38978859628602),
    }


def test_los_bloques_de_pesos_y_dolares_no_son_el_mismo(meses):
    """Los dos bloques son casi iguales, pero difieren en 10 meses: no se confunden."""
    difieren = [
        m
        for m in meses
        if abs(m["poder_compra_pesos_2014"] - m["poder_compra_usd_2014"]) > 1e-9
        or abs(m["poder_compra_pesos_2024"] - m["poder_compra_usd_2024"]) > 1e-9
    ]
    assert len(difieren) == 10
    octubre = next(m for m in meses if m["mes"] == "2015-10")
    assert octubre["poder_compra_pesos_2014"] == pytest.approx(63.35529578558617)
    assert octubre["poder_compra_usd_2014"] == pytest.approx(63.35745520805407)
    junio = next(m for m in meses if m["mes"] == "2022-06")
    assert junio["poder_compra_pesos_2024"] - junio["poder_compra_usd_2024"] == pytest.approx(0.012424244659840156)


def test_todas_las_columnas_son_positivas(meses):
    assert all(0 < m[c] < 200 for m in meses for c in CAMPOS)


def test_un_hueco_se_rechaza(tmp_path):
    p = _copia(tmp_path, lambda h: h.delete_rows(_fila(h, datetime(2015, 10, 1))))
    with pytest.raises(PoderCompraInvalido, match="falta 2015-10"):
        leer(p)


def test_un_mes_repetido_se_rechaza(tmp_path):
    def repetir(h):
        h.cell(row=_fila(h, datetime(2015, 11, 1)), column=2).value = datetime(2015, 10, 1)

    with pytest.raises(PoderCompraInvalido, match="2015-10 aparece dos veces"):
        leer(_copia(tmp_path, repetir))


def test_una_fecha_que_no_es_primero_de_mes_se_rechaza(tmp_path):
    def mover(h):
        r = _fila(h, datetime(2015, 10, 1))
        h.cell(row=r, column=2).value = datetime(2015, 10, 2)

    with pytest.raises(PoderCompraInvalido, match="no es un primero de mes"):
        leer(_copia(tmp_path, mover))


def test_un_mes_distinto_en_el_bloque_en_dolares_se_rechaza(tmp_path):
    def desalinear(h):
        r = _fila(h, datetime(2015, 10, 1))
        h.cell(row=r, column=7).value = datetime(2015, 11, 1)

    with pytest.raises(PoderCompraInvalido, match="los bloques no tienen el mismo mes"):
        leer(_copia(tmp_path, desalinear))


def test_un_valor_no_positivo_se_rechaza(tmp_path):
    def cero(h):
        h.cell(row=_fila(h, datetime(2015, 10, 1)), column=4).value = 0

    with pytest.raises(PoderCompraInvalido, match="poder_compra_pesos_2024 0"):
        leer(_copia(tmp_path, cero))


def test_un_valor_vacio_se_rechaza(tmp_path):
    def vaciar(h):
        h.cell(row=_fila(h, datetime(2015, 10, 1)), column=9).value = None

    with pytest.raises(PoderCompraInvalido, match="poder_compra_usd_2024 None"):
        leer(_copia(tmp_path, vaciar))


def test_una_planilla_sin_la_hoja_de_datos_se_rechaza(tmp_path):
    p = tmp_path / "sin_hoja.xlsx"
    libro = openpyxl.Workbook()
    libro.active.title = "Otro"
    libro.save(p)
    with pytest.raises(PoderCompraInvalido, match="no tiene la hoja `Poder de Compra`"):
        leer(p)


def test_una_cabecera_distinta_se_rechaza(tmp_path):
    def cambiar(h):
        h.cell(row=11, column=3).value = "Poder Compra marzo 2015"

    with pytest.raises(PoderCompraInvalido, match="la cabecera es"):
        leer(_copia(tmp_path, cambiar))


def test_una_cabecera_corrida_de_fila_se_rechaza(tmp_path):
    def correr(h):
        h.insert_rows(11)

    with pytest.raises(PoderCompraInvalido, match="fila 11"):
        leer(_copia(tmp_path, correr))


def test_algo_que_no_es_una_planilla_se_rechaza(tmp_path):
    p = tmp_path / "x.xlsx"
    p.write_text("<html>Error</html>", encoding="utf-8")
    with pytest.raises(PoderCompraInvalido, match="no es un XLSX"):
        leer(p)


def test_un_mes_con_mediciones_y_la_fecha_en_texto_se_rechaza_en_lugar_de_perderse(tmp_path):
    def romper(h):
        h.cell(row=_fila(h, datetime(2026, 11, 1)), column=2).value = "2026-11-01"

    with pytest.raises(PoderCompraInvalido, match="la fecha '2026-11-01' de un mes con mediciones no es una fecha"):
        leer(_copia(tmp_path, romper))


def test_las_hojas_basura_del_modelo_no_se_leen(tmp_path):
    """El libro trae `ModelRiskDSN` y `ModelRiskSYS1`: leer solo `Poder de Compra` basta."""
    assert {"ModelRiskDSN", "ModelRiskSYS1"} <= set(inale_poder_compra.hojas.nombres(PLANILLA))
    assert leer(PLANILLA) == leer(PLANILLA)  # no depende de las hojas basura


def test_la_url_vigente_sale_de_la_pagina_de_inale(monkeypatch):
    html = (
        '<a href="https://www.inale.org/wp-content/uploads/2027/01/'
        'Poder-de-Compra-de-la-Leche_Base_marzo-2024-1.xlsx">x</a>'
    )
    monkeypatch.setattr(inale_poder_compra.red, "pedir", lambda url: html.encode())
    assert url_vigente().endswith("/2027/01/Poder-de-Compra-de-la-Leche_Base_marzo-2024-1.xlsx")


def test_sin_pagina_se_usa_la_ultima_url_conocida(monkeypatch):
    def cae(url):
        raise OSError("sin red")

    monkeypatch.setattr(inale_poder_compra.red, "pedir", cae)
    assert url_vigente() == inale_poder_compra.URL_RESPALDO


@pytest.mark.parametrize(
    "html, cuantos",
    [
        ("<p>sin enlaces</p>", 0),
        (
            '<a href="https://x/2026/10/Poder-de-Compra-de-la-Leche_Base_marzo-2024-1.xlsx"></a>'
            '<a href="https://x/2026/11/Poder-de-Compra-de-la-Leche_Base_marzo-2024-1.xlsx"></a>',
            2,
        ),
    ],
)
def test_cero_o_dos_enlaces_se_rechazan(monkeypatch, html, cuantos):
    monkeypatch.setattr(inale_poder_compra.red, "pedir", lambda url: html.encode())
    with pytest.raises(PoderCompraInvalido, match=f"{cuantos} enlaces"):
        url_vigente()


def test_la_linea_de_comandos(capsys):
    assert main(["ver", str(PLANILLA), "2026-09", "2026-11"]) == 0
    salida = capsys.readouterr().out
    assert "# 153 meses, 2014-03 a 2026-11" in salida and "2026-11" in salida
    assert main(["ver", "no_existe.xlsx", "2026-01", "2026-02"]) == 1


@pytest.mark.red
def test_la_fuente_real_conserva_la_forma_medida(verificar_real):
    """Contra el archivo que publica INALE: 153 meses desde 2014-03 aunque el último cambie cada mes."""
    r = verificar_real("inale_poder_compra")
    assert r["filas"] >= 153
    assert r["columnas"] == ["mes", *CAMPOS]
