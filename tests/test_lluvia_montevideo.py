"""Tests del lector de la red de pluviómetros de la Intendencia de Montevideo, sin red salvo `red`.

Las muestras de `fixtures/lluvia_montevideo_*` son filas reales bajadas el 2026-12-18: el 29/09/2026 de
Prado y Punta Carretas (una lluvia que acumula hasta 24,9), el cierre de medianoche del 7 al 8/10 (86,614
y de golpe 0,254), un reinicio de equipo a mitad de día (Curva de Maroñas el 03/09: 6,35 y luego 0),
filas corregidas por `No Lluvia`, por mantenimiento y por reubicación del equipo, y 45 filas de la vista de
24 h. El metadato es el TXT entero.
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

import pytest

from uydatos import catalogo, registro
from uydatos import lluvia_montevideo as lm
from uydatos.errores import DatosInvalidos
from uydatos.lluvia_montevideo import LluviaInvalido

FIX = Path(__file__).parent / "fixtures"
CUAT = FIX / "lluvia_montevideo_recorte.csv"
V24 = FIX / "lluvia_montevideo_24h_recorte.csv"
ENCABEZADO = ",".join(lm.COLUMNAS)
PRADO = "MVD:WeatherObserved:00013"
CARRETAS = "MVD:WeatherObserved:00007"
MARONAS = "MVD:WeatherObserved:00009"
FILA = "MVD:WeatherObserved:00013,Pluviómetro - Prado,2026-09-29 09:30:00,-56.2,-34.85,24.892,24.892,VALIDADA,"


def _csv(tmp_path: Path, *lineas: str, encabezado: str = ENCABEZADO) -> Path:
    ruta = tmp_path / "datos.csv"
    ruta.write_text("\n".join([encabezado, *lineas]) + "\n", encoding="utf-8")
    return ruta


def _total(leido, estacion, dia):
    return next(t for t in lm.totales_diarios(leido) if t["estacion_id"] == estacion and t["dia"] == dia)


class TestLeer:
    def test_la_muestra_real_se_lee_tipada_y_ordenada(self):
        r = lm.leer(CUAT)
        fechas = [x["fecha"] for x in r["filas"]]
        assert fechas == sorted(fechas) and isinstance(fechas[0], datetime)
        assert r["unidad"] == "mm" and "inferida" in r["unidad_nota"] and "INUMET" in r["aviso"]
        x = next(
            f for f in r["filas"] if f["estacion_id"] == PRADO and f["fecha"].hour == 9 and f["fecha"].minute >= 30
        )
        assert x["acumulado_mm"] == pytest.approx(24.892) and x["estado"] == "VALIDADA"

    def test_distingue_estaciones_de_pluviometros(self):
        e = lm.leer(CUAT)["estaciones"]
        assert e[CARRETAS]["tipo"] == "estacion" and e[CARRETAS]["estacion"] == "Punta Carretas"
        assert e[PRADO]["tipo"] == "pluviometro" and e[PRADO]["estacion"] == "Prado"

    def test_el_utf8_llega_intacto(self):
        assert any(v["estacion"] == "Curva de Maroñas" for v in lm.leer(CUAT)["estaciones"].values())

    def test_el_valor_validado_y_el_crudo_son_dos_campos(self):
        corregidas = [x for x in lm.leer(CUAT)["filas"] if x["crudo_mm"] != x["acumulado_mm"]]
        no_lluvia = [x for x in corregidas if x["observacion"] == "No Lluvia"]
        assert no_lluvia and all(x["acumulado_mm"] == 0.0 and x["crudo_mm"] > 0 for x in no_lluvia)
        assert any("mantenimiento" in x["observacion"] for x in lm.leer(CUAT)["filas"])
        assert lm.resumen(lm.leer(CUAT))["corregidas"] == len(corregidas)

    def test_la_vista_de_24h_tiene_el_mismo_esquema(self):
        r = lm.leer(V24)
        assert len(r["filas"]) == 45 and r["desde"].date() == r["hasta"].date()

    @pytest.mark.parametrize(
        "cambio,motivo",
        [
            (("24.892,24.892", "24,892,24.892"), "columnas, se esperaban 9"),
            (("24.892,24.892", "mucha,24.892"), "no numérico en precipitacion_crudo"),
            (("24.892,24.892", "24.892,24.892 mm"), "no numérico en precipitacion"),
            (("24.892,24.892", "24.892,1500"), "fuera de rango"),
            (("24.892,24.892", "24.892,-1"), "fuera de rango"),
            (("VALIDADA", "REVISADA"), "estado_medida desconocido"),
            (("2026-09-29 09:30:00", "29/09/2026 09:30"), "fecha ilegible"),
            (("2026-09-29 09:30:00", "2026-13-29 09:30:00"), "fecha imposible"),
            (("-56.2", "-3.2"), "fuera de rango"),
            (("-34.85", "34.85"), "fuera de rango"),
        ],
    )
    def test_rechaza_lo_que_cambia_el_dominio(self, tmp_path, cambio, motivo):
        with pytest.raises(LluviaInvalido, match=motivo):
            lm.leer(_csv(tmp_path, FILA.replace(*cambio)))

    def test_una_celda_vacia_es_none_y_nunca_cero(self, tmp_path):
        r = lm.leer(_csv(tmp_path, FILA.replace("24.892,24.892", "24.892,")))
        assert r["filas"][0]["acumulado_mm"] is None and r["sin_dato"] == 1

    def test_lectura_duplicada_columnas_distintas_y_archivo_vacio(self, tmp_path):
        with pytest.raises(LluviaInvalido, match="duplicada"):
            lm.leer(_csv(tmp_path, FILA, FILA))
        with pytest.raises(LluviaInvalido, match="columnas inesperadas"):
            lm.leer(_csv(tmp_path, FILA, encabezado=ENCABEZADO + ",x"))
        with pytest.raises(LluviaInvalido, match="sin filas"):
            lm.leer(_csv(tmp_path))
        with pytest.raises(LluviaInvalido, match="no está en el disco"):
            lm.leer(tmp_path / "nada.csv")

    def test_una_linea_sin_fecha_se_saltea_y_se_cuenta(self, tmp_path):
        r = lm.leer(_csv(tmp_path, FILA, ",,,,,,,,", ""))
        assert len(r["filas"]) == 1 and r["sin_fecha"] == 2

    def test_la_clase_hereda_de_datos_invalidos(self):
        assert issubclass(LluviaInvalido, DatosInvalidos)


class TestElAcumuladoNoSeSuma:
    """El valor es un acumulado diario: su suma da disparates y el total es el máximo."""

    def test_el_total_es_el_maximo_y_no_la_suma(self):
        leido = lm.leer(CUAT)
        t = _total(leido, PRADO, date(2026, 9, 29))
        suma = sum(
            x["acumulado_mm"]
            for x in leido["filas"]
            if x["estacion_id"] == PRADO and x["fecha"].date() == date(2026, 9, 29)
        )
        assert t["total_mm"] == pytest.approx(24.892)
        assert suma > 10 * t["total_mm"]  # sumar daría una cifra imposible: ese es el error que se evita

    def test_la_serie_de_una_estacion_solo_sube_durante_la_lluvia(self):
        v = [
            x["acumulado_mm"]
            for x in lm.leer(CUAT)["filas"]
            if x["estacion_id"] == PRADO and x["fecha"].date() == date(2026, 9, 29)
        ]
        assert v == sorted(v)

    def test_la_lectura_de_medianoche_cierra_el_dia_anterior(self):
        leido = lm.leer(CUAT)
        assert _total(leido, CARRETAS, date(2026, 10, 7))["total_mm"] == pytest.approx(86.614)
        # el 8/10 solo cuenta lo que se acumuló después de las 00:00:00 (no el 86,614 del cierre)
        assert _total(leido, CARRETAS, date(2026, 10, 8))["total_mm"] < 5

    def test_el_cierre_de_medianoche_no_cuenta_como_reinicio(self):
        assert _total(lm.leer(CUAT), CARRETAS, date(2026, 10, 7))["reinicios"] == 0

    def test_una_lectura_de_medianoche_ya_reiniciada_no_cuenta_como_reinicio_de_equipo(self):
        """Caso real: La Esperanza marcó 0,254 a las 23:55 y 0 a las 00:00:00 (146 de 147 lecturas de las
        00:00:00 repiten el cierre; esta ya vino reiniciada). El día queda en 0,254 y sin reinicio."""
        t = _total(lm.leer(CUAT), "MVD:WeatherObserved:00030", date(2026, 9, 21))
        assert t["total_mm"] == pytest.approx(0.254) and t["reinicios"] == 0

    def test_el_orden_del_archivo_no_importa(self, tmp_path):
        lineas = [FILA.replace("09:30:00", f"09:{m:02d}:00") for m in (50, 10, 30, 20, 40)]
        r = lm.leer(_csv(tmp_path, *lineas))
        assert [x["fecha"].minute for x in r["filas"]] == [10, 20, 30, 40, 50]
        assert r["desde"].minute == 10 and r["hasta"].minute == 50

    def test_un_reinicio_de_equipo_a_mitad_de_dia_marca_cota_inferior(self):
        t = _total(lm.leer(CUAT), MARONAS, date(2026, 9, 3))
        assert t["reinicios"] == 1 and t["total_mm"] == pytest.approx(6.35)

    def test_un_dia_sin_reinicio_tiene_cero(self):
        assert _total(lm.leer(CUAT), PRADO, date(2026, 9, 29))["reinicios"] == 0

    def test_huecos_entre_lecturas(self):
        t = _total(lm.leer(CUAT), MARONAS, date(2026, 9, 3))
        assert t["mayor_hueco_s"] > 0 and isinstance(t["con_huecos"], bool)

    def test_las_descartadas_y_sin_valor_quedan_afuera_y_se_cuentan(self, tmp_path):
        ruta = _csv(
            tmp_path,
            FILA,
            FILA.replace("09:30:00", "09:35:00").replace("24.892,24.892,VALIDADA", "99.9,99.9,DESCARTADA"),
            FILA.replace("09:30:00", "09:40:00").replace("24.892,24.892", "24.892,"),
        )
        t = lm.totales_diarios(lm.leer(ruta))[0]
        assert t["total_mm"] == pytest.approx(24.892) and t["excluidas"] == 2 and t["lecturas"] == 1

    def test_un_dia_sin_ninguna_lectura_utilizable_no_aparece(self, tmp_path):
        ruta = _csv(tmp_path, FILA.replace("24.892,24.892,VALIDADA", "1,1,DESCARTADA"))
        assert lm.totales_diarios(lm.leer(ruta)) == []


class TestConsultas:
    def test_ultimo_por_estacion_es_el_acumulado_del_dia_en_curso(self):
        u = lm.ultimo_por_estacion(lm.leer(V24))
        assert u and all(x["estado"] == "VALIDADA" for x in u.values())
        for eid, fila in u.items():
            assert fila["fecha"] == max(x["fecha"] for x in lm.leer(V24)["filas"] if x["estacion_id"] == eid)

    def test_mas_cercana(self):
        leido = lm.leer(CUAT)
        e = leido["estaciones"][PRADO]
        r = lm.mas_cercana(leido, e["lon"], e["lat"])
        assert r["estacion_id"] == PRADO and r["distancia_km"] < 0.01 and r["tipo"] == "pluviometro"
        lejos = lm.mas_cercana(leido, e["lon"] + 0.2, e["lat"] - 0.1)
        assert lejos["distancia_km"] > 10

    def test_mas_cercana_rechaza_un_punto_fuera_de_montevideo(self):
        with pytest.raises(LluviaInvalido, match="fuera de Montevideo"):
            lm.mas_cercana(lm.leer(CUAT), -57.6, -30.4)
        with pytest.raises(LluviaInvalido, match="vino vacía"):
            lm.mas_cercana([], -56.2, -34.9)

    def test_resumen(self):
        r = lm.resumen(lm.leer(CUAT))
        assert r["estaciones"] >= 3 and r["max_acumulado_mm"] == pytest.approx(86.614) and r["dias_con_reinicio"] >= 1
        with pytest.raises(LluviaInvalido):
            lm.resumen([])

    def test_no_hay_una_funcion_que_sume_la_lluvia(self):
        """Con un acumulado diario, «lluvia de las últimas horas» exigiría inventar: no se ofrece."""
        publicas = {n for n in dir(lm) if not n.startswith("_")}
        assert not {n for n in publicas if "suma" in n or "ultimas_horas" in n or "ultima_hora" in n}


class TestRecursos:
    def _r(self, nombre, archivo, url=None):
        return {"id": archivo, "name": nombre, "url": url or f"https://x.uy/{archivo}"}

    def _todos(self):
        return [
            self._r("Metadatos de los registros pluviométricos", "m.txt"),
            self._r(
                "Registros pluviométricos - últimas 24 hs.",
                "v",
                "https://x.uy/vistas/pluviometros_dia_actual?format=csv",
            ),
            self._r("Registros pluviométricos 202609 - 202612", "c3.csv"),
            self._r("Registros pluviométricos 202601 - 202604", "c1.csv"),
            self._r("Registros pluviométricos 202605 - 202608", "c2.csv"),
            self._r("Registros pluviométricos del año 2023", "p23.rar"),
            self._r("Registros pluviométricos del año 2022", "p22.rar"),
        ]

    def _paquete(self, monkeypatch, recursos):
        monkeypatch.setattr(catalogo, "accion", lambda *a, **k: {"resources": recursos})

    def test_resuelve_cada_rol_por_nombre_y_ordena_los_cuatrimestres(self, monkeypatch):
        self._paquete(monkeypatch, self._todos())
        v = lm.recursos_vigentes()
        assert v["ultimas_24h"]["url"].endswith("format=csv") and v["metadatos"]["archivo"] == "m.txt"
        assert [c["desde"] for c in v["cuatrimestres"]] == ["2026-01", "2026-05", "2026-09"]
        assert v["cuatrimestres"][-1]["hasta"] == "2026-12"
        assert [r["archivo"] for r in v["rar_anuales"]] == ["p23.rar", "p22.rar"]  # no se tratan como ZIP

    def test_un_rar_nunca_es_un_cuatrimestre(self, monkeypatch):
        self._paquete(monkeypatch, self._todos())
        assert all(not c["archivo"].endswith(".rar") for c in lm.recursos_vigentes()["cuatrimestres"])

    def test_falta_algo_o_se_repite(self, monkeypatch):
        self._paquete(monkeypatch, self._todos()[:1])
        with pytest.raises(LluviaInvalido, match="no se encontró"):
            lm.recursos_vigentes()
        self._paquete(monkeypatch, self._todos() + [self._r("Metadatos 2", "m2.txt")])
        with pytest.raises(LluviaInvalido, match="más de un recurso"):
            lm.recursos_vigentes()

    def test_el_cuatrimestre_de_una_fecha(self, monkeypatch):
        self._paquete(monkeypatch, self._todos())
        v = lm.recursos_vigentes()
        assert lm.cuatrimestre_de("2026-06-15", v)["archivo"] == "c2.csv"
        assert lm.cuatrimestre_de(date(2026, 12, 31), v)["archivo"] == "c3.csv"
        assert lm.cuatrimestre_de(datetime(2026, 1, 1, 5), v)["archivo"] == "c1.csv"

    def test_fechas_sin_recurso_dicen_por_que(self, monkeypatch):
        self._paquete(monkeypatch, self._todos())
        v = lm.recursos_vigentes()
        with pytest.raises(LluviaInvalido, match=r"`\.rar` por año"):
            lm.cuatrimestre_de("2023-05-01", v)
        with pytest.raises(LluviaInvalido, match="sin cuatrimestre"):
            lm.cuatrimestre_de("2027-02-01", v)
        with pytest.raises(LluviaInvalido, match="fecha ilegible"):
            lm.cuatrimestre_de("ayer", v)

    def test_descargar_usa_las_urls_del_catalogo(self, monkeypatch, tmp_path):
        self._paquete(monkeypatch, self._todos())
        pedidas = []
        monkeypatch.setattr(lm.red, "bajar", lambda url, destino, **k: pedidas.append(url) or destino)
        rutas = lm.descargar(tmp_path)
        assert {p.name for p in rutas.values()} == {"ultimas_24h.csv", "cuatrimestre.csv", "metadatos.txt"}
        assert "https://x.uy/c3.csv" in pedidas and "https://x.uy/c1.csv" not in pedidas  # el vigente, no el primero

    def test_sello_sin_red(self):
        s = lm.sello("ultimas_24h", V24, 45, url="https://x.uy/v")
        assert s["filas"] == 45 and len(s["sha256"]) == 64
        with pytest.raises(LluviaInvalido):
            lm.sello("anual", V24, url="u")


def test_se_declara_en_el_registro():
    assert "lluvia_montevideo" in registro.descubrir()


def test_cli(capsys):
    assert lm.main(["ahora", str(V24)]) == 0
    capturado = capsys.readouterr()
    assert "acumulados del día" in capturado.out and "INUMET" in capturado.err
    assert lm.main(["dias", str(CUAT), "2026-10-07"]) == 0
    assert "86.614" in capsys.readouterr().out
    assert lm.main(["cercana", str(CUAT), "-56.2", "-34.9"]) == 0
    assert lm.main(["cercana", str(CUAT), "-57.6", "-30.4"]) == 1


@pytest.mark.red
def test_contra_el_catalogo_y_la_vista_de_24h_reales(tmp_path):
    """Medido el 2026-12-18: la vista de 24 h tenía 1.525 filas y 15 estaciones, el cuatrimestral vigente
    declaraba 54.268.211 bytes y 18 estaciones. **No baja el cuatrimestral** (54 MB, de 10 a 15 minutos con
    este servidor, y falló dos veces): solo lo resuelve por catálogo."""
    v = lm.recursos_vigentes()
    assert v["cuatrimestres"][-1]["desde"] >= "2026-09" and len(v["rar_anuales"]) >= 5
    vigente = lm.cuatrimestre_de(date.today(), v)
    assert int(vigente["bytes"]) > 50_000_000 and vigente["url"].endswith(".csv")
    rutas = {
        "ultimas_24h": lm.red.bajar(v["ultimas_24h"]["url"], tmp_path / "v.csv"),
        "metadatos": lm.red.bajar(v["metadatos"]["url"], tmp_path / "m.txt"),
    }
    r = lm.leer(rutas["ultimas_24h"])
    assert len(r["estaciones"]) >= 14 and r["filas"]
    assert "precipitacion_crudo" in rutas["metadatos"].read_text(encoding="utf-8")
    assert lm.ultimo_por_estacion(r)


def test_verificar_filas_son_estaciones_y_no_lecturas(monkeypatch, tmp_path):
    """La vista de 24 h crece a lo largo del día (desde la medianoche): el informe cuenta una fila
    por estación, no una por lectura. Mismas estaciones, distinta cantidad de lecturas: misma `filas`."""
    import shutil

    from uydatos import lluvia_montevideo as mod
    from uydatos import red

    fixture = Path(__file__).parent / "fixtures" / "lluvia_montevideo_24h_recorte.csv"
    monkeypatch.setattr(mod, "recursos_vigentes", lambda: {"ultimas_24h": {"url": "https://x/24h.csv"}})

    def bajar(url, destino, **_):
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(fixture, destino)
        return destino

    monkeypatch.setattr(red, "bajar", bajar)
    resultado = mod.verificar_fuente(tmp_path / "completo")
    assert resultado["filas"] == 15, "una fila por estación, no por lectura"
    assert len({x["estacion"] for x in mod.leer(fixture)["filas"]}) == 15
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
