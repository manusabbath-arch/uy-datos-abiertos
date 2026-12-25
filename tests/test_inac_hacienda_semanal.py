"""`uydatos.inac_hacienda_semanal`: la serie semanal de hacienda de INAC con el XLSX real (24/12/2026)."""

from __future__ import annotations

import datetime
import hashlib
import warnings
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")

from uydatos import inac_hacienda_semanal  # noqa: E402
from uydatos.inac_hacienda_semanal import (  # noqa: E402
    CAMPOS,
    HaciendaSemanalInvalida,
    leer,
    main,
    sello,
    url_vigente,
)

PLANILLA = Path(__file__).parent / "fixtures" / "inac_serie_semanal_hacienda.xlsx"
COLUMNAS = (
    "producto",
    "semana_inicio",
    "semana_fin",
    "en_pie_usd_kg",
    "en_predressing_usd_kg",
    "en_4ta_balanza_usd_kg",
    "en_gancho_usd_kg",
    "corriente_a_campo_usd_kg",
    "corriente_puesto_usd_kg",
    "corriente_a_levantar_usd_kg",
    "corriente_campo_a_levantar_usd_kg",
)
HOJAS = ("NOVILLO", "VACA", "VAQUILLONA", "CORDERO", "OVEJA")
COLUMNAS_POR_HOJA = {"NOVILLO": 21, "VACA": 17, "VAQUILLONA": 21, "CORDERO": 12, "OVEJA": 8}
INICIO_DATOS = {"NOVILLO": 14, "VACA": 14, "VAQUILLONA": 14, "CORDERO": 11, "OVEJA": 11}


@pytest.fixture(scope="module")
def datos() -> dict:
    return leer(PLANILLA)


@pytest.fixture(scope="module")
def por_clave(datos) -> dict[tuple[str, str], dict]:
    return {(f["producto"], f["semana_inicio"]): f for f in datos["filas"]}


@pytest.fixture(scope="module")
def plantilla_chica(tmp_path_factory) -> Path:
    """Un libro chico con las mismas cabeceras y las primeras 100 filas de datos de cada hoja."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        original = openpyxl.load_workbook(PLANILLA, read_only=True, data_only=True)
    libro = openpyxl.Workbook()
    libro.remove(libro.active)
    for hoja in HOJAS:
        origen = original[hoja]
        destino = libro.create_sheet(hoja)
        for r, fila in enumerate(origen.iter_rows(min_row=1, max_col=COLUMNAS_POR_HOJA[hoja], values_only=True), 1):
            destino.append(list(fila))
            if r >= INICIO_DATOS[hoja] + 99:
                break
    original.close()
    ruta = tmp_path_factory.mktemp("inac_semanal") / "chica.xlsx"
    libro.save(ruta)
    return ruta


def _retocada(tmp_path: Path, cambio, plantilla_chica: Path, hoja: str = "NOVILLO") -> Path:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        libro = openpyxl.load_workbook(plantilla_chica)
    cambio(libro[hoja] if hoja else libro)
    p = tmp_path / "semanal.xlsx"
    libro.save(p)
    return p


def _primera_fila(hoja: str) -> int:
    return INICIO_DATOS[hoja]


def test_trae_5788_filas_de_las_cinco_hojas_y_una_fila_sin_fecha(datos):
    assert (len(datos["filas"]), datos["sin_fecha"], datos["desde"], datos["hasta"]) == (
        5788,
        1,
        "2000-01-02",
        "2026-12-13",
    )
    cuentas = {
        p: sum(1 for f in datos["filas"] if f["producto"] == p)
        for p in ("novillo", "vaca", "vaquillona", "cordero", "oveja")
    }
    assert cuentas == {"novillo": 1403, "vaca": 1404, "vaquillona": 1404, "cordero": 900, "oveja": 677}


def test_las_columnas_son_las_once_declaradas(datos):
    assert CAMPOS == COLUMNAS
    assert all(tuple(f) == COLUMNAS for f in datos["filas"])


def test_la_primera_semana_trae_el_novillo_en_pie_y_en_4ta_balanza(por_clave):
    p = por_clave[("novillo", "2000-01-02")]
    assert (p["semana_fin"], p["en_pie_usd_kg"], p["en_4ta_balanza_usd_kg"]) == ("2000-01-08", 0.715, 1.335)
    assert p["en_predressing_usd_kg"] is None and p["en_gancho_usd_kg"] is None


def test_la_ultima_semana_trae_los_cinco_productos(por_clave):
    assert por_clave[("novillo", "2026-12-13")] == {
        "producto": "novillo",
        "semana_inicio": "2026-12-13",
        "semana_fin": "2026-12-19",
        "en_pie_usd_kg": 3.276,
        "en_predressing_usd_kg": None,
        "en_4ta_balanza_usd_kg": 5.95,
        "en_gancho_usd_kg": None,
        "corriente_a_campo_usd_kg": 5.854,
        "corriente_puesto_usd_kg": 6.015,
        "corriente_a_levantar_usd_kg": 5.94,
        "corriente_campo_a_levantar_usd_kg": 5.829,
    }
    assert (
        por_clave[("vaca", "2026-12-13")]["en_pie_usd_kg"],
        por_clave[("vaca", "2026-12-13")]["en_4ta_balanza_usd_kg"],
    ) == (2.662, 5.286)
    assert por_clave[("vaquillona", "2026-12-13")]["corriente_campo_a_levantar_usd_kg"] == 5.683
    assert por_clave[("cordero", "2026-12-13")]["en_gancho_usd_kg"] == pytest.approx(6.61772331601554)
    assert por_clave[("oveja", "2026-12-13")]["en_gancho_usd_kg"] == pytest.approx(5.246338441026665)
    assert por_clave[("cordero", "2026-12-13")]["corriente_campo_a_levantar_usd_kg"] == pytest.approx(6.53864292262512)


def test_la_fila_con_fecha_imposible_en_texto_se_saltea_y_se_cuenta(por_clave, datos):
    assert datos["sin_fecha"] == 1
    assert ("novillo", "2021-01-31") not in por_clave
    assert por_clave[("novillo", "2021-01-24")]["en_pie_usd_kg"] == 1.753
    assert por_clave[("novillo", "2021-02-07")]["en_pie_usd_kg"] == 1.883
    assert por_clave[("vaca", "2021-01-31")]["semana_fin"] == "2021-02-06"
    assert por_clave[("vaca", "2021-01-31")]["en_pie_usd_kg"] == 1.494
    assert por_clave[("vaquillona", "2021-01-31")]["en_pie_usd_kg"] == 1.767


def test_las_semanas_se_ordenan_por_sem_inicio_y_no_por_los_anios_o_meses_parciales(datos, por_clave):
    assert datos["filas"][0]["semana_inicio"] == "2000-01-02"
    assert datos["filas"][-1]["semana_inicio"] == "2026-12-13"
    assert ("novillo", "2000-01-30") in por_clave
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        wb = openpyxl.load_workbook(PLANILLA, read_only=True, data_only=True)
    h = wb["NOVILLO"]
    filas = [f for f in h.iter_rows(min_row=14, max_col=21, values_only=True) if isinstance(f[0], datetime.datetime)]
    wb.close()
    assert sum(1 for f in filas if isinstance(f[2], int)) == 27
    assert sum(1 for f in filas if isinstance(f[3], int)) == 802
    assert sum(1 for f in filas if isinstance(f[3], int) and f[3] != f[0].month) == 222
    assert sum(1 for f in filas if f[4] != f[0].isocalendar().week) == 1353


def test_los_fines_de_semana_raros_se_conservan_sin_corregirlos(por_clave):
    assert por_clave[("novillo", "2000-11-03")]["semana_fin"] == "2000-12-09"
    assert ("novillo", "2000-11-05") in por_clave
    assert por_clave[("oveja", "2021-11-07")]["semana_fin"] == "2021-11-14"
    assert ("oveja", "2021-11-14") in por_clave


def test_las_series_empiezan_en_fechas_distintas_y_un_vacio_es_none(por_clave, datos):
    for producto in ("novillo", "vaca", "vaquillona"):
        assert next(f["semana_inicio"] for f in datos["filas"] if f["producto"] == producto) == "2000-01-02"
    assert next(f["semana_inicio"] for f in datos["filas"] if f["producto"] == "cordero") == "2009-09-20"
    assert next(f["semana_inicio"] for f in datos["filas"] if f["producto"] == "oveja") == "2013-12-29"
    assert por_clave[("oveja", "2013-12-29")]["en_gancho_usd_kg"] is None
    assert (
        next(
            f["semana_inicio"] for f in datos["filas"] if f["producto"] == "oveja" and f["en_gancho_usd_kg"] is not None
        )
        == "2017-01-01"
    )
    vacias_oveja = [f for f in datos["filas"] if f["producto"] == "oveja" and f["en_gancho_usd_kg"] is None]
    assert len(vacias_oveja) == 160
    vacias_cordero = {
        f["semana_inicio"] for f in datos["filas"] if f["producto"] == "cordero" and f["en_gancho_usd_kg"] is None
    }
    assert vacias_cordero == {"2016-05-22", "2020-04-05", "2020-04-26", "2026-07-26"}
    assert por_clave[("cordero", "2016-05-22")]["en_gancho_usd_kg"] is None


def test_las_columnas_de_45_y_30_dias_empiezan_en_anios_distintos(datos):
    def primero(producto, campo):
        return next(f["semana_inicio"] for f in datos["filas"] if f["producto"] == producto and f[campo] is not None)

    assert primero("novillo", "corriente_puesto_usd_kg") == "2005-01-02"
    assert primero("novillo", "corriente_a_levantar_usd_kg") == "2005-01-02"
    assert primero("novillo", "corriente_a_campo_usd_kg") == "2017-01-01"
    assert primero("novillo", "corriente_campo_a_levantar_usd_kg") == "2017-12-31"
    assert primero("cordero", "corriente_a_campo_usd_kg") == "2018-12-30"
    assert primero("cordero", "corriente_campo_a_levantar_usd_kg") == "2021-01-03"


def test_el_novillo_en_4ta_balanza_cuesta_entre_1_77_y_1_96_veces_el_novillo_en_pie(datos):
    razones = [
        f["en_4ta_balanza_usd_kg"] / f["en_pie_usd_kg"]
        for f in datos["filas"]
        if f["producto"] == "novillo" and f["en_4ta_balanza_usd_kg"] and f["en_pie_usd_kg"]
    ]
    assert len(razones) == 1403
    assert 1.77 <= min(razones) and max(razones) <= 1.96
    vaca = [
        f["en_4ta_balanza_usd_kg"] / f["en_pie_usd_kg"]
        for f in datos["filas"]
        if f["producto"] == "vaca" and f["en_4ta_balanza_usd_kg"] and f["en_pie_usd_kg"]
    ]
    assert 1.84 <= min(vaca) and max(vaca) <= 2.13


def test_las_celdas_sueltas_fuera_de_la_tabla_no_se_leen(datos, por_clave):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        wb = openpyxl.load_workbook(PLANILLA, read_only=True, data_only=True)
    assert wb["VAQUILLONA"].max_column >= 16384
    assert wb["CORDERO"].max_column >= 16383
    assert wb["OVEJA"].max_column >= 16384
    wb.close()
    assert len(datos["filas"]) == 5788
    assert por_clave[("vaca", "2023-06-11")]["corriente_puesto_usd_kg"] is not None


def test_una_cabecera_renombrada_se_rechaza(tmp_path, plantilla_chica):
    def cambiar(h):
        h.cell(row=13, column=6).value = "Pie-Contado-Puesto-USD/kilo"

    with pytest.raises(HaciendaSemanalInvalida, match="cambió de forma"):
        leer(_retocada(tmp_path, cambiar, plantilla_chica))


def test_un_subgrupo_distinto_se_rechaza(tmp_path, plantilla_chica):
    def cambiar(h):
        h.cell(row=11, column=6).value = "EN CARCASA"

    with pytest.raises(HaciendaSemanalInvalida, match="cambió de forma"):
        leer(_retocada(tmp_path, cambiar, plantilla_chica))


def test_una_unidad_distinta_se_rechaza(tmp_path, plantilla_chica):
    def cambiar(h):
        h.cell(row=12, column=6).value = "USD/kg en carcasa"

    with pytest.raises(HaciendaSemanalInvalida, match="cambió de forma"):
        leer(_retocada(tmp_path, cambiar, plantilla_chica))


def test_una_columna_corrida_en_vaca_se_rechaza(tmp_path, plantilla_chica):
    def correr(h):
        h.cell(row=13, column=13).value, h.cell(row=13, column=15).value = (
            "Cuarta-corriente45-ALevantar-USD/kg",
            "Cuarta-ValCorrientes45-Puesto-USD/kg",
        )

    with pytest.raises(HaciendaSemanalInvalida, match="cambió de forma"):
        leer(_retocada(tmp_path, correr, plantilla_chica, "VACA"))


@pytest.mark.parametrize("valor", [0, -1.5, 30.0, "caro"])
def test_un_precio_imposible_o_en_texto_se_rechaza(tmp_path, plantilla_chica, valor):
    def cambiar(h):
        h.cell(row=_primera_fila("NOVILLO"), column=6).value = valor

    with pytest.raises(HaciendaSemanalInvalida, match="no es un precio entre 0 y 30"):
        leer(_retocada(tmp_path, cambiar, plantilla_chica))


def test_una_celda_vacia_de_precio_es_none_y_no_cero(tmp_path, plantilla_chica):
    def vaciar(h):
        h.cell(row=_primera_fila("NOVILLO"), column=6).value = None

    filas = leer(_retocada(tmp_path, vaciar, plantilla_chica))["filas"]
    assert filas[0]["en_pie_usd_kg"] is None


def test_un_semana_inicio_repetido_se_rechaza(tmp_path, plantilla_chica):
    def repetir(h):
        h.cell(row=_primera_fila("NOVILLO") + 1, column=1).value = h.cell(row=_primera_fila("NOVILLO"), column=1).value

    with pytest.raises(HaciendaSemanalInvalida, match="aparece dos veces"):
        leer(_retocada(tmp_path, repetir, plantilla_chica))


def test_una_semana_fuera_de_orden_se_rechaza(tmp_path, plantilla_chica):
    def desordenar(h):
        h.cell(row=_primera_fila("NOVILLO") + 1, column=1).value = datetime.datetime(1999, 12, 26)

    with pytest.raises(HaciendaSemanalInvalida, match="no están en orden"):
        leer(_retocada(tmp_path, desordenar, plantilla_chica))


def test_una_semana_que_termina_antes_de_empezar_se_rechaza(tmp_path, plantilla_chica):
    def dar_vuelta(h):
        r = _primera_fila("NOVILLO")
        h.cell(row=r, column=2).value = h.cell(row=r, column=1).value

    with pytest.raises(HaciendaSemanalInvalida, match="semana_fin"):
        leer(_retocada(tmp_path, dar_vuelta, plantilla_chica))


def test_una_planilla_sin_las_cinco_hojas_se_rechaza(tmp_path):
    p = tmp_path / "x.xlsx"
    libro = openpyxl.Workbook()
    libro.active.title = "NOVILLO"
    libro.save(p)
    with pytest.raises(HaciendaSemanalInvalida, match="no tiene la hoja"):
        leer(p)


def test_algo_que_no_es_una_planilla_se_rechaza(tmp_path):
    p = tmp_path / "x.xlsx"
    p.write_text("<html>Error</html>", encoding="utf-8")
    with pytest.raises(HaciendaSemanalInvalida, match="no es un XLSX"):
        leer(p)


def test_la_url_vigente_sale_de_la_pagina_de_inac(monkeypatch):
    html = '<a href="/innovaportal/file/10952/1/webinac---serie-semanal-precios-de-hacienda.xlsx">x</a>'
    monkeypatch.setattr(inac_hacienda_semanal.red, "pedir", lambda url: html.encode())
    assert (
        url_vigente()
        == "https://www.inac.uy/innovaportal/file/10952/1/webinac---serie-semanal-precios-de-hacienda.xlsx"
    )


def test_sin_pagina_se_usa_la_ultima_url_conocida(monkeypatch):
    def cae(url):
        raise OSError("sin red")

    monkeypatch.setattr(inac_hacienda_semanal.red, "pedir", cae)
    assert url_vigente() == inac_hacienda_semanal.URL_RESPALDO


def test_cero_enlaces_a_la_serie_semanal_se_rechaza(monkeypatch):
    monkeypatch.setattr(inac_hacienda_semanal.red, "pedir", lambda url: b'<a href="x.xlsx">x</a>')
    with pytest.raises(HaciendaSemanalInvalida, match="0 enlaces"):
        url_vigente()


def test_el_sello_lleva_fuente_fecha_sha_y_terminos(monkeypatch):
    s = sello(PLANILLA, url=inac_hacienda_semanal.URL_RESPALDO, filas=5788)
    assert s["fuente"] == "INAC, serie semanal de precios de hacienda"
    assert s["proveedor"] == "INAC" and s["licencia"] is None
    assert s["licencia_url"] == inac_hacienda_semanal.TERMINOS
    assert (s["bytes"], len(s["sha256"]), s["filas"]) == (1151501, 64, 5788)
    assert s["sha256"] == hashlib.sha256(PLANILLA.read_bytes()).hexdigest()


def test_el_registro_y_el_adaptador_de_verificacion(tmp_path, monkeypatch):
    r = inac_hacienda_semanal.REGISTRO
    assert (r["lector"], r["tipo"], r["medido"]) == ("inac_hacienda_semanal", "url", "2026-12-24")
    monkeypatch.setattr(inac_hacienda_semanal, "descargar", lambda destino: PLANILLA)
    forma = inac_hacienda_semanal.verificar_fuente(tmp_path)
    assert (forma["filas"], forma["columnas"]) == (5788, list(COLUMNAS))


def test_la_linea_de_comandos(capsys):
    assert main(["ver", str(PLANILLA), "2026-12-13", "2026-12-19"]) == 0
    salida = capsys.readouterr().out
    assert "2026-12-13 novillo en pie 3.276 4ta balanza 5.95" in salida
    assert main(["ver", "no_existe.xlsx", "2026-01-01", "2026-01-08"]) == 1


@pytest.mark.red
def test_el_archivo_real_de_hoy_tiene_la_forma_y_llega_al_menos_a_diciembre_de_2026(tmp_path):
    """La URL se reescribe cada semana: se exige forma y fecha mínima, no un sha exacto."""
    ruta = inac_hacienda_semanal.descargar(tmp_path / "serie_semanal.xlsx")
    datos = leer(ruta)
    assert set(f["producto"] for f in datos["filas"]) == {"novillo", "vaca", "vaquillona", "cordero", "oveja"}
    assert datos["desde"] == "2000-01-02"
    assert datos["hasta"] >= "2026-12-13"  # medido el 24/12/2026: 2026-12-13, 5.788 filas, 1.151.501 bytes
    assert len(datos["filas"]) >= 5788
    assert datos["sin_fecha"] <= 1
