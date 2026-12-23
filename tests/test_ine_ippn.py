"""`uydatos.ine_ippn`: el IPPN del INE con el XLSX real (18/12/2026) y copias retocadas."""

from __future__ import annotations

import datetime
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")

from uydatos.ine_ippn import IppnInvalido, cociente, descargar, leer, main, serie  # noqa: E402

PLANILLA = Path(__file__).parent / "fixtures" / "ine_ippn_b2024.xlsx"
#: Las cuatro fechas que la hoja trae como texto, no como `datetime`.
_TEXTO = {"Oct-24": "2024-10", "Nov-24": "2024-11", "Dic-24": "2024-12", "set-26": "2026-09"}


@pytest.fixture(scope="module")
def datos() -> dict:
    return leer(PLANILLA)


def _retocada(tmp_path: Path, cambio) -> Path:
    libro = openpyxl.load_workbook(PLANILLA)
    cambio(libro[libro.sheetnames[0]])
    p = tmp_path / "ippn.xlsx"
    libro.save(p)
    return p


def _fila(h, periodo: str) -> int:
    for fila in h.iter_rows():
        v = fila[0].value
        if isinstance(v, datetime.datetime) and f"{v:%Y-%m}" == periodo:
            return fila[0].row
        if isinstance(v, str) and _TEXTO.get(v) == periodo:
            return fila[0].row
    raise AssertionError(periodo)


def _indice(datos: dict, periodo: str, codigo: str):
    return {(f["periodo"], f["codigo"]): f["indice"] for f in datos["filas"]}[(periodo, codigo)]


def test_trae_26_meses_y_las_61_series_con_su_base(datos):
    assert datos["base"] == "Octubre 2024 = 100"
    periodos = {f["periodo"] for f in datos["filas"]}
    assert len(periodos) == 26 and min(periodos) == "2024-10" and max(periodos) == "2026-11"
    assert len({f["codigo"] for f in datos["filas"]}) == 61
    assert len(datos["filas"]) == 26 * 61


def test_el_mes_base_es_cien_en_todas_las_series_publicadas(datos):
    base = {f["indice"] for f in datos["filas"] if f["periodo"] == "2024-10" and f["indice"] is not None}
    assert base == {100.0}


def test_la_fecha_de_texto_set_26_se_normaliza_a_2026_09(datos):
    assert _indice(datos, "2026-09", "Índice General") == pytest.approx(109.9324, abs=1e-9)


def test_una_celda_con_secreto_estadistico_es_nula_y_no_cero(datos):
    assert _indice(datos, "2024-10", "26") is None
    assert _indice(datos, "2026-11", "26x") is None
    assert sum(1 for f in datos["filas"] if f["indice"] is None) == 52


def test_los_codigos_del_encabezado_llegan_sin_el_relleno_de_espacios(datos):
    codigos = {f["codigo"] for f in datos["filas"]}
    assert {"Índice General", "A", "B", "C", "01", "26", "011", "26x"} <= codigos
    assert all(c == c.strip() and "  " not in c for c in codigos)


def test_el_cociente_de_doce_meses_es_el_de_la_planilla(datos):
    general = serie(datos["filas"], "Índice General")
    assert cociente(general, "2026-10", "2025-10") == pytest.approx(1.0728764205, abs=1e-9)
    assert cociente(serie(datos["filas"], "01"), "2026-10", "2025-10") == pytest.approx(1.0827803519, abs=1e-9)


def test_una_serie_que_es_toda_secreto_estadistico_no_tiene_meses(datos):
    with pytest.raises(IppnInvalido, match="no tiene el código '26'"):
        serie(datos["filas"], "26")


def test_un_mes_fuera_de_la_serie_se_rechaza_en_vez_de_estimarse(datos):
    with pytest.raises(IppnInvalido, match="no tiene 2026-12"):
        cociente(serie(datos["filas"], "01"), "2026-12", "2025-12")


def test_un_hueco_en_la_serie_se_rechaza(tmp_path):
    p = _retocada(tmp_path, lambda h: h.delete_rows(_fila(h, "2025-06")))
    with pytest.raises(IppnInvalido, match="falta 2025-06"):
        leer(p)


def test_un_mes_repetido_se_rechaza(tmp_path):
    def repetir(h):
        h.cell(row=_fila(h, "2025-02"), column=1).value = datetime.datetime(2025, 1, 1)

    with pytest.raises(IppnInvalido, match="2025-01 aparece dos veces"):
        leer(_retocada(tmp_path, repetir))


def test_otra_base_se_rechaza(tmp_path):
    def rebasar(h):
        h.cell(row=3, column=1).value = "Base Diciembre 2010 = 100"

    with pytest.raises(IppnInvalido, match="Diciembre 2010"):
        leer(_retocada(tmp_path, rebasar))


def test_un_valor_que_no_es_un_numero_se_rechaza(tmp_path):
    def romper(h):
        h.cell(row=_fila(h, "2025-03"), column=2).value = "oops"

    with pytest.raises(IppnInvalido, match="2025-03.*no es un número positivo"):
        leer(_retocada(tmp_path, romper))


def test_una_fecha_de_texto_que_no_es_un_mes_se_rechaza(tmp_path):
    def romper(h):
        h.cell(row=_fila(h, "2025-03"), column=1).value = "2025-03"

    with pytest.raises(IppnInvalido, match="no es un mes en español"):
        leer(_retocada(tmp_path, romper))


def test_un_codigo_repetido_en_el_encabezado_se_rechaza(tmp_path):
    def repetir(h):
        h.cell(row=6, column=3).value = "01"

    with pytest.raises(IppnInvalido, match="repite un código"):
        leer(_retocada(tmp_path, repetir))


def test_algo_que_no_es_una_planilla_se_rechaza_con_motivo(tmp_path):
    p = tmp_path / "ippn.xlsx"
    p.write_text("<html>Error 503</html>", encoding="utf-8")
    with pytest.raises(IppnInvalido, match="no es un XLSX"):
        leer(p)


def test_la_linea_de_comandos_muestra_el_cociente(capsys):
    assert main(["ver", str(PLANILLA), "01", "2025-10", "2026-10"]) == 0
    assert "cociente 1.0828" in capsys.readouterr().out


def test_la_linea_de_comandos_rechaza_un_mes_inexistente(capsys):
    assert main(["ver", str(PLANILLA), "01", "2025-10", "2030-01"]) == 1
    assert "rechazado" in capsys.readouterr().err


@pytest.mark.red
def test_la_fuente_real_conserva_la_forma_medida(tmp_path):
    """Contra el archivo que publica el INE: la base, las 61 series y el mes base en 100.

    El último mes cambia todos los meses; la base y su primer mes no.
    """
    d = leer(descargar(tmp_path / "ippn.xlsx"))
    assert d["base"] == "Octubre 2024 = 100"
    assert len({f["codigo"] for f in d["filas"]}) == 61
    assert serie(d["filas"], "Índice General")["2024-10"] == pytest.approx(100.0)
