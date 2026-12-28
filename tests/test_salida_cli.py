"""`--formato` y `--sello` en los lectores migrados, sin red.

`MIGRADOS` lista cada orden que acepta `--formato`: su CSV se lee con `csv.DictReader` y su JSON con `json.loads`,
los dos con las columnas declaradas, y `texto` sigue siendo la salida de siempre.
"""

from __future__ import annotations

import csv
import io
import json
import shutil
from pathlib import Path

import pytest

from uydatos import bcu

FIXTURES = Path(__file__).parent / "fixtures"
SERIE = {"fecha": "mes", "serie": "str", "valor": "float"}


def _bcu(d: Path) -> list[str]:
    shutil.copy(FIXTURES / "bcu_9900_2026-11.xml", d / "9900_2026-11.xml")
    return ["serie", str(d), "9900"]


# (nombre, módulo, prepara los archivos y devuelve los argumentos, columnas declaradas, ¿tiene sello?)
MIGRADOS = [("bcu serie", bcu, _bcu, SERIE, False)]

# La salida de antes de `--formato`, copiada de una corrida del 28/12/2026 sobre las mismas fixtures.
TEXTO = {
    "bcu serie": (
        "# UNIDAD REAJUSTAB (9900): 30 días, 2026-11-01 a 2026-11-30\nmes;promedio;dias\n2026-11;1948.97;30\n"
    ),
}

cada_uno = pytest.mark.parametrize("nombre,modulo,preparar,columnas,con_sello", MIGRADOS, ids=[m[0] for m in MIGRADOS])


@cada_uno
def test_el_csv_se_lee_con_dictreader(tmp_path, capsys, nombre, modulo, preparar, columnas, con_sello):
    assert modulo.main([*preparar(tmp_path), "--formato", "csv"]) == 0
    lector = csv.DictReader(io.StringIO(capsys.readouterr().out, newline=""))
    filas = list(lector)
    assert lector.fieldnames == list(columnas)
    assert filas and all(None not in f and None not in f.values() for f in filas)


@cada_uno
def test_el_json_trae_las_columnas_las_filas_y_el_sello(
    tmp_path, capsys, nombre, modulo, preparar, columnas, con_sello
):
    assert modulo.main([*preparar(tmp_path), "--formato", "json"]) == 0
    d = json.loads(capsys.readouterr().out)
    assert {c["nombre"]: c["tipo"] for c in d["columnas"]} == columnas
    assert d["filas"] and all(list(f) == list(columnas) for f in d["filas"])
    assert (d["sello"] is not None) is con_sello


@cada_uno
def test_csv_y_json_dicen_lo_mismo(tmp_path, capsys, nombre, modulo, preparar, columnas, con_sello):
    args = preparar(tmp_path)
    modulo.main([*args, "--formato", "csv"])
    del_csv = list(csv.DictReader(io.StringIO(capsys.readouterr().out, newline="")))
    modulo.main([*args, "--formato", "json"])
    del_json = json.loads(capsys.readouterr().out)["filas"]
    texto = {None: "", True: "true", False: "false"}
    assert del_csv == [
        {k: texto[v] if v is None or isinstance(v, bool) else str(v) for k, v in f.items()} for f in del_json
    ]


@cada_uno
def test_sin_formato_sale_el_texto_de_siempre(tmp_path, capsys, nombre, modulo, preparar, columnas, con_sello):
    args = preparar(tmp_path)
    assert modulo.main(args) == 0
    sin = capsys.readouterr().out
    assert sin == TEXTO[nombre]
    assert modulo.main([*args, "--formato", "texto"]) == 0
    assert capsys.readouterr().out == sin


@cada_uno
def test_sello_escribe_un_json_aparte(tmp_path, capsys, nombre, modulo, preparar, columnas, con_sello):
    aparte = tmp_path / "sello.json"
    assert modulo.main([*preparar(tmp_path), "--formato", "csv", "--sello", str(aparte)]) == 0
    sello = json.loads(aparte.read_text(encoding="utf-8"))
    avisos = capsys.readouterr().err
    if con_sello:
        assert len(sello["sha256"]) == 64
    else:
        assert sello is None and "no tiene sello" in avisos


@cada_uno
def test_sello_sin_csv_ni_json_se_rechaza(tmp_path, capsys, nombre, modulo, preparar, columnas, con_sello):
    aparte = tmp_path / "sello.json"
    with pytest.raises(SystemExit) as e:
        modulo.main([*preparar(tmp_path), "--sello", str(aparte)])
    assert e.value.code == 2 and "--formato" in capsys.readouterr().err
    assert not aparte.exists()


def test_bcu_no_pierde_los_dias_del_promedio(tmp_path, capsys):
    """Un mes en curso promedia menos días: sin ese número no se nota."""
    bcu.main([*_bcu(tmp_path), "--formato", "json"])
    filas = json.loads(capsys.readouterr().out)["filas"]
    serie = bcu.leer_serie(tmp_path, 9900)
    promedio = bcu.promedio_mensual(serie)[0]
    assert filas == [
        {"fecha": "2026-11", "serie": "UNIDAD REAJUSTAB", "valor": promedio["promedio"]},
        {"fecha": "2026-11", "serie": "UNIDAD REAJUSTAB: días", "valor": len(serie)},
    ]


def test_el_csv_sale_en_utf8_aunque_la_terminal_use_otra_codificacion(tmp_path, monkeypatch):
    """Windows al redirigir: cp1252 y `\\n` traducido a `\\r\\n`, que dejaría `\\r\\r\\n`."""
    crudo = io.BytesIO()
    monkeypatch.setattr("sys.stdout", io.TextIOWrapper(crudo, encoding="cp1252", newline="\r\n"))
    bcu.main([*_bcu(tmp_path), "--formato", "csv"])
    assert "UNIDAD REAJUSTAB: días".encode() in crudo.getvalue()
    assert b"\r\r\n" not in crudo.getvalue()
