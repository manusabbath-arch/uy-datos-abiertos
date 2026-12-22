"""Tests del lector del monitoreo de efluentes industriales de Montevideo (Intendencia), sin red salvo `red`.

Las muestras de `fixtures/efluentes_*` son archivos reales bajados el 2026-12-18, **con su codificación original**
(bytes, no texto): archivos enteros de meses elegidos por la trampa que muestran y recortes del consolidado
2013-2018 y de octubre a diciembre de 2019.
"""

from __future__ import annotations

from datetime import date, time
from pathlib import Path

import pytest

from uydatos import catalogo, registro
from uydatos import efluentes_im as ef
from uydatos.efluentes_im import EfluentesInvalido
from uydatos.errores import DatosInvalidos

FIX = Path(__file__).parent / "fixtures"
NOV26 = FIX / "efluentes_2026_11.csv"
ENE23 = FIX / "efluentes_2023_01_utf8_roto.csv"
NOV21 = FIX / "efluentes_2021_11_doble_codificado.csv"
FEB24 = FIX / "efluentes_2024_02_ph_imposible.csv"
SEP20 = FIX / "efluentes_2020_09_sin_muestra.csv"
FEB21 = FIX / "efluentes_2021_02_sd.csv"
JUN21 = FIX / "efluentes_2021_06_censura.csv"
MAR23 = FIX / "efluentes_2023_03_censura_menor.csv"
OCT24 = FIX / "efluentes_2024_10_tipeo.csv"
FEB22 = FIX / "efluentes_2022_02_fecha_d_mm_aa.csv"
CONS = FIX / "efluentes_2013_2018_recorte.csv"
D2019 = FIX / "efluentes_2019_recorte.csv"

ENC = (
    "N°,EMPRESA,FECHA,HORA,N° ACTA,MOTIVO,TIPO DE MUESTRA,CONTRAMUESTRA,PUNTO DE MUESTREO,"
    "pH,DBO5 (mg/L),Cr (mg/L),CUENCA"
)


def _csv(tmp_path: Path, *filas: str, encabezado: str = ENC, codificacion: str = "utf-8") -> Path:
    ruta = tmp_path / "e.csv"
    ruta.write_bytes(("\n".join([encabezado, *filas]) + "\n").encode(codificacion))
    return ruta


FILA = "137,ACME,03/11/26,12:25,6956,INSPECCION,PUNTUAL,SI,CAMARA,6.85,30,0,ARROYO MIGUELETE"


class TestLeerUnMesReal:
    def test_la_primera_muestra_de_noviembre_de_2026(self):
        f = ef.leer(NOV26)["filas"][0]
        assert (f["numero_empresa"], f["empresa"], f["acta"]) == ("137", "FRIGORIFICO CENTENARIO", "6956")
        assert f["fecha"] == date(2026, 11, 3) and f["hora"] == time(12, 25) and f["hora_texto"] == "12:25"
        assert f["tipo_muestra"] == "puntual" and f["contramuestra"] == "si" and f["motivo_clave"] == "cronograma"
        assert f["punto"] == "CAMARA DE AFORO" and f["cuenca"] == "ARROYO MIGUELETE" and f["padron"] == "154991"

    def test_las_mediciones_llevan_la_unidad_en_el_nombre_y_son_float(self):
        f = ef.leer(NOV26)["filas"][0]
        assert f["ph"] == 6.85 and f["dbo5_mg_l"] == 30.0 and f["fosforo_mg_l"] == 35.0 and f["ph_in_situ"] == 6.5
        assert ef.leer(NOV26)["unidades"]["dbo5_mg_l"] == "mg/L O2"

    def test_una_celda_vacia_es_none_y_nunca_cero(self):
        f = ef.leer(NOV26)["filas"][0]
        assert f["dqo_mg_l"] is None and f["coliformes_fecales_ufc_100ml"] is None
        assert all(f[m] is None for m in ef.METALES_ND)  # los metales vacíos no son «no detectable» (0)

    def test_una_muestra_sin_muestra_no_tiene_analisis(self):
        s = next(x for x in ef.leer(NOV26)["filas"] if x["tipo_muestra"] == "sin_muestra")
        assert s["empresa"] == "TONISOL" and s["cuenca"] == "RIO DE LA PLATA OESTE"
        assert all(s[c] is None for c in ef.CAMPOS_ANALISIS) and s["textos"] == {} and s["censura"] == {}

    def test_estan_ordenadas_por_fecha(self):
        fechas = [x["fecha"] for x in ef.leer(NOV26)["filas"]]
        assert fechas == sorted(fechas) and len(fechas) == 33

    def test_un_cero_en_un_metal_es_cero_y_no_none(self, tmp_path):
        f = ef.leer(_csv(tmp_path, FILA))["filas"][0]
        assert f["cr_mg_l"] == 0.0 and f["cr_mg_l"] is not None
        assert "cr_mg_l" in ef.METALES_ND


class TestFormatosDeFecha:
    def test_dd_mm_aa(self):
        assert ef.leer(NOV26)["desde"].year == 2026 and ef.leer(NOV26)["desde"].month == 11

    def test_dd_mm_aaaa(self):
        r = ef.leer(JUN21)
        assert r["desde"] == date(2021, 6, 1) and r["hasta"].month == 6

    def test_d_mm_aa(self):
        r = ef.leer(FEB22)
        assert r["desde"] == date(2022, 2, 2) and len(r["filas"]) == 27

    @pytest.mark.parametrize(
        "texto,esperado",
        [("03/11/2026", date(2026, 11, 3)), ("3/11/26", date(2026, 11, 3)), ("29/02/24", date(2024, 2, 29))],
    )
    def test_parseo(self, texto, esperado):
        assert ef._fecha(texto, Path("x.csv"), 2) == esperado

    @pytest.mark.parametrize("texto", ["2026-11-03", "31/02/26", "13/13/2026", "3 de noviembre", ""])
    def test_rechaza_lo_que_no_es_una_fecha(self, texto):
        with pytest.raises(EfluentesInvalido, match="fecha"):
            ef._fecha(texto, Path("x.csv"), 2)


class TestHora:
    def test_una_hora_exacta(self):
        assert ef._hora("12:25") == time(12, 25) and ef._hora("9:05:30") == time(9, 5, 30)

    @pytest.mark.parametrize("texto", ["09:00-10:00", "09:00 a 10:00", "09-10", "25:00", "12:75", ""])
    def test_un_rango_o_un_texto_no_es_una_hora(self, texto):
        assert ef._hora(texto) is None

    def test_las_horas_en_rango_reales_quedan_en_el_texto(self):
        filas = ef.leer(CONS)["filas"]
        rango = [x for x in filas if x["hora"] is None and x["hora_texto"]]
        assert len(rango) == 2 and all(x["hora_texto"] for x in rango)
        assert all(x["hora"] is None or isinstance(x["hora"], time) for x in filas)


class TestEncabezados:
    @pytest.mark.parametrize("h", ["N°", "Nº", "N�", "NÂº", "No", "N"])
    def test_el_numero_de_empresa_se_reconoce_con_el_caracter_roto(self, h):
        assert ef.campo_de_encabezado(h) == "numero_empresa"

    @pytest.mark.parametrize("h", ["N° ACTA", "N� ACTA", "NÂº ACTA", "N ACTA"])
    def test_el_numero_de_acta(self, h):
        assert ef.campo_de_encabezado(h) == "acta"

    @pytest.mark.parametrize(
        "h", ["Sólidos Totales (mg/L)", "S�lidos Totales (mg/L)", "SÃ³lidos Totales (mg/L)", "Slidos Totales (mg/L)"]
    )
    def test_solidos_totales_con_o_sin_acento(self, h):
        assert ef.campo_de_encabezado(h) == "st"

    @pytest.mark.parametrize("h", ["Fósforo (mg/L)", "F�sforo (mg/L)", "Fsforo (mg/L)"])
    def test_fosforo(self, h):
        assert ef.campo_de_encabezado(h) == "fosforo"

    @pytest.mark.parametrize(
        "h,campo",
        [
            ("T (°C)", "temp"),
            ("T (�C)", "temp"),
            ("PADRON,N,11,0", "padron"),
            ("PADR�N", "padron"),
            ("INSPECCIÓN", "inspeccion"),
            ("Zn (mg/L)", "zn"),
            ("pH in situ", "ph_in_situ"),
            ("pH", "ph"),
            ("SUBRAMO", "subramo"),
            ("S (mg/L)", "sulfuros"),
        ],
    )
    def test_otros_encabezados(self, h, campo):
        assert ef.campo_de_encabezado(h) == campo

    def test_un_encabezado_en_blanco_es_una_columna_sin_nombre(self):
        assert ef.campo_de_encabezado("") is None and ef.campo_de_encabezado("  ") is None

    def test_una_columna_nueva_se_rechaza_en_vez_de_ignorarse(self):
        with pytest.raises(EfluentesInvalido, match="encabezado desconocido"):
            ef.campo_de_encabezado("Turbidez (NTU)")


class TestCodificacion:
    def test_utf8_y_cp1252_se_distinguen(self):
        assert ef.decodificar("Inspección".encode("utf-8")) == "Inspección"
        assert ef.decodificar("Inspección".encode("cp1252")) == "Inspección"
        assert ef.decodificar(b"\xef\xbb\xbfabc") == "abc"

    def test_los_dos_formatos_reales_se_leen_con_las_mismas_columnas(self):
        assert ef.leer(NOV26)["columnas"] == ef.leer(ENE23)["columnas"]

    def test_el_archivo_utf8_con_caracteres_rotos_se_lee_y_el_roto_no_se_recupera(self):
        assert "�" in ENE23.read_bytes().decode("utf-8")  # la fuente trae el reemplazo grabado
        filas = ef.leer(ENE23)["filas"]
        assert len(filas) == 37 and filas[0]["fecha"].year == 2023
        assert any("�" in (x["punto"] or "") + (x["empresa"] or "") + (x["motivo"] or "") for x in filas)

    def test_el_doble_codificado_se_repara(self):
        assert ef._reparar("NÂº") == "Nº" and ef._reparar("CÃ¡mara") == "Cámara"
        assert ef._reparar("Ã") == "Ã"  # lo que no sobrevive al viaje de ida y vuelta se deja como está
        assert ef._reparar("normal") == "normal"

    def test_el_archivo_doble_codificado_real_se_lee(self):
        r = ef.leer(NOV21)
        assert len(r["filas"]) == 50 and "numero_empresa" in r["columnas"]
        assert {"st", "fosforo", "temp", "acta"} <= set(r["columnas"])  # los encabezados mojibake se reconocen igual
        assert all("Ã" not in (x["punto"] or "") + (x["motivo"] or "") for x in r["filas"])

    def test_el_motivo_sin_acentos_ni_mayusculas(self):
        claves = {x["motivo_clave"] for x in ef.leer(ENE23)["filas"] if x["motivo"]}
        assert "inspeccion" in claves and "inspeccin" not in claves  # el carácter roto no parte la categoría
        assert all(k == k.lower() and "ó" not in k for k in claves)

    @pytest.mark.parametrize(
        "texto,esperado",
        [
            ("Seg. Op.", "seg. op"),
            ("Seg. Op", "seg. op"),
            ("Inspección", "inspeccion"),
            ("INSPECCION", "inspeccion"),
            ("Inspecci\ufffdn", "inspeccion"),
            ("INSPECCION,DENUNCIA", "inspeccion, denuncia"),
            ("SI,NO", "si, no"),
            ("  Monitoreo  ", "monitoreo"),
            ("", None),
            ("   ", None),
        ],
    )
    def test_clave_de_texto(self, texto, esperado):
        assert ef._clave_texto(texto) == esperado

    def test_seg_op_con_y_sin_punto_son_una_sola_categoria_en_toda_la_fuente(self):
        claves = {x["motivo_clave"] for ruta in (NOV26, ENE23, SEP20, JUN21) for x in ef.leer(ruta)["filas"]}
        assert not ({"seg. op", "seg. op."} <= claves)


class TestNumeros:
    @pytest.mark.parametrize(
        "texto,esperado",
        [
            ("6,85", (6.85, None, None)),
            ("6.85", (6.85, None, None)),
            ("30", (30.0, None, None)),
            ("", (None, None, None)),
            (">2200", (2200.0, ">", None)),
            ("< 180", (180.0, "<", None)),
            ("<0,5", (0.5, "<", None)),
            ("0", (0.0, None, None)),
        ],
    )
    def test_numero(self, texto, esperado):
        assert ef._numero(texto) == esperado

    @pytest.mark.parametrize("texto", ["S/D", "6,5-7,0", "24,,3", "1.400,5", "ND", "abc"])
    def test_lo_que_no_es_un_numero_queda_como_texto(self, texto):
        assert ef._numero(texto) == (None, None, texto)

    def test_0_475_y_22_863_son_decimales_y_no_miles(self):
        assert ef._numero("0.475")[0] == 0.475 and ef._numero("22.863")[0] == 22.863

    def test_los_cuatro_dbo5_censurados_reales(self):
        mayor = ef.leer(JUN21)["filas"]  # 2021-06: dos `>2200`
        menor = ef.leer(MAR23)["filas"]  # 2023-03: `< 180` y `< 270`
        a = [(x["dbo5_mg_l"], x["censura"]) for x in menor if x["censura"]]
        b = [(x["dbo5_mg_l"], x["censura"]) for x in mayor if x["censura"]]
        assert sorted(v for v, _ in a) == [180.0, 270.0] and all(c == {"dbo5_mg_l": "<"} for _, c in a)
        assert [v for v, _ in b] == [2200.0, 2200.0] and all(c == {"dbo5_mg_l": ">"} for _, c in b)

    def test_un_valor_sin_signo_no_marca_censura(self):
        assert all(not x["censura"] for x in ef.leer(NOV26)["filas"])

    def test_s_d_y_el_tipeo_quedan_como_texto_y_none(self):
        s = [x for x in ef.leer(FEB21)["filas"] if x["textos"]]
        # en la misma fila, `S/D` en el pH de tira Y en la temperatura
        assert len(s) == 1 and s[0]["textos"] == {"ph_in_situ": "S/D", "temperatura_c": "S/D"}
        assert s[0]["temperatura_c"] is None and s[0]["ph_in_situ"] is None
        t = [x for x in ef.leer(OCT24)["filas"] if x["textos"]]
        assert len(t) == 1 and t[0]["textos"] == {"temperatura_c": "24,,3"} and t[0]["temperatura_c"] is None

    def test_los_rangos_de_ph_de_tira_reales(self):
        filas = ef.leer(CONS)["filas"]
        rangos = [x for x in filas if "ph_in_situ" in x["textos"]]
        assert len(rangos) == 2 and all("-" in x["textos"]["ph_in_situ"] and x["ph_in_situ"] is None for x in rangos)

    def test_un_menor_en_el_ph_de_tira_tambien_es_censura(self):
        filas = [x for x in ef.leer(CONS)["filas"] if x["censura"]]
        assert len(filas) == 1 and filas[0]["censura"] == {"ph_in_situ": "<"}

    def test_los_ph_imposibles_reales_se_leen_y_se_marcan(self):
        a = [x for x in ef.leer(NOV21)["filas"] if x["imposibles"]]
        b = [x for x in ef.leer(FEB24)["filas"] if x["imposibles"]]
        assert [x["imposibles"] for x in a] == [{"ph_in_situ": 26.1}] and a[0]["ph_in_situ"] == 26.1
        assert [x["imposibles"] for x in b] == [{"ph_in_situ": 15.0}] and b[0]["ph_in_situ"] == 15.0

    def test_un_ph_normal_no_se_marca(self):
        assert all(not x["imposibles"] for x in ef.leer(NOV26)["filas"])

    def test_un_valor_absurdo_si_se_rechaza(self, tmp_path):
        with pytest.raises(EfluentesInvalido, match="fuera de rango"):
            ef.leer(_csv(tmp_path, FILA.replace(",30,0,", ",1e9,0,").replace("1e9", "999999999999")))


class TestTipoDeMuestra:
    @pytest.mark.parametrize(
        "texto,esperado",
        [
            ("PUNTUAL", "puntual"),
            ("puntual", "puntual"),
            ("Puntual", "puntual"),
            ("Compuesta", "compuesta"),
            ("s/muestra", "sin_muestra"),
            ("S/MUESTRA", "sin_muestra"),
            ("", None),
        ],
    )
    def test_normalizacion(self, texto, esperado):
        assert ef._tipo_muestra(texto, Path("x.csv"), 2) == esperado

    def test_un_tipo_nuevo_se_rechaza(self):
        with pytest.raises(EfluentesInvalido, match="tipo de muestra desconocido"):
            ef._tipo_muestra("Integrada", Path("x.csv"), 2)

    def test_las_sin_muestra_reales_de_septiembre_de_2020(self):
        assert ef.resumen(ef.leer(SEP20))["sin_muestra"] == 5


class TestEsquemas:
    def test_el_consolidado_no_trae_empresa_y_el_reciente_si(self):
        assert "empresa" not in ef.leer(CONS)["columnas"] and "empresa" in ef.leer(NOV26)["columnas"]
        assert all(x["empresa"] is None for x in ef.leer(CONS)["filas"])

    def test_zn_color_y_filtro_solo_en_los_recientes(self):
        c = ef.leer(CONS)["columnas"]
        assert "zn" not in c and "color" not in c
        n = ef.leer(NOV26)["columnas"]
        assert {"zn", "color", "filtro"} <= set(n)

    def test_la_columna_inspeccion_de_2019(self):
        assert "inspeccion" in ef.leer(D2019)["columnas"]

    def test_las_filas_cortas_reales_de_2019_se_aceptan(self):
        r = ef.leer(D2019)
        assert len(r["filas"]) == 7 and r["desde"] == date(2019, 10, 1)

    def test_una_fila_corta_en_una_columna_obligatoria_se_rechaza(self, tmp_path):
        with pytest.raises(EfluentesInvalido, match="no son opcionales"):
            ef.leer(_csv(tmp_path, "137,ACME,03/11/26,12:25,6956,INSPECCION"))

    def test_una_fila_mas_larga_que_el_encabezado_se_rechaza(self, tmp_path):
        with pytest.raises(EfluentesInvalido, match="celdas, el encabezado tiene"):
            ef.leer(_csv(tmp_path, FILA + ",sobra"))

    def test_la_columna_sin_nombre_con_SI_se_conserva_sin_interpretarse(self):
        filas = ef.leer(CONS)["filas"]
        con = [x for x in filas if x["columna_sin_nombre"]]
        assert len(con) == 2 and {x["columna_sin_nombre"] for x in con} == {"SI"}
        assert "_vacio" not in ef.leer(CONS)["columnas"]

    def test_las_claves_repetidas_del_consolidado_son_muestras_distintas_y_no_se_deduplican(self):
        filas = ef.leer(CONS)["filas"]
        mismas = [x for x in filas if (x["numero_empresa"], x["fecha"], x["acta"]) == ("63", date(2013, 1, 3), "8794")]
        assert len(mismas) == 2
        assert [x["dbo5_mg_l"] for x in mismas][0] != [x["dbo5_mg_l"] for x in mismas][1] or mismas[0][
            "sst_mg_l"
        ] != mismas[1]["sst_mg_l"]

    def test_rechaza_un_encabezado_repetido_y_la_falta_de_fecha(self, tmp_path):
        with pytest.raises(EfluentesInvalido, match="repetidos"):
            ef.leer(_csv(tmp_path, FILA, encabezado=ENC + ",pH"))
        with pytest.raises(EfluentesInvalido, match="falta la columna 'fecha'"):
            ef.leer(_csv(tmp_path, "1,2", encabezado="N°,HORA"))
        with pytest.raises(EfluentesInvalido, match="falta la columna 'tipo_muestra'"):
            ef.leer(_csv(tmp_path, "1,2", encabezado="N°,FECHA"))

    def test_archivo_vacio_sin_filas_y_ausente(self, tmp_path):
        vacio = tmp_path / "v.csv"
        vacio.write_bytes(b"")
        with pytest.raises(EfluentesInvalido, match="archivo vacío"):
            ef.leer(vacio)
        with pytest.raises(EfluentesInvalido, match="sin filas"):
            ef.leer(_csv(tmp_path))
        with pytest.raises(EfluentesInvalido, match="no está en el disco"):
            ef.leer(tmp_path / "nada.csv")

    def test_una_fila_totalmente_vacia_se_saltea_y_se_cuenta(self, tmp_path):
        r = ef.leer(_csv(tmp_path, FILA, ",,,,,,,,,,,,"))
        assert len(r["filas"]) == 1 and r["vacias"] == 1

    def test_hereda_de_datos_invalidos(self):
        assert issubclass(EfluentesInvalido, DatosInvalidos)


class TestMuestras:
    def test_filtra_por_fecha_inclusive(self):
        m = ef.muestras(NOV26, "2026-11-10", "2026-11-12")
        assert m and all(date(2026, 11, 10) <= x["fecha"] <= date(2026, 11, 12) for x in m)

    def test_filtra_por_cuenca_sin_acentos_ni_mayusculas(self):
        a = ef.muestras(NOV26, cuenca="arroyo miguelete")
        assert a and all(x["cuenca"] == "ARROYO MIGUELETE" for x in a)
        assert len(ef.muestras(NOV26, cuenca="Río de la Plata Oeste")) >= 1

    def test_solo_con_analisis_deja_afuera_las_sin_muestra(self):
        todas, con = ef.muestras(NOV26), ef.muestras(NOV26, solo_con_analisis=True)
        assert len(todas) - len(con) == 1 and all(x["tipo_muestra"] != "sin_muestra" for x in con)

    def test_varios_archivos_se_juntan_ordenados_y_sin_deduplicar(self):
        m = ef.muestras([NOV26, ENE23])
        assert len(m) == 33 + 37 and [x["fecha"] for x in m] == sorted(x["fecha"] for x in m)
        assert len(ef.muestras([NOV26, NOV26])) == 66

    def test_rango_al_reves_y_fecha_ilegible(self):
        with pytest.raises(EfluentesInvalido, match="al revés"):
            ef.muestras(NOV26, "2026-12-01", "2026-01-01")
        with pytest.raises(EfluentesInvalido, match="se espera AAAA-MM-DD"):
            ef.muestras(NOV26, "ayer")

    def test_resumen(self):
        r = ef.resumen(ef.leer(NOV26))
        assert r["filas"] == 33 and r["tipos"]["sin_muestra"] == 1 and r["sin_muestra"] == 1
        assert r["extremos"]["ph"]["unidad"] == "" and r["extremos"]["dbo5_mg_l"]["unidad"] == "mg/L O2"
        assert set(r["metales_no_detectables"]) == set(ef.METALES_ND)
        with pytest.raises(EfluentesInvalido):
            ef.resumen([])

    def test_resumen_cuenta_los_metales_en_cero(self, tmp_path):
        r = ef.resumen(
            ef.leer(_csv(tmp_path, FILA, FILA.replace("03/11/26", "04/11/26").replace(",0,ARROYO", ",0.4,ARROYO")))
        )
        assert r["metales_no_detectables"]["cr_mg_l"] == 1

    def test_resumen_lista_los_imposibles(self):
        r = ef.resumen(ef.leer(FEB24))
        assert len(r["imposibles"]) == 1 and r["imposibles"][0][1:] == ("ph_in_situ", 15.0)

    def test_sello_sin_red(self):
        s = ef.sello(NOV26, 33, url="https://x.uy/e.csv")
        assert s["filas"] == 33 and len(s["sha256"]) == 64


class TestRecursos:
    @pytest.mark.parametrize(
        "nombre,esperado",
        [
            ("Metadata asociada a los datos", ("metadatos", ("", ""))),
            ("Datos 2013 - 2018", ("consolidado", ("2013-01", "2018-12"))),
            ("Datos Enero - Setiembre de 2019", ("periodo", ("2019-01", "2019-09"))),
            ("Datos Octubre - Diciembre de 2019", ("periodo", ("2019-10", "2019-12"))),
            ("Datos Efluentes Industriales - Enero 2020", ("mensual", ("2020-01", "2020-01"))),
            ("Datos Efluentes Industriales – Abril 2020", ("mensual", ("2020-04", "2020-04"))),
            ("Datos Efluentes Industriales � Noviembre 2021", ("mensual", ("2021-11", "2021-11"))),
            ("Datos Efluentes Industriales – Setiembre 2020", ("mensual", ("2020-09", "2020-09"))),
            ("Datos Efluentes Industriales - Noviembre 2026", ("mensual", ("2026-11", "2026-11"))),
            ("Mapa de industrias", None),
        ],
    )
    def test_el_periodo_sale_del_nombre_del_recurso(self, nombre, esperado):
        assert ef._periodo_de_nombre(nombre) == esperado

    def _r(self, nombre, archivo):
        return {"id": archivo, "name": nombre, "url": f"https://x.uy/{archivo}", "size": 10}

    def _todos(self):
        return [
            self._r("Metadata asociada a los datos", "m.txt"),
            self._r("Datos Efluentes Industriales - Noviembre 2026", "datosabiertosuei-2026-11.csv"),
            self._r(
                "Datos Efluentes Industriales - Enero 2026", "datosabiertosuei-2026-1.csv"
            ),  # sin cero, como en la fuente
            self._r("Datos 2013 - 2018", "da_uei_2013-2018.csv"),
            self._r("Datos Octubre - Diciembre de 2019", "d19b.csv"),
            self._r("Datos Enero - Setiembre de 2019", "d19a.csv"),
            self._r("Un mapa", "mapa.geojson"),
        ]

    def _paquete(self, monkeypatch, recursos):
        monkeypatch.setattr(catalogo, "accion", lambda *a, **k: {"resources": recursos})

    def test_resuelve_por_nombre_y_ordena(self, monkeypatch):
        self._paquete(monkeypatch, self._todos())
        v = ef.recursos_vigentes()
        assert v["metadatos"]["archivo"] == "m.txt"
        assert [(p["desde"], p["rol"]) for p in v["periodos"]] == [
            ("2013-01", "consolidado"),
            ("2019-01", "periodo"),
            ("2019-10", "periodo"),
            ("2026-01", "mensual"),
            ("2026-11", "mensual"),
        ]

    def test_el_nombre_del_archivo_no_manda(self, monkeypatch):
        self._paquete(monkeypatch, self._todos())
        enero = next(p for p in ef.recursos_vigentes()["periodos"] if p["desde"] == "2026-01")
        assert enero["archivo"] == "datosabiertosuei-2026-1.csv" and enero["hasta"] == "2026-01"

    def test_falta_algo_o_se_repite(self, monkeypatch):
        self._paquete(monkeypatch, self._todos()[1:])
        with pytest.raises(EfluentesInvalido, match="el metadato"):
            ef.recursos_vigentes()
        self._paquete(monkeypatch, self._todos()[:1])
        with pytest.raises(EfluentesInvalido, match="ningún dato"):
            ef.recursos_vigentes()
        self._paquete(monkeypatch, self._todos() + [self._r("Datos Efluentes Industriales - Enero 2026", "dup.csv")])
        with pytest.raises(EfluentesInvalido, match="figura dos veces"):
            ef.recursos_vigentes()

    def test_los_periodos_que_tocan_un_rango(self, monkeypatch):
        self._paquete(monkeypatch, self._todos())
        v = ef.recursos_vigentes()
        assert [p["desde"] for p in ef.periodos_que_tocan("2026-01", "2026-11", v)] == ["2026-01", "2026-11"]
        assert [p["desde"] for p in ef.periodos_que_tocan("2019-05-10", "2019-11-20", v)] == ["2019-01", "2019-10"]
        assert [p["rol"] for p in ef.periodos_que_tocan(date(2015, 3, 1), date(2015, 3, 31), v)] == ["consolidado"]

    def test_un_rango_fuera_de_lo_publicado_se_rechaza_y_dice_que_cubre_la_fuente(self, monkeypatch):
        self._paquete(monkeypatch, self._todos())
        v = ef.recursos_vigentes()
        with pytest.raises(EfluentesInvalido, match=r"2013-01 a 2026-11"):
            ef.periodos_que_tocan("2010-01", "2010-12", v)
        with pytest.raises(EfluentesInvalido, match="fuera de lo que publica"):
            ef.periodos_que_tocan("2026-10", "2027-03", v)
        with pytest.raises(EfluentesInvalido, match="fuera de lo que publica"):
            ef.periodos_que_tocan("2020-01", "2020-03", v)  # un hueco entre recursos: no se devuelve una lista vacía
        with pytest.raises(EfluentesInvalido, match="al revés"):
            ef.periodos_que_tocan("2026-11", "2026-01", v)
        with pytest.raises(EfluentesInvalido, match="se espera AAAA-MM"):
            ef.periodos_que_tocan("noviembre", "2026-11", v)

    def test_descargar_usa_las_urls_del_catalogo_y_nombres_propios(self, monkeypatch, tmp_path):
        self._paquete(monkeypatch, self._todos())
        pedidas = []
        monkeypatch.setattr(ef.red, "bajar", lambda url, destino, **k: pedidas.append((url, destino.name)) or destino)
        salida = ef.descargar(tmp_path, "2026-01", "2026-11")
        assert set(pedidas) == {
            ("https://x.uy/m.txt", "metadatos.txt"),
            ("https://x.uy/datosabiertosuei-2026-1.csv", "efluentes_2026-01.csv"),
            ("https://x.uy/datosabiertosuei-2026-11.csv", "efluentes_2026-11.csv"),
        }
        assert set(salida) == {"metadatos", "2026-01_2026-01", "2026-11_2026-11"}

    def test_descargar_el_consolidado_lleva_su_rango_en_el_nombre(self, monkeypatch, tmp_path):
        self._paquete(monkeypatch, self._todos())
        nombres = []
        monkeypatch.setattr(ef.red, "bajar", lambda url, destino, **k: nombres.append(destino.name) or destino)
        ef.descargar(tmp_path, "2014-01", "2014-12")
        assert "efluentes_2013-01_2018-12.csv" in nombres


def test_se_declara_en_el_registro():
    assert "efluentes_im" in registro.descubrir()


def test_cli(capsys):
    assert ef.main(["resumen", str(NOV26)]) == 0
    salida = capsys.readouterr().out
    assert "33 muestras" in salida and "metales en 0" in salida
    assert ef.main(["resumen", str(FEB24)]) == 0
    assert "imposible: ph_in_situ=15" in capsys.readouterr().out
    assert ef.main(["muestras", str(NOV26), "--cuenca", "arroyo miguelete"]) == 0
    assert "FRIGORIFICO CENTENARIO" in capsys.readouterr().out
    assert ef.main(["resumen", str(FIX / "nada.csv")]) == 1


@pytest.mark.red
def test_contra_el_catalogo_y_el_mes_mas_reciente_reales(tmp_path):
    """Medido el 2026-12-18: 87 recursos (el metadato, el consolidado, dos de 2019 y 83 meses de 2020 a 2026-11),
    6.803 filas en total. **No baja los 87** (media hora con este servidor): resuelve el catálogo y baja el
    último mes."""
    v = ef.recursos_vigentes()
    assert (
        len(v["periodos"]) >= 86 and v["periodos"][0]["rol"] == "consolidado" and v["periodos"][0]["desde"] == "2013-01"
    )
    assert v["periodos"][-1]["desde"] >= "2026-11" and v["metadatos"]["url"].endswith(".txt")
    ultimo = v["periodos"][-1]
    ruta = ef.red.bajar(ultimo["url"], tmp_path / "ultimo.csv")
    r = ef.leer(ruta)
    assert r["filas"] and "empresa" in r["columnas"] and ef.resumen(r)["filas"] == len(r["filas"])
