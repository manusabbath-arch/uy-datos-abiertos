"""`uydatos.bps_valores`: valores históricos del BPS, con los fragmentos reales del 09/12/2026."""

from __future__ import annotations

import gzip
from pathlib import Path

import pytest

from uydatos import bps_valores, impo_valores
from uydatos.bps_valores import BpsInvalido, descargar, leer, main

FIXTURES = Path(__file__).parent / "fixtures"


def _f(nombre: str) -> Path:
    return FIXTURES / nombre


def _valores(d: dict) -> dict[str, float]:
    return {f["vigencia"]: f["valor"] for f in d["filas"]}


def test_el_salario_minimo_de_todos_los_anios_trae_59_vigencias_desde_1992():
    d = leer(_f("bps_21_todos.html"), 21)
    assert (d["nombre"], d["anio"], len(d["filas"])) == ("Salario mínimo nacional", 0, 59)
    assert d["filas"][0] == {"vigencia": "1992-01", "valor": 230000.0, "moneda": "N$"}
    assert d["filas"][-1] == {"vigencia": "2026-07", "valor": 25383.0, "moneda": "$"}
    assert _valores(d)["2026-01"] == 24572.0


def test_las_vigencias_salen_de_menor_a_mayor_aunque_la_fuente_las_publica_al_reves():
    meses = [f["vigencia"] for f in leer(_f("bps_21_todos.html"), 21)["filas"]]
    assert meses == sorted(meses)


def test_la_bpc_de_2026_es_6864():
    d = leer(_f("bps_20_2026.html"), 20, 2026)
    assert d["filas"] == [{"vigencia": "2026-01", "valor": 6864.0, "moneda": "$"}]


def test_un_anio_sin_datos_se_rechaza_porque_la_fuente_devuelve_la_tabla_actual():
    """Salario mínimo de 1991: la respuesta es la de 2026 y dice tener seleccionado 2026."""
    with pytest.raises(BpsInvalido, match="se pidió el año 1991 y la respuesta es la del 2026"):
        leer(_f("bps_21_1991.html"), 21, 1991)


def test_una_respuesta_de_otro_indicador_se_rechaza():
    with pytest.raises(BpsInvalido, match="se pidió el indicador 20 y la respuesta es el 21"):
        leer(_f("bps_21_2026.html"), 20, 2026)


def test_antes_de_1993_los_valores_estan_en_nuevos_pesos_y_no_se_convierten():
    d = leer(_f("bps_21_1993.html"), 21, 1993)
    assert [(f["vigencia"], f["moneda"], f["valor"]) for f in d["filas"]] == [
        ("1993-01", "N$", 308000.0),
        ("1993-05", "$", 332.5),
        ("1993-09", "$", 365.0),
    ]


def test_el_servidor_responde_gzip_y_el_lector_lo_descomprime(tmp_path):
    plano = _f("bps_21_2026.html").read_bytes()
    p = tmp_path / "gz.html"
    p.write_bytes(gzip.compress(plano))
    assert leer(p, 21, 2026) == leer(_f("bps_21_2026.html"), 21, 2026)


def test_un_gzip_roto_se_rechaza(tmp_path):
    p = tmp_path / "roto.html"
    p.write_bytes(b"\x1f\x8b\x08\x00" + b"basura")
    with pytest.raises(BpsInvalido, match="gzip roto"):
        leer(p, 21, 2026)


def test_una_pagina_de_error_se_rechaza_con_motivo(tmp_path):
    p = tmp_path / "error.html"
    p.write_text("<html><body>Error 500</body></html>", encoding="utf-8")
    with pytest.raises(BpsInvalido, match="no trae el selector `valores`"):
        leer(p, 21, 2026)


def test_un_indicador_que_no_esta_declarado_se_rechaza():
    with pytest.raises(BpsInvalido, match="indicador 8"):
        leer(_f("bps_21_2026.html"), 8, 2026)


@pytest.mark.parametrize(
    "viejo, nuevo, motivo",
    [
        ("Julio/2026", "Julio de 2026", "no es «Mes/AAAA»"),
        ("Julio/2026", "Enero/2026", "aparece dos veces"),
        ("$ 25.383,00", "25.383 pesos", "no es un número en formato uruguayo"),
        ("$ 25.383,00", "$ 0,00", "no es positivo"),
        ("Enero/2026", "Enero/2025", "no es del año pedido"),
    ],
)
def test_una_fila_rara_se_rechaza(tmp_path, viejo, nuevo, motivo):
    texto = _f("bps_21_2026.html").read_text(encoding="utf-8")
    assert viejo in texto
    p = tmp_path / "raro.html"
    p.write_text(texto.replace(viejo, nuevo, 1), encoding="utf-8")
    with pytest.raises(BpsInvalido, match=motivo):
        leer(p, 21, 2026)


def test_una_tabla_vacia_se_rechaza(tmp_path):
    texto = _f("bps_21_2026.html").read_text(encoding="utf-8")
    sin_filas = texto[: texto.index("<tr><td")] + "</table></div></span>"
    p = tmp_path / "vacia.html"
    p.write_text(sin_filas, encoding="utf-8")
    with pytest.raises(BpsInvalido, match="ninguna fila"):
        leer(p, 21, 2026)


def test_la_ur_del_bps_coincide_con_la_de_impo_en_2026_y_difiere_en_enero_de_1993():
    bps = _valores(leer(_f("bps_9_todos.html"), 9))
    impo = {f["mes"]: f["ur"] for f in impo_valores.leer(_f("impo_valores.html"))["filas"] if f.get("ur")}
    for mes in (f"2026-{m:02d}" for m in range(1, 12)):
        assert bps[mes] == impo[mes], mes
    assert (bps["1993-01"], impo["1993-01"]) == (36544.49, 36544.39)  # la fuente no dice cuál vale
    assert "2026-12" in bps and "2026-12" not in impo  # diciembre está en el BPS antes que en IMPO


def test_la_descarga_manda_el_indicador_y_el_anio_por_post(monkeypatch, tmp_path):
    pedidos = []

    def falso(url, *, datos=None, cabeceras=None, timeout=None):
        pedidos.append((url, datos, cabeceras))
        return _f("bps_20_todos.html").read_bytes()

    monkeypatch.setattr(bps_valores.red, "pedir", falso)
    ruta = descargar(20, tmp_path / "sub" / "bpc.html")
    assert ruta.exists()
    assert pedidos[0][0] == bps_valores.URL
    assert pedidos[0][1] == b"cmdaction=getValoresHistoricos&id=20&anio=0&incluirsuspendidos=0"
    assert pedidos[0][2] == {"Content-Type": "application/x-www-form-urlencoded"}


def test_no_se_descarga_un_indicador_no_declarado(tmp_path):
    with pytest.raises(BpsInvalido, match="indicador 8"):
        descargar(8, tmp_path / "x.html")


def test_la_linea_de_comandos_lista_las_ultimas_vigencias(capsys):
    assert main(["ver", "21", str(_f("bps_21_todos.html"))]) == 0
    salida = capsys.readouterr().out
    assert "# Salario mínimo nacional: 59 vigencias, 1992-01 a 2026-07" in salida and "2026-07 $ 25383.0" in salida


def test_la_linea_de_comandos_rechaza_con_motivo(capsys):
    assert main(["ver", "21", str(_f("bps_21_1991.html")), "--anio", "1991"]) == 1
    assert "rechazado" in capsys.readouterr().err


def test_una_fila_con_otro_espaciado_no_se_pierde_en_silencio(tmp_path):
    texto = _f("bps_21_2026.html").read_text(encoding="utf-8")
    separado = texto.replace('</td><td class="celda-numero">', '</td>\n   <td class="celda-numero">')
    assert separado != texto
    p = tmp_path / "espaciado.html"
    p.write_text(separado, encoding="utf-8")
    assert leer(p, 21, 2026) == leer(_f("bps_21_2026.html"), 21, 2026)  # las dos filas, no solo una


def test_una_fila_que_no_se_puede_leer_rechaza_la_respuesta_en_lugar_de_omitirla(tmp_path):
    texto = _f("bps_21_2026.html").read_text(encoding="utf-8")
    roto = texto.replace('<td class="celda-numero">$ 25.383,00', '<td class="otra-clase">$ 25.383,00', 1)
    assert roto != texto
    p = tmp_path / "roto.html"
    p.write_text(roto, encoding="utf-8")
    with pytest.raises(BpsInvalido, match="2 filas de datos y solo 1 se pueden leer"):
        leer(p, 21, 2026)


def test_la_unidad_indexada_no_se_soporta_porque_publica_vigencias_diarias(tmp_path):
    assert 31 not in bps_valores.INDICADORES
    with pytest.raises(BpsInvalido, match="indicador 31"):
        descargar(31, tmp_path / "ui.html")


def test_un_gzip_con_un_bloque_deflate_roto_se_rechaza_en_lugar_de_escapar_con_zlib_error(tmp_path):
    comprimido = bytearray(gzip.compress(b"<html>" + b"x" * 400 + b"</html>"))
    for i in range(14, 24):
        comprimido[i] ^= 0xFF  # rompe el flujo de DEFLATE, no la cabecera
    p = tmp_path / "roto.html"
    p.write_bytes(bytes(comprimido))
    with pytest.raises(BpsInvalido, match="gzip roto"):
        leer(p, 21, 2026)
