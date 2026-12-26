"""Tests del lector de sanciones de URSEA, sin red."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from uydatos import catalogo, ursea_sanciones
from uydatos.ursea_sanciones import CAMPOS, COLUMNAS, UrseaSancionesInvalido

RAIZ = Path(__file__).resolve().parent.parent
FIXTURE = RAIZ / "tests" / "fixtures" / "ursea_sanciones_recorte.csv"
ENCABEZADO_CRUDO = "Fecha,Empresa,Resolucion,Sancion aplicada,Importe ,Moneda ,Sector,Motivo"


def _escribir(p: Path, *filas: str, encabezado: str = ENCABEZADO_CRUDO) -> Path:
    p.write_text("\n".join([encabezado, *filas]) + "\n", encoding="utf-8")
    return p


def _por_resolucion(filas: list[dict]) -> dict[str, dict]:
    return {f["resolucion"]: f for f in filas}


def test_url_vigente_elige_el_unico_csv_por_formato(monkeypatch):
    monkeypatch.setattr(
        catalogo,
        "recursos",
        lambda dataset: [
            {
                "nombre": "Registro de sanciones",
                "url": "https://x/registro.xlsx",
                "formato": "XLSX",
                "modificado": "2026-12-24T12:40:47",
            },
            {
                "nombre": "Registro de sanciones",
                "url": "https://x/registro.csv",
                "formato": "CSV",
                "modificado": "2026-12-24T12:40:49",
            },
            {
                "nombre": "Registro de sanciones",
                "url": "https://x/registro.xml",
                "formato": "XML",
                "modificado": "2026-12-24T12:40:53",
            },
        ],
    )
    assert ursea_sanciones.url_vigente() == "https://x/registro.csv"


@pytest.mark.parametrize(
    "recursos",
    [
        [{"nombre": "Registro de sanciones", "url": "https://x/registro.xlsx", "formato": "XLSX", "modificado": ""}],
        [
            {"nombre": "uno", "url": "https://x/1.csv", "formato": "CSV", "modificado": ""},
            {"nombre": "dos", "url": "https://x/2.csv", "formato": "CSV", "modificado": ""},
        ],
    ],
)
def test_url_vigente_rechaza_cero_o_dos_csv(monkeypatch, recursos):
    monkeypatch.setattr(catalogo, "recursos", lambda dataset: recursos)
    with pytest.raises(UrseaSancionesInvalido, match="se esperaba 1"):
        ursea_sanciones.url_vigente()


def test_descargar_con_url_explicita_no_consulta_el_catalogo(monkeypatch, tmp_path):
    visto = {}

    def bajar(url, destino):
        visto["url"], visto["destino"] = url, destino
        return destino

    monkeypatch.setattr(catalogo, "recursos", lambda dataset: pytest.fail("no debía consultar el catálogo"))
    monkeypatch.setattr(ursea_sanciones.red, "bajar", bajar)
    destino = tmp_path / "ursea.csv"
    assert ursea_sanciones.descargar(destino, url="https://x/datos.csv") == destino
    assert visto == {"url": "https://x/datos.csv", "destino": destino}


def test_descargar_sin_url_resuelve_el_csv_en_el_catalogo(monkeypatch, tmp_path):
    visto = {}

    def bajar(url, destino):
        visto["url"] = url
        return destino

    monkeypatch.setattr(ursea_sanciones, "url_vigente", lambda: "https://x/vigente.csv")
    monkeypatch.setattr(ursea_sanciones.red, "bajar", bajar)
    ursea_sanciones.descargar(tmp_path / "ursea.csv")
    assert visto["url"] == "https://x/vigente.csv"


class TestRecorteReal:
    """La muestra del issue: 8 filas de personas jurídicas más filas legales con fechas malformadas y
    variantes de las categóricas. Todas las filas son personas jurídicas, sin PII."""

    @pytest.fixture(scope="class")
    def filas(self) -> list[dict]:
        return ursea_sanciones.leer(FIXTURE)

    def test_lee_el_encabezado_con_espacios_al_final(self, filas):
        assert len(filas) == 22
        assert list(filas[0]) == CAMPOS
        assert COLUMNAS == [c.strip() for c in ENCABEZADO_CRUDO.split(",")]
        assert filas[0]["fecha"] == date(2026, 11, 11)
        assert filas[0]["empresa"] == "RIOGAS SA"
        assert filas[0]["importe"] == 20000

    def test_el_centinela_guion_es_none_y_conserva_el_crudo(self, filas):
        f = _por_resolucion(filas)["497/026"]
        assert f["moneda"] is None
        assert f["moneda_cruda"] == "-"
        assert f["sancion"] == "Apercibimiento"

    def test_moneda_y_sector_vacios_son_none_y_conservan_el_crudo(self, filas):
        por = _por_resolucion(filas)
        assert por["425/026"]["moneda"] is None and por["425/026"]["moneda_cruda"] == ""
        assert por["314/025"]["sector"] is None and por["314/025"]["sector_crudo"] == ""
        assert por["314/025"]["motivo"] == ""

    def test_el_importe_cero_no_es_nulo(self, filas):
        f = _por_resolucion(filas)["497/026"]
        assert f["importe"] == 0 and f["importe"] is not None

    def test_las_fechas_malformadas_quedan_en_none_y_conservan_el_crudo(self, filas):
        por = _por_resolucion(filas)
        assert por["229/023"]["fecha"] is None and por["229/023"]["fecha_cruda"] == ""
        assert por["400/023"]["fecha"] is None and por["400/023"]["fecha_cruda"] == "25/07/0202"
        assert por["553/023"]["fecha"] is None and por["553/023"]["fecha_cruda"] == "10/10/0023"
        r = ursea_sanciones.resumen(filas)
        assert r["sin_fecha"] == 3
        assert (r["fecha_min"], r["fecha_max"]) == ("2018-12-13", "2026-12-21")

    def test_normaliza_moneda_sector_y_sancion_sin_perder_el_crudo(self, filas):
        por = _por_resolucion(filas)
        alferan = por["297/026"]
        assert (alferan["moneda"], alferan["moneda_cruda"]) == ("Unidades Indexadas", "Unidades Idexadas")
        bisdur = por["340/026"]
        assert (bisdur["sector"], bisdur["sector_crudo"]) == ("Combustibles líquidos", "Combustiles líquidos")
        avicola = por["447/025 / 504/025"]
        assert (avicola["sector"], avicola["sector_crudo"]) == ("Combustibles líquidos", "Combustibles Líquidos")
        ralitor = por["460/026"]
        assert (ralitor["sector"], ralitor["sector_crudo"]) == ("Energía Eléctrica", "Electricidad")
        salvatore = por["301/019/113/020"]
        assert (salvatore["sancion"], salvatore["sancion_cruda"]) == ("Multa/sin efecto", "Multa /sin efecto")
        visuar = por["033/020 / 358/019"]
        assert (visuar["sancion"], visuar["sancion_cruda"]) == ("Multa/sin efecto", "Multa/Sin efecto")
        diamar = por["349/019 / 043/019"]
        assert diamar["sancion"] == "Multa/modificación de sanción"
        osman = por["282/020"]
        assert osman["sancion"] == "Multa y Apercibimiento"
        megal = por["375/018"]
        assert megal["moneda"] == "Dólares Norteamericanos"

    def test_resumen_del_recorte(self, filas):
        r = ursea_sanciones.resumen(filas)
        assert r["filas"] == 22
        assert r["por_sector"] == {
            "Combustibles líquidos": 8,
            "Generadores de Vapor": 6,
            "Energía Eléctrica": 4,
            "Eficiencia Energética": 3,
        }
        assert r["sector_sin_dato"] == 1
        assert r["por_moneda"] == {"Unidades Indexadas": 13, "Dólares Norteamericanos": 1}
        assert r["moneda_sin_dato"] == 8
        assert r["por_sancion"] == {
            "Monetaria": 9,
            "Apercibimiento": 5,
            "Multa": 3,
            "Multa/sin efecto": 2,
            "Multa/modificación de sanción": 1,
            "Multa y Apercibimiento": 1,
            "Observación": 1,
        }
        assert r["sancion_sin_dato"] == 0
        assert (r["importe_min"], r["importe_max"], r["importe_sin_dato"]) == (0, 24834, 0)
        assert r["duplicadas"] == 0


def test_una_fecha_imposible_de_2026_tambien_es_none(tmp_path):
    p = _escribir(
        tmp_path / "s.csv",
        "39-04-2026,EMPRESA DE PRUEBA SA,153/026,Monetaria,1500,Unidades Indexadas,Combustibles líquidos,Inspección",
    )
    (f,) = ursea_sanciones.leer(p)
    assert f["fecha"] is None
    assert f["fecha_cruda"] == "39-04-2026"


def test_el_encabezado_sin_espacios_tambien_se_acepta(tmp_path):
    p = _escribir(
        tmp_path / "s.csv",
        "2026-01-01,EMPRESA DE PRUEBA SA,001/026,Multa,100,UBT,Institucional,Prueba",
        encabezado=",".join(COLUMNAS),
    )
    (f,) = ursea_sanciones.leer(p)
    assert f["importe"] == 100


def test_un_importe_vacio_es_none_y_se_cuenta(tmp_path):
    p = _escribir(
        tmp_path / "s.csv",
        "2026-01-01,EMPRESA DE PRUEBA SA,001/026,Monetaria,,-,Combustibles líquidos,Prueba",
    )
    (f,) = ursea_sanciones.leer(p)
    assert f["importe"] is None
    assert ursea_sanciones.resumen([f])["importe_sin_dato"] == 1


def test_un_importe_con_texto_se_rechaza(tmp_path):
    p = _escribir(
        tmp_path / "s.csv",
        "2026-01-01,EMPRESA DE PRUEBA SA,001/026,Multa,diez,Unidades Indexadas,Combustibles líquidos,Prueba",
    )
    with pytest.raises(UrseaSancionesInvalido, match="importe"):
        ursea_sanciones.leer(p)


def test_un_valor_desconocido_se_devuelve_tal_cual(tmp_path):
    p = _escribir(
        tmp_path / "s.csv",
        "2026-01-01,EMPRESA DE PRUEBA SA,001/026,Otra,10,Pesos,Otro sector,Prueba",
    )
    (f,) = ursea_sanciones.leer(p)
    assert (f["sancion"], f["moneda"], f["sector"]) == ("Otra", "Pesos", "Otro sector")


def test_la_sancion_guion_es_none(tmp_path):
    p = _escribir(
        tmp_path / "s.csv",
        "2026-01-01,EMPRESA DE PRUEBA SA,001/026,-,0,-,Combustibles líquidos,Prueba",
    )
    (f,) = ursea_sanciones.leer(p)
    assert f["sancion"] is None and f["sancion_cruda"] == "-"
    assert ursea_sanciones.resumen([f])["sancion_sin_dato"] == 1


def test_un_encabezado_inesperado_se_rechaza(tmp_path):
    p = _escribir(
        tmp_path / "s.csv",
        "2026-01-01,EMPRESA DE PRUEBA SA,001/026,Multa,10,UBT,Institucional,Prueba",
        encabezado=ENCABEZADO_CRUDO.replace("Sector", "Rubro"),
    )
    with pytest.raises(UrseaSancionesInvalido, match="columnas"):
        ursea_sanciones.leer(p)


def test_una_fila_con_otra_cantidad_de_columnas_se_rechaza(tmp_path):
    p = _escribir(
        tmp_path / "s.csv",
        "2026-01-01,EMPRESA DE PRUEBA SA,001/026,Multa,10,UBT,Institucional,Prueba,extra",
    )
    with pytest.raises(UrseaSancionesInvalido, match="columnas"):
        ursea_sanciones.leer(p)


def test_archivo_vacio_se_rechaza(tmp_path):
    p = tmp_path / "s.csv"
    p.write_text("", encoding="utf-8")
    with pytest.raises(UrseaSancionesInvalido, match="vacío"):
        ursea_sanciones.leer(p)


def test_archivo_sin_filas_de_datos_se_rechaza(tmp_path):
    p = _escribir(tmp_path / "s.csv")
    with pytest.raises(UrseaSancionesInvalido, match="sin filas de datos"):
        ursea_sanciones.leer(p)


def test_un_archivo_no_decodificable_se_rechaza(tmp_path):
    p = tmp_path / "binario.csv"
    p.write_bytes(bytes(range(256)) * 10)
    with pytest.raises(UrseaSancionesInvalido, match="utf-8"):
        ursea_sanciones.leer(p)


def test_un_archivo_que_no_esta_en_el_disco_se_rechaza(tmp_path):
    with pytest.raises(UrseaSancionesInvalido, match="no está en el disco"):
        ursea_sanciones.leer(tmp_path / "no-existe.csv")


def test_el_resumen_rechaza_una_lista_vacia():
    with pytest.raises(UrseaSancionesInvalido, match="al menos una fila"):
        ursea_sanciones.resumen([])


def test_el_resumen_cuenta_filas_duplicadas(tmp_path):
    fila = "2026-01-01,EMPRESA DE PRUEBA SA,001/026,Multa,10,UBT,Institucional,Prueba"
    filas = ursea_sanciones.leer(_escribir(tmp_path / "s.csv", fila, fila))
    assert ursea_sanciones.resumen(filas)["duplicadas"] == 1


def test_origen_y_sello_no_consultan_el_catalogo_al_sellar(monkeypatch, tmp_path):
    monkeypatch.setattr(catalogo, "origen", lambda dataset, *, base=catalogo.ACCIONES: {"dataset": dataset})
    assert ursea_sanciones.origen() == {"dataset": "ursea-ursea_basesanciones2019"}

    monkeypatch.setattr(catalogo, "origen", lambda *a, **k: pytest.fail("sello() no consulta la licencia solo"))
    ruta = tmp_path / "copia.csv"
    ruta.write_bytes(b"a,b\n1,2\n")
    s = ursea_sanciones.sello(
        ruta, origen={"proveedor": "URSEA", "licencia": "odc-uy", "licencia_url": "https://x/licencia.pdf"}
    )
    assert s["fuente"] == "URSEA, registro de sanciones"
    assert s["proveedor"] == "URSEA" and s["licencia"] == "odc-uy"
    assert s["bytes"] == 8 and len(s["sha256"]) == 64


def test_verificar_fuente_devuelve_la_forma(monkeypatch, tmp_path):
    def descargar(destino):
        destino.write_bytes(FIXTURE.read_bytes())
        return destino

    monkeypatch.setattr(ursea_sanciones, "descargar", descargar)
    forma = ursea_sanciones.verificar_fuente(tmp_path)
    assert forma["ruta"].name == "ursea_sanciones.csv"
    assert forma["filas"] == 22
    assert forma["columnas"] == CAMPOS


def test_main_resumen_y_filas(capsys):
    assert ursea_sanciones.main(["resumen", str(FIXTURE)]) == 0
    salida = capsys.readouterr().out
    assert "22 sanciones de 2018-12-13 a 2026-12-21" in salida
    assert "sin fecha: 3" in salida
    assert ursea_sanciones.main(["filas", str(FIXTURE), "--limite", "1"]) == 0
    assert "RIOGAS SA" in capsys.readouterr().out


@pytest.mark.red
def test_el_archivo_real_de_ursea(tmp_path):
    """El archivo real, medido el 2026-12-25: 285.680 bytes, sha256 301de4b0…, 2.685 filas, 4 fechas
    malformadas, 9 duplicadas, 1 importe vacío y las variantes de Moneda/Sector normalizadas. Si esto
    cambia, la fuente se movió: se vuelve a medir y se actualizan el docstring y estos números."""
    from uydatos.procedencia import sha256

    destino = ursea_sanciones.descargar(tmp_path / "ursea_sanciones.csv")
    assert destino.stat().st_size == 285680
    assert sha256(destino) == "301de4b0c3dd50786e4c9e84452232b7c5251ea892155ca2f15132bd92e2822f"
    filas = ursea_sanciones.leer(destino)
    r = ursea_sanciones.resumen(filas)
    assert r["filas"] == 2685
    assert r["sin_fecha"] == 4
    assert r["duplicadas"] == 9
    assert r["importe_sin_dato"] == 1
    assert r["moneda_sin_dato"] == 1024
    assert r["sector_sin_dato"] == 7
    assert r["sancion_sin_dato"] == 2
    assert (r["fecha_min"], r["fecha_max"]) == ("2018-01-03", "2026-12-21")
    assert (r["importe_min"], r["importe_max"]) == (0, 2315539)
    assert r["por_moneda"]["Unidades Indexadas"] == 1649
    assert r["por_sector"]["Combustibles líquidos"] == 1693
    assert r["por_sector"]["Energía Eléctrica"] == 402
    assert (r["por_sancion"]["Apercibimiento"], r["por_sancion"]["Multa"], r["por_sancion"]["Monetaria"]) == (
        988,
        845,
        811,
    )


@pytest.mark.parametrize("importe", ["9" * 5000, "١٢", "12.5", "NaN", "1_000"])
def test_un_importe_que_no_es_un_entero_ascii_se_rechaza(tmp_path, importe):
    """Con 5.000 dígitos `int()` levantaba un `ValueError` ajeno al paquete; «١٢» pasaba por 12."""
    ruta = tmp_path / "s.csv"
    ruta.write_text(
        "Fecha,Empresa,Resolucion,Sancion aplicada,Importe ,Moneda ,Sector,Motivo\n"
        f"2024-01-02,Empresa,1/024,Multa,{importe},UBT,Electricidad,Motivo\n",
        encoding="utf-8",
    )
    with pytest.raises(ursea_sanciones.UrseaSancionesInvalido, match="importe ilegible"):
        ursea_sanciones.leer(ruta)


def test_un_campo_mas_largo_que_el_limite_de_csv_se_rechaza(tmp_path):
    ruta = tmp_path / "s.csv"
    ruta.write_text(
        "Fecha,Empresa,Resolucion,Sancion aplicada,Importe ,Moneda ,Sector,Motivo\n"
        f"2024-01-02,Empresa,1/024,Multa,5,UBT,Electricidad,{'a' * 200_000}\n",
        encoding="utf-8",
    )
    with pytest.raises(ursea_sanciones.UrseaSancionesInvalido, match="CSV ilegible"):
        ursea_sanciones.leer(ruta)
