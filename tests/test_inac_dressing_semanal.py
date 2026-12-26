"""`uydatos.inac_dressing_semanal`: la serie semanal de INAC con el XLSX real (24/12/2026).

El fixture es un recorte fiel de las seis últimas semanas de la hoja `DCP3 BDD` del archivo real
(2026-10-31 a 2026-12-05, 237 filas de datos), guardado con openpyxl para que sea chico; no incluye
la hoja `Grafico` (pivote truncado que el lector no usa) y conserva las dos semanas que dicen
`Total` en vez de `TOTAL`. Los tests de las demás trampas retocan el recorte; el `red` lee el
archivo real completo.
"""

from __future__ import annotations

import datetime
import random
import warnings
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")

from uydatos import inac_dressing_semanal  # noqa: E402
from uydatos.inac_dressing_semanal import (  # noqa: E402
    COLUMNAS,
    SALIDA,
    InacDressingInvalido,
    leer,
    main,
    resumen,
    sello,
    url_vigente,
)

PLANILLA = Path(__file__).parent / "fixtures" / "inac_dressing_semanal_recorte.xlsx"
FIN = datetime.datetime(2026, 12, 5)
TOTAL_NOVILLOS = 18607


@pytest.fixture(scope="module")
def filas() -> list[dict]:
    return leer(PLANILLA)


def _retocada(tmp_path: Path, cambio) -> Path:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        libro = openpyxl.load_workbook(PLANILLA)
    cambio(libro["DCP3 BDD"])
    p = tmp_path / "dressing.xlsx"
    libro.save(p)
    return p


def _fila(ws, fecha: datetime.datetime, categoria: str, establecimiento: str) -> int:
    for fila in ws.iter_rows(min_row=8):
        if fila[1].value == fecha and fila[6].value == categoria and fila[7].value == establecimiento:
            return fila[0].row
    raise AssertionError((fecha, categoria, establecimiento))


def _por_clave(filas: list[dict], semana: str, categoria: str, establecimiento: str) -> dict:
    return next(
        f
        for f in filas
        if f["semana"] == semana and f["categoria"] == categoria and f["establecimiento"] == establecimiento
    )


def test_lee_el_recorte_con_las_dos_categorias_y_seis_semanas(filas):
    assert (len(filas), filas[0]["semana"], filas[-1]["semana"]) == (237, "2026-10-31", "2026-12-05")
    assert {f["categoria"] for f in filas} == {"Novillos", "Vacas"}
    assert len({f["semana"] for f in filas}) == 6
    assert list(filas[0]) == list(SALIDA)


def test_el_ultimo_total_trae_dressing_y_rendimiento_de_la_fuente(filas):
    f = _por_clave(filas, "2026-12-05", "Novillos", "TOTAL")
    assert f["cabezas"] == TOTAL_NOVILLOS
    assert f["rendimiento_3ra"] == pytest.approx(0.5994271047021958)
    assert f["rendimiento_4ta"] == pytest.approx(0.5526189061096594)
    assert f["dressing"] == pytest.approx(-0.07808822494903944)
    assert f["peso_en_pie"] == pytest.approx(551.8645133551889)


def test_dressing_es_la_brecha_negativa_entre_rendimiento_4ta_y_3ra_y_no_el_porcentaje(filas):
    f = _por_clave(filas, "2026-12-05", "Novillos", "TOTAL")
    assert f["dressing"] == pytest.approx(f["rendimiento_4ta"] / f["rendimiento_3ra"] - 1, abs=1e-12)
    assert all(x["dressing"] < 0 for x in filas)
    # En las filas con rendimiento redondeado a 3 decimales la brecha coincide solo dentro del redondeo.
    for x in filas:
        if None not in (x["rendimiento_3ra"], x["rendimiento_4ta"], x["dressing"]):
            assert abs(x["dressing"] - (x["rendimiento_4ta"] / x["rendimiento_3ra"] - 1)) < 0.002


def test_la_semana_sale_de_fin_y_no_de_ini_ni_de_las_columnas_derivadas(tmp_path):
    def romper(h):
        r = _fila(h, FIN, "Novillos", "TOTAL")
        h.cell(row=r, column=1).value = "|"
        h.cell(row=r, column=3).value = 999
        h.cell(row=r, column=4).value = 1900
        h.cell(row=r, column=5).value = 0
        h.cell(row=r, column=6).value = 0

    f = _por_clave(leer(_retocada(tmp_path, romper)), "2026-12-05", "Novillos", "TOTAL")
    assert f["semana"] == "2026-12-05"


def test_total_y_Total_se_normalizan_a_TOTAL(filas, tmp_path):
    # El recorte conserva las cuatro filas que en la fuente dicen «Total» (dos semanas x dos categorías).
    h = openpyxl.load_workbook(PLANILLA, data_only=True)["DCP3 BDD"]
    assert sum(1 for r in h.iter_rows(min_row=8, values_only=True) if r[7] == "Total") == 4
    assert _por_clave(filas, "2026-10-31", "Vacas", "TOTAL")["cabezas"] == 11224

    def minuscula(h):
        r = _fila(h, FIN, "Vacas", "TOTAL")
        h.cell(row=r, column=8).value = "total"

    assert _por_clave(leer(_retocada(tmp_path, minuscula)), "2026-12-05", "Vacas", "TOTAL")["cabezas"] == 14403


def test_una_fila_exactamente_repetida_se_descarta_y_se_cuenta(tmp_path):
    def repetir(h):
        vals = [c.value for c in h[_fila(h, FIN, "Vacas", "TOTAL")]]
        h.append(vals)

    p = _retocada(tmp_path, repetir)
    assert len(leer(p)) == 237
    assert resumen(p)["duplicadas"] == 1


def test_una_clave_repetida_con_valores_distintos_conserva_las_dos_filas(tmp_path):
    def repetir(h):
        r = _fila(h, FIN, "Vacas", "TOTAL")
        vals = [c.value for c in h[r]]
        vals[8] = 14404
        h.append(vals)

    p = _retocada(tmp_path, repetir)
    repetidas = [f for f in leer(p) if f["semana"] == "2026-12-05" and f["establecimiento"] == "TOTAL"]
    assert len(repetidas) == 3 and {f["cabezas"] for f in repetidas if f["categoria"] == "Vacas"} == {14403, 14404}
    assert resumen(p)["repetidas"] == 1


def test_rendimiento_y_dressing_quedan_sin_rango_y_los_extremos_los_muestran(tmp_path):
    def imposible(h):
        r = _fila(h, FIN, "Novillos", "TOTAL")
        h.cell(row=r, column=13).value = 552
        h.cell(row=r, column=14).value = 333
        h.cell(row=r, column=15).value = 306

    p = _retocada(tmp_path, imposible)
    f = _por_clave(leer(p), "2026-12-05", "Novillos", "TOTAL")
    assert (f["rendimiento_3ra"], f["rendimiento_4ta"], f["dressing"]) == (552.0, 333.0, 306.0)
    e = resumen(p)["extremos"]
    assert e["rendimiento_3ra"]["max"] == 552.0
    assert e["rendimiento_4ta"]["max"] == 333.0
    assert e["dressing"]["max"] == 306.0


def test_un_rendimiento_en_texto_se_rechaza(tmp_path):
    def romper(h):
        h.cell(row=_fila(h, FIN, "Novillos", "TOTAL"), column=15).value = "mucho"

    with pytest.raises(InacDressingInvalido, match="dressing 'mucho' no es un número"):
        leer(_retocada(tmp_path, romper))


def test_un_vacio_es_none_y_no_cero(tmp_path):
    def vaciar(h):
        r = _fila(h, FIN, "Novillos", "TOTAL")
        h.cell(row=r, column=10).value = None

    f = _por_clave(leer(_retocada(tmp_path, vaciar)), "2026-12-05", "Novillos", "TOTAL")
    assert f["peso_en_pie"] is None and f["cabezas"] == TOTAL_NOVILLOS


def test_una_fila_vacia_se_salta_y_se_cuenta(tmp_path):
    def vaciar(h):
        h.append([""] * 15)

    p = _retocada(tmp_path, vaciar)
    assert len(leer(p)) == 237
    assert resumen(p)["vacias"] == 1


def test_una_categoria_nueva_se_rechaza(tmp_path):
    def cambiar(h):
        h.cell(row=_fila(h, FIN, "Novillos", "TOTAL"), column=7).value = "Bueyes"

    with pytest.raises(InacDressingInvalido, match="no es una de \\['Novillos', 'Vacas'\\]: cambió el dominio"):
        leer(_retocada(tmp_path, cambiar))


def test_un_establecimiento_vacio_se_rechaza(tmp_path):
    def vaciar(h):
        h.cell(row=_fila(h, FIN, "Novillos", "TOTAL"), column=8).value = ""

    with pytest.raises(InacDressingInvalido, match="el establecimiento está vacío"):
        leer(_retocada(tmp_path, vaciar))


@pytest.mark.parametrize("valor", [0, -1, 1.5, "muchas"])
def test_una_cabezas_imposible_o_en_texto_se_rechaza(tmp_path, valor):
    def cambiar(h):
        h.cell(row=_fila(h, FIN, "Novillos", "TOTAL"), column=9).value = valor

    with pytest.raises(InacDressingInvalido, match="no es (un número|una cantidad entera entre 0 y 10000000)"):
        leer(_retocada(tmp_path, cambiar))


@pytest.mark.parametrize("valor", [0, -1, 2000, "pesado"])
def test_un_peso_imposible_o_en_texto_se_rechaza(tmp_path, valor):
    def cambiar(h):
        h.cell(row=_fila(h, FIN, "Novillos", "TOTAL"), column=10).value = valor

    with pytest.raises(InacDressingInvalido, match="no es (un número|un peso entre 0 y 2000 kg)"):
        leer(_retocada(tmp_path, cambiar))


def test_un_fin_que_no_es_sabado_se_rechaza(tmp_path):
    def cambiar(h):
        h.cell(row=_fila(h, FIN, "Novillos", "TOTAL"), column=2).value = datetime.datetime(2026, 12, 7)

    with pytest.raises(InacDressingInvalido, match="no es sábado"):
        leer(_retocada(tmp_path, cambiar))


def test_un_fin_en_texto_se_rechaza(tmp_path):
    def cambiar(h):
        h.cell(row=_fila(h, FIN, "Novillos", "TOTAL"), column=2).value = "|"

    with pytest.raises(InacDressingInvalido, match="la fecha de fin '\\|' no es una fecha"):
        leer(_retocada(tmp_path, cambiar))


def test_un_fin_anterior_al_inicio_de_la_serie_se_rechaza(tmp_path):
    def cambiar(h):
        h.cell(row=_fila(h, FIN, "Novillos", "TOTAL"), column=2).value = datetime.datetime(2013, 9, 21)

    with pytest.raises(InacDressingInvalido, match="anterior al inicio de la serie"):
        leer(_retocada(tmp_path, cambiar))


def test_una_columna_renombrada_rechaza_la_planilla(tmp_path):
    def cambiar(h):
        h.cell(row=7, column=12).value = "Peso 4ta"

    with pytest.raises(InacDressingInvalido, match="la planilla cambió de forma"):
        leer(_retocada(tmp_path, cambiar))


def test_una_hoja_sin_dcp3_se_rechaza(tmp_path):
    p = tmp_path / "sin_hoja.xlsx"
    libro = openpyxl.Workbook()
    libro.active.title = "Grafico"
    libro.save(p)
    with pytest.raises(InacDressingInvalido, match="no tiene la hoja `DCP3 BDD`"):
        leer(p)


def test_algo_que_no_es_una_planilla_se_rechaza(tmp_path):
    p = tmp_path / "x.xlsx"
    p.write_text("<html>Error</html>", encoding="utf-8")
    with pytest.raises(InacDressingInvalido, match="no es un XLSX"):
        leer(p)


def test_menos_de_cuatro_semanas_se_rechaza(tmp_path):
    def recortar(h):
        h.delete_rows(8 + 2 * 45, h.max_row)  # deja menos filas que cuatro semanas

    with pytest.raises(InacDressingInvalido, match="no es la serie semanal de faena"):
        leer(_retocada(tmp_path, recortar))


def test_resumen_cuenta_semanas_totales_y_extremos(tmp_path):
    s = resumen(PLANILLA)
    assert (s["filas"], s["semanas"], s["totales"], s["categorias"]) == (237, 6, 12, ["Novillos", "Vacas"])
    assert (s["desde"], s["hasta"]) == ("2026-10-31", "2026-12-05")
    assert s["establecimientos"] == 21 and s["sin_total"] == []
    assert s["extremos"]["cabezas"]["max"] == 22859
    assert s["extremos"]["dressing"]["min"] == pytest.approx(-0.095)


def test_un_total_ausente_se_lista_sin_inventarlo(tmp_path):
    def borrar_total(h):
        h.delete_rows(_fila(h, FIN, "Vacas", "TOTAL"))

    s = resumen(_retocada(tmp_path, borrar_total))
    assert s["sin_total"] == [{"semana": "2026-12-05", "categoria": "Vacas"}]
    assert not any(
        f["semana"] == "2026-12-05" and f["categoria"] == "Vacas" and f["establecimiento"] == "TOTAL"
        for f in leer(_retocada(tmp_path, borrar_total))
    )


def test_la_url_vigente_sale_de_la_pagina_de_faena(monkeypatch):
    html = (
        '<a href="https://www.inac.uy/innovaportal/file/99999/1/serie-semanal-de-dressing.xlsx">x</a>'
        '<a href="https://www.inac.uy/innovaportal/file/11998/1/evolucion-semanal-de-faena.xlsx">y</a>'
    )
    monkeypatch.setattr(inac_dressing_semanal.red, "pedir", lambda url: html.encode())
    assert url_vigente() == "https://www.inac.uy/innovaportal/file/99999/1/serie-semanal-de-dressing.xlsx"


def test_sin_pagina_se_usa_la_ultima_url_conocida(monkeypatch):
    def cae(url):
        raise OSError("sin red")

    monkeypatch.setattr(inac_dressing_semanal.red, "pedir", cae)
    assert url_vigente() == inac_dressing_semanal.URL_RESPALDO


def test_cero_enlaces_se_rechaza(monkeypatch):
    monkeypatch.setattr(inac_dressing_semanal.red, "pedir", lambda url: b"<p>nada</p>")
    with pytest.raises(InacDressingInvalido, match="0 enlaces"):
        url_vigente()


def test_las_columnas_declaradas_son_quince_y_la_salida_diez():
    assert len(COLUMNAS) == 15 and len(SALIDA) == 10


def test_el_sello_cita_el_archivo():
    s = sello(PLANILLA, filas=leer(PLANILLA), url=inac_dressing_semanal.URL)
    assert s["filas"] == 237 and len(s["sha256"]) == 64 and s["bytes"] == PLANILLA.stat().st_size
    assert s["licencia"] is None and "INAC" in s["fuente"]


def test_verificar_fuente_devuelve_la_forma(monkeypatch, tmp_path):
    monkeypatch.setattr(inac_dressing_semanal, "descargar", lambda destino: PLANILLA)
    assert inac_dressing_semanal.verificar_fuente(tmp_path) == {
        "ruta": PLANILLA,
        "filas": 237,
        "columnas": list(SALIDA),
    }


def test_la_linea_de_comandos(capsys):
    assert main(["ver", str(PLANILLA), "2026-12-05", "2026-12-05"]) == 0
    salida = capsys.readouterr().out
    assert "2026-12-05 Novillos TOTAL 18607" in salida
    assert "2026-12-05 Vacas TOTAL 14403" in salida
    assert main(["resumen", str(PLANILLA)]) == 0
    assert "claves repetidas" in capsys.readouterr().out
    assert main(["ver", "no_existe.xlsx", "2026-01-01", "2026-12-31"]) == 1


@pytest.mark.red
def test_archivo_real_semanal(tmp_path):
    """Medido el 24/12/2026: 3.449.100 bytes, 32.026 filas (32.024 únicas), 689 semanas.

    Se reescribe semanalmente en la misma URL: se mira la forma y las fechas mínimas, no el sha.
    """
    ruta = inac_dressing_semanal.descargar(tmp_path / "dressing.xlsx")
    assert ruta.stat().st_size > 3_000_000
    filas = leer(ruta)
    assert len(filas) > 30_000
    assert list(filas[0]) == list(SALIDA)
    assert {f["categoria"] for f in filas} == {"Novillos", "Vacas"}
    assert filas[0]["semana"] <= "2013-09-30"
    assert filas[-1]["semana"] >= "2026-11-28"
    assert all(datetime.date.fromisoformat(f["semana"]).weekday() == 5 for f in filas)
    s = resumen(ruta)
    assert s["semanas"] > 680 and s["totales"] > 1300


def test_un_xlsx_danado_se_rechaza_caiga_donde_caiga_el_dano(tmp_path):
    """Escapaban `zlib.error` y `ParseError`: 144 de 300 variantes, medido el 2026-12-26."""
    pytest.importorskip("openpyxl")
    sano = (Path(__file__).parent / "fixtures" / "inac_dressing_semanal_recorte.xlsx").read_bytes()
    azar = random.Random(1)
    ruta = tmp_path / "danado.xlsx"
    rechazados = 0
    for _ in range(40):
        roto = bytearray(sano)
        for _ in range(40):
            roto[azar.randrange(4, len(roto))] = azar.randrange(256)
        ruta.write_bytes(roto)
        try:
            inac_dressing_semanal.leer(ruta)
        except inac_dressing_semanal.InacDressingInvalido:
            rechazados += 1
    assert rechazados > 30
