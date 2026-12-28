"""Conteo automático de bicicletas de la Intendencia de Montevideo: un punto, dos sentidos, por hora.

El recorte de `tests/fixtures/` son cuatro días reales de 2026: uno con una hora en cero a las 8, uno cortado a las 13,
tres días sin ninguna fila en el medio, y uno que empieza a la 1. Medición en `docs/2026-12-28-ciclovia.md`.
"""

from __future__ import annotations

import csv
import io
from datetime import date
from pathlib import Path

import pytest

from uydatos import catalogo, ciclovia
from uydatos.ciclovia import CicloviaInvalido

RECORTE = Path(__file__).parent / "fixtures" / "ciclovia_recorte.csv"
ENCABEZADO = "fecha,hora,hacia_ciudad_vieja,hacia_tres_cruces"


def _csv(d: Path, *filas: str, encabezado: str = ENCABEZADO) -> Path:
    p = d / "c.csv"
    p.write_text("\n".join([encabezado, *filas]) + "\n", encoding="utf-8")
    return p


def test_una_fila_por_hora_con_los_dos_sentidos():
    d = ciclovia.leer(RECORTE)
    assert d["filas"][0] == {"fecha": date(2026, 1, 2), "hora": 0, "hacia_ciudad_vieja": 12, "hacia_tres_cruces": 16}
    assert (d["desde"], d["hasta"], len(d["filas"])) == (date(2026, 1, 2), date(2026, 12, 27), 85)


def test_un_dia_sin_filas_es_nulo_y_no_cero_bicis():
    dias = {x["fecha"]: x for x in ciclovia.por_dia(ciclovia.leer(RECORTE)["filas"])}
    assert dias[date(2026, 5, 15)]["horas"] == 0
    assert dias[date(2026, 5, 15)]["total"] is None and dias[date(2026, 5, 15)]["hacia_tres_cruces"] is None


def test_un_dia_incompleto_no_tiene_total():
    """El 13 de mayo la cámara cortó a las 13: su suma parcial no se compara con un día entero."""
    dias = {x["fecha"]: x for x in ciclovia.por_dia(ciclovia.leer(RECORTE)["filas"])}
    assert dias[date(2026, 5, 13)]["horas"] == 14 and dias[date(2026, 5, 13)]["total"] is None
    completo = dias[date(2026, 12, 27)]
    assert completo["horas"] == 24
    assert completo["total"] == completo["hacia_ciudad_vieja"] + completo["hacia_tres_cruces"] > 0


def test_una_hora_de_dia_en_cero_en_los_dos_sentidos_se_marca_y_no_se_toca():
    d = ciclovia.leer(RECORTE)
    assert d["horas_dudosas"] == [{"fecha": date(2026, 1, 2), "hora": 8}]
    assert next(f for f in d["filas"] if f["hora"] == 8)["hacia_ciudad_vieja"] == 0
    dia = ciclovia.por_dia(d["filas"])[0]
    assert dia["horas_dudosas"] == 1 and dia["total"] is not None


def test_un_cero_de_madrugada_o_en_un_solo_sentido_no_es_dudoso(tmp_path):
    d = ciclovia.leer(_csv(tmp_path, "2026-01-01,3,0,0", "2026-01-01,8,0,5", "2026-01-01,21,0,0"))
    assert d["horas_dudosas"] == []


def test_el_promedio_por_hora_usa_solo_las_horas_medidas(tmp_path):
    filas = ciclovia.leer(_csv(tmp_path, "2026-01-01,8,10,20", "2026-01-03,8,30,40", "2026-01-03,9,1,1"))["filas"]
    assert ciclovia.por_hora(filas) == [
        {"hora": 8, "dias": 2, "hacia_ciudad_vieja": 20.0, "hacia_tres_cruces": 30.0},
        {"hora": 9, "dias": 1, "hacia_ciudad_vieja": 1.0, "hacia_tres_cruces": 1.0},
    ]


@pytest.mark.parametrize(
    "fila, motivo",
    [
        ("01/01/2026,8,1,1", "fecha"),
        ("2026-02-30,8,1,1", "fecha"),
        ("2026-01-01,24,1,1", "hora"),
        ("2026-01-01,8,,1", "vacío"),
        ("2026-01-01,8,-1,1", "fuera de rango|no es un entero"),
        ("2026-01-01,8,1.5,1", "no es un entero"),
        ("2026-01-01,8,99999,1", "fuera de rango"),
        ("2026-01-01,8,1", "columnas"),
    ],
)
def test_una_fila_fuera_de_contrato_se_rechaza(tmp_path, fila, motivo):
    with pytest.raises(CicloviaInvalido, match=motivo):
        ciclovia.leer(_csv(tmp_path, fila))


def test_columnas_distintas_hora_repetida_y_archivo_vacio_se_rechazan(tmp_path):
    with pytest.raises(CicloviaInvalido, match="columnas inesperadas"):
        ciclovia.leer(_csv(tmp_path, "2026-01-01,8,1,1", encabezado="fecha,hora,norte,sur"))
    with pytest.raises(CicloviaInvalido, match="repetida"):
        ciclovia.leer(_csv(tmp_path, "2026-01-01,8,1,1", "2026-01-01,8,2,2"))
    with pytest.raises(CicloviaInvalido, match="sin filas"):
        ciclovia.leer(_csv(tmp_path))


def _recursos(*nombres: str) -> dict:
    return {"resources": [{"name": n, "url": f"https://ejemplo.invalid/{n}", "format": "CSV"} for n in nombres]}


def test_el_anio_se_elige_por_el_nombre_del_archivo(tmp_path, monkeypatch):
    r = _recursos("conteo_ciclovia_2025.csv", "conteo_ciclovia_2026.csv", "otro.csv")
    monkeypatch.setattr(catalogo, "accion", lambda *a, **k: r)
    monkeypatch.setattr(ciclovia.red, "bajar", lambda url, destino: url)
    assert ciclovia.descargar(tmp_path / "x.csv").endswith("_2026.csv")  # sin año, el último
    assert ciclovia.descargar(tmp_path / "x.csv", 2025).endswith("_2025.csv")
    with pytest.raises(CicloviaInvalido, match="2023"):
        ciclovia.descargar(tmp_path / "x.csv", 2023)
    r["resources"].append(r["resources"][1])
    monkeypatch.setattr(catalogo, "accion", lambda *a, **k: r)
    with pytest.raises(CicloviaInvalido, match="más de un"):
        ciclovia.descargar(tmp_path / "x.csv")


def test_dias_en_csv_y_el_aviso_de_que_es_un_solo_punto(capsys):
    assert ciclovia.main(["dias", str(RECORTE), "--formato", "csv"]) == 0
    io_ = capsys.readouterr()
    filas = [f for f in csv.DictReader(io.StringIO(io_.out)) if f["fecha"] == "2026-05-15"]
    assert {f["serie"]: f["valor"] for f in filas} == {
        "hacia Ciudad Vieja": "",
        "hacia Tres Cruces": "",
        "total": "",
        "horas medidas": "0",
        "horas dudosas": "0",
    }
    assert "un solo punto" in io_.err


def test_el_resumen_dice_la_cobertura(capsys):
    assert ciclovia.main(["resumen", str(RECORTE)]) == 0
    texto = capsys.readouterr().out
    assert "un solo punto" in texto and "2 completos" in texto and "1 horas de día en cero" in texto


@pytest.mark.red
def test_los_archivos_reales(tmp_path):
    """Medido el 28/12/2026. 2025 está cerrado: 51 días sin ninguna fila y 235 completos."""
    d = ciclovia.leer(ciclovia.descargar(tmp_path / "a.csv", 2025))
    dias = ciclovia.por_dia(d["filas"])
    assert (len(d["filas"]), len(dias)) == (6966, 365)
    assert sum(x["horas"] == 0 for x in dias) == 51 and sum(x["horas"] == 24 for x in dias) == 235
    assert len(d["horas_dudosas"]) == 118
