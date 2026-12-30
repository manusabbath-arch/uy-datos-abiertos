from __future__ import annotations

import runpy
from datetime import date
from pathlib import Path

from uydatos import catalogo, ose


def test_origen_optativo_no_cambia_el_sello_anterior(monkeypatch):
    monkeypatch.setattr(catalogo, "_pedir_json", lambda *_: {"success": True, "result": {"license_id": "dag-uy"}})
    anterior = catalogo.origen(ose.DATASET, base=ose.ACCIONES)
    assert set(anterior) == {"licencia", "licencia_url", "proveedor"}
    con = catalogo.origen(ose.DATASET, base=ose.ACCIONES, con_evidencia=True)
    assert con == {
        **anterior,
        "fecha_revision": date.today().isoformat(),
        "evidencia": ose.ACCIONES + "package_show?id=calidad-de-agua",
    }


def test_fichas_con_evidencia_por_conjunto():
    fichas = Path(__file__).resolve().parents[1] / "docs" / "fichas"
    assert "datos.ose.com.uy/api/3/action/package_show?id=calidad-de-agua" in (fichas / "ose.md").read_text("utf8")
    grilla = (fichas / "inia_grilla.md").read_text("utf8")
    for variable in ("anr", "ibh", "pad"):
        assert f"package_show?id=inia-{variable}-por-grilla" in grilla
    inac = (fichas / "inac_hacienda.md").read_text("utf8")
    assert "permiso expreso por escrito" in inac and "Motivo" in inac


def test_dos_recursos_del_mismo_conjunto_y_una_fila_antigua():
    from uydatos import fuentes

    script = Path(__file__).resolve().parents[1] / "scripts" / "generar_fichas.py"
    ficha = runpy.run_path(str(script))["_ficha"]
    base = {"dataset": "serie", "proveedor": "prueba", "licencia": None}
    filas = [
        base,
        dict(base, recurso="a.csv", motivo_sin_licencia="Sin declaración"),
        dict(base, recurso="b.csv", licencia="dag-uy"),
    ]
    texto = ficha("ose", fuentes.FUENTES["ose"], None, {}, {}, {"ose": filas}, "2026-01-01")
    assert "| `serie` | prueba | no declara |" in texto
    assert "`a.csv`: Motivo: Sin declaración" in texto
    assert "`b.csv` | prueba | dag-uy |" in texto
