"""`uydatos.inac_faena_semanal`: la faena semanal de INAC con el XLSX real (24/12/2026)."""

from __future__ import annotations

import datetime
import warnings
from collections import Counter
from datetime import date
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")

from uydatos import inac_faena_semanal  # noqa: E402
from uydatos.inac_faena_semanal import COLUMNAS, FaenaSemanalInvalida, _cabeza, leer, main, url_vigente  # noqa: E402

PLANILLA = Path(__file__).parent / "fixtures" / "inac_faena_semanal.xlsx"
BOVINOS = {"novillos", "vacas", "vaquillonas", "terneros", "toros", "total"}
OVINOS = {"borregos", "capones", "carneros", "corderos", "ovejas", "total"}


@pytest.fixture(scope="module")
def semanas() -> list[dict]:
    return leer(PLANILLA)


def _por_semana(semanas: list[dict]) -> dict[str, dict]:
    return {s["semana"]: s for s in semanas}


def _retocada(tmp_path: Path, cambio) -> Path:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        libro = openpyxl.load_workbook(PLANILLA)
    cambio(libro)
    p = tmp_path / "faena.xlsx"
    libro.save(p)
    return p


def _fila(hoja, semana: str) -> int:
    for fila in hoja.iter_rows(min_row=9):
        v = fila[1].value
        if isinstance(v, datetime.datetime) and v.date().isoformat() == semana:
            return fila[0].row
    raise AssertionError(semana)


def test_trae_1146_semanas_de_enero_de_2005_a_diciembre_de_2026(semanas):
    assert (len(semanas), semanas[0]["semana"], semanas[-1]["semana"]) == (1146, "2005-01-08", "2026-12-19")
    assert (semanas[0]["inicio"], semanas[-1]["inicio"]) == ("2005-01-02", "2026-12-13")


def test_la_semana_al_19_de_diciembre_de_2026_tiene_50313_bovinos_y_28221_ovinos(semanas):
    s = _por_semana(semanas)["2026-12-19"]
    assert s["inicio"] == "2026-12-13"
    assert s["bovinos"] == {
        "novillos": 23983,
        "vacas": 18814,
        "vaquillonas": 6635,
        "terneros": 73,
        "toros": 808,
        "total": 50313,
    }
    assert s["ovinos"] == {
        "borregos": 386,
        "capones": 1521,
        "carneros": 190,
        "corderos": 22847,
        "ovejas": 3277,
        "total": 28221,
    }


def test_la_primera_semana_trae_los_totales_medidos(semanas):
    s = semanas[0]
    assert (s["bovinos"]["total"], s["ovinos"]["total"]) == (48636, 14659)


def test_cada_hoja_trae_sus_cinco_categorias_y_el_total(semanas):
    assert set(semanas[0]["bovinos"]) == BOVINOS and set(semanas[0]["ovinos"]) == OVINOS


def test_la_planilla_trae_dos_hojas_sin_porcinos():
    from uydatos import hojas

    assert hojas.nombres(PLANILLA) == ["Bovinos", "Ovinos"]
    assert len(COLUMNAS) == 2
    assert all(len(c) == 6 for c in COLUMNAS.values())


def test_las_cinco_fechas_incoherentes_se_conservan_tal_cual(semanas):
    """Medido: 5 filas con fin - inicio distinto de 6 días; una termina antes de empezar."""
    raras = [
        (
            s["semana"],
            (date.fromisoformat(s["semana"]) - date.fromisoformat(s["inicio"])).days,
        )
        for s in semanas
        if (date.fromisoformat(s["semana"]) - date.fromisoformat(s["inicio"])).days != 6
    ]
    assert raras == [
        ("2015-01-02", -359),
        ("2021-03-13", 34),
        ("2021-03-20", 34),
        ("2021-03-28", 7),
        ("2021-04-03", 5),
    ]
    por = _por_semana(semanas)
    assert por["2015-01-02"]["inicio"] == "2015-12-27"
    semanas_orden = [s["semana"] for s in semanas]
    assert semanas_orden.index("2015-01-02") < semanas_orden.index("2016-01-09")


def test_las_fechas_de_inicio_se_repiten_dos_veces_pero_las_de_cierre_no(semanas):
    assert {k: v for k, v in Counter(s["inicio"] for s in semanas).items() if v > 1} == {
        "2021-02-07": 2,
        "2021-02-14": 2,
    }
    assert len({s["semana"] for s in semanas}) == 1146


def test_las_cuatro_medias_cabezas_se_devuelven_sin_redondear(semanas):
    por = _por_semana(semanas)
    assert (por["2026-01-24"]["bovinos"]["vacas"], por["2026-01-24"]["bovinos"]["total"]) == (18137.5, 46081.5)
    assert (por["2026-01-31"]["bovinos"]["vacas"], por["2026-01-31"]["bovinos"]["total"]) == (18146.5, 49447.5)


def test_el_total_se_devuelve_tal_cual_aunque_no_sume_las_categorias(semanas):
    """Medido: en Bovinos 4 totales no suman sus categorías (tres ±1 y uno 70)."""
    diferencias = [
        (s["semana"], s["bovinos"]["total"] - sum(s["bovinos"][c] for c in BOVINOS - {"total"}))
        for s in semanas
        if s["bovinos"]["total"] != sum(s["bovinos"][c] for c in BOVINOS - {"total"})
    ]
    assert diferencias == [
        ("2023-03-04", -1),
        ("2023-03-11", -1),
        ("2023-03-25", 70),
        ("2023-11-18", -1),
    ]
    assert _por_semana(semanas)["2023-03-25"]["bovinos"]["total"] == 44595


def test_los_vacios_de_ovinos_son_none_y_nunca_cero(semanas):
    vacios = [(s["semana"], c) for s in semanas for c, v in s["ovinos"].items() if v is None]
    assert len(vacios) == 32
    assert Counter(c for _, c in vacios) == {"carneros": 26, "borregos": 5, "corderos": 1}
    assert not any(v is None for s in semanas for v in s["bovinos"].values())
    por = _por_semana(semanas)
    assert por["2020-04-11"]["ovinos"] == {
        "borregos": None,
        "capones": 30,
        "carneros": None,
        "corderos": 68,
        "ovejas": 21,
        "total": 119,
    }
    assert por["2020-05-02"]["ovinos"] == {
        "borregos": None,
        "capones": 480,
        "carneros": None,
        "corderos": None,
        "ovejas": 40,
        "total": 520,
    }


def test_los_tres_ceros_de_carneros_siguen_siendo_cero(semanas):
    ceros = [s["semana"] for s in semanas if s["ovinos"]["carneros"] == 0]
    assert ceros == ["2009-01-03", "2019-07-06", "2019-07-27"]


def test_una_hoja_de_mas_se_rechaza(tmp_path):
    def agregar(libro):
        libro.create_sheet("Porcinos")

    with pytest.raises(FaenaSemanalInvalida, match="las hojas son"):
        leer(_retocada(tmp_path, agregar))


def test_una_hoja_que_falta_se_rechaza(tmp_path):
    def sacar(libro):
        libro.remove(libro["Ovinos"])

    with pytest.raises(FaenaSemanalInvalida, match="las hojas son"):
        leer(_retocada(tmp_path, sacar))


def test_una_categoria_renombrada_se_rechaza(tmp_path):
    def romper(libro):
        libro["Bovinos"].cell(row=8, column=4).value = "Vaca"

    with pytest.raises(FaenaSemanalInvalida, match="la planilla cambió de forma"):
        leer(_retocada(tmp_path, romper))


def test_un_titulo_distinto_se_rechaza(tmp_path):
    def romper(libro):
        libro["Ovinos"].cell(row=3, column=1).value = "FAENA SEMANAL DE OVINO"

    with pytest.raises(FaenaSemanalInvalida, match="no dice"):
        leer(_retocada(tmp_path, romper))


def test_un_dato_en_la_columna_nueve_se_rechaza(tmp_path):
    def romper(libro):
        libro["Bovinos"].cell(row=9, column=9).value = 1

    with pytest.raises(FaenaSemanalInvalida, match="columna 9"):
        leer(_retocada(tmp_path, romper))


def test_una_celda_en_texto_se_rechaza(tmp_path):
    def romper(libro):
        hoja = libro["Bovinos"]
        hoja.cell(row=_fila(hoja, "2026-12-19"), column=3).value = "50.313"

    with pytest.raises(FaenaSemanalInvalida, match="no es un número"):
        leer(_retocada(tmp_path, romper))


@pytest.mark.parametrize("valor", [-1, 1_000_000, 1_000_001])
def test_un_valor_fuera_de_rango_se_rechaza(tmp_path, valor):
    def romper(libro):
        hoja = libro["Ovinos"]
        hoja.cell(row=_fila(hoja, "2026-12-19"), column=5).value = valor

    with pytest.raises(FaenaSemanalInvalida, match="no es una cantidad entre 0 y 1000000"):
        leer(_retocada(tmp_path, romper))


@pytest.mark.parametrize("valor", [True, "480", float("inf"), float("nan")])
def test_un_valor_que_no_es_un_numero_se_rechaza(valor):
    with pytest.raises(FaenaSemanalInvalida, match="no es un número"):
        _cabeza(valor, "test", "carneros")


def test_una_fecha_en_texto_se_rechaza(tmp_path):
    def romper(libro):
        hoja = libro["Bovinos"]
        hoja.cell(row=_fila(hoja, "2026-12-19"), column=1).value = "2026-12-13"

    with pytest.raises(FaenaSemanalInvalida, match="no es una fecha"):
        leer(_retocada(tmp_path, romper))


def test_una_fecha_con_hora_se_rechaza(tmp_path):
    def romper(libro):
        hoja = libro["Bovinos"]
        hoja.cell(row=_fila(hoja, "2026-12-19"), column=2).value = datetime.datetime(2026, 12, 19, 13, 0)

    with pytest.raises(FaenaSemanalInvalida, match="tiene hora"):
        leer(_retocada(tmp_path, romper))


def test_una_semana_repetida_se_rechaza(tmp_path):
    def romper(libro):
        hoja = libro["Bovinos"]
        hoja.cell(row=_fila(hoja, "2026-12-12"), column=2).value = datetime.datetime(2026, 12, 19)

    with pytest.raises(FaenaSemanalInvalida, match="aparece dos veces"):
        leer(_retocada(tmp_path, romper))


def test_las_hojas_desalineadas_se_rechazan(tmp_path):
    def romper(libro):
        hoja = libro["Ovinos"]
        hoja.cell(row=_fila(hoja, "2026-12-19"), column=2).value = datetime.datetime(2026, 12, 20)

    with pytest.raises(FaenaSemanalInvalida, match="no coinciden"):
        leer(_retocada(tmp_path, romper))


def test_algo_que_no_es_una_planilla_se_rechaza(tmp_path):
    p = tmp_path / "x.xlsx"
    p.write_text("<html>Error</html>", encoding="utf-8")
    with pytest.raises(FaenaSemanalInvalida, match="no es un XLSX ni un XLS"):
        leer(p)


def test_una_planilla_corta_se_rechaza(monkeypatch):
    from uydatos import hojas

    recortes = {n: hojas.leer(PLANILLA, n)[:28] for n in ("Bovinos", "Ovinos")}
    monkeypatch.setattr(inac_faena_semanal.hojas, "leer", lambda ruta, hoja=None: recortes[hoja])
    with pytest.raises(FaenaSemanalInvalida, match="trae 20 semanas"):
        leer(PLANILLA)


def test_la_url_vigente_sale_de_la_pagina_de_faena(monkeypatch):
    html = '<a href="/innovaportal/file/99999/1/evolucion-semanal-de-faena.xlsx">x</a>'
    monkeypatch.setattr(inac_faena_semanal.red, "pedir", lambda url: html.encode())
    assert url_vigente() == "https://www.inac.uy/innovaportal/file/99999/1/evolucion-semanal-de-faena.xlsx"


def test_sin_pagina_se_usa_la_ultima_url_conocida(monkeypatch):
    def cae(url):
        raise OSError("sin red")

    monkeypatch.setattr(inac_faena_semanal.red, "pedir", cae)
    assert url_vigente() == inac_faena_semanal.URL_RESPALDO


@pytest.mark.parametrize("html", [b"<p>nada</p>", None])
def test_un_numero_de_enlaces_distinto_de_uno_se_rechaza(monkeypatch, html):
    if html is None:
        html = b'<a href="/a/evolucion-semanal-de-faena.xlsx">x</a><a href="/b/evolucion-semanal-de-faena.xlsx">y</a>'
    monkeypatch.setattr(inac_faena_semanal.red, "pedir", lambda url: html)
    with pytest.raises(FaenaSemanalInvalida, match="enlaces"):
        url_vigente()


def test_la_linea_de_comandos(capsys):
    assert main(["ver", str(PLANILLA), "2026-12-06", "2026-12-19"]) == 0
    salida = capsys.readouterr().out
    assert "# 1146 semanas, 2005-01-08 a 2026-12-19" in salida
    assert "2026-12-19 bovinos 50313 ovinos 28221" in salida
    assert main(["ver", "no_existe.xlsx", "2026-01-01", "2026-12-19"]) == 1


def test_verificar_fuente_devuelve_la_forma(monkeypatch, tmp_path):
    monkeypatch.setattr(inac_faena_semanal, "descargar", lambda destino: PLANILLA)
    assert inac_faena_semanal.verificar_fuente(tmp_path) == {
        "ruta": PLANILLA,
        "filas": 1146,
        "columnas": ["semana", "inicio", "bovinos", "ovinos"],
    }


def test_el_sello_cita_la_fuente_y_la_copia():
    s = inac_faena_semanal.sello(PLANILLA, filas=1146)
    assert "INAC" in s["fuente"] and "faena semanal" in s["fuente"]
    assert s["sha256"] == "d936d2a37646b0accb7416117c18660f37f0143b6c4ec369d7a69f4c6b0d2fdd"
    assert (s["bytes"], s["filas"]) == (300663, 1146)


def test_el_registro_del_lector():
    r = inac_faena_semanal.REGISTRO
    assert (r["lector"], r["tipo"], r["medido"]) == ("inac_faena_semanal", "url", "2026-12-24")


@pytest.mark.red
def test_la_fuente_real_conserva_la_forma_y_una_semana_ya_asentada(tmp_path):
    """Medido el 2026-12-24: 1146 semanas (300.663 bytes); el archivo se reescribe cada semana,
    así que se fija la forma y la fecha mínima, nunca el sha256. INAC corrige las últimas semanas (el
    29/12/2026 había cambiado los ovinos de las tres anteriores): la cifra fija es de un año antes."""
    ruta = inac_faena_semanal.descargar(tmp_path / "faena.xlsx")
    semanas = leer(ruta)
    assert len(semanas) >= 1146
    assert list(semanas[0]) == ["semana", "inicio", "bovinos", "ovinos"]
    por = {s["semana"]: s for s in semanas}
    assert max(por) >= "2026-12-19"
    assert por["2025-12-20"] == {
        "semana": "2025-12-20",
        "inicio": "2025-12-14",
        "bovinos": {
            "novillos": 18664,
            "vacas": 18628,
            "vaquillonas": 7225,
            "terneros": 184,
            "toros": 799,
            "total": 45500,
        },
        "ovinos": {
            "borregos": 839,
            "capones": 1654,
            "carneros": 243,
            "corderos": 30186,
            "ovejas": 8054,
            "total": 40976,
        },
    }
