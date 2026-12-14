"""`opp_fdi` sin red. La forma del tablero es la medida el 2026-12-14; nombres y montos inventados."""

from __future__ import annotations

from datetime import date

import pytest

from uydatos import opp_fdi as o
from uydatos import red


def _tabla(*filas: list[str]) -> str:
    return "<table>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in f) + "</tr>" for f in filas) + "</table>"


def _pagina(tmp_path, departamento="Ejemplo", anio=2025, proyectos=None, meses=12, nombre="c.html"):
    proyectos = (
        proyectos
        if proyectos is not None
        else [
            [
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
        ]
    )
    cab_cert = ["Código", "Nombre", "Estado", *[str(m) for m in range(1, meses + 1)], "Total"]
    certs = [[p[0], p[1], p[3], *(["1.000"] * meses), f"{meses}.000"] for p in proyectos]
    cuerpo = (
        f"<h4>Gráfica 1 – Porcentaje ejecución acumulada {anio}</h4>"
        + _tabla(
            [
                "Departamento",
                "Alicuota",
                "Presupuesto",
                "Comprometido",
                "Sin ejecución",
                "Cert. básicos",
                "Cert. ajustes",
            ],
            [departamento, "2,93%" if departamento else "0,00%", *(["97.242.496"] * 5 if departamento else ["0"] * 5)],
        )
        + _tabla(["Categoría", "Cantidad de proyectos", "%"], ["Total", str(len(proyectos)), "100%"])
        + _tabla(
            [
                "Código",
                "Nombre",
                "Categoría",
                "Estado",
                "Financiamiento OPP del proyecto",
                "Certificaciones",
                "%",
                "Saldo",
                "%",
            ],
            *proyectos,
        )
        + _tabla(["Proyectos", "Certificaciones", "Total"], cab_cert, *certs)
    )
    ruta = tmp_path / nombre
    ruta.write_text(f"<div>{cuerpo}</div>", encoding="utf-8")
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


def test_un_mes_que_no_termino_es_none_y_no_cero(tmp_path):
    hoy = date.today()
    c = o.leer(_pagina(tmp_path, anio=hoy.year))
    meses = c["certificaciones_por_mes"]["FDI2025/1040"]
    assert meses[hoy.month] is None
    assert all(meses[m] == 1000 for m in range(1, hoy.month))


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


@pytest.mark.red
def test_contra_el_tablero_de_la_opp(tmp_path):
    """Medido el 14/12/2026: Maldonado 2026 tenía 2 proyectos y alícuota 2,93 %; Montevideo devuelve la página
    vacía; el tablero lista 19 departamentos."""
    c = o.leer(o.descargar(tmp_path / "m.html", 29, 2026))
    assert c["departamento"] == "Maldonado" and c["alicuota_pct"] == 2.93 and len(c["proyectos"]) >= 2
    with pytest.raises(o.FdiInvalido, match="vacía"):
        o.leer(o.descargar(tmp_path / "mvd.html", 30, 2026))
    assert len(o.leer_departamentos(o.descargar_departamentos(tmp_path / "t.html"))) == 19
