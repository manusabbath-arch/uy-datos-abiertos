"""`uydatos.camara_granos`: la pizarra de granos de la Cámara Mercantil (XLSX del 23/12/2026) y copias retocadas."""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")

from uydatos import camara_granos, red  # noqa: E402
from uydatos.camara_granos import CamaraInvalido, leer, main, url_vigente  # noqa: E402

PLANILLA = Path(__file__).parent / "fixtures" / "camara_granos.xlsx"
# Medido el 2026-12-24 sobre el archivo que publica la Cámara Mercantil el 23/12/2026.
FILAS = 3230  # 34 productos x 95 fechas
FECHAS = 95
PRODUCTOS = 34

TEXTO = "PAN- Grado2, DON sujeto al decreto 533/001 de 28/12/2001; granel"
ZAFRA_NUEVA = "ZAFRA NUEVA "  # la del trigo disponible 2026/2027, con espacio final en la fuente


@pytest.fixture(scope="module")
def filas() -> list[dict]:
    return leer(PLANILLA)


def _copia(tmp_path: Path, cambio) -> Path:
    """La planilla real con un cambio en la hoja `ESPAÑOL`."""
    libro = openpyxl.load_workbook(PLANILLA, data_only=True)
    cambio(libro["ESPAÑOL"], libro)
    p = tmp_path / "granos.xlsx"
    libro.save(p)
    return p


def _producto(filas: list[dict], rubro: str, prefijo: str, fecha: str) -> dict:
    return next(f for f in filas if f["rubro"] == rubro and f["producto"].startswith(prefijo) and f["fecha"] == fecha)


def test_trae_3230_filas_de_34_productos_por_95_fechas(filas):
    assert len(filas) == FILAS
    assert len({f["fecha"] for f in filas}) == FECHAS
    assert len({(f["rubro"], f["producto"]) for f in filas}) == PRODUCTOS
    assert (filas[0]["fecha"], filas[-1]["fecha"]) == ("2025-12-19", "2026-12-23")


def test_el_producto_solo_no_identifica_la_fila(filas):
    """La misma descripción aparece bajo Soja y bajo Canola: medido, 33 textos para 34 filas de producto."""
    assert len({f["producto"] for f in filas}) == 33
    repetido = "Exportación: Puesta en Nueva Palmira o su equivalente a levantar - Compradores - ZAFRA NUEVA 2026/2027"
    assert {f["rubro"] for f in filas if f["producto"] == repetido} == {"Soja", "Canola"}


def test_las_columnas_son_las_declaradas(filas):
    assert list(filas[0]) == list(camara_granos.COLUMNAS)


def test_los_estados_cuentan_lo_medido(filas):
    """Medido el 2026-12-24: 587 precios, 642 rangos, 1.561 «Nominal», 440 asteriscos y ninguna celda vacía."""
    estados = Counter(f["estado"] for f in filas)
    assert estados == {"precio": 587, "rango": 642, "nominal": 1561, "sin_precio": 440}
    assert "vacio" not in estados


def test_un_solo_valor_tiene_precio_y_un_rango_tiene_minimo_y_maximo(filas):
    for f in filas:
        if f["estado"] == "precio":
            assert f["precio_usd_t"] is not None and f["minimo_usd_t"] is None and f["maximo_usd_t"] is None
        elif f["estado"] == "rango":
            assert f["precio_usd_t"] is None and 0 < f["minimo_usd_t"] <= f["maximo_usd_t"]
        else:
            assert f["precio_usd_t"] is None and f["minimo_usd_t"] is None and f["maximo_usd_t"] is None


def test_el_precio_suelto_es_un_entero_en_dolares_por_tonelada(filas):
    assert _producto(filas, "Trigo", TEXTO, "2025-12-19")["estado"] == "nominal"
    sept = _producto(filas, "Trigo", TEXTO, "2026-09-04")
    assert (sept["estado"], sept["precio_usd_t"], sept["posicion"]) == ("precio", 250.0, "montevideo")


def _zafra_nueva(filas: list[dict], fecha: str) -> dict:
    return next(
        f for f in filas if f["rubro"] == "Trigo" and f["producto"].endswith("ZAFRA NUEVA") and f["fecha"] == fecha
    )


def test_el_rango_va_de_minimo_a_maximo(filas):
    diciembre = _zafra_nueva(filas, "2025-12-19")
    assert (diciembre["estado"], diciembre["minimo_usd_t"], diciembre["maximo_usd_t"]) == ("rango", 180.0, 190.0)
    ultimo = _zafra_nueva(filas, "2026-12-23")
    assert (ultimo["minimo_usd_t"], ultimo["maximo_usd_t"]) == (205.0, 210.0)


def test_los_asteriscos_son_sin_precio_y_no_cero(filas):
    """La fuente usa `*****` y `******` (medido: 270 y 170 veces): el lector los junta en `sin_precio`."""
    trigo = next(
        f
        for f in filas
        if f["rubro"] == "Trigo" and f["producto"].endswith("ZAFRA NUEVA 2026/2027") and f["fecha"] == "2025-12-19"
    )
    assert (trigo["estado"], trigo["precio_usd_t"]) == ("sin_precio", None)


def test_el_180190_del_trigo_se_informa_tal_cual_y_no_se_corrige(filas):
    """Medido el 2026-12-24: U6 = 180190 (trigo exportación, 2026-03-18); el resto de los precios no pasa de 575."""
    fila = next(
        f
        for f in filas
        if f["rubro"] == "Trigo"
        and f["producto"].startswith("Exportación: Granel")
        and "DISPONIBLE" in f["producto"]
        and f["fecha"] == "2026-03-18"
    )
    assert (fila["estado"], fila["precio_usd_t"], fila["posicion"]) == ("precio", 180190.0, "nueva_palmira")
    precios = sorted(f["precio_usd_t"] for f in filas if f["estado"] == "precio")
    assert (precios[-1], precios[-2]) == (180190.0, 575.0)


def test_las_posiciones_salen_del_texto_del_producto(filas):
    """Medido: 16 productos en Montevideo, 8 en Nueva Palmira, 1 en establecimiento y 9 que no dicen dónde."""
    por_producto = {}
    for f in filas:
        por_producto.setdefault((f["rubro"], f["producto"]), f["posicion"])
    assert Counter(por_producto.values()) == {
        "montevideo": 16,
        "nueva_palmira": 8,
        "establecimiento": 1,
        None: 9,
    }
    assert _producto(filas, "Girasol", "Pellet de girasol", "2026-12-23")["posicion"] is None
    assert _producto(filas, "Trigo", "Pellets Afrechillo", "2026-12-23")["posicion"] == "establecimiento"


def test_el_texto_del_producto_no_trae_espacios_dobles_ni_nbsp(filas):
    assert not any("\xa0" in f["producto"] or "  " in f["producto"] for f in filas)
    texto = _producto(filas, "Trigo", TEXTO, "2026-12-23")["producto"]
    assert texto.endswith("levantar PH 78, FN 280, Proteína 12% ZAFRA DISPONIBLE")


def test_los_grupos_son_rubro_y_no_productos(filas):
    """La pizarra trae 9 filas de grupo; Alpiste no tiene ningún producto debajo y no aporta filas."""
    assert {f["rubro"] for f in filas} == {"Trigo", "Maíz", "Sorgo", "Avena", "Cebada", "Girasol", "Soja", "Canola"}
    assert "Trigo" not in {f["producto"] for f in filas}
    assert not any(f["rubro"].startswith("Alpiste") for f in filas)


def test_las_fechas_no_son_corridas_y_la_etiqueta_del_dia_no_manda(filas):
    """El 2026-02-17 es martes y la fila 1 lo rotula «Miércoles»: la fecha es la de la fila 2, no la etiqueta."""
    fechas = sorted({f["fecha"] for f in filas})
    assert "2026-02-17" in fechas and "2026-02-13" in fechas
    assert fechas == sorted(fechas) and len(set(fechas)) == len(fechas)
    claves = {(f["rubro"], f["producto"]) for f in filas}
    assert {len([f for f in filas if (f["rubro"], f["producto"]) == clave]) for clave in claves} == {FECHAS}


def test_una_celda_vacia_es_vacio_y_no_cero(tmp_path):
    """Medido: 6 celdas vacías en el archivo del 2025-12-19 y ninguna en el del 2026-12-23."""
    p = _copia(tmp_path, lambda h, libro: h.cell(row=6, column=2).__setattr__("value", None))
    fila = _producto(leer(p), "Trigo", "Exportación: Granel", "2025-12-19")
    assert (fila["estado"], fila["precio_usd_t"]) == ("vacio", None)


def test_el_archivo_en_ingles_no_se_usa_ni_cambia_la_lectura(tmp_path):
    """La hoja ENGLISH trae una etiqueta en castellano («Viernes» en CA1) y dos celdas distintas: no se lee."""

    def romper_en(h, libro):
        libro["ENGLISH"].cell(row=6, column=2, value=1)

    p = _copia(tmp_path, romper_en)
    assert _producto(leer(p), "Trigo", "Exportación: Granel", "2025-12-19")["precio_usd_t"] == 180.0


# --- rechazos -------------------------------------------------------------------------------------------------------


def test_una_planilla_sin_la_hoja_en_castellano_se_rechaza(tmp_path):
    def renombrar(h, libro):
        h.title = "ES"

    with pytest.raises(CamaraInvalido, match="no tiene la hoja `ESPAÑOL`"):
        leer(_copia(tmp_path, renombrar))


def test_una_cabecera_distinta_se_rechaza(tmp_path):
    with pytest.raises(CamaraInvalido, match="la celda A1 es"):
        leer(_copia(tmp_path, lambda h, libro: h.cell(row=1, column=1, value="Producto por tonelada")))


def test_una_columna_que_no_es_viernes_ni_miercoles_se_rechaza(tmp_path):
    with pytest.raises(CamaraInvalido, match="no declara viernes ni miércoles"):
        leer(_copia(tmp_path, lambda h, libro: h.cell(row=1, column=2, value="Lunes")))


def test_una_fecha_en_texto_se_rechaza(tmp_path):
    with pytest.raises(CamaraInvalido, match="no es una fecha"):
        leer(_copia(tmp_path, lambda h, libro: h.cell(row=2, column=2, value="2025-12-19")))


def test_una_fecha_repetida_se_rechaza(tmp_path):
    def repetir(h, libro):
        h.cell(row=2, column=3, value=datetime(2025, 12, 19))

    with pytest.raises(CamaraInvalido, match="2025-12-19 aparece dos veces"):
        leer(_copia(tmp_path, repetir))


def test_unas_fechas_fuera_de_orden_se_rechazan(tmp_path):
    with pytest.raises(CamaraInvalido, match="no están en orden"):
        leer(_copia(tmp_path, lambda h, libro: h.cell(row=2, column=2, value=datetime(2026, 12, 30))))


def test_un_precio_cero_o_negativo_se_rechaza(tmp_path):
    with pytest.raises(CamaraInvalido, match="no es un número positivo"):
        leer(_copia(tmp_path, lambda h, libro: h.cell(row=6, column=2, value=0)))
    with pytest.raises(CamaraInvalido, match="no es un número positivo"):
        leer(_copia(tmp_path, lambda h, libro: h.cell(row=6, column=2, value=-180)))


def test_un_precio_infinito_o_nan_se_rechazan(monkeypatch):
    from uydatos import hojas

    for malo in (float("inf"), float("nan")):
        filas = hojas.leer(PLANILLA, "ESPAÑOL")
        filas[5][1] = malo
        monkeypatch.setattr(camara_granos.hojas, "leer", lambda ruta, hoja=None: filas)
        with pytest.raises(CamaraInvalido, match="no es un número positivo"):
            leer(PLANILLA)


def test_un_precio_booleano_se_rechaza(tmp_path):
    with pytest.raises(CamaraInvalido, match="es booleano"):
        leer(_copia(tmp_path, lambda h, libro: h.cell(row=6, column=2, value=True)))


def test_un_texto_que_no_es_precio_ni_rango_ni_nominal_se_rechaza(tmp_path):
    with pytest.raises(CamaraInvalido, match="«Consultar»"):
        leer(_copia(tmp_path, lambda h, libro: h.cell(row=6, column=2, value="Consultar")))


def test_un_rango_invertido_se_rechaza(tmp_path):
    with pytest.raises(CamaraInvalido, match="rango 190/180"):
        leer(_copia(tmp_path, lambda h, libro: h.cell(row=5, column=2, value="190/180")))


def test_un_decimal_con_coma_se_rechaza_en_lugar_de_adivinar(tmp_path):
    """No se midió ningún decimal en la pizarra: 0 celdas con coma o punto en los dos archivos medidos."""
    with pytest.raises(CamaraInvalido, match="«180,5»"):
        leer(_copia(tmp_path, lambda h, libro: h.cell(row=6, column=2, value="180,5")))


def test_una_fila_con_precios_y_sin_producto_se_rechaza(tmp_path):
    with pytest.raises(CamaraInvalido, match="no dice el producto"):
        leer(_copia(tmp_path, lambda h, libro: h.cell(row=4, column=1).__setattr__("value", None)))


def test_un_producto_antes_de_su_grupo_se_rechaza(tmp_path):
    with pytest.raises(CamaraInvalido, match="antes de cualquier grupo"):
        leer(_copia(tmp_path, lambda h, libro: h.delete_rows(3)))


def test_un_producto_repetido_se_rechaza(tmp_path):
    def repetir(h, libro):
        h.cell(row=5, column=1, value=h.cell(row=4, column=1).value)

    with pytest.raises(CamaraInvalido, match="aparece dos veces"):
        leer(_copia(tmp_path, repetir))


def test_una_columna_con_datos_despues_de_la_ultima_fecha_se_rechaza(tmp_path):
    def agregar(h, libro):
        h.cell(row=4, column=h.max_column + 1, value=180)

    with pytest.raises(CamaraInvalido, match="la columna 97 no declara viernes ni miércoles"):
        leer(_copia(tmp_path, agregar))


def test_un_producto_que_nombra_dos_posiciones_se_rechaza(tmp_path):
    def ambos(h, libro):
        h.cell(row=4, column=1, value="Trigo puesto en Montevideo o en Nueva Palmira")

    with pytest.raises(CamaraInvalido, match="nombra"):
        leer(_copia(tmp_path, ambos))


def test_algo_que_no_es_una_planilla_se_rechaza(tmp_path):
    p = tmp_path / "x.xlsx"
    p.write_text("<html>Error</html>", encoding="utf-8")
    with pytest.raises(CamaraInvalido, match="no es un XLSX"):
        leer(p)


# --- la página ------------------------------------------------------------------------------------------------------

PAGINA = (
    "<p>Al 23.12.2026</p>"
    '<a href="https://camaramercantil.com.uy/wp-content/uploads/2026/12/2026.12.23_MIERCOLES.xlsx">2026</a>'
    '<a href="https://camaramercantil.com.uy/wp-content/uploads/2025/12/2025.12.19_VIERNES.xlsx">2025</a>'
    '<a href="https://camaramercantil.com.uy/wp-content/uploads/2024/12/WEB-CEREALES-2024-7.xlsx">2024</a>'
    '<a href="https://camaramercantil.com.uy/wp-content/uploads/2023/01/WEB-CEREALES-2014.xls">2014</a>'
)


def test_la_url_vigente_es_la_del_archivo_mas_reciente(monkeypatch):
    monkeypatch.setattr(camara_granos.red, "pedir", lambda url: PAGINA.encode())
    assert url_vigente() == "https://camaramercantil.com.uy/wp-content/uploads/2026/12/2026.12.23_MIERCOLES.xlsx"


def test_el_mas_reciente_se_elige_por_la_fecha_del_nombre_y_no_por_el_orden(monkeypatch):
    html = (
        '<a href="https://camaramercantil.com.uy/wp-content/uploads/2027/01/2027.01.05_VIERNES.xlsx">x</a>'
        '<a href="https://camaramercantil.com.uy/wp-content/uploads/2026/12/2026.12.23_MIERCOLES.xlsx">y</a>'
    )
    monkeypatch.setattr(camara_granos.red, "pedir", lambda url: html.encode())
    assert url_vigente().endswith("/2027/01/2027.01.05_VIERNES.xlsx")


def test_un_enlace_relativo_se_completa_con_el_dominio(monkeypatch):
    html = '<a href="/wp-content/uploads/2027/01/2027.01.05_VIERNES.xlsx">x</a>'
    monkeypatch.setattr(camara_granos.red, "pedir", lambda url: html.encode())
    assert url_vigente() == "https://camaramercantil.com.uy/wp-content/uploads/2027/01/2027.01.05_VIERNES.xlsx"


def test_sin_pagina_se_usa_la_ultima_url_conocida(monkeypatch):
    def cae(url):
        raise OSError("sin red")

    monkeypatch.setattr(camara_granos.red, "pedir", cae)
    assert url_vigente() == camara_granos.URL_RESPALDO
    assert camara_granos.URL_RESPALDO.endswith("/2026/12/2026.12.23_MIERCOLES.xlsx")


def test_una_pagina_sin_archivos_fechados_se_rechaza(monkeypatch):
    html = '<a href="https://camaramercantil.com.uy/wp-content/uploads/2024/12/WEB-CEREALES-2024-7.xlsx">2024</a>'
    monkeypatch.setattr(camara_granos.red, "pedir", lambda url: html.encode())
    with pytest.raises(CamaraInvalido, match="0 enlaces"):
        url_vigente()


@pytest.mark.parametrize(
    "nombre",
    ["2026.13.40_MIERCOLES.xlsx", "2026.02.30_VIERNES.xlsx"],
)
def test_un_nombre_con_fecha_imposible_se_rechaza(monkeypatch, nombre):
    html = f'<a href="https://camaramercantil.com.uy/wp-content/uploads/2026/12/{nombre}">x</a>'
    monkeypatch.setattr(camara_granos.red, "pedir", lambda url: html.encode())
    with pytest.raises(CamaraInvalido, match="no es una fecha"):
        url_vigente()


def test_dos_enlaces_con_la_misma_fecha_se_rechazan(monkeypatch):
    html = (
        '<a href="https://camaramercantil.com.uy/wp-content/uploads/2026/12/2026.12.23_MIERCOLES.xlsx">x</a>'
        '<a href="https://camaramercantil.com.uy/wp-content/uploads/2026/12/2026.12.23_VIERNES.xlsx">y</a>'
    )
    monkeypatch.setattr(camara_granos.red, "pedir", lambda url: html.encode())
    with pytest.raises(CamaraInvalido, match="dos enlaces con la fecha 2026-12-23"):
        url_vigente()


def test_el_dia_del_nombre_no_tiene_que_coincidir_con_el_de_la_semana(monkeypatch):
    """La Cámara rotula días que no son: 2026-02-17 es martes y en la planilla dice «Miércoles»."""
    html = '<a href="https://camaramercantil.com.uy/wp-content/uploads/2026/12/2026.12.23_VIERNES.xlsx">x</a>'
    monkeypatch.setattr(camara_granos.red, "pedir", lambda url: html.encode())
    assert url_vigente().endswith("2026.12.23_VIERNES.xlsx")


# --- descarga, sello y línea de comandos ---------------------------------------------------------------------------


def test_descargar_pasa_por_red_y_usa_la_url_vigente(monkeypatch, tmp_path):
    pedidas = []

    def bajar(url, destino, **kw):
        pedidas.append((url, Path(destino)))
        return Path(destino)

    monkeypatch.setattr(camara_granos, "url_vigente", lambda: "https://x/2026/12/2026.12.23_MIERCOLES.xlsx")
    monkeypatch.setattr(camara_granos.red, "bajar", bajar)
    assert camara_granos.descargar(tmp_path / "granos.xlsx") == tmp_path / "granos.xlsx"
    assert pedidas == [("https://x/2026/12/2026.12.23_MIERCOLES.xlsx", tmp_path / "granos.xlsx")]


CORTAFUEGOS = b"<!DOCTYPE html><html><head><title>One moment, please...</title></head><body></body></html>"


def test_la_pagina_del_cortafuegos_es_falta_de_respuesta_y_no_una_fuente_cambiada(monkeypatch):
    """No cae en `URL_RESPALDO`: devolver una planilla vieja como la vigente escondería el problema."""
    monkeypatch.setattr(camara_granos.red, "pedir", lambda url: CORTAFUEGOS)
    with pytest.raises(red.ErrorDeRed, match="cortafuegos") as e:
        url_vigente()
    assert e.value.codigo is None


def test_el_cortafuegos_en_lugar_de_la_planilla_no_deja_el_archivo(monkeypatch, tmp_path):
    def bajar(url, destino, **kw):
        destino.write_bytes(CORTAFUEGOS)
        return destino

    monkeypatch.setattr(camara_granos.red, "bajar", bajar)
    with pytest.raises(red.ErrorDeRed, match="cortafuegos"):
        camara_granos.descargar(tmp_path / "granos.xlsx", "https://x/2026.12.23_MIERCOLES.xlsx")
    assert not (tmp_path / "granos.xlsx").exists()


def test_una_pagina_sin_enlaces_dice_que_llego(monkeypatch):
    """Sin la marca del cortafuegos sigue siendo un cambio de la fuente, con el título y el tamaño a la vista."""
    html = "<title>Sitio\n renovado</title>"
    monkeypatch.setattr(camara_granos.red, "pedir", lambda url: html.encode())
    with pytest.raises(CamaraInvalido, match=rf"0 enlaces.*'Sitio renovado'.*{len(html)} bytes"):
        url_vigente()


def test_el_sello_cita_archivo_url_y_filas():
    s = camara_granos.sello(PLANILLA, url="https://x/2026/12/2026.12.23_MIERCOLES.xlsx", filas=FILAS)
    assert s["sha256"] == "3c66c74f33fadf9b70112fc5d776fdbc734c86562f26d98973534d67e86ee5b6"
    assert s["bytes"] == 49254 and s["filas"] == FILAS
    assert s["url"].endswith("2026.12.23_MIERCOLES.xlsx")
    assert s["licencia"] is None  # la Cámara no declara licencia y no se le atribuye una


def test_la_linea_de_comandos(capsys):
    assert main(["ver", str(PLANILLA), "2026-12-23"]) == 0
    salida = capsys.readouterr().out
    assert "# 95 fechas, 2025-12-19 a 2026-12-23" in salida
    assert "13 cotizados" in salida and "205/210" in salida
    assert main(["ver", str(PLANILLA), "2026-12-24"]) == 1
    assert main(["ver", "no_existe.xlsx", "2026-12-23"]) == 1


def test_la_forma_de_la_fuente_es_la_declarada(monkeypatch, tmp_path):
    """`verificar_fuente` baja la pizarra y devuelve su forma, sin tocar la red de verdad."""
    monkeypatch.setattr(camara_granos, "descargar", lambda destino, url=None: PLANILLA)
    r = camara_granos.verificar_fuente(tmp_path)
    assert r == {"ruta": PLANILLA, "filas": FILAS, "columnas": list(camara_granos.COLUMNAS)}
    assert camara_granos.REGISTRO["lector"] == "camara_granos" and camara_granos.REGISTRO["tipo"] == "url"
    json.dumps(camara_granos.REGISTRO)


# --- contra la fuente real -----------------------------------------------------------------------------------------


@pytest.mark.red
def test_la_fuente_real_conserva_la_forma_medida(verificar_real):
    """Medido el 2026-12-24: 3.230 filas (34 productos x 95 fechas) y 8 columnas; crece 34 filas por fecha nueva."""
    r = verificar_real("camara_granos")
    assert r["filas"] >= 3000
    assert r["columnas"] == list(camara_granos.COLUMNAS)


@pytest.mark.red
def test_el_archivo_real_es_la_pizarra_fechada_de_la_camara(tmp_path):
    """La URL vigente sale de la página y la última fecha de la planilla es la del nombre del archivo."""
    from uydatos import hojas

    url = url_vigente()
    ruta = camara_granos.descargar(tmp_path / "granos.xlsx", url)
    assert hojas.nombres(ruta) == ["ESPAÑOL", "ENGLISH"]
    filas = leer(ruta)
    fechas = sorted({f["fecha"] for f in filas})
    assert len(fechas) >= 95
    assert fechas[-1] == f"{url.split('/')[-1][:10]}".replace(".", "-")
    assert sum(1 for f in filas if f["estado"] in ("precio", "rango")) > 500
