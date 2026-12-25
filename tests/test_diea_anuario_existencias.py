"""`uydatos.diea_anuario_existencias`: existencias de vacunos y ovinos del Anuario 2026 (24/12/2026)."""

from __future__ import annotations

import warnings
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")

from uydatos import diea_anuario_existencias  # noqa: E402
from uydatos.diea_anuario_existencias import (  # noqa: E402
    COLUMNAS,
    DEPARTAMENTOS,
    AnuarioInvalido,
    leer,
    main,
)

PLANILLA = Path(__file__).parent / "fixtures" / "diea_anuario_2026_existencias_por_departamento.xlsx"
HOJA = "226_2_010"
ANIOS = list(range(2018, 2026))
FILAS = 304  # 19 departamentos x 2 especies x 8 años
# Medido el 2026-12-24 sobre el archivo real: 22.650 bytes, 54 filas x 11 columnas (A:I con datos).
BYTES = 22650
SHA256 = "1e60c62c6e886df51237f88dc7e0ebd20fe1dc7431ea5cdb158a9fe349e9dda3"


@pytest.fixture(scope="module")
def filas() -> list[dict]:
    return leer(PLANILLA)


def _retocada(tmp_path: Path, cambio) -> Path:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        libro = openpyxl.load_workbook(PLANILLA)
    cambio(libro[HOJA], libro)
    p = tmp_path / "existencias.xlsx"
    libro.save(p)
    return p


def _fila_de(h, departamento: str, especie: str) -> int:
    """La fila 1-based del departamento dentro del bloque de `especie`."""
    inicio, fin = (9, 27) if especie == "vacunos" else (32, 50)
    for n in range(inicio, fin + 1):
        if h.cell(row=n, column=1).value == departamento:
            return n
    raise AssertionError((departamento, especie))


def _por_clave(filas: list[dict]) -> dict[tuple[int, str, str], float | None]:
    return {(f["anio"], f["especie"], f["departamento"]): f["miles_cabezas"] for f in filas}


def test_trae_304_filas_de_19_departamentos_2_especies_y_8_anios(filas):
    assert len(filas) == FILAS
    assert list(filas[0]) == list(COLUMNAS) == ["anio", "especie", "departamento", "miles_cabezas"]
    assert sorted({f["anio"] for f in filas}) == ANIOS
    assert {f["especie"] for f in filas} == {"vacunos", "ovinos"}
    assert {f["departamento"] for f in filas} == set(DEPARTAMENTOS)
    assert len(DEPARTAMENTOS) == 19
    assert len({(f["anio"], f["especie"], f["departamento"]) for f in filas}) == FILAS


def test_los_valores_de_2025_son_los_del_cuadro_10(filas):
    por = _por_clave(filas)
    assert por[(2025, "vacunos", "Tacuarembó")] == pytest.approx(1058.172, abs=1e-3)
    assert por[(2025, "ovinos", "Salto")] == pytest.approx(1032.092, abs=1e-3)
    assert por[(2025, "vacunos", "Montevideo")] == pytest.approx(2.509, abs=1e-3)
    assert por[(2018, "vacunos", "Tacuarembó")] == 1009.0
    assert all(0 <= f["miles_cabezas"] for f in filas)


def test_el_anio_es_el_de_la_declaracion_al_30_de_junio_y_se_exige_la_nota(tmp_path):
    """La nota define el año agrícola; sin ella el año sería ambiguo y se rechaza el archivo."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        h = openpyxl.load_workbook(PLANILLA, data_only=True)[HOJA]
    assert h["A3"].value.startswith("Cuadro 10. Existencias de vacunos y ovinos")
    assert h["A53"].value == "(1) Al 30 de junio de cada año."
    assert h["A52"].value == "Fuente: Elaborado por MGAP-DIEA en base a la Declaración Jurada de DICOSE."

    def borrar_nota(sheet, _libro):
        sheet["A53"].value = None

    with pytest.raises(AnuarioInvalido, match="Al 30 de junio"):
        leer(_retocada(tmp_path, borrar_nota))


def test_los_totales_publicados_de_2018_no_suman_los_departamentos_por_uno():
    """Medido: 2018 total 11.468 vs suma 11.467 (vacunos) y 6.399 vs 6.398 (ovinos); 2019+ cierran."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        h = openpyxl.load_workbook(PLANILLA, data_only=True)[HOJA]
    for col_anio in (2, 3):
        vacunos_total = h.cell(row=7, column=col_anio).value
        vacunos_suma = sum(h.cell(row=n, column=col_anio).value for n in range(9, 28))
        ovinos_total = h.cell(row=30, column=col_anio).value
        ovinos_suma = sum(h.cell(row=n, column=col_anio).value for n in range(32, 51))
        if col_anio == 2:
            assert (vacunos_total - vacunos_suma, ovinos_total - ovinos_suma) == (1, 1)
        else:
            assert vacunos_total - vacunos_suma == pytest.approx(0.0, abs=1e-6)
            assert ovinos_total - ovinos_suma == pytest.approx(0.0, abs=1e-6)


def test_los_dos_bloques_ordenan_los_departamentos_distinto():
    """Vacunos arranca por Tacuarembó y ovinos por Salto: el orden no identifica al departamento."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        h = openpyxl.load_workbook(PLANILLA, data_only=True)[HOJA]
    assert h["A9"].value == "Tacuarembó"
    assert h["A32"].value == "Salto"


def test_la_cabecera_se_localiza_por_texto_aunque_sobre_una_columna_vacia(tmp_path):
    """No se adivinan columnas por posición: con una columna vacía insertada, sigue leyendo 304 filas."""

    def insertar(sheet, _libro):
        sheet.insert_cols(2)

    filas = leer(_retocada(tmp_path, insertar))
    assert len(filas) == FILAS
    assert _por_clave(filas)[(2025, "vacunos", "Tacuarembó")] == pytest.approx(1058.172, abs=1e-3)


def test_un_titulo_que_no_es_el_del_cuadro_10_se_rechaza(tmp_path):
    def cambiar(sheet, _libro):
        sheet["A3"].value = "Cuadro 11. Existencias de vacunos y ovinos"

    with pytest.raises(AnuarioInvalido, match="Cuadro 10"):
        leer(_retocada(tmp_path, cambiar))


def test_una_cabecera_sin_anios_se_rechaza(tmp_path):
    def borrar(sheet, _libro):
        for col in range(2, 10):
            sheet.cell(row=5, column=col).value = None

    with pytest.raises(AnuarioInvalido, match="años"):
        leer(_retocada(tmp_path, borrar))


def test_un_anio_que_falta_en_la_cabecera_se_rechaza(tmp_path):
    def saltar(sheet, _libro):
        sheet["I5"].value = 2027  # 2018..2024 y 2027: falta 2026

    with pytest.raises(AnuarioInvalido, match="consecutiv"):
        leer(_retocada(tmp_path, saltar))


def test_un_bloque_sin_total_se_rechaza(tmp_path):
    def quitar(sheet, _libro):
        sheet["A7"].value = "TOTAL"

    with pytest.raises(AnuarioInvalido, match="TOTAL VACUNOS"):
        leer(_retocada(tmp_path, quitar))


def test_un_departamento_desconocido_se_rechaza(tmp_path):
    def cambiar(sheet, _libro):
        sheet["A9"].value = "Atlántida"

    with pytest.raises(AnuarioInvalido, match="Atlántida"):
        leer(_retocada(tmp_path, cambiar))


def test_un_departamento_repetido_dentro_del_bloque_se_rechaza(tmp_path):
    def repetir(sheet, _libro):
        sheet["A10"].value = "Tacuarembó"

    with pytest.raises(AnuarioInvalido, match="Tacuarembó"):
        leer(_retocada(tmp_path, repetir))


def test_un_departamento_que_falta_se_rechaza(tmp_path):
    def borrar(sheet, _libro):
        sheet.delete_rows(27)

    with pytest.raises(AnuarioInvalido, match="Montevideo"):
        leer(_retocada(tmp_path, borrar))


@pytest.mark.parametrize("valor", [-1, "mucho", True, 25000])
def test_un_valor_fuera_de_contrato_se_rechaza(tmp_path, valor):
    def cambiar(sheet, _libro):
        sheet.cell(row=_fila_de(sheet, "Tacuarembó", "vacunos"), column=9).value = valor

    with pytest.raises(AnuarioInvalido, match="miles de cabezas"):
        leer(_retocada(tmp_path, cambiar))


def test_un_valor_infinito_se_rechaza(monkeypatch):
    """openpyxl no guarda un inf de verdad en el XLSX: se inyecta en las filas ya leídas."""
    from uydatos import hojas

    filas = hojas.leer(PLANILLA, HOJA)
    filas[8][8] = float("inf")
    monkeypatch.setattr(diea_anuario_existencias.hojas, "leer", lambda ruta, hoja=None: filas)
    with pytest.raises(AnuarioInvalido, match="miles de cabezas"):
        leer(PLANILLA)


@pytest.mark.parametrize("valor", [None, "", "…", "-", "s/d", "S/D"])
def test_un_vacio_es_none_y_nunca_cero(tmp_path, valor):
    def cambiar(sheet, _libro):
        sheet.cell(row=_fila_de(sheet, "Tacuarembó", "vacunos"), column=9).value = valor

    filas = leer(_retocada(tmp_path, cambiar))
    assert _por_clave(filas)[(2025, "vacunos", "Tacuarembó")] is None


def test_un_total_que_no_cierra_con_sus_departamentos_se_rechaza(tmp_path):
    def cambiar(sheet, _libro):
        sheet.cell(row=_fila_de(sheet, "Tacuarembó", "vacunos"), column=9).value = 2000

    with pytest.raises(AnuarioInvalido, match="total"):
        leer(_retocada(tmp_path, cambiar))


def test_una_hoja_distinta_se_rechaza(tmp_path):
    p = tmp_path / "x.xlsx"
    libro = openpyxl.Workbook()
    libro.active.title = "OTRA"
    libro.save(p)
    with pytest.raises(AnuarioInvalido, match="no tiene la hoja"):
        leer(p)


def test_algo_que_no_es_una_planilla_se_rechaza(tmp_path):
    p = tmp_path / "x.xlsx"
    p.write_text("<html>Error</html>", encoding="utf-8")
    with pytest.raises(AnuarioInvalido, match="no es un XLSX"):
        leer(p)


def test_la_descarga_usa_la_url_medida(monkeypatch, tmp_path):
    visto = {}

    def bajar(url, destino):
        visto["url"] = url
        return destino

    monkeypatch.setattr(diea_anuario_existencias.red, "bajar", bajar)
    diea_anuario_existencias.descargar(tmp_path / "e.xlsx")
    assert visto["url"] == diea_anuario_existencias.URL


def test_el_sello_no_inventa_licencia():
    s = diea_anuario_existencias.sello(PLANILLA, filas=FILAS)
    assert s["licencia"] is None and s["licencia_url"] is None
    assert s["filas"] == FILAS and s["sha256"] == SHA256 and s["bytes"] == BYTES
    assert s["url"] == diea_anuario_existencias.URL


def test_verificar_fuente_devuelve_la_forma(monkeypatch, tmp_path):
    monkeypatch.setattr(diea_anuario_existencias, "descargar", lambda destino: PLANILLA)
    forma = diea_anuario_existencias.verificar_fuente(tmp_path)
    assert forma["filas"] == FILAS
    assert forma["columnas"] == list(COLUMNAS)
    assert forma["ruta"] == PLANILLA


def test_la_linea_de_comandos(capsys):
    assert main(["ver", str(PLANILLA), "2025", "Tacuarembó"]) == 0
    salida = capsys.readouterr().out
    assert "vacunos" in salida and "1058.172" in salida
    assert main(["ver", "no_existe.xlsx", "2025"]) == 1


@pytest.mark.red
def test_el_control_semanal_lee_la_fuente_real(verificar_real):
    """Medido el 2026-12-24: 304 filas, 4 columnas, 22.650 bytes, sha256 1e60c62c…"""
    r = verificar_real("diea_anuario_existencias")
    assert r["filas"] == FILAS
    assert r["columnas"] == list(COLUMNAS)
    assert r["bytes"] == BYTES
    assert r["sha256"] == SHA256
