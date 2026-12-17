"""El sello que cierra un informe: fuente, cuando se bajo, sha256 y cuantas filas."""

from __future__ import annotations

from datetime import datetime

import pytest

from uydatos import procedencia


class TestSha256:
    def test_calcula_el_sha256_de_un_archivo(self, tmp_path):
        ruta = tmp_path / "x.csv"
        ruta.write_bytes(b"a;b\n1;2\n")
        assert procedencia.sha256(ruta) == "403bea5152c251c5bc7ef420d824d191605723f99392e83a0549ad58c6d46291"


class TestSello:
    def test_toma_la_fecha_de_modificacion_si_no_se_le_pasa_una(self, tmp_path):
        ruta = tmp_path / "x.csv"
        ruta.write_bytes(b"1")
        s = procedencia.sello("BCU", ruta=ruta)
        assert s["fuente"] == "BCU"
        assert s["bytes"] == 1
        assert len(s["sha256"]) == 64
        datetime.fromisoformat(s["bajado"])

    def test_una_fecha_explicita_gana_sobre_la_del_archivo(self, tmp_path):
        ruta = tmp_path / "x.csv"
        ruta.write_bytes(b"1")
        s = procedencia.sello("BCU", ruta=ruta, bajado=datetime(2026, 10, 9, 22, 41))
        assert s["bajado"] == "2026-10-09T22:41"

    def test_un_archivo_que_no_existe_se_rechaza(self, tmp_path):
        """Un sello sin sha256 de un archivo que se dijo tener es una cita sin respaldo."""
        with pytest.raises(FileNotFoundError, match="no-esta.csv"):
            procedencia.sello("BCU", ruta=tmp_path / "no-esta.csv")

    def test_sin_archivo_el_sello_sirve_para_una_fuente_en_vivo(self):
        s = procedencia.sello("IDE.uy", url="https://direcciones.ide.uy/api/v0/geocode")
        assert s["sha256"] is None and s["bytes"] is None and s["url"].startswith("https://")

    def test_la_linea_cierra_un_informe(self, tmp_path):
        ruta = tmp_path / "x.csv"
        ruta.write_bytes(b"1")
        linea = procedencia.como_linea(procedencia.sello("BCU", ruta=ruta, filas=332070))
        assert "BCU" in linea and "332.070 filas" in linea and "sha256:" in linea


class TestNotaDeOrigen:
    """La Licencia de Datos Abiertos - Uruguay pide citar al proveedor, la licencia y el conjunto, y
    mencionar las modificaciones. El conjunto ya iba en `fuente` y `url`; lo demas no tenia lugar."""

    def test_el_sello_lleva_proveedor_licencia_y_modificaciones(self, tmp_path):
        ruta = tmp_path / "x.csv"
        ruta.write_bytes(b"1")
        s = procedencia.sello(
            "ANCAP, precios de combustibles",
            ruta=ruta,
            proveedor="ANCAP",
            licencia="odc-uy",
            modificaciones="promedio mensual de los precios diarios",
        )
        assert s["proveedor"] == "ANCAP"
        assert s["licencia"] == "odc-uy"
        assert s["modificaciones"] == "promedio mensual de los precios diarios"

    def test_lo_que_no_se_declara_es_none_no_un_valor_supuesto(self, tmp_path):
        ruta = tmp_path / "x.csv"
        ruta.write_bytes(b"1")
        for s in (procedencia.sello("BCU", ruta=ruta), procedencia.sello("IDE.uy", url="https://ejemplo.uy")):
            assert s["proveedor"] is None and s["licencia"] is None and s["modificaciones"] is None

    def test_tambien_viajan_en_un_sello_sin_archivo(self):
        s = procedencia.sello("IDE.uy", url="https://ejemplo.uy", proveedor="IDE.uy", licencia="odc-uy")
        assert s["proveedor"] == "IDE.uy" and s["licencia"] == "odc-uy" and s["sha256"] is None

    def test_la_linea_los_nombra_si_estan(self, tmp_path):
        ruta = tmp_path / "x.csv"
        ruta.write_bytes(b"1")
        linea = procedencia.como_linea(
            procedencia.sello("precios", ruta=ruta, proveedor="ANCAP", licencia="odc-uy", modificaciones="promedio")
        )
        assert "proveedor: ANCAP" in linea and "licencia: odc-uy" in linea and "modificado: promedio" in linea

    def test_la_linea_de_un_sello_sin_declarar_no_cambia(self, tmp_path):
        ruta = tmp_path / "x.csv"
        ruta.write_bytes(b"1")
        linea = procedencia.como_linea(procedencia.sello("BCU", ruta=ruta, filas=3))
        assert "proveedor" not in linea and "licencia" not in linea and "modificado" not in linea

    def test_un_sello_armado_antes_de_estos_campos_se_sigue_pudiendo_imprimir(self):
        viejo = {"fuente": "BCU", "url": None, "bajado": None, "sha256": None, "bytes": None, "filas": 3}
        assert procedencia.como_linea(viejo) == "BCU · 3 filas"
