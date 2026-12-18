"""Tests de las reglas del núcleo `niveles_im` que no dependen de un dataset concreto.

Los casos de repetidos salen de los CSV reales de limnígrafos (2022 y 2024); el resto es sintético, con una
`Especificacion` mínima. Los tests de cada lector (`test_tanques_im`, `test_limnigrafos`) cubren lo propio.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from uydatos import niveles_im as n

FIX = Path(__file__).parent / "fixtures"
ENC = "fecha,nombre,longitud,latitud,nivel"


class _Error(n.NivelesInvalido):
    pass


SPEC = n.Especificacion(dataset="x", titulo="x", periodo="anio", estaciones=None, nivel=(-10.0, 100.0), error=_Error)


def _linea(minuto: int, nivel: str, nombre: str = "A") -> str:
    return f"2026-01-01 00:{minuto:02d}:00,{nombre},-56.18,-34.88,{nivel}"


def _csv(tmp_path: Path, *lineas: str) -> Path:
    ruta = tmp_path / "d.csv"
    ruta.write_text("\n".join([ENC, *lineas]) + "\n", encoding="utf-8")
    return ruta


class TestRepetidos:
    def test_identicos_se_descartan_y_se_cuentan(self, tmp_path):
        c: dict = {}
        filas = list(n.iterar(SPEC, _csv(tmp_path, _linea(5, "1.0"), _linea(5, "1.0"), _linea(3, "2.0")), c))
        assert [x["nivel"] for x in filas] == [1.0, 2.0] and c["repetidas"] == 1 and c["lecturas"] == 2

    @pytest.mark.parametrize("orden", ["vacio_primero", "valor_primero"])
    def test_un_vacio_pierde_contra_un_valor_en_cualquier_orden(self, tmp_path, orden):
        a, b = (_linea(5, ""), _linea(5, "6.75")) if orden == "vacio_primero" else (_linea(5, "6.75"), _linea(5, ""))
        c: dict = {}
        filas = list(n.iterar(SPEC, _csv(tmp_path, a, b, _linea(3, "2.0")), c))
        assert [x["nivel"] for x in filas] == [6.75, 2.0]
        assert c["repetidas"] == 1 and c["sin_dato"] == 0  # el vacío no se cuenta: se descartó

    def test_dos_valores_distintos_para_el_mismo_instante_se_rechazan(self, tmp_path):
        with pytest.raises(_Error, match="repetido con otro valor"):
            list(n.iterar(SPEC, _csv(tmp_path, _linea(5, "1.0"), _linea(5, "1.1"))))

    def test_dos_vacios_son_un_repetido_identico(self, tmp_path):
        c: dict = {}
        filas = list(n.iterar(SPEC, _csv(tmp_path, _linea(5, ""), _linea(5, "null")), c))
        assert len(filas) == 1 and filas[0]["nivel"] is None and c["repetidas"] == 1 and c["sin_dato"] == 1

    def test_un_triple_se_resuelve_igual(self, tmp_path):
        c: dict = {}
        filas = list(n.iterar(SPEC, _csv(tmp_path, _linea(5, ""), _linea(5, ""), _linea(5, "3.3")), c))
        assert [x["nivel"] for x in filas] == [3.3] and c["repetidas"] == 2

    def test_los_repetidos_de_2022_reales(self):
        """Medido: 4 en 2022, tres con el vacío primero y uno idéntico; ninguno con dos valores distintos."""
        c: dict = {}
        filas = list(n.iterar(SPEC, FIX / "limnigrafos_2022_recorte.csv", c))
        assert c["repetidas"] == 4 and c["sin_dato"] == 0 and all(x["nivel"] is not None for x in filas)
        assert {6.75, 6.71} <= {x["nivel"] for x in filas}

    def test_la_fila_pendiente_no_se_pierde_al_final(self, tmp_path):
        assert [x["nivel"] for x in n.iterar(SPEC, _csv(tmp_path, _linea(5, "1.0")))] == [1.0]

    def test_cada_estacion_se_resuelve_por_separado(self, tmp_path):
        c: dict = {}
        ruta = _csv(tmp_path, _linea(5, "1.0", "A"), _linea(5, "", "B"), _linea(5, "2.0", "B"), _linea(5, "1.0", "A"))
        filas = {x["estacion"]: x["nivel"] for x in n.iterar(SPEC, ruta, c)}
        assert filas == {"A": 1.0, "B": 2.0} and c["repetidas"] == 2


class TestConstantes:
    def test_una_estacion_que_siempre_marca_lo_mismo_se_lista(self, tmp_path):
        ruta = _csv(tmp_path, *[_linea(m, "2.7") for m in (9, 7, 5)], *[_linea(m, f"{m}.0", "B") for m in (9, 7, 5)])
        r = n.resumen_archivo(SPEC, ruta)
        assert r["constantes"] == ["A"] and r["solo_ceros"] == []

    def test_un_cero_constante_es_constante_y_solo_ceros(self, tmp_path):
        r = n.resumen_archivo(SPEC, _csv(tmp_path, _linea(7, "0"), _linea(5, "0")))
        assert r["constantes"] == ["A"] and r["solo_ceros"] == ["A"]

    def test_una_estacion_sin_ningun_valor_no_es_constante(self, tmp_path):
        r = n.resumen_archivo(SPEC, _csv(tmp_path, _linea(7, ""), _linea(5, "")))
        assert r["constantes"] == [] and r["estaciones"]["A"]["con_valor"] == 0


SPEC_ANULA = n.Especificacion(**{**SPEC.__dict__, "repetidos_distintos": "anular"})


class TestConflictos:
    """Aliviaderos trae instantes con dos valores distintos (2022, 2023 y 2026): se anulan, no se elige uno."""

    def test_por_defecto_se_rechaza(self, tmp_path):
        assert SPEC.repetidos_distintos == "rechazar"
        with pytest.raises(_Error, match="repetido con otro valor"):
            list(n.iterar(SPEC, _csv(tmp_path, _linea(5, "0.038"), _linea(5, "0.489"))))

    def test_anular_deja_el_instante_vacio_y_lo_cuenta_con_su_ejemplo(self, tmp_path):
        c: dict = {}
        filas = list(n.iterar(SPEC_ANULA, _csv(tmp_path, _linea(5, "0.038"), _linea(5, "0.489"), _linea(3, "2.0")), c))
        assert [x["nivel"] for x in filas] == [None, 2.0]
        assert c["conflictos"] == 1 and c["repetidas"] == 1 and c["sin_dato"] == 1
        assert c["ejemplos_de_conflicto"][0][1:] == ("A", 0.038, 0.489)

    def test_una_tercera_lectura_del_mismo_instante_no_resucita_el_valor(self, tmp_path):
        c: dict = {}
        filas = list(n.iterar(SPEC_ANULA, _csv(tmp_path, _linea(5, "1.0"), _linea(5, "2.0"), _linea(5, "1.0")), c))
        assert [x["nivel"] for x in filas] == [None] and c["conflictos"] == 1 and c["repetidas"] == 2

    def test_un_vacio_despues_del_conflicto_tampoco_lo_cambia(self, tmp_path):
        filas = list(n.iterar(SPEC_ANULA, _csv(tmp_path, _linea(5, "1.0"), _linea(5, "2.0"), _linea(5, "")), {}))
        assert [x["nivel"] for x in filas] == [None]

    def test_los_identicos_y_el_vacio_con_valor_no_son_conflicto(self, tmp_path):
        c: dict = {}
        ruta = _csv(tmp_path, _linea(5, "1.0"), _linea(5, "1.0"), _linea(3, ""), _linea(3, "2.0"))
        assert [x["nivel"] for x in n.iterar(SPEC_ANULA, ruta, c)] == [1.0, 2.0] and c["conflictos"] == 0

    def test_la_marca_interna_no_se_filtra_a_las_filas(self, tmp_path):
        filas = list(n.iterar(SPEC_ANULA, _csv(tmp_path, _linea(5, "1.0"), _linea(5, "2.0")), {}))
        assert set(filas[0]) == {"fecha", "estacion", "lon", "lat", "nivel"}

    def test_los_ejemplos_son_pocos_pero_el_conteo_es_exacto(self, tmp_path):
        dobles = [x for m in range(59, 29, -1) for x in (_linea(m, "1.0"), _linea(m, "2.0"))]
        c: dict = {}
        list(n.iterar(SPEC_ANULA, _csv(tmp_path, *dobles), c))
        assert c["conflictos"] == 30 and len(c["ejemplos_de_conflicto"]) == 20

    def test_el_resumen_trata_el_instante_anulado_como_vacio(self, tmp_path):
        r = n.resumen_archivo(SPEC_ANULA, _csv(tmp_path, _linea(5, "1.0"), _linea(5, "2.0"), _linea(3, "2.0")))
        assert r["estaciones"]["A"]["sin_dato"] == 1 and r["estaciones"]["A"]["con_valor"] == 1


class TestSinValores:
    def test_un_sensor_que_solo_reporta_vacios_se_lista_y_no_es_constante(self, tmp_path):
        ruta = _csv(
            tmp_path, _linea(7, "null", "M"), _linea(5, "null", "M"), _linea(7, "1.0", "E"), _linea(5, "2.0", "E")
        )
        r = n.resumen_archivo(SPEC, ruta)
        assert r["sin_valores"] == ["M"] and r["constantes"] == [] and r["estaciones"]["M"]["sin_dato"] == 2

    def test_cambio_reciente_no_incluye_a_la_estacion_sin_valores(self, tmp_path):
        ruta = _csv(tmp_path, _linea(7, "null", "M"), _linea(7, "1.0", "E"), _linea(5, "0.5", "E"))
        filas = list(n.iterar(SPEC, ruta))
        assert set(n.cambio_reciente(SPEC, filas, horas=0.01)) == {"E"}
        assert set(n.ultimo_por_estacion(filas)) == {"E"}

    def test_una_estacion_con_algun_valor_no_esta_en_sin_valores(self, tmp_path):
        r = n.resumen_archivo(SPEC, _csv(tmp_path, _linea(7, "null"), _linea(5, "1.0")))
        assert r["sin_valores"] == []


class TestUrlRota:
    def _paquete(self, monkeypatch, url):
        from uydatos import catalogo

        recursos = [
            {"id": "v", "name": "X (últimas 24 hs.)", "url": url},
            {"id": "a", "name": "X - 2026", "url": "https://x.uy/a.csv"},
        ]
        monkeypatch.setattr(catalogo, "accion", lambda *a, **k: {"resources": recursos})

    def test_una_url_con_error_de_tipeo_se_corrige_y_se_conserva_la_original(self, monkeypatch):
        rota = "https://x.uy/vistas/x?format?csv"
        self._paquete(monkeypatch, rota)
        spec = n.Especificacion(**{**SPEC.__dict__, "reparar_url": ("?format?csv", "?format=csv")})
        v = n.recursos_vigentes(spec)["ultimas_24h"]
        assert v["url"] == "https://x.uy/vistas/x?format=csv" and v["url_declarada"] == rota

    def test_sin_la_opcion_la_url_no_se_toca(self, monkeypatch):
        self._paquete(monkeypatch, "https://x.uy/vistas/x?format?csv")
        v = n.recursos_vigentes(SPEC)["ultimas_24h"]
        assert v["url"].endswith("?format?csv") and "url_declarada" not in v

    def test_una_url_sana_no_se_marca_como_corregida(self, monkeypatch):
        self._paquete(monkeypatch, "https://x.uy/vistas/x?format=csv")
        spec = n.Especificacion(**{**SPEC.__dict__, "reparar_url": ("?format?csv", "?format=csv")})
        v = n.recursos_vigentes(spec)["ultimas_24h"]
        assert v["url"].endswith("?format=csv") and "url_declarada" not in v
