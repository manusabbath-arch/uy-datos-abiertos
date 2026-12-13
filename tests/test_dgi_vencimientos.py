"""`uydatos.dgi_vencimientos`: el calendario general 2026 de la DGI, con el bloque real de la página (09/12/2026)."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from uydatos import feriados
from uydatos.dgi_vencimientos import VencimientosInvalido, leer, main

PAGINA = Path(__file__).parent / "fixtures" / "dgi_vencimientos.html"


@pytest.fixture(scope="module")
def calendario() -> dict:
    return leer(PAGINA)


def _seccion(calendario: dict, ordinal: int) -> dict:
    return next(s for s in calendario["secciones"] if s["ordinal"] == ordinal)


def _celda(calendario: dict, ordinal: int, mes: int, etiqueta: str | None = None, tabla: int = 0) -> dict:
    t = _seccion(calendario, ordinal)["tablas"][tabla]
    fila = next(f for f in t["filas"] if etiqueta is None or f["etiqueta"] == etiqueta)
    return next(c for c in fila["celdas"] if c["mes"] == mes)


def _con(tmp_path: Path, viejo: str, nuevo: str) -> Path:
    texto = PAGINA.read_text(encoding="utf-8")
    assert viejo in texto, viejo
    p = tmp_path / "venc.html"
    p.write_text(texto.replace(viejo, nuevo, 1), encoding="utf-8")
    return p


def test_trae_el_anio_los_28_ordinales_y_las_23_tablas(calendario):
    assert calendario["anio"] == 2026
    assert [s["ordinal"] for s in calendario["secciones"]] == list(range(1, 29))
    assert sum(len(s["tablas"]) for s in calendario["secciones"]) == 23


def test_cede_y_no_cede_de_diciembre_dan_distinto_dia(calendario):
    assert _celda(calendario, 2, 12, "TODOS")["fecha"] == "2026-12-22"
    assert _celda(calendario, 3, 12, "TODOS")["fecha"] == "2026-12-28"


def test_el_mes_sale_de_la_posicion_de_la_cabecera_y_no_del_rotulo_de_la_celda(calendario):
    """En CEDE el `data-title` de enero dice «Dígitos»: leerlo pondría cada fecha un mes antes."""
    assert 'data-title="Dígitos">22</td><td data-title="E">23' in PAGINA.read_text(encoding="utf-8")
    cede = [c["fecha"] for c in _seccion(calendario, 2)["tablas"][0]["filas"][0]["celdas"]]
    assert cede[0] == "2026-01-22" and cede[1] == "2026-02-23" and cede[-1] == "2026-12-22"
    assert [date.fromisoformat(f).month for f in cede] == list(range(1, 13))


def test_una_fecha_con_asterisco_trae_la_resolucion_de_su_propio_ordinal(calendario):
    assert _celda(calendario, 2, 4, "TODOS")["resolucion"] == "956/2026"
    assert _celda(calendario, 2, 5, "TODOS")["resolucion"] == "1168/2026"
    assert _celda(calendario, 3, 2, "TODOS")["resolucion"] == "631/2026"  # el (*) de NO CEDE no es el de CEDE
    assert _celda(calendario, 3, 7, "TODOS")["resolucion"] == "1721/2026"
    assert _celda(calendario, 2, 1, "TODOS")["resolucion"] is None


def test_la_fecha_con_asterisco_conserva_el_texto_tal_como_lo_publica(calendario):
    c = _celda(calendario, 2, 4, "TODOS")
    assert (c["texto"], c["fecha"]) == ("23(*)", "2026-04-23")


def test_el_iva_minimo_trae_periodo_y_fecha_por_separado(calendario):
    filas = _seccion(calendario, 4)["tablas"][0]["filas"]
    assert [(f["etiqueta"], f["celdas"][0]["fecha"]) for f in filas[:2]] == [
        ("Diciembre 2025", "2026-01-20"),
        ("Enero 2026", "2026-02-20"),
    ]
    assert len(filas) == 12 and filas[1]["celdas"][0]["mes"] is None


def test_un_rango_no_se_convierte_en_una_fecha(calendario):
    c = _seccion(calendario, 16)["tablas"][0]["filas"][0]["celdas"][0]
    assert (c["texto"], c["fecha"]) == ("15 de abril al 31 de agosto", None)
    cuota = _seccion(calendario, 26)["tablas"][-1]["filas"][0]["celdas"][0]
    assert cuota["fecha"] is None and cuota["texto"].startswith("Entre el 2 de enero")


def test_una_fecha_con_dia_mes_y_anio_se_lee_completa(calendario):
    assert _seccion(calendario, 8)["tablas"][0]["filas"][0]["celdas"][0]["fecha"] == "2026-05-14"
    assert _seccion(calendario, 16)["tablas"][2]["filas"][0]["celdas"][0]["fecha"] == "2026-08-31"  # 31/8/2026


def test_ninguna_fecha_cae_en_fin_de_semana_ni_en_feriado(calendario):
    """El control que valida la lectura por posición: 181 fechas, todas en día hábil."""
    fechas = [
        date.fromisoformat(c["fecha"])
        for s in calendario["secciones"]
        for t in s["tablas"]
        for f in t["filas"]
        for c in f["celdas"]
        if c["fecha"]
    ]
    assert len(fechas) == 181
    assert [f for f in fechas if f.weekday() >= 5 or feriados.feriados_de(f)] == []


def test_una_marca_sin_nota_se_rechaza(tmp_path):
    p = _con(tmp_path, "<p>(*) <a", "<p>(****) <a")  # la nota del ordinal 1 cambia de marca: `23(*)` queda sin nota
    with pytest.raises(VencimientosInvalido, match="no tiene nota al pie"):
        leer(p)


def test_una_cabecera_que_no_son_los_doce_meses_en_orden_no_se_interpreta_como_mensual(tmp_path):
    """Sin la secuencia exacta no hay mes por columna: las celdas quedan con su texto y sin fecha."""
    p = _con(tmp_path, '<th scope="col">F</th><th scope="col">M</th>', '<th scope="col">M</th><th scope="col">F</th>')
    tabla = leer(p)["secciones"][0]["tablas"][0]
    assert tabla["mensual"] is False
    assert all(c["fecha"] is None for f in tabla["filas"] for c in f["celdas"])


def test_una_fila_mensual_con_una_celda_de_menos_se_rechaza(tmp_path):
    p = _con(tmp_path, '<td data-title="D">22</td>', "")
    with pytest.raises(VencimientosInvalido, match="celdas bajo una cabecera"):
        leer(p)


def test_una_fecha_que_no_existe_se_rechaza(tmp_path):
    p = _con(
        tmp_path,
        '<td data-title="F">23</td><td data-title="M">23</td>',
        '<td data-title="F">31</td><td data-title="M">23</td>',
    )
    with pytest.raises(VencimientosInvalido, match="no es una fecha que exista"):
        leer(p)


def test_una_pagina_que_no_es_el_calendario_se_rechaza(tmp_path):
    p = tmp_path / "otra.html"
    p.write_text("<html><body><h3>Contacto</h3></body></html>", encoding="utf-8")
    with pytest.raises(VencimientosInvalido, match="Vencimientos AAAA"):
        leer(p)


def test_un_archivo_que_no_es_utf8_se_rechaza(tmp_path):
    p = tmp_path / "latin.html"
    p.write_bytes("<h3>Vencimientos 2026</h3> a\xf1o".encode("latin-1"))
    with pytest.raises(VencimientosInvalido, match="no es UTF-8"):
        leer(p)


def test_la_linea_de_comandos_lista_un_ordinal(capsys):
    assert main(["ver", str(PAGINA), "3"]) == 0
    salida = capsys.readouterr().out
    assert "2026-12-28" in salida and "[631/2026]" in salida


def test_la_linea_de_comandos_rechaza_con_motivo(tmp_path, capsys):
    p = tmp_path / "otra.html"
    p.write_text("<html></html>", encoding="utf-8")
    assert main(["ver", str(p)]) == 1
    assert "rechazado" in capsys.readouterr().err


def test_cada_tabla_trae_el_parrafo_que_dice_a_quien_aplica(calendario):
    """Ordinal 18: dos cuadros con fechas distintas; el segundo es de las instituciones de asistencia médica."""
    general, medicas = _seccion(calendario, 18)["tablas"][:2]
    assert "Asistencia Médica" not in (general["contexto"] or "")
    assert "Asistencia Médica" in medicas["contexto"]
    assert general["filas"][0]["celdas"][0]["fecha"] != medicas["filas"][0]["celdas"][0]["fecha"]


def test_ver_imprime_el_contexto_y_los_plazos_escritos_en_parrafos(capsys):
    assert main(["ver", str(PAGINA), "18"]) == 0
    assert "Asistencia Médica" in capsys.readouterr().out
    assert main(["ver", str(PAGINA), "9"]) == 0
    assert "15 de setiembre de 2026" in capsys.readouterr().out


def test_ver_imprime_el_titulo_de_cada_tabla_antes_de_sus_filas(capsys):
    """Ordinal 16: IASS e IRPF tienen períodos distintos y las dos filas se llaman «Todos»."""
    assert main(["ver", str(PAGINA), "16"]) == 0
    salida = capsys.readouterr().out
    assert salida.index("Contribuyentes de IASS:") < salida.index("Contribuyentes de IRPF:")
    assert "15 de abril al 31 de agosto" in salida
