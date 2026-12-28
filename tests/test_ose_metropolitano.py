"""Conductividad (medida), cloruros y sodio (estimados) del agua del Sistema Metropolitano de OSE.

El recorte de `tests/fixtures/` son diez filas reales, una por trampa medida el 28/12/2026
(`docs/2026-12-28-ose-metropolitano.md`).
"""

from __future__ import annotations

import csv
import io
from datetime import date
from pathlib import Path

import pytest

from uydatos import catalogo
from uydatos import ose_metropolitano as om
from uydatos.ose_metropolitano import OseMetropolitanoInvalido

RECORTE = Path(__file__).parent / "fixtures" / "ose_metropolitano_recorte.csv"
ENCABEZADO = '"FECHA";"C_PROM_4LB";"C_PROM_5LB";"C_PROM_6LB";"CL_4LB";"NA_4LB";"CL_5LB";"NA_5LB";"CL_6LB";"NA_6LB"'
BUENA = "2023/01/01;409;411;404;20;41;20;42;20;40"


def _csv(d: Path, *filas: str, encabezado: str = ENCABEZADO) -> Path:
    p = d / "a.csv"
    p.write_text("\r\n".join([encabezado, *filas]) + "\r\n", encoding="utf-8", newline="")
    return p


def test_el_nombre_del_campo_dice_que_se_mide_y_que_se_estima():
    f = om.leer(RECORTE)["filas"][0]
    assert f["fecha"] == date(2023, 1, 3)
    assert f["conductividad_medida_4lb"] == 401 and f["cloruros_estimados_4lb"] == 20
    assert f["sodio_estimado_6lb"] == 39
    assert {c for c in f if c != "fecha"} == set(om.UNIDADES)
    assert all(("medida" in c) == (u == "µS/cm") for c, u in om.UNIDADES.items())


def test_un_sodio_negativo_no_se_devuelve_y_queda_el_motivo():
    """La correlación da negativo por debajo de 143 µS/cm: no hay sodio negativo."""
    d = om.leer(RECORTE)
    por_fecha = {f["fecha"]: f for f in d["filas"]}
    assert por_fecha[date(2023, 12, 18)]["sodio_estimado_4lb"] is None
    assert por_fecha[date(2023, 12, 18)]["conductividad_medida_4lb"] == 106
    assert por_fecha[date(2026, 11, 15)]["sodio_estimado_6lb"] is None
    assert d["sodio_negativo"] == [
        {"fecha": date(2023, 12, 18), "punto": "4LB", "publicado": -6, "conductividad": 106},
        {"fecha": date(2026, 11, 15), "punto": "6LB", "publicado": -21, "conductividad": 7},
    ]


def test_avisa_las_estimaciones_que_no_salen_de_la_formula_publicada():
    fuera = om.leer(RECORTE)["fuera_de_formula"]
    assert {x["fecha"] for x in fuera} == {date(2026, 1, 1), date(2026, 2, 13)}
    x = next(x for x in fuera if (x["fecha"], x["punto"], x["parametro"]) == (date(2026, 2, 13), "4LB", "cloruros"))
    assert x["publicado"] == 195 and 110 < x["recalculado"] < 120
    # lo publicado se devuelve igual: el lector avisa, no corrige
    fila = next(f for f in om.leer(RECORTE)["filas"] if f["fecha"] == date(2026, 2, 13))
    assert fila["cloruros_estimados_4lb"] == 195


def test_la_formula_de_la_ficha_y_su_tolerancia():
    assert om.estimar_sodio(409)[0] == pytest.approx(41.21, abs=0.01)
    assert om.estimar_cloruros(409)[0] == pytest.approx(20.88, abs=0.01)
    # a 3.418 µS/cm el redondeo de los coeficientes pesa: OSE publica 970 y la fórmula da 1.091,5
    valor, tolerancia = om.estimar_cloruros(3418)
    assert valor == pytest.approx(1091.5, abs=0.1) and 100 < valor - 970 < tolerancia


def test_los_dias_que_faltan_se_listan_y_no_se_completan():
    d = om.leer(RECORTE)
    assert {"desde": date(2023, 1, 4), "hasta": date(2023, 1, 11), "dias": 6} in d["saltos"]
    assert len(d["filas"]) == 10


def test_un_vacio_es_none_y_se_cuenta(tmp_path):
    d = om.leer(_csv(tmp_path, "2023/01/01;;411;404;;;20;42;20;40"))
    assert d["filas"][0]["conductividad_medida_4lb"] is None and d["filas"][0]["sodio_estimado_4lb"] is None
    assert d["sin_dato"]["conductividad_medida_4lb"] == 1 and d["fuera_de_formula"] == []


@pytest.mark.parametrize(
    "fila, motivo",
    [
        ("2023-01-01;409;411;404;20;41;20;42;20;40", "fecha ilegible"),
        ("2023/02/30;409;411;404;20;41;20;42;20;40", "fecha imposible"),
        ("2023/01/01;409,5;411;404;20;41;20;42;20;40", "no es un entero"),
        ("2023/01/01;-1;411;404;20;41;20;42;20;40", "fuera de rango"),
        ("2023/01/01;409;411;404;-1;41;20;42;20;40", "fuera de rango"),
        ("2023/01/01;409;411;404;20;-300;20;42;20;40", "fuera de rango"),
        ("2023/01/01;409;411;404;20;41;20;42;20", "columnas"),
        (";409;411;404;20;41;20;42;20;40", "sin fecha"),
    ],
)
def test_una_fila_fuera_de_contrato_se_rechaza(tmp_path, fila, motivo):
    with pytest.raises(OseMetropolitanoInvalido, match=motivo):
        om.leer(_csv(tmp_path, fila))


def test_columnas_distintas_fecha_repetida_y_archivo_vacio_se_rechazan(tmp_path):
    with pytest.raises(OseMetropolitanoInvalido, match="columnas inesperadas"):
        om.leer(_csv(tmp_path, BUENA, encabezado=ENCABEZADO.replace("6LB", "7LB")))
    with pytest.raises(OseMetropolitanoInvalido, match="repetida"):
        om.leer(_csv(tmp_path, BUENA, BUENA))
    with pytest.raises(OseMetropolitanoInvalido, match="sin filas"):
        om.leer(_csv(tmp_path))


def _paquete(*recursos: tuple[str, str]) -> dict:
    return {"resources": [{"name": n, "url": f"https://ejemplo.invalid/{a}", "format": "CSV"} for n, a in recursos]}


def test_el_recurso_se_elige_por_el_nombre_y_no_es_el_de_metadatos(tmp_path, monkeypatch):
    datos = ("Conductividad y concentraciones estimadas de cloruros y sodio – Sistema Metropolitano", "c.csv")
    meta = ("Metadatos de cloruros y sodio en agua potable - Sistema Metropolitano", "m.csv")
    monkeypatch.setattr(catalogo, "accion", lambda *a, **k: _paquete(meta, datos))
    monkeypatch.setattr(om.red, "bajar", lambda url, destino: url)
    assert om.descargar(tmp_path / "x.csv") == "https://ejemplo.invalid/c.csv"
    for mal in (_paquete(meta), _paquete(datos, datos)):
        monkeypatch.setattr(catalogo, "accion", lambda *a, _m=mal, **k: _m)
        with pytest.raises(OseMetropolitanoInvalido, match="se esperaba 1"):
            om.descargar(tmp_path / "x.csv")


def test_el_texto_separa_lo_medido_de_lo_estimado(capsys):
    assert om.main(["ultimo", str(RECORTE)]) == 0
    salida = capsys.readouterr().out
    assert "2026-12-23" in salida and "medida" in salida and "estimado" in salida
    assert om.main(["resumen", str(RECORTE)]) == 0
    assert "no salen de la fórmula" in capsys.readouterr().out


def test_ver_en_csv_acota_las_fechas_y_nombra_la_unidad(capsys):
    args = ["ver", str(RECORTE), "--desde", "2023-12-18", "--hasta", "2023-12-18", "--formato", "csv"]
    assert om.main(args) == 0
    io_ = capsys.readouterr()
    filas = list(csv.DictReader(io.StringIO(io_.out)))
    valores = {f["serie"]: f["valor"] for f in filas}
    assert valores["conductividad medida 4LB (µS/cm)"] == "106"
    assert valores["sodio estimado 4LB (mg/L)"] == ""
    assert "sodio negativo" in io_.err


@pytest.mark.red
def test_el_archivo_real(tmp_path):
    """Medido el 28/12/2026 con datos hasta el 23/12: la crisis de 2023 llega a 3.418 µS/cm en 6LB."""
    d = om.leer(om.descargar(tmp_path / "a.csv"))
    assert d["desde"] == date(2023, 1, 1) and len(d["filas"]) >= 1437
    crisis = next(f for f in d["filas"] if f["fecha"] == date(2023, 6, 17))
    assert crisis["conductividad_medida_6lb"] == 3418
    assert len(d["sodio_negativo"]) >= 9
