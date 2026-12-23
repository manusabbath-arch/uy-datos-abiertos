"""Tests del lector de clima de INIA Salto Grande (segunda fuente externa).

Fijan lo que puede romperse en silencio y dar una serie creíble pero falsa:

- **`TestRechazos`**: cada defecto que el lector promete rechazar (columnas cambiadas,
  fecha duplicada, hueco, archivo vacío, valor fuera de rango físico) tiene su caso.
- **`TestNulos`**: un nulo declarado no es un cero. La lluvia de un día sin dato queda
  `None`, no `0.0`.
- **`TestNormales`**: la normal por día del año usa solo los años declarados, cierra el
  círculo del año (31/12 y 01/01 son vecinos) y cubre el 29/02.
- **`TestClimaDiario`**: la anomalía es el valor menos la normal, un nulo no produce
  anomalía inventada y el año fuera del período normal también se mide.
"""

from __future__ import annotations

import json
import shutil
from datetime import date, timedelta
from pathlib import Path

import pytest

from uydatos import catalogo, inia
from uydatos.inia import (
    COLUMNAS,
    ESTACIONES,
    VENTANA_DIAS,
    ClimaInvalido,
    clima_diario,
    cobertura,
    descargar,
    dias_de_atraso,
    leer_serie,
    normales,
    origen,
    periodo_normal,
    sello,
    tendencia_anual,
)

ENCABEZADO = ",".join(COLUMNAS)
FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _escribir(dir_: Path, anio: int, filas: list[str], encabezado: str = ENCABEZADO, codigo: str = "sg") -> None:
    (dir_ / f"ppt_tmax_tmin_{codigo}_{anio}.csv").write_text("\n".join([encabezado, *filas]) + "\n", encoding="utf-8")


def _copiar_fixture(dir_: Path, estacion: str, anio: int = 2026) -> None:
    shutil.copyfile(
        FIXTURES / f"inia_{estacion}_{anio}_recorte.csv",
        dir_ / f"ppt_tmax_tmin_{estacion}_{anio}.csv",
    )


class TestRechazos:
    def test_columnas_cambiadas(self, tmp_path):
        _escribir(tmp_path, 2020, ["2020-01-01,30.0,15.0,0.0"], "fecha,tmax,tmin,lluvia")
        with pytest.raises(ClimaInvalido, match="columnas"):
            leer_serie(tmp_path)

    def test_fecha_duplicada(self, tmp_path):
        _escribir(tmp_path, 2020, ["2020-01-01,30.0,15.0,0.0", "2020-01-01,31.0,16.0,0.0"])
        with pytest.raises(ClimaInvalido, match="duplicada"):
            leer_serie(tmp_path)

    def test_hueco_de_un_dia(self, tmp_path):
        _escribir(tmp_path, 2020, ["2020-01-01,30.0,15.0,0.0", "2020-01-03,30.0,15.0,0.0"])
        with pytest.raises(ClimaInvalido, match="hueco"):
            leer_serie(tmp_path)

    def test_hueco_entre_anios(self, tmp_path):
        _escribir(tmp_path, 2020, ["2020-12-30,30.0,15.0,0.0"])
        _escribir(tmp_path, 2021, ["2021-01-02,30.0,15.0,0.0"])
        with pytest.raises(ClimaInvalido, match="hueco"):
            leer_serie(tmp_path)

    def test_archivo_sin_filas_de_datos(self, tmp_path):
        _escribir(tmp_path, 2020, [])
        with pytest.raises(ClimaInvalido, match="sin filas"):
            leer_serie(tmp_path)

    def test_directorio_sin_archivos(self, tmp_path):
        with pytest.raises(ClimaInvalido, match="ningún archivo"):
            leer_serie(tmp_path)

    def test_fecha_fuera_del_anio_del_archivo(self, tmp_path):
        _escribir(tmp_path, 2020, ["2019-12-31,30.0,15.0,0.0"])
        with pytest.raises(ClimaInvalido, match="año"):
            leer_serie(tmp_path)

    def test_fecha_ilegible(self, tmp_path):
        _escribir(tmp_path, 2020, ["01/01/2020,30.0,15.0,0.0"])
        with pytest.raises(ClimaInvalido, match="fecha"):
            leer_serie(tmp_path)

    def test_tmax_menor_que_tmin(self, tmp_path):
        _escribir(tmp_path, 2020, ["2020-01-01,10.0,15.0,0.0"])
        with pytest.raises(ClimaInvalido, match="tmax"):
            leer_serie(tmp_path)

    def test_lluvia_negativa(self, tmp_path):
        _escribir(tmp_path, 2020, ["2020-01-01,30.0,15.0,-1.0"])
        with pytest.raises(ClimaInvalido, match="lluvia"):
            leer_serie(tmp_path)

    def test_temperatura_imposible(self, tmp_path):
        _escribir(tmp_path, 2020, ["2020-01-01,90.0,15.0,0.0"])
        with pytest.raises(ClimaInvalido, match="rango"):
            leer_serie(tmp_path)

    def test_numero_ilegible(self, tmp_path):
        _escribir(tmp_path, 2020, ["2020-01-01,abc,15.0,0.0"])
        with pytest.raises(ClimaInvalido, match="número"):
            leer_serie(tmp_path)


class TestNulos:
    def test_lluvia_vacia_queda_none_y_no_cero(self, tmp_path):
        _escribir(tmp_path, 2020, ["2020-01-01,30.0,15.0,", "2020-01-02,30.0,15.0,0.0"])
        serie = leer_serie(tmp_path)
        assert serie[0]["pluviometro"] is None
        assert serie[1]["pluviometro"] == 0.0

    def test_cobertura_cuenta_el_nulo(self, tmp_path):
        _escribir(tmp_path, 2020, ["2020-01-01,30.0,15.0,", "2020-01-02,30.0,15.0,0.0"])
        c = cobertura(leer_serie(tmp_path))
        assert c["nulos"] == {"temperaturaMaxima": 0, "temperaturaMinima": 0, "pluviometro": 1}


class TestCobertura:
    def test_denominador_y_extremos(self, tmp_path):
        _escribir(tmp_path, 2020, [f"2020-01-{d:02d},30.0,15.0,0.0" for d in range(1, 11)])
        c = cobertura(leer_serie(tmp_path))
        assert c["filas"] == 10
        assert c["esperado"] == 10
        assert str(c["primera"]) == "2020-01-01"
        assert str(c["ultima"]) == "2020-01-10"

    def test_serie_vacia_no_se_mide(self):
        with pytest.raises(ClimaInvalido, match="vacía"):
            cobertura([])


def _serie_sintetica(anios, valor):
    """Serie diaria completa; `valor(fecha)` da la tmax, la tmin es tmax - 5, lluvia 0."""
    serie = []
    for anio in anios:
        d = date(anio, 1, 1)
        while d.year == anio:
            t = valor(d)
            serie.append({"fecha": d, "temperaturaMaxima": t, "temperaturaMinima": t - 5.0, "pluviometro": 0.0})
            d += timedelta(days=1)
    return serie


class TestNormales:
    def test_serie_constante_da_normal_constante(self):
        serie = _serie_sintetica(range(2000, 2005), lambda d: 25.0)
        n = normales(serie, 2000, 2004)
        assert len(n) == 366
        assert all(v["tmax"] == pytest.approx(25.0) for v in n.values())

    def test_solo_usa_los_anios_declarados(self):
        serie = _serie_sintetica(range(2000, 2005), lambda d: 10.0 if d.year < 2004 else 99.0)
        n = normales(serie, 2000, 2003)
        assert n[(6, 15)]["tmax"] == pytest.approx(10.0)

    def test_el_anio_cierra_el_circulo(self):
        # Con ventana, el 01/01 debe ver al 31/12 como vecino.
        def valor(d):
            return 40.0 if (d.month, d.day) == (12, 31) else 20.0

        serie = _serie_sintetica(range(2000, 2004), valor)
        n = normales(serie, 2000, 2003)
        assert n[(1, 1)]["tmax"] > 20.0

    def test_29_de_febrero_tiene_normal(self):
        serie = _serie_sintetica(range(2000, 2005), lambda d: 25.0)
        assert (2, 29) in normales(serie, 2000, 2004)

    def test_informa_cuantas_muestras_uso(self):
        serie = _serie_sintetica(range(2000, 2005), lambda d: 25.0)
        n = normales(serie, 2000, 2004)
        assert n[(6, 15)]["n"] >= 5 * (2 * VENTANA_DIAS)

    def test_periodo_sin_datos_no_se_calcula(self):
        serie = _serie_sintetica(range(2000, 2003), lambda d: 25.0)
        with pytest.raises(ClimaInvalido, match="período"):
            normales(serie, 1990, 1995)


class TestClimaDiario:
    def test_anomalia_es_valor_menos_normal(self):
        serie = _serie_sintetica(range(2000, 2005), lambda d: 30.0 if d.year == 2004 else 20.0)
        filas = clima_diario(serie, 2000, 2003)
        f = next(x for x in filas if str(x["fecha"]) == "2004-06-15")
        assert f["anom_tmax"] == pytest.approx(10.0)
        assert f["anom_tmin"] == pytest.approx(10.0)

    def test_nulo_no_inventa_anomalia(self):
        serie = _serie_sintetica(range(2000, 2003), lambda d: 20.0)
        serie[10]["temperaturaMaxima"] = None
        filas = clima_diario(serie, 2000, 2002)
        assert filas[10]["anom_tmax"] is None
        assert filas[10]["anom_tmin"] is not None

    def test_una_fila_por_dia_de_la_serie(self):
        serie = _serie_sintetica(range(2000, 2003), lambda d: 20.0)
        assert len(clima_diario(serie, 2000, 2002)) == len(serie)


class TestAtraso:
    def test_dias_de_atraso(self):
        serie = _serie_sintetica(range(2020, 2021), lambda d: 20.0)
        assert dias_de_atraso(serie, date(2021, 1, 10)) == 10

    def test_serie_vacia_no_se_mide(self):
        with pytest.raises(ClimaInvalido, match="vacía"):
            dias_de_atraso([], date(2021, 1, 10))


class TestTendencia:
    def test_recta_perfecta(self):
        # tmax sube 0,03 C por anio = 0,3 C por decada, sin ruido
        serie = _serie_sintetica(range(2000, 2010), lambda d: 20.0 + 0.03 * (d.year - 2000))
        t = tendencia_anual(serie, 2000, 2009)["tmax"]
        assert t["por_decada"] == pytest.approx(0.3)
        assert t["error_estandar"] == pytest.approx(0.0, abs=1e-9)

    def test_serie_plana(self):
        serie = _serie_sintetica(range(2000, 2010), lambda d: 20.0)
        assert tendencia_anual(serie, 2000, 2009)["tmax"]["por_decada"] == pytest.approx(0.0)

    def test_pocos_anios_no_se_mide(self):
        serie = _serie_sintetica(range(2000, 2002), lambda d: 20.0)
        with pytest.raises(ClimaInvalido, match="años"):
            tendencia_anual(serie, 2000, 2001)

    def test_solo_cuenta_anios_completos(self):
        serie = _serie_sintetica(range(2000, 2005), lambda d: 20.0)
        serie = [f for f in serie if not (f["fecha"].year == 2004 and f["fecha"].month > 6)]
        with pytest.raises(ClimaInvalido, match="años"):
            tendencia_anual(serie, 2003, 2004)


class TestEstaciones:
    def test_mapa_de_las_cinco_estaciones(self):
        assert set(ESTACIONES) == {"sg", "lb", "le", "tb", "tyt"}
        for codigo, datos in ESTACIONES.items():
            assert datos["codigo"] == codigo
            assert datos["dataset"] == f"inia-precipitacion-temps-extremas-{codigo}"
            assert datos["patron"].match(f"ppt_tmax_tmin_{codigo}_2026.csv")
            assert not datos["patron"].match("ppt_tmax_tmin_sg_2026.csv") or codigo == "sg"

    def test_periodo_normal_respeta_la_cobertura_real(self):
        assert periodo_normal() == (1971, 2025)
        assert periodo_normal("le")[0] == 1966
        assert periodo_normal("sg")[0] == 1971
        assert periodo_normal("tyt")[0] == 1973
        assert periodo_normal("lb")[0] == 1973
        assert periodo_normal("tb")[0] == 1987
        assert all(periodo_normal(e)[1] == 2025 for e in ESTACIONES)

    def test_la_normal_no_usa_los_anios_sin_dato_del_comienzo(self):
        # Tacuarembó publica lluvia desde 1978 pero temperatura recién desde octubre de 1986, y a Treinta y
        # Tres le falta lluvia en buena parte de 1972: ese año a medias no entra en la normal.
        def serie(anio_parcial, columna):
            filas, d = [], date(anio_parcial, 1, 1)
            while d.year <= anio_parcial + 1:
                fila = {"fecha": d, "temperaturaMaxima": 20.0, "temperaturaMinima": 10.0, "pluviometro": 1.0}
                if d.year == anio_parcial:
                    fila[columna] = 40.0 if d.month > 9 else None
                filas.append(fila)
                d += timedelta(days=1)
            return filas

        assert normales(serie(1986, "temperaturaMaxima"), estacion="tb")[(12, 1)]["tmax"] == 20.0
        assert normales(serie(1972, "pluviometro"), estacion="tyt")[(12, 1)]["lluvia"] == 1.0

    @pytest.mark.red
    @pytest.mark.parametrize("estacion", sorted(ESTACIONES))
    def test_la_normal_arranca_en_el_primer_anio_completo(self, estacion, tmp_path):
        primero = periodo_normal(estacion)[0]
        urls = {Path(r["url"].split("?")[0]).name: r["url"] for r in catalogo.recursos(ESTACIONES[estacion]["dataset"])}

        def completo(anio):
            nombre = f"ppt_tmax_tmin_{estacion}_{anio}.csv"
            filas = inia.leer_archivo(catalogo.bajar_recurso(urls[nombre], tmp_path / nombre), anio)
            dias = (date(anio + 1, 1, 1) - date(anio, 1, 1)).days
            return len(filas) == dias and all(f[c] is not None for f in filas for c in COLUMNAS[1:])

        assert completo(primero)
        assert not completo(primero - 1)

    def test_el_control_semanal_lee_las_cinco_estaciones(self, monkeypatch, tmp_path):
        pedidas = []

        def falso_descargar(directorio, estacion="sg"):
            pedidas.append(estacion)
            _escribir(directorio, 2020, ["2020-01-01,20.0,10.0,0.0"], codigo=estacion)
            return []

        monkeypatch.setattr(inia, "descargar", falso_descargar)
        assert inia.verificar_fuente(tmp_path) == {"ruta": tmp_path, "filas": 5, "columnas": COLUMNAS}
        assert set(pedidas) == set(ESTACIONES)

    def test_el_control_semanal_avisa_si_se_rompe_una_estacion_nueva(self, monkeypatch, tmp_path):
        def falso_descargar(directorio, estacion="sg"):
            encabezado = "fecha,tmax,tmin,lluvia" if estacion == "lb" else ENCABEZADO
            _escribir(directorio, 2020, ["2020-01-01,20.0,10.0,0.0"], encabezado, codigo=estacion)
            return []

        monkeypatch.setattr(inia, "descargar", falso_descargar)
        with pytest.raises(ClimaInvalido, match="ppt_tmax_tmin_lb_2020.csv"):
            inia.verificar_fuente(tmp_path)

    def test_la_linea_de_base_de_licencias_tiene_las_cinco_estaciones(self):
        ruta = Path(__file__).resolve().parent.parent / "docs" / "licencias.json"
        base = json.loads(ruta.read_text(encoding="utf-8"))["licencias"]
        assert {f["dataset"] for f in base if f["lector"] == "inia"} == {e["dataset"] for e in ESTACIONES.values()}

    def test_descargar_por_defecto_sigue_siendo_salgorande(self, monkeypatch, tmp_path):
        visto = {}
        recursos = [
            {"url": "https://x/download/ppt_tmax_tmin_sg_2026.csv"},
            {"url": "https://x/download/ppt_tmax_tmin_lb_2026.csv"},
        ]

        def falso_recursos(dataset):
            visto["dataset"] = dataset
            return recursos

        def falso_bajar(url, destino):
            visto.setdefault("bajados", []).append(Path(destino).name)
            return Path(destino)

        monkeypatch.setattr(catalogo, "recursos", falso_recursos)
        monkeypatch.setattr(catalogo, "bajar_recurso", falso_bajar)
        escritos = descargar(tmp_path)
        assert visto["dataset"] == "inia-precipitacion-temps-extremas-sg"
        assert visto["bajados"] == ["ppt_tmax_tmin_sg_2026.csv"]
        assert [p.name for p in escritos] == ["ppt_tmax_tmin_sg_2026.csv"]

    def test_descargar_elige_la_estacion_y_su_patron(self, monkeypatch, tmp_path):
        visto = {}
        recursos = [
            {"url": "https://x/download/ppt_tmax_tmin_sg_2026.csv"},
            {"url": "https://x/download/ppt_tmax_tmin_lb_2026.csv"},
        ]

        def falso_recursos(dataset):
            visto["dataset"] = dataset
            return recursos

        def falso_bajar(url, destino):
            visto.setdefault("bajados", []).append(Path(destino).name)
            return Path(destino)

        monkeypatch.setattr(catalogo, "recursos", falso_recursos)
        monkeypatch.setattr(catalogo, "bajar_recurso", falso_bajar)
        escritos = descargar(tmp_path, "lb")
        assert visto["dataset"] == "inia-precipitacion-temps-extremas-lb"
        assert visto["bajados"] == ["ppt_tmax_tmin_lb_2026.csv"]
        assert [p.name for p in escritos] == ["ppt_tmax_tmin_lb_2026.csv"]

    def test_estacion_desconocida_se_rechaza(self, tmp_path):
        origen_ok = {"proveedor": "INIA", "licencia": "odc-uy", "licencia_url": None}
        with pytest.raises(ClimaInvalido, match="estación desconocida"):
            leer_serie(tmp_path, "zz")
        with pytest.raises(ClimaInvalido, match="estación desconocida"):
            descargar(tmp_path, "zz")
        with pytest.raises(ClimaInvalido, match="estación desconocida"):
            origen("zz")
        with pytest.raises(ClimaInvalido, match="estación desconocida"):
            sello(FIXTURES / "inia_lb_2026_recorte.csv", "zz", origen=origen_ok)

    def test_leer_serie_solo_lee_los_archivos_de_su_estacion(self, tmp_path):
        _copiar_fixture(tmp_path, "lb")
        assert len(leer_serie(tmp_path, "lb")) == 6
        with pytest.raises(ClimaInvalido, match="ppt_tmax_tmin_sg_AAAA.csv"):
            leer_serie(tmp_path, "sg")

    def test_muestra_real_las_brujas_2026(self, tmp_path):
        _copiar_fixture(tmp_path, "lb")
        serie = leer_serie(tmp_path, estacion="lb")
        assert len(serie) == 6
        assert list(serie[0]) == ["fecha", *COLUMNAS[1:]]
        assert serie[0] == {
            "fecha": date(2026, 1, 1),
            "temperaturaMaxima": 28.69,
            "temperaturaMinima": 16.12,
            "pluviometro": 0.0,
        }
        assert serie[-1]["fecha"] == date(2026, 1, 6)
        c = cobertura(serie)
        assert c == {
            "filas": 6,
            "esperado": 6,
            "primera": date(2026, 1, 1),
            "ultima": date(2026, 1, 6),
            "nulos": {"temperaturaMaxima": 0, "temperaturaMinima": 0, "pluviometro": 0},
        }

    def test_muestra_real_la_estanzuela_2026(self, tmp_path):
        _copiar_fixture(tmp_path, "le")
        serie = leer_serie(tmp_path, estacion="le")
        assert len(serie) == 6
        assert list(serie[0]) == ["fecha", *COLUMNAS[1:]]
        assert serie[0] == {
            "fecha": date(2026, 1, 1),
            "temperaturaMaxima": 27.4,
            "temperaturaMinima": 21.7,
            "pluviometro": 0.0,
        }
        assert serie[-1]["fecha"] == date(2026, 1, 6)
        assert cobertura(serie)["nulos"] == {"temperaturaMaxima": 0, "temperaturaMinima": 0, "pluviometro": 0}

    def test_validaciones_fisicas_siguen_en_estacion_nueva(self, tmp_path):
        _escribir(tmp_path, 2020, ["2020-01-01,10.0,15.0,0.0"], codigo="lb")
        with pytest.raises(ClimaInvalido, match="tmax"):
            leer_serie(tmp_path, "lb")
        _escribir(tmp_path, 2020, ["2020-01-01,90.0,15.0,0.0"], codigo="lb")
        with pytest.raises(ClimaInvalido, match="rango"):
            leer_serie(tmp_path, "lb")

    def test_origen_lee_el_dataset_de_la_estacion(self, monkeypatch):
        visto = []

        def falso_origen(dataset):
            visto.append(dataset)
            return {"proveedor": "INIA", "licencia": "odc-uy", "licencia_url": None}

        monkeypatch.setattr(catalogo, "origen", falso_origen)
        assert origen()["licencia"] == "odc-uy"
        assert origen("lb")["proveedor"] == "INIA"
        assert visto == ["inia-precipitacion-temps-extremas-sg", "inia-precipitacion-temps-extremas-lb"]

    def test_sello_incluye_nombre_y_licencia(self):
        licencia = {"proveedor": "INIA", "licencia": "odc-uy", "licencia_url": "https://ejemplo.invalid/l.pdf"}
        s = sello(FIXTURES / "inia_lb_2026_recorte.csv", "lb", origen=licencia)
        assert "Las Brujas" in s["fuente"]
        assert s["proveedor"] == "INIA"
        assert s["licencia"] == "odc-uy"
        assert s["licencia_url"] == "https://ejemplo.invalid/l.pdf"
        assert s["sha256"] and s["filas"] is None
        s_default = sello(FIXTURES / "inia_le_2026_recorte.csv")
        assert "Salto Grande" in s_default["fuente"]

    def test_cli_pasa_la_estacion(self, monkeypatch, tmp_path, capsys):
        visto = []

        def falso_descargar(directorio, estacion="sg"):
            visto.append((Path(directorio), estacion))
            return [Path("x")]

        monkeypatch.setattr(inia, "descargar", falso_descargar)
        assert inia.main(["bajar", str(tmp_path), "--estacion", "tb"]) == 0
        assert visto == [(tmp_path, "tb")]
        assert "1 archivos bajados" in capsys.readouterr().out
