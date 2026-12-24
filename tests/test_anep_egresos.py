"""Tests de `uydatos.anep_egresos`: los tres XLSX reales de ANEP (medidos el 24/12/2026) y copias retocadas.

Fixtures reales en `tests/fixtures/anep_egresos_indi{1,2,4}.xlsx`: 61.875, 61.986 y 62.611 bytes,
sha256 `c42e5f09...`, `dfa2cba4...` y `4c643009...`. Las copias retocadas se arman en `tmp_path` sobre
Primaria, que no trae fórmulas, y no se inventan datos que digan ser reales.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")

from uydatos import anep_egresos as ae  # noqa: E402
from uydatos import red, verificar  # noqa: E402
from uydatos.anep_egresos import AnepEgresosInvalido, leer  # noqa: E402

FIX = Path(__file__).parent / "fixtures"
INDI1 = FIX / "anep_egresos_indi1.xlsx"
INDI2 = FIX / "anep_egresos_indi2.xlsx"
INDI4 = FIX / "anep_egresos_indi4.xlsx"
RUTAS = {"primaria_6to": INDI1, "ciclo_basico": INDI2, "bachillerato": INDI4}
SHA = {
    "primaria_6to": "c42e5f09f52fef5a4f60ce2899f5d63e36bc7ee2640c7cdf3935426f64aebf2b",
    "ciclo_basico": "dfa2cba4664df54a6eda244740a117a66abdedd226ee44c81114be96a604a9fc",
    "bachillerato": "4c643009a30851dccba26ab320c01338c22de7c60ce75d0b1bcc812dcd18cbd2",
}
BYTES = {"primaria_6to": 61875, "ciclo_basico": 61986, "bachillerato": 62611}
COLUMNAS = ["nivel", "anio", "departamento", "es_total", "egresados", "nota_anio"]
INTERIOR = [
    "Artigas",
    "Canelones",
    "Cerro Largo",
    "Colonia",
    "Durazno",
    "Flores",
    "Florida",
    "Lavalleja",
    "Maldonado",
    "Paysandú",
    "Río Negro",
    "Rivera",
    "Rocha",
    "Salto",
    "San José",
    "Soriano",
    "Tacuarembó",
    "Treinta y Tres",
]
DEPARTAMENTOS = ["Montevideo", *INTERIOR]


@pytest.fixture(scope="module")
def datos() -> dict:
    return leer(RUTAS, incluir_totales=True)


@pytest.fixture(scope="module")
def sin_totales() -> dict:
    return leer(RUTAS)


def _retocada(tmp_path: Path, cambio, origen: Path = INDI1, nombre: str = "primaria.xlsx") -> Path:
    libro = openpyxl.load_workbook(origen)
    cambio(libro[libro.sheetnames[0]])
    ruta = tmp_path / nombre
    libro.save(ruta)
    libro.close()
    return ruta


def _primaria(ruta: Path) -> dict:
    return leer({"primaria_6to": ruta}, nivel="primaria_6to", incluir_totales=True)


def _fila(leido: dict, nivel: str, anio: int, departamento: str) -> dict:
    return next(
        f for f in leido["filas"] if f["nivel"] == nivel and f["anio"] == anio and f["departamento"] == departamento
    )


def test_lee_los_tres_niveles_con_totales_y_sin_totales(datos, sin_totales):
    assert len(datos["filas"]) == 11 * 21 + 9 * 21 + 8 * 21 == 588
    assert len(sin_totales["filas"]) == 11 * 19 + 9 * 19 + 8 * 19 == 532
    assert all(list(f) == COLUMNAS for f in datos["filas"])
    assert set(datos["procedencia"]) == set(RUTAS)
    for nivel, ruta in RUTAS.items():
        s = datos["procedencia"][nivel]
        assert s["sha256"] == SHA[nivel]
        assert s["bytes"] == ruta.stat().st_size
        assert s["url"] == ae.URLS[nivel]
        assert s["fuente"].startswith("ANEP")


def test_anios_medidos_por_nivel(datos):
    anios = {nivel: sorted({f["anio"] for f in datos["filas"] if f["nivel"] == nivel}) for nivel in RUTAS}
    assert anios["primaria_6to"] == list(range(2015, 2026))
    assert anios["ciclo_basico"] == list(range(2017, 2026))
    assert anios["bachillerato"] == list(range(2018, 2026))
    assert all(isinstance(f["anio"], int) for f in datos["filas"])


def test_redondea_los_decimales_de_excel_a_enteros(datos):
    # 2017 Total: 39462.99999999999; 2015 Montevideo: 12398.999999999998; 2015 Canelones: 7048.000000000004.
    assert _fila(datos, "primaria_6to", 2017, "Total")["egresados"] == 39463
    assert _fila(datos, "primaria_6to", 2015, "Montevideo")["egresados"] == 12399
    assert _fila(datos, "primaria_6to", 2015, "Canelones")["egresados"] == 7048
    assert _fila(datos, "primaria_6to", 2015, "Flores")["egresados"] == 376
    assert all(type(f["egresados"]) is int for f in datos["filas"])


def test_el_sufijo_de_la_columna_va_a_nota_anio(datos):
    for nivel, anios_con_b in {
        "primaria_6to": set(),
        "ciclo_basico": {2020, 2021},
        "bachillerato": {2020, 2021},
    }.items():
        for f in datos["filas"]:
            if f["nivel"] != nivel:
                continue
            esperada = "b" if f["anio"] in anios_con_b else None
            assert f["nota_anio"] == esperada, f
    assert _fila(datos, "bachillerato", 2020, "Montevideo")["nota_anio"] == "b"


def test_19_departamentos_por_anio_y_nivel_y_agregados_marcados(datos, sin_totales):
    for nivel in RUTAS:
        anios = sorted({f["anio"] for f in datos["filas"] if f["nivel"] == nivel})
        for anio in anios:
            filas = [f for f in sin_totales["filas"] if f["nivel"] == nivel and f["anio"] == anio]
            assert len(filas) == 19
            assert {f["departamento"] for f in filas} == set(DEPARTAMENTOS)
            assert all(f["es_total"] is False for f in filas)
            con_totales = [f for f in datos["filas"] if f["nivel"] == nivel and f["anio"] == anio]
            assert len(con_totales) == 21
            assert {f["departamento"] for f in con_totales if f["es_total"]} == {"Total", "Interior"}
            assert "MONTEVIDEO" not in {f["departamento"] for f in datos["filas"]}


def test_consistencia_total_montevideo_mas_interior_y_suma_departamentos(datos):
    for nivel in RUTAS:
        for anio in sorted({f["anio"] for f in datos["filas"] if f["nivel"] == nivel}):
            filas = {
                f["departamento"]: f["egresados"] for f in datos["filas"] if f["nivel"] == nivel and f["anio"] == anio
            }
            assert filas["Total"] == filas["Montevideo"] + filas["Interior"], (nivel, anio)
            assert filas["Interior"] == sum(filas[d] for d in INTERIOR), (nivel, anio)


def test_valores_reales_conocidos(datos):
    assert _fila(datos, "primaria_6to", 2015, "Total")["egresados"] == 41993
    assert _fila(datos, "primaria_6to", 2025, "Total")["egresados"] == 39575
    assert _fila(datos, "ciclo_basico", 2017, "Total")["egresados"] == 24456
    assert _fila(datos, "ciclo_basico", 2025, "Total")["egresados"] == 27084
    assert _fila(datos, "bachillerato", 2018, "Total")["egresados"] == 9738
    assert _fila(datos, "bachillerato", 2025, "Total")["egresados"] == 13836


def test_filtros_por_nivel_departamento_y_anio():
    solo_bach = leer(RUTAS, nivel="bachillerato")
    assert len(solo_bach["filas"]) == 8 * 19
    assert {f["nivel"] for f in solo_bach["filas"]} == {"bachillerato"}

    montevideo = leer(RUTAS, departamento="montevideo")
    assert len(montevideo["filas"]) == 11 + 9 + 8
    assert {f["departamento"] for f in montevideo["filas"]} == {"Montevideo"}
    assert all(not f["es_total"] for f in montevideo["filas"])

    anio_2020 = leer(RUTAS, anio=2020)
    assert len(anio_2020["filas"]) == 3 * 19
    assert {f["anio"] for f in anio_2020["filas"]} == {2020}
    assert _fila(leer(RUTAS, nivel="bachillerato", anio=2020), "bachillerato", 2020, "Montevideo")["egresados"] == 2979

    rango = leer(RUTAS, desde=2020, hasta=2022)
    assert len(rango["filas"]) == 3 * 3 * 19
    assert {f["anio"] for f in rango["filas"]} == {2020, 2021, 2022}

    con_totales = leer(RUTAS, nivel="primaria_6to", anio=2015, incluir_totales=True)
    assert len(con_totales["filas"]) == 21
    assert _fila(con_totales, "primaria_6to", 2015, "Interior")["es_total"] is True

    interior = leer(RUTAS, departamento="Interior", incluir_totales=True)
    assert len(interior["filas"]) == 11 + 9 + 8
    assert {f["departamento"] for f in interior["filas"]} == {"Interior"}
    assert all(f["es_total"] for f in interior["filas"])


def test_filtros_invalidos():
    with pytest.raises(AnepEgresosInvalido, match="nivel desconocido"):
        leer(RUTAS, nivel="terciario")
    with pytest.raises(AnepEgresosInvalido, match="departamento desconocido"):
        leer(RUTAS, departamento="Lavalle")
    with pytest.raises(AnepEgresosInvalido, match="incluir_totales"):
        leer(RUTAS, departamento="Interior")
    with pytest.raises(AnepEgresosInvalido, match="año"):
        leer(RUTAS, anio="2020")
    with pytest.raises(AnepEgresosInvalido, match="año"):
        leer(RUTAS, anio=True)
    with pytest.raises(AnepEgresosInvalido, match="al revés"):
        leer(RUTAS, desde=2022, hasta=2020)
    with pytest.raises(AnepEgresosInvalido, match="año|anio"):
        leer(RUTAS, anio=2020, desde=2020)
    with pytest.raises(AnepEgresosInvalido, match="sin filas"):
        leer(RUTAS, anio=2014)
    with pytest.raises(AnepEgresosInvalido, match="sin filas"):
        leer(RUTAS, nivel="ciclo_basico", anio=2015)


def test_lee_un_solo_archivo_si_el_nombre_o_el_nivel_lo_dicen():
    leido = leer(INDI4)
    assert leido["filas"]
    assert {f["nivel"] for f in leido["filas"]} == {"bachillerato"}
    assert set(leido["procedencia"]) == {"bachillerato"}
    con_nivel = leer(INDI1, nivel="primaria_6to")
    assert {f["nivel"] for f in con_nivel["filas"]} == {"primaria_6to"}


def test_archivo_o_nivel_faltante(tmp_path):
    with pytest.raises(AnepEgresosInvalido, match="falta"):
        leer(tmp_path)
    with pytest.raises(AnepEgresosInvalido, match="falta"):
        leer({"primaria_6to": INDI1})
    with pytest.raises(AnepEgresosInvalido, match="nivel"):
        ruta = tmp_path / "cualquiera.xlsx"
        shutil.copyfile(INDI1, ruta)
        leer(ruta)


def test_rechaza_una_planilla_que_no_es_xlsx(tmp_path):
    ruta = tmp_path / "primaria.xlsx"
    ruta.write_text("<html>Error 503</html>", encoding="utf-8")
    with pytest.raises(AnepEgresosInvalido, match="no es un XLSX"):
        _primaria(ruta)


def test_rechaza_si_no_encuentra_el_encabezado_de_anios(tmp_path):
    def borrar(hoja):
        for col in range(1, hoja.max_column + 1):
            hoja.cell(row=4, column=col).value = None

    with pytest.raises(AnepEgresosInvalido, match="encabezado"):
        _primaria(_retocada(tmp_path, borrar))


def test_rechaza_un_anio_repetido_en_el_encabezado(tmp_path):
    def repetir(hoja):
        hoja.cell(row=4, column=3).value = 2015

    with pytest.raises(AnepEgresosInvalido, match="repite|repetido"):
        _primaria(_retocada(tmp_path, repetir))


def test_rechaza_anios_no_correlativos(tmp_path):
    def saltar(hoja):
        hoja.cell(row=4, column=12).value = 2027

    with pytest.raises(AnepEgresosInvalido, match="correlativ"):
        _primaria(_retocada(tmp_path, saltar))


@pytest.mark.parametrize(
    "valor, mensaje",
    [
        (12.5, "no es un n.mero entero"),
        ("s/d", "no es un n.mero entero"),
        (None, "no es un n.mero entero"),
        (-5, "negativo"),
    ],
)
def test_rechaza_un_valor_invalido(tmp_path, valor, mensaje):
    def romper(hoja):
        hoja.cell(row=8, column=2).value = valor

    with pytest.raises(AnepEgresosInvalido, match=mensaje):
        _primaria(_retocada(tmp_path, romper))


def test_rechaza_un_departamento_desconocido(tmp_path):
    def cambiar(hoja):
        hoja.cell(row=8, column=1).value = "Nuevo Departamento"

    with pytest.raises(AnepEgresosInvalido, match="desconocido"):
        _primaria(_retocada(tmp_path, cambiar))


def test_rechaza_si_falta_un_departamento(tmp_path):
    def borrar(hoja):
        hoja.delete_rows(8)

    with pytest.raises(AnepEgresosInvalido, match="faltan departamentos"):
        _primaria(_retocada(tmp_path, borrar))


def test_rechaza_un_total_que_no_coincide(tmp_path):
    def romper(hoja):
        hoja.cell(row=6, column=2).value = 12000

    with pytest.raises(AnepEgresosInvalido, match="no coincide"):
        _primaria(_retocada(tmp_path, romper))


def test_rechaza_un_interior_que_no_es_la_suma_de_los_departamentos(tmp_path):
    def romper(hoja):
        hoja.cell(row=8, column=2).value = 1340

    with pytest.raises(AnepEgresosInvalido, match="no coincide"):
        _primaria(_retocada(tmp_path, romper))


def test_detiene_la_lectura_antes_de_fuente_y_notas(datos):
    departamentos = {f["departamento"] for f in datos["filas"]}
    assert not any(d.startswith("Fuente") or d.lower().startswith("nota") for d in departamentos)
    assert "Administración Nacional" not in departamentos


def test_sello_infiere_o_recibe_el_nivel():
    s = ae.sello(INDI1, filas=231)
    assert s["url"] == ae.URLS["primaria_6to"]
    assert s["sha256"] == SHA["primaria_6to"]
    assert s["bytes"] == BYTES["primaria_6to"]
    assert s["filas"] == 231
    assert s["fuente"].startswith("ANEP")
    assert ae.sello(INDI2, nivel="ciclo_basico")["url"] == ae.URLS["ciclo_basico"]
    with pytest.raises(AnepEgresosInvalido, match="nivel"):
        ae.sello(INDI1, nivel="terciario")


def _con_red_falsa(monkeypatch, origen: dict[str, Path] = RUTAS) -> list[str]:
    pedidas: list[str] = []
    por_url = {ae.URLS[nivel]: ruta for nivel, ruta in origen.items()}

    def bajar(url, destino, **_):
        pedidas.append(url)
        shutil.copyfile(por_url[url], destino)
        return destino

    monkeypatch.setattr(red, "bajar", bajar)
    return pedidas


def test_el_control_semanal_baja_los_tres_y_devuelve_su_forma(tmp_path, monkeypatch):
    pedidas = _con_red_falsa(monkeypatch)
    r = verificar.verificar("anep_egresos", tmp_path / "salida")
    assert r["ok"], r["motivo"]
    assert pedidas == [ae.URLS[n] for n in ae.NIVELES]
    assert r["filas"] == 588
    assert r["columnas"] == COLUMNAS
    assert r["bytes"] == sum(BYTES.values()) == 186472
    assert len(r["sha256"]) == 64


def test_el_control_semanal_informa_un_archivo_roto(tmp_path, monkeypatch):
    def romper(hoja):
        hoja.cell(row=8, column=2).value = 12.5

    rota = _retocada(tmp_path, romper)
    _con_red_falsa(monkeypatch, {**RUTAS, "primaria_6to": rota})
    r = verificar.verificar("anep_egresos", tmp_path / "salida")
    assert not r["ok"]
    assert "AnepEgresosInvalido" in r["motivo"] and "entero" in r["motivo"]


def test_la_linea_de_comandos_resume_y_filtra(capsys):
    assert ae.main(["resumen", str(FIX), "--totales"]) == 0
    salida = capsys.readouterr().out
    assert "588" in salida and "primaria_6to" in salida and "bachillerato" in salida

    assert ae.main(["ver", str(FIX), "--nivel", "bachillerato", "--departamento", "Montevideo", "--anio", "2020"]) == 0
    salida = capsys.readouterr().out
    assert "bachillerato;2020;Montevideo;False;2979;b" in salida

    assert ae.main(["resumen", str(FIX), "--nivel", "terciario"]) == 1
    assert "rechazado" in capsys.readouterr().err


@pytest.mark.red
def test_la_fuente_real_conserva_la_forma_medida(tmp_path):
    """Contra los tres XLSX que publica ANEP: 588 filas, 19 departamentos por año y los agregados
    coherentes. Medido el 24/12/2026: los bytes y hashes son los de `tests/fixtures/`."""
    rutas = ae.descargar(tmp_path / "anep")
    leido = leer(rutas, incluir_totales=True)
    assert len(leido["filas"]) == 588
    for nivel in ae.NIVELES:
        assert leido["procedencia"][nivel]["sha256"] == SHA[nivel]
        assert leido["procedencia"][nivel]["bytes"] == BYTES[nivel]
    assert _fila(leido, "primaria_6to", 2015, "Total")["egresados"] == 41993
    assert _fila(leido, "bachillerato", 2025, "Total")["egresados"] == 13836
    assert _fila(leido, "bachillerato", 2020, "Montevideo")["nota_anio"] == "b"
    for nivel in ae.NIVELES:
        for anio in sorted({f["anio"] for f in leido["filas"] if f["nivel"] == nivel}):
            por_depto = {
                f["departamento"]: f["egresados"] for f in leido["filas"] if f["nivel"] == nivel and f["anio"] == anio
            }
            assert len(por_depto) == 21
            assert por_depto["Total"] == por_depto["Montevideo"] + por_depto["Interior"]
