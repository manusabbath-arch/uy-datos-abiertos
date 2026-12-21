"""Tests de `uydatos.fuentes`: el manifiesto de las fuentes, sin red."""

from __future__ import annotations

from typing import Optional

import pytest

from uydatos import ancap, catalogo, fuentes
from uydatos.__main__ import LECTORES

SIN_FUENTE = {"red"}  # `red` no lee una fuente: es la única salida a internet del paquete.


def test_el_manifiesto_cubre_a_todos_los_lectores():
    """Agregar un lector a `LECTORES` sin su fila en el manifiesto se cae acá."""
    esperados = (set(LECTORES) - SIN_FUENTE) | {"rut", "semanas", "feriados"}
    faltan = sorted(esperados - set(fuentes.FUENTES))
    sobran = sorted(set(fuentes.FUENTES) - esperados)
    assert not faltan, f"lectores sin fila en el manifiesto: {faltan}"
    assert not sobran, f"filas sin lector: {sobran}"


def _recursos(modificado: str, url: Optional[str] = None) -> list[dict]:
    # El nombre del archivo no es un dato del test: es el que declara ANCAP. Con un nombre
    # inventado, `deriva` no encuentra candidato y el test mide otra cosa.
    return [
        {
            "nombre": "precios",
            "url": url or f"https://x/{ancap.NOMBRE_CSV}",
            "formato": "CSV",
            "modificado": modificado,
        }
    ]


def test_deriva_avisa_cuando_el_recurso_se_modifico(monkeypatch):
    monkeypatch.setattr(catalogo, "recursos", lambda dataset: _recursos("2026-11-01T10:00:00"))
    r = fuentes.deriva("ancap")
    assert r["movido"] is True
    assert r["detalle"][0]["modificado"] == "2026-11-01"


def test_deriva_no_avisa_cuando_el_recurso_es_el_medido(monkeypatch):
    monkeypatch.setattr(catalogo, "recursos", lambda dataset: _recursos("2026-10-12T09:00:00"))
    assert fuentes.deriva("ancap")["movido"] is False


def test_deriva_rechaza_si_hay_dos_archivos_candidatos(monkeypatch):
    dos = _recursos("2026-10-12") + _recursos("2026-10-13", f"https://x/vieja/{ancap.NOMBRE_CSV}")
    monkeypatch.setattr(catalogo, "recursos", lambda dataset: dos)
    with pytest.raises(catalogo.CatalogoInvalido, match="se esperaba 1"):
        fuentes.deriva("ancap")


def test_deriva_dice_que_una_fuente_sin_catalogo_se_mide_a_mano():
    r = fuentes.deriva("rut")
    assert r["movido"] is False
    assert "a mano" in r["motivo"]


def test_deriva_rechaza_un_lector_que_no_esta():
    with pytest.raises(KeyError, match="no está en el manifiesto"):
        fuentes.deriva("no-existe")


def test_el_estado_no_grita_por_una_fuente_que_se_publica_todos_los_dias(monkeypatch, capsys):
    """INUMET republica sus seis CSV todos los días, así que su fecha cambia siempre. Un aviso que
    grita todas las semanas se ignora, y con él las fuentes que sí importan. Medido el 17/10: el
    catálogo ya declaraba el 18/10."""

    def falsos(dataset: str) -> list[dict]:
        return _recursos("2026-10-18T09:00:00" if dataset.startswith("inumet-") else "2026-10-20T09:00:00")

    monkeypatch.setattr(catalogo, "recursos", falsos)
    assert fuentes.main(["estado"]) == 0
    lineas = {
        linea.split()[0]: linea
        for linea in capsys.readouterr().out.splitlines()
        if linea and not linea.startswith("    ")
    }
    assert "esperado" in lineas["inumet"]
    assert "SE MOVIÓ" not in lineas["inumet"]
    assert "SE MOVIÓ" in lineas["ancap"], "una fuente que no se republica sola sí tiene que avisar"


@pytest.mark.red
def test_cada_fuente_del_manifiesto_resuelve_a_un_recurso():
    """El manifiesto contra el catálogo real: cada dataset existe y cada lector con nombre de
    archivo encuentra exactamente uno. Medido el 2026-10-17."""
    for nombre, f in sorted(fuentes.FUENTES.items()):
        if not f["datasets"]:
            continue
        r = fuentes.deriva(nombre)
        assert len(r["detalle"]) == len(f["datasets"]), (nombre, r)


def test_deriva_busca_el_archivo_de_cada_dataset_por_separado(monkeypatch):
    """DIEA e INIA tienen varios datasets y un archivo distinto en cada uno."""
    from uydatos import diea_tierra, inia_grilla

    por_dataset = {
        diea_tierra.DATASET_COMPRAVENTAS: diea_tierra.NOMBRE_COMPRAVENTAS,
        diea_tierra.DATASET_ARRENDAMIENTOS: diea_tierra.NOMBRE_ARRENDAMIENTOS,
    }
    monkeypatch.setattr(
        catalogo,
        "recursos",
        lambda dataset: [
            {"nombre": "x", "url": f"https://x/{por_dataset[dataset]}", "formato": "XLSX", "modificado": "2026-01-01"}
        ],
    )
    r = fuentes.deriva("diea_tierra")
    assert [d["dataset"] for d in r["detalle"]] == list(por_dataset)
    assert fuentes.FUENTES["inia_grilla"]["recurso"] == {
        d: inia_grilla.nombre_de_archivo(v, 2025) for v, d in inia_grilla.DATASETS.items()
    }
    assert len(set(fuentes.FUENTES["inia_grilla"]["recurso"].values())) == 3  # uno distinto por variable


def test_deriva_rechaza_si_el_archivo_de_un_dataset_es_el_de_otro(monkeypatch):
    from uydatos import diea_tierra

    monkeypatch.setattr(
        catalogo,
        "recursos",
        lambda dataset: [
            {
                "nombre": "x",
                "url": f"https://x/{diea_tierra.NOMBRE_ARRENDAMIENTOS}",
                "formato": "XLSX",
                "modificado": "2026-01-01",
            }
        ],
    )
    with pytest.raises(catalogo.CatalogoInvalido, match="compraventas-por-semestre"):
        fuentes.deriva("diea_tierra")


# --- `python -m uydatos.fuentes licencias`: si el catálogo cambió proveedor o licencia --------------

ODC = {"proveedor": "ANCAP", "licencia": "odc-uy", "licencia_url": "https://ejemplo.invalid/l.pdf"}


def _catalogo_fijo(monkeypatch, por_dataset=None):
    pedidos = []

    def origen(dataset, **_):
        pedidos.append(dataset)
        return dict((por_dataset or {}).get(dataset, ODC))

    monkeypatch.setattr(fuentes.catalogo, "origen", origen)
    return pedidos


def test_licencias_lee_cada_dataset_declarado_del_catalogo(monkeypatch):
    pedidos = _catalogo_fijo(monkeypatch)
    hoy = fuentes.licencias()
    declarados = sorted({(n, d) for n, f in fuentes.FUENTES.items() for d in f["datasets"]})
    assert sorted(pedidos) == sorted(d for _, d in declarados)
    assert [(r["lector"], r["dataset"]) for r in hoy] == declarados
    assert hoy[0] == {"lector": declarados[0][0], "dataset": declarados[0][1], **ODC}


def test_licencias_compara_contra_la_linea_de_base():
    base = [{"lector": "ancap", "dataset": "a", **ODC}, {"lector": "ursea", "dataset": "b", **ODC}]
    hoy = [
        {"lector": "ancap", "dataset": "a", **ODC},
        {"lector": "ursea", "dataset": "b", **ODC, "licencia": "cc-by"},
        {"lector": "inia", "dataset": "c", **ODC},
    ]
    cambios = fuentes.cambios_de_licencia(base, hoy)
    assert cambios == [
        {"lector": "inia", "dataset": "c", "campo": "dataset", "antes": None, "ahora": "nuevo"},
        {"lector": "ursea", "dataset": "b", "campo": "licencia", "antes": "odc-uy", "ahora": "cc-by"},
    ]


def test_licencias_avisa_un_dataset_que_ya_no_se_lee():
    base = [{"lector": "ancap", "dataset": "a", **ODC}]
    assert fuentes.cambios_de_licencia(base, []) == [
        {"lector": "ancap", "dataset": "a", "campo": "dataset", "antes": "medido", "ahora": None}
    ]


def test_el_comando_licencias_marca_el_cambio_y_sale_cero(monkeypatch, tmp_path, capsys):
    """Es un aviso, como `estado`: sale 0 aunque algo cambie, para no romper el informe de los lunes."""
    import json

    _catalogo_fijo(monkeypatch, {"ancap-precio-combustible-pe": {**ODC, "licencia": "cc-by"}})
    base = tmp_path / "licencias.json"
    base.write_text(json.dumps({"fecha": "2026-12-21", "licencias": fuentes.licencias()}), encoding="utf-8")
    monkeypatch.setattr(
        fuentes.catalogo,
        "origen",
        lambda d, **_: {**ODC, "licencia": "otra"} if d == "ancap-precio-combustible-pe" else dict(ODC),
    )
    assert fuentes.main(["licencias", "--baseline", str(base)]) == 0
    salida = capsys.readouterr().out
    assert "ancap  ancap-precio-combustible-pe  licencia: cc-by → otra" in salida
    assert "1 cambio" in salida


def test_el_comando_licencias_escribe_la_linea_de_base(monkeypatch, tmp_path, capsys):
    import json

    _catalogo_fijo(monkeypatch)
    salida = tmp_path / "hoy.json"
    assert fuentes.main(["licencias", "--salida", str(salida)]) == 0
    cuerpo = json.loads(salida.read_text(encoding="utf-8"))
    assert cuerpo["licencias"] == fuentes.licencias() and len(cuerpo["fecha"]) == 10
    assert "sin cambios" not in capsys.readouterr().out


def test_licencias_no_corta_por_un_dataset_que_no_responde(monkeypatch, capsys):
    def origen(dataset, **_):
        if dataset == "ancap-precio-combustible-pe":
            raise OSError("sin conexión")
        return dict(ODC)

    monkeypatch.setattr(fuentes.catalogo, "origen", origen)
    hoy = fuentes.licencias()
    caido = [r for r in hoy if r["dataset"] == "ancap-precio-combustible-pe"]
    assert caido == [{"lector": "ancap", "dataset": "ancap-precio-combustible-pe", "error": "OSError: sin conexión"}]
    base = [{"lector": r["lector"], "dataset": r["dataset"], **ODC} for r in hoy]
    assert fuentes.cambios_de_licencia(base, hoy) == []
