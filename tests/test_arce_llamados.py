"""`arce_llamados` sin red. La forma del RSS es la medida el 2026-12-13; los textos son inventados."""

from __future__ import annotations

import pytest

from uydatos import arce_llamados, red

ITEM = (
    "<item><title>Licitación Abreviada 637/2026 - Ministerio de Ejemplo | Dirección de Pruebas</title>"
    "<description>{texto}</description><link>https://www.comprasestatales.gub.uy/consultas/detalle/id/{id}</link>"
    "</item>"
)
TEXTO = (
    "Mantenimiento de construcciones&lt;br/&gt; Recepción de ofertas hasta: {cierre}hs&lt;br/&gt;"
    "Publicado:&amp;nbsp;08&amp;sol;12&amp;sol;2026 11:45hs&amp;nbsp;|&amp;nbsp;&amp;Uacute;ltima "
    "Modificaci&amp;oacute;n:&amp;nbsp;10&amp;sol;12&amp;sol;2026 19:02hs"
)


def _rss(tmp_path, *items: str):
    ruta = tmp_path / "v.xml"
    ruta.write_text(
        '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Consulta de publicaciones</title>'
        + "".join(items)
        + "</channel></rss>",
        encoding="utf-8",
    )
    return ruta


def _item(cierre="26/02/2027 10:00", id=1, texto=None):
    return ITEM.format(texto=texto or TEXTO.format(cierre=cierre), id=id)


def test_lee_un_llamado_con_su_plazo_en_hora_de_uruguay(tmp_path):
    (llamado,) = arce_llamados.leer(_rss(tmp_path, _item()))
    assert llamado == {
        "id": "1",
        "titulo": "Licitación Abreviada 637/2026 - Ministerio de Ejemplo | Dirección de Pruebas",
        "organismo": "Ministerio de Ejemplo",
        "unidad": "Dirección de Pruebas",
        "objeto": "Mantenimiento de construcciones",
        "cierra": "2027-02-26T10:00",
        "publicado": "2026-12-08T11:45",
        "modificado": "2026-12-10T19:02",
        "url": "https://www.comprasestatales.gub.uy/consultas/detalle/id/1",
    }


def test_los_que_cierran_primero_van_primero(tmp_path):
    r = arce_llamados.leer(_rss(tmp_path, _item("20/01/2027 10:00", 1), _item("15/12/2026 09:00", 2)))
    assert [x["id"] for x in r] == ["2", "1"]


def test_un_llamado_sin_plazo_rechaza_el_archivo(tmp_path):
    with pytest.raises(arce_llamados.LlamadoInvalido, match="plazo"):
        arce_llamados.leer(_rss(tmp_path, _item(texto="Sin fecha de cierre")))


def test_html_en_vez_de_rss_se_rechaza(tmp_path):
    ruta = tmp_path / "v.xml"
    ruta.write_text("<!DOCTYPE html><html><body>ARCE</body></html>", encoding="utf-8")
    with pytest.raises(arce_llamados.LlamadoInvalido):
        arce_llamados.leer(ruta)


def test_un_organismo_sin_llamados_es_una_lista_vacia(tmp_path):
    assert arce_llamados.leer(_rss(tmp_path)) == []


def test_la_url_del_inciso_solo_admite_un_entero():
    assert arce_llamados.url(3).endswith("/consultas/rss/tipo-pub/VIG/inciso/3")
    assert arce_llamados.url().endswith("/consultas/rss")
    with pytest.raises(arce_llamados.LlamadoInvalido):
        arce_llamados.url("3/../x")


def test_se_identifica_por_su_nombre_sin_la_url(monkeypatch, tmp_path):
    """ARCE responde 403 a un User-Agent con «+https://…» y 200 al nombre y la versión (13/12/2026)."""
    visto = {}

    def bajar(url, destino, *, cabeceras=None, **kw):
        visto.update(cabeceras or {})
        return destino

    monkeypatch.setattr(red, "bajar", bajar)
    arce_llamados.descargar(tmp_path / "v.xml")
    assert visto["User-Agent"].startswith("uydatos/") and "http" not in visto["User-Agent"]
