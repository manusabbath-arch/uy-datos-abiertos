"""`uydatos.inac_rhe`: la Relación Hacienda/Exportación semanal de INAC con el XLSX real (24/12/2026)."""

from __future__ import annotations

import datetime
import json
import warnings
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")

from uydatos import inac_rhe  # noqa: E402
from uydatos.inac_rhe import COLUMNAS, TERMINOS_URL, RheInvalido, leer, main, url_vigente  # noqa: E402

PLANILLA = Path(__file__).parent / "fixtures" / "inac_rhe_12_12_2026.xlsx"
FILAS = 1145
SHA256 = "04a1debd468089fa804f7c4af199a0ea44877a0b662720f5413aef01683d6702"
TERMINOS = (
    "https://www.inac.uy/innovaportal/v/14571/37/innova.bs/"
    "terminos-y-condiciones-de-uso-del-portal-del-instituto-nacional-de-carnes-inac"
)


@pytest.fixture(scope="module")
def semanas() -> list[dict]:
    return leer(PLANILLA)


def _retocada(tmp_path: Path, cambio) -> Path:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        libro = openpyxl.load_workbook(PLANILLA)
    cambio(libro["Serie RHE"])
    p = tmp_path / "rhe.xlsx"
    libro.save(p)
    return p


def test_trae_1145_semanas_seguidas_de_enero_de_2005_a_diciembre_de_2026(semanas):
    assert (len(semanas), semanas[0]["semana_inicio"], semanas[0]["semana_fin"]) == (
        FILAS,
        "2005-01-02",
        "2005-01-08",
    )
    assert (semanas[-1]["semana_inicio"], semanas[-1]["semana_fin"]) == ("2026-12-06", "2026-12-12")


def test_cada_semana_va_de_domingo_a_sabado_y_no_se_salta_ninguna(semanas):
    for fila in semanas:
        inicio = datetime.date.fromisoformat(fila["semana_inicio"])
        fin = datetime.date.fromisoformat(fila["semana_fin"])
        assert inicio.weekday() == 6 and fin.weekday() == 5
        assert (fin - inicio).days == 6
    for anterior, siguiente in zip(semanas, semanas[1:]):
        assert datetime.date.fromisoformat(siguiente["semana_inicio"]) - datetime.date.fromisoformat(
            anterior["semana_fin"]
        ) == datetime.timedelta(days=1)


def test_la_ultima_semana_trae_el_rhe_del_novillo_y_la_vaca_y_los_promedios(semanas):
    ultima = semanas[-1]
    assert ultima["ingreso_exportacion_usd_kg"] == pytest.approx(6.31738183964875)
    assert ultima["precio_novillo_usd_kg"] == pytest.approx(6.05510029794401)
    assert ultima["precio_vaca_usd_kg"] == pytest.approx(5.48743699428781)
    assert ultima["rhe_novillo"] == pytest.approx(0.958482556799302)
    assert ultima["rhe_vaca"] == pytest.approx(0.868625188974317)


def test_las_columnas_declaradas_son_siete_y_en_el_orden_medido(semanas):
    assert tuple(COLUMNAS) == tuple(semanas[0])
    assert list(COLUMNAS) == [
        "semana_inicio",
        "semana_fin",
        "ingreso_exportacion_usd_kg",
        "precio_novillo_usd_kg",
        "precio_vaca_usd_kg",
        "rhe_novillo",
        "rhe_vaca",
    ]


def test_el_archivo_medido_no_tiene_ninguna_celda_vacia(semanas):
    assert sum(1 for f in semanas for k in COLUMNAS if f[k] is None) == 0


def test_las_relaciones_coinciden_con_precio_sobre_exportacion(semanas):
    for f in semanas:
        assert f["rhe_novillo"] == pytest.approx(f["precio_novillo_usd_kg"] / f["ingreso_exportacion_usd_kg"])
        assert f["rhe_vaca"] == pytest.approx(f["precio_vaca_usd_kg"] / f["ingreso_exportacion_usd_kg"])


def test_una_celda_vacia_es_none_y_nunca_cero(tmp_path):
    def vaciar(ws):
        ws.cell(row=1152, column=6).value = None

    assert leer(_retocada(tmp_path, vaciar))[-1]["rhe_novillo"] is None


def test_una_planilla_sin_la_hoja_se_rechaza(tmp_path):
    p = tmp_path / "x.xlsx"
    libro = openpyxl.Workbook()
    libro.active.title = "OTRA"
    libro.save(p)
    with pytest.raises(RheInvalido, match="no tiene la hoja `Serie RHE`"):
        leer(p)


def test_algo_que_no_es_una_planilla_se_rechaza(tmp_path):
    p = tmp_path / "x.xlsx"
    p.write_text("<html>Error</html>", encoding="utf-8")
    with pytest.raises(RheInvalido, match="no es un XLSX"):
        leer(p)


def test_un_titulo_distinto_se_rechaza(tmp_path):
    def romper(ws):
        ws.cell(row=2, column=2).value = "OTRA SERIE"

    with pytest.raises(RheInvalido, match="la fila 2 dice"):
        leer(_retocada(tmp_path, romper))


def test_una_columna_corrida_se_rechaza_en_vez_de_cambiar_de_significado(tmp_path):
    def correr(ws):
        ws.cell(row=7, column=4).value = "Precio Vaca Gorda\n(USD/kg en 4ta.bal)"

    with pytest.raises(RheInvalido, match="la planilla cambió de forma"):
        leer(_retocada(tmp_path, correr))


@pytest.mark.parametrize("valor", [0, -0.5, 99.0, "caro", True])
def test_un_valor_imposible_o_en_texto_se_rechaza(tmp_path, valor):
    def cambiar(ws):
        ws.cell(row=1152, column=6).value = valor

    with pytest.raises(RheInvalido, match="no es un número|no está entre"):
        leer(_retocada(tmp_path, cambiar))


def test_un_hueco_se_rechaza(tmp_path):
    def borrar(ws):
        ws.delete_rows(100)

    with pytest.raises(RheInvalido, match="falta la semana"):
        leer(_retocada(tmp_path, borrar))


def test_una_semana_repetida_se_rechaza(tmp_path):
    def repetir(ws):
        ws.cell(row=11, column=1).value = ws.cell(row=10, column=1).value
        ws.cell(row=11, column=2).value = ws.cell(row=10, column=2).value

    with pytest.raises(RheInvalido, match="aparece dos veces"):
        leer(_retocada(tmp_path, repetir))


def test_una_semana_que_no_va_de_domingo_a_sabado_se_rechaza(tmp_path):
    def correr(ws):
        ws.cell(row=10, column=1).value = datetime.datetime(2005, 1, 10)

    with pytest.raises(RheInvalido, match="no va de domingo a sábado"):
        leer(_retocada(tmp_path, correr))


def test_una_fila_con_numeros_y_sin_fecha_se_rechaza(tmp_path):
    def romper(ws):
        ws.cell(row=100, column=1).value = None
        ws.cell(row=100, column=2).value = None

    with pytest.raises(RheInvalido, match="no tiene fecha"):
        leer(_retocada(tmp_path, romper))


def test_una_fila_en_blanco_al_final_no_es_un_dato(tmp_path):
    def agregar(ws):
        ws.append([None] * 7)

    assert len(leer(_retocada(tmp_path, agregar))) == FILAS


def test_la_url_vigente_sale_de_la_pagina_de_precios(monkeypatch):
    html = '<a href="https://www.inac.uy/innovaportal/file/11140/1/serie-rhe-12-12-2026.xlsx">x</a>'
    monkeypatch.setattr(inac_rhe.red, "pedir", lambda url: html.encode())
    assert url_vigente() == "https://www.inac.uy/innovaportal/file/11140/1/serie-rhe-12-12-2026.xlsx"


def test_elige_la_fecha_mas_reciente_parseando_dd_mm_aaaa_y_no_como_texto(monkeypatch):
    html = (
        '<a href="https://www.inac.uy/innovaportal/file/1/1/serie-rhe-31-12-2025.xlsx">viejo</a>'
        '<a href="https://www.inac.uy/innovaportal/file/2/1/serie-rhe-05-01-2026.xlsx">nuevo</a>'
    )
    monkeypatch.setattr(inac_rhe.red, "pedir", lambda url: html.encode())
    assert url_vigente().endswith("/serie-rhe-05-01-2026.xlsx")


def test_un_enlace_relativo_se_completa_con_el_dominio(monkeypatch):
    html = '<a href="/innovaportal/file/1/1/serie-rhe-02-01-2027.xlsx">x</a>'
    monkeypatch.setattr(inac_rhe.red, "pedir", lambda url: html.encode())
    assert url_vigente() == "https://www.inac.uy/innovaportal/file/1/1/serie-rhe-02-01-2027.xlsx"


def test_sin_pagina_se_usa_la_ultima_url_conocida(monkeypatch):
    def cae(url):
        raise OSError("sin red")

    monkeypatch.setattr(inac_rhe.red, "pedir", cae)
    assert url_vigente() == inac_rhe.URL_RESPALDO
    assert inac_rhe.URL_RESPALDO == "https://www.inac.uy/innovaportal/file/11140/1/serie-rhe-12-12-2026.xlsx"


def test_cero_enlaces_se_rechaza(monkeypatch):
    monkeypatch.setattr(inac_rhe.red, "pedir", lambda url: b"<p>nada</p>")
    with pytest.raises(RheInvalido, match="0 enlaces"):
        url_vigente()


def test_un_nombre_con_fecha_imposible_se_rechaza(monkeypatch):
    html = '<a href="https://www.inac.uy/innovaportal/file/1/1/serie-rhe-32-13-2026.xlsx">x</a>'
    monkeypatch.setattr(inac_rhe.red, "pedir", lambda url: html.encode())
    with pytest.raises(RheInvalido, match="no es una fecha"):
        url_vigente()


def test_dos_enlaces_con_la_misma_fecha_se_rechazan(monkeypatch):
    html = (
        '<a href="https://www.inac.uy/innovaportal/file/1/1/serie-rhe-12-12-2026.xlsx">x</a>'
        '<a href="https://www.inac.uy/innovaportal/file/2/1/serie-rhe-12-12-2026.xlsx">y</a>'
    )
    monkeypatch.setattr(inac_rhe.red, "pedir", lambda url: html.encode())
    with pytest.raises(RheInvalido, match="dos enlaces con la fecha 2026-12-12"):
        url_vigente()


def test_descargar_pasa_por_red_y_usa_la_url_vigente(monkeypatch, tmp_path):
    pedidas = []

    def bajar(url, destino, **kw):
        pedidas.append((url, Path(destino)))
        return Path(destino)

    monkeypatch.setattr(inac_rhe, "url_vigente", lambda: "https://x/serie-rhe-12-12-2026.xlsx")
    monkeypatch.setattr(inac_rhe.red, "bajar", bajar)
    assert inac_rhe.descargar(tmp_path / "rhe.xlsx") == tmp_path / "rhe.xlsx"
    assert pedidas == [("https://x/serie-rhe-12-12-2026.xlsx", tmp_path / "rhe.xlsx")]


def test_el_sello_cita_archivo_url_filas_y_terminos():
    s = inac_rhe.sello(PLANILLA, url=inac_rhe.URL_RESPALDO, filas=FILAS)
    assert s["sha256"] == SHA256 and s["bytes"] == 119449 and s["filas"] == FILAS
    assert s["proveedor"] == "INAC"
    assert s["licencia"] is None
    assert s["licencia_url"] == TERMINOS_URL == TERMINOS


def test_la_linea_de_comandos(capsys):
    assert main(["ver", str(PLANILLA), "2026-11-29", "2026-12-12"]) == 0
    salida = capsys.readouterr().out
    assert "# 1145 semanas, 2005-01-02 a 2026-12-12" in salida
    assert "2026-12-06 a 2026-12-12" in salida and "novillo 0.958" in salida
    assert main(["ver", "no_existe.xlsx", "2026-01-01", "2026-02-01"]) == 1


def test_la_forma_de_la_fuente_es_la_declarada(monkeypatch, tmp_path):
    monkeypatch.setattr(inac_rhe, "descargar", lambda destino, url=None: PLANILLA)
    r = inac_rhe.verificar_fuente(tmp_path)
    assert r == {"ruta": PLANILLA, "filas": FILAS, "columnas": list(COLUMNAS)}
    assert inac_rhe.REGISTRO["lector"] == "inac_rhe"
    assert inac_rhe.REGISTRO["tipo"] == "url"
    assert inac_rhe.REGISTRO["medido"] == "2026-12-24"
    json.dumps(inac_rhe.REGISTRO)


def test_la_licencia_queda_en_la_linea_de_base():
    """Los términos de INAC restringen redistribución: licencia nula y su URL de términos."""
    ruta = Path(__file__).resolve().parent.parent / "docs" / "licencias.json"
    filas = json.loads(ruta.read_text(encoding="utf-8"))["licencias"]
    propias = [f for f in filas if f["lector"] == "inac_rhe"]
    (fila,) = propias
    assert fila["evidencia"] == fila["licencia_url"]
    assert fila["motivo_sin_licencia"] and "permiso expreso por escrito" in fila["terminos"]
    campos = ("lector", "dataset", "proveedor", "licencia", "licencia_url")
    assert {c: fila[c] for c in campos} == {
        "lector": "inac_rhe",
        "dataset": None,
        "proveedor": "INAC",
        "licencia": None,
        "licencia_url": TERMINOS,
    }


@pytest.mark.red
def test_la_fuente_real_conserva_la_ultima_semana_y_el_rhe_del_novillo(tmp_path):
    """Medido el 2026-12-24: última semana 2026-12-06 a 2026-12-12, RHE novillo 0,958."""
    ruta = inac_rhe.descargar(tmp_path / "rhe.xlsx")
    filas = leer(ruta)
    assert len(filas) >= FILAS
    assert list(filas[0]) == list(COLUMNAS)
    assert datetime.date.fromisoformat(filas[-1]["semana_fin"]) >= datetime.date(2026, 12, 12)
    assert 0.90 <= filas[-1]["rhe_novillo"] <= 1.02
