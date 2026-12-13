"""`uydatos.ine_ech`: la tasa de desempleo de ECH0013 con la planilla real del 13/12/2026.

La planilla declara 16.384 columnas: leerla con `hojas.leer` sin acotar pide 1,8 GB y la mata el
sistema (medido). El lector lee solo las columnas que usa y rechaza un dato fuera de ellas. Los
rechazos se prueban con una planilla mínima de la misma forma; los valores, con la planilla real.
"""

from __future__ import annotations

from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")

from uydatos.ine_ech import EchInvalido, descargar, leer, main  # noqa: E402

PLANILLA = Path(__file__).parent / "fixtures" / "ine_ech0013.xlsx"

TITULO = "Tasa de desempleo por área geográfica"
PERIODO = "Período: 2006 - "
CABECERA = ["Año, Trimestre y Mes", "Total Pais", "Montevideo", "Total", "Localidades de", "Localidades Pequeñas"]
SUB = [None, None, None, None, "5.000 o más hab.", "y Zonas rurales"]
NOTAS = [
    "Fuente : Instituto Nacional de Estadística (INE).",
    "Nota: Las cifras presentadas están sujetas a revisión.",
    "(14): Cifras trimestrales y anuales son un promedio simple de las estimaciones mensuales.",
]


@pytest.fixture(scope="module")
def datos() -> dict:
    return leer(PLANILLA)


def _serie(datos: dict, zona: str, frecuencia: str) -> dict:
    return next(s for s in datos["series"] if s["zona"] == zona and s["frecuencia"] == frecuencia)


def _planilla(tmp_path: Path, cambio=None, nombre: str = "TASA DESEMPLEO") -> Path:
    """Una planilla mínima con la misma forma: dos años, un mes, un trimestre y los anuales."""
    libro = openpyxl.Workbook()
    hoja = libro.active
    hoja.title = nombre
    hoja.append([TITULO])
    hoja.append([PERIODO])
    hoja.append([])
    hoja.append([None, None, None, "Interior"])
    hoja.append(CABECERA)
    hoja.append(SUB)
    hoja.append([])
    hoja.append([2024])
    hoja.append([])
    hoja.append(["Enero", 10.0, 11.0, 12.0, 13.0, 14.0])
    hoja.append(["Enero - Marzo/24", 15.0, 16.0, 17.0, 18.0, 19.0])
    hoja.append(["Total 2024", 12.0, 13.0, 14.0, 15.0, 16.0])
    hoja.append([])
    hoja.append([2025])
    hoja.append([])
    hoja.append(["Total 2025", 11.0, 12.0, 13.0, 14.0, 15.0])
    hoja.append([])
    for nota in NOTAS:
        hoja.append([nota])
    if cambio is not None:
        cambio(hoja)
    p = tmp_path / "ech.xlsx"
    libro.save(p)
    return p


def _fila_de(hoja, etiqueta: str) -> int:
    # `max_col=1`: la planilla real declara 16.384 columnas; acá la hoja es chica, pero el tope queda.
    for fila in hoja.iter_rows(max_col=1):
        valor = fila[0].value
        if valor is not None and str(valor).strip().startswith(etiqueta):
            return fila[0].row
    raise AssertionError(etiqueta)


def test_trae_las_cinco_areas_y_las_tres_frecuencias(datos):
    assert {s["zona"] for s in datos["series"]} == {
        "total_pais",
        "montevideo",
        "interior",
        "localidades_5000_o_mas",
        "localidades_pequenas_rurales",
    }
    assert {s["frecuencia"] for s in datos["series"]} == {"mensual", "trimestral", "anual"}
    assert len(datos["series"]) == 15
    assert "desempleo" in datos["titulo"].lower()
    assert datos["periodo_declarado"].startswith("Período")


def test_la_serie_mensual_del_total_pais_va_de_2006_01_a_2026_10(datos):
    s = _serie(datos, "total_pais", "mensual")
    assert len(s["puntos"]) == 250 and s["sin_dato"] == 2
    assert s["puntos"][0] == {"periodo": "2006-01", "valor": 13.1957312845622}
    assert s["puntos"][-1] == {"periodo": "2026-10", "valor": 6.51339584005762}
    assert s["zona_etiqueta"] == "Total Pais"


def test_las_otras_areas_tienen_su_ultimo_mes(datos):
    ultimo = {
        "montevideo": 6.32288088877581,
        "interior": 6.63901103749674,
        "localidades_5000_o_mas": 7.29744211102509,
        "localidades_pequenas_rurales": 4.6102224345854,
    }
    for zona, valor in ultimo.items():
        s = _serie(datos, zona, "mensual")
        assert s["puntos"][-1] == {"periodo": "2026-10", "valor": valor}, zona


def test_el_trimestre_conserva_su_etiqueta_y_no_se_mezcla(datos):
    s = _serie(datos, "total_pais", "trimestral")
    assert len(s["puntos"]) == 83 and s["sin_dato"] == 1
    assert s["puntos"][0] == {
        "periodo": "2006-T1",
        "valor": 12.3945059724646,
        "etiqueta": "Enero - Marzo/06",
    }
    assert s["puntos"][-1] == {
        "periodo": "2026-T3",
        "valor": 7.08945844942788,
        "etiqueta": "Julio - Setiembre/26",
    }


def test_el_anual_va_hasta_2025(datos):
    s = _serie(datos, "total_pais", "anual")
    assert len(s["puntos"]) == 20 and s["sin_dato"] == 1
    assert s["puntos"][0] == {"periodo": "2006", "valor": 10.7508795172563}
    assert s["puntos"][-1] == {"periodo": "2025", "valor": 7.45107444830836}


def test_las_notas_de_la_fuente_quedan(datos):
    texto = " ".join(datos["notas"])
    assert "Instituto Nacional de Estadística" in texto
    assert "(14): Cifras trimestrales y anuales son un promedio simple" in texto
    assert "(22): Cifras revisadas a octubre de 2026" in texto


def test_un_valor_retocado_cambia_lo_que_lee_el_lector(tmp_path):
    """El valor esperado sale del archivo real: si se cambia una celda, el lector devuelve el cambio."""
    libro = openpyxl.load_workbook(PLANILLA)
    hoja = libro[libro.sheetnames[0]]
    filas = [
        f[0].row for f in hoja.iter_rows(max_col=1) if isinstance(f[0].value, str) and f[0].value.strip() == "Octubre"
    ]
    hoja.cell(row=filas[-1], column=2).value = 9.99
    p = tmp_path / "ech.xlsx"
    libro.save(p)
    d = leer(p)
    assert _serie(d, "total_pais", "mensual")["puntos"][-1] == {"periodo": "2026-10", "valor": 9.99}


def test_una_hoja_con_otro_nombre_se_rechaza(tmp_path):
    with pytest.raises(EchInvalido, match="se esperaba «TASA DESEMPLEO»"):
        leer(_planilla(tmp_path, nombre="OTRA COSA"))


def test_sin_el_encabezado_se_rechaza(tmp_path):
    def borrar(hoja):
        hoja.cell(row=_fila_de(hoja, "Año"), column=1).value = "Mes"

    with pytest.raises(EchInvalido, match="Año, Trimestre y Mes"):
        leer(_planilla(tmp_path, borrar))


def test_una_tasa_fuera_de_rango_se_rechaza(tmp_path):
    def romper(hoja):
        hoja.cell(row=_fila_de(hoja, "Enero"), column=2).value = 150

    with pytest.raises(EchInvalido, match="no es una tasa entre 0 y 100"):
        leer(_planilla(tmp_path, romper))


def test_un_valor_que_no_es_un_numero_se_rechaza(tmp_path):
    def romper(hoja):
        hoja.cell(row=_fila_de(hoja, "Enero"), column=3).value = "mucho"

    with pytest.raises(EchInvalido, match="no es un número"):
        leer(_planilla(tmp_path, romper))


def test_un_mes_repetido_se_rechaza(tmp_path):
    def repetir(hoja):
        hoja.cell(row=_fila_de(hoja, "Total 2024"), column=1).value = "Enero - Marzo/24"

    with pytest.raises(EchInvalido, match="2024-T1 aparece dos veces"):
        leer(_planilla(tmp_path, repetir))


def test_un_anio_que_no_sigue_al_anterior_se_rechaza(tmp_path):
    def saltar(hoja):
        hoja.cell(row=_fila_de(hoja, "2025"), column=1).value = "2027"

    with pytest.raises(EchInvalido, match="2027 no sigue a 2024"):
        leer(_planilla(tmp_path, saltar))


def test_un_trimestre_con_otro_anio_en_la_etiqueta_se_rechaza(tmp_path):
    def correr(hoja):
        hoja.cell(row=_fila_de(hoja, "Enero - Marzo"), column=1).value = "Enero - Marzo/25"

    with pytest.raises(EchInvalido, match="no corresponde al año 2024"):
        leer(_planilla(tmp_path, correr))


def test_una_etiqueta_desconocida_con_datos_se_rechaza(tmp_path):
    def cambiar(hoja):
        hoja.cell(row=_fila_de(hoja, "Enero"), column=1).value = "Foo"

    with pytest.raises(EchInvalido, match="no es un mes, un trimestre ni un total anual"):
        leer(_planilla(tmp_path, cambiar))


def test_un_dato_fuera_de_las_cinco_areas_se_rechaza(tmp_path):
    def agregar(hoja):
        hoja.cell(row=_fila_de(hoja, "Enero"), column=7).value = 1

    with pytest.raises(EchInvalido, match="fuera de las cinco áreas"):
        leer(_planilla(tmp_path, agregar))


def test_datos_despues_de_las_notas_se_rechazan(tmp_path):
    def agregar(hoja):
        hoja.cell(row=_fila_de(hoja, "Fuente"), column=2).value = 1

    with pytest.raises(EchInvalido, match="después de las notas"):
        leer(_planilla(tmp_path, agregar))


def test_algo_que_no_es_una_planilla_se_rechaza_con_motivo(tmp_path):
    p = tmp_path / "ech.xlsx"
    p.write_text("<html>Error 503</html>", encoding="utf-8")
    with pytest.raises(EchInvalido, match="no es un XLSX"):
        leer(p)


def test_la_linea_de_comandos_muestra_las_series(capsys):
    assert main(["ver", str(PLANILLA)]) == 0
    salida = capsys.readouterr().out
    assert "total_pais" in salida and "mensual" in salida and "2026-10" in salida


@pytest.mark.red
def test_la_fuente_real_conserva_la_forma_medida(tmp_path):
    """Contra el archivo que publica el INE: el lector y una lectura directa de las celdas coinciden.

    El último mes cambia todos los meses; el ancla de 2006-01 y la forma de la hoja no.
    """
    ruta = descargar(tmp_path / "ech.xlsx")
    d = leer(ruta)
    s = _serie(d, "total_pais", "mensual")
    assert s["puntos"][0]["periodo"] == "2006-01"
    libro = openpyxl.load_workbook(ruta, data_only=True, read_only=True)
    try:
        hoja = libro[libro.sheetnames[0]]
        anio = None
        ultimo = None
        meses = {
            "Enero": 1,
            "Febrero": 2,
            "Marzo": 3,
            "Abril": 4,
            "Mayo": 5,
            "Junio": 6,
            "Julio": 7,
            "Agosto": 8,
            "Setiembre": 9,
            "Octubre": 10,
            "Noviembre": 11,
            "Diciembre": 12,
        }
        for fila in hoja.iter_rows(max_col=2, values_only=True):
            a, valor = fila[0], fila[1]
            if isinstance(a, int) and 1900 <= a <= 2100:
                anio = a
            elif isinstance(a, str) and a.strip()[:4].isdigit():
                anio = int(a.strip()[:4])
            elif (
                isinstance(a, str)
                and a.strip() in meses
                and isinstance(valor, (int, float))
                and not isinstance(valor, bool)
            ):
                ultimo = (anio, a.strip(), valor)
        assert ultimo is not None and ultimo[2] is not None
        anio, etiqueta, valor = ultimo
        directo = {"periodo": f"{anio}-{meses[etiqueta]:02d}", "valor": float(valor)}
        assert s["puntos"][-1] == directo
    finally:
        libro.close()
