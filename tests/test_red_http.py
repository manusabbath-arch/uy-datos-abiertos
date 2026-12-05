"""Prueba el encuadre HTTP real sin conexión de red."""

from __future__ import annotations

import gzip
import http.client
import io

import pytest

from uydatos import red

URL = "https://ejemplo.uy/serie.csv"
CSV_306 = (
    "id,tipo,series_id,timestart,timeend,nombre,descripcion,unit_id,timeupdate,valor\n"
    "1,puntual,77,2026-10-23T03:00:00.000Z,2026-10-23T03:00:00.000Z,"
    "fixture_sintetico,,,2026-10-23T03:00:00.000Z,30.1\n"
    "2,puntual,77,2026-10-26T03:00:00.000Z,2026-10-26T03:00:00.000Z,"
    "fixture_sintetico,,,2026-10-26T03:00:00.000Z,30.2\n"
).encode()


def _respuesta(cuerpo, cabeceras=b""):
    class Socket:
        def makefile(self, modo):
            assert modo == "rb"
            return io.BytesIO(b"HTTP/1.1 200 OK\r\nConnection: close\r\n" + cabeceras + b"\r\n" + cuerpo)

    r = http.client.HTTPResponse(Socket())
    r.begin()
    return r


def _transporte(monkeypatch, *respuestas):
    llamadas = []
    pasos = iter(respuestas)

    def abrir(pedido, timeout):
        llamadas.append(pedido.full_url)
        cuerpo, cabeceras = next(pasos)
        return _respuesta(cuerpo, cabeceras)

    monkeypatch.setattr(red, "_abrir", abrir)
    monkeypatch.setattr(red.time, "sleep", lambda _: None)
    return llamadas


@pytest.mark.parametrize("anterior", [None, b"descarga anterior aceptada"])
def test_rechaza_csv_truncado_aunque_las_filas_recibidas_sean_completas(tmp_path, monkeypatch, anterior):
    assert len(CSV_306) == 306
    llamadas = _transporte(monkeypatch, *[(CSV_306, b"Content-Length: 419\r\n")] * red.INTENTOS)
    destino = tmp_path / "serie.csv"
    if anterior is not None:
        destino.write_bytes(anterior)
    with pytest.raises(OSError, match=r"respuesta truncada: .*306 bytes.*113.*intentos"):
        red.bajar(URL, destino)
    assert llamadas == [URL] * red.INTENTOS
    assert not list(tmp_path.glob("*.parcial"))
    if anterior is None:
        assert not destino.exists()
    else:
        assert destino.read_bytes() == anterior


@pytest.mark.parametrize(
    ("cuerpo", "cabeceras"),
    [
        (CSV_306, b"Content-Length: 306\r\n"),
        (CSV_306, b""),
        (b"132\r\n" + CSV_306 + b"\r\n0\r\n\r\n", b"Transfer-Encoding: chunked\r\n"),
    ],
    ids=["longitud-conocida", "fin-por-cierre", "chunked"],
)
def test_acepta_los_mismos_bytes_completos_en_varios_trozos(tmp_path, monkeypatch, cuerpo, cabeceras):
    monkeypatch.setattr(red, "CHUNK", 64)
    llamadas = _transporte(monkeypatch, (cuerpo, cabeceras))
    destino = tmp_path / "serie.csv"
    assert red.bajar(URL, destino) == destino
    assert destino.read_bytes() == CSV_306
    assert llamadas == [URL]
    assert sorted(tmp_path.iterdir()) == [destino]


def test_cuerpo_chunked_sin_bloque_terminal_no_se_publica(tmp_path, monkeypatch):
    cuerpo = b"132\r\n" + CSV_306 + b"\r\n"
    _transporte(monkeypatch, *[(cuerpo, b"Transfer-Encoding: chunked\r\n")] * red.INTENTOS)
    destino = tmp_path / "serie.csv"
    destino.write_bytes(b"previo")
    with pytest.raises(OSError, match="IncompleteRead"):
        red.bajar(URL, destino)
    assert destino.read_bytes() == b"previo"
    assert sorted(tmp_path.iterdir()) == [destino]


@pytest.mark.parametrize("delta", [0, 1])
def test_chunk_es_tamano_de_lectura_y_no_limite_de_archivo(tmp_path, monkeypatch, delta):
    cuerpo = b"x" * (red.CHUNK + delta)
    _transporte(monkeypatch, (cuerpo, f"Content-Length: {len(cuerpo)}\r\n".encode()))
    destino = tmp_path / "serie.csv"
    assert red.bajar(URL, destino).read_bytes() == cuerpo


def test_gzip_se_comprueba_y_conserva_sobre_sus_bytes_codificados(tmp_path, monkeypatch):
    cuerpo = gzip.compress(CSV_306)
    cabeceras = f"Content-Length: {len(cuerpo)}\r\nContent-Encoding: gzip\r\n".encode()
    _transporte(monkeypatch, (cuerpo, cabeceras))
    assert red.bajar(URL, tmp_path / "serie.csv.gz").read_bytes() == cuerpo


def test_reintento_publica_solo_el_cuerpo_completo(tmp_path, monkeypatch):
    destino = tmp_path / "serie.csv"
    destino.write_bytes(b"previo")
    llamadas = []

    def abrir(pedido, timeout):
        assert destino.read_bytes() == b"previo"
        llamadas.append(pedido.full_url)
        longitud = 419 if len(llamadas) == 1 else 306
        return _respuesta(CSV_306, f"Content-Length: {longitud}\r\n".encode())

    monkeypatch.setattr(red, "_abrir", abrir)
    monkeypatch.setattr(red.time, "sleep", lambda _: None)
    assert red.bajar(URL, destino).read_bytes() == CSV_306
    assert llamadas == [URL, URL]
    assert sorted(tmp_path.iterdir()) == [destino]
