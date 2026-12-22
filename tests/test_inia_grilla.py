"""`uydatos.inia_grilla`: balance hídrico de INIA-GRAS, con CSV reales del catálogo (09/12/2026)."""

from __future__ import annotations

from pathlib import Path

import pytest

from uydatos import inia_grilla
from uydatos.inia_grilla import GrillaInvalida, celda_mas_cercana, leer, main, nombre_de_archivo

F = Path(__file__).parent / "fixtures"


def _p(nombre: str) -> Path:
    return F / nombre


def _con(tmp_path: Path, origen: str, cambio) -> Path:
    texto = _p(origen).read_text(encoding="utf-8").replace("\r\n", "\n")
    p = tmp_path / "t.csv"
    p.write_text(cambio(texto), encoding="utf-8")
    return p


def test_el_archivo_completo_trae_179_celdas_y_12_meses_con_cuatro_valores_cada_uno():
    d = leer(_p("inia_gras_ibh2025_completo.csv"), "ibh", 2025)
    assert (d["variable"], d["anio"], len(d["celdas"]), len(d["meses"])) == ("ibh", 2025, 179, 12)
    assert d["meses"][0] == "2025-01" and d["meses"][-1] == "2025-12"
    assert set(d["celdas"][0]["valores"]["2025-01"]) == {"d1", "d2", "d3", "mes"}
    assert d["meses_parciales"] == {}
    assert d["unidad"].startswith("%")


def test_las_columnas_fuera_de_orden_se_asignan_por_su_nombre():
    """El archivo trae 011, 012, 013 y 010 por cada mes: la década 0 es el promedio mensual."""
    c = leer(_p("inia_gras_ibh2025_recorte.csv"), "ibh", 2025, celdas_esperadas=12)["celdas"][0]
    v = c["valores"]["2025-01"]
    assert (round(v["d1"], 3), round(v["d2"], 3), round(v["d3"], 3), round(v["mes"], 3)) == (
        44.093,
        50.058,
        46.926,
        47.023,
    )


def test_el_promedio_del_mes_pondera_por_dias_y_no_es_la_media_simple_de_las_decadas():
    v = leer(_p("inia_gras_ibh2025_recorte.csv"), "ibh", 2025, celdas_esperadas=12)["celdas"][0]["valores"]["2025-01"]
    ponderado = (10 * v["d1"] + 10 * v["d2"] + 11 * v["d3"]) / 31  # la década 3 de enero tiene 11 días
    assert v["mes"] == pytest.approx(ponderado, abs=1e-3)
    assert v["mes"] != pytest.approx((v["d1"] + v["d2"] + v["d3"]) / 3, abs=1e-4)


@pytest.mark.parametrize(
    "archivo, anio, con_id, lon",
    [
        ("inia_gras_ibh2000_recorte.csv", 2000, False, -57.0),  # coordenadas truncadas, sin id
        ("inia_gras_ibh2020_recorte.csv", 2020, False, -58.33350003),  # ocho decimales
        ("inia_gras_ibh2025_recorte.csv", 2025, True, -58.33350002765656),  # id y catorce decimales
    ],
)
def test_el_formato_cambia_entre_anios_y_los_tres_se_leen(archivo, anio, con_id, lon):
    celdas = leer(_p(archivo), "ibh", anio, celdas_esperadas=12)["celdas"]
    assert (celdas[0]["id"] is not None) == con_id
    assert celdas[0]["lon"] == pytest.approx(lon, abs=1e-9)


def test_la_misma_celda_se_reconoce_entre_formatos_por_sus_coordenadas_redondeadas():
    """La grilla es la misma aunque `-58.3335` y `-58.33350002765656` no sean iguales."""
    a = leer(_p("inia_gras_ibh2020_recorte.csv"), "ibh", 2020, celdas_esperadas=12)["celdas"]
    b = leer(_p("inia_gras_ibh2025_recorte.csv"), "ibh", 2025, celdas_esperadas=12)["celdas"]
    clave = lambda c: (round(c["lon"], 2), round(c["lat"], 2))  # noqa: E731
    assert len({clave(c) for c in a} & {clave(c) for c in b}) >= 6


def test_el_anio_en_curso_viene_parcial_hasta_noviembre():
    d = leer(_p("inia_gras_ibh2026_recorte.csv"), "ibh", 2026, celdas_esperadas=12)
    assert (d["meses"][0], d["meses"][-1], len(d["meses"])) == ("2026-01", "2026-11", 11)
    assert d["meses_parciales"] == {}


def _con_diciembre_parcial(tmp_path: Path) -> Path:
    def agregar(t):
        lineas = t.rstrip("\n").split("\n")
        filas = [lineas[0] + ",2026_121"]
        for linea in lineas[1:]:
            filas.append(linea + "," + linea.split(",")[3])
        return "\n".join(filas) + "\n"

    return _con(tmp_path, "inia_gras_ibh2026_recorte.csv", agregar)


def test_el_ultimo_mes_con_una_sola_decada_se_devuelve_como_parcial(tmp_path):
    """2026 publicado el 21/12/2026 trae `2026_121` sola: los meses cerrados se leen y diciembre se declara."""
    d = leer(_con_diciembre_parcial(tmp_path), "ibh", 2026, celdas_esperadas=12)
    assert (d["meses"][0], d["meses"][-1], len(d["meses"])) == ("2026-01", "2026-11", 11)
    assert d["meses_parciales"] == {"2026-12": ["d1"]}
    assert "2026-12" not in d["meses"]
    assert all("2026-12" not in c["valores"] for c in d["celdas"])
    assert all(set(c["valores"]["2026-11"]) == {"d1", "d2", "d3", "mes"} for c in d["celdas"])


def test_un_hueco_en_el_medio_sigue_siendo_invalido(tmp_path):
    def sin_mayo(t):
        lineas = t.split("\n")
        cab = lineas[0].split(",")
        i = cab.index("2025_050")
        return "\n".join(",".join(c for k, c in enumerate(f.split(",")) if k != i) for f in lineas)

    with pytest.raises(GrillaInvalida, match="2025-05 trae"):
        leer(_con(tmp_path, "inia_gras_ibh2025_recorte.csv", sin_mayo), "ibh", 2025, celdas_esperadas=12)


def test_el_anr_va_en_milimetros_y_puede_pasar_de_cien():
    d = leer(_p("inia_gras_anr2025_recorte.csv"), "anr", 2025, celdas_esperadas=12)
    assert d["unidad"] == "mm"
    assert max(v["mes"] for c in d["celdas"] for v in c["valores"].values()) >= 0


def test_un_archivo_con_la_cabecera_y_cero_filas_se_rechaza():
    with pytest.raises(GrillaInvalida, match="cero filas"):
        leer(_p("inia_gras_ibh2003.csv"), "ibh", 2003)


def test_una_cantidad_de_celdas_distinta_de_la_grilla_se_rechaza():
    with pytest.raises(GrillaInvalida, match="trae 12 celdas y se esperaban 179"):
        leer(_p("inia_gras_ibh2025_recorte.csv"), "ibh", 2025)


def test_el_anio_pedido_tiene_que_ser_el_de_las_columnas():
    with pytest.raises(GrillaInvalida, match="es del año 2025, se pidió 2024"):
        leer(_p("inia_gras_ibh2025_recorte.csv"), "ibh", 2024, celdas_esperadas=12)


@pytest.mark.parametrize(
    "cambio, motivo",
    [
        (lambda t: t.replace("2025_011", "2025_01X", 1), "no es `AAAA_MMD`"),
        (lambda t: t.replace("Latitud,", "Lat,", 1), "no trae `Latitud`"),
    ],
)
def test_una_cabecera_rara_se_rechaza(tmp_path, cambio, motivo):
    with pytest.raises(GrillaInvalida, match=motivo):
        leer(_con(tmp_path, "inia_gras_ibh2025_recorte.csv", cambio), "ibh", 2025, celdas_esperadas=12)


def test_una_fila_con_un_campo_de_menos_se_rechaza(tmp_path):
    def acortar(t):
        lineas = t.split("\n")
        lineas[2] = lineas[2].rsplit(",", 1)[0]
        return "\n".join(lineas)

    with pytest.raises(GrillaInvalida, match="campos y la cabecera tiene"):
        leer(_con(tmp_path, "inia_gras_ibh2025_recorte.csv", acortar), "ibh", 2025, celdas_esperadas=12)


def test_un_mes_sin_sus_cuatro_columnas_se_rechaza(tmp_path):
    def sin_promedio(t):
        lineas = t.split("\n")
        cab = lineas[0].split(",")
        i = cab.index("2025_010")
        return "\n".join(",".join(c for k, c in enumerate(f.split(",")) if k != i) for f in lineas)

    with pytest.raises(GrillaInvalida, match="2025-01 trae"):
        leer(_con(tmp_path, "inia_gras_ibh2025_recorte.csv", sin_promedio), "ibh", 2025, celdas_esperadas=12)


@pytest.mark.parametrize(
    "variable, valor, motivo",
    [
        ("ibh", "150.0", "fuera de rango para IBH"),
        ("ibh", "-5", "fuera de rango para IBH"),
        ("ibh", "nan", "fuera de rango"),
        ("ibh", "mucho", "no es un número"),
    ],
)
def test_un_valor_fuera_de_rango_o_ilegible_se_rechaza(tmp_path, variable, valor, motivo):
    def cambiar(t):
        lineas = t.split("\n")
        campos = lineas[1].split(",")
        campos[4] = valor
        lineas[1] = ",".join(campos)
        return "\n".join(lineas)

    with pytest.raises(GrillaInvalida, match=motivo):
        leer(_con(tmp_path, "inia_gras_ibh2025_recorte.csv", cambiar), variable, 2025, celdas_esperadas=12)


def test_una_celda_repetida_o_fuera_de_uruguay_se_rechaza(tmp_path):
    def repetir(t):
        filas = t.split("\n")
        filas[2] = filas[1]
        return "\n".join(filas)

    with pytest.raises(GrillaInvalida, match="aparece dos veces"):
        leer(_con(tmp_path, "inia_gras_ibh2025_recorte.csv", repetir), "ibh", 2025, celdas_esperadas=12)
    with pytest.raises(GrillaInvalida, match="fuera de Uruguay"):
        leer(
            _con(tmp_path, "inia_gras_ibh2025_recorte.csv", lambda t: t.replace("-58.33350002765656", "-80.0", 1)),
            "ibh",
            2025,
            celdas_esperadas=12,
        )


def test_una_variable_desconocida_se_rechaza():
    with pytest.raises(GrillaInvalida, match="ibh, anr o pad"):
        leer(_p("inia_gras_ibh2025_recorte.csv"), "ndvi", 2025)


def test_la_celda_mas_cercana_trae_la_distancia_y_un_punto_fuera_del_pais_se_rechaza():
    d = leer(_p("inia_gras_ibh2025_completo.csv"), "ibh", 2025)
    celda, km = celda_mas_cercana(d, -34.9, -56.2)  # Montevideo
    assert celda["id"] == 27 and 0 <= km < 40  # la grilla es de 30 km
    with pytest.raises(GrillaInvalida, match="fuera de la grilla de Uruguay"):
        celda_mas_cercana(d, -30.0, -51.2)  # Porto Alegre


def test_el_nombre_de_archivo_lleva_la_variable_y_el_anio():
    assert nombre_de_archivo("anr", 2022) == "inia_gras_anr2022.csv"


def test_un_recurso_que_apunta_al_archivo_de_otra_variable_se_rechaza(monkeypatch):
    """ANR 2022 baja `inia_gras_pad2022.csv`: se busca por nombre y, como no existe, se rechaza."""
    import uydatos.catalogo as catalogo

    monkeypatch.setattr(
        catalogo,
        "recursos",
        lambda dataset: [
            {"url": "https://x/r/download/inia_gras_anr2021.csv"},
            {"url": "https://x/r/download/inia_gras_pad2022.csv"},  # el recurso «ANR por grilla - 2022»
            {"url": "https://x/r/download/inia_gras_anr2023.csv"},
        ],
    )
    with pytest.raises(GrillaInvalida, match="0 recursos con el archivo inia_gras_anr2022.csv.*pad2022.*otra variable"):
        inia_grilla.url_vigente("anr", 2022)
    assert inia_grilla.url_vigente("anr", 2023).endswith("inia_gras_anr2023.csv")


def test_la_descarga_usa_la_url_vigente_y_no_baja_antes_de_2000(monkeypatch, tmp_path):
    visto = {}
    monkeypatch.setattr(inia_grilla, "url_vigente", lambda v, a: f"https://x/{v}{a}.csv")
    monkeypatch.setattr(inia_grilla.red, "bajar", lambda url, destino: visto.setdefault("url", url) and destino)
    inia_grilla.descargar("ibh", 2025, tmp_path / "a.csv")
    assert visto["url"] == "https://x/ibh2025.csv"
    with pytest.raises(GrillaInvalida, match="empieza en 2000"):
        inia_grilla.descargar("ibh", 1999, tmp_path / "b.csv")


def test_la_linea_de_comandos_muestra_la_celda_mas_cercana(capsys):
    assert main(["ver", "ibh", str(_p("inia_gras_ibh2025_completo.csv")), "2025", "-34.9", "-56.2"]) == 0
    assert "2025-01" in capsys.readouterr().out
    assert main(["ver", "ibh", str(_p("inia_gras_ibh2003.csv")), "2003", "-34.9", "-56.2"]) == 1


def test_la_linea_de_comandos_muestra_los_meses_cerrados_y_avisa_del_parcial(capsys, tmp_path):
    def cambio(t):
        t = t.replace("2025_", "2026_")
        lineas = t.rstrip("\n").split("\n")
        cab = lineas[0].split(",")
        quitar = {i for i, c in enumerate(cab) if c in ("2026_122", "2026_123", "2026_120")}
        return "\n".join(",".join(c for k, c in enumerate(f.split(",")) if k not in quitar) for f in lineas) + "\n"

    p = _con(tmp_path, "inia_gras_ibh2025_completo.csv", cambio)
    assert main(["ver", "ibh", str(p), "2026", "-34.9", "-56.2"]) == 0
    salida = capsys.readouterr()
    assert "2026-11" in salida.out and "2026-12" not in salida.out
    assert "2026-12" in salida.err and "parcial" in salida.err


@pytest.mark.parametrize(
    "lat, lon", [(float("nan"), -56.2), (-34.9, float("nan")), (float("inf"), 0.0), (-95.0, -56.2), (-34.9, 200.0)]
)
def test_unas_coordenadas_no_finitas_o_imposibles_se_rechazan_antes_de_elegir_una_celda(lat, lon):
    datos = leer(_p("inia_gras_ibh2025_recorte.csv"), "ibh", 2025, celdas_esperadas=12)
    with pytest.raises(GrillaInvalida, match="no son coordenadas geográficas válidas"):
        celda_mas_cercana(datos, lat, lon)


def test_la_linea_de_comandos_rechaza_un_nan(capsys):
    assert main(["ver", "ibh", str(_p("inia_gras_ibh2025_completo.csv")), "2025", "nan", "-56.2"]) == 1
    assert "rechazado" in capsys.readouterr().err


def test_un_id_que_no_es_un_numero_se_rechaza_con_la_fila(tmp_path):
    p = _con(tmp_path, "inia_gras_ibh2025_recorte.csv", lambda t: t.replace("\n0,", "\ncelda-0,", 1))
    with pytest.raises(GrillaInvalida, match="fila 2: el id 'celda-0' no es un número"):
        leer(p, "ibh", 2025, celdas_esperadas=12)
