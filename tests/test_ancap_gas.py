"""Tests del lector de ventas mensuales de gas natural por zona de ANCAP, sin red.

Fijan lo que puede romperse en silencio:

- **Filas de 5 campos**: 2023-02 y 2023-03 (LITORAL) no traen `TransporteInterrumpible`; el 5.º
  campo es `GasConsumido`. Correr las columnas pondría 55148 en vez de `None` y un gas falso.
- **Cero real**: un `"0"` en `TransporteInterrumpible` es cero, no nulo.
- **Rechazos**: encabezado exacto, cantidad de campos, mes de 1 a 12, enteros ASCII no
  negativos, clave `anio`+`mes`+`zona` duplicada y archivo vacío o ilegible.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from uydatos import ancap_gas, catalogo
from uydatos.ancap_gas import CAMPOS, COLUMNAS, AncapGasInvalido

RAIZ = Path(__file__).resolve().parent.parent
FIXTURE = RAIZ / "tests" / "fixtures" / "ancap_gas_muestra.csv"
ENCABEZADO = "Mes;Año;Zona;TransporteFirme;TransporteInterrumpible;GasConsumido"


def _escribir(p: Path, *filas: str, encabezado: str = ENCABEZADO) -> Path:
    p.write_text("\n".join([encabezado, *filas]) + "\n", encoding="utf-8")
    return p


def _fila(
    mes: str = "1",
    anio: str = "2019",
    zona: str = "LITORAL",
    firme: str = "100",
    interrumpible: str | None = "0",
    gas: str = "50",
) -> str:
    campos = [mes, anio, zona, firme]
    if interrumpible is not None:
        campos.append(interrumpible)
    campos.append(gas)
    return ";".join(f'"{c}"' for c in campos)


def _por_clave(filas: list[dict]) -> dict[tuple[int, int, str], dict]:
    return {(f["anio"], f["mes"], f["zona"]): f for f in filas}


class TestUrlYDescarga:
    def test_url_vigente_elige_el_csv_por_nombre(self, monkeypatch):
        vigente = f"https://x/resource/NUEVO/download/{ancap_gas.NOMBRE_CSV}"
        monkeypatch.setattr(
            catalogo,
            "recursos",
            lambda d: [
                {"url": "https://x/resource/a/download/datos-ventas-gas-natural.json"},
                {"url": vigente},
                {"url": "https://x/resource/b/download/metadatos-ventas-gas-natural.json"},
                {"url": "https://x/resource/c/download/datos-ventas-gas-natural.xml"},
            ],
        )
        assert ancap_gas.url_vigente() == vigente

    def test_sin_catalogo_cae_a_la_url_conocida(self, monkeypatch):
        def caido(_):
            raise OSError("sin red")

        monkeypatch.setattr(catalogo, "recursos", caido)
        assert ancap_gas.url_vigente() == ancap_gas.URL_CSV

    @pytest.mark.parametrize("cantidad", [0, 2])
    def test_cero_o_dos_csv_se_rechazan(self, monkeypatch, cantidad):
        monkeypatch.setattr(
            catalogo,
            "recursos",
            lambda d: [{"url": f"https://x/{i}/download/{ancap_gas.NOMBRE_CSV}"} for i in range(cantidad)],
        )
        with pytest.raises(AncapGasInvalido, match="se esperaba 1"):
            ancap_gas.url_vigente()

    def test_descargar_con_url_explicita_no_consulta_el_catalogo(self, monkeypatch, tmp_path):
        visto = {}

        def bajar(url, destino):
            visto["url"], visto["destino"] = url, destino
            return destino

        monkeypatch.setattr(catalogo, "recursos", lambda d: pytest.fail("no debía consultar el catálogo"))
        monkeypatch.setattr(ancap_gas.red, "bajar", bajar)
        destino = tmp_path / "gas.csv"
        assert ancap_gas.descargar(destino, url="https://x/datos.csv") == destino
        assert visto == {"url": "https://x/datos.csv", "destino": destino}

    def test_descargar_sin_url_resuelve_la_url_vigente(self, monkeypatch, tmp_path):
        visto = {}

        def bajar(url, destino):
            visto["url"] = url
            return destino

        monkeypatch.setattr(ancap_gas, "url_vigente", lambda: "https://x/vigente.csv")
        monkeypatch.setattr(ancap_gas.red, "bajar", bajar)
        ancap_gas.descargar(tmp_path / "gas.csv")
        assert visto["url"] == "https://x/vigente.csv"


@pytest.fixture(scope="module")
def filas() -> list[dict]:
    return ancap_gas.leer(FIXTURE)


class TestMuestraReal:
    """Las 9 filas reales del issue, incluidas las dos de 5 campos."""

    def test_lee_el_encabezado_y_el_esquema_de_salida(self, filas):
        assert len(filas) == 9
        assert list(filas[0]) == CAMPOS
        assert COLUMNAS == ENCABEZADO.split(";")
        primera = filas[0]
        assert primera == {
            "anio": 2019,
            "mes": 1,
            "zona": "LITORAL",
            "transporte_firme_m3": 1753825,
            "transporte_interrumpible_m3": 0,
            "gas_consumido_m3": 267638,
        }
        assert isinstance(primera["anio"], int) and isinstance(primera["mes"], int)
        assert isinstance(primera["transporte_firme_m3"], int)
        assert isinstance(primera["gas_consumido_m3"], int)

    def test_el_cero_de_interrumpible_es_cero_y_no_nulo(self, filas):
        primera = filas[0]
        assert primera["transporte_interrumpible_m3"] == 0
        assert primera["transporte_interrumpible_m3"] is not None

    def test_las_dos_filas_de_cinco_campos_completan_el_esquema(self, filas):
        por = _por_clave(filas)
        feb = por[(2023, 2, "LITORAL")]
        mar = por[(2023, 3, "LITORAL")]
        assert feb["transporte_interrumpible_m3"] is None
        assert feb["gas_consumido_m3"] == 55148
        assert mar["transporte_interrumpible_m3"] is None
        assert mar["gas_consumido_m3"] == 218222

    def test_resumen_de_la_muestra(self, filas):
        r = ancap_gas.resumen(filas)
        assert r["filas"] == 9
        assert r["zonas"] == ["LITORAL", "SUR"]
        assert r["meses"] == 6
        assert (r["desde"], r["hasta"]) == ("2019-01", "2026-09")
        assert r["sin_interrumpible"] == 2
        assert r["interrumpible_cero"] == 3
        assert r["transporte_firme_m3"] == 46807707
        assert r["transporte_interrumpible_m3"] == 3056935
        assert r["gas_consumido_m3"] == 26335650


def test_el_encabezado_con_bom_tambien_se_acepta(tmp_path):
    ruta = tmp_path / "bom.csv"
    contenido = (ENCABEZADO + "\n" + _fila() + "\n").encode("utf-8-sig")
    ruta.write_bytes(contenido)
    (f,) = ancap_gas.leer(ruta)
    assert f["gas_consumido_m3"] == 50


def test_un_encabezado_con_espacio_extra_se_rechaza(tmp_path):
    ruta = _escribir(tmp_path / "gas.csv", _fila(), encabezado=ENCABEZADO.replace("Zona", "Zona "))
    with pytest.raises(AncapGasInvalido, match="columnas"):
        ancap_gas.leer(ruta)


def test_un_encabezado_inesperado_se_rechaza(tmp_path):
    ruta = _escribir(tmp_path / "gas.csv", _fila(), encabezado=ENCABEZADO.replace("Zona", "Region"))
    with pytest.raises(AncapGasInvalido, match="columnas"):
        ancap_gas.leer(ruta)


def test_una_fila_de_cinco_campos_se_lee_como_falta_de_interrumpible(tmp_path):
    ruta = _escribir(tmp_path / "gas.csv", _fila(mes="2", anio="2023", interrumpible=None, gas="55148"))
    (f,) = ancap_gas.leer(ruta)
    assert f["transporte_interrumpible_m3"] is None
    assert f["gas_consumido_m3"] == 55148
    assert f["transporte_firme_m3"] == 100


@pytest.mark.parametrize(
    "mes,anio,zona",
    [("4", "2023", "LITORAL"), ("2", "2022", "LITORAL"), ("2", "2023", "SUR"), ("3", "2023", "SUR")],
)
def test_una_fila_de_cinco_campos_fuera_de_las_dos_medidas_se_rechaza(tmp_path, mes, anio, zona):
    """Sin medirla no se sabe qué campo falta: suponer que es el interrumpible correría las columnas."""
    ruta = _escribir(tmp_path / "gas.csv", _fila(mes=mes, anio=anio, zona=zona, interrumpible=None))
    with pytest.raises(AncapGasInvalido, match="fila 2: 5 columnas"):
        ancap_gas.leer(ruta)


@pytest.mark.parametrize("mes", ["2", "3"])
def test_las_dos_filas_medidas_se_aceptan_si_ancap_las_completa(tmp_path, mes):
    ruta = _escribir(tmp_path / "gas.csv", _fila(mes=mes, anio="2023", interrumpible="7", gas="50"))
    (f,) = ancap_gas.leer(ruta)
    assert (f["transporte_interrumpible_m3"], f["gas_consumido_m3"]) == (7, 50)


@pytest.mark.parametrize(
    "fila",
    [
        '"1";"2019";"LITORAL";"100"',
        '"1";"2019";"LITORAL";"100";"0";"50";"extra"',
        '"1"',
    ],
)
def test_una_fila_con_otra_cantidad_de_campos_se_rechaza(tmp_path, fila):
    ruta = _escribir(tmp_path / "gas.csv", fila)
    with pytest.raises(AncapGasInvalido, match="columnas"):
        ancap_gas.leer(ruta)


@pytest.mark.parametrize("mes", ["0", "13"])
def test_un_mes_fuera_de_rango_se_rechaza(tmp_path, mes):
    ruta = _escribir(tmp_path / "gas.csv", _fila(mes=mes))
    with pytest.raises(AncapGasInvalido, match="mes"):
        ancap_gas.leer(ruta)


@pytest.mark.parametrize("campo", ["mes", "anio", "firme", "interrumpible", "gas"])
def test_un_valor_no_entero_se_rechaza_en_cada_campo(tmp_path, campo):
    valores = {"mes": "1", "anio": "2019", "firme": "100", "interrumpible": "0", "gas": "50"}
    valores[campo] = "x"
    ruta = _escribir(tmp_path / "gas.csv", _fila(**valores))
    with pytest.raises(AncapGasInvalido, match="ilegible"):
        ancap_gas.leer(ruta)


@pytest.mark.parametrize("campo", ["mes", "anio", "firme", "interrumpible", "gas"])
def test_un_valor_negativo_se_rechaza_en_cada_campo(tmp_path, campo):
    valores = {"mes": "1", "anio": "2019", "firme": "100", "interrumpible": "0", "gas": "50"}
    valores[campo] = "-5"
    ruta = _escribir(tmp_path / "gas.csv", _fila(**valores))
    with pytest.raises(AncapGasInvalido, match="ilegible"):
        ancap_gas.leer(ruta)


@pytest.mark.parametrize("valor", ["1.5", "NaN", "inf", "²", "1_000", "9" * 5000])
def test_un_valor_que_no_es_un_entero_ascii_se_rechaza(tmp_path, valor):
    ruta = _escribir(tmp_path / "gas.csv", _fila(gas=valor))
    with pytest.raises(AncapGasInvalido, match="ilegible"):
        ancap_gas.leer(ruta)


def test_un_campo_de_interrumpible_vacio_no_es_nulo(tmp_path):
    """El nulo sólo viene de la ausencia del campo (5 columnas), no de una celda vacía."""
    ruta = _escribir(tmp_path / "gas.csv", _fila(interrumpible=""))
    with pytest.raises(AncapGasInvalido, match="ilegible"):
        ancap_gas.leer(ruta)


def test_un_duplicado_de_anio_mes_y_zona_se_rechaza(tmp_path):
    ruta = _escribir(tmp_path / "gas.csv", _fila(gas="50"), _fila(gas="51"))
    with pytest.raises(AncapGasInvalido, match="duplicad"):
        ancap_gas.leer(ruta)


def test_dos_zonas_en_el_mismo_mes_se_aceptan(tmp_path):
    ruta = _escribir(tmp_path / "gas.csv", _fila(zona="LITORAL"), _fila(zona="SUR"))
    assert len(ancap_gas.leer(ruta)) == 2


def test_archivo_vacio_se_rechaza(tmp_path):
    p = tmp_path / "gas.csv"
    p.write_text("", encoding="utf-8")
    with pytest.raises(AncapGasInvalido, match="vacío"):
        ancap_gas.leer(p)


def test_archivo_sin_filas_de_datos_se_rechaza(tmp_path):
    p = _escribir(tmp_path / "gas.csv")
    with pytest.raises(AncapGasInvalido, match="sin filas de datos"):
        ancap_gas.leer(p)


def test_un_archivo_no_decodificable_se_rechaza(tmp_path):
    p = tmp_path / "binario.csv"
    p.write_bytes(bytes(range(256)) * 10)
    with pytest.raises(AncapGasInvalido, match="utf-8"):
        ancap_gas.leer(p)


def test_un_archivo_que_no_esta_en_el_disco_se_rechaza(tmp_path):
    with pytest.raises(AncapGasInvalido, match="no está en el disco"):
        ancap_gas.leer(tmp_path / "no-existe.csv")


def test_un_campo_mas_largo_que_el_limite_de_csv_se_rechaza(tmp_path):
    ruta = _escribir(tmp_path / "gas.csv", _fila(gas="a" * 200_000))
    with pytest.raises(AncapGasInvalido, match="CSV ilegible"):
        ancap_gas.leer(ruta)


def test_el_resumen_rechaza_una_lista_vacia():
    with pytest.raises(AncapGasInvalido, match="al menos una fila"):
        ancap_gas.resumen([])


def test_origen_y_sello_no_consultan_el_catalogo_al_sellar(monkeypatch, tmp_path):
    monkeypatch.setattr(catalogo, "origen", lambda dataset, *, base=catalogo.ACCIONES: {"dataset": dataset})
    assert ancap_gas.origen() == {"dataset": "ancap-ventas-gas-natural-por-zona"}

    monkeypatch.setattr(catalogo, "origen", lambda *a, **k: pytest.fail("sello() no consulta la licencia solo"))
    ruta = tmp_path / "copia.csv"
    ruta.write_bytes(b"a;b\n1;2\n")
    s = ancap_gas.sello(
        ruta, origen={"proveedor": "ANCAP", "licencia": "odc-uy", "licencia_url": "https://x/licencia.pdf"}
    )
    assert s["fuente"] == "ANCAP, ventas de gas natural"
    assert s["proveedor"] == "ANCAP" and s["licencia"] == "odc-uy"
    assert s["bytes"] == 8 and len(s["sha256"]) == 64


def test_verificar_fuente_devuelve_la_forma(monkeypatch, tmp_path):
    def descargar(destino):
        destino.write_bytes(FIXTURE.read_bytes())
        return destino

    monkeypatch.setattr(ancap_gas, "descargar", descargar)
    forma = ancap_gas.verificar_fuente(tmp_path)
    assert forma["ruta"].name == "ancap_gas.csv"
    assert forma["filas"] == 9
    assert forma["columnas"] == CAMPOS


def test_main_resumen(capsys):
    assert ancap_gas.main(["resumen", str(FIXTURE)]) == 0
    salida = capsys.readouterr().out
    assert "9 filas" in salida
    assert "6 meses (2019-01 a 2026-09)" in salida
    assert "sin interrumpible: 2" in salida


def test_main_bajar(monkeypatch, tmp_path, capsys):
    def descargar(destino):
        destino.write_bytes(FIXTURE.read_bytes())
        return destino

    monkeypatch.setattr(ancap_gas, "descargar", descargar)
    destino = tmp_path / "gas.csv"
    assert ancap_gas.main(["bajar", str(destino)]) == 0
    assert f"bajado {destino}" in capsys.readouterr().out


@pytest.mark.red
def test_el_archivo_real_de_ancap_gas(tmp_path):
    """El archivo real, medido el 2026-12-28: 8.745 bytes, sha256 1a40253b…, 186 filas (93 meses ×
    2 zonas de 2019-01 a 2026-09), 2 filas de 5 campos y 78 ceros en interrumpible. Si esto
    cambia, la fuente se movió: se vuelve a medir y se actualizan el docstring y estos números."""
    from uydatos.procedencia import sha256

    destino = ancap_gas.descargar(tmp_path / "ancap_gas.csv")
    assert destino.stat().st_size == 8745
    assert sha256(destino) == "1a40253b23891528b6283a087ae998e41ea3f4caa16f9d0a101b837e5ddcbf20"
    filas = ancap_gas.leer(destino)
    r = ancap_gas.resumen(filas)
    assert r["filas"] == 186
    assert r["zonas"] == ["LITORAL", "SUR"]
    assert r["meses"] == 93
    assert (r["desde"], r["hasta"]) == ("2019-01", "2026-09")
    assert r["sin_interrumpible"] == 2
    assert r["interrumpible_cero"] == 78
    assert r["transporte_firme_m3"] == 1009348038
    assert r["transporte_interrumpible_m3"] == 136715897
    assert r["gas_consumido_m3"] == 621261028
    por = _por_clave(filas)
    assert por[(2023, 2, "LITORAL")]["transporte_interrumpible_m3"] is None
    assert por[(2023, 2, "LITORAL")]["gas_consumido_m3"] == 55148
    assert por[(2023, 3, "LITORAL")]["transporte_interrumpible_m3"] is None
    assert por[(2023, 3, "LITORAL")]["gas_consumido_m3"] == 218222
