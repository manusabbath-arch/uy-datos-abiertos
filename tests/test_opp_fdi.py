"""`opp_fdi` sin red. La forma del tablero es la medida el 2026-12-14; nombres y montos inventados."""

from __future__ import annotations

import os
import urllib.error
from datetime import date, datetime

import pytest

from uydatos import opp_fdi as o
from uydatos import red

#: Las cabeceras medidas el 14/12/2026 (con la errata «acumuldas» de la fuente).
CABECERA_CARTERA = [
    "Código",
    "Nombre",
    "Categoría",
    "Estado",
    "Financiamiento OPP del proyecto",
    "Certificaciones acumuladas (precios básicos)",
    "%",
    "Saldo a ejecutar (precios básicos)",
    "%",
]


def _cabecera_presupuesto(anio: int) -> list[str]:
    return [
        "Departamento",
        "Alicuota",
        f"Presupuesto {anio} ($)",
        f"Presupuesto comprometido {anio} ($)",
        "Presupuesto sin ejecución ($)",
        "Certificaciones acumuldas precios básicos ($)",
        "Certificaciones acumuldas con ajustes ($)",
    ]


def _tabla(*filas: list[str]) -> str:
    return "<table>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in f) + "</tr>" for f in filas) + "</table>"


PROYECTO = [
    "FDI2025/1040",
    "Ensanche de una calle",
    "Infraestructura integral",
    "EJECUCIÓN",
    "142.687.557",
    "142.056.876",
    "100%",
    "630.681",
    "0%",
]


def _pagina(
    tmp_path,
    departamento="Ejemplo",
    anio=2025,
    proyectos=None,
    meses=12,
    nombre="c.html",
    bajado=None,
    cartera=None,
    cambiar=None,
):
    proyectos = proyectos if proyectos is not None else [PROYECTO]
    cab_cert = ["Código", "Nombre", "Estado", *[str(m) for m in range(1, meses + 1)], "Total"]
    certs = [[p[0], p[1], p[3], *(["1.000"] * meses), f"{meses}.000"] for p in proyectos]
    cuerpo = (
        f"<h4>Gráfica 1 – Porcentaje ejecución acumulada {anio}</h4>"
        + _tabla(
            _cabecera_presupuesto(anio),
            [departamento, "2,93%" if departamento else "0,00%", *(["97.242.496"] * 5 if departamento else ["0"] * 5)],
        )
        + _tabla(["Categoría", "Cantidad de proyectos", "%"], ["Total", str(len(proyectos)), "100%"])
        + (cartera if cartera is not None else _tabla(CABECERA_CARTERA, *proyectos))
        + _tabla(["Proyectos", "Certificaciones", "Total"], cab_cert, *certs)
    )
    if cambiar:
        cuerpo = cambiar(cuerpo)
    ruta = tmp_path / nombre
    ruta.write_text(f"<div>{cuerpo}</div>", encoding="utf-8")
    # La fecha de la copia es su mtime: 14/12/2026 por defecto, para que el test no dependa del día en que corre.
    marca = datetime.combine(bajado or date(2026, 12, 14), datetime.min.time()).timestamp() + 12 * 3600
    os.utime(ruta, (marca, marca))
    return ruta


def test_lee_presupuesto_cartera_y_certificaciones(tmp_path):
    c = o.leer(_pagina(tmp_path))
    assert (c["departamento"], c["anio"], c["alicuota_pct"], c["presupuesto"]) == ("Ejemplo", 2025, 2.93, 97242496)
    assert c["proyectos"] == [
        {
            "codigo": "FDI2025/1040",
            "nombre": "Ensanche de una calle",
            "categoria": "Infraestructura integral",
            "estado": "EJECUCIÓN",
            "financiamiento_opp": 142687557,
            "certificado": 142056876,
            "saldo": 630681,
        }
    ]
    assert c["certificaciones_por_mes"]["FDI2025/1040"][12] == 1000


def test_la_pagina_vacia_de_un_departamento_sin_datos_se_rechaza(tmp_path):
    """Medido: Montevideo, el 99 y 2027 devuelven el departamento vacío y todo en 0."""
    with pytest.raises(o.FdiInvalido, match="no es lo mismo que cero"):
        o.leer(_pagina(tmp_path, departamento="", proyectos=[]))


def test_un_mes_que_no_termino_al_bajar_la_copia_es_none_y_no_cero(tmp_path):
    meses = o.leer(_pagina(tmp_path, anio=2026))["certificaciones_por_mes"]["FDI2025/1040"]
    assert meses[12] is None and meses[11] == 1000


def test_la_misma_copia_se_lee_igual_despues_de_cambiar_el_mes(tmp_path):
    """Revisión del PR #69: con el reloj de quien lee, la copia del 14/12 releída en enero cambiaba None por 0.
    Cuenta la fecha de la copia (su mtime, o `bajado` explícito), no la de hoy."""
    ruta = _pagina(tmp_path, anio=2026)
    assert o.leer(ruta)["certificaciones_por_mes"]["FDI2025/1040"][12] is None
    assert o.leer(ruta, bajado=date(2026, 12, 14))["certificaciones_por_mes"]["FDI2025/1040"][12] is None
    # Una copia bajada cuando diciembre ya terminó sí trae el dato.
    assert o.leer(ruta, bajado=date(2027, 1, 2))["certificaciones_por_mes"]["FDI2025/1040"][12] == 1000


def test_un_departamento_sin_proyectos_pero_con_presupuesto_es_una_cartera_vacia(tmp_path):
    assert o.leer(_pagina(tmp_path, proyectos=[]))["proyectos"] == []


@pytest.mark.parametrize(
    "cambio",
    [
        lambda p: p.__setitem__(0, "X-1"),
        lambda p: p.__setitem__(3, "INVENTADO"),
        lambda p: p.__setitem__(4, "142,5"),
        lambda p: p.pop(),
    ],
)
def test_un_proyecto_fuera_de_contrato_se_rechaza(tmp_path, cambio):
    fila = ["FDI2025/1040", "N", "C", "EJECUCIÓN", "1.000", "1.000", "100%", "0", "0%"]
    cambio(fila)
    with pytest.raises(o.FdiInvalido):
        o.leer(_pagina(tmp_path, proyectos=[fila]))


def test_otra_cantidad_de_tablas_es_otra_forma(tmp_path):
    ruta = tmp_path / "x.html"
    ruta.write_text(_tabla(["a"]), encoding="utf-8")
    with pytest.raises(o.FdiInvalido, match="tablas"):
        o.leer(ruta)


def test_lee_los_departamentos_del_tablero(tmp_path):
    ruta = tmp_path / "t.html"
    opciones = "".join(f'<option value="{20 + n}">Depto {n}</option>' for n in range(1, 20))
    ruta.write_text(f'<select id="organismo" class="form-control">{opciones}</select>', encoding="utf-8")
    assert o.leer_departamentos(ruta)[29] == "Depto 9"
    ruta.write_text('<select id="organismo"><option value="21">A</option></select>', encoding="utf-8")
    with pytest.raises(o.FdiInvalido, match="19"):
        o.leer_departamentos(ruta)


@pytest.mark.parametrize("argumentos", [(0, 2026), (29, 2014), (29, date.today().year + 1), (29, 2026, 13)])
def test_url_rechaza_argumentos_fuera_de_rango(argumentos):
    with pytest.raises(o.FdiInvalido):
        o.url(*argumentos)


def test_descargar_va_al_programa_fdi_con_user_agent_sin_url(monkeypatch, tmp_path):
    vistos = []
    monkeypatch.setattr(red, "bajar", lambda url, destino, cabeceras=None: vistos.append((url, cabeceras)) or destino)
    o.descargar(tmp_path / "c.html", 29, 2026)
    assert "id_programa=2&id_organismo=29&mes=12&anio=2026" in vistos[0][0]
    assert "http" not in vistos[0][1]["User-Agent"]


def _responde(monkeypatch, codigo, razon):
    """Reemplaza la única llamada de red del paquete por una respuesta HTTP con `codigo`."""

    def abrir(pedido, timeout):
        raise urllib.error.HTTPError(pedido.full_url, codigo, razon, None, None)

    monkeypatch.setattr(red, "_abrir", abrir)
    monkeypatch.setattr(red, "ESPERA", 0)


@pytest.mark.parametrize("codigo,razon", [(403, "Forbidden"), (401, "Unauthorized"), (451, "Unavailable")])
@pytest.mark.parametrize("baja", [lambda d: o.descargar(d, 29, 2026), o.descargar_departamentos])
def test_un_rechazo_del_tablero_lo_dice_en_vez_de_un_error_generico(monkeypatch, tmp_path, codigo, razon, baja):
    """Medido el 15/12/2026: 403 desde fuera de Uruguay, cuando el 14/12 respondía 200."""
    _responde(monkeypatch, codigo, razon)
    destino = tmp_path / "c.html"
    with pytest.raises(o.FdiSinAcceso, match=f"rechazó el acceso \\(HTTP {codigo}\\)") as rechazo:
        baja(destino)
    assert rechazo.value.codigo == codigo
    assert "fuera de Uruguay" in str(rechazo.value)
    assert isinstance(rechazo.value, red.ErrorDeRed)  # sin esto, la corrida semanal la toma como contrato roto
    assert not destino.exists()


@pytest.mark.parametrize("codigo,razon", [(404, "Not Found"), (500, "Internal Server Error")])
def test_otro_error_http_sigue_siendo_de_red(monkeypatch, tmp_path, codigo, razon):
    _responde(monkeypatch, codigo, razon)
    with pytest.raises(OSError) as error:
        o.descargar(tmp_path / "c.html", 29, 2026)
    assert not isinstance(error.value, o.FdiSinAcceso)


def test_main_muestra_el_rechazo_y_sale_con_1(monkeypatch, tmp_path, capsys):
    _responde(monkeypatch, 403, "Forbidden")
    assert o.main(["bajar", str(tmp_path / "c.html"), "29", "2026"]) == 1
    assert "rechazó el acceso (HTTP 403)" in capsys.readouterr().err


@pytest.mark.red
def test_contra_el_tablero_de_la_opp(tmp_path):
    """Medido el 14/12/2026: Maldonado 2026 tenía 2 proyectos y alícuota 2,93 %; Montevideo devuelve la página
    vacía; el tablero lista 19 departamentos."""
    c = o.leer(o.descargar(tmp_path / "m.html", 29, 2026))
    assert c["departamento"] == "Maldonado" and c["alicuota_pct"] == 2.93 and len(c["proyectos"]) >= 2
    with pytest.raises(o.FdiInvalido, match="vacía"):
        o.leer(o.descargar(tmp_path / "mvd.html", 30, 2026))
    assert len(o.leer_departamentos(o.descargar_departamentos(tmp_path / "t.html"))) == 19


def _cruzar(cuerpo: str, a: str, b: str) -> str:
    return cuerpo.replace(a, "\0").replace(b, a).replace("\0", b)


@pytest.mark.parametrize(
    "cambiar",
    [
        lambda c: _cruzar(c, "Certificaciones acumuladas (precios básicos)", "Saldo a ejecutar (precios básicos)"),
        lambda c: _cruzar(c, "Presupuesto comprometido 2025 ($)", "Presupuesto sin ejecución ($)"),
    ],
)
def test_una_columna_de_monto_cambiada_de_lugar_se_rechaza(tmp_path, cambiar):
    """Revisión del PR #69: con nueve columnas igual, certificado y saldo cruzados pasaban."""
    with pytest.raises(o.FdiInvalido, match="columnas"):
        o.leer(_pagina(tmp_path, cambiar=cambiar))


@pytest.mark.parametrize(
    "argumentos",
    [
        {"cartera": "<table></table>"},
        {"cambiar": lambda c: c.replace("<td>12</td><td>Total</td>", "<td>dic</td><td>Total</td>")},
        {"cambiar": lambda c: c.replace("2,93%", "-")},
    ],
)
def test_una_forma_rara_se_rechaza_con_fdi_invalido_y_no_con_otro_error(tmp_path, argumentos):
    """Revisión del PR #69: una cartera vacía, un mes no numérico o una alícuota «-» tiraban IndexError o
    ValueError, que `verificar` no atrapa."""
    with pytest.raises(o.FdiInvalido):
        o.leer(_pagina(tmp_path, **argumentos))


@pytest.mark.skipif(not hasattr(__import__("time"), "tzset"), reason="time.tzset no existe en Windows")
@pytest.mark.parametrize("zona", ["UTC", "Asia/Tokyo", "America/Montevideo"])
def test_la_fecha_de_la_copia_no_depende_de_la_zona_de_quien_lee(tmp_path, monkeypatch, zona):
    """Revisión del PR #69: el mtime 2027-01-01 01:00 UTC es diciembre en Uruguay y enero en UTC; con la zona
    local, la misma copia daba None o 0 para diciembre según la máquina."""
    import time

    ruta = _pagina(tmp_path, anio=2026)
    instante = datetime(2027, 1, 1, 1, 0, tzinfo=__import__("datetime").timezone.utc).timestamp()
    os.utime(ruta, (instante, instante))
    monkeypatch.setenv("TZ", zona)
    time.tzset()
    try:
        assert o.leer(ruta)["certificaciones_por_mes"]["FDI2025/1040"][12] is None
    finally:
        monkeypatch.undo()
        time.tzset()


@pytest.mark.parametrize("alicuota", ["NaN%", "inf%", "Infinity%"])
def test_una_alicuota_no_finita_se_rechaza(tmp_path, alicuota):
    """Revisión del PR #70 de mcp-uruguay: `float()` acepta «NaN» e «Infinity»."""
    with pytest.raises(o.FdiInvalido, match="alícuota"):
        o.leer(_pagina(tmp_path, cambiar=lambda c: c.replace("2,93%", alicuota)))
