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
