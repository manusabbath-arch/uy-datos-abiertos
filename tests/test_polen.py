"""Tests del lector del monitoreo de polen y esporas de Montevideo (Intendencia + Facultad de Ciencias).

Las muestras de `fixtures/polen_*` son filas reales bajadas el 2026-12-18, en los bytes originales:
`polen_2023_recorte.csv` conserva el error de tipeo `artamisia` del encabezado de 2023 y el hueco del 22 al
24 de marzo; `polen_2026_recorte.csv` trae las tres primeras fechas, `Otras hierbas` con concentración, filas
cuyo nivel no es el máximo de sus grupos, filas sin ninguna concentración, ventanas de 72 y 96 h y la fila de
ventanas mixtas del 2026-07-02; los dos metadatos son los CSV enteros.
"""

from __future__ import annotations

import csv
import io
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from uydatos import catalogo, polen, registro
from uydatos.errores import DatosInvalidos
from uydatos.polen import PolenInvalido

FIX = Path(__file__).parent / "fixtures"
A2026 = FIX / "polen_2026_recorte.csv"
A2023 = FIX / "polen_2023_recorte.csv"
A2025 = FIX / "polen_2025_final.csv"
OTRAS_HIERBAS = FIX / "polen_otras_hierbas.csv"
META = FIX / "polen_metadatos_datos.csv"
META_ESTACION = FIX / "polen_metadatos_estacion.csv"

ENCABEZADO = A2026.read_bytes().split(b"\n")[0].decode("utf-8")
COLUMNAS = next(csv.reader(io.StringIO(ENCABEZADO)))


def _csv(tmp_path: Path, *filas: dict, columnas=None) -> Path:
    cols = columnas or COLUMNAS
    base = {
        "id": "alergenicos:fcien:hongos", "tipo_muestra": "hongos", "longitud": "-56.11756", "latitud": "-34.88272",
        "nombre": "Esporas de hongos", "fechahora_muestra": "2026-03-02 16:00:00",
        "fecha_muestra": "2026-03-02 00:00:00",
        "nivel": "bajo",
    }  # fmt: skip
    salida = io.StringIO()
    w = csv.writer(salida, lineterminator="\n")
    w.writerow(cols)
    for f in filas:
        d = {**base, **f}
        w.writerow([d.get(c, "") for c in cols])
    ruta = tmp_path / "p.csv"
    ruta.write_bytes(salida.getvalue().encode("utf-8"))
    return ruta


CLADO = {
    "cladosporium_nombre": "Cladosporium",
    "cladosporium_concentracion": "867.1891",
    "cladosporium_tiempomuestreo": "1440",
    "cladosporium_nivel": "alto",
}


def _por_tipo(res, fecha, tipo):
    return next(m for m in res["muestreos"] if m["fecha"] == fecha and m["tipo_muestra"] == tipo)


def _med(res, fecha, tipo, taxon):
    return next(
        m for m in res["mediciones"] if m["fecha"] == fecha and m["tipo_muestra"] == tipo and m["taxon"] == taxon
    )


class TestLeer:
    def test_las_tres_muestras_del_primer_dia_real(self):
        r = polen.leer(A2026)
        d = date(2026, 2, 24)
        assert [(m["tipo_muestra"], m["nivel"]) for m in r["muestreos"] if m["fecha"] == d] == [
            ("hongos", "alto"),
            ("polenarboles", "bajo"),
            ("polenhierbas", "medio"),
        ]
        assert r["desde"] == d and r["estacion"] == polen.ESTACION

    def test_una_concentracion_con_su_unidad_ventana_y_nivel(self):
        m = _med(polen.leer(A2026), date(2026, 2, 24), "hongos", "Cladosporium")
        assert m["concentracion"] == pytest.approx(867.1891) and m["unidad"] == "esporas/m3"
        assert (m["ventana_min"], m["ventana_horas"]) == (1440, 24.0)
        assert (m["nivel_publicado"], m["nivel_calculado"], m["umbrales"]) == ("alto", "alto", (173, 529))
        assert m["discrepancia"] is False

    def test_el_polen_va_en_granos_y_los_hongos_en_esporas(self):
        r = polen.leer(A2026)
        assert _med(r, date(2026, 2, 24), "polenhierbas", "Parietaria y afines")["unidad"] == "granos/m3"
        assert {m["unidad"] for m in r["mediciones"] if m["tipo_muestra"] == "hongos"} == {"esporas/m3"}

    def test_un_grupo_sin_nivel_en_el_metadato_no_trae_nivel_ni_umbral(self):
        m = _med(polen.leer(A2026), date(2026, 2, 24), "hongos", "Otras esporas fúngicas")
        assert m["concentracion"] == pytest.approx(768.9529)
        assert m["nivel_publicado"] is None and m["nivel_calculado"] is None and m["umbrales"] is None

    def test_otras_compuestas_trae_umbral_pero_la_fuente_no_publica_su_nivel(self):
        m = next(
            x
            for x in polen.leer(A2026)["mediciones"]
            if x["taxon"] == "Otras compuestas" and x["concentracion"] is not None
        )
        assert m["umbrales"] == (10, 25) and m["nivel_publicado"] is None and m["nivel_calculado"] is None

    def test_la_columna_otras_cambia_de_significado_y_se_lee_por_su_nombre(self):
        mediciones = polen.leer(A2026)["mediciones"] + polen.leer(OTRAS_HIERBAS)["mediciones"]
        nombres = {m["taxon"] for m in mediciones if m["grupo"] == "otras"}
        assert nombres == {"Otras esporas fúngicas", "Otras arbóreas", "Otras compuestas", "Otras hierbas"}

    def test_otras_hierbas_con_concentracion_no_tiene_umbral(self):
        con = [
            x
            for x in polen.leer(OTRAS_HIERBAS)["mediciones"]
            if x["taxon"] == "Otras hierbas" and x["concentracion"] is not None
        ]
        assert [m["concentracion"] for m in con] == [pytest.approx(0.65739983), pytest.approx(1.0172322)]
        assert all(m["umbrales"] is None and m["nivel_publicado"] is None for m in con)
        assert all(m["unidad"] == "granos/m3" for m in con)

    def test_una_celda_con_el_nombre_y_sin_dato_es_none_y_nunca_cero(self):
        r = polen.leer(A2026)
        m = _med(r, date(2026, 2, 24), "polenarboles", "Fresno")
        assert m["concentracion"] is None and m["ventana_min"] is None and m["nivel_publicado"] is None
        assert all(x["concentracion"] is None or x["concentracion"] > 0 for x in r["mediciones"])

    def test_cada_muestreo_cuenta_cuantos_taxones_tuvieron_dato(self):
        m = _por_tipo(polen.leer(A2026), date(2026, 2, 24), "polenarboles")
        assert (
            m["con_dato"] == 2 + 1 and m["sin_dato"] == 3
        )  # cipreses, eucalipto y otras; fresno, olivo y plátano vacíos
        assert m["con_dato"] + m["sin_dato"] == 6

    def test_una_fila_sin_ninguna_concentracion_viene_con_nivel_bajo_y_sin_ventana(self):
        """Real: solo 4 de las 2.016 filas (todas de hierbas) no traen ninguna concentración."""
        vacias = [m for m in polen.leer(A2026)["muestreos"] if m["con_dato"] == 0]
        assert [(m["fecha"], m["tipo_muestra"], m["nivel"]) for m in vacias] == [
            (date(2026, 8, 27), "polenhierbas", "bajo")
        ]
        assert vacias[0]["ventana_min"] is None and vacias[0]["ventanas_min"] == ()

    def test_las_filas_sin_nivel_de_grupo_pero_con_concentracion_dicen_bajo(self):
        """Real: 47 filas no tienen nivel de grupo y 43 tienen concentración, solo en grupos sin nivel (`Otras…`)."""
        todas = polen.leer(A2026)["muestreos"]
        filas = [m for m in todas if m["nivel_maximo_de_grupos"] is None and m["con_dato"] > 0]
        assert len(filas) == 5 and {m["nivel"] for m in filas} == {"bajo"}
        assert not any(m["nivel_distinto"] for m in filas)

    def test_el_nivel_de_la_fila_no_siempre_es_el_maximo_de_sus_grupos(self):
        distintas = [m for m in polen.leer(A2026)["muestreos"] if m["nivel_distinto"]]
        assert len(distintas) == 3
        assert all(m["nivel"] != m["nivel_maximo_de_grupos"] for m in distintas)
        assert not any(m["nivel_distinto"] for m in polen.leer(A2026)["muestreos"] if m["fecha"] == date(2026, 2, 24))

    def test_una_fila_con_ventanas_distintas_entre_sus_grupos(self):
        r = polen.leer(A2026)
        m = _por_tipo(r, date(2026, 7, 2), "polenarboles")
        assert m["ventanas_min"] == (1440, 2880) and m["ventana_min"] == 2880
        assert _med(r, date(2026, 7, 2), "polenarboles", "Fresno")["ventana_min"] == 2880

    def test_los_lunes_cubren_72_horas_y_hay_ventanas_de_96(self):
        r = polen.leer(A2026)
        ventanas = {m["ventana_horas"] for m in r["mediciones"] if m["ventana_min"]}
        assert {24.0, 72.0, 96.0} <= ventanas

    def test_la_hora_del_reporte_es_un_datetime_del_mismo_dia(self):
        for m in polen.leer(A2026)["muestreos"]:
            assert isinstance(m["reportado"], datetime) and m["reportado"].date() == m["fecha"]

    def test_estan_ordenados_por_fecha_y_tipo(self):
        claves = [(m["fecha"], m["tipo_muestra"]) for m in polen.leer(A2026)["muestreos"]]
        assert claves == sorted(claves)

    def test_el_error_de_tipeo_del_encabezado_de_2023_se_acepta(self):
        assert b"artamisia" in A2023.read_bytes().split(b"\n")[0]
        r = polen.leer(A2023)
        assert r["desde"] == date(2023, 3, 13) and r["mediciones"]
        assert not any(m["taxon"] == "Artemisia" for m in r["mediciones"])  # en 2023 esas columnas están vacías

    def test_el_alias_mapea_las_columnas_mal_escritas_a_artemisia(self, tmp_path):
        mal = [c.replace("artemisia", "artamisia") for c in COLUMNAS]
        datos = {
            "artamisia_nombre": "Artemisia",
            "artamisia_concentracion": "2.5",
            "artamisia_tiempomuestreo": "1440",
            "artamisia_nivel": "medio",
        }
        ruta = _csv(tmp_path, {"tipo_muestra": "polenhierbas", **datos}, columnas=mal)
        m = polen.leer(ruta)["mediciones"][0]
        assert (m["grupo"], m["taxon"], m["concentracion"], m["nivel_calculado"]) == (
            "artemisia",
            "Artemisia",
            2.5,
            "medio",
        )

    def test_el_aviso_de_la_facultad_viaja_con_el_resultado(self):
        r = polen.leer(A2026)
        assert "no se hace responsable" in r["aviso"] and "Facultad" in r["aviso"]


class TestRechazos:
    def test_columna_desconocida_o_faltante(self, tmp_path):
        with pytest.raises(PolenInvalido, match="columnas inesperadas"):
            polen.leer(_csv(tmp_path, {}, columnas=COLUMNAS + ["roble_nombre"]))
        with pytest.raises(PolenInvalido, match="columnas inesperadas"):
            polen.leer(_csv(tmp_path, {}, columnas=[c for c in COLUMNAS if c != "olivo_nivel"]))

    @pytest.mark.parametrize(
        "cambio,motivo",
        [
            ({"tipo_muestra": "bacterias"}, "tipo_muestra desconocido"),
            ({"nivel": "extremo"}, "nivel desconocido"),
            ({"fecha_muestra": "02/03/2026"}, "fecha ilegible"),
            ({"fecha_muestra": "2026-13-02 00:00:00"}, "fecha imposible"),
            ({"fechahora_muestra": "ayer"}, "fecha ilegible"),
            ({**CLADO, "cladosporium_concentracion": "-3"}, "no numérica"),
            ({**CLADO, "cladosporium_concentracion": "<1"}, "no numérica"),
            ({**CLADO, "cladosporium_concentracion": "9999999999"}, "fuera de rango"),
            ({**CLADO, "cladosporium_tiempomuestreo": "un día"}, "tiempomuestreo"),
            ({**CLADO, "cladosporium_tiempomuestreo": "0"}, "tiempomuestreo"),
            ({**CLADO, "cladosporium_nivel": "critico"}, "nivel desconocido"),
            ({**CLADO, "cladosporium_nombre": ""}, "sin nombre"),
        ],
    )
    def test_rechaza_lo_que_cambia_el_dominio(self, tmp_path, cambio, motivo):
        with pytest.raises(PolenInvalido, match=motivo):
            polen.leer(_csv(tmp_path, cambio))

    def test_una_muestra_repetida_se_rechaza(self, tmp_path):
        with pytest.raises(PolenInvalido, match="repetida"):
            polen.leer(_csv(tmp_path, {}, {}))

    def test_una_concentracion_en_un_grupo_sin_nombre_no_se_acepta(self, tmp_path):
        with pytest.raises(PolenInvalido, match="sin nombre"):
            polen.leer(_csv(tmp_path, {"alternaria_concentracion": "5", "alternaria_tiempomuestreo": "1440"}))

    def test_archivo_vacio_sin_filas_ausente_y_no_utf8(self, tmp_path):
        v = tmp_path / "v.csv"
        v.write_bytes(b"")
        with pytest.raises(PolenInvalido, match="archivo vacío"):
            polen.leer(v)
        with pytest.raises(PolenInvalido, match="sin filas"):
            polen.leer(_csv(tmp_path))
        with pytest.raises(PolenInvalido, match="no está en el disco"):
            polen.leer(tmp_path / "nada.csv")
        malo = tmp_path / "l1.csv"
        malo.write_bytes(ENCABEZADO.encode("utf-8") + b"\nfila \xe9 en latin-1\n")
        with pytest.raises(PolenInvalido, match="UTF-8"):
            polen.leer(malo)

    def test_una_linea_sin_fecha_se_saltea_y_se_cuenta(self, tmp_path):
        ruta = _csv(tmp_path, {})
        ruta.write_bytes(ruta.read_bytes() + b"," * (len(COLUMNAS) - 1) + b"\n")
        r = polen.leer(ruta)
        assert len(r["muestreos"]) == 1 and r["sin_fecha"] == 1

    def test_hereda_de_datos_invalidos(self):
        assert issubclass(PolenInvalido, DatosInvalidos)


class TestUmbrales:
    def test_los_umbrales_del_codigo_son_los_del_metadato_oficial(self):
        assert polen.leer_umbrales(META) == polen.UMBRALES

    def test_son_trece_taxones_y_los_otros_tres_grupos_no_tienen(self):
        u = polen.leer_umbrales(META)
        assert len(u) == 13 and u["otras compuestas"] == (10, 25)
        assert not {"otras arboreas", "otras hierbas", "otras esporas fungicas"} & set(u)

    @pytest.mark.parametrize(
        "taxon,valor,esperado",
        [
            ("Altamisa", 0.99, "bajo"),
            ("Altamisa", 1, "medio"),
            ("Altamisa", 2, "medio"),
            ("Altamisa", 2.0001, "alto"),
            ("Fresno", 15.9, "bajo"),
            ("Fresno", 16, "medio"),
            ("Fresno", 90, "medio"),
            ("Fresno", 90.5, "alto"),
            ("Plátano", 7, "medio"),
            ("Cladosporium", 529, "medio"),
            ("Cladosporium", 529.1, "alto"),
        ],
    )
    def test_los_bordes_de_cada_nivel(self, taxon, valor, esperado):
        assert polen.nivel_de(taxon, valor) == esperado

    def test_un_taxon_sin_umbral_se_rechaza(self):
        with pytest.raises(PolenInvalido, match="sin umbrales"):
            polen.nivel_de("Otras hierbas", 3)

    def test_un_metadato_inconsistente_se_rechaza(self, tmp_path):
        malo = tmp_path / "m.csv"
        malo.write_text(
            "Datos,Explicación\n"
            "Altamisa_nivel: bajo,x <1 grano/m3\n"
            "Altamisa_nivel: medio,x 3-4 granos/m3\n"
            "Altamisa_nivel: alto,x >4 granos/m3\n",
            encoding="utf-8",
        )
        with pytest.raises(PolenInvalido, match="umbrales"):
            polen.leer_umbrales(malo)

    def test_la_discrepancia_entre_el_nivel_publicado_y_el_calculado_se_marca_sin_rechazar(self, tmp_path):
        r = polen.leer(_csv(tmp_path, {**CLADO, "cladosporium_concentracion": "10", "nivel": "alto"}))
        m = (
            r["mediciones"][0]
            if r["mediciones"][0]["taxon"] == "Cladosporium"
            else next(x for x in r["mediciones"] if x["taxon"] == "Cladosporium")
        )
        assert (m["nivel_publicado"], m["nivel_calculado"], m["discrepancia"]) == ("alto", "bajo", True)
        assert r["niveles_discrepantes"] == 1

    def test_la_fuente_real_no_tiene_ninguna_discrepancia(self):
        assert polen.leer(A2026)["niveles_discrepantes"] == 0 and polen.leer(A2023)["niveles_discrepantes"] == 0

    def test_la_estacion_del_metadato(self):
        filas = [f for f in csv.reader(io.StringIO(META_ESTACION.read_text(encoding="utf-8"), newline="")) if f]
        assert filas[1][0] == "Malvín Norte" and (filas[1][1], filas[1][2]) == ("580653", "6139610")
        assert polen.ESTACION.startswith("Malvín Norte") and "Facultad de Ciencias" in filas[1][3]

    def test_un_dia_sin_muestra_entre_dos_de_24_horas_es_un_hueco(self):
        """Real: hongos 2023-03-22 y 2023-03-24 con ventana de 24 h: el 23 no tiene cobertura."""
        # la muestra es discontinua (primeras filas y el 22 y el 24): solo este hueco es del dato real
        h = [
            x
            for x in polen.huecos(polen.leer(A2023))
            if x["tipo_muestra"] == "hongos" and x["desde"] == date(2023, 3, 23)
        ]
        assert h == [{"tipo_muestra": "hongos", "desde": date(2023, 3, 23), "hasta": date(2023, 3, 23), "dias": 1}]

    def test_un_lunes_de_72_horas_no_deja_hueco_con_el_viernes(self):
        r = polen.leer(A2026)
        lunes = [m for m in r["muestreos"] if m["ventana_min"] == 4320]
        assert lunes and all(m["fecha"].weekday() == 0 for m in lunes)

    def test_el_hueco_de_cinco_meses_entre_2025_y_2026(self):
        a = polen.leer(A2025)
        b = polen.leer(A2026)
        h = [x for x in polen.huecos({"muestreos": a["muestreos"] + b["muestreos"]}) if x["tipo_muestra"] == "hongos"]
        grande = next(x for x in h if x["desde"] == date(2025, 9, 19))  # lo demás son saltos de mi muestra
        assert grande["hasta"] == date(2026, 2, 23) and grande["dias"] == 158

    def test_la_ventana_de_72_horas_del_lunes_cubre_el_fin_de_semana(self):
        def m(f, v):
            return {"fecha": f, "tipo_muestra": "hongos", "ventana_min": v}

        viernes, lunes, martes = date(2026, 3, 6), date(2026, 3, 9), date(2026, 3, 10)
        assert polen.huecos([m(viernes, 1440), m(lunes, 4320)]) == []
        # con ventana de 24 h el lunes dejaría sábado y domingo sin cubrir
        assert polen.huecos([m(viernes, 1440), m(lunes, 1440)]) == [
            {"tipo_muestra": "hongos", "desde": date(2026, 3, 7), "hasta": date(2026, 3, 8), "dias": 2}
        ]
        assert polen.huecos([m(viernes, 1440), m(martes, 4320)]) == [
            {"tipo_muestra": "hongos", "desde": date(2026, 3, 7), "hasta": date(2026, 3, 7), "dias": 1}
        ]

    def test_las_filas_sin_ventana_no_entran_en_el_calculo(self):
        def m(f, v):
            return {"fecha": f, "tipo_muestra": "hongos", "ventana_min": v}

        sin = m(date(2026, 3, 9), None)  # fila sin ninguna concentración: no es una muestra
        assert polen.huecos([m(date(2026, 3, 6), 1440), sin, m(date(2026, 3, 10), 1440)]) == [
            {"tipo_muestra": "hongos", "desde": date(2026, 3, 7), "hasta": date(2026, 3, 9), "dias": 3}
        ]

    def test_aceptan_una_lista_de_muestreos(self):
        r = polen.leer(A2023)
        assert polen.huecos(r["muestreos"]) == polen.huecos(r)


class TestConsultas:
    def test_serie_de_un_taxon_sin_acentos_ni_mayusculas(self):
        r = polen.leer(A2026)
        a, b = polen.serie(r, "plátano"), polen.serie(r, "Platano")
        assert a == b and all(x["concentracion"] is not None for x in a)

    def test_serie_por_rango(self):
        r = polen.leer(A2026)
        s = polen.serie(r, "cladosporium", desde="2026-02-24", hasta="2026-02-24")
        assert len(s) == 1 and s[0]["fecha"] == date(2026, 2, 24)

    def test_serie_de_un_taxon_desconocido_dice_cuales_hay(self):
        with pytest.raises(PolenInvalido, match="taxón desconocido"):
            polen.serie(polen.leer(A2026), "roble")

    def test_ultimos_da_la_ultima_medicion_de_cada_taxon_de_la_semana(self):
        r = polen.leer(A2026)
        u = polen.ultimos(r, dias=7)
        assert u and all(r["hasta"] - m["fecha"] <= timedelta(days=7) for m in u.values())
        assert all(m["concentracion"] is not None for m in u.values())

    def test_ultimos_no_incluye_a_los_taxones_sin_dato_en_la_ventana(self):
        u = polen.ultimos(polen.leer(A2026), dias=0)
        assert all(m["fecha"] == polen.leer(A2026)["hasta"] for m in u.values())

    def test_resumen(self):
        s = polen.resumen(polen.leer(A2026))
        assert (
            s["muestreos"] == 29
            and sum(s["tipos"].values()) == 29
            and set(s["tipos"]) == {"hongos", "polenarboles", "polenhierbas"}
        )
        assert (
            s["sin_ninguna_concentracion"] == 1 and s["niveles_discrepantes"] == 0 and s["nivel_de_fila_distinto"] == 3
        )
        with pytest.raises(PolenInvalido):
            polen.resumen({"muestreos": [], "mediciones": []})

    def test_sello_sin_red(self):
        s = polen.sello(A2026, 29, url="https://x.uy/p.csv")
        assert s["filas"] == 29 and len(s["sha256"]) == 64


class TestRecursos:
    def _r(self, nombre, archivo):
        return {"id": archivo, "name": nombre, "url": f"https://x.uy/{archivo}", "size": 10}

    def _todos(self):
        return [
            self._r("Metadatos de estación de muestreo", "me.csv"),
            self._r("Metadatos de datos aeropalinológicos", "md.csv"),
            self._r("Medidas de monitoreo - 2026", "m26.csv"),
            self._r("Medidas de monitoreo - 2025", "m25.csv"),
            self._r("Medidas de monitoreo - 2024", "m24.csv"),
            self._r("Un mapa", "mapa.geojson"),
        ]

    def _paquete(self, monkeypatch, recursos):
        monkeypatch.setattr(catalogo, "accion", lambda *a, **k: {"resources": recursos})

    def test_resuelve_cada_rol_por_nombre_y_ordena_los_anios(self, monkeypatch):
        self._paquete(monkeypatch, self._todos())
        v = polen.recursos_vigentes()
        assert v["metadatos_datos"]["archivo"] == "md.csv" and v["metadatos_estacion"]["archivo"] == "me.csv"
        assert [(a["anio"], a["archivo"]) for a in v["anios"]] == [
            (2024, "m24.csv"),
            (2025, "m25.csv"),
            (2026, "m26.csv"),
        ]

    def test_falta_algo_o_se_repite(self, monkeypatch):
        self._paquete(monkeypatch, self._todos()[2:])
        with pytest.raises(PolenInvalido, match="no se encontró"):
            polen.recursos_vigentes()
        self._paquete(monkeypatch, self._todos() + [self._r("Medidas de monitoreo - 2026", "dup.csv")])
        with pytest.raises(PolenInvalido, match="figura dos veces"):
            polen.recursos_vigentes()

    def test_los_anios_que_tocan_un_rango(self, monkeypatch):
        self._paquete(monkeypatch, self._todos())
        v = polen.recursos_vigentes()
        assert [a["anio"] for a in polen.anios_que_tocan("2024-11-01", "2025-02-01", v)] == [2024, 2025]
        with pytest.raises(PolenInvalido, match="fuera de lo que publica"):
            polen.anios_que_tocan("2020-01-01", "2020-02-01", v)
        with pytest.raises(PolenInvalido, match="al revés"):
            polen.anios_que_tocan("2026-02-01", "2025-01-01", v)

    def test_descargar_usa_las_urls_del_catalogo(self, monkeypatch, tmp_path):
        self._paquete(monkeypatch, self._todos())
        pedidas = []
        monkeypatch.setattr(
            polen.red, "bajar", lambda url, destino, **k: pedidas.append((url, destino.name)) or destino
        )
        polen.descargar(tmp_path, "2025-06-01", "2026-03-01")
        assert set(pedidas) == {
            ("https://x.uy/md.csv", "metadatos_datos.csv"), ("https://x.uy/me.csv", "metadatos_estacion.csv"),
            ("https://x.uy/m25.csv", "polen_2025.csv"), ("https://x.uy/m26.csv", "polen_2026.csv"),
        }  # fmt: skip


def test_se_declara_en_el_registro():
    assert "polen" in registro.descubrir()


def test_cli(capsys):
    assert polen.main(["ultimos", str(A2026), "7"]) == 0
    assert "no se hace responsable" in capsys.readouterr().err
    assert polen.main(["serie", str(A2026), "Cladosporium"]) == 0
    assert "867" in capsys.readouterr().out
    assert polen.main(["huecos", str(A2023)]) == 0
    assert "2023-03-23" in capsys.readouterr().out
    assert polen.main(["serie", str(A2026), "roble"]) == 1


@pytest.mark.red
def test_contra_el_catalogo_y_el_anio_en_curso_reales(tmp_path):
    """Medido el 2026-12-18: 4 años (2023 a 2026), 2.016 filas, 688 fechas distintas del 2023-03-13 al 2026-12-10,
    13 taxones y niveles publicados que coinciden con los umbrales del metadato en las 4.154 celdas comparables."""
    rutas = polen.descargar(tmp_path, date.today(), date.today())
    umbrales = polen.leer_umbrales(rutas["metadatos_datos"])
    assert umbrales == polen.UMBRALES
    r = polen.leer(next(v for k, v in rutas.items() if k.startswith("polen_")))
    assert len(r["muestreos"]) >= 400 and r["niveles_discrepantes"] == 0
    assert {m["tipo_muestra"] for m in r["muestreos"]} == {"hongos", "polenarboles", "polenhierbas"}
