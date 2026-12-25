"""`uydatos.inac_novillo_tipo_2`: la serie mensual del Novillo Tipo 2.0 con el `.xls` real (24/12/2026)."""

from __future__ import annotations

import warnings
from datetime import date
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")
pytest.importorskip("xlrd")

from uydatos import inac_novillo_tipo_2  # noqa: E402
from uydatos.inac_novillo_tipo_2 import COLUMNAS, NovilloTipo2Invalido, _fecha, leer, main, url_vigente  # noqa: E402

PLANILLA = Path(__file__).parent / "fixtures" / "inac_novillo_tipo_2_2022_2026.xls"
HOJA = "Novillo Tipo"


@pytest.fixture(scope="module")
def meses() -> list[dict]:
    return leer(PLANILLA)


def _por_mes(meses: list[dict]) -> dict[str, dict]:
    return {m["mes"]: m for m in meses}


def _copia(tmp_path: Path, cambio) -> Path:
    """La misma hoja pasada a XLSX (las fechas seriales siguen siendo números) con un cambio."""
    import xlrd

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        origen = xlrd.open_workbook(PLANILLA).sheet_by_name(HOJA)
        libro = openpyxl.Workbook()
        hoja = libro.active
        hoja.title = HOJA
        for r in range(origen.nrows):
            hoja.append([c.value for c in origen.row(r)])
    cambio(hoja)
    p = tmp_path / "novillo_tipo_2.xlsx"
    libro.save(p)
    return p


def _fila(hoja, mes: str) -> int:
    for fila in hoja.iter_rows():
        v = fila[0].value
        if isinstance(v, (int, float)) and not isinstance(v, bool) and f"{_fecha(float(v), 'test'):%Y-%m}" == mes:
            return fila[0].row
    raise AssertionError(mes)


def test_trae_58_meses_seguidos_de_enero_de_2022_a_octubre_de_2026(meses):
    assert (len(meses), meses[0]["mes"], meses[-1]["mes"]) == (58, "2022-01", "2026-10")


def test_enero_de_2022_y_octubre_de_2026_traen_los_tres_montos(meses):
    por = _por_mes(meses)
    assert (
        por["2022-01"]["valor_novillo_tipo"],
        por["2022-01"]["valor_hacienda"],
        por["2022-01"]["valor_agregado_industrial"],
    ) == (1657.0, 1256.0, 401.0)
    assert (
        por["2026-10"]["valor_novillo_tipo"],
        por["2026-10"]["valor_hacienda"],
        por["2026-10"]["valor_agregado_industrial"],
    ) == (2212.0, 1783.0, 429.0)


def test_las_fechas_seriales_de_excel_se_convierten_a_primeros_de_mes():
    assert _fecha(44562.0, "test") == date(2022, 1, 1)
    assert _fecha(46296.0, "test") == date(2026, 10, 1)
    with pytest.raises(NovilloTipo2Invalido, match="no es un día entero"):
        _fecha(44562.5, "test")


def test_el_total_no_cierra_al_centavo_con_las_dos_partes_en_3_de_58_meses(meses):
    """La fuente trae decimales en tres meses: no se recalcula ni se exige la identidad."""
    diferencias = [
        round(m["valor_novillo_tipo"] - (m["valor_hacienda"] + m["valor_agregado_industrial"]), 3)
        for m in meses
        if m["valor_novillo_tipo"] != m["valor_hacienda"] + m["valor_agregado_industrial"]
    ]
    assert sorted(diferencias) == [-0.885, -0.44, 0.195]


def test_una_celda_vacia_del_valor_es_none_y_nunca_cero(tmp_path):
    def vaciar(h):
        h.cell(row=_fila(h, "2022-02"), column=2).value = None

    m = _por_mes(leer(_copia(tmp_path, vaciar)))["2022-02"]
    assert m["valor_novillo_tipo"] is None and m["valor_hacienda"] == 1369.0


def test_un_mes_que_falta_se_rechaza(tmp_path):
    with pytest.raises(NovilloTipo2Invalido, match="falta 2023-06"):
        leer(_copia(tmp_path, lambda h: h.delete_rows(_fila(h, "2023-06"))))


def test_un_mes_repetido_se_rechaza(tmp_path):
    def repetir(h):
        h.cell(row=_fila(h, "2023-07"), column=1).value = h.cell(row=_fila(h, "2023-02"), column=1).value

    with pytest.raises(NovilloTipo2Invalido, match="2023-02 aparece dos veces"):
        leer(_copia(tmp_path, repetir))


def test_un_serial_que_no_es_entero_se_rechaza(tmp_path):
    def correr(h):
        h.cell(row=_fila(h, "2023-07"), column=1).value = 45108.5

    with pytest.raises(NovilloTipo2Invalido, match="no es un día entero"):
        leer(_copia(tmp_path, correr))


def test_un_serial_de_mes_que_no_es_primero_de_mes_se_rechaza(tmp_path):
    def correr(h):
        h.cell(row=_fila(h, "2023-07"), column=1).value = 45109.0  # 2023-07-02

    with pytest.raises(NovilloTipo2Invalido, match="no es un primero de mes"):
        leer(_copia(tmp_path, correr))


def test_una_columna_que_se_corre_se_rechaza_en_vez_de_cambiar_de_monto(tmp_path):
    def correr(h):
        h.cell(row=7, column=3).value = "Valor Agregado Industrial"
        h.cell(row=7, column=4).value = "Valor de Hacienda"

    with pytest.raises(NovilloTipo2Invalido, match="la planilla cambió de forma"):
        leer(_copia(tmp_path, correr))


def test_una_unidad_distinta_se_rechaza(tmp_path):
    def cambiar(h):
        h.cell(row=8, column=2).value = "USD/kg"

    with pytest.raises(NovilloTipo2Invalido, match="USD/kg"):
        leer(_copia(tmp_path, cambiar))


def test_el_titulo_de_la_hoja_se_verifica(tmp_path):
    def cambiar(h):
        h.cell(row=5, column=1).value = "SERIE VALOR NOVILLO"

    with pytest.raises(NovilloTipo2Invalido, match="fila 5 dice"):
        leer(_copia(tmp_path, cambiar))


@pytest.mark.parametrize("valor", [0, -1.5, 5000.0, "caro"])
def test_un_precio_imposible_o_en_texto_se_rechaza(tmp_path, valor):
    def cambiar(h):
        h.cell(row=_fila(h, "2023-03"), column=2).value = valor

    motivo = "no es un número" if isinstance(valor, str) else "no es un precio entre 0 y 5000"
    with pytest.raises(NovilloTipo2Invalido, match=motivo):
        leer(_copia(tmp_path, cambiar))


def test_una_hoja_vacia_al_final_se_saltea(tmp_path):
    def agregar(h):
        h.append([])

    assert len(leer(_copia(tmp_path, agregar))) == 58


def test_una_planilla_sin_la_hoja_se_rechaza(tmp_path):
    p = tmp_path / "x.xls"
    libro = openpyxl.Workbook()
    libro.active.title = "OTRA"
    libro.save(p)
    with pytest.raises(NovilloTipo2Invalido, match=f"no tiene la hoja `{HOJA}`"):
        leer(p)


def test_algo_que_no_es_una_planilla_se_rechaza(tmp_path):
    p = tmp_path / "x.xls"
    p.write_text("<html>Error</html>", encoding="utf-8")
    with pytest.raises(NovilloTipo2Invalido, match="no es un XLSX ni un XLS"):
        leer(p)


def test_la_url_vigente_elige_el_archivo_de_la_serie_2_0(monkeypatch):
    html = (
        '<a href="https://www.inac.uy/innovaportal/file/99999/1/evolucion-novillo-tipo.xls">x</a>'
        '<a href="https://www.inac.uy/innovaportal/file/5689/1/serie-mensual-novillo-tipo-de-2007-al-2021.xls">y</a>'
    )
    monkeypatch.setattr(inac_novillo_tipo_2.red, "pedir", lambda url: html.encode())
    assert url_vigente() == "https://www.inac.uy/innovaportal/file/99999/1/evolucion-novillo-tipo.xls"


def test_sin_pagina_se_usa_la_ultima_url_conocida(monkeypatch):
    def cae(url):
        raise OSError("sin red")

    monkeypatch.setattr(inac_novillo_tipo_2.red, "pedir", cae)
    assert url_vigente() == inac_novillo_tipo_2.URL_RESPALDO


def test_cero_enlaces_se_rechaza(monkeypatch):
    monkeypatch.setattr(inac_novillo_tipo_2.red, "pedir", lambda url: b"<p>nada</p>")
    with pytest.raises(NovilloTipo2Invalido, match="0 enlaces"):
        url_vigente()


def test_las_columnas_declaradas_son_tres():
    assert len(COLUMNAS) == 3 and len({c[0] for c in COLUMNAS.values()}) == 3


def test_la_linea_de_comandos(capsys):
    assert main(["ver", str(PLANILLA), "2023-01", "2023-02"]) == 0
    salida = capsys.readouterr().out
    assert "# 58 meses, 2022-01 a 2026-10" in salida
    assert "2023-01 novillo tipo 1408.0 hacienda 1035.0 industrial 373.0" in salida
    assert main(["ver", "no_existe.xls", "2023-01", "2023-02"]) == 1


@pytest.mark.red
def test_el_control_semanal_lee_la_fuente_real(verificar_real):
    """Medido el 2026-12-24: 58 filas y 4 columnas, la serie de 2022-01 a 2026-10."""
    r = verificar_real("inac_novillo_tipo_2")
    assert r["filas"] >= 58
    assert r["columnas"] == ["mes", "valor_novillo_tipo", "valor_hacienda", "valor_agregado_industrial"]
