"""Tests del lector del Observatorio del BPS ("BPS en Cifras"), medido el 13/12/2026.

Lo que fijan:

- **TestFixtures**: menú, paneles y el bloque 2 («Jubilciones», con la errata de la fuente) leen de
  recortes reales de la API, no de la red.
- **TestRechazos**: una lista vacía es un bloque sin datos (`None`), no un error; un sobre de error,
  un hit sin `_source` o un `datos` que no es lista se rechazan con el motivo.
- **TestRed**: marcado `red_a_mano` (los términos de BPS prohíben la consulta automática), consulta la
  API real y fija lo medido (los 91 nodos, «Jubilciones» con 20 filas).
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from uydatos import USER_AGENT
from uydatos.bps_observatorio import (
    BpsObservatorioInvalido,
    descargar,
    indicador,
    leer,
    menu,
    paneles,
    pedido,
)

FIXTURES = Path(__file__).parent / "fixtures"
MENU = FIXTURES / "bps_observatorio_menu.json"
PANEL = FIXTURES / "bps_observatorio_panel.json"
JUBILACIONES = FIXTURES / "bps_observatorio_jubilaciones.json"


class TestMenu:
    def test_el_menu_trae_sus_nodos(self):
        nodos = menu(leer(MENU))
        assert len(nodos) == 91
        assert nodos[0] == {"id": 3, "padre": 0, "orden": 3, "nombre": "Recaudación"}

    def test_un_dia_conmemorativo_viene_con_su_path(self):
        """El menú mezcla indicadores con días: el lector no filtra por nombre."""
        nodos = menu(leer(MENU))
        dia = next(n for n in nodos if n["nombre"] == "Día del trabajador rural")
        assert dia["id"] == 21 and dia["path"] == "/dia-del-trabajador-rural"


class TestPaneles:
    def test_los_paneles_traen_sus_bloques(self):
        tableros = paneles(leer(PANEL))
        assert len(tableros) == 12
        panel = next(p for p in tableros if p["id"] == 2)
        assert panel["nombre"] == "Panel 2"
        assert panel["bloques"] == [19, 20, 21, 22, 23, 24, 25, 26]

    def test_la_errata_de_la_api_no_sale(self):
        tableros = paneles(leer(PANEL))
        assert all("previsualizaion" not in p for p in tableros)


class TestIndicador:
    def test_el_bloque_2_lee_sus_filas(self):
        ind = indicador(leer(JUBILACIONES))
        assert ind is not None
        assert ind["nombre"] == "Jubilciones"  # con la errata de la fuente
        assert ind["descripcion"] == "Jubilaciones en Home"
        assert ind["columnas"] == ["Importe $", "Dólar", "Departamento", "Valor", "IPC", "IMS"]
        assert len(ind["filas"]) == 18  # recorte: el fixture omite Colonia y San José (privacidad)
        assert ind["filas"][0]["Departamento"] == "Total" and ind["filas"][0]["Valor"] == 526587
        assert ind["filas"][-1]["Departamento"] == "Treinta y Tres" and ind["filas"][-1]["Valor"] == 7268
        assert ind["fecha_upload"] == "06/03/2024"
        assert ind["archivos"] == [
            {
                "nombre": "3-serie-Jubilaciones e importe por departamento.csv",
                "fecha": "06/03/2024",
                "tamanio": 56,
            }
        ]
        assert ind["filtro_sexo"] is False and ind["filtro_departamento"] is True

    def test_una_lista_vacia_es_un_bloque_sin_datos(self):
        assert indicador([]) is None


class TestPedido:
    def test_el_pedido_lleva_el_user_agent_y_el_cuerpo_del_indicador(self):
        p = pedido("instancia_de_indicador", bloque=2)
        assert p.get_header("User-agent") == USER_AGENT
        assert p.full_url.endswith("/instancia_de_indicador")
        assert p.data == b'{"pagina": 1, "bloque": 2, "filtro": null}'

    @pytest.mark.parametrize(
        "endpoint,bloque", [("otro", None), ("instancia_de_indicador", None), ("instancia_de_indicador", -1)]
    )
    def test_endpoints_y_bloques_invalidos_no_arman_pedido(self, endpoint, bloque):
        with pytest.raises(BpsObservatorioInvalido):
            pedido(endpoint, bloque=bloque)


class TestRechazos:
    def test_una_pagina_de_error_con_200_se_rechaza(self, tmp_path):
        archivo = tmp_path / "x.json"
        archivo.write_text("<html><body>500</body></html>", encoding="utf-8")
        with pytest.raises(BpsObservatorioInvalido, match="no es JSON"):
            leer(archivo)

    def test_un_sobre_de_error_se_rechaza(self, tmp_path):
        archivo = tmp_path / "x.json"
        archivo.write_text('{"error": "boom"}', encoding="utf-8")
        with pytest.raises(BpsObservatorioInvalido, match="error"):
            leer(archivo)

    def test_un_hit_sin_source_se_rechaza_con_su_posicion(self, tmp_path):
        archivo = tmp_path / "x.json"
        archivo.write_bytes(b'[{"_id": 1}, {"_source": {}}]')
        with pytest.raises(BpsObservatorioInvalido, match="hit 1"):
            leer(archivo)

    def test_un_datos_que_no_es_lista_se_rechaza(self):
        hit = [{"nombre": "X", "datos": "no", "archivosSeries": []}]
        with pytest.raises(BpsObservatorioInvalido, match="datos"):
            indicador(hit)

    def test_una_fecha_de_subida_mal_formada_se_rechaza(self):
        hit = [{"nombre": "X", "datos": [], "archivosSeries": [{"nombre": "a.csv", "fechaUpload": "2024-03-06"}]}]
        with pytest.raises(BpsObservatorioInvalido, match="dd/mm/aaaa"):
            indicador(hit)


@pytest.mark.parametrize("seleccion", [[], ["-m", "red"]], ids=["pytest", "pytest -m red"])
def test_ninguna_corrida_automatica_consulta_a_bps(seleccion):
    """Los términos de BPS prohíben la consulta automática, y el CI de los lunes corre `pytest -m red`."""
    archivos = [str(p) for p in sorted(Path(__file__).parent.glob("test_bps_*.py"))]
    r = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", *seleccion, *archivos],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=Path(__file__).parent.parent,
    )
    assert "deselected" in r.stdout, r.stdout + r.stderr  # la colección anduvo y dejó afuera la prueba en vivo
    assert "test_contra_la_api_real" not in r.stdout


class TestRed:
    @pytest.mark.red_a_mano
    def test_contra_la_api_real(self, tmp_path):
        """El menú crece (91 nodos el 13/12/2026, 92 el 26/12/2026): se exige que siga cada nodo medido, no el
        total. El bloque 2 trae «Jubilciones» con 20 filas."""
        nodos = menu(leer(descargar(tmp_path / "menu.json", "menu")))
        assert [n for n in menu(leer(MENU)) if n not in nodos] == []
        ind = indicador(leer(descargar(tmp_path / "ind.json", "instancia_de_indicador", bloque=2)))
        assert ind is not None and "Jubil" in ind["nombre"] and len(ind["filas"]) == 20
