"""`uydatos.inac_imex_semanal`: la evolución semanal de exportaciones de INAC con el XLSX real (24/12/2026)."""

from __future__ import annotations

import datetime
import json
import shutil
import warnings
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")

from uydatos import inac_imex_semanal  # noqa: E402
from uydatos.inac_imex_semanal import (  # noqa: E402
    COLUMNAS,
    GRUPOS,
    UNIDADES,
    InacImexInvalido,
    leer,
    main,
    sello,
    url_vigente,
    verificar_fuente,
)

PLANILLA = Path(__file__).parent / "fixtures" / "inac_imex_semanal.xlsx"
SHA256 = "5a546d658041d68ad10f76756fc89d830197ca639964e647cbf23480848ed6e9"
BYTES = 281_329
FILAS = 1_303
HOJA = "INAC"


@pytest.fixture(scope="module")
def semanas() -> list[dict]:
    return leer(PLANILLA)


def _por_semana(semanas: list[dict]) -> dict[str, dict]:
    return {s["semana"]: s for s in semanas}


def _retocada(tmp_path: Path, cambio) -> Path:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        libro = openpyxl.load_workbook(PLANILLA)
    cambio(libro[HOJA])
    p = tmp_path / "imex.xlsx"
    libro.save(p)
    return p


def _fila(hoja, semana: str) -> int:
    for fila in hoja.iter_rows(min_row=9):
        v = fila[0].value
        if isinstance(v, datetime.datetime) and v.date().isoformat() == semana:
            return fila[0].row
    raise AssertionError(semana)


def test_el_fixture_es_el_archivo_medido():
    datos = PLANILLA.read_bytes()
    assert (len(datos), inac_imex_semanal.procedencia.sha256(PLANILLA)) == (BYTES, SHA256)


def test_trae_1303_semanas_seguidas_de_enero_de_2002_a_diciembre_de_2026(semanas):
    assert (len(semanas), semanas[0]["semana"], semanas[-1]["semana"]) == (FILAS, "2002-01-05", "2026-12-19")
    fechas = [datetime.date.fromisoformat(s["semana"]) for s in semanas]
    assert {(b - a).days for a, b in zip(fechas, fechas[1:])} == {7}
    assert all(d.weekday() == 5 for d in fechas)


def test_hay_anios_de_53_semanas_y_2026_termina_en_51(semanas):
    """Medido: 53 semanas en 2005, 2011, 2016 y 2022; 2026 tiene 51 hasta el 19/12."""
    por_anio: dict[int, int] = {}
    for s in semanas:
        anio = int(s["semana"][:4])
        por_anio[anio] = por_anio.get(anio, 0) + 1
    assert {a for a, n in por_anio.items() if n == 53} == {2005, 2011, 2016, 2022}
    assert por_anio[2026] == 51 and por_anio[2002] == 52 and por_anio[2025] == 52


def test_la_primera_y_la_ultima_semana_traen_los_valores_medidos(semanas):
    por = _por_semana(semanas)
    primera = por["2002-01-05"]
    assert (
        primera["bovina_musd"],
        primera["bovina_ton_pc"],
        primera["bovina_usd_ton_pc"],
        primera["bovina_usd_ton_pc_movil_30d"],
        primera["ovina_musd"],
        primera["otros_musd"],
        primera["total_musd"],
    ) == (6092.084, 5185.8557, 1174.750003167269, 1239.7377064696273, 497.117, 1025.398, 7614.599)
    ultima = por["2026-12-19"]
    assert (
        ultima["bovina_musd"],
        ultima["bovina_ton_pc"],
        ultima["bovina_usd_ton_pc"],
        ultima["bovina_usd_ton_pc_movil_30d"],
        ultima["ovina_musd"],
        ultima["ovina_ton_pc"],
        ultima["ovina_usd_ton_pc"],
        ultima["ovina_usd_ton_pc_movil_30d"],
        ultima["otros_musd"],
        ultima["total_musd"],
    ) == (
        37168.3427,
        6206.6308,
        5988.489391055773,
        6379.840682707855,
        1458.4596,
        236.9146,
        6156.056232921061,
        7528.0778067387355,
        9713.2293,
        48340.0316,
    )


def test_las_columnas_son_las_once_declaradas(semanas):
    assert tuple(semanas[0]) == COLUMNAS
    assert len(COLUMNAS) == 11 and len(set(COLUMNAS)) == 11


def test_la_fecha_de_actualizacion_de_la_hoja_es_anterior_a_la_ultima_semana(semanas):
    """Medido: B5 dice 2026-12-16 y la serie llega a 2026-12-19; la celda no manda."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        hoja = openpyxl.load_workbook(PLANILLA, data_only=True)[HOJA]
    actualizacion = hoja.cell(row=5, column=2).value
    assert isinstance(actualizacion, datetime.datetime) and actualizacion.date() == datetime.date(2026, 12, 16)
    assert semanas[-1]["semana"] == "2026-12-19"


def test_la_cabecera_tiene_dos_filas_y_tres_columnas_vacias_bajo_otros_productos():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        hoja = openpyxl.load_workbook(PLANILLA, data_only=True)[HOJA]
    fila_grupos = [hoja.cell(row=7, column=c).value for c in range(1, 15)]
    fila_unidades = [hoja.cell(row=8, column=c).value for c in range(1, 15)]
    assert tuple(fila_grupos) == GRUPOS
    assert tuple(fila_unidades) == UNIDADES
    assert fila_unidades[10:13] == [None, None, None]
    assert all(hoja.cell(row=r, column=c).value is None for r in range(9, 1312) for c in range(11, 14))
    assert hoja.max_row == 1330 and hoja.max_column == 23


def test_la_tonelada_es_miles_de_toneladas_y_el_valor_unitario_cierra(semanas):
    """`M USD * 1e6 / (Ton PC * 1000)` da `USD / Ton PC` en las 1.303 filas (error máximo 9,1e-13)."""
    for s in semanas:
        for carne in ("bovina", "ovina"):
            musd, ton, unitario = s[f"{carne}_musd"], s[f"{carne}_ton_pc"], s[f"{carne}_usd_ton_pc"]
            if musd is None or ton is None or unitario is None:
                continue
            assert abs(unitario - musd * 1e6 / (ton * 1000)) < 1e-9
            assert 0 < musd < 1_000_000 and 0 < ton < 1_000_000 and 0 < unitario < 100_000


def test_el_total_suma_las_tres_categorias_en_todas_las_filas(semanas):
    """Medido: el total iguala la suma en las 1.303 filas (error máximo 1,5e-11), también con ovina vacía."""
    for s in semanas:
        suma = sum(v for v in (s["bovina_musd"], s["ovina_musd"], s["otros_musd"]) if v is not None)
        assert abs(s["total_musd"] - suma) < 1e-6
    assert _por_semana(semanas)["2003-07-19"]["total_musd"] == pytest.approx(6625.1413 + 543.1702)


def test_las_tres_filas_con_ovina_vacia_son_none_y_nunca_cero(semanas):
    """Medido: 2003-07-19 y 2003-09-06 sin los cuatro datos de ovina; 2026-07-04 sin tres y con la móvil."""
    por = _por_semana(semanas)
    claves = ("ovina_musd", "ovina_ton_pc", "ovina_usd_ton_pc", "ovina_usd_ton_pc_movil_30d")
    for semana in ("2003-07-19", "2003-09-06"):
        assert {por[semana][k] for k in claves} == {None}
    julio = por["2026-07-04"]
    assert (
        julio["ovina_musd"],
        julio["ovina_ton_pc"],
        julio["ovina_usd_ton_pc"],
        julio["ovina_usd_ton_pc_movil_30d"],
    ) == (None, None, None, pytest.approx(6419.335048225874))
    assert not any(v == 0 for s in semanas for v in s.values() if isinstance(v, (int, float)))


def test_la_movil_de_30_dias_viene_publicada_desde_la_primera_fila_y_no_se_recalcula(semanas):
    primera = semanas[0]
    assert primera["bovina_usd_ton_pc_movil_30d"] == pytest.approx(1239.7377064696273)
    assert primera["ovina_usd_ton_pc_movil_30d"] == pytest.approx(1499.2943260647908)


def test_los_extremos_medidos_estan_dentro_del_contrato(semanas):
    def extremos(clave: str) -> tuple[float, float]:
        valores = [s[clave] for s in semanas if s[clave] is not None]
        return min(valores), max(valores)

    assert extremos("bovina_musd") == (1430.424, 96323.6266)
    assert extremos("bovina_ton_pc") == (1452.5206, 19861.5395)
    assert extremos("bovina_usd_ton_pc") == (pytest.approx(769.3349975807488), pytest.approx(7171.215953488197))
    assert extremos("bovina_usd_ton_pc_movil_30d") == (
        pytest.approx(904.8688973053477),
        pytest.approx(6609.559249172225),
    )
    assert extremos("ovina_usd_ton_pc") == (
        pytest.approx(729.2466086580555),
        pytest.approx(10543.351213291135),
    )


def test_una_celda_vacia_es_none_y_no_cero(tmp_path):
    def vaciar(h):
        h.cell(row=_fila(h, "2010-03-06"), column=2).value = None

    assert _por_semana(leer(_retocada(tmp_path, vaciar)))["2010-03-06"]["bovina_musd"] is None


def test_una_fila_sin_fecha_no_es_dato_y_se_saltea(tmp_path):
    def agregar(h):
        h.cell(row=1312, column=2).value = "aviso del servidor"

    assert len(leer(_retocada(tmp_path, agregar))) == FILAS


def test_un_hueco_de_semana_se_rechaza(tmp_path):
    with pytest.raises(InacImexInvalido, match="falta la semana del 2010-06-12 antes de 2010-06-19"):
        leer(_retocada(tmp_path, lambda h: h.delete_rows(_fila(h, "2010-06-12"))))


def test_una_semana_repetida_se_rechaza(tmp_path):
    def repetir(h):
        h.cell(row=_fila(h, "2010-06-12"), column=1).value = datetime.datetime(2010, 6, 5)

    with pytest.raises(InacImexInvalido, match="2010-06-05 aparece dos veces"):
        leer(_retocada(tmp_path, repetir))


def test_una_semana_fuera_de_orden_se_rechaza(tmp_path):
    def desordenar(h):
        h.cell(row=_fila(h, "2010-06-12"), column=1).value = datetime.datetime(2001, 12, 29)

    with pytest.raises(InacImexInvalido, match="2001-12-29 está fuera de orden después de 2010-06-05"):
        leer(_retocada(tmp_path, desordenar))


def test_una_fecha_que_no_es_sabado_se_rechaza(tmp_path):
    def domingo(h):
        h.cell(row=_fila(h, "2010-06-05"), column=1).value = datetime.datetime(2010, 6, 6)

    with pytest.raises(InacImexInvalido, match="2010-06-06 no es sábado"):
        leer(_retocada(tmp_path, domingo))


def test_una_fecha_con_hora_se_rechaza(tmp_path):
    def con_hora(h):
        h.cell(row=_fila(h, "2010-06-05"), column=1).value = datetime.datetime(2010, 6, 5, 9, 30)

    with pytest.raises(InacImexInvalido, match="trae hora"):
        leer(_retocada(tmp_path, con_hora))


def test_una_fecha_en_texto_se_rechaza(tmp_path):
    def texto(h):
        h.cell(row=_fila(h, "2010-06-05"), column=1).value = "2010-06-05"

    with pytest.raises(InacImexInvalido, match="no es una fecha"):
        leer(_retocada(tmp_path, texto))


def test_una_columna_que_se_corre_se_rechaza_en_vez_de_cambiar_de_carne(tmp_path):
    def correr(h):
        h.cell(row=7, column=2).value, h.cell(row=7, column=6).value = "CARNE OVINA", "CARNE BOVINA"

    with pytest.raises(InacImexInvalido, match="la planilla cambió de forma"):
        leer(_retocada(tmp_path, correr))


def test_una_unidad_distinta_se_rechaza(tmp_path):
    def cambiar(h):
        h.cell(row=8, column=3).value = "Toneladas"

    with pytest.raises(InacImexInvalido, match="Toneladas"):
        leer(_retocada(tmp_path, cambiar))


def test_el_titulo_de_la_hoja_se_verifica(tmp_path):
    def cambiar(h):
        h.cell(row=3, column=1).value = "Evolución semanal de exportaciones"

    with pytest.raises(InacImexInvalido, match="la fila 3 dice"):
        leer(_retocada(tmp_path, cambiar))


def test_el_desde_anio_2002_se_verifica(tmp_path):
    def cambiar(h):
        h.cell(row=4, column=1).value = "Desde año 2001"

    with pytest.raises(InacImexInvalido, match="la fila 4 dice"):
        leer(_retocada(tmp_path, cambiar))


def test_una_columna_con_datos_despues_de_n_se_rechaza(tmp_path):
    def agregar(h):
        h.cell(row=10, column=15).value = 1

    with pytest.raises(InacImexInvalido, match="fila 10: hay datos después de la columna N"):
        leer(_retocada(tmp_path, agregar))


@pytest.mark.parametrize(
    ("valor", "motivo"),
    [
        (0, "no es un valor entre 0 y 1000000"),
        (-1.5, "no es un valor entre 0 y 1000000"),
        (1_000_000, "no es un valor entre 0 y 1000000"),
        ("caro", "no es un número finito"),
        (True, "no es un número finito"),
    ],
)
def test_un_valor_imposible_o_en_texto_se_rechaza(tmp_path, valor, motivo):
    def cambiar(h):
        h.cell(row=_fila(h, "2010-03-06"), column=2).value = valor

    with pytest.raises(InacImexInvalido, match=motivo):
        leer(_retocada(tmp_path, cambiar))


def test_un_valor_infinito_se_rechaza_sin_un_overflow(monkeypatch):
    from uydatos import hojas

    filas = hojas.leer(PLANILLA, HOJA)
    filas[8][3] = float("inf")
    monkeypatch.setattr(inac_imex_semanal.hojas, "leer", lambda ruta, hoja=None: filas)
    with pytest.raises(InacImexInvalido, match="no es un número finito"):
        leer(PLANILLA)


def test_una_planilla_sin_la_hoja_se_rechaza(tmp_path):
    p = tmp_path / "x.xlsx"
    libro = openpyxl.Workbook()
    libro.active.title = "OTRA"
    libro.save(p)
    with pytest.raises(InacImexInvalido, match=f"no tiene la hoja `{HOJA}`"):
        leer(p)


def test_algo_que_no_es_una_planilla_se_rechaza(tmp_path):
    p = tmp_path / "x.xlsx"
    p.write_text("<html>Error</html>", encoding="utf-8")
    with pytest.raises(InacImexInvalido, match="no es un XLSX ni un XLS"):
        leer(p)


def test_la_url_vigente_sale_de_la_pagina_de_precios(monkeypatch):
    url = "https://www.inac.uy/innovaportal/file/99999/1/evolucion-semanal-de-exportacion.xlsx"
    html = f'<a href="{url}">x</a><a href="{url}">x</a>'
    monkeypatch.setattr(inac_imex_semanal.red, "pedir", lambda pagina: html.encode())
    assert url_vigente() == url


def test_sin_pagina_se_usa_la_ultima_url_conocida(monkeypatch):
    def cae(url):
        raise OSError("sin red")

    monkeypatch.setattr(inac_imex_semanal.red, "pedir", cae)
    assert url_vigente() == inac_imex_semanal.URL_RESPALDO
    assert url_vigente().endswith("/file/9799/1/evolucion-semanal-de-exportacion.xlsx")


def test_cero_enlaces_se_rechaza(monkeypatch):
    monkeypatch.setattr(inac_imex_semanal.red, "pedir", lambda url: b"<p>nada</p>")
    with pytest.raises(InacImexInvalido, match="0 enlaces"):
        url_vigente()


def test_el_sello_lleva_la_fuente_el_sha256_los_bytes_y_las_filas():
    s = sello(PLANILLA, url=inac_imex_semanal.URL_RESPALDO, filas=FILAS)
    assert s["fuente"] == "INAC, evolución semanal de exportaciones del sector cárnico"
    assert (s["sha256"], s["bytes"], s["filas"]) == (SHA256, BYTES, FILAS)
    assert s["url"] == inac_imex_semanal.URL_RESPALDO


def test_verificar_fuente_devuelve_la_forma(tmp_path, monkeypatch):
    def baja(destino: Path) -> Path:
        return Path(shutil.copy(PLANILLA, destino))

    monkeypatch.setattr(inac_imex_semanal, "descargar", baja)
    r = verificar_fuente(tmp_path)
    assert (r["filas"], r["columnas"]) == (FILAS, list(COLUMNAS))
    assert r["ruta"].is_file()


def test_la_linea_de_comandos(capsys):
    assert main(["ver", str(PLANILLA), "2026-12-12", "2026-12-19"]) == 0
    salida = capsys.readouterr().out
    assert "# 1303 semanas, 2002-01-05 a 2026-12-19" in salida
    assert "2026-12-19 bovina 37168.3427 ovina 1458.4596 otros 9713.2293 total 48340.0316" in salida
    assert main(["ver", "no_existe.xlsx", "2026-01-01", "2026-12-31"]) == 1


def test_la_licencia_queda_en_la_linea_de_base():
    ruta = Path(__file__).resolve().parent.parent / "docs" / "licencias.json"
    filas = json.loads(ruta.read_text(encoding="utf-8"))["licencias"]
    propias = [f for f in filas if f["lector"] == "inac_imex_semanal"]
    (fila,) = propias
    assert fila["evidencia"] == fila["licencia_url"]
    assert fila["motivo_sin_licencia"] and "permiso expreso por escrito" in fila["terminos"]
    campos = ("lector", "dataset", "proveedor", "licencia", "licencia_url")
    assert {c: fila[c] for c in campos} == {
        "lector": "inac_imex_semanal",
        "dataset": None,
        "proveedor": "INAC",
        "licencia": None,
        "licencia_url": inac_imex_semanal.TERMINOS,
    }


@pytest.mark.red
def test_la_fuente_real_conserva_la_forma_y_la_ultima_semana_minima(verificar_real, tmp_path):
    """Medido el 2026-12-24: 1.303 semanas de 2002-01-05 a 2026-12-19, 11 columnas. La URL se reescribe
    semanalmente: se exige forma y que la última semana no retroceda, no un sha256 exacto."""
    r = verificar_real("inac_imex_semanal")
    assert r["filas"] >= FILAS
    assert r["columnas"] == list(COLUMNAS)
    ruta = inac_imex_semanal.descargar(tmp_path / "imex.xlsx")
    reales = leer(ruta)
    assert reales[0]["semana"] == "2002-01-05"
    assert reales[-1]["semana"] >= "2026-12-19"
