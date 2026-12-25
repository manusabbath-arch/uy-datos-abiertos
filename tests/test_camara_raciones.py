"""`uydatos.camara_raciones`: raciones de la Cámara Mercantil (fixture de la hoja ESPAÑOL del 18/12/2026)."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")

from uydatos import camara_raciones  # noqa: E402
from uydatos.camara_raciones import CamaraInvalido, leer, main, url_vigente  # noqa: E402

PLANILLA = Path(__file__).parent / "fixtures" / "camara_raciones.xlsx"
# Fixture reconstruida el 2026-12-24 de la hoja ESPAÑOL vista por scraper (el GET directo devolvió WAF).
# 20 productos × 5 fechas únicas (la columna duplicada 2026-09-25 se queda con la de más a la derecha).
FILAS = 100
FECHAS = 5
PRODUCTOS = 20


@pytest.fixture(scope="module")
def filas() -> list[dict]:
    return leer(PLANILLA)


def _copia(tmp_path: Path, cambio) -> Path:
    libro = openpyxl.load_workbook(PLANILLA, data_only=True)
    cambio(libro["ESPAÑOL"], libro)
    p = tmp_path / "raciones.xlsx"
    libro.save(p)
    return p


def _producto(filas: list[dict], nombre: str, fecha: str) -> dict:
    return next(f for f in filas if f["producto"] == nombre and f["fecha"] == fecha)


def test_trae_100_filas_de_20_productos_por_5_fechas(filas):
    assert len(filas) == FILAS
    assert len({f["fecha"] for f in filas}) == FECHAS
    assert len({f["producto"] for f in filas}) == PRODUCTOS
    assert (filas[0]["fecha"], filas[-1]["fecha"]) == ("2024-12-27", "2026-12-18")


def test_las_columnas_son_las_declaradas(filas):
    assert list(filas[0]) == list(camara_raciones.COLUMNAS)


def test_no_lee_la_hoja_en_ingles(filas):
    assert "Grill Initiator" not in {f["producto"] for f in filas}


def test_la_fecha_duplicada_se_queda_con_la_columna_derecha(filas):
    """Medido: 2026-09-25 aparece dos veces; no se duplica la fila, gana la de más a la derecha."""
    assert sum(1 for f in filas if f["fecha"] == "2026-09-25") == PRODUCTOS
    assert _producto(filas, "INICIADOR PARRILLERO", "2026-09-25")["precio_usd_kg"] == 0.468


def test_usd_en_texto_y_coma_decimal_y_numero_suelto(filas):
    assert _producto(filas, "INICIADOR PARRILLERO", "2026-12-18") == {
        "producto": "INICIADOR PARRILLERO",
        "fecha": "2026-12-18",
        "estado": "precio",
        "precio_usd_kg": 0.492,
        "condicion": "criadero, a retirar de plantas",
    }
    assert _producto(filas, "LECHERAS", "2024-12-27")["precio_usd_kg"] == 0.323
    assert _producto(filas, "TERNEROS INICIACIÓN", "2024-12-27")["precio_usd_kg"] == 0.409


def test_cero_publicado_no_es_precio_ni_vacio(filas):
    """`USD 0.000` en carneros del 2026-11-27: cero publicado, no se interpola."""
    f = _producto(filas, "CARNEROS", "2026-11-27")
    assert f["estado"] == "cero" and f["precio_usd_kg"] is None


def test_celda_vacia_es_vacio(filas):
    f = _producto(filas, "INICIADOR LECHONES", "2025-06-20")
    assert f["estado"] == "vacio" and f["precio_usd_kg"] is None


def test_los_estados_cuentan_lo_del_fixture(filas):
    estados = Counter(f["estado"] for f in filas)
    assert estados["precio"] == 98
    assert estados["cero"] == 1
    assert estados["vacio"] == 1


def test_sin_hoja_espanol_se_rechaza(tmp_path):
    def cambio(hoja, libro):
        hoja.title = "OTRA"

    with pytest.raises(CamaraInvalido, match="ESPAÑOL"):
        leer(_copia(tmp_path, cambio))


def test_texto_que_no_es_precio_se_rechaza(tmp_path):
    def cambio(hoja, libro):
        hoja.cell(6, 2, "Nominal")

    with pytest.raises(CamaraInvalido, match="Nominal"):
        leer(_copia(tmp_path, cambio))


def test_precio_negativo_se_rechaza(tmp_path):
    def cambio(hoja, libro):
        hoja.cell(6, 2, "USD -0.10")

    with pytest.raises(CamaraInvalido, match="negativo|positivo"):
        leer(_copia(tmp_path, cambio))


def test_url_vigente_elige_la_fecha_mas_reciente(monkeypatch):
    html = """
    <a href="https://camaramercantil.com.uy/wp-content/uploads/2025/12/2025.12.12-.xlsx">2025</a>
    <a href="https://camaramercantil.com.uy/wp-content/uploads/2026/12/2026.12.18.xlsx">2026</a>
    <a href="https://camaramercantil.com.uy/wp-content/uploads/2024/01/RACIONES_TODO-EL-2024.xlsx">viejo</a>
    """
    monkeypatch.setattr(camara_raciones.red, "pedir", lambda url: html.encode())
    assert url_vigente().endswith("2026.12.18.xlsx")


def test_url_con_guion_colgando_es_una_fecha(monkeypatch):
    html = '<a href="https://camaramercantil.com.uy/wp-content/uploads/2025/12/2025.12.12-.xlsx">x</a>'
    monkeypatch.setattr(camara_raciones.red, "pedir", lambda url: html.encode())
    assert url_vigente().endswith("2025.12.12-.xlsx")


def test_html_de_waf_no_es_xlsx(monkeypatch, tmp_path):
    destino = tmp_path / "raciones.xlsx"

    def bajar(url, destino, **kw):
        Path(destino).write_bytes(b"<!DOCTYPE html><title>One moment, please...</title>")
        return Path(destino)

    monkeypatch.setattr(camara_raciones, "url_vigente", lambda: "https://x/2026.12.18.xlsx")
    monkeypatch.setattr(camara_raciones.red, "bajar", bajar)
    with pytest.raises(CamaraInvalido, match="WAF|no es un XLSX|One moment"):
        camara_raciones.descargar(destino)


def test_el_sello_no_inventa_licencia():
    s = camara_raciones.sello(PLANILLA, url=camara_raciones.URL_RESPALDO, filas=FILAS)
    assert s["licencia"] is None
    assert s["filas"] == FILAS
    assert "Cámara Mercantil" in s["fuente"]


def test_la_linea_de_comandos(capsys):
    assert main(["ver", str(PLANILLA), "2026-12-18"]) == 0
    salida = capsys.readouterr().out
    assert "5 fechas" in salida and "2024-12-27 a 2026-12-18" in salida
    assert "INICIADOR PARRILLERO" in salida and "0.492" in salida
    assert main(["ver", str(PLANILLA), "2026-12-24"]) == 1


def test_sin_verificar_nombra_el_waf():
    assert "WAF" in camara_raciones.SIN_VERIFICAR
    assert "2026-12-24" in camara_raciones.SIN_VERIFICAR
