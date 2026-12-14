"""`arce_adjudicaciones` sin red. La forma del RSS y del detalle es la medida el 2026-12-14; los textos son
inventados, salvo la trampa de la tarifa por hora, que reproduce la forma de un caso real. Los RUT de las
fixtures tienen el dígito verificador mal a propósito: el repo no versiona uno válido."""

from __future__ import annotations

from datetime import date

import pytest

from uydatos import arce_adjudicaciones as a
from uydatos import red, rut

ITEM_RSS = (
    "<item><title>{proc} - Intendencia de Ejemplo | Intendencia de Ejemplo</title>"
    "<description><![CDATA[Compra de pruebas<br/>Publicado:&nbsp;{pub}hs]]></description>"
    "<link>https://www.comprasestatales.gub.uy/consultas/detalle/id/{id}</link></item>"
)


def _rss(tmp_path, *items: str):
    ruta = tmp_path / "adj.xml"
    ruta.write_text(
        '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Consulta de publicaciones</title>'
        + "".join(items)
        + "</channel></rss>",
        encoding="utf-8",
    )
    return ruta


def _cabecera(**campos: str) -> str:
    return "".join(
        f'<ul class="list-inline buy-detail-list"><li class="col-md-6">{k}:</li>'
        f'<li class="col-md-6"><strong>{v}</strong></li></ul>'
        for k, v in campos.items()
    )


def _item(n: int, nombre: str, tipo: str, doc: str, cantidad: str, precio: str, total: str, variacion="") -> str:
    var = f'<ul class="list-inline"><li>Variación:</li><li><strong>{variacion}</strong></li></ul>' if variacion else ""
    return (
        '<div class="row item paginator-items"><div class="desc-item"><h3>'
        f'<span class="buy-item-title-small">Ítem Nº&nbsp;{n}</span>&nbsp; ARTICULO {n}&nbsp;'
        f'<span class="cod-art">(Cód. Artículo 10{n})</span></h3>'
        f'<h4 class="provider-name">Proveedor:&nbsp;<strong>{nombre}</strong>&nbsp;<span>({tipo} {doc})</span></h4>'
        f"{var}"
        f'<ul class="list-inline"><li>Cantidad:</li><li><strong> {cantidad}</strong></li>'
        f"<li>Precio unitario sin impuestos:</li><li><strong> {precio}</strong></li>"
        f"<li>Monto total con impuestos:</li><li><strong> {total}</strong></li></ul></div></div>"
    )


def _detalle(tmp_path, cabecera: str, items: str = "", paginacion: str = "1 |", nombre="d.html"):
    ruta = tmp_path / nombre
    ruta.write_text(
        "<html><head><title>ARCE | Licitación Abreviada 9/2026</title></head><body>"
        '<a href="/consultas/detalle/id/1234567/mostrar-llamado/1">Ver</a>'
        "<h2>Licitación Abreviada 9/2026&nbsp; Intendencia de Ejemplo | Dirección de Obras</h2>"
        f"{cabecera}"
        '<table class="table"><caption class="sr-only">Proveedores participantes</caption><thead><tr><th>Tipo</th>'
        "</tr></thead><tbody><tr><td> RUT </td><td> 210000000010 </td><td> EMPRESA UNO SA </td></tr>"
        "<tr><td> RUT </td><td> 210000000020 </td><td> EMPRESA DOS SA </td></tr></tbody></table>"
        f'{items}<div id="pagination">{paginacion}</div></body></html>',
        encoding="utf-8",
    )
    return ruta


LICITACION = _cabecera(
    **{
        "Fecha Publicación": "11&sol;12&sol;2026 13:40hs",
        "Resoluci&oacute;n": "Adjudicada totalmente",
        "Resoluci&oacute;n Nro": "11273/2026",
        "Fecha Resoluci&oacute;n": "17&sol;11&sol;2026",
        "Monto Total de la Compra": "$ 1.379.840,15",
    }
)


def test_url_con_inciso_y_rango_de_publicacion():
    assert a.url(88, date(2026, 1, 1), date(2026, 12, 14)) == (
        "https://www.comprasestatales.gub.uy/consultas/rss/tipo-pub/ADJ/inciso/88/tipo-fecha/PUB/rango-fecha/"
        "2026-01-01%2000%3A00%3A00_2026-12-14%2023%3A59%3A59"
    )
    assert a.url() == "https://www.comprasestatales.gub.uy/consultas/rss/tipo-pub/ADJ"


@pytest.mark.parametrize(
    "argumentos",
    [
        {"inciso": 0},
        {"inciso": True},
        {"desde": date(2026, 1, 1)},
        {"desde": date(2026, 2, 1), "hasta": date(2026, 1, 1)},
    ],
)
def test_url_rechaza_inciso_o_rango_malos(argumentos):
    with pytest.raises(a.AdjudicacionInvalida):
        a.url(**argumentos)


def test_lee_el_rss_la_mas_reciente_primero(tmp_path):
    ruta = _rss(
        tmp_path,
        ITEM_RSS.format(proc="Compra Directa 1/2026", pub="09/12/2026 10:00", id="1"),
        ITEM_RSS.format(proc="Licitación Pública 2/2026", pub="11/12/2026 13:40", id="i2"),
    )
    primera, segunda = a.leer(ruta)
    assert primera == {
        "id": "i2",
        "procedimiento": "Licitación Pública 2/2026",
        "organismo": "Intendencia de Ejemplo",
        "unidad": "Intendencia de Ejemplo",
        "objeto": "Compra de pruebas",
        "publicado": "2026-12-11T13:40",
        "url": "https://www.comprasestatales.gub.uy/consultas/detalle/id/i2",
    }
    assert segunda["id"] == "1"


def test_el_rss_sin_enlace_a_la_publicacion_se_rechaza(tmp_path):
    malo = ITEM_RSS.format(proc="X 1/2026", pub="09/12/2026 10:00", id="1").replace("/consultas/detalle", "/otra")
    with pytest.raises(a.AdjudicacionInvalida, match="sin enlace"):
        a.leer(_rss(tmp_path, malo))


def test_lee_el_detalle_con_cabecera_participantes_e_items(tmp_path):
    items = _item(
        1, "EMPRESA UNO SA", "RUT", "210000000010", "74,00 UNIDAD", "$ 13.463,00", "$ 1.215.439,64", "Alternativa"
    )
    items += _item(2, "EMPRESA DOS SA", "RUT", "210000000020", "7,00 UNIDAD", "$ 1.932,80", "$ 16.507,39")
    c = a.leer_detalle(_detalle(tmp_path, LICITACION, items))
    assert {k: c[k] for k in ("id", "procedimiento", "organismo", "unidad", "resolucion", "fecha", "fecha_tipo")} == {
        "id": "1234567",
        "procedimiento": "Licitación Abreviada 9/2026",
        "organismo": "Intendencia de Ejemplo",
        "unidad": "Dirección de Obras",
        "resolucion": "Adjudicada totalmente",
        "fecha": "2026-11-17",
        "fecha_tipo": "resolucion",
    }
    assert c["monto_total"] == {"moneda": "UYU", "importe": 1379840.15}
    assert [p["documento"] for p in c["participantes"]] == ["210000000010", "210000000020"]
    assert c["items"][0] == {
        "numero": 1,
        "descripcion": "ARTICULO 1",
        "articulo": "101",
        "proveedor": {"nombre": "EMPRESA UNO SA", "tipo": "RUT", "documento": "210000000010"},
        "variacion": "Alternativa",
        "cantidad": 74.0,
        "unidad": "UNIDAD",
        "moneda": "UYU",
        "precio_unitario_sin_impuestos": 13463.0,
        "total_con_impuestos": 1215439.64,
    }


def test_una_tarifa_por_hora_conserva_su_unidad(tmp_path):
    """Medido el 14/12/2026: una vigilancia figura por «$ 361,45», que es 1,00 HORA. Sin la unidad, se suma
    como si fuera el contrato."""
    cab = LICITACION.replace("$ 1.379.840,15", "$ 361,45")
    c = a.leer_detalle(
        _detalle(tmp_path, cab, _item(1, "VIGILA SA", "RUT", "210000000010", "1,00 HORA", "$ 296,2704", "$ 361,45"))
    )
    assert (c["items"][0]["cantidad"], c["items"][0]["unidad"]) == (1.0, "HORA")


def test_un_proveedor_extranjero_no_trae_rut(tmp_path):
    cab = LICITACION.replace("$ 1.379.840,15", "U$S 10,00")
    item = _item(1, "FOREIGN LLC", "Empresa Extranjera", "USA26-4955000", "1,00 UNIDAD", "U$S 8,20", "U$S 10,00")
    c = a.leer_detalle(_detalle(tmp_path, cab, item))
    assert c["items"][0]["proveedor"] == {
        "nombre": "FOREIGN LLC",
        "tipo": "Empresa Extranjera",
        "documento": "USA26-4955000",
    }
    assert c["monto_total"]["moneda"] == "USD"


def test_una_compra_directa_trae_fecha_de_compra(tmp_path):
    cab = _cabecera(
        **{
            "Fecha Publicación": "10&sol;12&sol;2026 11:00hs",
            "Resoluci&oacute;n": "Adjudicada totalmente",
            "Fecha de Compra": "09&sol;12&sol;2026",
            "Monto Total de la Compra": "$ 626,84",
        }
    )
    c = a.leer_detalle(_detalle(tmp_path, cab))
    assert (c["fecha"], c["fecha_tipo"], c["items"]) == ("2026-12-09", "compra", [])


def test_una_moneda_desconocida_se_rechaza(tmp_path):
    with pytest.raises(a.AdjudicacionInvalida, match="moneda"):
        a.leer_detalle(_detalle(tmp_path, LICITACION.replace("$ 1.379.840,15", "€ 10,00")))


def test_una_pagina_sin_monto_total_cambio_de_forma(tmp_path):
    with pytest.raises(a.AdjudicacionInvalida, match="Monto Total"):
        a.leer_detalle(_detalle(tmp_path, LICITACION.replace("Monto Total de la Compra", "Otro")))


def test_items_en_varias_paginas_se_rechazan_en_vez_de_leer_una(tmp_path):
    with pytest.raises(a.AdjudicacionInvalida, match="varias páginas"):
        a.leer_detalle(_detalle(tmp_path, LICITACION, paginacion='1 | <a href="?page=2">2</a>'))


def test_un_item_sin_cantidad_se_rechaza(tmp_path):
    item = _item(1, "X SA", "RUT", "210000000010", "1,00 UNIDAD", "$ 1,00", "$ 1,22").replace("Cantidad:", "Otra:")
    with pytest.raises(a.AdjudicacionInvalida, match="Cantidad"):
        a.leer_detalle(_detalle(tmp_path, LICITACION, item))


def test_el_id_tiene_que_ser_de_arce():
    assert a.url_detalle("i492735").endswith("/detalle/id/i492735")
    with pytest.raises(a.AdjudicacionInvalida):
        a.url_detalle("../../etc")


def test_lee_los_incisos_del_formulario(tmp_path):
    ruta = tmp_path / "c.html"
    ruta.write_text(
        '<select name="inciso"><option value="">Todos los Incisos</option>'
        '<option value="88">88 - Intendencia de Maldonado</option><option value="98">98 - Intendencia de Montevideo'
        "</option></select>",
        encoding="utf-8",
    )
    assert a.leer_incisos(ruta) == {88: "Intendencia de Maldonado", 98: "Intendencia de Montevideo"}
    ruta.write_text("<html></html>", encoding="utf-8")
    with pytest.raises(a.AdjudicacionInvalida, match="selector"):
        a.leer_incisos(ruta)


def test_descargar_manda_el_user_agent_sin_url(monkeypatch, tmp_path):
    vistos = []
    monkeypatch.setattr(red, "bajar", lambda url, destino, cabeceras=None: vistos.append((url, cabeceras)) or destino)
    a.descargar(tmp_path / "x.xml", 88, date(2026, 1, 1), date(2026, 1, 31))
    a.descargar_detalle("1371708", tmp_path / "d.html")
    assert all("http" not in c["User-Agent"] for _, c in vistos)
    assert vistos[1][0].endswith("/detalle/id/1371708")


@pytest.mark.red
def test_contra_arce_maldonado_2026_y_un_detalle_real(tmp_path):
    """Medido el 14/12/2026: inciso 88 con rango de 2026 trajo 68 publicaciones; la licitación 1371708
    (alcantarilla en Maldonado) se adjudicó por $ 11.404.272,73 a un solo proveedor."""
    publicaciones = a.leer(a.descargar(tmp_path / "adj.xml", 88, date(2026, 1, 1), date(2026, 12, 14)))
    assert 68 <= len(publicaciones) < a.TOPE_RSS
    assert {p["organismo"] for p in publicaciones} == {"Intendencia de Maldonado"}
    c = a.leer_detalle(a.descargar_detalle("1371708", tmp_path / "d.html"))
    assert c["monto_total"] == {"moneda": "UYU", "importe": 11404272.73}
    # Un solo adjudicatario, con RUT: el número no se versiona (tests/test_privacidad.py).
    ((proveedor),) = [i["proveedor"] for i in c["items"]]
    assert proveedor["tipo"] == "RUT" and rut.es_rut_valido(proveedor["documento"])
    assert len(a.leer_incisos(a.descargar_incisos(tmp_path / "c.html"))) >= 70


def test_un_participante_en_una_fila_con_atributos_no_se_pierde(tmp_path):
    """Revisión del PR #69: `<tr class=...>` no calzaba con el patrón y la fila se perdía sin aviso."""
    ruta = _detalle(tmp_path, LICITACION)
    ruta.write_text(
        ruta.read_text(encoding="utf-8").replace("<tbody><tr>", '<tbody><tr class="impar">', 1), encoding="utf-8"
    )
    assert [p["nombre"] for p in a.leer_detalle(ruta)["participantes"]] == ["EMPRESA UNO SA", "EMPRESA DOS SA"]


def test_una_fila_de_participante_ilegible_rechaza_en_vez_de_perderse(tmp_path):
    ruta = _detalle(tmp_path, LICITACION)
    ruta.write_text(
        ruta.read_text(encoding="utf-8").replace("</tbody>", "<tr><td>RUT</td></tr></tbody>", 1), encoding="utf-8"
    )
    with pytest.raises(a.AdjudicacionInvalida, match="participante"):
        a.leer_detalle(ruta)
