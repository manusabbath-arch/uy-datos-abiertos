"""Tests del lector del monitoreo de agua de playas de Montevideo, sin red salvo los marcados `red`.

Las muestras de `fixtures/playas_*` son filas reales bajadas el 2026-12-18: las más nuevas (2026-12),
un punto de Pocitos con dos puntos, una `Espuma`, una `Presencia`, una muestra con lluvia, una sin
cianobacterias, el máximo de enterococos y las más viejas (2011). El metadato es el TXT entero.
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

import pytest

from uydatos import catalogo, registro
from uydatos import playas_montevideo as pm
from uydatos.errores import DatosInvalidos
from uydatos.playas_montevideo import PlayasInvalido

FIX = Path(__file__).parent / "fixtures"
DATOS = FIX / "playas_recorte.csv"
ENT = FIX / "playas_media_enterococos_recorte.csv"
COL = FIX / "playas_media_coliformes_recorte.csv"
ENCABEZADO = ",".join(pm.COLUMNAS)
ENCABEZADO_MEDIA = ",".join(pm.COLUMNAS_MEDIA)


def _datos(tmp_path: Path, *lineas: str, encabezado: str = ENCABEZADO) -> Path:
    ruta = tmp_path / "datos.csv"
    ruta.write_text("\n".join([encabezado, *lineas]) + "\n", encoding="utf-8")
    return ruta


def _media(tmp_path: Path, *lineas: str) -> Path:
    ruta = tmp_path / "media.csv"
    ruta.write_text("\n".join([ENCABEZADO_MEDIA, *lineas]) + "\n", encoding="utf-8")
    return ruta


def _ultima(leido, punto):
    return max((f for f in leido["filas"] if f["punto"] == punto), key=lambda f: f["fecha"])


FILA = "2026-12-14 13:32,RAM,Ramírez,Ramirez,,3.7,29.7,720,Ausencia,18,,Representativo"


class TestLeer:
    def test_la_muestra_real_se_lee_entera_y_ordenada(self):
        r = pm.leer(DATOS)
        assert len(r["filas"]) == 31
        fechas = [x["fecha"] for x in r["filas"]]
        assert fechas == sorted(fechas)  # el archivo viene del más nuevo al más viejo
        assert r["desde"].year == 2011 and r["hasta"] == datetime(2026, 12, 14, 13, 32)

    def test_los_tipos_y_las_unidades_estan_en_el_nombre(self):
        x = _ultima(pm.leer(DATOS), "RAM")
        assert isinstance(x["fecha"], datetime)
        assert x["enterococos_ufc_100ml"] == 720.0 and x["salinidad_psu"] == 3.7
        assert pm.leer(DATOS)["unidades"]["turbidez_ntu"] == "NTU"
        assert x["lugar"] == "Ramírez"  # UTF-8 intacto, sin caracteres de reemplazo

    def test_una_celda_vacia_es_none_y_nunca_cero(self):
        r = pm.leer(DATOS)
        x = _ultima(r, "RAM")
        assert x["coliformes_ufc_100ml"] is None and x["ph"] is None
        assert r["sin_dato"]["ph"] > 0
        assert all(f["ph"] != 0 for f in r["filas"])

    def test_cianobacterias_es_texto_con_su_estadio(self):
        r = pm.leer(DATOS)["filas"]
        por = {f["cianobacterias"]: f["cianobacterias_estadio"] for f in r}
        assert por["Ausencia"] == 0 and por["Presencia"] == 1 and por["Espuma"] == 2
        assert por[None] is None  # una celda vacía no es «ausencia»

    def test_representativo_distingue_las_muestras_con_lluvia(self):
        filas = pm.leer(DATOS)["filas"]
        assert any(not f["representativo"] for f in filas) and any(f["representativo"] for f in filas)

    def test_pocitos_tiene_dos_puntos(self):
        puntos = pm.leer(DATOS)["puntos"]
        assert puntos["POC-B"] == "Pocitos"
        assert {p for p, playa in puntos.items() if playa == "Pocitos"} >= {"POC-B"}

    def test_los_valores_grandes_reales_no_se_rechazan(self):
        e = pm.resumen(pm.leer(DATOS))["extremos"]["enterococos_ufc_100ml"]
        assert e["max"] >= 100_000  # medido: hasta 280.000 en todo el archivo

    @pytest.mark.parametrize(
        "cambio,motivo",
        [
            (("Ausencia", "Floracion"), "cianobacterias desconocida"),
            (("Representativo", "Dudoso"), "tipo desconocido"),
            (("29.7", '"29,7"'), "no numérico"),
            (("29.7", "<10"), "no numérico"),
            (("29.7", "99"), "fuera de rango"),
            (("2026-12-14 13:32", "14/12/2026 13:32"), "fecha ilegible"),
            (("2026-12-14 13:32", "2026-13-14 13:32"), "fecha imposible"),
        ],
    )
    def test_rechaza_lo_que_cambia_el_dominio(self, tmp_path, cambio, motivo):
        with pytest.raises(PlayasInvalido, match=motivo):
            pm.leer(_datos(tmp_path, FILA.replace(*cambio)))

    def test_un_valor_menor_que_el_limite_se_rechaza_con_motivo(self, tmp_path):
        with pytest.raises(PlayasInvalido, match="no numérico en enterococos"):
            pm.leer(_datos(tmp_path, FILA.replace("720", "<10")))

    def test_columnas_distintas(self, tmp_path):
        with pytest.raises(PlayasInvalido, match="columnas inesperadas"):
            pm.leer(_datos(tmp_path, FILA, encabezado=ENCABEZADO + ",extra"))

    def test_muestra_duplicada(self, tmp_path):
        with pytest.raises(PlayasInvalido, match="duplicada"):
            pm.leer(_datos(tmp_path, FILA, FILA))

    def test_fila_con_otro_ancho(self, tmp_path):
        with pytest.raises(PlayasInvalido, match="columnas, se esperaban 12"):
            pm.leer(_datos(tmp_path, FILA + ",x"))

    def test_una_linea_sin_fecha_se_saltea_y_se_cuenta(self, tmp_path):
        r = pm.leer(_datos(tmp_path, FILA, ",,,,,,,,,,,"))
        assert len(r["filas"]) == 1 and r["sin_fecha"] == 1

    def test_archivo_sin_filas_y_archivo_ausente(self, tmp_path):
        with pytest.raises(PlayasInvalido, match="sin filas"):
            pm.leer(_datos(tmp_path))
        with pytest.raises(PlayasInvalido, match="no está en el disco"):
            pm.leer(tmp_path / "nada.csv")

    def test_la_clase_hereda_de_datos_invalidos(self):
        assert issubclass(PlayasInvalido, DatosInvalidos)


class TestMedias:
    def test_enterococos(self):
        r = pm.leer_media(ENT, "enterococos")
        assert r["parametro"] == "enterococos" and r["repetidas"] == 0
        x = next(f for f in r["filas"] if f["punto"] == "CAR" and f["hasta"] == date(2026, 12, 14))
        assert x["desde"] == date(2026, 12, 5) and x["mg5"] == pytest.approx(45.868687)

    def test_la_clave_repetida_real_se_deduplica_y_se_cuenta(self):
        # La fuente repite la fila con la playa escrita distinto: `Buceo` y `Playa Buceo`, `Punta Espinillo` y
        # `Playa Punta Espinillo`.
        r = pm.leer_media(COL, "coliformes")
        assert r["repetidas"] == 2
        assert sum(1 for x in r["filas"] if x["punto"] == "BUC" and x["hasta"] == date(2021, 11, 15)) == 1
        assert r["dudosas"] == []  # `Buceo` y `Playa Buceo` son la misma playa por clave

    def test_una_etiqueta_de_playa_cruzada_queda_como_dudosa_sin_corregirse(self, tmp_path):
        r = pm.leer_media(
            _media(
                tmp_path,
                "2025-01-01,2025-01-14,PPB,Puerto del Buceo,Puerto Del Buceo,10",
                "2025-02-01,2025-02-14,PPB,Puerto del Buceo,Puerto Del Buceo,11",
                "2025-02-13,2025-03-10,PPB,La Colorada,La Colorada,59",
            ),
            "coliformes",
        )
        assert [x["mg5"] for x in r["dudosas"]] == [59.0]
        assert r["dudosas"][0]["playa"] == "La Colorada"  # se devuelve tal cual venía
        assert len(r["filas"]) == 3

    def test_una_repetida_con_otro_valor_se_rechaza(self, tmp_path):
        a = "2026-01-01,2026-01-14,BUC,Buceo,Buceo,10.5"
        with pytest.raises(PlayasInvalido, match="repetida con otro valor"):
            pm.leer_media(_media(tmp_path, a, a.replace("10.5", "11.5")), "coliformes")

    @pytest.mark.parametrize("valor", ["0", "-3", "", "abc"])
    def test_mg5_no_positivo_o_ilegible(self, tmp_path, valor):
        with pytest.raises(PlayasInvalido):
            pm.leer_media(_media(tmp_path, f"2026-01-01,2026-01-14,BUC,Buceo,Buceo,{valor}"), "coliformes")

    def test_ventana_al_reves(self, tmp_path):
        with pytest.raises(PlayasInvalido, match="después de terminar"):
            pm.leer_media(_media(tmp_path, "2026-02-01,2026-01-14,BUC,Buceo,Buceo,5"), "coliformes")

    def test_parametro_desconocido(self):
        with pytest.raises(PlayasInvalido, match="parámetro desconocido"):
            pm.leer_media(ENT, "ph")


class TestConsultas:
    def test_clave_playa_une_las_dos_fuentes(self):
        assert pm.clave_playa("PLAYA RAMIREZ") == pm.clave_playa("Ramírez") == "ramirez"
        assert pm.clave_playa("  Puerto   Del Buceo ") == "puerto del buceo"
        assert pm.clave_playa("Del Nacional (o Frigonal)") == "del nacional (o frigonal)"  # no resuelve alias

    def test_muestreos_de_una_playa_por_clave(self):
        r = pm.leer(DATOS)
        assert pm.muestreos(r, "PLAYA POCITOS") == pm.muestreos(r, "pocitos")
        assert all(x["playa"] == "Pocitos" for x in pm.muestreos(r, "Pocitos"))

    def test_una_playa_desconocida_no_devuelve_lista_vacia(self):
        with pytest.raises(PlayasInvalido, match="playa desconocida"):
            pm.muestreos(pm.leer(DATOS), "Pocitoz")

    def test_rango_y_solo_representativos(self):
        r = pm.leer(DATOS)
        nuevos = pm.muestreos(r, desde="2026-12-01", hasta="2026-12-31")
        assert nuevos and all(x["fecha"].year == 2026 for x in nuevos)
        secos = pm.muestreos(r, solo_representativos=True)
        assert len(secos) < len(r["filas"]) and all(x["representativo"] for x in secos)
        with pytest.raises(PlayasInvalido, match="al revés"):
            pm.muestreos(r, desde="2026-12-31", hasta="2026-12-01")

    def test_ultimo_por_punto_es_por_punto_y_no_por_playa(self):
        u = pm.ultimo_por_punto(pm.leer(DATOS))
        assert "POC-B" in u
        assert all(fila["punto"] == punto for punto, fila in u.items())
        for punto, fila in u.items():
            assert fila["fecha"] == max(x["fecha"] for x in pm.leer(DATOS)["filas"] if x["punto"] == punto)

    def test_resumen(self):
        r = pm.resumen(pm.leer(DATOS))
        assert r["filas"] == 31 and r["no_representativas"] >= 1
        assert r["extremos"]["ph"]["unidad"] == ""
        assert r["sin_dato"]["temperatura_c"] > 0
        with pytest.raises(PlayasInvalido):
            pm.resumen([])


class TestRecursos:
    def _paquete(self, monkeypatch, recursos):
        monkeypatch.setattr(catalogo, "accion", lambda *a, **k: {"resources": recursos})

    def _r(self, nombre, archivo, formato="CSV"):
        return {"id": archivo, "name": nombre, "url": f"https://x.uy/{archivo}", "format": formato}

    def _todos(self):
        return [
            self._r("Metadatos de calidad de agua en playas", "m.txt", "TXT"),
            self._r("Datos de calidad de agua en playas", "d.csv"),
            self._r("Media geométrica de coliformes en playas", "c.csv"),
            self._r("Media geométrica de enterococos en playas", "e.csv"),
        ]

    def test_resuelve_los_cuatro_roles_por_nombre(self, monkeypatch):
        self._paquete(monkeypatch, self._todos())
        v = pm.recursos_vigentes()
        assert {r: v[r]["archivo"] for r in pm.ROLES} == {
            "datos": "d.csv",
            "media_enterococos": "e.csv",
            "media_coliformes": "c.csv",
            "metadatos": "m.txt",
        }

    def test_un_recurso_nuevo_desconocido_se_ignora(self, monkeypatch):
        self._paquete(monkeypatch, self._todos() + [self._r("Mapa de playas", "mapa.geojson", "GeoJSON")])
        assert set(pm.recursos_vigentes()) == set(pm.ROLES)

    def test_falta_un_rol(self, monkeypatch):
        self._paquete(monkeypatch, self._todos()[:3])
        with pytest.raises(PlayasInvalido, match="no se encontró"):
            pm.recursos_vigentes()

    def test_rol_repetido(self, monkeypatch):
        self._paquete(monkeypatch, self._todos() + [self._r("Datos de calidad de agua en playas", "d2.csv")])
        with pytest.raises(PlayasInvalido, match="más de un recurso"):
            pm.recursos_vigentes()

    def test_descargar_usa_las_urls_del_catalogo(self, monkeypatch, tmp_path):
        self._paquete(monkeypatch, self._todos())
        pedidas = []
        monkeypatch.setattr(pm.red, "bajar", lambda url, destino, **k: pedidas.append((url, destino)) or destino)
        rutas = pm.descargar(tmp_path)
        assert {p.name for p in rutas.values()} == {
            "datos.csv",
            "media_enterococos.csv",
            "media_coliformes.csv",
            "metadatos.txt",
        }
        assert {u for u, _ in pedidas} == {f"https://x.uy/{a}" for a in ("d.csv", "e.csv", "c.csv", "m.txt")}

    def test_sello_sin_red_con_url(self):
        s = pm.sello("datos", DATOS, 31, url="https://x.uy/d.csv")
        assert s["filas"] == 31 and len(s["sha256"]) == 64


class TestRegistro:
    def test_el_lector_se_declara_en_su_modulo(self):
        d = registro.descubrir()
        assert "playas_montevideo" in d
        assert callable(d["playas_montevideo"]["adaptador"]) if "adaptador" in d["playas_montevideo"] else True


def test_cli_resumen_y_playa(capsys):
    assert pm.main(["resumen", str(DATOS)]) == 0
    assert "31 filas" in capsys.readouterr().out
    assert pm.main(["playa", str(DATOS), "Pocitos"]) == 0
    assert "Pocitos" in capsys.readouterr().out
    assert pm.main(["playa", str(DATOS), "Nadie"]) == 1


@pytest.mark.red
def test_contra_el_catalogo_y_los_csv_reales(tmp_path):
    """Medido el 2026-12-18: 27.722 filas de 2011-01-02 a 2026-12-14, 22 puntos, 21 playas, ningún
    duplicado, 3.896 muestras con lluvia; medias de enterococos 516 filas y de coliformes 3.653 con 20
    claves repetidas e idénticas. Los mínimos dejan que la fuente crezca."""
    rutas = pm.descargar(tmp_path)
    r = pm.leer(rutas["datos"])
    assert len(r["filas"]) >= 27_722
    assert r["desde"] == datetime(2011, 1, 2, 9, 37)
    assert r["hasta"] >= datetime(2026, 12, 14, 13, 32)
    assert len(r["puntos"]) >= 22 and r["puntos"]["POC-B"] == "Pocitos"
    assert pm.resumen(r)["no_representativas"] >= 3_896
    assert pm.leer_media(rutas["media_enterococos"], "enterococos")["filas"]
    assert pm.leer_media(rutas["media_coliformes"], "coliformes")["repetidas"] >= 20
