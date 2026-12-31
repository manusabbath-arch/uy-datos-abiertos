"""Interconsultas de policlínicas de la IM. Sin red: la muestra es la del issue #225."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from uydatos import interconsultas_im as ic

FIXTURE = Path(__file__).parent / "fixtures" / "interconsultas_im_2026.csv"
TRAP = """fecha,ua,asistidas,derivaciones,resueltas,resolutividad
2023-03-01,Jose P. Varela,9,13,-4,-44
2023-03-01,Colon,10,2,8,80
"""


def test_la_muestra_trae_tipos_y_la_invariante():
    filas = ic.leer(FIXTURE)
    assert len(filas) == 8
    assert filas[0]["fecha"] == date(2026, 1, 1)
    assert filas[0]["ua"] == "Luisa Tirapare"
    assert [filas[0][k] for k in ("asistidas", "derivaciones", "resueltas", "resolutividad")] == [807, 138, 669, 82]
    assert all(f["asistidas"] == f["derivaciones"] + f["resueltas"] for f in filas)
    assert all(f["inconsistente"] is False for f in filas)


def test_la_fila_negativa_queda_y_se_marca(tmp_path: Path):
    ruta = tmp_path / "trampa.csv"
    ruta.write_text(TRAP, encoding="utf-8")
    filas = ic.leer(ruta)
    marcada = filas[0]
    assert marcada["ua"] == "Jose P. Varela"
    assert marcada["resueltas"] == -4
    assert marcada["resolutividad"] == -44
    assert marcada["inconsistente"] is True
    assert filas[1]["inconsistente"] is False


def test_una_suma_que_no_cierra_se_marca_y_no_rompe(tmp_path: Path):
    ruta = tmp_path / "suma.csv"
    ruta.write_text(
        "fecha,ua,asistidas,derivaciones,resueltas,resolutividad\n2026-02-01,Colon,10,2,7,70\n",
        encoding="utf-8",
    )
    filas = ic.leer(ruta)
    assert filas[0]["inconsistente"] is True
    assert filas[0]["resueltas"] == 7


def test_un_duplicado_se_rechaza(tmp_path: Path):
    ruta = tmp_path / "dup.csv"
    ruta.write_text(
        "fecha,ua,asistidas,derivaciones,resueltas,resolutividad\n"
        "2026-01-01,Colon,10,2,8,80\n"
        "2026-01-01,Colon,11,3,8,72\n",
        encoding="utf-8",
    )
    with pytest.raises(ic.InterconsultasInvalido, match="duplicad"):
        ic.leer(ruta)


def test_otro_encabezado_se_rechaza(tmp_path: Path):
    ruta = tmp_path / "mal.csv"
    ruta.write_text("fecha,ua,asistidas\n2026-01-01,Colon,1\n", encoding="utf-8")
    with pytest.raises(ic.InterconsultasInvalido, match="encabezado"):
        ic.leer(ruta)


def test_elige_los_recursos_por_nombre_y_anio():
    recursos = [
        {"nombre": "Interconsultas - 2024", "url": "https://ejemplo/2024.csv", "formato": "CSV", "modificado": ""},
        {"nombre": "otra cosa", "url": "https://ejemplo/no.csv", "formato": "CSV", "modificado": ""},
        {"nombre": "Interconsultas - 2026", "url": "https://ejemplo/2026.csv", "formato": "CSV", "modificado": ""},
    ]
    elegidos = ic.recursos_anuales(recursos)
    assert [r["anio"] for r in elegidos] == [2024, 2026]
    assert elegidos[0]["url"] == "https://ejemplo/2024.csv"


def test_dos_recursos_del_mismo_anio_se_rechazan():
    recursos = [
        {"nombre": "Interconsultas - 2026", "url": "https://ejemplo/a.csv", "formato": "CSV", "modificado": ""},
        {"nombre": "Interconsultas - 2026", "url": "https://ejemplo/b.csv", "formato": "CSV", "modificado": ""},
    ]
    with pytest.raises(ic.InterconsultasInvalido, match="2026"):
        ic.recursos_anuales(recursos)


def test_queda_pendiente_porque_el_host_no_contesto():
    from uydatos import verificar

    assert "interconsultas_im" not in verificar.VERIFICAR
    motivo = verificar.PENDIENTES["interconsultas_im"]
    assert "2026-12-31" in motivo
    assert "ckan-data.montevideo.gub.uy" in motivo
