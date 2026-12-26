"""Tests del lector de normas de IMPO (datos abiertos JSON, medido el 13/12/2026).

Lo que fijan:

- **TestCodificacion**: el JSON real es `ISO-8859-1`, no UTF-8: decodificarlo como UTF-8 falla en la
  «í» de «Artículo». El fixture son los bytes del servidor, no un JSON re-escrito.
- **TestRechazos**: un número inexistente no da 404 sino `200` con HTML, y un JSON sin el contrato se
  rechaza con el motivo; el lector rechaza en vez de arreglar.
- **TestRed**: marcado `red`, baja la norma real y fija el número medido (ley 19.850/2019).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from uydatos import USER_AGENT, procedencia
from uydatos.impo_normas import NormaInvalida, _url, leer, pedido

FIXTURE = Path(__file__).parent / "fixtures" / "impo_ley_19850_2019.json"
SHA256_MEDIDO = "d0808c14c938a26073ecdd289bd041d317e1702aaef1f4c4ecd11d71cae983e6"


class TestCodificacion:
    def test_el_fixture_son_los_bytes_del_servidor_y_no_son_utf8(self):
        with pytest.raises(UnicodeDecodeError):
            FIXTURE.read_bytes().decode("utf-8")
        assert procedencia.sha256(FIXTURE) == SHA256_MEDIDO

    def test_la_ley_lee_con_sus_acentos(self):
        norma = leer(FIXTURE)
        assert norma["articulos"][0]["titulo"] == "Artículo Unico"
        assert "TABARÉ VÁZQUEZ" in norma["firmantes"]


class TestContrato:
    def test_metadata_de_la_ley(self):
        norma = leer(FIXTURE)
        assert norma["tipo"] == "Ley"
        assert norma["numero"] == "19850" and norma["anio"] == 2019
        assert "APROBACION DE LA ENMIENDA" in norma["nombre"]
        assert norma["leyenda"] == "Documento Actualizado"
        assert norma["promulgacion"] == "23/12/2019"
        assert norma["publicacion"] == "09/01/2020"
        assert norma["diario_oficial"] == "/diariooficial/2020/01/09/16"

    def test_el_articulo_trae_texto_oficial_sin_html_y_con_url_absoluta(self):
        articulo = leer(FIXTURE)["articulos"][0]
        assert articulo["numero"] == "1"
        assert articulo["texto"].startswith("Apruébase la Enmienda al Protocolo")
        assert articulo["url"] == "https://www.impo.com.uy/bases/leyes/19850-2019/1"
        assert articulo["notas"] == "Ver: Texto de la Norma Internacional."
        assert "<b>" not in articulo["notas"]


class TestUrlYPedido:
    def test_la_url_es_la_medida(self):
        assert _url("leyes", 2019, "19850") == "https://www.impo.com.uy/bases/leyes/19850-2019?json=true"

    def test_el_pedido_lleva_el_user_agent_del_paquete(self):
        assert pedido("leyes", 2019, "19850").get_header("User-agent") == USER_AGENT

    @pytest.mark.parametrize(
        "tipo,anio,nro",
        [("Leyes", 2019, "19850"), ("leyes", 1700, "19850"), ("leyes", 2019, "19.850"), ("leyes", True, "19850")],
    )
    def test_entradas_invalidas_no_arman_url(self, tipo, anio, nro):
        with pytest.raises(NormaInvalida):
            _url(tipo, anio, nro)


def _norma_con_titulo(tmp_path, separador: bytes):
    """Una norma mínima con `separador` crudo, sin escapar, dentro de una cadena."""
    archivo = tmp_path / "x.json"
    archivo.write_bytes(
        b'{"tipoNorma":"C\xf3digo","nroNorma":"15982","anioNorma":"1988","nombreNorma":"CGP",'
        b'"articulos":[{"nroArticulo":"472","tituloArticulo":"Art\xedculo 472",'
        b'"textoArticulo":"Proceso' + separador + b'arbitral"}]}'
    )
    return archivo


class TestSaltosDentroDeUnaCadena:
    """Medido el 26/12/2026: el CGP (`codigo-general-proceso/15982-1988`) trae un `\\r` sin escapar."""

    @pytest.mark.parametrize("separador", [b"\r", b"\n", b"\r\n", b"\t"])
    def test_un_salto_sin_escapar_se_lee_como_un_espacio(self, tmp_path, separador):
        norma = leer(_norma_con_titulo(tmp_path, separador))
        assert norma["articulos"][0]["texto"] == "Proceso arbitral"

    @pytest.mark.parametrize("control", [b"\x00", b"\x08", b"\x1b"])
    def test_cualquier_otro_caracter_de_control_se_rechaza(self, tmp_path, control):
        with pytest.raises(NormaInvalida, match="control"):
            leer(_norma_con_titulo(tmp_path, control))


class TestRechazos:
    def test_una_pagina_html_con_200_se_rechaza(self, tmp_path):
        archivo = tmp_path / "x.json"
        archivo.write_bytes(b"<!DOCTYPE html><html><head><title>Error</title></head></html>")
        with pytest.raises(NormaInvalida, match="HTML"):
            leer(archivo)

    def test_json_truncado_se_rechaza(self, tmp_path):
        archivo = tmp_path / "x.json"
        archivo.write_text('{"tipoNorma": "Ley", "nroNorma": "1"', encoding="iso-8859-1")
        with pytest.raises(NormaInvalida, match="ilegible"):
            leer(archivo)

    def test_sin_nombre_se_rechaza(self, tmp_path):
        archivo = tmp_path / "x.json"
        archivo.write_text('{"tipoNorma":"Ley","nroNorma":"1","anioNorma":2020,"articulos":[]}', encoding="iso-8859-1")
        with pytest.raises(NormaInvalida, match="nombreNorma"):
            leer(archivo)

    def test_una_norma_sin_articulado_se_rechaza(self, tmp_path):
        archivo = tmp_path / "x.json"
        archivo.write_text(
            '{"tipoNorma":"Ley","nroNorma":"1","anioNorma":2020,"nombreNorma":"X","articulos":[]}',
            encoding="iso-8859-1",
        )
        with pytest.raises(NormaInvalida, match="articulado"):
            leer(archivo)

    def test_un_articulo_sin_texto_se_rechaza(self, tmp_path):
        archivo = tmp_path / "x.json"
        archivo.write_text(
            '{"tipoNorma":"Ley","nroNorma":"1","anioNorma":2020,"nombreNorma":"X",'
            '"articulos":[{"nroArticulo":"1","tituloArticulo":"Artículo 1"}]}',
            encoding="iso-8859-1",
        )
        with pytest.raises(NormaInvalida, match="textoArticulo"):
            leer(archivo)


class TestRed:
    @pytest.mark.red
    def test_contra_la_fuente_real(self, tmp_path):
        """Medido el 13/12/2026: la ley 19.850/2019 trae su artículo único con el texto de la enmienda."""
        from uydatos.impo_normas import descargar

        ruta = descargar(tmp_path / "ley.json", "leyes", 2019, "19850")
        norma = leer(ruta)
        assert norma["numero"] == "19850"
        assert norma["articulos"][0]["texto"].startswith("Apruébase la Enmienda")
