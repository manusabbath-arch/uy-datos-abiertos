"""`uydatos.ine_ipc`: el IPC del INE con los 59 meses de enero de 2022 a noviembre de 2026 de la planilla real."""

from __future__ import annotations

import datetime
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")

from uydatos.ine_ipc import IpcInvalido, cociente, leer, main  # noqa: E402

PLANILLA = Path(__file__).parent / "fixtures" / "ine_ipc_2022-2026.xlsx"


@pytest.fixture(scope="module")
def datos() -> dict:
    return leer(PLANILLA)


def _retocada(tmp_path: Path, cambio) -> Path:
    libro = openpyxl.load_workbook(PLANILLA)
    cambio(libro[libro.sheetnames[0]])
    p = tmp_path / "ipc.xlsx"
    libro.save(p)
    return p


def _fila_de(hoja, mes: str) -> int:
    for fila in hoja.iter_rows():
        if isinstance(fila[0].value, datetime.datetime) and f"{fila[0].value:%Y-%m}" == mes:
            return fila[0].row
    raise AssertionError(mes)


def test_trae_los_59_meses_seguidos_con_su_base(datos):
    assert datos["base"] == "Octubre 2022 = 100"
    assert len(datos["indice"]) == 59 and min(datos["indice"]) == "2022-01" and max(datos["indice"]) == "2026-11"


def test_el_indice_de_octubre_de_2022_es_cien(datos):
    assert datos["indice"]["2022-10"] == pytest.approx(100.0, abs=1e-6)


def test_el_cociente_de_octubre_de_2026_contra_octubre_de_2025_es_el_de_la_planilla(datos):
    assert cociente(datos["indice"], "2026-10", "2025-10") == pytest.approx(1.0487351103, abs=1e-9)
    assert datos["variacion_mensual"]["2026-11"] == pytest.approx(
        (datos["indice"]["2026-11"] / datos["indice"]["2026-10"] - 1) * 100, abs=0.01
    )


def test_un_mes_fuera_de_la_serie_se_rechaza_en_vez_de_estimarse(datos):
    with pytest.raises(IpcInvalido, match="no tiene 2026-12"):
        cociente(datos["indice"], "2026-12", "2025-12")


def test_un_hueco_en_la_serie_se_rechaza(tmp_path):
    p = _retocada(tmp_path, lambda h: h.delete_rows(_fila_de(h, "2024-06")))
    with pytest.raises(IpcInvalido, match="falta 2024-06"):
        leer(p)


def test_un_mes_repetido_se_rechaza(tmp_path):
    def repetir(h):
        h.cell(row=_fila_de(h, "2024-06"), column=1).value = datetime.datetime(2024, 5, 1)

    with pytest.raises(IpcInvalido, match="2024-05 aparece dos veces"):
        leer(_retocada(tmp_path, repetir))


def test_otra_base_se_rechaza(tmp_path):
    def rebasar(h):
        for fila in h.iter_rows(max_row=10):
            if fila[0].value and str(fila[0].value).startswith("Base"):
                fila[0].value = "Base Diciembre 2010 = 100"

    with pytest.raises(IpcInvalido, match="Diciembre 2010"):
        leer(_retocada(tmp_path, rebasar))


def test_una_variacion_que_no_es_la_del_indice_se_rechaza(tmp_path):
    def correr(h):
        h.cell(row=_fila_de(h, "2025-03"), column=3).value = 9.99

    with pytest.raises(IpcInvalido, match="2025-03.*no coincide"):
        leer(_retocada(tmp_path, correr))


def test_un_indice_no_positivo_se_rechaza(tmp_path):
    def cero(h):
        h.cell(row=_fila_de(h, "2025-03"), column=2).value = 0

    with pytest.raises(IpcInvalido, match="no es un número positivo"):
        leer(_retocada(tmp_path, cero))


def test_algo_que_no_es_una_planilla_se_rechaza_con_motivo(tmp_path):
    p = tmp_path / "ipc.xlsx"
    p.write_text("<html>Error 503</html>", encoding="utf-8")
    with pytest.raises(IpcInvalido, match="no es un XLSX"):
        leer(p)


def test_la_linea_de_comandos_muestra_el_cociente(capsys):
    assert main(["ver", str(PLANILLA), "2025-10", "2026-10"]) == 0
    assert "cociente 1.0487" in capsys.readouterr().out


def test_la_linea_de_comandos_rechaza_un_mes_inexistente(capsys):
    assert main(["ver", str(PLANILLA), "2025-10", "2030-01"]) == 1
    assert "rechazado" in capsys.readouterr().err


def _filas(monkeypatch, cambio):
    from uydatos import hojas, ine_ipc

    filas = hojas.leer(PLANILLA)
    cambio(filas)
    monkeypatch.setattr(ine_ipc.hojas, "leer", lambda ruta, hoja=None: filas)


def _ultima(filas) -> list:
    return [f for f in filas if f and isinstance(f[0], datetime.datetime)][-1]


@pytest.mark.parametrize("valor", [float("inf"), float("nan")])
def test_un_indice_infinito_o_nan_se_rechaza(monkeypatch, valor):
    _filas(monkeypatch, lambda filas: _ultima(filas).__setitem__(1, valor))
    with pytest.raises(IpcInvalido, match="no es un número positivo"):
        leer(PLANILLA)


@pytest.mark.parametrize("valor", ["oops", True, float("inf")])
def test_una_variacion_con_algo_que_no_es_un_numero_se_rechaza_en_lugar_de_saltearse(monkeypatch, valor):
    _filas(monkeypatch, lambda filas: _ultima(filas).__setitem__(2, valor))
    with pytest.raises(IpcInvalido, match="la variación .* no es un número"):
        leer(PLANILLA)
