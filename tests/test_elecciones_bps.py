"""Las Elecciones BPS 2026 en `uydatos.elecciones`: una tabla ancha por orden, con una columna por hoja.

Medido el 28/12/2026 (ver `docs/2026-12-28-elecciones-bps.md`). Los recortes de `tests/fixtures/` son filas reales.
"""

from __future__ import annotations

import csv
import io
from pathlib import Path

import pytest

from uydatos import catalogo, elecciones
from uydatos.elecciones import EleccionesInvalido, leer_mesas_bps, leer_orden_bps, resumen_bps

PASIVOS = Path(__file__).parent / "fixtures" / "elecciones_bps_pasivos_recorte.csv"
COMUNES = "Departamento,CRV,Series,TotalHabilitados,TotalVotosNoObservados,TotalAnulados,TotalEnBlanco"


def _csv(d: Path, *filas: str, columnas: str = f"{COMUNES},HOJA_1,HOJA_2,HOJA_5") -> Path:
    p = d / "orden.csv"
    p.write_text("\n".join([columnas, *filas]) + "\n", encoding="utf-8")
    return p


def test_una_fila_por_mesa_y_hoja_con_la_forma_del_desglose():
    filas = leer_orden_bps(PASIVOS, "pasivos")
    primeras = [f for f in filas if (f["codigo_departamento"], f["crv"]) == ("MO", 1110)]
    assert [(f["hoja"], f["votos"]) for f in primeras] == [("1", 30), ("2", 5), ("5", 23)]
    assert {f["nivel"] for f in filas} == {"bps-pasivos"}
    assert primeras[0]["departamento"] == "MONTEVIDEO" and primeras[0]["clase"] == "hoja"
    assert primeras[0]["lema"] == "" and primeras[0]["municipio"] is None


def test_la_mesa_9000_es_de_observados_y_la_comun_no():
    mesas = {(m["codigo_departamento"], m["crv"]): m for m in leer_mesas_bps(PASIVOS, "pasivos")}
    assert mesas[("MO", 9014)]["tipo"] == "observados" and mesas[("MO", 9014)]["series"] == []
    assert mesas[("MO", 1110)]["tipo"] == "comun" and mesas[("MO", 1110)]["series"] == ["BDG", "BDH"]


@pytest.mark.parametrize("series", ['"BDG,BDH"', "BDG BDH", '"BDG, BDH"'])
def test_las_series_se_separan_con_coma_o_con_espacio(tmp_path, series):
    """El metadato dice espacio; el archivo real trae coma."""
    (m,) = leer_mesas_bps(_csv(tmp_path, f"MO,1110,{series},84,71,4,9,30,5,23"), "pasivos")
    assert m["series"] == ["BDG", "BDH"]


@pytest.mark.parametrize(
    "fila, motivo",
    [
        ("MO,1110,BDG,84,71,4,9,30,5,24", "no cierra"),
        ("MO,1110,BDG,84,71,4,9,30,5,", "vacío"),
        ("MO,1110,BDG,84,71,4,9,30,-5,33", "negativo"),
        ("MO,9014,BDG,84,71,4,9,30,5,23", "observados"),
        ("MO,1110,OBSERVADOS,0,71,4,9,30,5,23", "observados"),
        ("MO,9014,OBSERVADOS,84,71,4,9,30,5,23", "habilitados"),
        ("XX,1110,BDG,84,71,4,9,30,5,23", "19 códigos"),
    ],
)
def test_una_fila_fuera_de_contrato_se_rechaza_con_el_motivo(tmp_path, fila, motivo):
    with pytest.raises(EleccionesInvalido, match=motivo):
        leer_mesas_bps(_csv(tmp_path, fila), "pasivos")


def test_una_mesa_repetida_se_rechaza(tmp_path):
    fila = "MO,1110,BDG,84,71,4,9,30,5,23"
    with pytest.raises(EleccionesInvalido, match="repetida"):
        leer_mesas_bps(_csv(tmp_path, fila, fila), "pasivos")


@pytest.mark.parametrize(
    "columnas, motivo",
    [
        (f"{COMUNES},HOJA_1,HOJA_2,OTRA", "columnas"),
        (f"{COMUNES},HOJA_1,HOJA_1,HOJA_5", "repetidas"),
        (f"{COMUNES.replace('CRV', 'Mesa')},HOJA_1,HOJA_2,HOJA_5", "columnas"),
    ],
)
def test_una_columna_que_no_es_comun_ni_hoja_rechaza_el_archivo(tmp_path, columnas, motivo):
    with pytest.raises(EleccionesInvalido, match=motivo):
        leer_mesas_bps(_csv(tmp_path, "MO,1110,BDG,84,71,4,9,30,5,23", columnas=columnas), "pasivos")


def test_una_hoja_nueva_se_acepta(tmp_path):
    """Las hojas cambian de una elección a otra: no son parte del contrato."""
    p = _csv(tmp_path, "MO,1,AAA,84,71,4,9,58", columnas=f"{COMUNES},HOJA_77")
    assert leer_orden_bps(p, "pasivos")[0]["hoja"] == "77"


def test_el_archivo_de_un_orden_no_se_lee_como_otro():
    """El archivo no dice su orden: lo delatan las hojas medidas en 2026."""
    with pytest.raises(EleccionesInvalido, match="pasivos"):
        leer_orden_bps(PASIVOS, "activos")
    with pytest.raises(EleccionesInvalido, match="orden"):
        leer_orden_bps(PASIVOS, "rentistas")


def test_la_participacion_no_cuenta_los_circuitos_de_observados(tmp_path):
    p = _csv(tmp_path, "MO,1110,BDG,100,71,4,9,30,5,23", "MO,9014,OBSERVADOS,0,10,0,0,10,0,0")
    r = resumen_bps(leer_mesas_bps(p, "pasivos"))
    assert r["participacion_sin_observados_pct"] == 71.0
    assert r["escrutados_en_mesas_de_observados"] == 10
    assert r["hojas"] == {"1": 40, "2": 5, "5": 23}  # el definitivo suma las dos


def test_el_resumen_por_departamento_y_el_que_no_esta():
    mesas = leer_mesas_bps(PASIVOS, "pasivos")
    assert resumen_bps(mesas, "Salto")["mesas"] == sum(m["departamento"] == "SALTO" for m in mesas) > 0
    with pytest.raises(EleccionesInvalido, match="sin mesas"):
        resumen_bps(mesas, "Narnia")


def test_no_se_suman_ordenes_distintos():
    """La misma mesa está en los tres órdenes con otro padrón: sumar habilitados no da nada."""
    mesas = leer_mesas_bps(PASIVOS, "pasivos")
    with pytest.raises(EleccionesInvalido, match="un solo orden"):
        resumen_bps([*mesas, {**mesas[0], "orden": "empresas"}])


def test_el_plan_circuital_dice_el_orden(tmp_path):
    p = tmp_path / "plan.csv"
    p.write_text(
        "Departamento,NroCircuito,Orden,Serie,Desde,Hasta,Localidad,Local ,Accesibilidad,TipoCircuito\n"
        "MO,1110,PASIVOS,BDG,1,300,MONTEVIDEO,ESCUELA 1,S,U\n",
        encoding="utf-8",
    )
    assert elecciones.leer_plan(p)[0]["orden"] == "pasivos"
    p.write_text(p.read_text(encoding="utf-8").replace("PASIVOS", "OTROS"), encoding="utf-8")
    with pytest.raises(EleccionesInvalido, match="orden"):
        elecciones.leer_plan(p)


def test_descargar_elige_el_orden_por_el_nombre_del_archivo(tmp_path, monkeypatch):
    base = "https://ejemplo.invalid/download/"
    nombres = ["resultado-sobre-activos.csv", "resultado-sobre-pasivos.csv", "integrantes-de-hojas-de-votacion.csv"]
    monkeypatch.setattr(catalogo, "recursos", lambda d: [{"formato": "CSV", "url": base + n} for n in nombres])
    monkeypatch.setattr(elecciones.red, "bajar", lambda url, destino: url)
    assert elecciones.descargar("bps-2026", "pasivos", tmp_path / "p.csv") == base + nombres[1]
    with pytest.raises(EleccionesInvalido, match="integrantes"):
        elecciones.descargar("bps-2026", "integrantes", tmp_path / "i.csv")


def test_la_orden_bps_en_texto_y_en_csv(capsys):
    assert elecciones.main(["bps", str(PASIVOS), "pasivos", "--departamento", "Salto"]) == 0
    assert "hoja 1:" in capsys.readouterr().out
    assert elecciones.main(["bps", str(PASIVOS), "pasivos", "--formato", "csv"]) == 0
    filas = list(csv.DictReader(io.StringIO(capsys.readouterr().out)))
    assert set(filas[0]) == {"orden", "departamento", "hoja", "votos"}
    assert sum(int(f["votos"]) for f in filas) == sum(f["votos"] for f in leer_orden_bps(PASIVOS, "pasivos"))


@pytest.mark.red
@pytest.mark.parametrize(
    "orden, mesas, observados, habilitados, hojas",
    [
        ("activos", 3393, 59, 1173398, {"11": 377996, "15": 460974}),
        ("pasivos", 1925, 19, 606619, {"1": 145522, "2": 21133, "5": 143924}),
        ("empresas", 1044, 19, 239399, {"21": 41815, "25": 82270, "27": 24202, "30": 17183}),
    ],
)
def test_el_archivo_real(orden, mesas, observados, habilitados, hojas, tmp_path):
    """Medido el 28/12/2026. Es una elección cerrada: si cambia, la Corte republicó el archivo."""
    r = resumen_bps(leer_mesas_bps(elecciones.descargar("bps-2026", orden, tmp_path / "o.csv"), orden))
    assert (r["mesas"], r["mesas_de_observados"], r["habilitados"], r["hojas"]) == (
        mesas,
        observados,
        habilitados,
        hojas,
    )
