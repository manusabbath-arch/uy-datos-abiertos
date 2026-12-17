"""Tests del lector de reservas diarias de OSE (Sistema Metropolitano), sin red salvo los marcados `red`.

La muestra `fixtures/ose_reservas_recorte.csv` son filas reales de `reservas_agua.csv` (bajado el
2026-12-17): las del inicio, el cambio de 2021-12-31 a 2022-01-01, la crisis de 2023-06-20 a
2023-07-15 y las últimas de diciembre de 2026. `ose_reservas_metadatos.csv` es el CSV de metadatos
entero. Fijan las trampas: `-1` es `None`, Canelón Grande y el total no existen antes de 2022, la coma
decimal y las fechas con barra.
"""

from __future__ import annotations

import hashlib
from datetime import date
from pathlib import Path

import pytest

from uydatos import catalogo, ose_reservas, red
from uydatos.errores import DatosInvalidos
from uydatos.ose_reservas import OseReservasInvalido

FIXTURES = Path(__file__).parent / "fixtures"
DATOS = FIXTURES / "ose_reservas_recorte.csv"
METADATOS = FIXTURES / "ose_reservas_metadatos.csv"
ENCABEZADO = '"FECHA";"NIVEL_PS";"VOLUMEN_PS";"NIVEL_CG";"VOLUMEN_CG";"RES_METROPOLITANA"'


def _escribir(ruta: Path, filas: list[str], encabezado: str = ENCABEZADO) -> Path:
    ruta.write_text("\n".join([encabezado, *filas]) + "\n", encoding="utf-8")
    return ruta


def _recursos() -> dict:
    return {
        "datos": {
            "recurso": "r1",
            "nombre": "Niveles y volúmenes diarios de reservas - Sistema Metropolitano",
            "archivo": "reservas_agua.csv",
            "url": "https://datos.ose.com.uy/x/reservas_agua.csv",
            "bytes": 210194,
            "hash": "md5",
            "modificado": "2026-12-15T15:34:03",
        },
        "metadatos": {
            "recurso": "r2",
            "nombre": "Metadatos de Niveles y volúmenes diarios de reservas - Sistema Metropolitano",
            "archivo": "metadata_reservas_sistema_metro.csv",
            "url": "https://datos.ose.com.uy/x/metadata_reservas_sistema_metro.csv",
            "bytes": 1525,
            "hash": "md5",
            "modificado": "2026-08-26T17:01:37",
        },
    }


# --- leer: valores, None y cobertura ------------------------------------------------------------------------


def test_devuelve_el_esquema_con_unidades_declaradas():
    leido = ose_reservas.leer(DATOS)
    assert leido["unidades"] == {
        "nivel_ps_m": "m",
        "volumen_ps_m3": "m3",
        "nivel_cg_m": "m",
        "volumen_cg_m3": "m3",
        "reserva_metropolitana_m3": "m3",
    }
    assert len(leido["filas"]) == 33
    assert list(leido["filas"][0]) == ose_reservas.CAMPOS
    assert (leido["desde"], leido["hasta"]) == (date(2012, 11, 1), date(2026, 12, 16))


def test_parsea_coma_decimal_y_fechas_con_barra():
    filas = {(f["fecha"]): f for f in ose_reservas.leer(DATOS)["filas"]}
    assert filas[date(2012, 11, 1)] == {
        "fecha": date(2012, 11, 1),
        "nivel_ps_m": 37.78,
        "volumen_ps_m3": 96277116.0,
        "nivel_cg_m": None,
        "volumen_cg_m3": None,
        "reserva_metropolitana_m3": None,
    }
    assert filas[date(2026, 12, 16)] == {
        "fecha": date(2026, 12, 16),
        "nivel_ps_m": 36.04,
        "volumen_ps_m3": 64805011.0,
        "nivel_cg_m": 22.51,
        "volumen_cg_m3": 15990865.0,
        "reserva_metropolitana_m3": 80795876.0,
    }


def test_el_menos_uno_es_none_y_se_cuenta_aparte():
    """Medido: 3.346 filas con `-1` en cada columna de Canelón Grande y del total; 0 en Paso Severino."""
    leido = ose_reservas.leer(DATOS)
    assert leido["sin_dato"] == {
        "nivel_ps_m": 0,
        "volumen_ps_m3": 0,
        "nivel_cg_m": 2,
        "volumen_cg_m3": 2,
        "reserva_metropolitana_m3": 2,
    }
    # Ningún -1 quedó convertido en número.
    assert all(f[campo] is None or f[campo] >= 0 for f in leido["filas"] for campo in ose_reservas.NUMERICOS)


def test_el_cero_real_de_canelon_grande_no_es_none():
    """El 2023-07-05, mínimo de la crisis: Canelón Grande con volumen 0, no sin dato."""
    crisis = ose_reservas.entre(ose_reservas.leer(DATOS), date(2023, 7, 5), date(2023, 7, 5))
    assert len(crisis) == 1
    fila = crisis[0]
    assert fila["nivel_ps_m"] == 22.22
    assert fila["volumen_ps_m3"] == 1117485.0
    assert fila["nivel_cg_m"] == 15.06
    assert fila["volumen_cg_m3"] == 0.0
    assert fila["reserva_metropolitana_m3"] == 1117485.0


def test_las_series_declaran_desde_cuando_existen():
    series = ose_reservas.leer(DATOS)["series"]
    assert series["nivel_ps_m"] == {"desde": date(2012, 11, 1), "hasta": date(2026, 12, 16), "filas": 33}
    assert series["volumen_ps_m3"]["desde"] == date(2012, 11, 1)
    for campo in ("nivel_cg_m", "volumen_cg_m3", "reserva_metropolitana_m3"):
        assert series[campo] == {"desde": date(2022, 1, 1), "hasta": date(2026, 12, 16), "filas": 31}


def test_antes_de_2022_no_se_suma_ni_se_compara_con_cero():
    """Canelón Grande y el total vienen None antes de 2022; el lector no los rellena con 0."""
    leido = ose_reservas.leer(DATOS)
    antes = ose_reservas.entre(leido, date(2012, 11, 1), date(2021, 12, 31))
    assert len(antes) == 2
    for fila in antes:
        assert fila["volumen_ps_m3"] is not None
        assert fila["nivel_cg_m"] is None
        assert fila["volumen_cg_m3"] is None
        assert fila["reserva_metropolitana_m3"] is None
    desde_2022 = ose_reservas.entre(leido, date(2022, 1, 1), None)
    assert all(f["reserva_metropolitana_m3"] is not None for f in desde_2022)


def test_resumen_declara_extremos_y_cobertura():
    res = ose_reservas.resumen(ose_reservas.leer(DATOS))
    assert res["filas"] == 33
    assert (res["desde"], res["hasta"]) == (date(2012, 11, 1), date(2026, 12, 16))
    assert res["series"]["reserva_metropolitana_m3"]["desde"] == date(2022, 1, 1)
    total = res["extremos"]["reserva_metropolitana_m3"]
    assert (total["min"], total["max"], total["n"], total["unidad"]) == (1117485.0, 80795876.0, 31, "m3")
    # El recorte saltea filas entre extremos: los huecos se declaran, no se rellenan.
    assert res["saltos"]
    assert (res["sin_fecha"], res["sin_dato"]["volumen_cg_m3"]) == (0, 2)


# --- consultas por rango y último dato ----------------------------------------------------------------------


def test_entre_es_inclusivo_y_acepta_fechas_o_texto():
    leido = ose_reservas.leer(DATOS)
    rango = ose_reservas.entre(leido, date(2023, 6, 20), date(2023, 7, 15))
    assert len(rango) == 26
    assert (rango[0]["fecha"], rango[-1]["fecha"]) == (date(2023, 6, 20), date(2023, 7, 15))
    assert ose_reservas.rango(leido, "2023-07-05", "2023-07-05")[0]["volumen_ps_m3"] == 1117485.0
    assert ose_reservas.entre(leido, "2023/07/05", "2023/07/05") == ose_reservas.entre(
        leido, date(2023, 7, 5), date(2023, 7, 5)
    )
    assert ose_reservas.entre(leido, None, "2012/11/01")[0]["fecha"] == date(2012, 11, 1)


def test_entre_un_rango_vacio_devuelve_lista_vacia():
    leido = ose_reservas.leer(DATOS)
    assert ose_reservas.entre(leido, date(2030, 1, 1), date(2030, 1, 2)) == []
    assert ose_reservas.ultimo([]) is None


def test_el_rango_al_reves_se_rechaza():
    with pytest.raises(OseReservasInvalido, match="al revés"):
        ose_reservas.entre(ose_reservas.leer(DATOS), date(2023, 7, 15), date(2023, 6, 20))
    with pytest.raises(OseReservasInvalido, match="ilegible"):
        ose_reservas.entre(ose_reservas.leer(DATOS), "2023-13-40", None)


def test_ultimo_da_la_ultima_fila():
    leido = ose_reservas.leer(DATOS)
    assert ose_reservas.ultimo(leido)["fecha"] == date(2026, 12, 16)
    assert ose_reservas.ultimo_dato(leido) == ose_reservas.ultimo(leido)
    solo_2012 = ose_reservas.entre(leido, None, date(2012, 12, 31))
    assert ose_reservas.ultimo(solo_2012)["fecha"] == date(2012, 11, 1)


# --- filas que no son dato y rechazos -----------------------------------------------------------------------


def test_una_fila_sin_fecha_se_saltea_y_se_cuenta(tmp_path):
    ruta = _escribir(
        tmp_path / "r.csv",
        [";37,78;96277116;-1;-1;-1", ";;;", "2023/07/05;22,22;1117485;15,06;0;1117485"],
    )
    leido = ose_reservas.leer(ruta)
    assert len(leido["filas"]) == 1
    assert leido["sin_fecha"] == 2
    assert leido["filas"][0]["fecha"] == date(2023, 7, 5)


def test_columnas_distintas_se_rechazan_con_datos_invalidos(tmp_path):
    assert issubclass(OseReservasInvalido, DatosInvalidos)
    ruta = _escribir(tmp_path / "r.csv", ["2023/07/05;22,22;1117485;15,06;0;1117485"], ENCABEZADO + ";EXTRA")
    with pytest.raises(OseReservasInvalido, match="columnas inesperadas"):
        ose_reservas.leer(ruta)


def test_una_fila_con_fecha_y_otro_numero_de_columnas_se_rechaza(tmp_path):
    ruta = _escribir(tmp_path / "r.csv", ["2023/07/05;22,22;1117485"])
    with pytest.raises(OseReservasInvalido, match="3 columnas"):
        ose_reservas.leer(ruta)


@pytest.mark.parametrize(
    "fila, mensaje",
    [
        ("2023-07-05;22,22;1117485;15,06;0;1117485", "fecha ilegible"),
        ("2023/02/30;22,22;1117485;15,06;0;1117485", "fecha imposible"),
        ("2023/07/05;22.22;1117485;15,06;0;1117485", "número ilegible"),
        ("2023/07/05;22,22;S/D;15,06;0;1117485", "número ilegible"),
        ("2023/07/05;22,22;-2;15,06;0;1117485", "fuera de rango"),
        ("2023/07/05;999;1117485;15,06;0;1117485", "fuera de rango"),
    ],
)
def test_rechaza_fecha_o_numero_fuera_de_contrato(tmp_path, fila, mensaje):
    ruta = _escribir(tmp_path / "r.csv", [fila])
    with pytest.raises(OseReservasInvalido, match=mensaje):
        ose_reservas.leer(ruta)


def test_una_fecha_duplicada_se_rechaza(tmp_path):
    fila = "2023/07/05;22,22;1117485;15,06;0;1117485"
    ruta = _escribir(tmp_path / "r.csv", [fila, fila])
    with pytest.raises(OseReservasInvalido, match="duplicada"):
        ose_reservas.leer(ruta)


def test_un_archivo_sin_filas_de_datos_se_rechaza(tmp_path):
    vacio = _escribir(tmp_path / "vacio.csv", [])
    with pytest.raises(OseReservasInvalido, match="sin filas"):
        ose_reservas.leer(vacio)
    solo_sin_fecha = _escribir(tmp_path / "solo.csv", [";;;"])
    with pytest.raises(OseReservasInvalido, match="sin filas"):
        ose_reservas.leer(solo_sin_fecha)
    (tmp_path / "nada.csv").write_text("", encoding="utf-8")
    with pytest.raises(OseReservasInvalido, match="vacío"):
        ose_reservas.leer(tmp_path / "nada.csv")


# --- catálogo, descarga y sello -----------------------------------------------------------------------------


def test_recursos_vigentes_elige_por_rol_y_no_por_url_fija(monkeypatch):
    def accion(nombre, **kw):
        assert nombre == "package_show" and kw["id"] == ose_reservas.DATASET
        assert kw["base"] == ose_reservas.ACCIONES
        return {
            "resources": [
                {
                    "id": "r2",
                    "name": "Metadatos de Niveles y volúmenes diarios de reservas - Sistema Metropolitano",
                    "url": "https://x/metadata_reservas_sistema_metro.csv",
                    "format": "CSV",
                    "size": 1525,
                },
                {
                    "id": "r1",
                    "name": "Niveles y volúmenes diarios de reservas - Sistema Metropolitano",
                    "url": "https://x/reservas_agua.csv",
                    "format": "CSV",
                    "size": 210194,
                    "last_modified": "2026-12-15T15:34:03",
                },
            ]
        }

    monkeypatch.setattr(catalogo, "accion", accion)
    r = ose_reservas.recursos_vigentes()
    assert set(r) == {"datos", "metadatos"}
    assert r["datos"]["recurso"] == "r1"
    assert r["datos"]["archivo"] == "reservas_agua.csv"
    assert r["datos"]["modificado"] == "2026-12-15T15:34:03"
    assert r["metadatos"]["archivo"] == "metadata_reservas_sistema_metro.csv"
    assert r["metadatos"]["bytes"] == 1525


def test_si_falta_un_csv_se_rechaza_nombrando_lo_que_llego(monkeypatch):
    monkeypatch.setattr(
        catalogo,
        "accion",
        lambda nombre, **kw: {
            "resources": [
                {
                    "id": "r1",
                    "name": "Niveles y volúmenes diarios de reservas - Sistema Metropolitano",
                    "url": "https://x/reservas_agua.csv",
                    "format": "CSV",
                }
            ]
        },
    )
    with pytest.raises(OseReservasInvalido, match="metadatos"):
        ose_reservas.recursos_vigentes()


def test_dos_csv_para_el_mismo_rol_se_rechazan(monkeypatch):
    recursos = [
        {"id": "r1", "name": "Niveles", "url": "https://x/a.csv", "format": "CSV"},
        {"id": "r2", "name": "Niveles bis", "url": "https://x/b.csv", "format": "CSV"},
    ]
    monkeypatch.setattr(catalogo, "accion", lambda nombre, **kw: {"resources": recursos})
    with pytest.raises(OseReservasInvalido, match="más de un CSV para datos"):
        ose_reservas.recursos_vigentes()


def test_descargar_baja_datos_y_metadatos_resolviendo_el_catalogo(monkeypatch, tmp_path):
    vistos = []

    def bajar(url, destino, **kw):
        vistos.append((url, Path(destino)))
        Path(destino).parent.mkdir(parents=True, exist_ok=True)
        Path(destino).write_bytes(b"x")
        return Path(destino)

    monkeypatch.setattr(ose_reservas, "recursos_vigentes", _recursos)
    monkeypatch.setattr(red, "bajar", bajar)
    rutas = ose_reservas.descargar(tmp_path / "ose")
    assert set(rutas) == {"datos", "metadatos"}
    assert rutas["datos"] == tmp_path / "ose" / "datos.csv"
    assert rutas["metadatos"] == tmp_path / "ose" / "metadatos.csv"
    assert [u for u, _ in vistos] == [
        "https://datos.ose.com.uy/x/reservas_agua.csv",
        "https://datos.ose.com.uy/x/metadata_reservas_sistema_metro.csv",
    ]
    assert all(Path(destino).is_file() for _, destino in vistos)


def test_sello_sale_del_archivo_y_declara_la_url(monkeypatch):
    monkeypatch.setattr(ose_reservas, "recursos_vigentes", _recursos)
    leido = ose_reservas.leer(DATOS)
    s = ose_reservas.sello("datos", DATOS, leido["filas"])
    assert s["sha256"] == hashlib.sha256(DATOS.read_bytes()).hexdigest()
    assert s["bytes"] == DATOS.stat().st_size
    assert s["filas"] == 33
    assert s["url"] == "https://datos.ose.com.uy/x/reservas_agua.csv"
    assert "OSE" in s["fuente"] and "reservas" in s["fuente"]
    meta = ose_reservas.sello("metadatos", METADATOS, url="https://datos.ose.com.uy/x/metadata.csv")
    assert meta["sha256"] == hashlib.sha256(METADATOS.read_bytes()).hexdigest()
    assert meta["filas"] is None
    with pytest.raises(OseReservasInvalido, match="área desconocida"):
        ose_reservas.sello("otra", DATOS)


@pytest.mark.red
def test_contra_el_catalogo_y_los_csv_reales(tmp_path):
    """Medido el 2026-12-17: 5.157 filas de 2012-11-01 a 2026-12-16; 3.346 `-1` en cada columna de
    Canelón Grande y total (desde 2022-01-01); 2 saltos (29/02 de 2016 y 2020); mínimo del total
    1.117.485 m3 el 2023-07-05 y última fila del 2026-12-16 con 80.795.876 m3."""
    r = ose_reservas.recursos_vigentes()
    assert set(r) == {"datos", "metadatos"}
    rutas = ose_reservas.descargar(tmp_path)
    leido = ose_reservas.leer(rutas["datos"])
    assert len(leido["filas"]) >= 5157
    assert (leido["desde"], leido["hasta"]) >= (date(2012, 11, 1), date(2026, 12, 16))
    assert leido["sin_fecha"] == 0
    assert leido["sin_dato"] == {
        "nivel_ps_m": 0,
        "volumen_ps_m3": 0,
        "nivel_cg_m": 3346,
        "volumen_cg_m3": 3346,
        "reserva_metropolitana_m3": 3346,
    }
    assert leido["series"]["nivel_ps_m"]["desde"] == date(2012, 11, 1)
    assert leido["series"]["nivel_cg_m"]["desde"] == date(2022, 1, 1)
    assert leido["series"]["reserva_metropolitana_m3"]["desde"] == date(2022, 1, 1)
    assert len(leido["saltos"]) == 2
    assert leido["saltos"][0] == {"desde": date(2016, 2, 28), "hasta": date(2016, 3, 1)}
    crisis = ose_reservas.entre(leido, date(2023, 6, 20), date(2023, 7, 15))
    assert len(crisis) == 26 and crisis[0]["fecha"] == date(2023, 6, 20)
    minimo = min(
        (f for f in leido["filas"] if f["reserva_metropolitana_m3"] is not None),
        key=lambda f: f["reserva_metropolitana_m3"],
    )
    assert minimo["fecha"] == date(2023, 7, 5)
    assert (minimo["volumen_cg_m3"], minimo["reserva_metropolitana_m3"]) == (0.0, 1117485.0)
    assert ose_reservas.ultimo(leido)["fecha"] >= date(2026, 12, 16)
    fila = next(f for f in leido["filas"] if f["fecha"] == date(2026, 12, 16))
    assert fila["reserva_metropolitana_m3"] == 80795876.0
    s = ose_reservas.sello("datos", rutas["datos"], leido["filas"], url=r["datos"]["url"])
    assert s["sha256"] == hashlib.sha256(rutas["datos"].read_bytes()).hexdigest()
    assert s["filas"] == len(leido["filas"])
    assert rutas["metadatos"].stat().st_size > 0
