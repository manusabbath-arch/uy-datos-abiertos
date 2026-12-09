"""`uydatos.diea_tierra`: precio de la tierra de DIEA, con los XLSX reales del catálogo (09/12/2026)."""

from __future__ import annotations

import warnings
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")

from uydatos import diea_tierra  # noqa: E402
from uydatos.diea_tierra import (  # noqa: E402
    DEPARTAMENTOS,
    TierraInvalido,
    leer,
    main,
    por_anio,
    precio_por_ha,
)

FIXTURES = Path(__file__).parent / "fixtures"
ARRENDAMIENTOS = FIXTURES / "diea_arrendamientos_por_departamento.xlsx"
COMPRAVENTAS = FIXTURES / "diea_compraventas_por_semestre_anio_y_departamento.xlsx"
CSV_COMPRAVENTAS = FIXTURES / "diea_compraventas_por_semestre_anio_y_departamento.csv"

#: Cuadro 3 del comunicado «Arrendamientos 2025» del MGAP (09/09/2026): contratos, hectáreas y miles de USD.
CUADRO_3 = {
    "Artigas": (157, 100589, 8324),
    "Canelones": (85, 6714, 1204),
    "Cerro Largo": (143, 53508, 5110),
    "Colonia": (313, 36574, 8881),
    "Durazno": (137, 41346, 5365),
    "Flores": (87, 21538, 3373),
    "Florida": (240, 50549, 7828),
    "Lavalleja": (101, 21222, 2087),
    "Maldonado": (42, 5141, 504),
    "Paysandú": (172, 105033, 13368),
    "Río Negro": (108, 59501, 9121),
    "Rivera": (96, 29347, 2830),
    "Rocha": (224, 57335, 6633),
    "Salto": (161, 98795, 8442),
    "San José": (186, 24856, 5903),
    "Soriano": (276, 78572, 20202),
    "Tacuarembó": (191, 69154, 6797),
    "Treinta y Tres": (112, 40923, 3973),
}


@pytest.fixture(scope="module")
def arrendamientos() -> list[dict]:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return leer(ARRENDAMIENTOS, "arrendamientos")


@pytest.fixture(scope="module")
def compraventas() -> list[dict]:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return leer(COMPRAVENTAS, "compraventas")


def _retocada(tmp_path: Path, origen: Path, cambio) -> Path:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        libro = openpyxl.load_workbook(origen)
    cambio(libro[libro.sheetnames[0]])
    p = tmp_path / "t.xlsx"
    libro.save(p)
    return p


def test_trae_las_filas_de_los_dos_datasets(arrendamientos, compraventas):
    assert (len(arrendamientos), len(compraventas)) == (817, 911)
    assert {f["depto"] for f in arrendamientos} == set(DEPARTAMENTOS) - {10}  # sin Montevideo
    assert {f["depto"] for f in compraventas} == set(DEPARTAMENTOS)


def test_los_totales_de_2025_son_los_del_comunicado_del_mgap(arrendamientos):
    (a,) = [x for x in por_anio(arrendamientos) if x["anio"] == 2025]
    assert a["contratos"] == 2831
    assert round(a["hectareas"]) == 900696
    assert round(a["monto_usd"] / 1000) == 119945
    assert round(a["precio_usd_ha"]) == 133  # USD por hectárea y por año


def test_el_primer_semestre_de_2025_es_el_del_comunicado(arrendamientos):
    sem1 = [f for f in arrendamientos if f["anio"] == 2025 and f["semestre"] == 1]
    assert sum(f["contratos"] for f in sem1) == 1251
    assert round(sum(f["hectareas"] for f in sem1)) == 385593
    assert round(sum(f["monto_usd"] for f in sem1) / 1000) == 49960


def test_los_18_departamentos_coinciden_con_el_cuadro_3_del_mgap(arrendamientos):
    """Verifica la correspondencia código -> nombre: 1 a 19 por orden alfabético."""
    for nombre, esperado in CUADRO_3.items():
        filas = [f for f in arrendamientos if f["departamento"] == nombre and f["anio"] == 2025]
        obtenido = (
            sum(f["contratos"] for f in filas),
            round(sum(f["hectareas"] for f in filas)),
            round(sum(f["monto_usd"] for f in filas) / 1000),
        )
        assert obtenido == esperado, nombre
    assert len(CUADRO_3) == 18


def test_el_semestre_999_es_sin_dato_y_se_suma_al_total_del_anio(arrendamientos):
    d2006 = [f for f in arrendamientos if f["anio"] == 2006]
    assert d2006 and all(f["semestre"] is None for f in d2006)  # antes de 2007 solo hay año entero
    durazno = {f["semestre"]: f["contratos"] for f in arrendamientos if f["depto"] == 5 and f["anio"] == 2007}
    assert durazno == {1: 84, 2: 102, None: 1}
    (a,) = [x for x in por_anio(arrendamientos, depto=5) if x["anio"] == 2007]
    assert (a["contratos"], a["semestres"]) == (187, [1, 2, None])


def test_una_fila_que_falta_no_se_rellena_con_cero(compraventas):
    """Montevideo tiene 2 de 52 semestres: el resto no existe, no es cero."""
    mvd = [f for f in compraventas if f["depto"] == 10]
    assert len(mvd) == 2
    assert all(f["contratos"] > 0 and f["monto_usd"] > 0 for f in compraventas)


def test_el_csv_de_compraventas_no_trae_el_departamento_y_parte_los_decimales():
    lineas = CSV_COMPRAVENTAS.read_text(encoding="utf-8").splitlines()
    assert lineas[0] == 'ano,"Sem",montous_sum,suptran_sum,cuenta_sum'  # sin departamento
    assert lineas[1] == '2000,"1",2970306,00,10589,00,28'
    assert len(lineas[1].split(",")) == 7  # 5 valores en 7 campos: la coma decimal parte cada número


def test_el_csv_no_se_acepta_en_lugar_del_xlsx():
    with pytest.raises(TierraInvalido, match="no es un XLSX"):
        leer(CSV_COMPRAVENTAS, "compraventas")


def test_una_cabecera_sin_departamento_se_rechaza_con_la_pista_del_csv(tmp_path):
    def quitar(h):
        h.delete_cols(1)

    with pytest.raises(TierraInvalido, match="el CSV de compraventas no trae el departamento"):
        leer(_retocada(tmp_path, COMPRAVENTAS, quitar), "compraventas")


def test_los_nombres_de_columna_de_un_archivo_no_valen_para_el_otro():
    with pytest.raises(TierraInvalido, match="la cabecera es"):
        leer(ARRENDAMIENTOS, "compraventas")


def test_un_tipo_desconocido_se_rechaza():
    with pytest.raises(TierraInvalido, match="compraventas o arrendamientos"):
        leer(ARRENDAMIENTOS, "otro")


@pytest.mark.parametrize(
    "celda, valor, motivo",
    [
        ((2, 1), 20, "no es un código de 1 a 19"),
        ((2, 1), 1.5, "no es un entero"),
        ((2, 2), 1850, "no es razonable"),
        ((2, 3), "3", "no es 1, 2 ni 999"),
        ((2, 4), -1, "no es un número finito y no negativo"),
        ((2, 4), "mucho", "no es un número finito y no negativo"),
        ((2, 6), 0, "no es positivo"),
        ((2, 5), None, "celdas vacías"),
    ],
)
def test_una_fila_rara_se_rechaza(tmp_path, celda, valor, motivo):
    def cambiar(h):
        h.cell(row=celda[0], column=celda[1]).value = valor

    with pytest.raises(TierraInvalido, match=motivo):
        leer(_retocada(tmp_path, ARRENDAMIENTOS, cambiar), "arrendamientos")


def test_una_fila_repetida_se_rechaza(tmp_path):
    def repetir(h):
        for col in range(1, 7):
            h.cell(row=3, column=col).value = h.cell(row=2, column=col).value

    with pytest.raises(TierraInvalido, match="aparece dos veces"):
        leer(_retocada(tmp_path, ARRENDAMIENTOS, repetir), "arrendamientos")


def test_el_precio_por_hectarea_con_cero_hectareas_es_none():
    assert precio_por_ha(1000.0, 0.0) is None
    assert precio_por_ha(1000.0, 10.0) == 100.0


def test_el_monto_de_compraventas_de_2025_da_un_precio_de_miles_de_dolares_por_hectarea(compraventas):
    (a,) = [x for x in por_anio(compraventas) if x["anio"] == 2025]
    assert (a["contratos"], round(a["hectareas"])) == (1718, 258942)
    assert 3000 < a["precio_usd_ha"] < 6000


def test_la_url_vigente_se_elige_por_el_nombre_del_archivo(monkeypatch):
    import uydatos.catalogo as catalogo

    monkeypatch.setattr(
        catalogo,
        "recursos",
        lambda dataset: [
            {"url": "https://x/r1/download/otro.xlsx"},
            {"url": f"https://x/r2/download/{diea_tierra.NOMBRE_ARRENDAMIENTOS}"},
        ],
    )
    assert diea_tierra.url_vigente("arrendamientos").endswith("/r2/download/arrendamientos-por-departamento.xlsx")


def test_sin_catalogo_se_usa_la_ultima_url_conocida(monkeypatch):
    import uydatos.catalogo as catalogo

    def cae(dataset):
        raise OSError("sin red")

    monkeypatch.setattr(catalogo, "recursos", cae)
    assert diea_tierra.url_vigente("compraventas") == diea_tierra.URL_COMPRAVENTAS


def test_dos_recursos_con_el_mismo_nombre_se_rechazan(monkeypatch):
    import uydatos.catalogo as catalogo

    nombre = diea_tierra.NOMBRE_COMPRAVENTAS
    monkeypatch.setattr(
        catalogo, "recursos", lambda d: [{"url": f"https://x/a/{nombre}"}, {"url": f"https://x/b/{nombre}"}]
    )
    with pytest.raises(TierraInvalido, match="2 recursos llamados"):
        diea_tierra.url_vigente("compraventas")


def test_la_descarga_usa_la_url_vigente(monkeypatch, tmp_path):
    visto = {}
    monkeypatch.setattr(diea_tierra, "url_vigente", lambda tipo: f"https://x/{tipo}.xlsx")

    def bajar(url, destino):
        visto["url"] = url
        return destino

    monkeypatch.setattr(diea_tierra.red, "bajar", bajar)
    diea_tierra.descargar("arrendamientos", tmp_path / "a.xlsx")
    assert visto["url"] == "https://x/arrendamientos.xlsx"


def test_la_linea_de_comandos_resume_un_departamento(capsys):
    assert main(["resumen", "arrendamientos", str(ARRENDAMIENTOS), "soriano"]) == 0
    assert "2025 276 contratos" in capsys.readouterr().out


def test_la_linea_de_comandos_rechaza_un_departamento_inexistente(capsys):
    assert main(["resumen", "arrendamientos", str(ARRENDAMIENTOS), "Atlantida"]) == 1
    assert "rechazado" in capsys.readouterr().err


@pytest.mark.parametrize("valor, esperado", [(1.0, 1), (2.0, 2), (999.0, None), (1, 1), ("2", 2)])
def test_el_semestre_numerico_entero_se_acepta_igual_que_el_texto(tmp_path, valor, esperado):
    def cambiar(h):
        h.cell(row=2, column=3).value = valor

    filas = leer(_retocada(tmp_path, ARRENDAMIENTOS, cambiar), "arrendamientos")
    assert filas[0]["semestre"] == esperado


@pytest.mark.parametrize("valor", [True, 1.5, 3.0])
def test_un_semestre_booleano_fraccionario_o_desconocido_se_rechaza(tmp_path, valor):
    def cambiar(h):
        h.cell(row=2, column=3).value = valor

    with pytest.raises(TierraInvalido, match="no es 1, 2 ni 999"):
        leer(_retocada(tmp_path, ARRENDAMIENTOS, cambiar), "arrendamientos")


def test_el_sello_registra_la_url_con_que_se_bajo_la_copia_y_no_la_de_respaldo():
    from uydatos import diea_tierra

    url = "https://x/recurso-nuevo/arrendamientos-por-departamento.xlsx"
    assert diea_tierra.sello(ARRENDAMIENTOS, "arrendamientos", url=url)["url"] == url
    assert diea_tierra.sello(ARRENDAMIENTOS, "arrendamientos")["url"] == diea_tierra.URL_ARRENDAMIENTOS
