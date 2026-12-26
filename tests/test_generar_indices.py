"""`scripts/generar_indices.py`: las series del INE que publica la calculadora de ajuste paramétrico.

Sin red: `descargar` se reemplaza por una copia de los fixtures reales de cada lector.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import zipfile
from decimal import Decimal
from pathlib import Path

import pytest

pytest.importorskip("openpyxl")
pytest.importorskip("xlrd")

from uydatos import ine_icc, ine_ims, ine_ipc, procedencia, red  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
FIXTURES = RAIZ / "tests" / "fixtures"
PLANILLAS = {
    ine_ipc: FIXTURES / "ine_ipc_2022-2026.xlsx",
    ine_ims: FIXTURES / "ine_ims_base_2008.xls",
    ine_icc: FIXTURES / "ine_icc_base_2023.xlsx",
}
SERIES = {"ipc", "ims", "iccv", "iccv_pu"}


def _cargar():
    spec = importlib.util.spec_from_file_location("generar_indices", RAIZ / "scripts" / "generar_indices.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


@pytest.fixture
def generar(monkeypatch):
    for lector, planilla in PLANILLAS.items():
        monkeypatch.setattr(lector, "descargar", lambda destino, p=planilla: Path(shutil.copy(p, destino)))
    return _cargar()


def test_publica_las_cuatro_series_con_los_valores_del_lector(generar, tmp_path):
    datos = generar.generar(tmp_path)
    assert set(datos["series"]) == SERIES
    assert all(s["disponible"] for s in datos["series"].values())
    for clave, indice in {
        "ipc": ine_ipc.leer(PLANILLAS[ine_ipc])["indice"],
        "ims": ine_ims.leer(PLANILLAS[ine_ims])["indice"],
        "iccv": ine_icc.leer(PLANILLAS[ine_icc])["series"]["iccv"],
        "iccv_pu": ine_icc.leer(PLANILLAS[ine_icc])["series"]["iccv_pu"],
    }.items():
        valores = datos["series"][clave]["valores"]
        assert {m: float(v) for m, v in valores.items()} == indice
        # Texto decimal llano: el navegador lo lee sin flotantes ni notación científica.
        assert all("e" not in v.lower() and Decimal(v) > 0 for v in valores.values())


def test_cada_serie_lleva_su_origen(generar, tmp_path):
    datos = generar.generar(tmp_path)
    ims = datos["series"]["ims"]
    assert ims["sha256"] == procedencia.sha256(PLANILLAS[ine_ims])
    assert ims["url"] == ine_ims.URL
    assert ims["base"] == ine_ims.BASE
    assert ims["bajado"].endswith("+00:00")
    assert "general" in ims["nombre"], "el IMS general no se confunde con el del sector privado"


def test_los_meses_corregidos_del_iccv_llevan_su_nota_solo_en_la_serie_larga(generar, tmp_path):
    series = generar.generar(tmp_path)["series"]
    corregidos = ine_icc.leer(PLANILLAS[ine_icc])["corregidos"]
    assert corregidos and series["iccv_pu"]["notas"] == corregidos
    assert series["iccv"]["notas"] == {}


@pytest.mark.parametrize(
    "falla", [red.ErrorDeRed("sin respuesta"), ine_ims.ImsInvalido("otra base")], ids=["red", "rechazo"]
)
def test_una_fuente_que_falla_no_se_lleva_las_otras(generar, monkeypatch, tmp_path, falla):
    def falla_al_bajar(destino):
        raise falla

    monkeypatch.setattr(ine_ims, "descargar", falla_al_bajar)
    series = generar.generar(tmp_path)["series"]
    assert series["ims"]["disponible"] is False
    assert series["ims"]["motivo"] == str(falla)
    assert "valores" not in series["ims"]
    assert all(series[c]["disponible"] for c in SERIES - {"ims"})


def test_una_planilla_con_el_xml_roto_no_corta_la_publicacion(generar, monkeypatch, tmp_path):
    def baja_rota(destino):
        with zipfile.ZipFile(PLANILLAS[ine_ipc]) as z, zipfile.ZipFile(destino, "w") as salida:
            for nombre in z.namelist():
                es_hoja = nombre.startswith("xl/worksheets/sheet")
                salida.writestr(nombre, b"<worksheet><sheetData>" if es_hoja else z.read(nombre))
        return Path(destino)

    monkeypatch.setattr(ine_ipc, "descargar", baja_rota)
    series = generar.generar(tmp_path)["series"]
    assert series["ipc"]["disponible"] is False
    assert "roto" in series["ipc"]["motivo"]
    assert all(series[c]["disponible"] for c in SERIES - {"ipc"})


def test_main_escribe_el_json_y_avisa_lo_que_falto(generar, monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(ine_ipc, "descargar", lambda destino: (_ for _ in ()).throw(red.ErrorDeRed("caída")))
    salida = tmp_path / "datos" / "indices.json"
    assert generar.main(["--salida", str(salida)]) == 0
    assert json.loads(salida.read_text(encoding="utf-8"))["series"]["ims"]["disponible"]
    texto = capsys.readouterr().out
    assert "caída" in texto and "no disponible" in texto


def test_los_indices_generados_no_se_versionan():
    if shutil.which("git") is None or not (RAIZ / ".git").exists():
        pytest.skip("sin git")
    r = subprocess.run(["git", "check-ignore", "-q", "docs/datos/indices.json"], cwd=RAIZ)
    assert r.returncode == 0
