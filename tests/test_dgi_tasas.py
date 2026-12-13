"""Tests del lector de tasas mensuales de la DGI, medido el 13/12/2026.

- **TestFixtures**: las tres series leen de recortes reales de las páginas, con el año 2026 completo.
- **TestRechazos**: una página sin tabla, una vigencia mal formada, una tasa sin coma, un mes
  repetido o una fila de tres celdas se rechazan con el motivo.
- **TestRed**: marcado `red`, baja la página real de mora y fija lo medido (12 meses de 2026).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from uydatos import procedencia
from uydatos.dgi_tasas import (
    SERIES,
    DgiTasasInvalido,
    descargar,
    leer,
)

FIXTURES = Path(__file__).parent / "fixtures"
MORA = FIXTURES / "dgi_tasas_mora.html"
FACILIDADES = FIXTURES / "dgi_tasas_facilidades.html"
REDUCIDA = FIXTURES / "dgi_tasas_reducida.html"
SHA256_MORA = "86df03d219cd6d6f9d2ec2467f7c92874a367a01dae92bcae83b0660dd7fb8f4"


class TestFixtures:
    def test_la_mora_trae_el_anio_completo_sin_encabezado(self):
        serie = leer(MORA, "mora")
        assert len(serie) == 12
        assert serie[0] == {"periodo": "2026-01", "tasa": 1.0}
        assert serie[-1] == {"periodo": "2026-12", "tasa": 0.8}
        assert serie[1]["tasa"] == 0.9

    def test_las_facilidades_descartan_el_encabezado_y_la_fila_de_anio(self):
        serie = leer(FACILIDADES, "facilidades")
        assert len(serie) == 12
        assert serie[0] == {"periodo": "2026-01", "tasa": 0.8}
        assert serie[-1] == {"periodo": "2026-12", "tasa": 0.7}

    def test_la_reducida_empieza_en_090(self):
        serie = leer(REDUCIDA, "reducida")
        assert serie[0] == {"periodo": "2026-01", "tasa": 0.9}
        assert serie[1]["tasa"] == 0.8

    def test_el_fixture_de_mora_es_el_medido(self):
        assert procedencia.sha256(MORA) == SHA256_MORA


class TestRechazos:
    def test_una_pagina_sin_tabla_se_rechaza(self, tmp_path):
        archivo = tmp_path / "x.html"
        archivo.write_text("<html><body>sin tabla</body></html>", encoding="utf-8")
        with pytest.raises(DgiTasasInvalido, match="tabla"):
            leer(archivo)

    def test_una_vigencia_mal_formada_se_rechaza(self, tmp_path):
        archivo = tmp_path / "x.html"
        archivo.write_text("<table><tr><td>2026-01</td><td>1,00</td></tr></table>", encoding="utf-8")
        with pytest.raises(DgiTasasInvalido, match="vigencia"):
            leer(archivo)

    def test_una_tasa_sin_coma_se_rechaza(self, tmp_path):
        archivo = tmp_path / "x.html"
        archivo.write_text("<table><tr><td>01 al 31.01.2026</td><td>1</td></tr></table>", encoding="utf-8")
        with pytest.raises(DgiTasasInvalido, match="tasa"):
            leer(archivo)

    def test_un_mes_repetido_se_rechaza(self, tmp_path):
        archivo = tmp_path / "x.html"
        archivo.write_text(
            "<table>"
            "<tr><td>01 al 31.01.2026</td><td>1,00</td></tr>"
            "<tr><td>01 al 31.01.2026</td><td>0,90</td></tr>"
            "</table>",
            encoding="utf-8",
        )
        with pytest.raises(DgiTasasInvalido, match="dos veces"):
            leer(archivo)

    def test_una_fila_de_tres_celdas_se_rechaza(self, tmp_path):
        archivo = tmp_path / "x.html"
        archivo.write_text(
            "<table><tr><td>01 al 31.01.2026</td><td>1,00</td><td>extra</td></tr></table>", encoding="utf-8"
        )
        with pytest.raises(DgiTasasInvalido, match="3 celdas"):
            leer(archivo)

    def test_una_serie_desconocida_se_rechaza(self):
        with pytest.raises(DgiTasasInvalido, match="serie"):
            leer(MORA, "otra")


class TestRed:
    @pytest.mark.red
    def test_contra_la_pagina_real(self, tmp_path):
        """Medido el 13/12/2026: mora trae enero a diciembre de 2026, de 1,00 a 0,80 %."""
        serie = leer(descargar(tmp_path / "mora.html", "mora"), "mora")
        assert len(serie) == 12
        assert serie[0]["periodo"] == "2026-01" and serie[0]["tasa"] == 1.0
        assert serie[-1]["periodo"] == "2026-12"
        assert SERIES["mora"].startswith("https://www.gub.uy/direccion-general-impositiva/")
