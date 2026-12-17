"""Tests del lector de consumo y conexiones de OSE, sin red (salvo el marcado `red`)."""

from __future__ import annotations

import hashlib
from datetime import date
from pathlib import Path

import pytest

from uydatos import catalogo, red
from uydatos import ose_consumo as oc
from uydatos.ose_consumo import OseConsumoInvalido

F = Path(__file__).parent / "fixtures"
CONSUMO = F / "ose_consumos_m3_departamento.csv"
AGUA = F / "ose_conexiones_uh_agua.csv"
SANEAMIENTO = F / "ose_conexiones_uh_saneamiento.csv"
MD_CONSUMO = F / "ose_metadatos_consumos_m3_departamento.csv"
MD_AGUA = F / "ose_metadatos_conexiones_agua.csv"
MD_SANEAMIENTO = F / "ose_metadatos_conexiones_saneamiento.csv"


def _copia(tmp_path, ruta: Path, viejo: bytes, nuevo: bytes, nombre: str = "copia.csv") -> Path:
    datos = ruta.read_bytes()
    assert viejo in datos, f"la fixture no trae {viejo!r}"
    p = tmp_path / nombre
    p.write_bytes(datos.replace(viejo, nuevo, 1))
    return p


def _con_filas(tmp_path, ruta: Path, encabezado: bytes, *filas: bytes, nombre: str = "copia.csv") -> Path:
    p = tmp_path / nombre
    p.write_bytes(b"\r\n".join([encabezado, *filas]) + b"\r\n")
    return p


# --------------------------------------------------------------------------- lectura real recortada


def test_lee_consumo_con_muestras_reales_de_2017_2019_y_ultimo_mes():
    filas = oc.leer_consumo(CONSUMO)
    assert list(filas[0]) == ["mes", "departamento", "tarifa", "consumo_m3"]
    por_clave = {(f["mes"], f["departamento"], f["tarifa"]): f["consumo_m3"] for f in filas}

    # 2017-01: Salto y Artigas, las cuatro tarifas.
    assert por_clave[(date(2017, 1, 1), "SALTO", "Comercial")] == 13117
    assert por_clave[(date(2017, 1, 1), "SALTO", "Industrial")] == 178
    assert por_clave[(date(2017, 1, 1), "SALTO", "Oficial")] == 13971
    assert por_clave[(date(2017, 1, 1), "SALTO", "Residencial")] == 393301
    assert por_clave[(date(2017, 1, 1), "ARTIGAS", "Residencial")] == 276332
    # 2019-01.
    assert por_clave[(date(2019, 1, 1), "SALTO", "Residencial")] == 399047
    # Último mes publicado: 2026-11.
    assert por_clave[(date(2026, 11, 1), "SALTO", "Comercial")] == 13387
    assert por_clave[(date(2026, 11, 1), "SALTO", "Residencial")] == 368384
    assert por_clave[(date(2026, 11, 1), "ARTIGAS", "Residencial")] == 240040
    assert max(por_clave.values()) == 5557826
    assert min(por_clave.values()) == -118033


def test_lee_conexiones_de_agua_y_saneamiento_sin_mezclar_los_conteos():
    agua = oc.leer_conexiones(AGUA)
    assert list(agua[0]) == [
        "mes",
        "departamento",
        "tarifa",
        "conexiones_activas",
        "unidades_habitacionales",
        "fecha_foto",
    ]
    salto_2019 = next(
        f for f in agua if (f["mes"], f["departamento"], f["tarifa"]) == (date(2019, 1, 1), "SALTO", "Residencial")
    )
    assert salto_2019 == {
        "mes": date(2019, 1, 1),
        "departamento": "SALTO",
        "tarifa": "Residencial",
        "conexiones_activas": 34068,
        "unidades_habitacionales": 35856,
        "fecha_foto": date(2019, 2, 2),
    }
    salto_2026 = next(
        f for f in agua if (f["mes"], f["departamento"], f["tarifa"]) == (date(2026, 11, 1), "SALTO", "Residencial")
    )
    assert (salto_2026["conexiones_activas"], salto_2026["unidades_habitacionales"]) == (39876, 42638)
    assert salto_2026["fecha_foto"] == date(2026, 12, 1)

    # La quinta tarifa medida, «Otros», se acepta y una UH en cero se conserva.
    otros_mvd = next(
        f for f in agua if (f["mes"], f["departamento"], f["tarifa"]) == (date(2019, 1, 1), "MONTEVIDEO", "Otros")
    )
    assert (otros_mvd["conexiones_activas"], otros_mvd["unidades_habitacionales"]) == (1, 0)

    san = oc.leer_conexiones(SANEAMIENTO)
    art_2019 = next(
        f for f in san if (f["mes"], f["departamento"], f["tarifa"]) == (date(2019, 1, 1), "ARTIGAS", "Residencial")
    )
    assert (art_2019["conexiones_activas"], art_2019["unidades_habitacionales"]) == (12276, 12667)
    assert art_2019["fecha_foto"] == date(2019, 2, 2)
    art_2026_nov = next(
        f for f in san if (f["mes"], f["departamento"], f["tarifa"]) == (date(2026, 11, 1), "ARTIGAS", "Residencial")
    )
    assert (art_2026_nov["conexiones_activas"], art_2026_nov["unidades_habitacionales"]) == (14511, 14918)
    assert art_2026_nov["fecha_foto"] == date(2026, 12, 1)
    otros_maldonado = next(
        f for f in san if (f["mes"], f["departamento"], f["tarifa"]) == (date(2026, 11, 1), "MALDONADO", "Otros")
    )
    assert (otros_maldonado["conexiones_activas"], otros_maldonado["unidades_habitacionales"]) == (1, 1)
    # Saneamiento no publica Montevideo: la ausencia no se rellena.
    assert "MONTEVIDEO" not in {f["departamento"] for f in san}


def test_el_resumen_declara_unidad_extremos_y_trampas():
    r = oc.resumen(oc.leer_consumo(CONSUMO))
    assert (r["filas"], r["meses"], r["departamentos"]) == (41, 10, 10)
    assert r["mes_min"] == "2017-01-01" and r["mes_max"] == "2026-11-01"
    assert r["tarifas"] == {"Comercial": 9, "Industrial": 11, "Oficial": 13, "Residencial": 8}
    assert r["unidad"] == "m3"
    assert "metros cúbicos" in r["medida"]
    assert r["extremos"]["consumo_m3"] == {"min": -118033, "max": 5557826, "n": 41, "unidad": "m3"}
    assert (r["negativos"], r["ceros"]) == (7, 2)

    a = oc.resumen(oc.leer_conexiones(AGUA))
    assert (a["filas"], a["meses"], a["departamentos"]) == (31, 2, 4)
    assert a["tarifas"]["Otros"] == 3
    assert a["extremos"]["conexiones_activas"] == {
        "min": 1,
        "max": 330565,
        "n": 31,
        "unidad": "conexiones activas",
    }
    assert a["extremos"]["unidades_habitacionales"] == {
        "min": 0,
        "max": 576710,
        "n": 31,
        "unidad": "unidades habitacionales",
    }
    assert (a["fecha_foto_min"], a["fecha_foto_max"]) == ("2019-02-02", "2026-12-01")
    assert a["filas_sin_unidades_habitacionales"] == 1
    assert "conexiones activas" in a["medidas"]["conexiones_activas"].lower()
    assert "unidades habitacionales" in a["medidas"]["unidades_habitacionales"].lower()
    assert "extrajo" in a["medidas"]["fecha_foto"]
    # El resumen no suma los dos conteos ni los mezcla en un total.
    assert "total" not in a and "conexiones_y_unidades" not in a


def test_leer_reconoce_los_dos_esquemas_y_rechaza_otro(tmp_path):
    assert oc.leer(CONSUMO) == oc.leer_consumo(CONSUMO)
    assert oc.leer(AGUA) == oc.leer_conexiones(AGUA)
    p = _copia(tmp_path, CONSUMO, b'"CONSUMO"', b'"CONSUMO_M3"')
    with pytest.raises(OseConsumoInvalido, match="columnas inesperadas"):
        oc.leer(p)


def test_los_metadatos_declaran_unidad_y_cada_conteo_con_su_codificacion():
    consumo = oc.leer_metadatos("consumo", MD_CONSUMO)
    assert set(consumo) == {"fecha_mes", "departamento", "tarifa", "consumo"}
    assert "metros cúbicos" in consumo["consumo"]["descripcion"].lower()
    assert "M3" in consumo["consumo"]["descripcion"]
    # El metadato de consumo viene en ISO-8859-1: «día» y «emisión» llegan con tilde.
    assert "día" in consumo["fecha_mes"]["descripcion"] and "emisión" in consumo["fecha_mes"]["descripcion"]

    for area, ruta in (("agua", MD_AGUA), ("saneamiento", MD_SANEAMIENTO)):
        md = oc.leer_metadatos(area, ruta)
        assert "conexiones activas" in md["cant_conex_activas"]["descripcion"].lower()
        assert "unidades habitacionales" in md["cant_unid_habitacionales"]["descripcion"].lower()
        assert "extrajo" in md["fecha_foto"]["descripcion"].lower()
        assert "Otros" in md["tarifa"]["informacion_adicional"]


def test_un_metadato_sin_la_unidad_se_rechaza(tmp_path):
    p = _copia(
        tmp_path,
        MD_CONSUMO,
        b"metros c\xfabicos  (M3)",
        b"litros (L)",
        nombre="md.csv",
    )
    with pytest.raises(OseConsumoInvalido, match="metros cúbicos"):
        oc.leer_metadatos("consumo", p)


# --------------------------------------------------------------------------- filtros y dominios


def test_filtra_por_departamento_tarifa_y_rango_de_meses():
    una = oc.leer_consumo(CONSUMO, departamento="salto", tarifa="residencial", desde="2017-01", hasta="2017-01")
    assert len(una) == 1 and una[0]["consumo_m3"] == 393301
    assert una[0]["mes"] == date(2017, 1, 1)
    # Rango inclusivo con fechas completas y con date.
    rango = oc.leer_consumo(CONSUMO, departamento="SALTO", desde="2019-01-01", hasta=date(2026, 11, 1))
    assert {f["mes"] for f in rango} == {date(2019, 1, 1), date(2026, 11, 1)}
    solo_salto = oc.leer_consumo(CONSUMO, departamento="SALTO")
    assert {f["departamento"] for f in solo_salto} == {"SALTO"}
    solo_industrial = oc.leer_consumo(CONSUMO, tarifa="Industrial")
    assert {f["tarifa"] for f in solo_industrial} == {"Industrial"}

    agua = oc.leer_conexiones(AGUA, departamento="SALTO", tarifa="Residencial", desde="2019-01", hasta="2019-01")
    assert len(agua) == 1 and agua[0]["conexiones_activas"] == 34068
    solo_otros = oc.leer_conexiones(AGUA, tarifa="Otros")
    assert {f["tarifa"] for f in solo_otros} == {"Otros"}


def test_filtros_desconocidos_y_rangos_vacios_se_rechazan():
    with pytest.raises(OseConsumoInvalido, match="departamento"):
        oc.leer_consumo(CONSUMO, departamento="ATLANTIDA")
    with pytest.raises(OseConsumoInvalido, match="tarifa .* desconocida"):
        oc.leer_consumo(CONSUMO, tarifa="Rural")
    with pytest.raises(OseConsumoInvalido, match="rango al revés"):
        oc.leer_consumo(CONSUMO, desde="2026-11", hasta="2017-01")
    with pytest.raises(OseConsumoInvalido, match="ninguna fila"):
        oc.leer_consumo(CONSUMO, desde="2027-01", hasta="2027-02")
    with pytest.raises(OseConsumoInvalido, match="se esperaba un mes"):
        oc.leer_consumo(CONSUMO, desde="enero")


def test_no_mezcla_tarifas_ni_suma_conexiones_con_unidades(tmp_path):
    # Consumo no conoce «Otros»; conexiones sí. Un dominio distinto por archivo.
    p = _copia(tmp_path, CONSUMO, b'"Comercial"', b'"Otros"', nombre="consumo_otros.csv")
    with pytest.raises(OseConsumoInvalido, match="tarifa desconocida"):
        oc.leer_consumo(p)
    # Filtrar por una tarifa no deja pasar las otras.
    filas = oc.leer_conexiones(AGUA, tarifa="Comercial")
    assert filas and {f["tarifa"] for f in filas} == {"Comercial"}
    # Los dos conteos conservan su nombre y su valor propios.
    f = next(x for x in filas if x["departamento"] == "MONTEVIDEO" and x["mes"] == date(2019, 1, 1))
    assert f["conexiones_activas"] == 30815
    assert f["unidades_habitacionales"] == 41879


# --------------------------------------------------------------------------- rechazos de forma


@pytest.mark.parametrize(
    "viejo, nuevo, mensaje",
    [
        (b'"CONSUMO"', b'"CONSUMO_M3"', "columnas inesperadas"),
        (b'"FECHA_MES";"DEPARTAMENTO";"TARIFA";"CONSUMO"', b'"FECHA_MES";"DEPARTAMENTO";"TARIFA"', "columnas"),
    ],
)
def test_un_encabezado_distinto_se_rechaza(tmp_path, viejo, nuevo, mensaje):
    p = _copia(tmp_path, CONSUMO, viejo, nuevo)
    with pytest.raises(OseConsumoInvalido, match=mensaje):
        oc.leer_consumo(p)


def test_una_fila_con_columnas_de_mas_se_rechaza(tmp_path):
    p = _copia(
        tmp_path,
        CONSUMO,
        b'2017/01/01;"ARTIGAS";"Comercial";6424',
        b'2017/01/01;"ARTIGAS";"Comercial";6424;extra',
    )
    with pytest.raises(OseConsumoInvalido, match="5 columnas"):
        oc.leer_consumo(p)


@pytest.mark.parametrize(
    "fila, mensaje",
    [
        (b'2017-01-01;"ARTIGAS";"Comercial";6424', "YYYY/MM/DD"),
        (b'2017/13/01;"ARTIGAS";"Comercial";6424', "no es una fecha válida"),
        (b'2017/01/02;"ARTIGAS";"Comercial";6424', "primer día del mes"),
        (b'2017/01/01;"ARTIGAS";"Comercial";6424.0', "no es un entero"),
        (b'2017/01/01;"ARTIGAS";"Comercial";6,424', "no es un entero"),
        (b'2017/01/01;"ATLANTIDA";"Comercial";6424', "departamento desconocido"),
        (b'2017/01/01;"ARTIGAS";"Rural";6424', "tarifa desconocida"),
    ],
)
def test_consumo_fuera_de_contrato_se_rechaza(tmp_path, fila, mensaje):
    p = _copia(tmp_path, CONSUMO, b'2017/01/01;"ARTIGAS";"Comercial";6424', fila)
    with pytest.raises(OseConsumoInvalido, match=mensaje):
        oc.leer_consumo(p)


def test_fecha_foto_invalida_y_conteos_negativos_se_rechazan(tmp_path):
    p = _copia(tmp_path, AGUA, b"2019/02/02", b"2019/02/31")
    with pytest.raises(OseConsumoInvalido, match="FECHA_FOTO"):
        oc.leer_conexiones(p)
    p = _copia(tmp_path, AGUA, b";886;932;", b";-1;932;")
    with pytest.raises(OseConsumoInvalido, match="CANT_CONEX_ACTIVAS negativa"):
        oc.leer_conexiones(p)
    p = _copia(tmp_path, AGUA, b";886;932;", b";886;-1;")
    with pytest.raises(OseConsumoInvalido, match="CANT_UNID_HABITACIONALES negativa"):
        oc.leer_conexiones(p)


def test_clave_repetida_archivo_vacio_y_no_utf8_se_rechazan(tmp_path):
    encabezado = CONSUMO.read_bytes().split(b"\r\n", 1)[0]
    fila = b'2017/01/01;"ARTIGAS";"Comercial";6424'
    p = _con_filas(tmp_path, CONSUMO, encabezado, fila, fila, nombre="repetida.csv")
    with pytest.raises(OseConsumoInvalido, match="aparece dos veces"):
        oc.leer_consumo(p)
    vacio = tmp_path / "vacio.csv"
    vacio.write_bytes(b"")
    with pytest.raises(OseConsumoInvalido, match="vacío"):
        oc.leer(vacio)
    mal = tmp_path / "mal.csv"
    mal.write_bytes(encabezado + b'\r\n2017/01/01;"ARTIGAS";"Comercial";6424\xff\r\n')
    with pytest.raises(OseConsumoInvalido, match="no es UTF-8"):
        oc.leer_consumo(mal)


def test_resumen_de_una_lista_vacia_se_rechaza():
    with pytest.raises(OseConsumoInvalido, match="al menos una fila"):
        oc.resumen([])


# --------------------------------------------------------------------------- catálogo y descarga (sin red)


def _paquetes(duplicado: bool = False) -> dict[str, list[dict]]:
    """Los tres `package_show` medidos el 2026-12-17, recortados a lo que importa."""
    return {
        "facturacion-y-consumo": [
            {
                "id": "cd05c929-0d1c-4e49-9dd3-ef6ffbc6431b",
                "name": "Consumos en m3 por departamento",
                "url": "https://datos.ose.com.uy/dataset/20cf176a-2a6e-40e7-a7fe-4c81cfb9364a/"
                "resource/cd05c929-0d1c-4e49-9dd3-ef6ffbc6431b/download/consumos_m3_departamento.csv",
                "size": 372773,
                "hash": "c8b82037e12e4bbb66ed6de90ac420ece912b4527ecf1568f6ee211f418b0448",
                "last_modified": "2026-12-07T12:00:00",
            },
            {
                "id": "066e0d2e-7a1b-4c2d-9e3f-5a6b7c8d9e01",
                "name": "Facturación y consumo – enero 2017",
                "url": "https://datos.ose.com.uy/dataset/20cf176a-2a6e-40e7-a7fe-4c81cfb9364a/"
                "resource/066e0d2e-7a1b-4c2d-9e3f-5a6b7c8d9e01/download/facturacion_2017_01.zip",
                "size": 1000,
            },
            {
                "id": "266162ce-0217-4a0f-b364-24e9a04c1e9a",
                "name": "Metadatos consumos en m3 por departamento",
                "url": "https://datos.ose.com.uy/dataset/20cf176a-2a6e-40e7-a7fe-4c81cfb9364a/"
                "resource/266162ce-0217-4a0f-b364-24e9a04c1e9a/download/metadatos_consumos_m3_departamento.csv",
                "size": 416,
            },
            {
                "id": "32fa8a43-c414-444c-80af-bcb8e6251acc",
                "name": "Metadatos facturación y consumo",
                "url": "https://datos.ose.com.uy/dataset/20cf176a-2a6e-40e7-a7fe-4c81cfb9364a/"
                "resource/32fa8a43-c414-444c-80af-bcb8e6251acc/download/metadatos_facturacion_y_consumo.csv",
                "size": 2971,
            },
        ],
        "conexiones-de-agua": [
            {
                "id": "c0d73fc0-fe89-414d-afd3-0a925ea347a7",
                "name": "Conexiones de agua y unidades habitacionales",
                "url": "https://datos.ose.com.uy/dataset/5a112630-696a-4ac3-82d5-82e48b78801e/"
                "resource/c0d73fc0-fe89-414d-afd3-0a925ea347a7/download/conexiones_uh_agua.csv",
                "size": 411663,
            },
            {
                "id": "b061c250-65c9-4707-b719-b056ff3b60bc",
                "name": "Metadatos conexiones de agua",
                "url": "https://datos.ose.com.uy/dataset/5a112630-696a-4ac3-82d5-82e48b78801e/"
                "resource/b061c250-65c9-4707-b719-b056ff3b60bc/download/metadatos_conexiones_agua.csv",
                "size": 1116,
            },
        ],
        "conexiones-de-saneamiento": [
            {
                "id": "12fa17ea-bbc8-4a47-9b37-e95f7451b0ba",
                "name": "Conexiones de saneamiento y unidades habitacionales",
                "url": "https://datos.ose.com.uy/dataset/6d9b7c02-7a1b-4c2d-9e3f-5a6b7c8d9e00/"
                "resource/12fa17ea-bbc8-4a47-9b37-e95f7451b0ba/download/conexiones_uh_saneamiento.csv",
                "size": 379604,
            },
            {
                "id": "ce0881c5-6bd0-414f-8cd7-9178f29308ab",
                "name": "Metadatos conexiones de saneamiento",
                "url": "https://datos.ose.com.uy/dataset/6d9b7c02-7a1b-4c2d-9e3f-5a6b7c8d9e00/"
                "resource/ce0881c5-6bd0-414f-8cd7-9178f29308ab/download/metadatos_conexiones_saneamiento.csv",
                "size": 1179,
            },
        ],
    }


def test_recursos_vigentes_resuelve_los_seis_por_nombre_exacto(monkeypatch):
    paquetes = _paquetes()
    llamadas = []

    def falso(nombre, **kw):
        assert nombre == "package_show"
        assert kw["base"] == oc.ACCIONES
        llamadas.append(kw["id"])
        return {"resources": paquetes[kw["id"]]}

    monkeypatch.setattr(catalogo, "accion", falso)
    r = oc.recursos_vigentes()
    assert set(r) == set(oc.CLAVES)
    assert llamadas == ["facturacion-y-consumo", "conexiones-de-agua", "conexiones-de-saneamiento"]
    assert r["consumo"]["recurso"] == "cd05c929-0d1c-4e49-9dd3-ef6ffbc6431b"
    assert r["consumo"]["archivo"] == "consumos_m3_departamento.csv"
    assert r["consumo"]["bytes"] == 372773
    assert r["consumo"]["hash"].startswith("c8b82037")
    assert r["consumo_metadatos"]["archivo"] == "metadatos_consumos_m3_departamento.csv"
    assert r["agua"]["archivo"] == "conexiones_uh_agua.csv"
    assert r["agua_metadatos"]["archivo"] == "metadatos_conexiones_agua.csv"
    assert r["saneamiento"]["archivo"] == "conexiones_uh_saneamiento.csv"
    assert r["saneamiento_metadatos"]["archivo"] == "metadatos_conexiones_saneamiento.csv"
    # Los zips mensuales y el metadato de facturación quedaron afuera.
    for v in r.values():
        assert v["archivo"] not in {"facturacion_2017_01.zip", "metadatos_facturacion_y_consumo.csv"}


def test_un_recurso_ambiguo_o_ausente_se_rechaza(monkeypatch):
    paquetes = _paquetes()
    paquetes["facturacion-y-consumo"].append(dict(paquetes["facturacion-y-consumo"][0]))
    monkeypatch.setattr(catalogo, "accion", lambda nombre, **kw: {"resources": paquetes[kw["id"]]})
    with pytest.raises(OseConsumoInvalido, match="se esperaba 1"):
        oc.recursos_vigentes()

    solo_zips = {"resources": [r for r in paquetes["facturacion-y-consumo"] if r["url"].endswith(".zip")]}
    monkeypatch.setattr(catalogo, "accion", lambda nombre, **kw: solo_zips)
    with pytest.raises(OseConsumoInvalido, match="0 recursos con el archivo consumos_m3_departamento.csv"):
        oc.recursos_vigentes()


def test_descargar_baja_los_seis_archivos_con_el_nombre_de_la_fuente(monkeypatch, tmp_path):
    archivos = {
        **oc.ARCHIVOS,
        **{f"{clave}_metadatos": archivo for clave, archivo in oc.METADATOS.items()},
    }
    vigentes = {
        clave: {"archivo": archivo, "url": f"https://x/{archivo}", "bytes": 10} for clave, archivo in archivos.items()
    }
    monkeypatch.setattr(oc, "recursos_vigentes", lambda: vigentes)
    vistos = []

    def bajar(url, destino):
        vistos.append((url, destino.name))
        Path(destino).write_bytes(b"contenido")
        return Path(destino)

    monkeypatch.setattr(red, "bajar", bajar)
    rutas = oc.descargar(tmp_path)
    assert set(rutas) == set(oc.CLAVES)
    assert sorted(p.name for p in rutas.values()) == sorted(vigentes[c]["archivo"] for c in oc.CLAVES)
    assert len(vistos) == 6
    assert all(url == f"https://x/{nombre}" for url, nombre in vistos)
    assert all(p.parent == tmp_path for p in rutas.values())


# --------------------------------------------------------------------------- sello y CLI


def test_sello_da_sha256_bytes_y_url_del_archivo():
    url = "https://datos.ose.com.uy/dataset/x/resource/y/download/consumos_m3_departamento.csv"
    s = oc.sello("consumo", CONSUMO, filas=41, url=url)
    assert "OSE" in s["fuente"]
    assert s["url"] == url and s["filas"] == 41
    assert s["sha256"] == hashlib.sha256(CONSUMO.read_bytes()).hexdigest()
    assert s["bytes"] == CONSUMO.stat().st_size
    assert s["bajado"]
    with pytest.raises(OseConsumoInvalido, match="clave desconocida"):
        oc.sello("otra", CONSUMO, url=url)


def test_cli_filas_resumen_y_metadatos(capsys):
    assert (
        oc.main(
            [
                "filas",
                str(CONSUMO),
                "--departamento",
                "salto",
                "--tarifa",
                "Residencial",
                "--desde",
                "2017-01",
                "--hasta",
                "2017-01",
            ]
        )
        == 0
    )
    salida = capsys.readouterr().out
    assert "2017-01 SALTO" in salida and "393301 m3" in salida

    assert oc.main(["resumen", str(CONSUMO)]) == 0
    salida = capsys.readouterr().out
    assert "41 filas" in salida and "negativos 7" in salida and "ceros 2" in salida and "m3" in salida

    assert oc.main(["resumen", str(AGUA)]) == 0
    salida = capsys.readouterr().out
    assert "conexiones_activas" in salida and "unidades_habitacionales" in salida
    assert "2019-02-02" in salida and "2026-12-01" in salida

    assert oc.main(["metadatos", "consumo", str(MD_CONSUMO)]) == 0
    assert "metros cúbicos" in capsys.readouterr().out

    assert oc.main(["filas", str(CONSUMO), "--departamento", "ATLANTIDA"]) == 1
    assert "rechazado" in capsys.readouterr().err


def test_cli_ayuda_sin_red(capsys):
    with pytest.raises(SystemExit) as salida:
        oc.main(["--help"])
    assert salida.value.code == 0
    assert "ose_consumo" in capsys.readouterr().out


def test_cli_recursos_y_bajar_usan_el_catalogo_y_red(monkeypatch, tmp_path, capsys):
    paquetes = _paquetes()
    monkeypatch.setattr(
        catalogo,
        "accion",
        lambda nombre, **kw: {"resources": paquetes[kw["id"]]},
    )
    assert oc.main(["recursos"]) == 0
    assert "consumos_m3_departamento.csv" in capsys.readouterr().out

    def bajar(url, destino):
        Path(destino).parent.mkdir(parents=True, exist_ok=True)
        Path(destino).write_bytes(b"x")
        return Path(destino)

    monkeypatch.setattr(red, "bajar", bajar)
    destino = tmp_path / "bajados"
    assert oc.main(["bajar", str(destino)]) == 0
    assert (destino / "consumos_m3_departamento.csv").is_file()
    assert (destino / "metadatos_conexiones_saneamiento.csv").is_file()
    assert "conexiones_uh_agua.csv" in capsys.readouterr().out


@pytest.mark.red
def test_contra_el_ckan_de_ose(tmp_path):
    """Medido el 2026-12-17: los tres CSV y sus tres metadatos; 9.044, 7.461 y 6.926 filas."""
    rutas = oc.descargar(tmp_path)
    esperados = {
        "consumo": "c8b82037e12e4bbb66ed6de90ac420ece912b4527ecf1568f6ee211f418b0448",
        "agua": "94b7faf0c87ced1cd2f5773827b85a5f598920d096e539890e55741fdbaca997",
        "saneamiento": "4b0c21ba41d74625eb0d1887bf0388c180eaf0cff280ada09ee19d8ddaa5f168",
        "consumo_metadatos": "e66452820e5a116ba4512edc70995049b234834fb4fa434115563b2d9c81da3f",
        "agua_metadatos": "ed0a7310f8fd6bfd3eb3715fde75784f9c0a3976a297f98dda319ba029d4f4a3",
        "saneamiento_metadatos": "06c0fc353298095d1e8802545a4143181b6249e29d7a7f5d92efb73b70fca27d",
    }
    for clave, sha in esperados.items():
        assert oc.procedencia.sha256(rutas[clave]) == sha, clave

    c = oc.leer_consumo(rutas["consumo"])
    r = oc.resumen(c)
    assert (r["filas"], r["meses"], r["departamentos"]) == (9044, 119, 19)
    assert (r["mes_min"], r["mes_max"]) == ("2017-01-01", "2026-11-01")
    assert (r["extremos"]["consumo_m3"]["min"], r["extremos"]["consumo_m3"]["max"]) == (-118033, 5557826)
    assert (r["negativos"], r["ceros"]) == (7, 2)

    a = oc.leer_conexiones(rutas["agua"])
    rs = oc.resumen(a)
    assert (rs["filas"], rs["meses"], rs["departamentos"]) == (7461, 95, 19)
    assert rs["tarifas"]["Otros"] == 241
    assert "MONTEVIDEO" in {f["departamento"] for f in a}

    s = oc.leer_conexiones(rutas["saneamiento"])
    rss = oc.resumen(s)
    assert (rss["filas"], rss["meses"], rss["departamentos"]) == (6926, 95, 18)
    assert rss["tarifas"]["Otros"] == 86
    assert "MONTEVIDEO" not in {f["departamento"] for f in s}
    assert (rss["fecha_foto_min"], rss["fecha_foto_max"]) == ("2019-02-02", "2026-12-01")

    md_consumo = oc.leer_metadatos("consumo", rutas["consumo_metadatos"])
    assert "metros cúbicos" in md_consumo["consumo"]["descripcion"].lower()
    md_agua = oc.leer_metadatos("agua", rutas["agua_metadatos"])
    assert "conexiones activas" in md_agua["cant_conex_activas"]["descripcion"]
    assert (
        "unidades habitacionales"
        in oc.leer_metadatos("saneamiento", rutas["saneamiento_metadatos"])["cant_unid_habitacionales"]["descripcion"]
    )
