"""`uydatos.mef_deuda`: deuda y activos del Gobierno Central (MEF-UGD) con el XLSX real (23/12/2026).

`fixtures/mef_deuda_niveles_2026_trim3.xlsx` es el XLSX entero que la UGD publica en el enlace vigente:
24.005 bytes, sha256 `9fef6472…`, una hoja `CG Debt Stock esp`, tres bloques de cinco indicadores por
trece períodos. Fija las trampas: etiquetas con espacios iniciales en la columna B, columnas vacías al
final, `2026 Trim. 3 (*)` en el bloque `% de PIB` y la nota `*Preliminar`.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")

from uydatos import fuentes, red, registro  # noqa: E402
from uydatos import mef_deuda as m  # noqa: E402
from uydatos.errores import DatosInvalidos  # noqa: E402
from uydatos.mef_deuda import MefDeudaInvalido  # noqa: E402

PLANILLA = Path(__file__).parent / "fixtures" / "mef_deuda_niveles_2026_trim3.xlsx"
UNIDADES = ["usd_millones", "uyu_miles_millones", "pct_pib"]
INDICADORES = ["Deuda Bruta", "Activos Financieros", "Liquidez de Tesorería", "Otros Activos", "Deuda Neta"]
PERIODOS = [*(str(a) for a in range(2016, 2026)), "2026 Trim. 1", "2026 Trim. 2", "2026 Trim. 3"]


@pytest.fixture(scope="module")
def datos() -> dict:
    return m.leer(PLANILLA)


@pytest.fixture(scope="module")
def por_clave(datos) -> dict[tuple[str, str, str], dict]:
    return {(f["unidad"], f["indicador"], f["periodo"]): f for f in datos["filas"]}


def _copia(tmp_path: Path, cambio, hoja: str = "CG Debt Stock esp") -> Path:
    libro = openpyxl.load_workbook(PLANILLA, data_only=True)
    cambio(libro[hoja])
    p = tmp_path / "deuda.xlsx"
    libro.save(p)
    return p


class TestMuestraReal:
    def test_la_muestra_es_el_xlsx_de_la_ugd(self):
        crudo = PLANILLA.read_bytes()
        assert len(crudo) == 24005
        assert hashlib.sha256(crudo).hexdigest() == "9fef6472aa292854c31d11d28eeba9100352b0f09eb021734a7278a3c8203eb0"

    def test_195_filas_en_los_tres_bloques(self, datos):
        assert len(datos["filas"]) == 195
        assert datos["unidades"] == UNIDADES
        assert datos["indicadores"] == INDICADORES
        assert datos["periodos"] == PERIODOS
        assert (datos["desde"], datos["hasta"]) == ("2016", "2026 Trim. 3")
        assert list(datos["filas"][0]) == ["periodo", "unidad", "indicador", "valor", "preliminar"]

    def test_etiquetas_limpias_sin_espacios_iniciales_ni_asterisco(self, datos):
        indicadores = {f["indicador"] for f in datos["filas"]}
        assert indicadores == set(INDICADORES)
        assert "   Liquidez de Tesorería" not in indicadores
        assert "   Otros Activos" not in indicadores
        assert "2026 Trim. 3" in {f["periodo"] for f in datos["filas"]}
        assert all("(*)" not in f["periodo"] for f in datos["filas"])

    def test_valores_de_referencia(self, por_clave):
        esperados = [
            ("usd_millones", "Deuda Bruta", "2016", 26098.27587857973),
            ("usd_millones", "Deuda Bruta", "2026 Trim. 3", 56686.41148176942),
            ("usd_millones", "Deuda Neta", "2016", 22303.83952613346),
            ("usd_millones", "Deuda Neta", "2026 Trim. 3", 52799.740221555294),
            ("uyu_miles_millones", "Deuda Bruta", "2016", 763.5353780851818),
            ("uyu_miles_millones", "Deuda Bruta", "2026 Trim. 3", 2283.6687729545633),
            ("uyu_miles_millones", "Deuda Neta", "2016", 659.7615647415702),
            ("uyu_miles_millones", "Deuda Neta", "2026 Trim. 3", 2127.090334565577),
            ("pct_pib", "Deuda Bruta", "2016", 44.039022812679995),
            ("pct_pib", "Deuda Bruta", "2026 Trim. 3", 62.50234641785514),
            ("pct_pib", "Deuda Neta", "2016", 38.053580010200896),
            ("pct_pib", "Deuda Neta", "2026 Trim. 3", 58.216908917611356),
        ]
        for unidad, indicador, periodo, valor in esperados:
            fila = por_clave[(unidad, indicador, periodo)]
            assert fila["valor"] == pytest.approx(valor)
            assert isinstance(fila["valor"], float)
            assert isinstance(fila["preliminar"], bool)

    def test_todos_los_valores_son_positivos_y_estan_completos(self, datos):
        assert len(datos["filas"]) == len(UNIDADES) * len(INDICADORES) * len(PERIODOS)
        claves = [(f["unidad"], f["indicador"], f["periodo"]) for f in datos["filas"]]
        assert len(claves) == len(set(claves))
        assert all(f["valor"] > 0 for f in datos["filas"])

    def test_solo_el_ultimo_trimestre_del_pib_es_preliminar(self, datos):
        preliminares = [f for f in datos["filas"] if f["preliminar"]]
        assert len(preliminares) == 5
        assert {(f["unidad"], f["periodo"]) for f in preliminares} == {("pct_pib", "2026 Trim. 3")}
        assert {f["indicador"] for f in preliminares} == set(INDICADORES)

    def test_resumen(self, datos):
        s = m.resumen(datos)
        assert (s["filas"], s["periodos"], s["desde"], s["hasta"], s["preliminares"]) == (
            195,
            13,
            "2016",
            "2026 Trim. 3",
            5,
        )
        assert s["unidades"] == UNIDADES
        assert s["indicadores"] == INDICADORES
        assert s["extremos"]["usd_millones"] == {
            "min": pytest.approx(970.4002170558665),
            "max": pytest.approx(56686.41148176942),
        }
        assert s["extremos"]["uyu_miles_millones"] == {
            "min": pytest.approx(30.094125384326546),
            "max": pytest.approx(2283.6687729545633),
        }
        assert s["extremos"]["pct_pib"] == {
            "min": pytest.approx(1.2164318722391816),
            "max": pytest.approx(62.50234641785514),
        }

    def test_resumen_acepta_la_lista_de_filas_y_rechaza_vacia(self, datos):
        s = m.resumen(datos["filas"])
        assert s["filas"] == 195 and s["preliminares"] == 5
        with pytest.raises(MefDeudaInvalido):
            m.resumen({"filas": []})

    def test_sello(self, datos):
        s = m.sello(PLANILLA)
        assert "MEF" in s["fuente"]
        assert s["sha256"] == hashlib.sha256(PLANILLA.read_bytes()).hexdigest()
        assert s["bytes"] == 24005
        assert s["filas"] is None
        assert m.sello(PLANILLA, datos["filas"])["filas"] == 195


class TestUrlVigente:
    HTML = (
        '<html><body><a href="https://deuda.mef.gub.uy/innovaportal/file/29612/29/'
        'niveles-de-deuda-esp-setiembre-2026.xlsx">Descargar Tabla Excel Aqu&iacute;</a></body></html>'
    )

    def test_resuelve_el_enlace_de_la_pagina(self, monkeypatch):
        pedidos = []
        monkeypatch.setattr(red, "pedir", lambda url: pedidos.append(url) or self.HTML.encode("utf-8"))
        assert m.url_vigente() == m.URL_RESPALDO
        assert pedidos == [m.PAGINA]

    def test_resuelve_un_enlace_relativo(self, monkeypatch):
        html = '<a href="/innovaportal/file/29612/29/niveles-de-deuda-esp-diciembre-2026.xlsx">x</a>'
        monkeypatch.setattr(red, "pedir", lambda url: html.encode("utf-8"))
        assert m.url_vigente() == (
            "https://deuda.mef.gub.uy/innovaportal/file/29612/29/niveles-de-deuda-esp-diciembre-2026.xlsx"
        )

    def test_sin_enlaces_o_con_dos_se_rechaza(self, monkeypatch):
        monkeypatch.setattr(red, "pedir", lambda url: b"<html>sin planilla</html>")
        with pytest.raises(MefDeudaInvalido, match="0 enlaces"):
            m.url_vigente()
        doble = self.HTML.replace(
            "</body>",
            '<a href="https://deuda.mef.gub.uy/innovaportal/file/29612/29/'
            'niveles-de-deuda-esp-diciembre-2026.xlsx">x</a></body>',
        )
        monkeypatch.setattr(red, "pedir", lambda url: doble.encode("utf-8"))
        with pytest.raises(MefDeudaInvalido, match="2 enlaces"):
            m.url_vigente()

    def test_si_la_pagina_no_responde_usa_el_respaldo(self, monkeypatch):
        def romper(url):
            raise OSError("sin red")

        monkeypatch.setattr(red, "pedir", romper)
        assert m.url_vigente() == m.URL_RESPALDO

    def test_descargar_baja_la_url_vigente_y_respeta_la_explicita(self, monkeypatch, tmp_path):
        llamadas = []

        def bajar(url, destino):
            llamadas.append((url, destino))
            return destino

        monkeypatch.setattr(red, "bajar", bajar)
        monkeypatch.setattr(m, "url_vigente", lambda: "https://ejemplo.invalid/vigente.xlsx")
        assert m.descargar(tmp_path / "a.xlsx") == tmp_path / "a.xlsx"
        assert m.descargar(tmp_path / "b.xlsx", "https://ejemplo.invalid/otra.xlsx") == tmp_path / "b.xlsx"
        assert llamadas == [
            ("https://ejemplo.invalid/vigente.xlsx", tmp_path / "a.xlsx"),
            ("https://ejemplo.invalid/otra.xlsx", tmp_path / "b.xlsx"),
        ]


class TestRechazos:
    def test_la_excepcion_es_un_datos_invalidos(self):
        assert issubclass(MefDeudaInvalido, DatosInvalidos)

    def test_hoja_ausente(self, tmp_path):
        def renombrar(h):
            h.title = "Otra"

        with pytest.raises(MefDeudaInvalido, match="no tiene la hoja"):
            m.leer(_copia(tmp_path, renombrar))

    def test_archivo_que_no_es_planilla(self, tmp_path):
        p = tmp_path / "falso.xlsx"
        p.write_bytes(b"esto no es una planilla")
        with pytest.raises(MefDeudaInvalido):
            m.leer(p)

    def test_falta_un_bloque(self, tmp_path):
        with pytest.raises(MefDeudaInvalido, match=r"faltan los bloques \['uyu_miles_millones'\]"):
            m.leer(_copia(tmp_path, lambda h: h.delete_rows(12, 7)))

    def test_bloque_repetido(self, tmp_path):
        def repetir(h):
            h["B12"] = "(en millones de dólares, a fin de cada período)"

        with pytest.raises(MefDeudaInvalido, match="aparece dos veces"):
            m.leer(_copia(tmp_path, repetir))

    def test_indicador_inesperado(self, tmp_path):
        def cambiar(h):
            h["B5"] = "Deuda Bruta X"

        with pytest.raises(MefDeudaInvalido, match="el indicador es"):
            m.leer(_copia(tmp_path, cambiar))

    @pytest.mark.parametrize("valor", [0, -1.5, "26098", True, None])
    def test_valor_que_no_es_numero_positivo(self, tmp_path, valor):
        def cambiar(h):
            h["C5"] = valor

        with pytest.raises(MefDeudaInvalido, match="no es un número positivo"):
            m.leer(_copia(tmp_path, cambiar))

    def test_periodo_repetido_o_fuera_de_orden(self, tmp_path):
        def cambiar(h):
            h["D4"] = 2016

        with pytest.raises(MefDeudaInvalido, match="repetido o fuera de orden"):
            m.leer(_copia(tmp_path, cambiar))

    @pytest.mark.parametrize("periodo", ["20X6", "2026 Trim. 5", "Trimestre 1"])
    def test_periodo_con_formato_desconocido(self, tmp_path, periodo):
        def cambiar(h):
            h["C4"] = periodo

        with pytest.raises(MefDeudaInvalido, match="no es un año ni"):
            m.leer(_copia(tmp_path, cambiar))

    def test_hueco_en_la_cabecera(self, tmp_path):
        def cambiar(h):
            h["C4"] = None

        with pytest.raises(MefDeudaInvalido, match="después de una celda vacía"):
            m.leer(_copia(tmp_path, cambiar))

    def test_los_periodos_no_coinciden_entre_bloques(self, tmp_path):
        def cambiar(h):
            h["O13"] = "2027"

        with pytest.raises(MefDeudaInvalido, match="no coinciden con los del primer bloque"):
            m.leer(_copia(tmp_path, cambiar))

    def test_valor_fuera_de_los_periodos_de_la_cabecera(self, tmp_path):
        def cambiar(h):
            h["Q5"] = 123.0

        with pytest.raises(MefDeudaInvalido, match="fuera de los 13 períodos"):
            m.leer(_copia(tmp_path, cambiar))

    def test_datos_fuera_de_los_bloques(self, tmp_path):
        def cambiar(h):
            h["C28"] = 1.0

        with pytest.raises(MefDeudaInvalido, match="fuera de los bloques"):
            m.leer(_copia(tmp_path, cambiar))

    def test_falta_la_nota_pie_no_es_un_bloque_y_no_se_lee(self, tmp_path):
        def cambiar(h):
            h["B29"] = None
            h["B30"] = None

        assert len(m.leer(_copia(tmp_path, cambiar))["filas"]) == 195


class TestRegistroYCli:
    def test_se_declara_en_el_registro_y_el_manifiesto(self):
        d = registro.descubrir()["mef_deuda"]
        assert d["verificar"] is m.verificar_fuente
        assert d["pendiente"] is None
        f = d["fuente"]
        assert f["tipo"] == "url"
        assert f["datasets"] == ()
        assert f["recurso"] is None
        assert fuentes.FUENTES["mef_deuda"] == m.REGISTRO
        assert fuentes.FUENTES["mef_deuda"]["medido"] == "2026-12-23"

    def test_verificar_fuente_devuelve_forma_y_ruta(self, monkeypatch, tmp_path):
        def descargar(destino, url=None):
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(PLANILLA.read_bytes())
            return destino

        monkeypatch.setattr(m, "descargar", descargar)
        r = m.verificar_fuente(tmp_path)
        assert r["ruta"] == tmp_path / "mef_deuda.xlsx"
        assert r["filas"] == 195
        assert r["columnas"] == ["periodo", "unidad", "indicador", "valor", "preliminar"]

    def test_cli_resumen(self, capsys):
        assert m.main(["resumen", str(PLANILLA)]) == 0
        out = capsys.readouterr().out
        assert "195 filas, 3 unidades, 13 períodos de 2016 a 2026 Trim. 3" in out
        assert "unidades: usd_millones, uyu_miles_millones, pct_pib" in out
        assert "preliminares: 5" in out
        assert "usd_millones: 970.4002170558665 .. 56686.41148176942" in out

    def test_cli_rechaza_y_devuelve_1(self, tmp_path, capsys):
        p = tmp_path / "roto.xlsx"
        p.write_bytes(b"roto")
        assert m.main(["resumen", str(p)]) == 1
        assert "rechazado:" in capsys.readouterr().err

    def test_cli_bajar(self, monkeypatch, tmp_path, capsys):
        monkeypatch.setattr(m, "descargar", lambda destino: destino)
        assert m.main(["bajar", str(tmp_path / "deuda.xlsx")]) == 0
        assert capsys.readouterr().out.strip() == str(tmp_path / "deuda.xlsx")


class TestLosTotalesCierran:
    """Medido el 26/12/2026: neta = bruta − activos y activos = liquidez + otros, en los 39 casos de la planilla."""

    @pytest.mark.parametrize("titulo", [3, 12, 21], ids=UNIDADES)
    @pytest.mark.parametrize("fila", range(5), ids=INDICADORES)
    def test_una_sola_cifra_cambiada_rechaza_la_planilla(self, tmp_path, titulo, fila):
        def cambio(ws):
            ws.cell(titulo + 2 + fila, 15).value += 0.01

        with pytest.raises(MefDeudaInvalido, match=r"2026 Trim\. 3 .*no coincide con"):
            m.leer(_copia(tmp_path, cambio))

    def test_el_ruido_de_punto_flotante_no_rechaza(self, tmp_path):
        def cambio(ws):
            ws.cell(5, 3).value += 1e-9

        assert len(m.leer(_copia(tmp_path, cambio))["filas"]) == 195


@pytest.mark.red
def test_la_pagina_real_sigue_ofreciendo_la_planilla():
    url = m.url_vigente()
    assert url.startswith("https://deuda.mef.gub.uy/") and url.endswith(".xlsx")
