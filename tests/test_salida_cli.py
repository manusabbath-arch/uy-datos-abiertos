"""`--formato` y `--sello` en los lectores migrados, sin red.

`MIGRADOS` lista cada orden que acepta `--formato`: su CSV se lee con `csv.DictReader` y su JSON con `json.loads`,
los dos con las columnas declaradas, y `texto` sigue siendo la salida de siempre.
"""

from __future__ import annotations

import csv
import io
import json
import shutil
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from uydatos import bcu, ciclovia, comap, compras, elecciones, feriados, ine_ipc, inumet, ose_metropolitano, ute

FIXTURES = Path(__file__).parent / "fixtures"
SERIE = {"fecha": "mes", "serie": "str", "valor": "float"}


def _bcu(d: Path) -> list[str]:
    shutil.copy(FIXTURES / "bcu_9900_2026-11.xml", d / "9900_2026-11.xml")
    return ["serie", str(d), "9900"]


def _ipc(d: Path) -> list[str]:
    return ["ver", str(FIXTURES / "ine_ipc_2022-2026.xlsx"), "2025-11", "2026-11"]


def _feriados(d: Path) -> list[str]:
    return ["anio", "2027"]


def _ute(d: Path) -> list[str]:
    return ["costo", str(FIXTURES / "ute_consumo_recorte.csv"), "trt"]


def _compras(d: Path) -> list[str]:
    def item(precio, moneda):
        valor = {"amount": precio, "currency": moneda} if moneda else {"amount": precio}
        clase = {"id": "10233", "description": "GUANTES", "scheme": "x_catalogo_arce"}
        return {"id": 1, "quantity": 2, "classification": clase, "unit": {"id": "22", "name": "UNIDAD", "value": valor}}

    def adjudicacion(n, comprador, items):
        return {
            "tag": ["award"],
            "ocid": f"ocds-yfs5dr-{n}",
            "id": f"adjudicacion-{n}",
            "date": "2025-03-05T10:00:00Z",
            "buyer": {"id": comprador[0], "name": comprador[1]},
            "awards": [{"id": "x", "status": "active", "items": items}],
        }

    bse, im = ("53-1", "Banco de Seguros del Estado"), ("98-1", "Intendencia de Montevideo")
    releases = [
        adjudicacion(1, bse, [item(100, "UYU"), item(5, "USD")]),
        adjudicacion(2, bse, [item(50, "UYU")]),
        adjudicacion(3, im, [item(7, None)]),
    ]
    ruta = d / "compras2025.zip"
    with zipfile.ZipFile(ruta, "w") as z:
        z.writestr("2025/a-03-2025.json", json.dumps({"version": "1.1", "releases": releases}))
        z.writestr("2025/l-03-2025.json", json.dumps({"version": "1.1", "releases": []}))
    return ["resumen", str(ruta)]


def _elecciones_bps(d: Path) -> list[str]:
    return ["bps", str(FIXTURES / "elecciones_bps_pasivos_recorte.csv"), "pasivos"]


def _ose_metropolitano(d: Path) -> list[str]:
    return ["ver", str(FIXTURES / "ose_metropolitano_recorte.csv")]


def _comap(d: Path) -> list[str]:
    pytest.importorskip("openpyxl")
    return ["ver", str(FIXTURES / "comap_inventado.xlsx")]


def _ciclovia(d: Path) -> list[str]:
    return ["dias", str(FIXTURES / "ciclovia_recorte.csv")]


def _lluvia(d: Path) -> Path:
    """Dos días locales de Salto: uno completo, con 0,5 mm por hora, y otro al que le faltan horas."""
    inicio = datetime(2026, 1, 1, 3)  # UTC: la medianoche de Uruguay
    filas = [f"{inicio + timedelta(hours=h):%Y-%m-%d %H:%M};Salto G3;0.5" for h in range(30)]
    ruta = d / "precip.csv"
    ruta.write_text("\n".join(["fecha;estacion_id;precip_horario", *filas]) + "\n", encoding="utf-8")
    return ruta


def _inumet_diaria(d: Path) -> list[str]:
    return ["diaria", str(_lluvia(d)), "precip_horario", "Salto G3", "suma"]


def _inumet_resumen(d: Path) -> list[str]:
    return ["resumen", str(_lluvia(d)), "precipitacion"]


# (nombre, módulo, prepara los archivos y devuelve los argumentos, columnas declaradas, ¿tiene sello?)
MIGRADOS = [
    ("bcu serie", bcu, _bcu, SERIE, False),
    ("ine_ipc ver", ine_ipc, _ipc, SERIE, True),
    (
        "feriados anio",
        feriados,
        _feriados,
        {"fecha": "date", "nombre": "str", "tipo": "str", "fecha_original": "date", "trasladado": "bool"},
        True,
    ),
    ("ute costo", ute, _ute, ute.COLUMNAS, True),
    (
        "compras resumen",
        compras,
        _compras,
        {"comprador_id": "str", "comprador": "str", "adjudicaciones": "int", "moneda": "str", "importe": "float"},
        True,
    ),
    ("inumet diaria", inumet, _inumet_diaria, {**SERIE, "fecha": "date"}, True),
    (
        "inumet resumen",
        inumet,
        _inumet_resumen,
        {
            "estacion": "str",
            "columna": "str",
            "filas": "int",
            "nulos": "int",
            "minimo": "float",
            "maximo": "float",
            "dias": "int",
            "dias_completos": "int",
            "primera": "datetime",
            "ultima": "datetime",
        },
        True,
    ),
    (
        "elecciones bps",
        elecciones,
        _elecciones_bps,
        {"orden": "str", "departamento": "str", "hoja": "str", "votos": "int"},
        True,
    ),
    ("ciclovia dias", ciclovia, _ciclovia, {**SERIE, "fecha": "date"}, True),
    ("comap ver", comap, _comap, comap.COLUMNAS, True),
    ("ose_metropolitano ver", ose_metropolitano, _ose_metropolitano, {**SERIE, "fecha": "date"}, True),
]

# La salida de antes de `--formato`, copiada de una corrida del 28/12/2026 sobre las mismas fixtures.
TEXTO = {
    "bcu serie": (
        "# UNIDAD REAJUSTAB (9900): 30 días, 2026-11-01 a 2026-11-30\nmes;promedio;dias\n2026-11;1948.97;30\n"
    ),
    "ine_ipc ver": (
        "# base Octubre 2022 = 100, 59 meses, 2022-01 a 2026-11\n"
        "2025-11: 114.42252426  2026-11: 120.18978447  cociente 1.0504\n"
    ),
    "compras resumen": (
        "3 adjudicaciones activas, 4 ítems; excluidas: {}\n"
        "importes por moneda: {'UYU': 300.0, 'USD': 10.0}; sin moneda: 14.0\n"
        "  Banco de Seguros del Estado                             2  {'UYU': 300.0, 'USD': 10.0}\n"
        "  Intendencia de Montevideo                               1  {}\n"
    ),
    "inumet diaria": ("Salto G3: 1 de 2 días con suma calculable\n  2026-01-01  12.0\n"),
    "inumet resumen": (
        "30 filas de dato y 0 líneas sin dato, 2026-01-01 03:00:00 a 2026-01-02 08:00:00\n"
        "  Salto G3                      30 filas      2 días (1 completos)  nulos {'precip_horario': 0}\n"
        "      precip_horario: 0.5 .. 0.5\n"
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
    assert sin == TEXTO.get(nombre, sin)  # una orden nueva no tiene un texto anterior
    assert sin
    assert modulo.main([*args, "--formato", "texto"]) == 0
    assert capsys.readouterr().out == sin


@cada_uno
def test_sello_escribe_un_json_aparte(tmp_path, capsys, nombre, modulo, preparar, columnas, con_sello):
    aparte = tmp_path / "sello.json"
    assert modulo.main([*preparar(tmp_path), "--formato", "csv", "--sello", str(aparte)]) == 0
    sello = json.loads(aparte.read_text(encoding="utf-8"))
    avisos = capsys.readouterr().err
    if con_sello:
        assert sello["fuente"] and (modulo is feriados or len(sello["sha256"]) == 64)  # feriados no lee un archivo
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


def _filas(capsys, modulo, args) -> list[dict]:
    assert modulo.main([*args, "--formato", "json"]) == 0
    return json.loads(capsys.readouterr().out)["filas"]


def test_ine_ipc_da_todos_los_meses_del_rango(tmp_path, capsys):
    filas = _filas(capsys, ine_ipc, _ipc(tmp_path))
    assert [filas[0]["fecha"], filas[-1]["fecha"], len(filas)] == ["2025-11", "2026-11", 13]
    assert {f["serie"] for f in filas} == {f"IPC, {ine_ipc.BASE}"}


def test_el_sello_cuenta_las_filas_de_la_copia_y_no_las_del_rango(tmp_path, capsys):
    ine_ipc.main([*_ipc(tmp_path), "--formato", "json"])
    assert json.loads(capsys.readouterr().out)["sello"]["filas"] == 59


def test_feriados_dice_cual_se_traslado(tmp_path, capsys):
    """El 18/05/2027 es martes: se observa el lunes 17 (Ley 16.805)."""
    piedras = next(f for f in _filas(capsys, feriados, _feriados(tmp_path)) if "Piedras" in f["nombre"])
    assert (piedras["fecha"], piedras["fecha_original"], piedras["trasladado"]) == ("2027-05-17", "2027-05-18", True)


def test_feriados_de_un_anio_que_no_se_modela_sale_con_1(capsys):
    assert feriados.main(["anio", "1999"]) == 1
    assert "1999" in capsys.readouterr().err


def test_compras_da_una_fila_por_comprador_y_moneda(tmp_path, capsys):
    """Un comprador cuyos ítems no declaran moneda queda con importe vacío, no con 0 ni afuera."""
    filas = _filas(capsys, compras, _compras(tmp_path))
    assert [(f["comprador_id"], f["adjudicaciones"], f["moneda"], f["importe"]) for f in filas] == [
        ("53-1", 2, "UYU", 300.0),
        ("53-1", 2, "USD", 10.0),
        ("98-1", 1, None, None),
    ]


def test_compras_avisa_lo_que_no_entra_en_la_tabla(tmp_path, capsys):
    compras.main([*_compras(tmp_path), "--formato", "csv"])
    assert "sin moneda: 14.0" in capsys.readouterr().err


def test_un_dia_incompleto_de_inumet_sale_vacio(tmp_path, capsys):
    filas = _filas(capsys, inumet, _inumet_diaria(tmp_path))
    serie = "Salto G3: precip_horario, suma"
    assert filas == [
        {"fecha": "2026-01-01", "serie": serie, "valor": 12.0},
        {"fecha": "2026-01-02", "serie": serie, "valor": None},
    ]


@pytest.mark.parametrize("modulo,preparar", [(inumet, _inumet_diaria), (compras, _compras)])
def test_una_cifra_calculada_lo_dice_en_el_sello(tmp_path, capsys, modulo, preparar):
    modulo.main([*preparar(tmp_path), "--formato", "json"])
    assert json.loads(capsys.readouterr().out)["sello"]["transformacion"]
