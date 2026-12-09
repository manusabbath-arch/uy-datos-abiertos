"""Perfiles de salud sin tráfico real, incluso al simular la descarga."""

import hashlib
import json
from io import BytesIO
from pathlib import Path
from urllib.error import URLError

import pytest

from uydatos import ancap_ventas, confiabilidad, red

FIXTURES = Path(__file__).with_name("fixtures") / "confiabilidad"
ANTES = FIXTURES / "ventas-a.csv"
DESPUES = FIXTURES / "ventas-b.csv"


def _ventas(informe):
    return next(f for f in informe["fuentes"] if f["lector"] == "ancap_ventas")


def _prohibida(*args, **kwargs):
    pytest.fail("el control offline intentó salir a la red")


def test_copia_offline_con_sello_y_revision(monkeypatch, tmp_path):
    monkeypatch.setattr(red, "_abrir", _prohibida)
    copia = tmp_path / "ruta-privada.csv"
    datos = DESPUES.read_bytes()
    copia.write_bytes(datos)
    leer = ancap_ventas.leer

    def reemplazar_original(privada):
        copia.write_bytes(b"reemplazo concurrente")
        assert privada.read_bytes() == datos
        return leer(privada)

    def leer_copia(ruta):
        return reemplazar_original(ruta) if ruta.name == "ventas.csv" else leer(ruta)

    monkeypatch.setattr(ancap_ventas, "leer", leer_copia)
    informe = confiabilidad.medir(copia=copia, anterior=ANTES)
    confiabilidad.validar(informe)
    ventas = _ventas(informe)
    assert ventas["sello"]["sha256"] == hashlib.sha256(datos).hexdigest()
    assert ventas["sello"]["bytes"] == len(datos)
    assert ventas["sello"]["bajado"] is None
    r = ventas["controles"]
    assert {k: v["estado"] for k, v in r.items()} == {
        "accesibilidad": "UNKNOWN",
        "integridad": "PASS",
        "esquema": "PASS",
        "dominio": "PASS",
        "cobertura": "PASS",
        "frescura": "UNKNOWN",
        "revisiones": "WARNING",
    }
    assert r["revisiones"]["comunes"] == 2
    assert r["revisiones"]["revisadas"] == 1
    assert r["revisiones"]["nuevas"] == 2
    assert "ruta-privada" not in json.dumps(informe)


@pytest.mark.parametrize(
    "cuerpo, control",
    [(b"", "integridad"), (b"mal;formato\n", "esquema"), (b"***dominio***", "dominio")],
)
def test_dato_invalido_no_se_confunde_con_caida(tmp_path, cuerpo, control):
    ruta = tmp_path / "ventas.csv"
    if cuerpo == b"***dominio***":
        cuerpo = DESPUES.read_bytes().replace(b"4,50", b"NaN")
    ruta.write_bytes(cuerpo)
    r = _ventas(confiabilidad.medir(copia=ruta))["controles"]
    assert r[control]["estado"] == "FAIL"
    assert r["accesibilidad"]["estado"] == "UNKNOWN"


def test_sha_esperado_y_tampering():
    r = confiabilidad.medir(copia=ANTES, sha256_esperado="0" * 64)
    controles = _ventas(r)["controles"]
    assert controles["integridad"]["estado"] == "FAIL"
    assert controles["esquema"]["estado"] == "UNKNOWN"
    controles["integridad"]["estado"] = "PASS"
    with pytest.raises(ValueError, match="SHA-256"):
        confiabilidad.validar(r)


def test_comparacion_temporal_y_abstencion(monkeypatch):
    monkeypatch.setattr(red, "_abrir", _prohibida)
    vacio = confiabilidad.medir()
    assert {c["estado"] for f in vacio["fuentes"] for c in f["controles"].values()} == {"UNKNOWN"}
    a = confiabilidad.medir(copia=ANTES)
    b = confiabilidad.medir(copia=DESPUES, anterior=ANTES)
    (cambios,) = confiabilidad.comparar(a, b)["cambios"]
    assert cambios["controles"]["cobertura"]["antes"]["meses_ausentes"] == ["2024-02"]
    assert cambios["controles"]["cobertura"]["despues"]["estado"] == "PASS"
    assert cambios["sha256_antes"] != cambios["sha256_despues"]
    with pytest.raises(ValueError, match="cronológico"):
        confiabilidad.comparar(b, a)


@pytest.mark.parametrize(
    "cuerpo, largo, accesibilidad, integridad",
    [(None, 0, "FAIL", "UNKNOWN"), (b"", 0, "PASS", "FAIL"), (b"x", 2, "PASS", "FAIL"), (b"x", 1, "PASS", "PASS")],
)
def test_descarga_opt_in(monkeypatch, cuerpo, largo, accesibilidad, integridad):
    monkeypatch.setattr(ancap_ventas, "url_vigente", lambda: ancap_ventas.URL_CSV)
    monkeypatch.setattr(red, "INTENTOS", 1)

    def abrir(pedido, timeout):
        if cuerpo is None:
            raise URLError("dirección privada del proxy")
        respuesta = BytesIO(cuerpo)
        respuesta.headers = {"Content-Length": str(largo)}
        return respuesta

    monkeypatch.setattr(red, "_abrir", abrir)
    informe = confiabilidad.medir(en_red=True)
    r = _ventas(informe)["controles"]
    assert r["accesibilidad"]["estado"] == accesibilidad
    assert r["integridad"]["estado"] == integridad
    assert "direcci" not in r["accesibilidad"]["motivo"]
    if cuerpo == b"x" and largo == 1:
        assert r["esquema"]["estado"] == "FAIL"


def test_permutacion_no_cambia_revisiones(tmp_path):
    encabezado, *filas = DESPUES.read_text(encoding="utf-8").splitlines()
    invertida = tmp_path / "invertida.csv"
    invertida.write_text("\n".join([encabezado, *reversed(filas)]) + "\n", encoding="utf-8")
    r = _ventas(confiabilidad.medir(copia=invertida, anterior=DESPUES))["controles"]["revisiones"]
    assert r["estado"] == "PASS" and r["revisadas"] == 0


def test_una_copia_sin_solapamiento_no_prueba_estabilidad(tmp_path):
    anterior = tmp_path / "anterior.csv"
    anterior.write_bytes(ANTES.read_bytes().replace(b";2024;", b";2023;"))
    r = _ventas(confiabilidad.medir(copia=DESPUES, anterior=anterior))["controles"]["revisiones"]
    assert r["estado"] == "UNKNOWN"
    assert r["comunes"] == 0


def test_el_sha_esperado_correcto_habilita_el_parseo():
    huella = hashlib.sha256(ANTES.read_bytes()).hexdigest()
    r = _ventas(confiabilidad.medir(copia=ANTES, sha256_esperado=huella.upper()))["controles"]
    assert r["integridad"]["cotejo_sha256_esperado"] is True
    assert r["dominio"]["estado"] == "PASS"
