"""DINAGUA: las trampas del Observatorio Hidrológico, reproducidas sobre un recorte de la respuesta real.

`fixtures/dinagua_datos.json` son todas las series (todos los trozos de un día) de tres estaciones de nivel y
dos de caudal (una de ellas del proveedor `cessQ`) de `/api/datos`, bajadas el 09/12/2026;
`dinagua_reservas.json` es `/api/reservas` entero.
No sale a la red.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from uydatos import dinagua
from uydatos.dinagua import DinaguaInvalido

FIXTURES = Path(__file__).parent / "fixtures"
DATOS = FIXTURES / "dinagua_datos.json"
RESERVAS = FIXTURES / "dinagua_reservas.json"


def _serie(nombre="X", proveedor="DINAGUA", eventos=None, unidad="m", lat="-32.1", lon="-56.2"):
    return {
        "estacion": {"stationName": nombre, "lat": lat, "lon": lon},
        "proveedor": proveedor,
        "locationId": "1",
        "units": unidad,
        "events": eventos
        if eventos is not None
        else [{"date": "2026-12-09", "time": "00:00:00", "value": "1.0", "flag": "0"}],
    }


def _escribir(tmp_path, nivel=None, caudales=None) -> Path:
    ruta = tmp_path / "datos.json"
    ruta.write_text(json.dumps({"nivelRio": nivel or [], "caudales": caudales or []}), encoding="utf-8")
    return ruta


# --- fusionar: una estación no es una serie ---------------------------------------------------------------


def test_las_series_de_un_dia_se_fusionan_en_una_estacion():
    """Medido: 662 series de nivel son 106 estaciones; sin fusionar todo recuento se multiplica por seis."""
    d = dinagua.leer_datos(DATOS)
    assert d["series"] == 29 and len(d["nivel"]) == 3 and len(d["caudal"]) == 2
    claves = {(e["proveedor"], e["nombre"]) for e in d["nivel"]}
    assert claves == {("UTE", "PASO MANUEL DIAZ (RHT)"), ("CTM", "ARAPEY CHICO"), ("DINAGUA", "CARMELO (ATRACADERO)")}


def test_las_lecturas_quedan_ordenadas_y_sin_repetir_la_medianoche_de_dos_trozos():
    for est in dinagua.leer_datos(DATOS)["nivel"]:
        instantes = [(x["fecha"], x["hora"]) for x in est["lecturas"]]
        assert instantes == sorted(set(instantes)), est["nombre"]
    ute = next(e for e in dinagua.leer_datos(DATOS)["nivel"] if e["proveedor"] == "UTE")
    assert [x["hora"] for x in ute["lecturas"] if x["fecha"] == "2026-12-05"].count("00:00") == 1


def test_cuando_dos_trozos_discrepan_gana_el_posterior_y_se_cuenta():
    """cessQ: 1,22 en un trozo y 1,24 en los dos siguientes para el mismo instante. Gana el posterior."""
    d = dinagua.leer_datos(DATOS)
    assert d["conflictos"] == 1
    modelo = next(e for e in d["caudal"] if e["proveedor"] == "cessQ")
    lectura = next(x for x in modelo["lecturas"] if (x["fecha"], x["hora"]) == ("2026-12-04", "10:00"))
    assert lectura["valor"] == 1.24


def test_dos_proveedores_con_el_mismo_nombre_son_dos_estaciones():
    d = dinagua.leer_datos(DATOS)
    fray = [e for e in d["caudal"] if e["nombre"] == "Fray Marcos"]
    assert {e["proveedor"] for e in fray} == {"DINAGUA", "cessQ"}


def test_la_unidad_y_las_coordenadas_salen_de_la_fuente():
    d = dinagua.leer_datos(DATOS)
    assert {e["unidad"] for e in d["nivel"]} == {"m"} and {e["unidad"] for e in d["caudal"]} == {"m3/s"}
    carmelo = next(e for e in d["nivel"] if e["nombre"].startswith("CARMELO"))
    assert (carmelo["lat"], carmelo["lon"]) == (-34.0092, -58.2903)


# --- -999 ---------------------------------------------------------------------------------------------------


def test_el_menos_999_de_las_reservas_es_sin_dato_y_no_un_nivel():
    """Paso Severino el 09/12: `-999.0` junto a `36`. Un embalse a -999 m es el error que esto evita."""
    reservas = dinagua.leer_reservas(RESERVAS)
    severino = next(r for r in reservas if r["nombre"] == "Represa Paso Severino")
    altura = severino["parametros"]["H.obs"]
    assert altura[-1] == {"fecha": "2026-12-09", "valor": None}
    # `V.val` trae ceros reales; lo que no puede quedar es el centinela como número.
    assert all(p["valor"] is None or p["valor"] >= 0 for serie in severino["parametros"].values() for p in serie)
    assert altura[-2]["valor"] == 36.0


def test_las_reservas_quedan_por_id_y_por_parametro_en_orden_de_fecha():
    reservas = dinagua.leer_reservas(RESERVAS)
    assert [r["id"] for r in reservas] == ["OSE_02", "OSE_03"]
    for r in reservas:
        assert set(r["parametros"]) == {"H.obs", "V.cal", "V.val"}
        fechas = [p["fecha"] for p in r["parametros"]["H.obs"]]
        assert fechas == sorted(fechas)


def test_un_menos_999_en_nivel_es_none_y_se_cuenta(tmp_path):
    eventos = [
        {"date": "2026-12-09", "time": "00:00:00", "value": "-999.0", "flag": "0"},
        {"date": "2026-12-09", "time": "01:00:00", "value": "2.5", "flag": "0"},
        {"date": "2026-12-09", "time": "02:00:00", "value": "no es un numero", "flag": "0"},
    ]
    d = dinagua.leer_datos(_escribir(tmp_path, [_serie(eventos=eventos)]))
    assert [x["valor"] for x in d["nivel"][0]["lecturas"]] == [None, 2.5, None]
    assert (d["sin_dato"], d["ilegibles"]) == (1, 1)


def test_un_nivel_negativo_real_no_se_confunde_con_el_centinela(tmp_path):
    """Hay 975 lecturas negativas y mínimos de -2,41 m: el cero de la escala no es el del mar."""
    eventos = [{"date": "2026-12-09", "time": "00:00:00", "value": "-2.41", "flag": "0"}]
    d = dinagua.leer_datos(_escribir(tmp_path, [_serie(eventos=eventos)]))
    assert d["nivel"][0]["lecturas"][0]["valor"] == -2.41 and d["sin_dato"] == 0


# --- rechazos -----------------------------------------------------------------------------------------------


def test_lo_que_no_es_json_se_rechaza_con_su_comienzo(tmp_path):
    ruta = tmp_path / "datos.json"
    ruta.write_text("<html>Service Unavailable</html>", encoding="utf-8")
    with pytest.raises(DinaguaInvalido, match="no es JSON.*html"):
        dinagua.leer_datos(ruta)


@pytest.mark.parametrize("seccion", ["nivelRio", "caudales"])
def test_una_seccion_ausente_se_rechaza(tmp_path, seccion):
    ruta = tmp_path / "datos.json"
    ruta.write_text(json.dumps({s: [] for s in ("nivelRio", "caudales") if s != seccion}), encoding="utf-8")
    with pytest.raises(DinaguaInvalido, match=seccion):
        dinagua.leer_datos(ruta)


def test_una_serie_sin_nombre_de_estacion_se_rechaza(tmp_path):
    with pytest.raises(DinaguaInvalido, match="stationName"):
        dinagua.leer_datos(_escribir(tmp_path, [_serie(nombre="  ")]))


def test_una_unidad_distinta_a_la_declarada_se_rechaza(tmp_path):
    with pytest.raises(DinaguaInvalido, match="unidad 'cm'.*'m'"):
        dinagua.leer_datos(_escribir(tmp_path, [_serie(unidad="cm")]))


@pytest.mark.parametrize(
    "evento",
    [{"date": "2026-13-40", "time": "00:00:00", "value": "1"}, {"date": "2026-12-09", "time": "25:61", "value": "1"}],
)
def test_una_lectura_con_fecha_u_hora_imposible_se_rechaza(tmp_path, evento):
    with pytest.raises(DinaguaInvalido, match="fecha u hora"):
        dinagua.leer_datos(_escribir(tmp_path, [_serie(eventos=[evento])]))


def test_una_fila_de_reserva_incompleta_se_rechaza(tmp_path):
    ruta = tmp_path / "reservas.json"
    ruta.write_text(json.dumps([{"id": "OSE_02", "param": "H.obs", "fecha": "2026-12-09"}]), encoding="utf-8")
    with pytest.raises(DinaguaInvalido, match="fila 1"):
        dinagua.leer_reservas(ruta)


# --- buscar y cerca_de --------------------------------------------------------------------------------------


def test_buscar_ignora_tildes_y_mayusculas():
    d = dinagua.leer_datos(DATOS)
    assert [e["nombre"] for e in dinagua.buscar(d["nivel"], "carmelo")] == ["CARMELO (ATRACADERO)"]
    assert dinagua.buscar(d["nivel"], "Arapéy") and dinagua.buscar(d["nivel"], "no existe") == []


def test_cerca_de_ordena_por_distancia_y_deja_afuera_las_que_no_tienen_punto(tmp_path):
    serie_sin_punto = _serie(nombre="SIN PUNTO", lat=None, lon=None)
    d = dinagua.leer_datos(
        _escribir(
            tmp_path,
            [
                _serie(nombre="CERCA", lat="-31.0", lon="-57.0"),
                _serie(nombre="LEJOS", lat="-34.0", lon="-54.0"),
                serie_sin_punto,
            ],
        )
    )
    cerca = dinagua.cerca_de(d["nivel"], -31.1, -57.1, cantidad=5)
    assert [e["nombre"] for e, _ in cerca] == ["CERCA", "LEJOS"]
    assert cerca[0][1] < 20 and cerca[1][1] > 100


def test_el_resumen_toma_la_ultima_lectura_con_valor_y_no_la_ultima_a_secas(tmp_path):
    eventos = [
        {"date": "2026-12-08", "time": "00:00:00", "value": "3.0", "flag": "0"},
        {"date": "2026-12-09", "time": "00:00:00", "value": "-999.0", "flag": "0"},
    ]
    est = dinagua.leer_datos(_escribir(tmp_path, [_serie(eventos=eventos)]))["nivel"][0]
    r = dinagua.resumen(est)
    assert r["ultima"]["valor"] == 3.0 and (r["lecturas"], r["con_valor"]) == (2, 1)
    assert r["hasta"] == "2026-12-09"  # la ventana llega hasta ahí; el último dato con valor es de antes


def test_una_estacion_sin_lecturas_se_resume_sin_inventar():
    r = dinagua.resumen({"lecturas": []})
    assert r["ultima"] is None and r["minimo"] is None and r["desde"] is None


# --- CLI ----------------------------------------------------------------------------------------------------


def test_la_cli_resume_un_archivo_sin_salir_a_la_red(capsys):
    assert dinagua.main(["resumen", str(DATOS), "arapey"]) == 0
    salida = capsys.readouterr().out
    assert "ARAPEY CHICO" in salida and "conflictos" in salida


def test_la_cli_rechaza_un_archivo_roto_y_devuelve_uno(tmp_path, capsys):
    ruta = tmp_path / "x.json"
    ruta.write_text("[]", encoding="utf-8")
    assert dinagua.main(["resumen", str(ruta)]) == 1
    assert "rechazado" in capsys.readouterr().err


@pytest.mark.parametrize("valor", ["NaN", "Infinity", "-Infinity", "nan"])
def test_un_valor_no_finito_es_ilegible_y_no_una_medicion(tmp_path, valor):
    eventos = [
        {"date": "2026-12-09", "time": "00:00:00", "value": "2.5", "flag": "0"},
        {"date": "2026-12-09", "time": "01:00:00", "value": valor, "flag": "0"},
    ]
    d = dinagua.leer_datos(_escribir(tmp_path, [_serie(eventos=eventos)]))
    assert [x["valor"] for x in d["nivel"][0]["lecturas"]] == [2.5, None]
    assert d["ilegibles"] == 1


def test_dos_lecturas_con_segundos_distintos_no_se_fusionan_en_una(tmp_path):
    eventos = [
        {"date": "2026-12-09", "time": "10:00:05", "value": "1.0", "flag": "0"},
        {"date": "2026-12-09", "time": "10:00:55", "value": "2.0", "flag": "0"},
    ]
    with pytest.raises(DinaguaInvalido, match="trae segundos"):
        dinagua.leer_datos(_escribir(tmp_path, [_serie(eventos=eventos)]))


@pytest.mark.parametrize("nombre", [123, 4.5, ["X"], {"a": 1}, True, "   "])
def test_un_nombre_de_estacion_que_no_es_un_texto_se_rechaza_sin_un_attributeerror(tmp_path, nombre):
    serie = _serie()
    serie["estacion"]["stationName"] = nombre
    with pytest.raises(DinaguaInvalido, match="serie sin `estacion.stationName`"):
        dinagua.leer_datos(_escribir(tmp_path, [serie]))


@pytest.mark.parametrize(
    "lat, lon", [(float("nan"), -56.2), (-34.9, float("nan")), (float("inf"), 0.0), (-95.0, -56.2)]
)
def test_cerca_de_rechaza_coordenadas_que_no_lo_son(lat, lon):
    estaciones = dinagua.leer_datos(FIXTURES / "dinagua_datos.json")["nivel"]
    with pytest.raises(DinaguaInvalido, match="no son coordenadas geográficas válidas"):
        dinagua.cerca_de(estaciones, lat, lon, 3)


# --- la serie propia: la ventana de 6 días no es historia -------------------------------------------------


def _dia(fecha: str, valores: dict[str, str], nombre: str = "X", unidad: str = "m") -> dict:
    """Una copia de `leer_datos` con las lecturas de un día: `{"06:00": "1.0"}`."""
    eventos = [{"date": fecha, "time": f"{h}:00", "value": v, "flag": "0"} for h, v in valores.items()]
    return dinagua.leer_datos(_escribir_para_serie([_serie(nombre=nombre, unidad=unidad, eventos=eventos)]))


def _escribir_para_serie(series) -> Path:
    import tempfile

    ruta = Path(tempfile.mkdtemp()) / "datos.json"
    ruta.write_text(json.dumps({"nivelRio": series, "caudales": []}), encoding="utf-8")
    return ruta


def test_acumular_guarda_la_primera_captura_y_sumar_la_misma_no_agrega_nada(tmp_path):
    d = tmp_path / "serie"
    uno = dinagua.acumular(d, _dia("2026-12-08", {"06:00": "1.0", "12:00": "1.5"}))
    assert (uno["nuevas"], uno["revisadas"], uno["estaciones"]) == (2, 0, 1)
    assert (uno["desde"], uno["hasta"]) == ("2026-12-08 06:00", "2026-12-08 12:00")
    dos = dinagua.acumular(d, _dia("2026-12-08", {"06:00": "1.0", "12:00": "1.5"}))
    assert (dos["nuevas"], dos["revisadas"]) == (0, 0)
    assert (d / dinagua.SERIE).exists()


def test_dos_capturas_con_dias_distintos_se_suman_sin_repetir_el_solapamiento(tmp_path):
    d = tmp_path / "serie"
    dinagua.acumular(d, _dia("2026-12-08", {"06:00": "1.0", "12:00": "1.5"}))
    segunda = dinagua.acumular(d, _dia("2026-12-09", {"00:00": "1.6", "06:00": "1.7"}))
    assert segunda["nuevas"] == 2
    s = dinagua.serie(d, "X")
    assert [x["hora"] for x in s["lecturas"]] == ["06:00", "12:00", "00:00", "06:00"]
    assert (s["dias_con_lectura"], s["huecos"]) == (2, [])


def test_una_lectura_que_llega_distinta_actualiza_y_queda_en_revisiones(tmp_path):
    d = tmp_path / "serie"
    dinagua.acumular(d, _dia("2026-12-08", {"06:00": "1.22"}))
    segunda = dinagua.acumular(d, _dia("2026-12-08", {"06:00": "1.24"}))
    assert (segunda["nuevas"], segunda["revisadas"]) == (0, 1)
    s = dinagua.serie(d, "X")
    assert s["lecturas"][0]["valor"] == 1.24
    assert s["revisiones"] == [
        {"instante": "2026-12-08 06:00", "antes": 1.22, "ahora": 1.24, "captura": segunda["captura"]}
    ]


def test_una_lectura_sin_dato_se_guarda_y_el_valor_es_none(tmp_path):
    d = tmp_path / "serie"
    dinagua.acumular(d, _dia("2026-12-07", {"06:00": "1.0"}))
    dinagua.acumular(d, _dia("2026-12-08", {"06:00": "-999.0"}))
    dinagua.acumular(d, _dia("2026-12-09", {"06:00": "1.1"}))
    s = dinagua.serie(d, "X")
    assert [x["valor"] for x in s["lecturas"]] == [1.0, None, 1.1]
    assert s["huecos"] == ["2026-12-08"]  # un día entero sin valor es un hueco


def test_un_dia_sin_ninguna_lectura_en_el_medio_es_un_hueco_que_no_se_rellena(tmp_path):
    d = tmp_path / "serie"
    dinagua.acumular(d, _dia("2026-12-01", {"06:00": "1.0"}))
    dinagua.acumular(d, _dia("2026-12-04", {"06:00": "1.1"}))
    s = dinagua.serie(d, "X")
    assert (s["dias_con_lectura"], s["huecos"]) == (2, ["2026-12-02", "2026-12-03"])


def test_una_estacion_que_cambia_de_unidad_rechaza_la_captura_entera(tmp_path):
    """El lector ya rechaza una unidad que no es la de la variable; esto cubre una serie guardada que cambió."""
    d = tmp_path / "serie"
    dinagua.acumular(d, _dia("2026-12-08", {"06:00": "1.0"}))
    otra = {
        "nivel": [
            {
                "proveedor": "DINAGUA",
                "id": "1",
                "nombre": "X",
                "lat": -34.9,
                "lon": -56.2,
                "unidad": "m3/s",
                "lecturas": [{"fecha": "2026-12-09", "hora": "06:00", "valor": 2.0, "flag": "0"}],
            }
        ],
        "caudal": [],
    }
    with pytest.raises(DinaguaInvalido, match="la unidad cambió de 'm' a 'm3/s'"):
        dinagua.acumular(d, otra)
    assert len(dinagua.serie(d, "X")["lecturas"]) == 1  # la transacción no dejó nada a medias


def test_la_identidad_de_la_estacion_incluye_proveedor_y_no_solo_el_nombre(tmp_path):
    d = tmp_path / "serie"
    estaciones = [
        _serie(
            nombre="Fray Marcos",
            proveedor="DINAGUA",
            eventos=[{"date": "2026-12-08", "time": "06:00", "value": "1.0", "flag": "0"}],
        ),
        _serie(
            nombre="Fray Marcos",
            proveedor="cessQ",
            eventos=[{"date": "2026-12-08", "time": "06:00", "value": "1.2", "flag": "0"}],
        ),
    ]
    r = dinagua.acumular(d, dinagua.leer_datos(_escribir_para_serie(estaciones)))
    assert (r["estaciones"], r["nuevas"]) == (2, 2)


def test_serie_sin_texto_cuenta_y_una_serie_vacia_se_rechaza(tmp_path):
    d = tmp_path / "serie"
    with pytest.raises(DinaguaInvalido, match="la serie está vacía"):
        dinagua.serie(d)
    dinagua.acumular(d, _dia("2026-12-08", {"06:00": "1.0"}))
    assert dinagua.serie(d)["estaciones"] == 1
    with pytest.raises(DinaguaInvalido, match="no coincide con ninguna estación"):
        dinagua.serie(d, "no existe")


def test_capturar_baja_y_acumula_sin_salir_a_la_red(monkeypatch, tmp_path):
    llamadas = []

    def falso(destino):
        llamadas.append(destino)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(
            json.dumps(
                {
                    "nivelRio": [
                        _serie(eventos=[{"date": "2026-12-09", "time": "06:00", "value": "3.0", "flag": "0"}])
                    ],
                    "caudales": [],
                }
            ),
            encoding="utf-8",
        )
        return destino

    monkeypatch.setattr(dinagua, "descargar_datos", falso)
    r = dinagua.capturar(tmp_path / "serie")
    assert (r["nuevas"], r["estaciones"]) == (1, 1)
    assert llamadas and llamadas[0].name == "datos.json"
    assert dinagua.serie(tmp_path / "serie", "X")["lecturas"][0]["valor"] == 3.0


def test_la_linea_de_comandos_captura_y_muestra_la_serie(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(
        dinagua,
        "capturar",
        lambda d: {
            "captura": "2026-12-09T10:00:00",
            "nuevas": 3,
            "revisadas": 1,
            "estaciones": 1,
            "desde": "2026-12-08 06:00",
            "hasta": "2026-12-09 06:00",
        },
    )
    assert dinagua.main(["capturar", str(tmp_path / "serie")]) == 0
    assert "3 nuevas, 1 revisadas, 1 estaciones" in capsys.readouterr().out

    def serie_falsa(d, texto=""):
        if not texto:
            return {"estaciones": 2, "actualizado": "2026-12-09T10:00:00"}
        return {
            "nombre": "X",
            "proveedor": "DINAGUA",
            "unidad": "m",
            "dias_con_lectura": 2,
            "lecturas": [{"fecha": "2026-12-09", "hora": "06:00", "valor": 1.5, "flag": "0"}],
            "huecos": [],
        }

    monkeypatch.setattr(dinagua, "serie", serie_falsa)
    assert dinagua.main(["serie", str(tmp_path / "s")]) == 0
    assert "# 2 estaciones" in capsys.readouterr().out
    assert dinagua.main(["serie", str(tmp_path / "s"), "X"]) == 0
    assert "1 lecturas, 2 días" in capsys.readouterr().out


def _par(variable: str, unidad: str, nombre: str = "Y", proveedor: str = "DINAGUA", valor: float = 1.0) -> dict:
    return {
        "proveedor": proveedor,
        "id": "1",
        "nombre": nombre,
        "lat": -34.9,
        "lon": -56.2,
        "unidad": unidad,
        "lecturas": [{"fecha": "2026-12-09", "hora": "06:00", "valor": valor, "flag": "0"}],
    }


def test_serie_desempata_por_variable_y_proveedor(tmp_path):
    d = tmp_path / "serie"
    dinagua.acumular(
        d,
        {
            "nivel": [_par("nivel", "m", valor=1.5), _par("nivel", "m", proveedor="cessQ", valor=1.7)],
            "caudal": [_par("caudal", "m3/s", valor=90.0)],
        },
    )
    assert dinagua.serie(d, "Y", variable="caudal")["lecturas"][0]["valor"] == 90.0
    assert dinagua.serie(d, "Y", variable="nivel")["variable"] == "nivel"
    assert dinagua.serie(d, "Y", variable="nivel", proveedor="cessq")["lecturas"][0]["valor"] == 1.7
    with pytest.raises(DinaguaInvalido, match="no coincide con ninguna estación"):
        dinagua.serie(d, "Y", variable="caudal", proveedor="cessQ")


def test_serie_trata_porcentaje_y_guion_bajo_como_texto_literal(tmp_path):
    d = tmp_path / "serie"
    dinagua.acumular(d, {"nivel": [_par("nivel", "m", nombre="Paso de los Toros")], "caudal": []})
    for comodin in ("%", "_", "P_so"):
        with pytest.raises(DinaguaInvalido, match="no coincide con ninguna estación"):
            dinagua.serie(d, comodin)
