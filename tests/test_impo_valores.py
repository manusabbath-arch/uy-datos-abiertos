"""`uydatos.impo_valores`: la UR, la URA y el CRA de IMPO, con diez tablas reales de la página (09/12/2026).

El fixture conserva las tablas de 2026, 2020, 2016, 2015, 2014, 1993, 1991, 1980, 1975 y 1974: las que
trajeron las trampas (celdas sin cerrar, typos, `N$`, dos decretos en una celda, el CRA de 1974).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from uydatos import impo_valores, ine_ipc
from uydatos.impo_valores import ImpoInvalido, leer, main

FIXTURES = Path(__file__).parent / "fixtures"
PAGINA = FIXTURES / "impo_valores.html"


@pytest.fixture(scope="module")
def datos() -> dict:
    return leer(PAGINA)


def _fila(datos: dict, mes: str) -> dict:
    return next(f for f in datos["filas"] if f["mes"] == mes)


def _con(tmp_path: Path, cambios: list[tuple[bytes, bytes]]) -> Path:
    crudo = PAGINA.read_bytes()
    for viejo, nuevo in cambios:
        assert viejo in crudo, viejo
        crudo = crudo.replace(viejo, nuevo, 1)
    p = tmp_path / "valores.html"
    p.write_bytes(crudo)
    return p


def test_trae_las_diez_tablas_y_el_mes_sin_publicar(datos):
    assert datos["tablas"] == 10
    assert datos["sin_publicar"] == ["2026-12"]  # la fila existe pero la fuente la deja vacía
    assert all(f["mes"] != "2026-12" for f in datos["filas"])
    assert [f["mes"] for f in datos["filas"]] == sorted(f["mes"] for f in datos["filas"])


def test_noviembre_de_2026_tiene_la_ur_y_el_cra_pero_no_la_ura(datos):
    f = _fila(datos, "2026-11")
    assert (f["ur"], f["ur_moneda"], f["cra"]) == (1948.97, "$", 1.0487)
    assert f["ura"] is None and f["ura_moneda"] is None  # una celda con solo «$» no es un cero
    assert (f["decreto_ur"], f["decreto_ura"]) == (["299/026"], [])


def test_la_ur_de_noviembre_es_la_que_publica_el_bcu(datos):
    """Dos fuentes, mismo número: IMPO y el web service del BCU (9900), noviembre de 2026."""
    from uydatos import bcu

    serie = bcu.leer_crudo(FIXTURES / "bcu_9900_2026-11.xml", 9900)
    assert set(serie.values()) == {_fila(datos, "2026-11")["ur"]}


@pytest.mark.parametrize(
    "mes, esperado",
    [
        ("2016-06", {"ur": 905.96, "ura": 905.54, "cra": 1.11, "decreto_ur": ["193/016"], "decreto_ura": ["260/016"]}),
        (
            "2015-10",
            {"ur": 830.72, "ura": 831.33, "cra": 1.0914, "decreto_ur": ["288/015"], "decreto_ura": ["313/015"]},
        ),
        (
            "2014-04",
            {"ur": 725.37, "ura": 724.36, "cra": 1.0973, "decreto_ur": ["108/014"], "decreto_ura": ["146/014"]},
        ),
    ],
)
def test_una_celda_sin_cerrar_no_corre_las_columnas(datos, mes, esperado):
    """Tres filas de la página no cierran un `</td>`: contar cierres pondría la UR en el lugar de la URA."""
    f = _fila(datos, mes)
    assert {k: f[k] for k in esperado} == esperado
    assert datos["celdas_sin_cerrar"] == 3


def test_1974_tiene_dos_cra_y_no_se_mezclan_con_el_de_los_demas_anios(datos):
    f = _fila(datos, "1974-09")
    assert (f["cra_industria_comercio"], f["cra_casa_habitacion"]) == (1.7995, 1.6396)
    assert "cra" not in f
    assert (f["ur"], f["ura"]) == (7558.0, None)
    assert _fila(datos, "1974-08")["cra_industria_comercio"] is None
    assert min(f["mes"] for f in datos["filas"]) == "1974-08"


def test_antes_de_1993_los_valores_estan_en_nuevos_pesos_y_no_se_convierten(datos):
    assert (_fila(datos, "1993-01")["ur"], _fila(datos, "1993-01")["ur_moneda"]) == (36544.39, "N$")
    assert (_fila(datos, "1993-03")["ur"], _fila(datos, "1993-03")["ur_moneda"]) == (42.37, "$")
    assert {_fila(datos, f"1975-{m:02d}")["ur_moneda"] for m in (1, 12)} == {"$", "N$"}  # el cambio es a mitad de 1975


def test_los_typos_de_la_fuente_salen_none_y_se_listan_con_el_texto_crudo(datos):
    assert datos["anomalias"] == [
        {"mes": "2020-01", "campo": "ura", "crudo": "$ 1,198,81"},
        {"mes": "2020-02", "campo": "ur", "crudo": "$ 1,199,07"},
        {"mes": "1991-01", "campo": "ura", "crudo": "N$ 11.313.98"},
        {"mes": "1991-10", "campo": "ur", "crudo": "N$ 19.116.90"},
        {"mes": "1980-04", "campo": "cra", "crudo": "1,8370 1,6793 (1)"},
    ]
    assert _fila(datos, "2020-01")["ura"] is None
    assert _fila(datos, "2020-01")["ur"] == 1198.78  # lo que está bien en la misma fila se conserva


def test_una_celda_puede_traer_dos_decretos(datos):
    assert _fila(datos, "1980-04")["decreto_ur"] == ["178/980", "259/980"]


def test_el_decreto_de_la_ura_es_el_de_la_ur_del_mes_siguiente(datos):
    """El corrimiento de un mes que la fuente no declara: se mide, no se reasigna."""
    for m in range(1, 11):
        este, siguiente = _fila(datos, f"2026-{m:02d}"), _fila(datos, f"2026-{m + 1:02d}")
        assert este["decreto_ura"] == siguiente["decreto_ur"], este["mes"]


def test_el_cra_de_2026_es_el_cociente_del_ipc_de_los_meses_uno_y_trece_atras(datos):
    """Desde febrero de 2023 coincide en todos los meses (46); aca los de 2026. Antes no: ver el docstring."""
    pytest.importorskip("openpyxl")  # el IPC es un XLSX: sin la extra `hojas` este cruce no corre
    ipc = ine_ipc.leer(FIXTURES / "ine_ipc_2022-2026.xlsx")["indice"]
    for m in range(1, 12):
        previo, hace_un_anio = (f"2025-{12:02d}", "2024-12") if m == 1 else (f"2026-{m - 1:02d}", f"2025-{m - 1:02d}")
        calculado = ine_ipc.cociente(ipc, previo, hace_un_anio)
        assert round(calculado, 4) == _fila(datos, f"2026-{m:02d}")["cra"], m


def test_una_pagina_sin_tablas_se_rechaza(tmp_path):
    p = tmp_path / "vacia.html"
    p.write_bytes(b"<html><body>Error 503</body></html>")
    with pytest.raises(ImpoInvalido, match="ninguna tabla"):
        leer(p)


def test_una_fila_que_no_da_el_ancho_del_encabezado_se_rechaza(tmp_path):
    p = _con(tmp_path, [(b'<td class="centrado"> $ 1.851,83 </td>', b"")])
    with pytest.raises(ImpoInvalido, match="celdas y el encabezado"):
        leer(p)


def test_un_mes_repetido_se_rechaza(tmp_path):
    p = _con(tmp_path, [(b'<td class="centrado"> Febrero </td>', b'<td class="centrado"> Enero </td>')])
    with pytest.raises(ImpoInvalido, match="2026-01 aparece dos veces"):
        leer(p)


def test_un_mes_desconocido_se_rechaza(tmp_path):
    p = _con(tmp_path, [(b'<td class="centrado"> Febrero </td>', b'<td class="centrado"> Febreiro </td>')])
    with pytest.raises(ImpoInvalido, match="mes desconocido"):
        leer(p)


def test_una_columna_desconocida_se_rechaza(tmp_path):
    p = _con(tmp_path, [(b"U.R.A. </th>", b"Otra cosa </th>")])
    with pytest.raises(ImpoInvalido, match="columna desconocida"):
        leer(p)


def test_un_numero_de_decreto_raro_se_rechaza(tmp_path):
    p = _con(tmp_path, [(b">23/026</a>", b">veintitres</a>")])
    with pytest.raises(ImpoInvalido, match="no es un número de decreto"):
        leer(p)


def test_la_pagina_se_lee_como_iso_8859_1_y_no_como_utf_8(tmp_path):
    """«AÑO» llega como `A\\xd1O` (un byte): como UTF-8 el título no se reconocería."""
    assert b"A\xd1O 2026" in PAGINA.read_bytes()


def test_la_linea_de_comandos_lista_un_anio(capsys):
    assert main(["ver", str(PAGINA), "2026"]) == 0
    salida = capsys.readouterr().out
    assert "# sin publicar: 2026-12" in salida and "2026-11 1948.97 $ — 1.0487" in salida


def test_la_linea_de_comandos_rechaza_con_motivo(tmp_path, capsys):
    p = tmp_path / "vacia.html"
    p.write_bytes(b"<html></html>")
    assert main(["ver", str(p), "2026"]) == 1
    assert "rechazado" in capsys.readouterr().err


def test_modulo_expone_la_url_de_la_fuente():
    assert impo_valores.URL == "https://www.impo.com.uy/valores"


def test_ver_muestra_los_dos_cra_de_1974_en_lugar_de_none(capsys):
    assert main(["ver", str(PAGINA), "1974"]) == 0
    salida = capsys.readouterr().out
    assert "1.7995/1.6396 (industria/casa)" in salida
    assert main(["ver", str(PAGINA), "2026"]) == 0
    assert "1.0487" in capsys.readouterr().out


def test_una_tabla_sin_ninguna_columna_del_cra_se_rechaza(tmp_path):
    """Todas las columnas de esta tabla son conocidas, pero no hay ningún CRA: la fila quedaría sin coeficiente."""
    p = tmp_path / "sin_cra.html"
    p.write_text(
        "<html><body><table><caption>AÑO 2026</caption>"
        "<tr><th>Mes</th><th>U.R. (*)</th><th>U.R.A.</th></tr>"
        "<tr><td>Enero</td><td>$ 1.847,96</td><td>$ 1.847,12</td></tr>"
        "</table></body></html>",
        encoding="utf-8",
    )
    with pytest.raises(ImpoInvalido, match="sin ninguna columna del CRA"):
        leer(p)


def test_ver_muestra_la_moneda_de_cada_mes_para_no_confundir_pesos(capsys):
    """1975 tiene los dos: `$` hasta junio y `N$` (nuevos pesos) desde julio."""
    assert main(["ver", str(PAGINA), "1975"]) == 0
    salida = capsys.readouterr().out
    assert "8556.0 $" in salida and "N$" in salida
    assert main(["ver", str(PAGINA), "2026"]) == 0
    assert "1948.97 $ —" in capsys.readouterr().out  # noviembre no tiene URA: guion, no None
