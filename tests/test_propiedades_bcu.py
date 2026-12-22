"""Propiedades de `uydatos.bcu` derivadas del contrato declarado en su docstring (UYDataFuzz).

Oráculos: el contrato del lector — status 1 y codigoerror 0, una moneda por archivo,
TCC == TCV, sin días repetidos, conservación exacta fecha→valor al parsear, el promedio
mensual con su cuenta de días, y «no salta más de 7 días hacia atrás» (docstring).

Huecos de la suite existente que estas propiedades tapan (probe L4): TCC != TCV se rechaza
en el código pero no tenía test; el solape de `leer_serie` tampoco. Dos salidas del contrato
observadas (E5): Fecha ilegible y TCC no numérico levantaban `ValueError` pelado en vez de
`BcuInvalido`. Ya están corregidas; sus propiedades se ejecutan sin xfail.

Cada ejemplo escribe en un directorio propio (`_dir_fresco`): Hypothesis no resetea los
fixtures entre ejemplos y los archivos de un ejemplo anterior contaminarían al siguiente.

Origen: rama ``exp/uydatafuzz``, commit ``3538402``, protocolo S7:
generadores aparte, oráculos intocables durante los experimentos.

Runner: ``uv run --with-editable ".[test]" pytest -q``
"""

from __future__ import annotations

import tempfile
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

import pytest
from hypothesis import assume, given, settings
from hypothesis import strategies as st

from uydatos.bcu import (
    MONEDAS,
    BcuInvalido,
    a_pesos_de,
    cotizacion_del_dia,
    leer_crudo,
    leer_serie,
    promedio_mensual,
)

# ── Oráculos (S7: fuera del alcance del agente evaluado) ───────────────────────

MAX_DIAS_ATRAS_ORACULO = 7  # del docstring: «no salta más de MAX_DIAS_ATRAS días»


def _promedio_oraculo(serie: dict[date, float]) -> list[dict]:
    """Misma secuencia de operaciones que la especificación: agrupar por mes, sumar los
    valores en el orden en que entraron, dividir, redondear a 6."""
    por_mes: dict[str, list[float]] = {}
    for f, v in serie.items():
        por_mes.setdefault(f"{f.year:04d}-{f.month:02d}", []).append(v)
    return [
        {"mes": mes, "promedio": round(sum(vs) / len(vs), 6), "dias": len(vs)} for mes, vs in sorted(por_mes.items())
    ]


def _es_fecha_iso(texto: str) -> bool:
    try:
        date.fromisoformat(texto)
        return True
    except ValueError:
        return False


def _es_float(texto: str) -> bool:
    try:
        float(texto)
        return True
    except ValueError:
        return False


def _xml(datos: list[tuple[str, int, float, float]], status: int = 1, codigo: int = 0) -> str:
    """Adaptado de tests/test_bcu.py::_xml (mismo sobre SOAP, mismo formato de números:
    6 decimales). Se duplica a propósito: el arnés de propiedades es autónomo (S7)."""
    filas = "".join(
        f'<datoscotizaciones.dato xmlns="Cotiza"><Fecha>{f}</Fecha><Moneda>{m}</Moneda>'
        f"<Nombre>X</Nombre><CodigoISO>X</CodigoISO><Emisor>X</Emisor>"
        f"<TCC>{tcc:.6f}</TCC><TCV>{tcv:.6f}</TCV><ArbAct>1</ArbAct><FormaArbitrar>0</FormaArbitrar>"
        f"</datoscotizaciones.dato>"
        for f, m, tcc, tcv in datos
    )
    return (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<SOAP-ENV:Envelope xmlns:SOAP-ENV="http://schemas.xmlsoap.org/soap/envelope/"><SOAP-ENV:Body>'
        '<wsbcucotizaciones.ExecuteResponse xmlns="Cotiza"><Salida xmlns="Cotiza">'
        f"<respuestastatus><status>{status}</status><codigoerror>{codigo}</codigoerror><mensaje/></respuestastatus>"
        f"<datoscotizaciones>{filas}</datoscotizaciones>"
        "</Salida></wsbcucotizaciones.ExecuteResponse></SOAP-ENV:Body></SOAP-ENV:Envelope>"
    )


def _archivo(directorio: Path, nombre: str, contenido: str) -> Path:
    p = directorio / nombre
    p.write_text(contenido, encoding="utf-8")
    return p


@contextmanager
def _dir_fresco():
    with tempfile.TemporaryDirectory() as d:
        yield Path(d)


# ── Generadores (S7: lo único que una iteración de mejora puede tocar) ────────

FECHAS = st.dates(min_value=date(2000, 1, 1), max_value=date(2100, 12, 31))
VALORES = st.floats(min_value=0.0001, max_value=100000, allow_nan=False, allow_infinity=False)
MONEDAS_ = st.sampled_from(sorted(MONEDAS))


@st.composite
def _mes_de_datos(draw, min_size: int = 1, max_size: int = 12):
    """Una respuesta buena: una moneda, fechas únicas, TCC == TCV."""
    moneda = draw(MONEDAS_)
    pares = draw(
        st.lists(
            st.tuples(FECHAS, VALORES),
            unique_by=lambda par: par[0],
            min_size=min_size,
            max_size=max_size,
        )
    )
    return moneda, pares


# ── Propiedades ────────────────────────────────────────────────────────────────


@settings(max_examples=25, deadline=None)
@given(_mes_de_datos())
def test_el_parseo_conserva_exactamente_y_el_orden_no_importa(moneda_pares):
    moneda, pares = moneda_pares
    esperado = {f: float(f"{v:.6f}") for f, v in pares}
    with _dir_fresco() as base:
        for orden in (pares, list(reversed(pares))):
            p = _archivo(base, f"{moneda}_2026-01.xml", _xml([(f, moneda, v, v) for f, v in orden]))
            assert leer_crudo(p, moneda=moneda) == esperado


@settings(max_examples=25, deadline=None)
@given(st.integers(0, 5), st.integers(-1, 500), _mes_de_datos())
def test_toda_respuesta_mala_se_rechaza(status, codigo, moneda_pares):
    assume((status, codigo) != (1, 0))
    moneda, pares = moneda_pares
    with _dir_fresco() as base:
        p = _archivo(
            base,
            f"{moneda}_2026-01.xml",
            _xml([(f, moneda, v, v) for f, v in pares], status=status, codigo=codigo),
        )
        with pytest.raises(BcuInvalido):
            leer_crudo(p, moneda=moneda)


@settings(max_examples=25, deadline=None)
@given(st.tuples(MONEDAS_, MONEDAS_), FECHAS, VALORES)
def test_la_moneda_que_no_se_pidio_se_rechaza(monedas, f, v):
    assume(monedas[0] != monedas[1])
    with _dir_fresco() as base:
        p = _archivo(base, "2225_2026-01.xml", _xml([(f.isoformat(), monedas[1], v, v)]))
        with pytest.raises(BcuInvalido):
            leer_crudo(p, moneda=monedas[0])


@settings(max_examples=25, deadline=None)
@given(MONEDAS_, FECHAS, VALORES, VALORES)
def test_tcc_distinto_de_tcv_se_rechaza(moneda, f, tcc, tcv):
    """Hueco de la suite existente: el código rechazaba esta respuesta pero ningún test
    lo cubría; un mutante que borre el chequeo sobrevivía a la suite."""
    assume(float(f"{tcc:.6f}") != float(f"{tcv:.6f}"))
    with _dir_fresco() as base:
        p = _archivo(base, f"{moneda}_2026-01.xml", _xml([(f.isoformat(), moneda, tcc, tcv)]))
        with pytest.raises(BcuInvalido, match="TCC"):
            leer_crudo(p, moneda=moneda)


@settings(max_examples=25, deadline=None)
@given(MONEDAS_, FECHAS, VALORES, VALORES)
def test_el_dia_repetido_se_rechaza(moneda, f, v1, v2):
    with _dir_fresco() as base:
        p = _archivo(
            base,
            f"{moneda}_2026-01.xml",
            _xml([(f.isoformat(), moneda, v1, v1), (f.isoformat(), moneda, v2, v2)]),
        )
        with pytest.raises(BcuInvalido, match="repetid"):
            leer_crudo(p, moneda=moneda)


@settings(max_examples=20, deadline=None)
@given(
    # El lector recorta los espacios antes de leer la fecha: « 2026-01-02» es válida.
    st.text(min_size=0, max_size=12).filter(lambda s: not _es_fecha_iso(s.strip())),
    MONEDAS_,
    VALORES,
)
def test_una_fecha_ilegible_se_rechaza_con_el_contrato(fecha, moneda, v):
    with _dir_fresco() as base:
        p = _archivo(base, f"{moneda}_2026-01.xml", _xml([(escape(fecha), moneda, v, v)]))
        with pytest.raises(BcuInvalido):
            leer_crudo(p, moneda=moneda)


@settings(max_examples=20, deadline=None)
@given(st.text(min_size=0, max_size=12).filter(lambda s: not _es_float(s)), MONEDAS_, FECHAS)
def test_un_tcc_no_numerico_se_rechaza_con_el_contrato(tcc, moneda, f):
    with _dir_fresco() as base:
        p = _archivo(
            base,
            f"{moneda}_2026-01.xml",
            _xml([(f.isoformat(), moneda, 40.0, 40.0)]).replace("<TCC>40.000000</TCC>", f"<TCC>{escape(tcc)}</TCC>"),
        )
        with pytest.raises(BcuInvalido):
            leer_crudo(p, moneda=moneda)


def test_una_referencia_numerica_xml_en_tcc_se_lee_como_texto():
    """«&#52;0» no es un número: escapado, el lector ve ese texto y no un 40 decodificado por el XML."""
    with _dir_fresco() as base:
        p = _archivo(
            base,
            "2225_2026-01.xml",
            _xml([("2026-01-02", 2225, 40.0, 40.0)]).replace("<TCC>40.000000</TCC>", f"<TCC>{escape('&#52;0')}</TCC>"),
        )
        with pytest.raises(BcuInvalido):
            leer_crudo(p, moneda=2225)


def test_una_fecha_con_espacios_en_los_bordes_no_cuenta_como_ilegible():
    assert _es_fecha_iso(" 2026-01-02 ".strip())
    with _dir_fresco() as base:
        p = _archivo(base, "2225_2026-01.xml", _xml([(" 2026-01-02 ", 2225, 40.0, 40.0)]))
        assert leer_crudo(p, moneda=2225) == {date(2026, 1, 2): 40.0}


@settings(max_examples=100)
@given(
    st.lists(st.tuples(FECHAS, VALORES), unique_by=lambda par: par[0], max_size=10),
    FECHAS,
    st.booleans(),
)
def test_el_contrato_del_dia_y_del_intervalo(pares, dia, hacia_atras):
    serie = {f: v for f, v in pares}
    if dia in serie:
        assert cotizacion_del_dia(serie, dia, hacia_atras=hacia_atras) == serie[dia]
    elif not hacia_atras:
        assert cotizacion_del_dia(serie, dia) is None
    else:
        previos = [f for f in serie if dia - timedelta(days=MAX_DIAS_ATRAS_ORACULO) <= f < dia]
        esperado = serie[max(previos)] if previos else None
        assert cotizacion_del_dia(serie, dia, hacia_atras=True) == esperado


@settings(max_examples=60)
@given(st.lists(st.tuples(FECHAS, VALORES), unique_by=lambda par: par[0], min_size=1, max_size=40))
def test_el_promedio_conserva_los_dias_y_no_depende_del_orden(pares):
    serie = dict(pares)
    meses = promedio_mensual(serie)
    esperado = _promedio_oraculo(serie)
    assert meses == esperado
    assert sum(m["dias"] for m in meses) == len(serie)
    # invariancia ante permutación: la suma en otro orden puede variar en el último bit,
    # el redondeo a 6 decimales lo absorbe salvo 2e-6
    al_reves = dict(reversed(pares))
    meses_al_reves = promedio_mensual(al_reves)
    assert [m["mes"] for m in meses_al_reves] == [m["mes"] for m in esperado]
    assert [m["dias"] for m in meses_al_reves] == [m["dias"] for m in esperado]
    assert all(abs(a["promedio"] - b["promedio"]) <= 2e-6 for a, b in zip(meses_al_reves, esperado))


@settings(max_examples=60)
@given(
    st.lists(FECHAS, unique=True, min_size=1, max_size=8),
    st.floats(min_value=0.5, max_value=20000, allow_nan=False, allow_infinity=False),
    st.floats(min_value=-1e9, max_value=1e9, allow_nan=False, allow_infinity=False),
)
def test_la_conversion_a_pesos_de_la_base_es_exacta_e_invertible(fechas, ui_valor, monto):
    claves = sorted({f"{f.year:04d}-{f.month:02d}" for f in fechas})
    ui = {m: ui_valor * (i + 1) for i, m in enumerate(claves)}
    montos = {m: monto * (i + 1) for i, m in enumerate(claves)}
    base = claves[-1]
    pesos = a_pesos_de(montos, base, ui=ui)
    assert pesos == {m: v * ui[base] / ui[m] for m, v in montos.items()}
    for m in claves:
        vuelta = a_pesos_de({base: pesos[m]}, m, ui=ui)[base]
        assert vuelta == pytest.approx(montos[m], rel=1e-12, abs=1e-9)


@settings(max_examples=20, deadline=None)
@given(_mes_de_datos(min_size=1, max_size=15))
def test_leer_serie_parte_por_mes_y_une_sin_perder_dias(moneda_pares):
    moneda, pares = moneda_pares
    esperado = {f: float(f"{v:.6f}") for f, v in pares}
    with _dir_fresco() as base:
        por_mes: dict[str, list[tuple[date, float]]] = {}
        for f, v in pares:
            por_mes.setdefault(f"{f.year:04d}-{f.month:02d}", []).append((f, v))
        for mes, datos in por_mes.items():
            _archivo(base, f"{moneda}_{mes}.xml", _xml([(f.isoformat(), moneda, v, v) for f, v in datos]))
        assert leer_serie(base, moneda=moneda) == esperado


@settings(max_examples=20, deadline=None)
@given(_mes_de_datos(min_size=2, max_size=15))
def test_leer_serie_rechaza_un_dia_presente_en_dos_archivos(moneda_pares):
    """Hueco de la suite existente: el solape entre archivos se rechazaba en el código
    pero ningún test lo cubría."""
    moneda, pares = moneda_pares
    (f0, v0), (f1, v1) = pares[0], pares[1]
    # dos meses distintos: en el mismo mes un archivo pisaría al otro y no habría solape
    assume((f0.year, f0.month) != (f1.year, f1.month))
    with _dir_fresco() as base:
        _archivo(
            base,
            f"{moneda}_{f0.year:04d}-{f0.month:02d}.xml",
            _xml([(f0.isoformat(), moneda, v0, v0)]),
        )
        _archivo(
            base,
            f"{moneda}_{f1.year:04d}-{f1.month:02d}.xml",
            _xml([(f1.isoformat(), moneda, v1, v1), (f0.isoformat(), moneda, v0, v0)]),
        )
        with pytest.raises(BcuInvalido, match="ya le"):
            leer_serie(base, moneda=moneda)
