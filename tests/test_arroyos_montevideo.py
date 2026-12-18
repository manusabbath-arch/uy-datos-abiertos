"""Tests del lector del monitoreo de calidad de agua en arroyos de Montevideo (Intendencia de Montevideo).

`fixtures/arroyos_recorte.csv` son 38 filas reales del CSV bajado el 2026-12-18, en los bytes originales y en el
orden de la fuente (lo más nuevo primero): las cinco de la última fecha (2026-07-29), filas sin ISCA con todos sus
insumos, una estación que nunca tiene ISCA, filas con el campo vacío, un `nh3` en cero, oxígeno casi nulo,
coliformes de millones y una fila de cada una de las 32 estaciones.
"""

from __future__ import annotations

import io
from datetime import date
from pathlib import Path

import pytest

from uydatos import arroyos_montevideo as a
from uydatos import catalogo, registro
from uydatos.arroyos_montevideo import ArroyosInvalido
from uydatos.errores import DatosInvalidos

FIX = Path(__file__).parent / "fixtures" / "arroyos_recorte.csv"
ENCABEZADO = FIX.read_bytes().split(b"\n")[0].decode("utf-8")
COLUMNAS = ENCABEZADO.split(",")


def _csv(tmp_path: Path, *filas: dict, columnas=None) -> Path:
    cols = columnas or COLUMNAS
    base = {
        "fecha": "2026-07-29", "estacion_muestreo": "LP1", "nombre_arroyo": "Las Piedras", "temperatura": "14",
        "ph": "7.83", "ce": "982", "od": "8.93", "dbo": "9", "dqo": "38", "sst": "25", "amonio_n_nh4": "13.5",
        "fosforo_total": "0.24", "nitrogeno_total": "13.5", "cromo": "0.005", "plomo": "0.02",
        "coliformes_fecales": "10000", "nh3": "0.228", "isca": "72", "tensoactivos": "0.98",
    }  # fmt: skip
    salida = io.StringIO()
    salida.write(",".join(cols) + "\n")
    for f in filas:
        d = {**base, **f}
        salida.write(",".join(d.get(c, "") for c in cols) + "\n")
    ruta = tmp_path / "a.csv"
    ruta.write_bytes(salida.getvalue().encode("utf-8"))
    return ruta


def _fila(res, fecha, estacion):
    return next(f for f in res["filas"] if f["fecha"] == fecha and f["estacion"] == estacion)


class TestLeer:
    def test_una_fila_real_completa(self):
        f = _fila(a.leer(FIX), date(2026, 7, 29), "LP1")
        assert f["arroyo"] == "Las Piedras"
        assert (f["temperatura"], f["ph"], f["ce"], f["od"]) == (14.0, 7.83, 982.0, 8.93)
        assert (f["dbo"], f["dqo"], f["sst"], f["amonio"]) == (9.0, 38.0, 25.0, 13.5)
        assert (f["fosforo_total"], f["nitrogeno_total"], f["cromo"], f["plomo"]) == (0.24, 13.5, 0.005, 0.02)
        assert (f["coliformes_fecales"], f["nh3"], f["isca"], f["tensoactivos"]) == (10000.0, 0.228, 72, 0.98)

    def test_el_isca_es_un_entero_y_el_resto_son_float(self):
        f = _fila(a.leer(FIX), date(2026, 7, 29), "LP5")
        assert f["isca"] == 64 and isinstance(f["isca"], int) and isinstance(f["dbo"], float)

    def test_el_rango_y_las_estaciones_salen_del_archivo(self):
        r = a.leer(FIX)
        assert r["desde"] == date(2012, 1, 4) and r["hasta"] == date(2026, 7, 29)
        assert len(r["estaciones"]) == 32 and r["filas"] == sorted(
            r["filas"], key=lambda x: (x["fecha"], x["estacion"])
        )

    def test_las_treinta_y_dos_estaciones_y_el_curso_que_dice_la_fuente(self):
        assert len(a.ESTACIONES) == 32
        assert {a.ESTACIONES[e] for e in ("CA1", "CDCH", "CDCN", "MN1", "TO2")} == {"Carrasco"}
        assert {a.ESTACIONES[e] for e in ("M4", "P5", "LP3")} == {"Miguelete", "Pantanoso", "Las Piedras"}

    def test_un_campo_vacio_es_none_y_nunca_cero(self):
        filas = [f for f in a.leer(FIX)["filas"] if f["ph"] is None]
        assert filas and all(f["ce"] is None and f["od"] is None and f["amonio"] is None for f in filas)
        # la temperatura falta en otras filas, no necesariamente en estas (real: 2026-01-14 M4 la trae)
        assert _fila(a.leer(FIX), date(2026, 1, 14), "M4")["temperatura"] == 28.9
        assert _fila(a.leer(FIX), date(2024, 1, 24), "M4")["temperatura"] is None

    def test_el_isca_vacio_no_se_calcula(self):
        """Real: 317 filas traen DBO, SST, CE y temperatura y no traen ISCA. El lector no lo calcula."""
        con_insumos = [
            f for f in a.leer(FIX)["filas"]
            if f["isca"] is None and None not in (f["dbo"], f["sst"], f["ce"], f["temperatura"])
        ]  # fmt: skip
        assert con_insumos and all(f["isca"] is None for f in con_insumos)

    def test_una_estacion_que_nunca_tiene_isca(self):
        m4 = [f for f in a.leer(FIX)["filas"] if f["estacion"] == "M4"]
        assert m4 and all(f["isca"] is None for f in m4)

    def test_isca_presente_con_un_insumo_vacio_se_conserva(self):
        filas = [
            f
            for f in a.leer(FIX)["filas"]
            if f["isca"] is not None and None in (f["dbo"], f["sst"], f["ce"], f["temperatura"])
        ]
        assert len(filas) == 1

    def test_2012_trae_cromo_y_plomo_pero_no_isca_ni_tensoactivos(self):
        f = [x for x in a.leer(FIX)["filas"] if x["fecha"] == date(2012, 1, 4)]
        assert len(f) == 4 and all(x["isca"] is None and x["tensoactivos"] is None for x in f)
        assert all(x["cromo"] is not None and x["plomo"] is not None for x in f)

    def test_el_amoniaco_en_cero_es_cero_y_no_un_vacio(self):
        f = [x for x in a.leer(FIX)["filas"] if x["nh3"] == 0.0]
        assert f and all(x["amonio"] == 0.2 for x in f)

    def test_los_valores_en_el_piso_se_marcan_sin_cambiarlos(self):
        r = a.leer(FIX)
        f = _fila(r, date(2026, 7, 29), "LP1")
        assert f["sst"] == 25.0 and "sst" in f["en_piso"] and "cromo" in f["en_piso"] and "plomo" not in f["en_piso"]
        alto = _fila(r, date(2026, 7, 29), "LP4")
        assert alto["sst"] == 990.0 and "sst" not in alto["en_piso"]

    def test_el_aviso_de_unidades_viaja_con_el_resultado(self):
        r = a.leer(FIX)
        assert "unidades" in r["aviso"] and "no declara" in r["aviso"]

    def test_sin_acentos_y_sin_dato_de_unidades(self):
        assert not any("unidad" in k for k in a.leer(FIX)["filas"][0])


class TestBordes:
    def test_un_campo_vacio_nunca_se_marca_en_el_piso(self, tmp_path):
        r = a.leer(_csv(tmp_path, {"sst": "", "cromo": "", "plomo": "0.005"}))
        assert r["filas"][0]["en_piso"] == ("plomo",)

    def test_serie_respeta_el_rango_de_fechas(self, tmp_path):
        r = a.leer(_csv(tmp_path, {"fecha": "2026-01-10"}, {"fecha": "2026-02-10"}, {"fecha": "2026-03-10"}))
        assert [x["fecha"] for x in a.serie(r, "dbo", desde="2026-02-01", hasta="2026-02-28")] == [date(2026, 2, 10)]
        assert [x["fecha"] for x in a.serie(r, "dbo", desde="2026-02-15")] == [date(2026, 3, 10)]
        assert [x["fecha"] for x in a.serie(r, "dbo", hasta="2026-01-31")] == [date(2026, 1, 10)]

    def test_el_resumen_cuenta_solo_las_filas_sin_isca_que_tenian_todos_los_insumos(self, tmp_path):
        r = a.leer(
            _csv(
                tmp_path,
                {"fecha": "2026-01-10", "isca": ""},
                {"fecha": "2026-02-10", "isca": "", "dbo": ""},
                {"fecha": "2026-03-10", "isca": "50"},
            )
        )
        s = a.resumen(r)
        assert (s["sin_isca"], s["sin_isca_con_insumos"], s["con_isca"]) == (2, 1, 1)


class TestRechazos:
    def test_columnas_distintas(self, tmp_path):
        with pytest.raises(ArroyosInvalido, match="columnas inesperadas"):
            a.leer(_csv(tmp_path, {}, columnas=COLUMNAS + ["zinc"]))
        with pytest.raises(ArroyosInvalido, match="columnas inesperadas"):
            a.leer(_csv(tmp_path, {}, columnas=[c for c in COLUMNAS if c != "isca"]))

    @pytest.mark.parametrize(
        "cambio,motivo",
        [
            ({"fecha": "29/07/2026"}, "fecha ilegible"),
            ({"fecha": "2026-13-29"}, "fecha imposible"),
            ({"estacion_muestreo": "ZZ9"}, "estación desconocida"),
            ({"nombre_arroyo": "Miguelete"}, "curso"),
            ({"dbo": "<5"}, "no numérico"),
            ({"dbo": "-3"}, "no numérico"),
            ({"ph": "15"}, "fuera de rango"),
            ({"temperatura": "80"}, "fuera de rango"),
            ({"isca": "101"}, "fuera de rango"),
            ({"isca": "72.5"}, "no es un entero"),
            ({"od": "99"}, "fuera de rango"),
            ({"coliformes_fecales": "99999999999"}, "fuera de rango"),
        ],
    )
    def test_rechaza_lo_que_cambia_el_dominio(self, tmp_path, cambio, motivo):
        with pytest.raises(ArroyosInvalido, match=motivo):
            a.leer(_csv(tmp_path, cambio))

    def test_una_muestra_repetida(self, tmp_path):
        with pytest.raises(ArroyosInvalido, match="repetida"):
            a.leer(_csv(tmp_path, {}, {}))

    def test_archivo_vacio_sin_filas_ausente_y_no_utf8(self, tmp_path):
        v = tmp_path / "v.csv"
        v.write_bytes(b"")
        with pytest.raises(ArroyosInvalido, match="archivo vacío"):
            a.leer(v)
        with pytest.raises(ArroyosInvalido, match="sin filas"):
            a.leer(_csv(tmp_path))
        with pytest.raises(ArroyosInvalido, match="no está en el disco"):
            a.leer(tmp_path / "nada.csv")
        malo = tmp_path / "l1.csv"
        malo.write_bytes(ENCABEZADO.encode() + b"\n2026-07-29,LP1,Las Piedras,\xe9\n")
        with pytest.raises(ArroyosInvalido, match="UTF-8"):
            a.leer(malo)

    def test_una_fila_con_otro_ancho(self, tmp_path):
        ruta = _csv(tmp_path, {})
        ruta.write_bytes(ruta.read_bytes() + b"2026-07-29,LP2,Las Piedras,14\n")
        with pytest.raises(ArroyosInvalido, match="columnas"):
            a.leer(ruta)

    def test_una_linea_sin_fecha_se_saltea_y_se_cuenta(self, tmp_path):
        ruta = _csv(tmp_path, {})
        ruta.write_bytes(ruta.read_bytes() + b"," * (len(COLUMNAS) - 1) + b"\n")
        r = a.leer(ruta)
        assert len(r["filas"]) == 1 and r["sin_fecha"] == 1

    def test_hereda_de_datos_invalidos(self):
        assert issubclass(ArroyosInvalido, DatosInvalidos)


class TestConsultas:
    def test_ultimo_por_estacion_trae_la_fecha_de_cada_una(self):
        u = a.ultimo_por_estacion(a.leer(FIX))
        assert len(u) == 32 and u["LP1"]["fecha"] == date(2026, 7, 29)
        assert u["P0"]["fecha"] < date(2014, 3, 1)  # una estación que dejó de medirse en 2014

    def test_serie_de_un_parametro_ignora_los_vacios_y_va_de_la_mas_vieja_a_la_nueva(self):
        s = a.serie(a.leer(FIX), "ph", estacion="P1")
        assert [x["fecha"] for x in s] == sorted(x["fecha"] for x in s) and all(x["valor"] is not None for x in s)

    def test_serie_por_arroyo_y_rango(self):
        r = a.leer(FIX)
        s = a.serie(r, "isca", arroyo="las piedras", desde="2026-01-01", hasta="2026-12-31")
        assert {x["estacion"] for x in s} <= {"LP1", "LP2", "LP3", "LP4", "LP5"} and len(
            s
        ) == 6  # LP4 además tiene 2026-02-03

    def test_serie_rechaza_parametro_estacion_o_arroyo_desconocidos(self):
        r = a.leer(FIX)
        with pytest.raises(ArroyosInvalido, match="parámetro desconocido"):
            a.serie(r, "zinc")
        with pytest.raises(ArroyosInvalido, match="estación desconocida"):
            a.serie(r, "ph", estacion="ZZ9")
        with pytest.raises(ArroyosInvalido, match="arroyo desconocido"):
            a.serie(r, "ph", arroyo="Rio Negro")
        with pytest.raises(ArroyosInvalido, match="al revés"):
            a.serie(r, "ph", desde="2026-02-01", hasta="2025-01-01")

    def test_anual_da_n_mediana_extremos_y_cuantas_estaciones(self):
        r = a.leer(FIX)
        anual = a.anual(r, "dbo", arroyo="Las Piedras")
        y26 = next(x for x in anual if x["anio"] == 2026)
        assert (y26["n"], y26["estaciones"], y26["mediana"]) == (6, 5, 7.5)  # LP4 también tiene 2026-02-03
        assert (y26["min"], y26["max"]) == (4.0, 22.0)
        assert [x["anio"] for x in anual] == [2012, 2026] and anual[0]["estaciones"] == 1

    def test_resumen(self):
        s = a.resumen(a.leer(FIX))
        assert s["filas"] == 38 and s["estaciones"] == 32 and s["con_isca"] == s["filas"] - s["sin_isca"]
        assert s["sin_isca_con_insumos"] >= 1 and s["en_piso"]["sst"] >= 1
        with pytest.raises(ArroyosInvalido):
            a.resumen({"filas": []})

    def test_sello_sin_red(self):
        s = a.sello(FIX, 38, url="https://x.uy/a.csv")
        assert s["filas"] == 38 and len(s["sha256"]) == 64


class TestRecursos:
    def _paquete(self, monkeypatch, lista):
        monkeypatch.setattr(catalogo, "recursos", lambda *x, **k: lista)

    def _r(self, nombre, formato="CSV", url="https://x.uy/a.csv"):
        return {"nombre": nombre, "formato": formato, "url": url, "modificado": "2026-12-17"}

    def test_resuelve_el_unico_csv_por_nombre(self, monkeypatch):
        self._paquete(monkeypatch, [self._r("Otro", "JSON", "https://x.uy/o.json"), self._r(a.NOMBRE_RECURSO)])
        assert a.recursos_vigentes()["url"] == "https://x.uy/a.csv"

    def test_un_recurso_con_el_mismo_nombre_pero_otro_formato_no_cuenta(self, monkeypatch):
        json_ = self._r(a.NOMBRE_RECURSO, "JSON", "https://x.uy/a.json")
        self._paquete(monkeypatch, [json_, self._r(a.NOMBRE_RECURSO)])
        assert a.recursos_vigentes()["url"] == "https://x.uy/a.csv"
        self._paquete(monkeypatch, [json_])
        with pytest.raises(ArroyosInvalido, match="no se encontró"):
            a.recursos_vigentes()

    def test_falta_o_se_repite(self, monkeypatch):
        self._paquete(monkeypatch, [self._r("Otro")])
        with pytest.raises(ArroyosInvalido, match="no se encontró"):
            a.recursos_vigentes()
        self._paquete(monkeypatch, [self._r(a.NOMBRE_RECURSO), self._r(a.NOMBRE_RECURSO, url="https://x.uy/b.csv")])
        with pytest.raises(ArroyosInvalido, match="más de un recurso"):
            a.recursos_vigentes()

    def test_descargar_usa_la_url_del_catalogo(self, monkeypatch, tmp_path):
        self._paquete(monkeypatch, [self._r(a.NOMBRE_RECURSO)])
        pedidas = []
        monkeypatch.setattr(a.red, "bajar", lambda url, destino, **k: pedidas.append((url, destino.name)) or destino)
        a.descargar(tmp_path)
        assert pedidas == [("https://x.uy/a.csv", "arroyos_montevideo.csv")]


def test_se_declara_en_el_registro():
    assert "arroyos_montevideo" in registro.descubrir()


def test_cli(capsys):
    assert a.main(["ultimo", str(FIX)]) == 0
    assert "LP1" in capsys.readouterr().out
    assert a.main(["serie", str(FIX), "isca", "--arroyo", "Pantanoso"]) == 0
    assert "2026-07-14" in capsys.readouterr().out
    assert a.main(["anual", str(FIX), "dbo"]) == 0
    assert "2026" in capsys.readouterr().out
    assert a.main(["serie", str(FIX), "zinc"]) == 1


@pytest.mark.red
def test_contra_el_catalogo_real(tmp_path):
    """Medido el 2026-12-18: 100.054 bytes, 1.146 filas, 32 estaciones, de 2012-01-04 a 2026-07-29."""
    r = a.leer(a.descargar(tmp_path))
    assert len(r["filas"]) >= 1146 and len(r["estaciones"]) >= 32 and r["desde"] == date(2012, 1, 4)
