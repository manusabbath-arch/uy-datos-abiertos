"""Tests del lector de los sensores de aliviaderos de Punta Carretas (Intendencia de Montevideo), sin red salvo `red`.

Las muestras de `fixtures/aliviaderos_*` son filas reales bajadas el 2026-12-18, en el orden del archivo (lo más
nuevo primero): `_2022_` y `_2023_` traen los instantes con dos valores distintos y los repetidos idénticos;
`_2026_` las primeras y últimas filas, los repetidos vacíos de `Marea`, un vacío con valor y los dos conflictos de
2026; `_24h_` una de cada cuatro filas de la vista de 24 h (hasta las 09:50), en la que `Marea` es toda `null`.
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

import pytest

from uydatos import aliviaderos as al
from uydatos import catalogo, registro
from uydatos import niveles_im as n
from uydatos.aliviaderos import AliviaderosInvalido
from uydatos.errores import DatosInvalidos

FIX = Path(__file__).parent / "fixtures"
A2022 = FIX / "aliviaderos_2022_recorte.csv"
A2023 = FIX / "aliviaderos_2023_recorte.csv"
A2026 = FIX / "aliviaderos_2026_recorte.csv"
V24 = FIX / "aliviaderos_24h_recorte.csv"
MAREA = "Nivel Marea Pta Carretas"
ESTE = "Nivel Pta Carretas Este"
OESTE = "Nivel Pta Carretas Oeste"
ENC = "fecha,nombre,longitud,latitud,nivel"
FILA = f"2026-12-17 23:58:00,{ESTE},-56.160859,-34.930111,2.1"


def _csv(tmp_path: Path, *lineas: str) -> Path:
    ruta = tmp_path / "datos.csv"
    ruta.write_text("\n".join([ENC, *lineas]) + "\n", encoding="utf-8")
    return ruta


def _crudas(ruta: Path) -> dict:
    """Los valores crudos de cada (fecha, sensor) tal como vienen en el archivo, para ver los repetidos."""
    por: dict = {}
    for linea in ruta.read_text(encoding="utf-8").splitlines()[1:]:
        fecha, nombre, _, _, nivel = linea.split(",")
        por.setdefault((fecha, nombre), []).append(nivel)
    return por


class TestNoSonDescargas:
    def test_el_aviso_dice_que_son_sensores_y_no_descargas(self):
        r = al.leer(A2026)
        assert "no un registro de descargas" in r["aviso"] and r["unidad_supuesta"] == "m"
        assert "no declarada" in r["unidad_nota"]

    def test_ninguna_funcion_afirma_que_hubo_una_descarga(self):
        publicas = {x for x in dir(al) if not x.startswith("_")}
        permitidas = {"descargar", "descargar_historico"}  # bajar archivos, no eventos
        assert not {x for x in publicas if ("descarga" in x or "alerta" in x or "evento" in x)} - permitidas

    def test_son_tres_sensores(self):
        assert al.SENSORES == {MAREA, ESTE, OESTE}


class TestLeer:
    def test_la_muestra_real_se_lee_tipada_y_ordenada(self):
        r = al.leer(A2026)
        fechas = [x["fecha"] for x in r["filas"]]
        assert fechas == sorted(fechas) and isinstance(fechas[0], datetime)
        assert set(r["estaciones"]) == al.SENSORES
        assert r["estaciones"][ESTE] == pytest.approx((-56.160859, -34.930111))

    def test_los_repetidos_reales_de_2026(self):
        r = al.leer(A2026)
        assert r["repetidas"] == 8 and r["conflictos"] == 2
        assert len({(x["fecha"], x["estacion"]) for x in r["filas"]}) == len(r["filas"])

    def test_los_repetidos_identicos_de_marea_no_dejan_dos_filas(self):
        """En 2026 56.715 de 57.593 repetidos son lecturas vacías de Marea escritas dos veces."""
        iguales = [k for k, v in _crudas(A2026).items() if len(v) > 1 and len(set(v)) == 1 and k[1] == MAREA]
        assert len(iguales) == 3  # los tres que tomé de la fuente
        filas = al.leer(A2026)["filas"]
        for f, nom in iguales:
            assert sum(1 for x in filas if x["estacion"] == nom and x["fecha"].isoformat(" ") == f) == 1

    def test_un_vacio_y_un_valor_del_mismo_instante_dejan_el_valor(self):
        vacio = ("", "null")
        mixtos = {
            k: v
            for k, v in _crudas(A2026).items()
            if len(v) > 1 and any(a in vacio for a in v) and any(a not in vacio for a in v)
        }
        assert len(mixtos) == 3
        por = {(x["fecha"].isoformat(" "), x["estacion"]): x["nivel"] for x in al.leer(A2026)["filas"]}
        for k, v in mixtos.items():
            assert por[k] == float(next(a for a in v if a not in vacio))

    def test_el_texto_null_es_un_vacio(self):
        r = al.leer(V24)
        assert any(x["nivel"] is None for x in r["filas"]) and r["sin_dato"] > 0

    def test_la_vista_de_24h_tiene_el_mismo_esquema(self):
        r = al.leer(V24)
        assert len(r["filas"]) == 282 and {x["fecha"].date() for x in r["filas"]} == {date(2026, 12, 18)}

    @pytest.mark.parametrize(
        "viejo,nuevo,motivo",
        [
            (ESTE, "Nivel Otro", "estación desconocida"),
            (",2.1", ",mucho", "no numérico en nivel"),
            (",2.1", ",500", "fuera de rango"),
            ("-56.160859", "-5.6", "fuera de rango"),
            ("2026-12-17 23:58:00", "17/12/2026", "fecha ilegible"),
        ],
    )
    def test_rechaza_lo_que_cambia_el_dominio(self, tmp_path, viejo, nuevo, motivo):
        with pytest.raises(AliviaderosInvalido, match=motivo):
            al.leer(_csv(tmp_path, FILA.replace(viejo, nuevo)))

    def test_hereda_de_datos_invalidos(self):
        assert issubclass(AliviaderosInvalido, DatosInvalidos) and issubclass(AliviaderosInvalido, n.NivelesInvalido)


class TestConflictos:
    """Instantes con dos valores distintos: 4 en 2022, 3 en 2023 y 2 en 2026. No se elige uno."""

    @pytest.mark.parametrize("ruta,cuantos", [(A2022, 4), (A2023, 3), (A2026, 2)])
    def test_cada_conflicto_real_se_cuenta(self, ruta, cuantos):
        assert al.leer(ruta)["conflictos"] == cuantos

    def test_el_primer_conflicto_real_de_2022_queda_vacio(self):
        """2022-11-30 21:00:00, Marea: 0,038 y 0,489. Ninguno de los dos se elige."""
        r = al.leer(A2022)
        x = next(f for f in r["filas"] if f["estacion"] == MAREA and f["fecha"] == datetime(2022, 11, 30, 21, 0, 0))
        assert x["nivel"] is None
        ej = r["ejemplos_de_conflicto"]
        assert any(e[:2] == (datetime(2022, 11, 30, 21, 0, 0), MAREA) and {e[2], e[3]} == {0.038, 0.489} for e in ej)

    def test_los_conflictos_de_2023_son_de_este_y_oeste(self):
        sensores = {e[1] for e in al.leer(A2023)["ejemplos_de_conflicto"]}
        assert sensores <= {ESTE, OESTE} and len(al.leer(A2023)["ejemplos_de_conflicto"]) == 3

    def test_un_conflicto_de_2026_es_una_diferencia_de_un_milesimo(self):
        ej = al.leer(A2026)["ejemplos_de_conflicto"]
        assert len(ej) == 2 and all(abs(a - b) <= 0.0011 for _, _, a, b in ej)

    def test_el_conflicto_anula_el_instante_y_no_lo_promedia(self, tmp_path):
        r = al.leer(_csv(tmp_path, FILA.replace("2.1", "1.8"), FILA.replace("2.1", "1.801")))
        assert [x["nivel"] for x in r["filas"]] == [None] and r["conflictos"] == 1

    def test_los_idénticos_no_son_conflicto(self, tmp_path):
        r = al.leer(_csv(tmp_path, FILA, FILA))
        assert [x["nivel"] for x in r["filas"]] == [2.1] and r["conflictos"] == 0 and r["repetidas"] == 1

    def test_el_resumen_de_archivo_cuenta_los_conflictos(self):
        s = al.resumen_archivo(A2023)
        assert s["conflictos"] == 3 and len(s["ejemplos_de_conflicto"]) == 3


class TestMareaSinDato:
    def test_en_la_vista_marea_es_toda_vacia(self):
        s = al.resumen_archivo(V24)
        assert s["sin_valores"] == [MAREA]
        assert s["estaciones"][MAREA]["con_valor"] == 0 and s["estaciones"][MAREA]["min"] is None
        assert s["estaciones"][ESTE]["con_valor"] > 0

    def test_marea_no_es_constante_ni_solo_ceros(self):
        s = al.resumen_archivo(V24)
        assert MAREA not in s["constantes"] and MAREA not in s["solo_ceros"]

    def test_ultimo_por_sensor_no_trae_al_que_no_tiene_ninguna_lectura(self):
        assert set(al.ultimo_por_sensor(al.leer(V24))) == {ESTE, OESTE}

    def test_cambio_reciente_no_trae_a_marea_y_compara_cada_uno_consigo_mismo(self):
        r = al.cambio_reciente(al.leer(V24), horas=3)
        assert set(r) == {ESTE, OESTE}
        for nombre, v in r.items():
            assert v["ahora"]["estacion"] == nombre and (v["antes"] is None or v["antes"]["estacion"] == nombre)

    def test_marea_con_valores_en_diciembre_de_2026_se_conserva(self):
        """Queda un 0,2 % de lecturas con valor de Marea en el segundo semestre: no se descartan."""
        con_valor = [x for x in al.leer(A2026)["filas"] if x["estacion"] == MAREA and x["nivel"] is not None]
        assert con_valor


class TestUrlRota:
    def _r(self, nombre, url):
        return {"id": nombre, "name": nombre, "url": url}

    def _todos(self, vista):
        return [
            self._r("Aliviaderos (últimas 24 hs.)", vista),
            self._r("Aliviaderos - 2026", "https://x.uy/a26.csv"),
            self._r("Aliviaderos - 2025", "https://x.uy/a25.csv"),
        ]

    def _paquete(self, monkeypatch, recursos):
        monkeypatch.setattr(catalogo, "accion", lambda *a, **k: {"resources": recursos})

    def test_la_url_con_el_tipeo_roto_del_catalogo_se_corrige(self, monkeypatch):
        rota = "https://ckan-data.montevideo.gub.uy/vistas/aliviaderos?format?csv"
        self._paquete(monkeypatch, self._todos(rota))
        v = al.recursos_vigentes()["ultimas_24h"]
        assert v["url"].endswith("/vistas/aliviaderos?format=csv") and v["url_declarada"] == rota

    def test_si_el_catalogo_la_arregla_no_se_marca_nada(self, monkeypatch):
        self._paquete(monkeypatch, self._todos("https://x.uy/vistas/aliviaderos?format=csv"))
        v = al.recursos_vigentes()["ultimas_24h"]
        assert v["url"].endswith("?format=csv") and "url_declarada" not in v

    def test_descargar_pide_la_url_corregida_y_no_la_rota(self, monkeypatch, tmp_path):
        self._paquete(monkeypatch, self._todos("https://x.uy/vistas/aliviaderos?format?csv"))
        pedidas = []
        monkeypatch.setattr(n.red, "bajar", lambda url, destino, **k: pedidas.append(url) or destino)
        al.descargar(tmp_path)
        assert "https://x.uy/vistas/aliviaderos?format=csv" in pedidas and not any("?format?csv" in u for u in pedidas)

    def test_los_anios_se_ordenan_y_se_resuelven_por_nombre(self, monkeypatch):
        self._paquete(monkeypatch, self._todos("https://x.uy/v?format=csv"))
        v = al.recursos_vigentes()
        assert [(p["desde"], p["hasta"]) for p in v["periodos"]] == [("2025-01", "2025-12"), ("2026-01", "2026-12")]
        assert [p["archivo"] for p in al.anios_que_tocan("2025-06-01", "2026-02-01", v)] == ["a25.csv", "a26.csv"]
        with pytest.raises(AliviaderosInvalido, match="fuera de lo que publica"):
            al.anios_que_tocan("2022-01-01", "2022-02-01", v)

    def test_descargar_historico(self, monkeypatch, tmp_path):
        self._paquete(monkeypatch, self._todos("https://x.uy/v?format=csv"))
        monkeypatch.setattr(n.red, "bajar", lambda url, destino, **k: destino)
        assert [r.name for r in al.descargar_historico("2025-06-01", "2026-06-01", tmp_path)] == [
            "anio_2025.csv",
            "anio_2026.csv",
        ]


def test_sello_sin_red():
    s = al.sello("ultimas_24h", V24, 282, url="https://x.uy/v")
    assert s["filas"] == 282 and len(s["sha256"]) == 64
    with pytest.raises(AliviaderosInvalido):
        al.sello("mensual", V24, url="u")


def test_se_declara_en_el_registro():
    d = registro.descubrir()
    assert "aliviaderos" in d and "niveles_im" not in d


def test_cli(capsys):
    assert al.main(["ultimo", str(V24)]) == 0
    capturado = capsys.readouterr()
    assert ESTE in capturado.out and MAREA not in capturado.out and "no un registro de descargas" in capturado.err
    assert al.main(["resumen", str(V24)]) == 0
    assert "sin ninguna lectura con valor: Nivel Marea" in capsys.readouterr().out
    assert al.main(["resumen", str(A2022)]) == 0
    assert "en conflicto 4" in capsys.readouterr().out
    assert al.main(["cambio", str(V24), "3"]) == 0
    assert al.main(["cambio", str(V24), "0"]) == 1


@pytest.mark.red
def test_contra_el_catalogo_y_la_vista_de_24h_reales(tmp_path):
    """Medido el 2026-12-18: tres sensores, cinco años y una vista de 24 h de ~1.100 filas. **No baja el año en
    curso** (63 MB). Baja la vista por la URL corregida y comprueba que es un CSV y no el JSON de la URL rota."""
    v = al.recursos_vigentes()
    assert len(v["periodos"]) >= 5 and v["ultimas_24h"]["url"].endswith("?format=csv")
    assert int(al.anios_que_tocan(date.today(), date.today(), v)[0]["bytes"]) > 50_000_000
    ruta = n.red.bajar(v["ultimas_24h"]["url"], tmp_path / "v.csv")
    assert ruta.read_text(encoding="utf-8").startswith("fecha,nombre,longitud,latitud,nivel")  # CSV, no JSON
    r = al.leer(ruta)
    assert set(r["estaciones"]) == al.SENSORES and al.ultimo_por_sensor(r)


def test_verificar_filas_son_estaciones_y_no_lecturas(monkeypatch, tmp_path):
    """La vista de 24 h crece a lo largo del día (desde la medianoche): el informe cuenta una fila
    por estación, no una por lectura. Mismas estaciones, distinta cantidad de lecturas: misma `filas`."""
    import shutil

    from uydatos import aliviaderos as mod
    from uydatos import red

    fixture = Path(__file__).parent / "fixtures" / "aliviaderos_24h_recorte.csv"
    monkeypatch.setattr(mod, "recursos_vigentes", lambda: {"ultimas_24h": {"url": "https://x/24h.csv"}})

    def bajar(url, destino, **_):
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(fixture, destino)
        return destino

    monkeypatch.setattr(red, "bajar", bajar)
    resultado = mod.verificar_fuente(tmp_path / "completo")
    assert resultado["filas"] == 3, "una fila por estación, no por lectura"
    assert len({x["estacion"] for x in mod.leer(fixture)["filas"]}) == 3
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
