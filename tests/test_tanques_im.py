"""Tests del lector de nivel de tanques de la Intendencia de Montevideo (y de su núcleo `niveles_im`).

`fixtures/tanques_im_recorte.csv` son 104 filas reales del semestre 2026-07 a 2026-12 bajado el 2026-12-18,
en el orden del archivo (lo más nuevo primero): las primeras y las últimas, los siete (instante, tanque)
repetidos, los dos negativos, vacíos del corte del 13/09, las lecturas positivas de Matteotti del 15/12 y
filas de Viera, Diamantis y Cufré. `tanques_im_24h_recorte.csv` son 49 filas de la vista de 24 h.
"""

from __future__ import annotations

import inspect
import tracemalloc
from datetime import date, datetime
from pathlib import Path

import pytest

from uydatos import catalogo, registro
from uydatos import niveles_im as n
from uydatos import tanques_im as ti
from uydatos.errores import DatosInvalidos
from uydatos.tanques_im import TanquesInvalido

FIX = Path(__file__).parent / "fixtures"
SEM = FIX / "tanques_im_recorte.csv"
V24 = FIX / "tanques_im_24h_recorte.csv"
ENC = "fecha,nombre,longitud,latitud,nivel"
FILA = "2026-12-17 23:58:00,Goes,-56.1831097,-34.8813738,1.27"


def _csv(tmp_path: Path, *lineas: str, encabezado: str = ENC) -> Path:
    ruta = tmp_path / "datos.csv"
    ruta.write_text("\n".join([encabezado, *lineas]) + "\n", encoding="utf-8")
    return ruta


class TestLeer:
    def test_la_muestra_real_se_lee_tipada_y_ordenada(self):
        r = ti.leer(SEM)
        fechas = [x["fecha"] for x in r["filas"]]
        assert fechas == sorted(fechas) and isinstance(fechas[0], datetime)
        assert r["lecturas"] == 97 and len(r["filas"]) == 97
        assert r["unidad_supuesta"] == "m" and "no declarada" in r["unidad_nota"]

    def test_estan_los_siete_tanques_y_el_utf8_llega_intacto(self):
        r = ti.leer(SEM)
        assert set(r["estaciones"]) == set(ti.TANQUES) and "Cufré" in r["estaciones"]
        assert r["estaciones"]["Goes"] == pytest.approx((-56.1831097, -34.8813738))

    def test_los_siete_repetidos_reales_se_descartan_y_se_cuentan(self):
        r = ti.leer(SEM)
        assert r["repetidas"] == 7
        assert len({(x["fecha"], x["estacion"]) for x in r["filas"]}) == len(r["filas"])

    def test_un_repetido_con_otro_valor_se_rechaza(self, tmp_path):
        with pytest.raises(TanquesInvalido, match="repetido con otro valor"):
            ti.leer(_csv(tmp_path, FILA, FILA.replace("1.27", "1.30")))

    def test_un_cero_es_cero_y_un_vacio_es_none(self):
        filas = ti.leer(SEM)["filas"]
        viera = [x for x in filas if x["estacion"] == "Viera"]
        assert viera and all(x["nivel"] == 0.0 for x in viera if x["nivel"] is not None)
        assert any(x["nivel"] is None for x in filas) and ti.leer(SEM)["sin_dato"] == 14

    def test_null_en_texto_vale_como_vacio(self, tmp_path):
        r = ti.leer(_csv(tmp_path, FILA.replace("1.27", "null"), FILA.replace("23:58", "23:56").replace("1.27", "")))
        assert [x["nivel"] for x in r["filas"]] == [None, None] and r["sin_dato"] == 2

    def test_los_negativos_reales_se_conservan_y_se_cuentan(self):
        filas = ti.leer(SEM)["filas"]
        assert any(x["nivel"] == pytest.approx(-2.52) and x["estacion"] == "Goes" for x in filas)
        assert any(x["nivel"] == pytest.approx(-0.04) and x["estacion"] == "Quijote" for x in filas)
        est = ti.resumen(filas)["estaciones"]
        assert est["Goes"]["negativos"] == 1 and est["Goes"]["min"] == pytest.approx(-2.52)

    def test_la_vista_de_24h_tiene_el_mismo_esquema(self):
        r = ti.leer(V24)
        assert len(r["filas"]) == 49 and r["lecturas"] == 49
        assert {x["fecha"].date() for x in r["filas"]} == {date(2026, 12, 18)}

    @pytest.mark.parametrize(
        "cambio,motivo",
        [
            (("Goes", "Cufre"), "estación desconocida"),
            (("1.27", "mucho"), "no numérico en nivel"),
            (("1.27", "<1"), "no numérico en nivel"),
            (("1.27", '"1,27"'), "no numérico en nivel"),
            (("1.27", "500"), "fuera de rango"),
            (("-56.1831097", "-5.6"), "fuera de rango"),
            (("-34.8813738", "34.88"), "fuera de rango"),
            (("2026-12-17 23:58:00", "17/12/2026 23:58"), "fecha ilegible"),
            (("2026-12-17 23:58:00", "2026-12-32 23:58:00"), "fecha imposible"),
        ],
    )
    def test_rechaza_lo_que_cambia_el_dominio(self, tmp_path, cambio, motivo):
        with pytest.raises(TanquesInvalido, match=motivo):
            ti.leer(_csv(tmp_path, FILA.replace(*cambio)))

    def test_una_posicion_que_se_mueve_se_rechaza(self, tmp_path):
        with pytest.raises(TanquesInvalido, match="cambió de posición"):
            ti.leer(_csv(tmp_path, FILA, FILA.replace("23:58", "23:56").replace("-56.1831097", "-56.17")))

    def test_la_posicion_con_mas_decimales_no_cuenta_como_movimiento(self, tmp_path):
        mas = FILA.replace("-56.1831097", "-56.1831097304821").replace("23:58", "23:56")
        assert len(ti.leer(_csv(tmp_path, FILA, mas))["filas"]) == 2

    def test_columnas_vacio_y_ausente(self, tmp_path):
        with pytest.raises(TanquesInvalido, match="columnas inesperadas"):
            ti.leer(_csv(tmp_path, FILA, encabezado=ENC + ",x"))
        with pytest.raises(TanquesInvalido, match="sin filas"):
            ti.leer(_csv(tmp_path))
        with pytest.raises(TanquesInvalido, match="no está en el disco"):
            ti.leer(tmp_path / "nada.csv")
        with pytest.raises(TanquesInvalido, match="columnas, se esperaban 5"):
            ti.leer(_csv(tmp_path, FILA + ",x"))

    def test_una_linea_sin_fecha_se_saltea_y_se_cuenta(self, tmp_path):
        r = ti.leer(_csv(tmp_path, FILA, ",,,,", ""))
        assert len(r["filas"]) == 1 and r["sin_fecha"] == 2

    def test_hereda_de_datos_invalidos(self):
        assert issubclass(TanquesInvalido, DatosInvalidos) and issubclass(TanquesInvalido, n.NivelesInvalido)


class TestOrden:
    def test_se_acepta_de_mas_nuevo_a_mas_viejo_y_al_reves(self, tmp_path):
        a, b = FILA, FILA.replace("23:58", "23:56")
        assert len(ti.leer(_csv(tmp_path, a, b))["filas"]) == 2
        assert len(ti.leer(_csv(tmp_path, b, a))["filas"]) == 2

    def test_un_archivo_desordenado_se_rechaza(self, tmp_path):
        lineas = [FILA.replace("23:58", f"23:{m}") for m in ("58", "56", "57")]  # baja y después sube
        with pytest.raises(TanquesInvalido, match="no viene ordenado"):
            ti.leer(_csv(tmp_path, *lineas))

    def test_el_orden_se_exige_por_tanque_y_no_entre_tanques(self, tmp_path):
        otro = FILA.replace("Goes", "Viera").replace("-56.1831097", "-56.1459597").replace("-34.8813738", "-34.8960331")
        r = ti.leer(_csv(tmp_path, FILA, otro.replace("23:58", "23:50"), FILA.replace("23:58", "23:56")))
        assert len(r["filas"]) == 3


class TestFiltros:
    def test_por_tanque_y_rango(self):
        r = ti.leer(SEM, tanque="Matteotti", desde="2026-12-15", hasta="2026-12-15")
        assert r["filas"] and all(
            x["estacion"] == "Matteotti" and x["fecha"].date() == date(2026, 12, 15) for x in r["filas"]
        )
        assert r["lecturas"] == 97  # las cuentas son del archivo entero, no de lo filtrado

    def test_tanque_desconocido_y_rango_al_reves(self):
        with pytest.raises(TanquesInvalido, match="estación desconocida"):
            ti.leer(SEM, tanque="Pocitos")
        with pytest.raises(TanquesInvalido, match="al revés"):
            ti.leer(SEM, desde="2026-12-31", hasta="2026-12-01")
        with pytest.raises(TanquesInvalido, match="fecha ilegible"):
            ti.leer(SEM, desde="ayer")


class TestResumen:
    def test_un_tanque_que_siempre_marca_cero_se_dice(self):
        r = ti.resumen(ti.leer(SEM))
        assert "Viera" in r["solo_ceros"] and "Goes" not in r["solo_ceros"]
        assert r["estaciones"]["Viera"]["fraccion_ceros"] == 1.0

    def test_matteotti_con_lecturas_positivas_no_es_solo_ceros(self):
        s = ti.resumen(ti.leer(SEM))["estaciones"]["Matteotti"]
        assert s["max"] == pytest.approx(0.11) and not s["solo_ceros"] and 0 < s["fraccion_ceros"] < 1

    def test_un_vacio_no_cuenta_como_cero(self):
        s = ti.resumen(ti.leer(SEM))["estaciones"]["Quijote"]
        assert s["sin_dato"] > 0 and s["con_valor"] == s["filas"] - s["sin_dato"] and s["ceros"] == 0

    def test_el_hueco_mayor_entre_lecturas(self):
        assert ti.resumen(ti.leer(SEM))["estaciones"]["Goes"]["mayor_hueco_s"] > 0

    def test_resumen_de_archivo_da_lo_mismo_que_el_resumen_de_las_filas(self):
        a, b = ti.resumen_archivo(SEM), ti.resumen(ti.leer(SEM))
        assert a["estaciones"] == b["estaciones"] and a["solo_ceros"] == b["solo_ceros"]
        assert a["repetidas"] == 7 and a["filas"] == 97

    def test_resumen_vacio(self):
        with pytest.raises(TanquesInvalido):
            ti.resumen([])

    def test_ultimo_por_tanque_es_la_ultima_lectura_con_valor_de_cada_uno(self):
        u = ti.ultimo_por_tanque(ti.leer(SEM))
        assert set(u) == set(ti.TANQUES) and all(x["nivel"] is not None for x in u.values())
        for nombre, fila in u.items():
            validas = [x["fecha"] for x in ti.leer(SEM)["filas"] if x["estacion"] == nombre and x["nivel"] is not None]
            assert fila["fecha"] == max(validas)


class TestUltimoConVacios:
    def test_si_la_ultima_lectura_esta_vacia_se_usa_la_anterior_con_su_fecha(self, tmp_path):
        r = ti.leer(_csv(tmp_path, FILA.replace("1.27", ""), FILA.replace("23:58", "23:56").replace("1.27", "1.10")))
        u = ti.ultimo_por_tanque(r)["Goes"]
        assert u["nivel"] == pytest.approx(1.10) and u["fecha"].minute == 56  # la fecha dice cuándo fue

    def test_un_tanque_sin_ninguna_lectura_con_valor_no_aparece(self, tmp_path):
        assert ti.ultimo_por_tanque(ti.leer(_csv(tmp_path, FILA.replace("1.27", "")))) == {}


class TestStreaming:
    def test_iterar_es_un_generador(self):
        assert inspect.isgenerator(ti.iterar(SEM))

    def test_medir_un_archivo_grande_no_lo_carga_en_memoria(self, tmp_path):
        """14.000 lecturas con `resumen_archivo`: el pico medido es de 0,2 a 0,6 MB; cargar las filas ocupa 5 MB."""
        ruta = tmp_path / "grande.csv"
        tanques = sorted(ti.TANQUES)
        with ruta.open("w", encoding="utf-8", newline="") as f:
            f.write(ENC + "\n")
            for i in range(2_000):
                seg = 86_400 * 3 - i * 120  # de más nuevo a más viejo, cada 120 s
                fecha = datetime.fromtimestamp(1_800_000_000 + seg).strftime("%Y-%m-%d %H:%M:%S")
                for k, t in enumerate(tanques):
                    f.write(f"{fecha},{t},-56.17,-34.88,{(i % 50) / 10 + k:.2f}\n")
        ti.resumen_archivo(ruta)  # calentamiento: que el pico no incluya las cachés del primer uso
        tracemalloc.start()
        res = ti.resumen_archivo(ruta)
        _, pico = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        assert res["filas"] == 2_000 * 7
        assert pico < 1_000_000, f"pico {pico} bytes para {res['filas']} lecturas"


class TestRecursos:
    def _r(self, nombre, archivo, url=None):
        return {"id": archivo, "name": nombre, "url": url or f"https://x.uy/{archivo}"}

    def _todos(self):
        return [
            self._r(
                "Nivel de tanques de agua (últimas 24 hs.)", "v", "https://x.uy/vistas/nivel_tanques_agua?format=csv"
            ),
            self._r("Nivel de tanques de agua - 07-2026  -  12-2026 ", "s3.csv"),
            self._r("Nivel de tanques de agua - 01-2026  -  06-2026 ", "s2.csv"),
            self._r("Nivel de tanques de agua - 07-2025  -  12-2025 ", "s1.csv"),
            self._r("Un mapa", "mapa.geojson"),
        ]

    def _paquete(self, monkeypatch, recursos):
        monkeypatch.setattr(catalogo, "accion", lambda *a, **k: {"resources": recursos})

    def test_resuelve_la_vista_y_ordena_los_semestres(self, monkeypatch):
        self._paquete(monkeypatch, self._todos())
        v = ti.recursos_vigentes()
        assert v["ultimas_24h"]["url"].endswith("format=csv")
        assert [(p["desde"], p["hasta"]) for p in v["periodos"]] == [
            ("2025-07", "2025-12"),
            ("2026-01", "2026-06"),
            ("2026-07", "2026-12"),
        ]

    def test_falta_algo_o_se_repite(self, monkeypatch):
        self._paquete(monkeypatch, self._todos()[1:])
        with pytest.raises(TanquesInvalido, match="vista de 24 h"):
            ti.recursos_vigentes()
        self._paquete(monkeypatch, self._todos()[:1])
        with pytest.raises(TanquesInvalido, match="ningún período"):
            ti.recursos_vigentes()
        self._paquete(monkeypatch, self._todos() + [self._r("Nivel de tanques de agua - 07-2026 - 12-2026", "dup.csv")])
        with pytest.raises(TanquesInvalido, match="figura dos veces"):
            ti.recursos_vigentes()
        self._paquete(monkeypatch, self._todos() + [self._r("Otra vista (últimas 24 hs.)", "v2")])
        with pytest.raises(TanquesInvalido, match="más de una vista"):
            ti.recursos_vigentes()

    def test_los_semestres_que_tocan_un_rango(self, monkeypatch):
        self._paquete(monkeypatch, self._todos())
        v = ti.recursos_vigentes()
        assert [p["archivo"] for p in ti.semestres_que_tocan("2026-05-01", "2026-08-01", v)] == ["s2.csv", "s3.csv"]
        assert [p["archivo"] for p in ti.semestres_que_tocan(date(2026, 12, 1), date(2026, 12, 17), v)] == ["s3.csv"]

    def test_un_rango_fuera_de_lo_publicado_se_rechaza_y_dice_que_cubre_la_fuente(self, monkeypatch):
        self._paquete(monkeypatch, self._todos())
        v = ti.recursos_vigentes()
        with pytest.raises(TanquesInvalido, match=r"2025-07 a 2026-12"):
            ti.semestres_que_tocan("2020-01-01", "2020-02-01", v)
        with pytest.raises(TanquesInvalido, match="fuera de lo que publica"):
            ti.semestres_que_tocan("2026-11-01", "2027-02-01", v)  # a medias: no se devuelve la mitad
        with pytest.raises(TanquesInvalido, match="al revés"):
            ti.semestres_que_tocan("2026-12-01", "2026-01-01", v)

    def test_descargar_baja_el_semestre_vigente_por_catalogo(self, monkeypatch, tmp_path):
        self._paquete(monkeypatch, self._todos())
        pedidas = []
        monkeypatch.setattr(n.red, "bajar", lambda url, destino, **k: pedidas.append(url) or destino)
        rutas = ti.descargar(tmp_path)
        assert {p.name for p in rutas.values()} == {"ultimas_24h.csv", "periodo.csv"}
        assert "https://x.uy/s3.csv" in pedidas and "https://x.uy/s1.csv" not in pedidas

    def test_descargar_historico_baja_cada_semestre_que_toca(self, monkeypatch, tmp_path):
        self._paquete(monkeypatch, self._todos())
        monkeypatch.setattr(n.red, "bajar", lambda url, destino, **k: destino)
        rutas = ti.descargar_historico("2026-05-01", "2026-08-01", tmp_path)
        assert [r.name for r in rutas] == ["semestre_2026-01.csv", "semestre_2026-07.csv"]

    def test_sello_sin_red(self):
        s = ti.sello("ultimas_24h", V24, 49, url="https://x.uy/v")
        assert s["filas"] == 49 and len(s["sha256"]) == 64
        with pytest.raises(TanquesInvalido):
            ti.sello("anual", V24, url="u")


def test_se_declara_en_el_registro():
    d = registro.descubrir()
    assert "tanques_im" in d and "niveles_im" not in d  # el núcleo no es un lector


def test_cli(capsys):
    assert ti.main(["ultimo", str(V24)]) == 0
    capturado = capsys.readouterr()
    assert "Goes" in capturado.out and "no declarada" in capturado.err
    assert ti.main(["resumen", str(SEM)]) == 0
    assert "solo ceros: Viera" in capsys.readouterr().out
    assert ti.main(["tanque", str(SEM), "Goes", "2026-12-17", "2026-12-17"]) == 0
    assert ti.main(["tanque", str(SEM), "Pocitos"]) == 1


@pytest.mark.red
def test_contra_el_catalogo_y_la_vista_de_24h_reales(tmp_path):
    """Medido el 2026-12-18: la vista de 24 h tenía 1.728 filas y 7 tanques; el semestre vigente declaraba
    46.932.351 bytes. **No baja el semestre** (47 MB y un servidor lento): solo lo resuelve por catálogo."""
    v = ti.recursos_vigentes()
    assert v["periodos"][-1]["desde"] >= "2026-07" and len(v["periodos"]) >= 9
    vigente = ti.semestres_que_tocan(date.today(), date.today(), v)[0]
    assert int(vigente["bytes"]) > 40_000_000 and vigente["url"].endswith(".csv")
    ruta = n.red.bajar(v["ultimas_24h"]["url"], tmp_path / "v.csv")
    r = ti.leer(ruta)
    assert set(r["estaciones"]) == set(ti.TANQUES) and r["filas"]
    assert ti.ultimo_por_tanque(r)


def test_verificar_filas_son_estaciones_y_no_lecturas(monkeypatch, tmp_path):
    """La vista de 24 h crece a lo largo del día (desde la medianoche): el informe cuenta una fila
    por estación, no una por lectura. Mismas estaciones, distinta cantidad de lecturas: misma `filas`."""
    import shutil

    from uydatos import red
    from uydatos import tanques_im as mod

    fixture = Path(__file__).parent / "fixtures" / "tanques_im_24h_recorte.csv"
    monkeypatch.setattr(mod, "recursos_vigentes", lambda: {"ultimas_24h": {"url": "https://x/24h.csv"}})

    def bajar(url, destino, **_):
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(fixture, destino)
        return destino

    monkeypatch.setattr(red, "bajar", bajar)
    resultado = mod.verificar_fuente(tmp_path / "completo")
    assert resultado["filas"] == 7, "una fila por estación, no por lectura"
    assert len({x["estacion"] for x in mod.leer(fixture)["filas"]}) == 7
    # menos lecturas: el archivo cortado a la mitad (sin sus estaciones completas) cuenta sus propias estaciones
    corto = tmp_path / "corto.csv"
    lineas = fixture.read_text(encoding="utf-8").splitlines(keepends=True)
    corto.write_text("".join(lineas[: len(lineas) // 2]), encoding="utf-8")

    def bajar_corto(url, destino, **_):
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(corto, destino)
        return destino

    monkeypatch.setattr(red, "bajar", bajar_corto)
    menos = mod.verificar_fuente(tmp_path / "corto")
    assert menos["filas"] == len({x["estacion"] for x in mod.leer(corto)["filas"]})
