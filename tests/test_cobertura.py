"""Hasta qué período llega una copia: el cálculo común y los lectores que ya lo informan. Sin red."""

from __future__ import annotations

import json
import random
from datetime import date, datetime
from pathlib import Path

import pytest

from uydatos import (
    ancap_gas,
    ancap_ventas,
    bcu,
    bps_valores,
    censo,
    cobertura,
    dgi_vencimientos,
    diea_tierra,
    ibge,
    impo_valores,
    indec,
    ine_ims,
    ine_ipc,
    inumet_avisos,
    parlamento,
    registro,
    salida,
    ursea,
)

FIXTURES = Path(__file__).parent / "fixtures"
CAMPOS = set(cobertura.Cobertura.__annotations__)

#: Los lectores con `cobertura_temporal()`. Uno nuevo se suma acá y en `docs/cobertura.md`.
CON_COBERTURA = {
    "ancap_gas",
    "ancap_ventas",
    "bcu",
    "bps_valores",
    "censo",
    "comap",
    "dgi_vencimientos",
    "diea_tierra",
    "ibge",
    "impo_valores",
    "indec",
    "ine_ims",
    "ine_ipc",
    "inumet_avisos",
    "parlamento",
    "ursea",
}


def _rango(c: cobertura.Cobertura) -> tuple:
    return c["estado"], c["granularidad"], c["desde"], c["hasta"]


# --- el cálculo ---------------------------------------------------------------------------------------------------


def test_una_serie_mensual_no_inventa_el_dia():
    c = cobertura.calcular("F", "mensual", {"2025-12": 1.0, "2026-01": 2.0}.items())
    assert _rango(c) == ("disponible", "mensual", "2025-12", "2026-01")
    assert (c["fuente"], c["tipo"], c["parcial"], c["motivo"]) == ("F", "observado", None, None)


def test_una_serie_diaria_da_la_fecha_completa():
    c = cobertura.calcular("F", "diaria", {date(2026, 2, 28): 1, date(2026, 3, 1): 2}.items())
    assert (c["desde"], c["hasta"]) == ("2026-02-28", "2026-03-01")


def test_anual_y_trimestral():
    assert cobertura.calcular("F", "anual", [(2025, 1), (1999, 1)])["desde"] == "1999"
    assert cobertura.calcular("F", "trimestral", [("2025-T4", 1), ("2026-T1", 1)])["hasta"] == "2026-T1"


def test_un_ultimo_periodo_sin_valor_no_es_el_ultimo_dato():
    c = cobertura.calcular("F", "mensual", [("2026-09", None), ("2026-10", 5.0), ("2026-11", None)])
    assert (c["desde"], c["hasta"]) == ("2026-10", "2026-10")


def test_un_cero_es_un_dato():
    assert cobertura.calcular("F", "mensual", [("2026-10", 5.0), ("2026-11", 0)])["hasta"] == "2026-11"


def test_un_periodo_con_un_valor_vacio_y_otro_no_cuenta():
    assert cobertura.calcular("F", "mensual", [("2026-11", None), ("2026-11", 3.0)])["hasta"] == "2026-11"


def test_el_orden_de_las_filas_no_cambia_nada():
    pares = [(date(2026, m, d), 1.0) for m in range(1, 13) for d in (1, 15)]
    esperado = cobertura.calcular("F", "diaria", pares)
    random.Random(0).shuffle(pares)
    assert cobertura.calcular("F", "diaria", pares) == esperado


@pytest.mark.parametrize("pares", [[], [("2026-01", None)]])
def test_sin_ningun_dato_es_desconocido_con_motivo(pares):
    c = cobertura.calcular("F", "mensual", pares, parcial=True)
    assert _rango(c) == ("desconocido", None, None, None)
    assert c["motivo"] and c["parcial"] is None and c["tipo"] is None


@pytest.mark.parametrize(
    "granularidad,periodo",
    [
        ("mensual", "2026-13"),
        ("mensual", "2026-11-01"),
        ("mensual", date(2026, 11, 1)),
        ("diaria", "2026-11-01"),
        ("diaria", datetime(2026, 11, 1, 3)),
        ("trimestral", "2026-T5"),
        ("anual", "2026"),
        ("anual", True),
        ("anual", 26),
        ("anual", None),
    ],
)
def test_un_periodo_de_otra_forma_se_rechaza(granularidad, periodo):
    with pytest.raises(cobertura.CoberturaInvalida, match="no es de una serie"):
        cobertura.calcular("F", granularidad, [(periodo, None)])


def test_granularidad_tipo_y_motivo_se_controlan():
    with pytest.raises(ValueError, match="granularidad"):
        cobertura.calcular("F", "quincenal", [])
    with pytest.raises(ValueError, match="tipo"):
        cobertura.calcular("F", "anual", [], tipo="futuro")
    with pytest.raises(ValueError, match="motivo"):
        cobertura.no_aplica("F", " ")


def test_todos_los_estados_traen_los_mismos_campos():
    for c in (
        cobertura.calcular("F", "anual", [(2026, 1)]),
        cobertura.desconocida("F", "x"),
        cobertura.no_aplica("F", "x"),
    ):
        assert set(c) == CAMPOS


# --- los lectores -------------------------------------------------------------------------------------------------


def test_la_lista_de_lectores_con_cobertura_esta_al_dia():
    declarados = registro.descubrir()
    assert {
        n for n, d in declarados.items() if callable(getattr(d["modulo"], "cobertura_temporal", None))
    } == CON_COBERTURA
    documento = (Path(__file__).parents[1] / "docs" / "cobertura.md").read_text(encoding="utf-8")
    assert not [n for n in declarados if f"`{n}`" not in documento], "docs/cobertura.md tiene que nombrarlos a todos"


def test_ine_ipc_e_ims():
    d = ine_ipc.leer(FIXTURES / "ine_ipc_2022-2026.xlsx")
    assert _rango(ine_ipc.cobertura_temporal(d)) == ("disponible", "mensual", min(d["indice"]), max(d["indice"]))
    assert ine_ipc.cobertura_temporal(d)["fuente"] == ine_ipc.sello(FIXTURES / "ine_ipc_2022-2026.xlsx")["fuente"]
    d = ine_ims.leer(FIXTURES / "ine_ims_base_2008.xls")
    assert ine_ims.cobertura_temporal(d)["hasta"] == max(d["indice"])


def test_ibge_e_indec():
    filas = ibge.leer(FIXTURES / "ibge_ipca_recorte.json")
    assert ibge.cobertura_temporal(filas)["hasta"] == filas[-1]["periodo"]
    filas = indec.leer(FIXTURES / "indec_ipc_nacional_2016-12_a_2017-12.json")
    assert _rango(indec.cobertura_temporal(filas)) == ("disponible", "mensual", "2016-12", "2017-12")


def test_bps_informa_la_ultima_vigencia_y_lo_aclara():
    d = bps_valores.leer(FIXTURES / "bps_20_todos.html", 20)
    c = bps_valores.cobertura_temporal(d)
    assert c["hasta"] == d["filas"][-1]["vigencia"]
    assert "sigue vigente" in c["motivo"]


def test_impo_no_cuenta_los_meses_sin_publicar_y_avisa_si_el_ultimo_esta_incompleto():
    d = impo_valores.leer(FIXTURES / "impo_valores.html")
    c = impo_valores.cobertura_temporal(d)
    assert c["hasta"] == d["filas"][-1]["mes"] and c["hasta"] not in d["sin_publicar"]
    completa = {"mes": "2026-10", "ur": 1.0, "ura": 1.0, "cra": 1.0, "decreto_ur": []}
    sin_cra = {**completa, "mes": "2026-11", "cra": None}
    assert impo_valores.cobertura_temporal({"filas": [completa]})["parcial"] is False
    assert impo_valores.cobertura_temporal({"filas": [completa, sin_cra]})["parcial"] is True
    solo_decreto = {"mes": "2026-12", "ur": None, "ura": None, "cra": None, "decreto_ur": ["1/026"]}
    assert impo_valores.cobertura_temporal({"filas": [completa, solo_decreto]})["hasta"] == "2026-10"


def test_dgi_es_prospectivo():
    d = dgi_vencimientos.leer(FIXTURES / "dgi_vencimientos.html")
    c = dgi_vencimientos.cobertura_temporal(d)
    assert (c["estado"], c["granularidad"], c["tipo"]) == ("disponible", "diaria", "prospectivo")
    assert c["desde"] >= f"{d['anio']}-01-01" and c["hasta"] > c["desde"]


def test_inumet_avisos_es_prospectivo_y_sin_avisos_lo_dice():
    avisos = inumet_avisos.leer(FIXTURES / "inumet_avisos.json")
    c = inumet_avisos.cobertura_temporal(avisos)
    assert c["tipo"] == "prospectivo"
    assert c["hasta"] == max(a["vence"] for a in avisos).isoformat()
    assert c["desde"] == min(a["emitido"] for a in avisos).isoformat()
    vacia = inumet_avisos.cobertura_temporal([])
    assert vacia["estado"] == "desconocido" and "avisos" in vacia["motivo"]


def test_diea_dice_si_al_ultimo_anio_le_falta_un_semestre():
    filas = diea_tierra.leer(FIXTURES / "diea_compraventas_por_semestre_anio_y_departamento.xlsx", "compraventas")
    c = diea_tierra.cobertura_temporal(filas, "compraventas")
    assert (c["granularidad"], c["hasta"]) == ("anual", str(max(f["anio"] for f in filas)))
    base = {"anio": 2026, "semestre": 1, "monto_usd": 1.0}
    assert diea_tierra.cobertura_temporal([base], "compraventas")["parcial"] is True
    assert diea_tierra.cobertura_temporal([base, {**base, "semestre": 2}], "compraventas")["parcial"] is False
    assert diea_tierra.cobertura_temporal([{**base, "semestre": None}], "compraventas")["parcial"] is None


def test_ancap_ventas_no_cuenta_una_cantidad_vacia_y_conserva_su_cobertura_de_meses():
    fila = {
        "mercado": "M",
        "anio": 2026,
        "mes": 9,
        "familia": "F",
        "linea": "L",
        "bandera": "B/N",
        "cantidad": 3.0,
        "unidad": "Miles de m3",
    }
    filas = [fila, {**fila, "mes": 10, "cantidad": None}, {**fila, "anio": 2025, "mes": 2}]
    assert _rango(ancap_ventas.cobertura_temporal(filas)) == ("disponible", "mensual", "2025-02", "2026-09")
    assert set(ancap_ventas.resumen(filas)["cobertura"]) == {2025, 2026}


def test_ancap_gas_cuenta_un_cero_y_no_un_mes_sin_volumen():
    fila = {
        "anio": 2026,
        "mes": 9,
        "zona": "LITORAL",
        "transporte_firme_m3": None,
        "transporte_interrumpible_m3": 0,
        "gas_consumido_m3": None,
    }
    sin_interrumpible = {
        **fila,
        "mes": 10,
        "zona": "SUR",
        "transporte_firme_m3": 5,
        "transporte_interrumpible_m3": None,
        "gas_consumido_m3": 5,
    }
    sin_volumen = {
        **fila,
        "mes": 11,
        "transporte_firme_m3": None,
        "transporte_interrumpible_m3": None,
        "gas_consumido_m3": None,
    }
    c = ancap_gas.cobertura_temporal([sin_volumen, fila, sin_interrumpible])
    assert _rango(c) == ("disponible", "mensual", "2026-09", "2026-10")
    assert c["fuente"] == "ANCAP, ventas de gas natural"
    assert (c["tipo"], c["parcial"]) == ("observado", None)


def test_ursea_en_sus_tres_archivos():
    ppi = {"filas": [{"vigencia": "2026-11", "sin_impuestos": 1.0}, {"vigencia": "2026-12", "sin_impuestos": 2.0}]}
    assert ursea.cobertura_temporal(ppi, "ppi")["hasta"] == "2026-12"
    componentes = [{"vigencia": "2026-10", "total_precio_ex_planta_1": 5.0}]
    assert ursea.cobertura_temporal(componentes, "componentes")["hasta"] == "2026-10"
    ex = {"precios": {("2026-10", "G"): {"valor": 1.0}, ("2026-11", "G"): {"valor": None}}}
    assert ursea.cobertura_temporal(ex, "ex_planta")["hasta"] == "2026-10"
    with pytest.raises(ValueError):
        ursea.cobertura_temporal(ppi, "otra")


def test_parlamento_segun_lo_que_trae_cada_archivo():
    dias = [{"fecha": date(2026, 3, 2)}, {"fecha": date(2025, 2, 15)}]
    assert _rango(parlamento.cobertura_temporal(dias, "pedidos-informes")) == (
        "disponible",
        "diaria",
        "2025-02-15",
        "2026-03-02",
    )
    leyes = {"leyes": dias[:1], "en_conflicto": dias[1:], "sin_numero": [{"fecha": date(2030, 1, 1)}]}
    assert parlamento.cobertura_temporal(leyes, "leyes")["desde"] == "2025-02-15"
    c = parlamento.cobertura_temporal([{"nombre": "X"}], "asistencias-senado")
    assert c["estado"] == "desconocido" and "legislatura" in c["motivo"]


def test_censo_no_es_una_serie():
    c = censo.cobertura_temporal()
    assert c["estado"] == "no aplica" and "2023" in c["motivo"]


def test_bcu_la_ur_puede_tener_un_dia_futuro_y_se_aclara():
    serie = {date(2026, 11, 30): 1.0, date(2026, 12, 31): 2.0}
    assert bcu.cobertura_temporal(serie, 2225)["motivo"] is None
    ur = bcu.cobertura_temporal(serie, 9900)
    assert ur["hasta"] == "2026-12-31" and "adelantado" in ur["motivo"]


# --- la salida ----------------------------------------------------------------------------------------------------


def test_sin_cobertura_el_json_es_el_de_siempre():
    t = salida.series({"ipc": {"2026-11": 1.0}}, fecha="mes")
    assert list(json.loads(salida.a_json(t))) == ["columnas", "filas", "sello"]
    c = cobertura.calcular("F", "mensual", [("2026-11", 1.0)])
    assert json.loads(salida.a_json(t, None, c))["cobertura"] == c


def test_filtrar_un_rango_viejo_no_cambia_hasta_donde_llega_la_copia(capfdbinary):
    ruta = FIXTURES / "ine_ipc_2022-2026.xlsx"
    meses = sorted(ine_ipc.leer(ruta)["indice"])
    assert ine_ipc.main(["ver", str(ruta), meses[0], meses[1], "--formato", "json"]) == 0
    d = json.loads(capfdbinary.readouterr().out)
    assert d["filas"][-1]["fecha"] == meses[1]
    assert d["cobertura"]["hasta"] == meses[-1]
