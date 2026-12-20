"""Tests del lector de limnígrafos de la Intendencia de Montevideo, sin red salvo `red`.

Las muestras de `fixtures/limnigrafos_*` son filas reales bajadas el 2026-12-18, en el orden del archivo (lo más
nuevo primero): `_2026_` trae las primeras y las últimas filas, el hueco de 48,9 días de Amezaga, el único nivel
vacío y los máximos; `_2022_` los repetidos; `_24h_` la vista de 24 h entera (191 filas, hasta las 09:35).
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

import pytest

from uydatos import catalogo, registro
from uydatos import limnigrafos as lm
from uydatos import niveles_im as n
from uydatos.errores import DatosInvalidos
from uydatos.limnigrafos import LimnigrafosInvalido

FIX = Path(__file__).parent / "fixtures"
A2026 = FIX / "limnigrafos_2026_recorte.csv"
A2022 = FIX / "limnigrafos_2022_recorte.csv"
V24 = FIX / "limnigrafos_24h_recorte.csv"
ENC = "fecha,nombre,longitud,latitud,nivel"
FILA = "2026-12-17 23:59:40,Amezaga,-56.182535,-34.88665,8.545"


def _csv(tmp_path: Path, *lineas: str) -> Path:
    ruta = tmp_path / "datos.csv"
    ruta.write_text("\n".join([ENC, *lineas]) + "\n", encoding="utf-8")
    return ruta


class TestLeer:
    def test_la_muestra_real_se_lee_tipada_y_ordenada(self):
        r = lm.leer(A2026)
        fechas = [x["fecha"] for x in r["filas"]]
        assert fechas == sorted(fechas) and isinstance(fechas[0], datetime)
        assert r["lecturas"] == 172 and r["sin_dato"] == 1 and r["repetidas"] == 0
        assert r["unidad_supuesta"] == "m" and "no declarada" in r["unidad_nota"]

    def test_son_dos_estaciones_con_su_posicion(self):
        e = lm.leer(A2026)["estaciones"]
        assert set(e) == set(lm.ESTACIONES)
        assert e["Amezaga"] == pytest.approx((-56.182535, -34.88665))

    def test_el_unico_vacio_real_es_none(self):
        vacios = [x for x in lm.leer(A2026)["filas"] if x["nivel"] is None]
        assert len(vacios) == 1 and vacios[0]["estacion"] == "Amezaga" and vacios[0]["fecha"].month == 7

    def test_el_hueco_real_de_amezaga_se_ve_en_el_resumen(self):
        """Del 2026-03-03 11:56:19 al 2026-04-21 10:29:34: 48,9 días sin una sola lectura."""
        filas = lm.leer(A2026, estacion="Amezaga", desde="2026-03-01", hasta="2026-04-30")
        assert lm.resumen(filas)["estaciones"]["Amezaga"]["mayor_hueco_s"] / 86400 == pytest.approx(48.9, abs=0.1)

    def test_los_maximos_reales_no_se_rechazan(self):
        e = lm.resumen(lm.leer(A2026))["estaciones"]
        assert e["Amezaga"]["max"] == pytest.approx(14.61) and e["Ejido y La Paz"]["max"] == pytest.approx(13.02)
        assert e["Amezaga"]["min"] == pytest.approx(8.545) and e["Ejido y La Paz"]["min"] == pytest.approx(2.47)

    def test_la_vista_de_24h_tiene_el_mismo_esquema(self):
        r = lm.leer(V24)
        assert len(r["filas"]) == 191 and {x["fecha"].date() for x in r["filas"]} == {date(2026, 12, 18)}

    def test_los_repetidos_reales_de_2022_se_resuelven(self):
        r = lm.leer(A2022)
        assert r["repetidas"] == 4 and r["sin_dato"] == 0
        assert len({(x["fecha"], x["estacion"]) for x in r["filas"]}) == len(r["filas"])

    @pytest.mark.parametrize(
        "cambio,motivo",
        [
            (("Amezaga", "Miguelete"), "estación desconocida"),
            (("8.545", "mucho"), "no numérico en nivel"),
            (("8.545", "<1"), "no numérico en nivel"),
            (("8.545", "500"), "fuera de rango"),
            (("8.545", "-50"), "fuera de rango"),
            (("-56.182535", "-5.6"), "fuera de rango"),
            (("2026-12-17 23:59:40", "17/12/2026"), "fecha ilegible"),
            (("2026-12-17 23:59:40", "2026-02-30 23:59:40"), "fecha imposible"),
        ],
    )
    def test_rechaza_lo_que_cambia_el_dominio(self, tmp_path, cambio, motivo):
        with pytest.raises(LimnigrafosInvalido, match=motivo):
            lm.leer(_csv(tmp_path, FILA.replace(*cambio)))

    def test_dos_valores_para_el_mismo_instante_se_rechazan(self, tmp_path):
        with pytest.raises(LimnigrafosInvalido, match="repetido con otro valor"):
            lm.leer(_csv(tmp_path, FILA, FILA.replace("8.545", "9.1")))

    def test_un_archivo_desordenado_se_rechaza(self, tmp_path):
        a, b, c = (FILA.replace("23:59:40", f"23:{m}:40") for m in ("59", "50", "55"))
        with pytest.raises(LimnigrafosInvalido, match="no viene ordenado"):
            lm.leer(_csv(tmp_path, a, b, c))

    def test_columnas_vacio_y_ausente(self, tmp_path):
        ruta = tmp_path / "x.csv"
        ruta.write_text("fecha,nombre\n", encoding="utf-8")
        with pytest.raises(LimnigrafosInvalido, match="columnas inesperadas"):
            lm.leer(ruta)
        with pytest.raises(LimnigrafosInvalido, match="sin filas"):
            lm.leer(_csv(tmp_path))
        with pytest.raises(LimnigrafosInvalido, match="no está en el disco"):
            lm.leer(tmp_path / "nada.csv")

    def test_hereda_de_datos_invalidos(self):
        assert issubclass(LimnigrafosInvalido, DatosInvalidos) and issubclass(LimnigrafosInvalido, n.NivelesInvalido)


class TestFiltros:
    def test_por_estacion_y_rango(self):
        r = lm.leer(A2026, estacion="Amezaga", desde="2026-04-21", hasta="2026-04-21")
        assert r["filas"] and all(
            x["estacion"] == "Amezaga" and x["fecha"].date() == date(2026, 4, 21) for x in r["filas"]
        )
        assert r["lecturas"] == 172  # las cuentas son del archivo entero

    def test_estacion_desconocida_y_rango_al_reves(self):
        with pytest.raises(LimnigrafosInvalido, match="estación desconocida"):
            lm.leer(A2026, estacion="Pantanoso")
        with pytest.raises(LimnigrafosInvalido, match="al revés"):
            lm.leer(A2026, desde="2026-12-31", hasta="2026-01-01")


class TestCambioReciente:
    def test_cada_estacion_se_compara_consigo_misma(self):
        r = lm.cambio_reciente(lm.leer(V24), horas=4)
        assert set(r) == set(lm.ESTACIONES)
        a = r["Amezaga"]
        assert a["ahora"]["estacion"] == a["antes"]["estacion"] == "Amezaga"
        assert a["cambio"] == pytest.approx(a["ahora"]["nivel"] - a["antes"]["nivel"])

    def test_con_datos_reales_amezaga_bajo_mas_de_un_metro_en_cuatro_horas(self):
        """Caso real de la vista del 18/12: 9,8 a las ~05:30 y 8,545 a las 09:35. No es una comparación trivial."""
        a = lm.cambio_reciente(lm.leer(V24), horas=4)["Amezaga"]
        assert a["antes"]["nivel"] == pytest.approx(9.8) and a["ahora"]["nivel"] == pytest.approx(8.545)
        assert a["cambio"] == pytest.approx(-1.255)
        assert lm.cambio_reciente(lm.leer(V24), horas=4)["Ejido y La Paz"]["cambio"] == 0  # esta no se movió
        assert a["ahora"]["estacion"] == a["antes"]["estacion"] == "Amezaga"

    def test_las_horas_reales_dicen_lo_que_separa_las_lecturas(self):
        a = lm.cambio_reciente(lm.leer(V24), horas=4)["Amezaga"]
        assert a["horas_reales"] == pytest.approx(4.07, abs=0.01)  # no 4,0: la referencia es una lectura real
        assert a["horas_reales"] != 4.0

    def test_la_vista_no_llega_tan_atras_y_no_se_inventa_una_referencia(self):
        r = lm.cambio_reciente(lm.leer(V24), horas=30)
        assert all(v["antes"] is None and v["cambio"] is None and v["horas_reales"] is None for v in r.values())

    def test_un_hueco_en_la_referencia_da_none(self, tmp_path):
        filas = lm.leer(_csv(tmp_path, FILA, FILA.replace("23:59:40", "20:00:00").replace("8.545", "9.0")))
        assert lm.cambio_reciente(filas, horas=3)["Amezaga"]["cambio"] is None  # 20:00 queda a casi 4 h

    def test_no_dice_sube_ni_baja(self):
        v = next(iter(lm.cambio_reciente(lm.leer(V24), horas=3).values()))
        assert set(v) == {"ahora", "antes", "cambio", "horas_reales"}

    def test_horas_no_positivas(self):
        for h in (0, -1):
            with pytest.raises(LimnigrafosInvalido, match="positivo"):
                lm.cambio_reciente(lm.leer(V24), horas=h)

    def test_ignora_las_lecturas_vacias_como_referencia_y_como_ultima(self, tmp_path):
        ruta = _csv(
            tmp_path,
            FILA.replace("8.545", ""),
            FILA.replace("23:59:40", "23:55:00").replace("8.545", "9.5"),
            FILA.replace("23:59:40", "20:55:00").replace("8.545", "9.0"),
        )
        v = lm.cambio_reciente(lm.leer(ruta), horas=3)["Amezaga"]
        assert v["ahora"]["nivel"] == 9.5 and v["antes"]["nivel"] == 9.0 and v["cambio"] == pytest.approx(0.5)


class TestResumen:
    def test_una_estacion_constante_se_lista(self, tmp_path):
        lineas = [FILA.replace("23:59:40", f"23:{m}:00") for m in ("58", "55", "50")]
        r = lm.resumen(lm.leer(_csv(tmp_path, *lineas)))
        assert r["constantes"] == ["Amezaga"]
        assert lm.resumen(lm.leer(A2026))["constantes"] == []

    def test_resumen_de_archivo_da_lo_mismo_que_el_de_las_filas(self):
        a, b = lm.resumen_archivo(A2026), lm.resumen(lm.leer(A2026))
        assert a["estaciones"] == b["estaciones"] and a["filas"] == 172

    def test_ultimo_por_estacion_con_su_fecha(self):
        u = lm.ultimo_por_estacion(lm.leer(A2026))
        assert set(u) == set(lm.ESTACIONES) and all(x["nivel"] is not None for x in u.values())


class TestRecursos:
    def _r(self, nombre, archivo, url=None):
        return {"id": archivo, "name": nombre, "url": url or f"https://x.uy/{archivo}"}

    def _todos(self):
        return [
            self._r("Limnígrafos últimas 24 hrs", "v", "https://x.uy/vistas/limnigrafos?format=csv"),
            self._r("Limnígrafos (medición de nivel de agua) - 2026", "a26.csv"),
            self._r("Limnígrafos (medición de nivel de agua) - 2025", "a25.csv"),
            self._r("Limnígrafos (medición de nivel de agua) - 2022", "a22.csv"),
        ]

    def _paquete(self, monkeypatch, recursos):
        monkeypatch.setattr(catalogo, "accion", lambda *a, **k: {"resources": recursos})

    def test_la_vista_dice_hrs_y_se_reconoce(self, monkeypatch):
        self._paquete(monkeypatch, self._todos())
        v = lm.recursos_vigentes()
        assert v["ultimas_24h"]["url"].endswith("format=csv")
        assert [(p["desde"], p["hasta"]) for p in v["periodos"]] == [
            ("2022-01", "2022-12"),
            ("2025-01", "2025-12"),
            ("2026-01", "2026-12"),
        ]

    def test_los_anios_que_tocan_un_rango(self, monkeypatch):
        self._paquete(monkeypatch, self._todos())
        v = lm.recursos_vigentes()
        assert [p["archivo"] for p in lm.anios_que_tocan("2025-11-01", "2026-02-01", v)] == ["a25.csv", "a26.csv"]

    def test_un_rango_en_un_hueco_de_la_fuente_se_rechaza(self, monkeypatch):
        """Entre 2022 y 2025 el catálogo de prueba no trae 2023 ni 2024: no se devuelve una lista vacía."""
        self._paquete(monkeypatch, self._todos())
        v = lm.recursos_vigentes()
        with pytest.raises(LimnigrafosInvalido, match="fuera de lo que publica"):
            lm.anios_que_tocan("2023-03-01", "2023-04-01", v)
        with pytest.raises(LimnigrafosInvalido, match="fuera de lo que publica"):
            lm.anios_que_tocan("2026-11-01", "2027-02-01", v)

    def test_falta_algo_o_se_repite(self, monkeypatch):
        self._paquete(monkeypatch, self._todos()[1:])
        with pytest.raises(LimnigrafosInvalido, match="vista de 24 h"):
            lm.recursos_vigentes()
        self._paquete(monkeypatch, self._todos() + [self._r("Limnígrafos (medición) - 2026", "dup.csv")])
        with pytest.raises(LimnigrafosInvalido, match="figura dos veces"):
            lm.recursos_vigentes()

    def test_descargar_baja_el_anio_vigente_por_catalogo(self, monkeypatch, tmp_path):
        self._paquete(monkeypatch, self._todos())
        pedidas = []
        monkeypatch.setattr(n.red, "bajar", lambda url, destino, **k: pedidas.append(url) or destino)
        rutas = lm.descargar(tmp_path)
        assert {p.name for p in rutas.values()} == {
            "ultimas_24h.csv",
            "periodo.csv",
        } and "https://x.uy/a26.csv" in pedidas

    def test_descargar_historico(self, monkeypatch, tmp_path):
        self._paquete(monkeypatch, self._todos())
        monkeypatch.setattr(n.red, "bajar", lambda url, destino, **k: destino)
        assert [r.name for r in lm.descargar_historico("2025-06-01", "2026-06-01", tmp_path)] == [
            "anio_2025.csv",
            "anio_2026.csv",
        ]

    def test_sello_sin_red(self):
        s = lm.sello("ultimas_24h", V24, 191, url="https://x.uy/v")
        assert s["filas"] == 191 and len(s["sha256"]) == 64


def test_se_declara_en_el_registro():
    assert "limnigrafos" in registro.descubrir()


def test_cli(capsys):
    assert lm.main(["ultimo", str(V24)]) == 0
    capturado = capsys.readouterr()
    assert "Amezaga" in capturado.out and "no declarada" in capturado.err
    assert lm.main(["cambio", str(V24), "3"]) == 0
    assert "Ejido y La Paz" in capsys.readouterr().out
    assert lm.main(["resumen", str(A2026)]) == 0
    assert "Amezaga" in capsys.readouterr().out
    assert lm.main(["cambio", str(V24), "0"]) == 1


@pytest.mark.red
def test_contra_el_catalogo_y_la_vista_de_24h_reales(tmp_path):
    """Medido el 2026-12-18: 5 años (2022 a 2026), dos estaciones y una vista de 24 h de 191 filas. **No baja
    el año en curso** (10 MB): solo lo resuelve por catálogo."""
    v = lm.recursos_vigentes()
    assert len(v["periodos"]) >= 5 and v["periodos"][0]["desde"] == "2022-01"
    vigente = lm.anios_que_tocan(date.today(), date.today(), v)[0]
    assert int(vigente["bytes"]) > 5_000_000 and vigente["url"].endswith(".csv")
    r = lm.leer(n.red.bajar(v["ultimas_24h"]["url"], tmp_path / "v.csv"))
    assert set(r["estaciones"]) == set(lm.ESTACIONES) and lm.ultimo_por_estacion(r)
    assert lm.cambio_reciente(r, horas=1)


def test_verificar_filas_son_estaciones_y_no_lecturas(monkeypatch, tmp_path):
    """La vista de 24 h crece a lo largo del día (desde la medianoche): el informe cuenta una fila
    por estación, no una por lectura. Mismas estaciones, distinta cantidad de lecturas: misma `filas`."""
    import shutil

    from uydatos import limnigrafos as mod
    from uydatos import red

    fixture = Path(__file__).parent / "fixtures" / "limnigrafos_24h_recorte.csv"
    monkeypatch.setattr(mod, "recursos_vigentes", lambda: {"ultimas_24h": {"url": "https://x/24h.csv"}})

    def bajar(url, destino, **_):
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(fixture, destino)
        return destino

    monkeypatch.setattr(red, "bajar", bajar)
    resultado = mod.verificar_fuente(tmp_path / "completo")
    assert resultado["filas"] == 2, "una fila por estación, no por lectura"
    assert len({x["estacion"] for x in mod.leer(fixture)["filas"]}) == 2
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
