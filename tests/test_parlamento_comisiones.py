"""`parlamento_comisiones` sin red. El marcado es el medido el 13/12/2026; los textos son inventados."""

from __future__ import annotations

import json
from datetime import date

import pytest

from uydatos import parlamento_comisiones as pc
from uydatos import red

FICHA = """<div><div class="text-uppercase">Tipo de Comisión</div><div>ESPECIAL</div>
<div>Correo Electrónico:&nbsp;<span>comision@parlamento.gub.uy     </span></div></div>
<div><div>Se Reúne Los</div><div>Martes del 1º al 18 de cada mes, hora 09:00.
</div></div>"""

ITEM = """<div class="actuacion-item border"><div class="d-flex"><span class="fw-bold text-primary fs-6">{fecha}</span>
<span class="badge">
  Acta N° {acta}
</span><a href="/documentosyleyes/documentos/versiones-taquigraficas/representantes/50/{acta}/0">Ver versión</a></div>
<div class="actuacion-composicion small"><span>Miembros:</span><a href="/x">Persona</a></div>{bloques}</div>"""
TRATADOS = """<div class="mb-2"><span class="text-muted small text-uppercase fw-semibold">Asuntos tratados:</span>
<ul><li class="mb-1"><span class="fw-semibold">PROYECTO DE LEY</span>
<a href="/documentosyleyes/ficha-asunto/174729">Instituto de ejemplo</a> <span class="text-muted">(3106/2026)</span>
<div><strong>Tratamiento en comisión:</strong><div>Asistieron por la Gremial de Ejemplo.<br />
Se hacen cambios.</div></div></li></ul></div>"""
TEMAS = """<div class="mb-2"><span class="text-muted small text-uppercase fw-semibold">Temas tratados:</span>
<p class="small">Recibir a la Cámara de Ejemplo.</p></div>"""


def _pagina(*items: str, total: int | None = None) -> bytes:
    pie = f"<div>Mostrando <strong>{len(items)}</strong> de <strong>{total or len(items)}</strong> resultados</div>"
    return ('<div class="comision-actuacion-wrapper">' + "".join(items) + pie + "</div>").encode()


def test_una_actuacion_trae_fecha_asunto_y_quien_asistio():
    html = _pagina(
        ITEM.format(fecha="Martes, Diciembre 8, 2026 - 09:15 - 09:21", acta=28, bloques=TRATADOS + TEMAS), total=30
    )
    r = pc.leer_actuaciones(html)
    assert r["total"] == 30
    (a,) = r["actuaciones"]
    assert a == {
        "fecha": "2026-12-08",
        "acta": 28,
        "version_taquigrafica": "https://parlamento.gub.uy/documentosyleyes/documentos/versiones-taquigraficas/representantes/50/28/0",
        "asuntos": [
            {
                "tipo": "PROYECTO DE LEY",
                "titulo": "Instituto de ejemplo",
                "carpeta": "3106/2026",
                "asunto": 174729,
                "tratamiento": "Asistieron por la Gremial de Ejemplo. Se hacen cambios.",
            }
        ],
        "temas": "Recibir a la Cámara de Ejemplo.",
        "entrados": [],
    }


def test_sin_actividad_es_vacio_y_no_un_error():
    html = "<div class='comision-actuacion-wrapper'>No se encontró actividad para esta comisión en el período.</div>"
    assert pc.leer_actuaciones(html.encode()) == {"total": 0, "actuaciones": []}


@pytest.mark.parametrize(
    "cuerpo", [b"<html><body>Error</body></html>", b"<div class='comision-actuacion-wrapper'></div>"]
)
def test_una_pagina_que_cambio_de_forma_no_es_una_comision_sin_actas(cuerpo):
    with pytest.raises(pc.ComisionInvalida):
        pc.leer_actuaciones(cuerpo)


def test_una_actuacion_sin_fecha_rechaza():
    with pytest.raises(pc.ComisionInvalida, match="fecha"):
        pc.leer_actuaciones(_pagina(ITEM.format(fecha="pronto", acta=1, bloques="")))


def test_la_ficha_da_el_correo_y_cuando_se_reune():
    assert pc.leer_ficha(FICHA.encode()) == {
        "tipo": "ESPECIAL",
        "correo": "comision@parlamento.gub.uy",
        "se_reune": "Martes del 1º al 18 de cada mes, hora 09:00.",
    }


def test_la_citacion_da_el_orden_del_dia_en_renglones():
    html = (
        '<div class="views-field views-field-CC-fecha"><span>Fecha: </span></div>'
        '<div class="views-field views-field-OrdenDelDia"><h6>Orden del Día: </h6>'
        '<p class="field-content">1º.- UNO. (C/1/2026).<br> 2º.- DOS. (C/2/2026).</p></div>'
    )
    assert pc.leer_citacion(html.encode()) == {"orden_del_dia": "1º.- UNO. (C/1/2026).\n2º.- DOS. (C/2/2026)."}


def test_las_comisiones_vigentes_son_las_de_cese_vacio_o_futuro():
    filas = [
        {
            "Codigo": "1",
            "Codigo_Cuerpo": "CRR",
            "Tipo": "Permanente   ",
            "Comision": "A",
            "Creacion": "1985-02-14",
            "Cese": "",
        },
        {
            "Codigo": "2",
            "Codigo_Cuerpo": "CRR",
            "Tipo": "Especial",
            "Comision": "B",
            "Creacion": "2025-03-05",
            "Cese": "2030-02-14",
        },
        {
            "Codigo": "3",
            "Codigo_Cuerpo": "CRR",
            "Tipo": "Especial",
            "Comision": "C",
            "Creacion": "1985-03-10",
            "Cese": "1991-12-04",
        },
    ]
    r = pc.leer_comisiones(json.dumps(filas).encode(), hoy=date(2026, 12, 13))
    assert [(c["codigo"], c["vigente"], c["tipo"]) for c in r] == [
        (1, True, "Permanente"),
        (2, True, "Especial"),
        (3, False, "Especial"),
    ]


def test_las_citaciones_dicen_cuales_estan_anuladas_y_el_plenario_no_es_comision():
    base = {"Cuerpo": "CRR", "Sala": "SALA 8 &quot;X&quot;", "Actividad": "A", "Cms_Nombre": "A"}
    filas = [
        {
            **base,
            "CC_Anulada": "1",
            "Cms_Codigo": "212",
            "FechaHora": "2026-12-01T12:00:00-0300",
            "link_citacion": "http://parlamento.gub.uy/camarasycomisiones/representantes"
            "/comisiones/212/comision-citaciones/70241 ",
        },
        {
            **base,
            "CC_Anulada": "0",
            "Cms_Codigo": "0",
            "FechaHora": "2026-12-01T09:00:00-0300",
            "link_citacion": "",
            "Cms_Nombre": "",
            "Actividad": "Plenario",
        },
    ]
    r = pc.leer_citaciones(json.dumps(filas).encode())
    assert [(c["fecha_hora"], c["comision_codigo"], c["comision"], c["anulada"]) for c in r] == [
        ("2026-12-01T09:00", None, "Plenario", False),
        ("2026-12-01T12:00", 212, "A", True),
    ]
    assert r[1]["sala"] == 'SALA 8 "X"'
    assert (
        r[1]["url"]
        == "https://parlamento.gub.uy/camarasycomisiones/representantes/comisiones/212/comision-citaciones/70241"
    )


def test_los_asuntos_a_estudio():
    fila = {
        "Código asunto": 176466,
        "Tipo": "PROYECTO DE LEY",
        "Título": "T",
        "Carpeta": "3640/2026",
        "Iniciantes": "Una Persona",
        "Destinado": "24/11/2026",
        "Última actuación": "",
    }
    (a,) = pc.leer_asuntos(json.dumps([fila]).encode())
    assert a == {
        "asunto": 176466,
        "tipo": "PROYECTO DE LEY",
        "titulo": "T",
        "carpeta": "3640/2026",
        "iniciantes": "Una Persona",
        "destinado": "2026-11-24",
        "ultima_actuacion": None,
    }


def test_el_nodo_sale_de_la_ficha_y_uno_solo(monkeypatch):
    html = b'<div data-comision-tab-url="/comisiones/ajax/889491/ficha"></div>'
    monkeypatch.setattr(red, "pedir", lambda url, **kw: html)
    assert pc.nodo("diputados", 1278) == 889491
    monkeypatch.setattr(red, "pedir", lambda url, **kw: b"<html></html>")
    with pytest.raises(pc.ComisionInvalida):
        pc.nodo("diputados", 1278)


@pytest.mark.parametrize("camara", ["asamblea", ""])
def test_la_camara_es_senado_o_diputados(camara):
    with pytest.raises(pc.ComisionInvalida):
        pc.url_comisiones(camara)


def test_el_orden_del_dia_solo_se_pide_a_parlamento():
    with pytest.raises(pc.ComisionInvalida):
        pc.citacion("https://otro.example/comision-citaciones/1")


ENTRADOS = """<div class="mb-2"><span class="text-muted small text-uppercase fw-semibold">Asuntos entrados:</span>
<ul><li class="mb-1"><span class="fw-semibold">Asunto Nro. 175031 -</span> <span class="fw-semibold">NOTA |</span>
<a href="/documentosyleyes/ficha-asunto/175031">Una gremial solicita audiencia.</a></li></ul></div>"""


def test_los_entrados_traen_las_notas_que_piden_audiencia_con_su_tipo():
    html = _pagina(ITEM.format(fecha="Martes, Diciembre 1, 2026 - 09:00 - 10:00", acta=27, bloques=ENTRADOS))
    (a,) = pc.leer_actuaciones(html)["actuaciones"]
    assert a["asuntos"] == []
    assert a["entrados"] == [
        {
            "tipo": "NOTA",
            "titulo": "Una gremial solicita audiencia.",
            "carpeta": None,
            "asunto": 175031,
            "tratamiento": None,
        }
    ]


@pytest.mark.parametrize("fecha", ["2026-13-40T29:70:00-0300", "2026-02-30T09:00:00-0300", "mañana"])
def test_una_fecha_u_hora_imposible_rechaza_la_citacion(fecha):
    fila = {"CC_Anulada": "0", "Cms_Codigo": "1", "FechaHora": fecha, "Cms_Nombre": "A"}
    with pytest.raises(pc.ComisionInvalida, match="fecha"):
        pc.leer_citaciones(json.dumps([fila]).encode())


@pytest.mark.parametrize("destinado", ["31/02/2026", "pronto"])
def test_un_destinado_ilegible_no_se_convierte_en_vacio_ni_en_otra_fecha(destinado):
    fila = {"Código asunto": 1, "Tipo": "NOTA", "Título": "T", "Carpeta": "1/2026", "Destinado": destinado}
    with pytest.raises(pc.ComisionInvalida, match="fecha"):
        pc.leer_asuntos(json.dumps([fila]).encode())


# --- Nota de origen: comisiones y citaciones están en el catálogo con `odc-uy` ----------------------


@pytest.mark.parametrize(
    "que, camara, dataset",
    [
        ("comisiones", "senado", "parlamento-del-uruguay-comisiones-de-la-camara-de-senadores"),
        ("comisiones", "diputados", "parlamento-del-uruguay-comisiones-de-la-camara-de-representantes"),
        ("citaciones", "senado", "parlamento-del-uruguay-actividades-del-senado"),
        ("citaciones", "diputados", "parlamento-del-uruguay-actividades-de-la-camara-de-representantes"),
    ],
)
def test_origen_pregunta_al_catalogo_por_el_dataset_de_cada_camara(que, camara, dataset, monkeypatch):
    from uydatos import catalogo

    pedidos = []

    def origen(d, *, base=catalogo.ACCIONES):
        pedidos.append((d, base))
        return {"proveedor": "Parlamento del Uruguay", "licencia": "odc-uy", "licencia_url": None}

    monkeypatch.setattr(catalogo, "origen", origen)
    assert pc.origen(que, camara)["licencia"] == "odc-uy"
    assert pedidos == [(dataset, catalogo.ACCIONES)]


@pytest.mark.parametrize("que", ["ficha", "citacion", "asuntos", "actuaciones"])
def test_lo_que_se_lee_del_sitio_no_tiene_origen_en_el_catalogo(que, monkeypatch):
    """La ficha, la citación, los asuntos y las actas no están en el catálogo: rige el aviso del sitio,
    que reserva todos los derechos. Se rechaza en vez de prestarles la licencia de otro dataset."""
    from uydatos import catalogo

    monkeypatch.setattr(catalogo, "origen", lambda *a, **k: pytest.fail("no debía salir a la red"))
    with pytest.raises(pc.ComisionInvalida, match="no está en el catálogo"):
        pc.origen(que, "senado")


def test_origen_rechaza_una_camara_desconocida_antes_de_salir_a_la_red(monkeypatch):
    from uydatos import catalogo

    monkeypatch.setattr(catalogo, "origen", lambda *a, **k: pytest.fail("no debía salir a la red"))
    with pytest.raises(pc.ComisionInvalida):
        pc.origen("comisiones", "asamblea")
