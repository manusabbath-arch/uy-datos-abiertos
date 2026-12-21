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
    """La Licencia de Datos Abiertos de Uruguay pide citar al proveedor, la licencia y el conjunto."""

    def test_el_sello_lleva_proveedor_y_licencia(self, tmp_path):
        ruta = tmp_path / "x.csv"
        ruta.write_bytes(b"1")
        s = procedencia.sello(
            "ANCAP, ventas de combustibles",
            ruta=ruta,
            proveedor="ANCAP",
            licencia="odc-uy",
            licencia_url="https://www.gub.uy/licencia.pdf",
        )
        assert s["proveedor"] == "ANCAP"
        assert s["licencia"] == "odc-uy"
        assert s["licencia_url"] == "https://www.gub.uy/licencia.pdf"

    def test_sin_medir_quedan_en_none_con_y_sin_archivo(self, tmp_path):
        """Una licencia que nadie leyó de la fuente no se supone: queda sin dato."""
        ruta = tmp_path / "x.csv"
        ruta.write_bytes(b"1")
        for s in (procedencia.sello("BCU", ruta=ruta), procedencia.sello("BCU")):
            assert s["proveedor"] is None and s["licencia"] is None and s["licencia_url"] is None

    def test_la_linea_nombra_proveedor_y_licencia(self):
        s = procedencia.sello("ventas de combustibles", proveedor="ANCAP", licencia="odc-uy")
        linea = procedencia.como_linea(s)
        assert "ANCAP" in linea and "licencia odc-uy" in linea

    def test_la_linea_no_inventa_licencia(self):
        assert "licencia" not in procedencia.como_linea(procedencia.sello("BCU"))

    def test_la_linea_de_un_sello_viejo_sigue_saliendo(self):
        """Un sello armado antes de estos campos (o por otro programa) no los trae."""
        viejo = {"fuente": "BCU", "url": None, "bajado": None, "sha256": None, "bytes": None, "filas": 3}
        assert procedencia.como_linea(viejo) == "BCU · 3 filas"


class TestTransformado:
    """T4 de la nota de origen: la Licencia de Datos Abiertos pide mencionar los cambios. Una cifra
    calculada lleva el sello de su copia más una `transformacion` que dice qué se hizo."""

    def _sello(self, tmp_path):
        ruta = tmp_path / "x.csv"
        ruta.write_bytes(b"a;b\n1;2\n")
        return procedencia.sello("Fuente X", ruta=ruta, filas=1, licencia="odc-uy")

    def test_el_sello_de_una_copia_no_declara_transformacion(self, tmp_path):
        assert self._sello(tmp_path)["transformacion"] is None
        assert procedencia.sello("Fuente X")["transformacion"] is None

    def test_marca_la_transformacion_sin_tocar_el_resto_ni_el_original(self, tmp_path):
        s = self._sello(tmp_path)
        t = procedencia.transformado(s, "suma de tres cuentas")
        assert t["transformacion"] == "suma de tres cuentas"
        assert {k: v for k, v in t.items() if k != "transformacion"} == {
            k: v for k, v in s.items() if k != "transformacion"
        }
        assert s["transformacion"] is None

    def test_dos_transformaciones_se_encadenan_en_orden(self, tmp_path):
        t = procedencia.transformado(procedencia.transformado(self._sello(tmp_path), "promedio mensual"), "base 2016")
        assert t["transformacion"] == "promedio mensual; base 2016"

    @pytest.mark.parametrize("como", ["", "   ", None])
    def test_una_transformacion_vacia_se_rechaza(self, tmp_path, como):
        with pytest.raises(ValueError):
            procedencia.transformado(self._sello(tmp_path), como)

    def test_la_linea_dice_que_la_cifra_fue_transformada(self, tmp_path):
        linea = procedencia.como_linea(procedencia.transformado(self._sello(tmp_path), "suma de tres cuentas"))
        assert "transformado: suma de tres cuentas" in linea
        assert "transformado" not in procedencia.como_linea(self._sello(tmp_path))

    def test_un_sello_viejo_sin_el_campo_sigue_saliendo_en_una_linea(self):
        viejo = {"fuente": "F", "url": None, "bajado": None, "sha256": None, "bytes": None, "filas": None}
        assert procedencia.como_linea(viejo) == "F"
