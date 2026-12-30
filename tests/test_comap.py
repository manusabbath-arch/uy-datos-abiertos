"""`uydatos.comap`: proyectos recomendados por la COMAP (MEF).

`fixtures/comap_inventado.xlsx` tiene la forma de la planilla de 2025 con empresas y RUT inventados: una razón social
puede ser el nombre de una persona, así que no se guarda ningún recorte real. Reproduce el RUT como número y como texto,
un dígito verificador que no cierra, la cola de textos vacíos, los meses `Set-25` y `Oct-25*` y la hoja oculta.
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")

from uydatos import comap as c  # noqa: E402
from uydatos import hojas, red  # noqa: E402
from uydatos.comap import ComapInvalido  # noqa: E402

PLANILLA = Path(__file__).parent / "fixtures" / "comap_inventado.xlsx"


@pytest.fixture(scope="module")
def datos() -> dict:
    return c.leer(PLANILLA)


def _copia(tmp_path: Path, cambio) -> Path:
    libro = openpyxl.load_workbook(PLANILLA)
    cambio(libro)
    p = tmp_path / "comap.xlsx"
    libro.save(p)
    return p


def test_una_fila_por_proyecto_con_sus_tipos(datos):
    assert (datos["hoja"], len(datos["filas"])) == ("Año 2025", 5)
    f = datos["filas"][0]
    assert list(f) == list(c.COLUMNAS)
    assert (f["proyecto"], f["fecha"], f["inversion_promovida_usd"]) == ("90001", date(2025, 9, 4), 14000.25)
    assert datos["notas"] == ["*Incluye proyecto 90.004."]


def test_el_rut_sale_como_texto_venga_como_venga_y_el_malo_se_senala(datos):
    assert all(isinstance(f["rut"], str) and len(f["rut"]) == 12 for f in datos["filas"])
    assert [f["rut_estado"] for f in datos["filas"]] == ["valido", "valido", "dv_no_valida", "valido", "valido"]
    assert datos["filas"][0]["rut"] == datos["filas"][4]["rut"]


def test_el_tramite_se_unifica_y_sector_y_decreto_quedan_como_estan(datos):
    f = datos["filas"][1]
    assert (f["proyecto"], f["tramite"]) == ("90002A1", "AMPLIACIÓN")
    assert (f["sector"], f["decreto"]) == ("Comercio y Servicios", "DEC.268/020 + DEC.175/003")
    assert datos["filas"][0]["actividad"] == "ACTIVIDAD DE EJEMPLO"


def test_un_proyecto_despues_del_corte_no_se_pierde_en_silencio(tmp_path):
    def mover(libro):
        hoja = libro["Año 2025"]
        for columna in range(1, 13):
            hoja.cell(25, columna).value = hoja.cell(9, columna).value
            hoja.cell(9, columna).value = None

    with pytest.raises(ComapInvalido, match="2025-11"):
        c.leer(_copia(tmp_path, mover))


@pytest.mark.parametrize(
    "celda,valor,motivo",
    [
        ("A5", "9000X", "proyecto"),
        ("A6", "90001", "aparece dos veces"),
        ("B5", "Baja", "trámite"),
        ("C5", "04/09/2025", "fecha"),
        ("C5", datetime(2025, 9, 4, 3), "fecha"),
        ("D5", None, "RAZÓN SOCIAL"),
        ("E5", "sin RUT", "RUT"),
        ("I5", "100", "INVERSIÓN TOTAL EN UI"),
        ("K5", 0, "INVERSIÓN PROMOVIDA"),
        ("K5", 14002.25, "2025-09 no cierra"),
        ("L5", None, "trae 11 celdas"),
        ("M5", "de más", "trae 13 celdas"),
        ("E4", "CI", "no trae la cabecera"),
    ],
)
def test_una_celda_fuera_de_contrato_rechaza_la_planilla(tmp_path, celda, valor, motivo):
    def cambio(libro):
        libro["Año 2025"][celda].value = valor

    with pytest.raises(ComapInvalido, match=motivo):
        c.leer(_copia(tmp_path, cambio))


@pytest.mark.parametrize(
    "celda,valor,motivo",
    [
        ("B5", 3, "2025-09 no cierra"),
        ("C6", 25.0, "2025-10 no cierra"),
        ("B8", 6, "el total no cierra"),
        ("A5", "Xyz-25", "el mes"),
        ("A6", "Set-25", "aparece dos veces"),
        ("A8", None, "se esperaba|el mes"),
        ("A4", "Mes", "no trae la tabla"),
    ],
)
def test_la_hoja_resumen_tiene_que_cerrar(tmp_path, celda, valor, motivo):
    def cambio(libro):
        libro["Resumen"][celda].value = valor

    with pytest.raises(ComapInvalido, match=motivo):
        c.leer(_copia(tmp_path, cambio))


def test_sin_la_hoja_resumen_se_rechaza(tmp_path):
    with pytest.raises(ComapInvalido, match="Resumen"):
        c.leer(_copia(tmp_path, lambda libro: libro.remove(libro["Resumen"])))


def test_el_resumen_no_nombra_empresas_y_dice_cuanto_pesa_la_mayor(datos, capsys):
    r = c.resumen(datos["filas"])
    assert (r["filas"], r["ampliaciones"], r["ruts"], r["ruts_que_no_validan"]) == (5, 1, 4, 1)
    assert r["mayor_pct"] == 99.9
    assert r["por_ministerio"]["MIEM"] == {"filas": 2, "inversion_promovida_usd": 14500.25}
    assert c.main(["resumen", str(PLANILLA)]) == 0
    assert "INVENTADA" not in capsys.readouterr().out


def test_ver_filtra_por_rut(datos, capsys):
    assert c.main(["ver", str(PLANILLA), "--rut", datos["filas"][0]["rut"]]) == 0
    assert len(capsys.readouterr().out.splitlines()) == 2


def test_la_cobertura_va_de_la_primera_a_la_ultima_acta(datos):
    cob = c.cobertura_temporal(datos)
    assert (cob["granularidad"], cob["desde"], cob["hasta"]) == ("diaria", "2025-09-04", "2025-11-13")


def _pagina(*enlaces: tuple[str, str]) -> bytes:
    return "".join(
        f'<a class="Download" aria-label="Descargar: {titulo}" href=\'{url}\' download >' for titulo, url in enlaces
    ).encode()


def test_la_url_sale_de_la_pagina_y_los_pdf_no_cuentan(monkeypatch):
    pagina = _pagina(
        ("Proyectos primer semestre 2026 (.xlsx 126.95 KB)", "/files/a%20b.xlsx"),
        ("Proyectos año 2025 (.xlsx 6.08 MB)", "https://www.gub.uy/c.xlsx"),
        ("Proyectos año 2024 (.pdf 373.28 KB)", "/files/d.pdf"),
    )
    monkeypatch.setattr(red, "pedir", lambda url, **k: pagina)
    assert c.url_vigente() == "https://www.gub.uy/files/a%20b.xlsx"
    assert c.url_vigente(2025) == "https://www.gub.uy/c.xlsx"
    with pytest.raises(ComapInvalido, match="2024"):
        c.url_vigente(2024)


@pytest.mark.parametrize(
    "enlaces,motivo",
    [
        ((), "ninguna planilla"),
        ((("Proyectos (.xlsx 1 KB)", "/a"),), "un solo año"),
        ((("Semestre 2026 (.xlsx 1 KB)", "/a"), ("Año 2026 (.xlsx 1 KB)", "/b")), "dos planillas de 2026"),
    ],
)
def test_una_pagina_que_no_se_entiende_se_rechaza(monkeypatch, enlaces, motivo):
    monkeypatch.setattr(red, "pedir", lambda url, **k: _pagina(*enlaces))
    with pytest.raises(ComapInvalido, match=motivo):
        c.publicados()


def test_iterar_da_lo_mismo_que_leer_y_no_se_fia_del_tamano_declarado(tmp_path):
    def sin_cola(filas):
        salen = []
        for f in filas:
            f = list(f)
            while f and f[-1] is None:
                f.pop()
            salen.append(f)
        return salen

    for hoja in ("Año 2025", "Resumen"):
        assert sin_cola(hojas.iterar(PLANILLA, hoja)) == sin_cola(hojas.leer(PLANILLA, hoja))
    import zipfile

    corto = tmp_path / "corto.xlsx"
    with zipfile.ZipFile(PLANILLA) as de, zipfile.ZipFile(corto, "w") as a:
        for n in de.namelist():
            crudo = de.read(n)
            if n == "xl/worksheets/sheet1.xml":
                assert b'<dimension ref="A1:' in crudo
                fin = crudo.index(b'"', crudo.index(b'<dimension ref="A1:') + 16)
                crudo = crudo[: crudo.index(b'<dimension ref="')] + b'<dimension ref="A1:B2' + crudo[fin:]
            a.writestr(n, crudo)
    assert len(c.leer(corto)["filas"]) == 5
    with pytest.raises(hojas.HojasInvalido, match="no tiene la hoja"):
        next(hojas.iterar(PLANILLA, "Otra"))


@pytest.mark.red
def test_red_las_dos_planillas_publicadas(tmp_path):
    """2025 está cerrado: 1.207 proyectos (30/12/2026). 2026 crece: 951 hasta junio."""
    filas = c.leer(c.descargar(tmp_path / "2025.xlsx", 2025))["filas"]
    assert len(filas) == 1207 and sum(f["rut_estado"] == "dv_no_valida" for f in filas) == 7
    assert c.resumen(filas)["mayor_pct"] == 78.3
    assert len(c.leer(c.descargar(tmp_path / "ultima.xlsx"))["filas"]) >= 951
