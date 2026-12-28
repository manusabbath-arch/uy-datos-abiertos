"""La nota de origen de los lectores que bajan de un CKAN: cada uno dice de qué dataset sale su
licencia (`origen()`) y su `sello()` la lleva cuando se la pasan. Sin red.

Medido el 2026-12-18: el catálogo nacional declara `odc-uy`, el CKAN de OSE `dag-uy`, y
`intendencia-montevideo-espacios-culturales` no declara licencia. Por eso se lee y no se supone.
"""

from __future__ import annotations

import importlib

import pytest

from uydatos import catalogo, diea_tierra, inia_grilla, inumet, niveles_im, ose, ose_consumo, parlamento, ursea

URL = "https://ejemplo.invalid/copia.csv"
ORIGEN = {"proveedor": "OSE", "licencia": "dag-uy", "licencia_url": "https://ejemplo.invalid/licencia.pdf"}

# lector, argumentos de `sello` (con RUTA donde va la copia), si `sello` acepta `url`,
# argumentos de `origen`, dataset esperado, CKAN esperado
CASOS = [
    ("ose", ("bacteriologica", "RUTA"), False, (), ose.DATASET, ose.ACCIONES),
    ("ose_reservas", ("datos", "RUTA"), True, (), None, catalogo.ACCIONES),
    ("ose_consumo", ("consumo", "RUTA"), True, ("consumo",), ose_consumo.DATASETS["consumo"], ose_consumo.ACCIONES),
    ("espacios_culturales", ("RUTA",), False, (), None, catalogo.ACCIONES),
    ("efluentes_im", ("RUTA",), True, (), None, catalogo.ACCIONES),
    ("lluvia_montevideo", ("metadatos", "RUTA"), True, (), None, catalogo.ACCIONES),
    ("playas_montevideo", ("datos", "RUTA"), True, (), None, catalogo.ACCIONES),
    ("residuos_playas_im", ("datos", "RUTA"), True, (), None, catalogo.ACCIONES),
    ("aliviaderos", ("periodo", "RUTA"), True, (), None, niveles_im.ACCIONES),
    ("limnigrafos", ("periodo", "RUTA"), True, (), None, niveles_im.ACCIONES),
    ("tanques_im", ("periodo", "RUTA"), True, (), None, niveles_im.ACCIONES),
    (
        "diea_tierra",
        ("RUTA", "compraventas"),
        True,
        ("compraventas",),
        diea_tierra.DATASET_COMPRAVENTAS,
        catalogo.ACCIONES,
    ),
    ("inia_grilla", ("RUTA", "ibh", 2024), False, ("ibh",), inia_grilla.DATASETS["ibh"], catalogo.ACCIONES),
    # T2b: lectores del catálogo nacional que no tenían `sello()` propio.
    ("ancap", ("RUTA",), True, (), None, catalogo.ACCIONES),
    ("ancap_ventas", ("RUTA",), True, (), None, catalogo.ACCIONES),
    ("ancap_gas", ("RUTA",), True, (), None, catalogo.ACCIONES),
    ("compras", ("RUTA",), True, (), None, catalogo.ACCIONES),
    ("inia", ("RUTA",), True, (), None, catalogo.ACCIONES),
    ("sanciones", ("RUTA",), True, (), None, catalogo.ACCIONES),
    ("ursea_sanciones", ("RUTA",), True, (), None, catalogo.ACCIONES),
    (
        "elecciones",
        ("RUTA", "balotaje-2024"),
        True,
        ("balotaje-2024",),
        "corte-electoral-balotaje_2024",
        catalogo.ACCIONES,
    ),
    (
        "inumet",
        ("RUTA", "temperatura"),
        True,
        ("temperatura",),
        inumet.DATASETS["temperatura"][0],
        catalogo.ACCIONES,
    ),
    ("parlamento", ("RUTA", "leyes"), True, ("leyes",), parlamento.DATASETS["leyes"], catalogo.ACCIONES),
    ("ursea", ("RUTA", "ex_planta"), True, ("ex_planta",), ursea.ARCHIVOS["ex_planta"][0], catalogo.ACCIONES),
    ("mides", ("RUTA",), True, ("10745",), "mides-indicador-10745", catalogo.ACCIONES),
    # T2c: dos lectores de la Intendencia que entraron desde main después de T2.
    ("polen", ("RUTA",), True, (), None, catalogo.ACCIONES),
    ("arroyos_montevideo", ("RUTA",), True, (), None, catalogo.ACCIONES),
    ("ciclovia", ("RUTA",), True, (), None, catalogo.ACCIONES),
    ("ose_metropolitano", ("RUTA",), True, (), None, catalogo.ACCIONES),
]
IDS = [c[0] for c in CASOS]


def _sellar(lector, args, con_url, tmp_path, monkeypatch, **extra):
    modulo = importlib.import_module(f"uydatos.{lector}")
    ruta = tmp_path / "copia.csv"
    ruta.write_bytes(b"a;b\n1;2\n")
    # Los dos que no aceptan `url` la resuelven en su CKAN: acá no se sale a la red.
    monkeypatch.setattr(ose, "recursos_vigentes", lambda: {})
    monkeypatch.setattr("uydatos.espacios_culturales.recurso_vigente", lambda: {"url": URL})
    if con_url:
        extra["url"] = URL
    return modulo.sello(*[ruta if a == "RUTA" else a for a in args], **extra)


@pytest.mark.parametrize("lector, args, con_url, _o, _d, _b", CASOS, ids=IDS)
def test_el_sello_lleva_el_origen_que_le_pasan(lector, args, con_url, _o, _d, _b, tmp_path, monkeypatch):
    s = _sellar(lector, args, con_url, tmp_path, monkeypatch, origen=ORIGEN)
    assert {k: s[k] for k in ORIGEN} == ORIGEN
    assert len(s["sha256"]) == 64


@pytest.mark.parametrize("lector, args, con_url, _o, _d, _b", CASOS, ids=IDS)
def test_sin_origen_el_sello_sigue_igual_y_no_supone_licencia(lector, args, con_url, _o, _d, _b, tmp_path, monkeypatch):
    """El comportamiento de antes: mismo sello, sin salir a la red por la licencia."""
    monkeypatch.setattr(catalogo, "origen", lambda *a, **k: pytest.fail("sello() no consulta la licencia solo"))
    s = _sellar(lector, args, con_url, tmp_path, monkeypatch)
    assert s["proveedor"] is None and s["licencia"] is None and s["licencia_url"] is None
    assert s["bytes"] == 8 and len(s["sha256"]) == 64


@pytest.mark.parametrize("lector, _a, _u, args_origen, dataset, base", CASOS, ids=IDS)
def test_origen_pregunta_por_el_dataset_del_lector_en_su_ckan(lector, _a, _u, args_origen, dataset, base, monkeypatch):
    modulo = importlib.import_module(f"uydatos.{lector}")
    pedidos = []

    def origen(dataset, *, base=catalogo.ACCIONES):
        pedidos.append((dataset, base))
        return dict(ORIGEN)

    monkeypatch.setattr(catalogo, "origen", origen)
    assert modulo.origen(*args_origen) == ORIGEN
    assert pedidos == [(dataset or modulo.DATASET, base)]


def test_un_origen_con_una_clave_de_mas_se_rechaza(tmp_path):
    """Un origen mal armado no se copia al sello en silencio."""
    ruta = tmp_path / "copia.csv"
    ruta.write_bytes(b"1")
    with pytest.raises(TypeError):
        ose_consumo.sello("consumo", ruta, url=URL, origen={**ORIGEN, "licensia": "x"})


def test_el_origen_de_los_metadatos_es_el_de_su_dataset(monkeypatch):
    monkeypatch.setattr(catalogo, "origen", lambda dataset, *, base: {"dataset": dataset})
    assert ose_consumo.origen("agua_metadatos") == {"dataset": ose_consumo.DATASETS["agua"]}


def test_una_clave_que_no_existe_se_rechaza_antes_de_salir_a_la_red(monkeypatch):
    monkeypatch.setattr(catalogo, "origen", lambda *a, **k: pytest.fail("no debía salir a la red"))
    with pytest.raises(ose_consumo.OseConsumoInvalido, match="clave desconocida"):
        ose_consumo.origen("gas")
    with pytest.raises(diea_tierra.TierraInvalido):
        diea_tierra.origen("alquileres")
    with pytest.raises(inia_grilla.GrillaInvalida):
        inia_grilla.origen("xyz")


def test_ursea_lee_la_licencia_del_dataset_de_ancap(monkeypatch):
    """S2: la licencia es por dataset, no por lector: el ex planta de `ursea` lo publica ANCAP."""
    monkeypatch.setattr(catalogo, "origen", lambda dataset, *, base=catalogo.ACCIONES: {"dataset": dataset})
    assert ursea.origen("ex_planta") == {"dataset": "ancap-precio-combustible-ex-planta"}
    assert ursea.origen("ppi") == {"dataset": "ursea-ppi_vs_pe_v2"}


@pytest.mark.parametrize(
    "lector, clave",
    [("elecciones", "internas-1999"), ("inumet", "granizo"), ("parlamento", "votaciones"), ("ursea", "gas")],
)
def test_una_clave_desconocida_se_rechaza_en_origen_y_en_sello(lector, clave, tmp_path, monkeypatch):
    modulo = importlib.import_module(f"uydatos.{lector}")
    monkeypatch.setattr(catalogo, "origen", lambda *a, **k: pytest.fail("no debía salir a la red"))
    ruta = tmp_path / "copia.csv"
    ruta.write_bytes(b"1")
    with pytest.raises(modulo.DatosInvalidos):
        modulo.origen(clave)
    with pytest.raises(modulo.DatosInvalidos):
        modulo.sello(ruta, clave)


@pytest.mark.parametrize(
    "lector, args, dataset",
    [
        ("senaclaft_pep", (), "senaclaft-personas_expuestas_politicamente"),
        ("rupe", (2025,), "arce-registro-unico-de-proveedores-del-estado-rupe-2025"),
    ],
)
def test_los_lectores_de_datastore_dicen_el_origen_de_lo_que_consultan(lector, args, dataset, monkeypatch):
    """No bajan una copia, así que no tienen sello de archivo; el origen sí se puede citar."""
    modulo = importlib.import_module(f"uydatos.{lector}")
    monkeypatch.setattr(catalogo, "origen", lambda d, *, base=catalogo.ACCIONES: {"dataset": d, "base": base})
    assert modulo.origen(*args) == {"dataset": dataset, "base": catalogo.ACCIONES}
