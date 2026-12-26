"""Todo lector numérico cierra con el sello de procedencia (`CONTRIBUTING.md`, regla 3)."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from uydatos import (
    anep_egresos,
    bps_valores,
    dgi_vencimientos,
    diea_tierra,
    dinagua,
    impo_valores,
    inac_hacienda,
    inale_leche,
    ine_ech,
    ine_icc,
    ine_ims,
    ine_ipc,
    inia_grilla,
    inumet_avisos,
    mef_deuda,
    ose_consumo,
)

F = Path(__file__).parent / "fixtures"
URL_OSE_CONSUMO = (
    "https://datos.ose.com.uy/dataset/20cf176a-2a6e-40e7-a7fe-4c81cfb9364a/"
    "resource/cd05c929-0d1c-4e49-9dd3-ef6ffbc6431b/download/consumos_m3_departamento.csv"
)

CASOS = [
    (
        lambda r: dinagua.sello(r, url=dinagua.URL_DATOS, filas=29),
        "dinagua_datos.json",
        "DINAGUA",
        dinagua.URL_DATOS,
        29,
    ),
    (lambda r: inumet_avisos.sello(r, filas=1), "inumet_avisos.json", "INUMET", inumet_avisos.URL, 1),
    (lambda r: impo_valores.sello(r), "impo_valores.html", "IMPO", impo_valores.URL, None),
    (lambda r: ine_ipc.sello(r, filas=59), "ine_ipc_2022-2026.xlsx", "INE, IPC", ine_ipc.URL, 59),
    (lambda r: ine_ech.sello(r, filas=452), "ine_ech0013.xlsx", "INE, Tasa de desempleo", ine_ech.URL, 452),
    (lambda r: ine_ims.sello(r), "ine_ims_base_2008.xls", "Índice Medio de Salarios", ine_ims.URL, None),
    (lambda r: ine_icc.sello(r), "ine_icc_base_2023.xlsx", "Costo de la Construcción", ine_icc.URL, None),
    (lambda r: dgi_vencimientos.sello(r), "dgi_vencimientos.html", "DGI", dgi_vencimientos.URL, None),
    (lambda r: bps_valores.sello(r, 21), "bps_21_todos.html", "Salario mínimo nacional", bps_valores.URL, None),
    (
        lambda r: diea_tierra.sello(r, "arrendamientos"),
        "diea_arrendamientos_por_departamento.xlsx",
        "arrendamientos",
        diea_tierra.URL_ARRENDAMIENTOS,
        None,
    ),
    (lambda r: inia_grilla.sello(r, "ibh", 2025), "inia_gras_ibh2025_recorte.csv", "IBH 2025", None, None),
    (lambda r: inale_leche.sello(r), "inale_remision_a_planta.xls", "INALE", None, None),
    (lambda r: inac_hacienda.sello(r), "inac_serie_mensual_hacienda.xlsx", "INAC", None, None),
    (lambda r: mef_deuda.sello(r), "mef_deuda_niveles_2026_trim3.xlsx", "MEF", None, None),
    (
        lambda r: anep_egresos.sello(r, filas=231),
        "anep_egresos_indi1.xlsx",
        "ANEP",
        anep_egresos.URLS["primaria_6to"],
        231,
    ),
    (
        lambda r: ose_consumo.sello("consumo", r, filas=41, url=URL_OSE_CONSUMO),
        "ose_consumos_m3_departamento.csv",
        "OSE",
        URL_OSE_CONSUMO,
        41,
    ),
]


@pytest.mark.parametrize("hacer, archivo, fuente, url, filas", CASOS, ids=[c[1] for c in CASOS])
def test_el_sello_dice_de_donde_sale_el_numero(hacer, archivo, fuente, url, filas):
    ruta = F / archivo
    s = hacer(ruta)
    assert fuente in s["fuente"]
    assert s["sha256"] == hashlib.sha256(ruta.read_bytes()).hexdigest()
    assert (s["url"], s["filas"], s["bytes"]) == (url, filas, ruta.stat().st_size)
    assert s["bajado"]


def test_sellar_un_archivo_que_no_existe_se_rechaza(tmp_path):
    with pytest.raises(FileNotFoundError):
        impo_valores.sello(tmp_path / "no_esta.html")
