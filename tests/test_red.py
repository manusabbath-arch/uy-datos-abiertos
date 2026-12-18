"""La unica salida a la red del paquete: `User-Agent`, timeout y reintentos en un lugar."""

from __future__ import annotations

import http.client
import tracemalloc
import urllib.error

import pytest

from uydatos import USER_AGENT, red


class _Respuesta:
    def __init__(self, datos: bytes, headers: dict[str, str] | None = None):
        self._datos = datos
        self._leido = False
        # `HTTPResponse` trae las cabeceras; `bajar()` mira el `Content-Length` que declaro el servidor.
        self.headers = headers or {}

    def read(self, n=None) -> bytes:
        # `HTTPResponse.read(n)` consume: con `n=None` da el cuerpo entero una vez
        # y luego vacio; con `n` entrega trozos. La fake imita ese contrato.
        if self._leido:
            return b""
        self._leido = True
        return self._datos

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class TestUserAgentYTimeout:
    def test_toda_peticion_lleva_el_user_agent_del_paquete(self, monkeypatch):
        visto = {}

        def abrir(pedido, timeout):
            visto["ua"] = pedido.get_header("User-agent")
            visto["timeout"] = timeout
            return _Respuesta(b"ok")

        monkeypatch.setattr(red, "_abrir", abrir)
        assert red.pedir("https://ejemplo.uy/x") == b"ok"
        assert visto["ua"] == USER_AGENT
        assert visto["timeout"] == red.TIMEOUT

    def test_las_cabeceras_propias_ganan_sobre_la_del_paquete(self, monkeypatch):
        visto = {}

        def abrir(pedido, timeout):
            visto["ct"] = pedido.get_header("Content-type")
            return _Respuesta(b"")

        monkeypatch.setattr(red, "_abrir", abrir)
        red.pedir("https://ejemplo.uy/x", datos=b"<x/>", cabeceras={"Content-Type": "text/xml"})
        assert visto["ct"] == "text/xml"


class TestReintentos:
    def test_reintenta_un_error_de_red_y_termina_bien(self, monkeypatch):
        intentos = []

        def abrir(pedido, timeout):
            intentos.append(1)
            if len(intentos) < 3:
                raise urllib.error.URLError("sin ruta al host")
            return _Respuesta(b"ok")

        monkeypatch.setattr(red, "_abrir", abrir)
        monkeypatch.setattr(red.time, "sleep", lambda s: None)
        assert red.pedir("https://ejemplo.uy/x") == b"ok"
        assert len(intentos) == 3

    def test_un_404_no_se_reintenta(self, monkeypatch):
        intentos = []

        def abrir(pedido, timeout):
            intentos.append(1)
            raise urllib.error.HTTPError("https://ejemplo.uy/x", 404, "Not Found", {}, None)

        monkeypatch.setattr(red, "_abrir", abrir)
        with pytest.raises(OSError, match="404"):
            red.pedir("https://ejemplo.uy/x")
        assert len(intentos) == 1

    def test_si_se_agotan_los_intentos_el_error_dice_cuantos(self, monkeypatch):
        def abrir(pedido, timeout):
            raise urllib.error.URLError("sin ruta al host")

        monkeypatch.setattr(red, "_abrir", abrir)
        monkeypatch.setattr(red.time, "sleep", lambda s: None)
        with pytest.raises(OSError, match="3 intentos"):
            red.pedir("https://ejemplo.uy/x")

    def test_reintenta_una_lectura_truncada_y_termina_bien(self, monkeypatch):
        """Medido el 2026-11-16: el archivo de compras de 27 MB llego cortado a
        `mcp-uruguay` y el cron se cayo. `IncompleteRead` no es un `OSError`, asi
        que salia del bucle sin reintentar."""
        intentos = []

        class _Cortada(_Respuesta):
            def read(self, n=None) -> bytes:
                raise http.client.IncompleteRead(b"parcial", 10)

        def abrir(pedido, timeout):
            intentos.append(1)
            if len(intentos) == 1:
                return _Cortada(b"")
            return _Respuesta(b"ok")

        monkeypatch.setattr(red, "_abrir", abrir)
        monkeypatch.setattr(red.time, "sleep", lambda s: None)
        assert red.pedir("https://ejemplo.uy/x") == b"ok"
        assert len(intentos) == 2

    def test_si_todas_las_lecturas_se_truncan_el_error_nombra_la_causa(self, monkeypatch):
        class _Cortada(_Respuesta):
            def read(self, n=None) -> bytes:
                raise http.client.IncompleteRead(b"parcial", 10)

        monkeypatch.setattr(red, "_abrir", lambda pedido, timeout: _Cortada(b""))
        monkeypatch.setattr(red.time, "sleep", lambda s: None)
        with pytest.raises(OSError, match="IncompleteRead"):
            red.pedir("https://ejemplo.uy/x")


class TestErrorDeRed:
    """Un 404 (la URL se mudo) y un 503 (el servidor esta caido) piden cosas distintas a quien
    consume: el codigo viaja en el error, no solo en el texto."""

    def test_un_404_lleva_su_codigo(self, monkeypatch):
        def abrir(pedido, timeout):
            raise urllib.error.HTTPError("https://ejemplo.uy/x", 404, "Not Found", {}, None)

        monkeypatch.setattr(red, "_abrir", abrir)
        with pytest.raises(red.ErrorDeRed, match="404") as e:
            red.pedir("https://ejemplo.uy/x")
        assert e.value.codigo == 404

    def test_un_503_que_agota_los_intentos_lleva_su_codigo(self, monkeypatch):
        def abrir(pedido, timeout):
            raise urllib.error.HTTPError("https://ejemplo.uy/x", 503, "Service Unavailable", {}, None)

        monkeypatch.setattr(red, "_abrir", abrir)
        monkeypatch.setattr(red.time, "sleep", lambda s: None)
        with pytest.raises(red.ErrorDeRed, match="3 intentos") as e:
            red.pedir("https://ejemplo.uy/x")
        assert e.value.codigo == 503

    def test_sin_respuesta_http_el_codigo_es_none(self, monkeypatch):
        def abrir(pedido, timeout):
            raise urllib.error.URLError("sin ruta al host")

        monkeypatch.setattr(red, "_abrir", abrir)
        monkeypatch.setattr(red.time, "sleep", lambda s: None)
        with pytest.raises(red.ErrorDeRed) as e:
            red.pedir("https://ejemplo.uy/x")
        assert e.value.codigo is None

    def test_una_respuesta_vacia_al_bajar_no_tiene_codigo(self, monkeypatch, tmp_path):
        monkeypatch.setattr(red, "_abrir", lambda pedido, timeout: _Respuesta(b""))
        with pytest.raises(red.ErrorDeRed, match="vacia") as e:
            red.bajar("https://ejemplo.uy/x", tmp_path / "x.csv")
        assert e.value.codigo is None

    def test_sigue_siendo_un_oserror(self):
        assert issubclass(red.ErrorDeRed, OSError)


class TestBajar:
    def test_una_respuesta_vacia_no_se_escribe(self, monkeypatch, tmp_path):
        monkeypatch.setattr(red, "_abrir", lambda pedido, timeout: _Respuesta(b""))
        destino = tmp_path / "x.csv"
        with pytest.raises(OSError, match="vacia"):
            red.bajar("https://ejemplo.uy/x", destino)
        assert not destino.exists()

    def test_lo_bajado_se_escribe_tal_cual_vino(self, monkeypatch, tmp_path):
        monkeypatch.setattr(red, "_abrir", lambda pedido, timeout: _Respuesta(b"a;b\n1;2\n"))
        destino = red.bajar("https://ejemplo.uy/x", tmp_path / "sub" / "x.csv")
        assert destino.read_bytes() == b"a;b\n1;2\n"

    def test_un_archivo_cortado_se_rebaja_entero(self, monkeypatch, tmp_path):
        intentos = []

        class _Cortada(_Respuesta):
            def read(self, n=None) -> bytes:
                raise http.client.IncompleteRead(b"parcial", 10)

        def abrir(pedido, timeout):
            intentos.append(1)
            if len(intentos) == 1:
                return _Cortada(b"")
            return _Respuesta(b"a;b\n1;2\n")

        monkeypatch.setattr(red, "_abrir", abrir)
        monkeypatch.setattr(red.time, "sleep", lambda s: None)
        destino = red.bajar("https://ejemplo.uy/x", tmp_path / "compras.csv")
        assert destino.read_bytes() == b"a;b\n1;2\n"

    def test_una_bajada_grande_no_pasa_el_cuerpo_por_memoria(self, monkeypatch, tmp_path):
        """Medido el 2026-11-16 con `pedir` y `bajar`: 27 MB de archivo dan 27 MB de
        pico. `bajar` escribe en trozos: el pico queda en un trozo y el buffer, no
        en el archivo entero. El contenido de la fake se preasigna antes de trazar
        para que los trozos no cuenten en la medicion."""
        trozos = [b"x" * red.CHUNK for _ in range(48)]  # 48 * 64 KiB = 3 MiB
        cuerpo = b"".join(trozos)

        class _EnTrozos:
            def __init__(self, trozos):
                self._trozos = list(trozos)
                self.headers = {}  # no declara `Content-Length`

            def read(self, n=None) -> bytes:
                return self._trozos.pop(0) if self._trozos else b""

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        monkeypatch.setattr(red, "_abrir", lambda pedido, timeout: _EnTrozos(trozos))
        destino = tmp_path / "grande.csv"
        tracemalloc.start()
        try:
            red.bajar("https://ejemplo.uy/x", destino)
            pico = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        assert destino.read_bytes() == cuerpo
        assert pico < 1024 * 1024  # menos de un tercio del cuerpo; la bajada entera en memoria daba >= 3 MiB

    def test_dos_bajadas_a_la_vez_no_publican_un_archivo_mezclado(self, monkeypatch, tmp_path):
        """El parcial era `.<destino>.parcial`: dos bajadas al mismo destino compartían el temporal."""
        import threading
        from concurrent.futures import ThreadPoolExecutor

        barrera = threading.Barrier(2, timeout=10)

        class _EnDosTandas(_Respuesta):
            def __init__(self, trozos):
                self._trozos, self._i = trozos, 0
                self.headers = {}  # no declara `Content-Length`

            def read(self, n=None) -> bytes:
                if self._i >= len(self._trozos):
                    return b""
                trozo = self._trozos[self._i]
                self._i += 1
                if self._i == 2:  # entre la primera tanda y la segunda, el otro escribe la suya
                    barrera.wait()
                return trozo

        letras = iter("AB")
        tandas = {"A": [b"A" * 400, b"A" * 400], "B": [b"B" * 400, b"B" * 100]}
        monkeypatch.setattr(red, "_abrir", lambda pedido, timeout: _EnDosTandas(tandas[next(letras)]))
        destino = tmp_path / "x.csv"
        una, otra = b"A" * 800, b"B" * 500

        def bajar(_):
            try:
                red.bajar("https://ejemplo.uy/x", destino)
            except Exception as e:  # noqa: BLE001 - el fallo es lo que se está midiendo
                return e
            return None

        with ThreadPoolExecutor(max_workers=2) as pool:
            salidas = list(pool.map(bajar, range(2)))
        assert all(s is None for s in salidas), salidas
        # Se lee recién cuando los dos terminaron: en Windows, leer mientras el otro hace el
        # `os.replace` es un `PermissionError` del sistema, no una copia mezclada.
        assert destino.read_bytes() in {una, otra}
        assert list(tmp_path.iterdir()) == [destino]  # tampoco quedan parciales

    def test_bajar_que_falla_no_deja_archivo_ni_parcial(self, monkeypatch, tmp_path):
        """El `destino` nunca queda parcial: se baja a un temporal en la misma
        carpeta y se publica con `os.replace` solo si la bajada salio entera."""

        class _CortadaSiempre(_Respuesta):
            def read(self, n=None) -> bytes:
                raise http.client.IncompleteRead(b"parcial", 10)

        monkeypatch.setattr(red, "_abrir", lambda pedido, timeout: _CortadaSiempre(b""))
        monkeypatch.setattr(red.time, "sleep", lambda s: None)
        with pytest.raises(OSError, match="IncompleteRead"):
            red.bajar("https://ejemplo.uy/x", tmp_path / "compras.csv")
        assert not (tmp_path / "compras.csv").exists()
        assert list(tmp_path.iterdir()) == []  # tampoco queda el temporal

    def test_un_destino_que_es_carpeta_falla_antes_de_salir_a_la_red(self, monkeypatch, tmp_path):
        """Issue #36: con una carpeta como `destino` se bajaban los ~27 MB enteros y recien al
        publicar fallaba `os.replace` con `IsADirectoryError`."""

        def abrir(pedido, timeout):
            raise AssertionError("no deberia salir a la red")

        monkeypatch.setattr(red, "_abrir", abrir)
        with pytest.raises(IsADirectoryError, match="carpeta"):
            red.bajar("https://ejemplo.uy/x", tmp_path)
        assert list(tmp_path.iterdir()) == []

    def test_una_respuesta_mas_corta_que_su_content_length_se_rebaja(self, monkeypatch, tmp_path):
        """`read(CHUNK)` devuelve b"" antes de llegar al Content-Length y eso se daba por una
        bajada entera: el archivo cortado llego a publicarse como si estuviera bueno."""
        intentos = []

        def abrir(pedido, timeout):
            intentos.append(1)
            if len(intentos) == 1:
                return _Respuesta(b"a;b\n1;", headers={"Content-Length": "100"})
            return _Respuesta(b"a;b\n1;2\n")

        monkeypatch.setattr(red, "_abrir", abrir)
        monkeypatch.setattr(red.time, "sleep", lambda s: None)
        destino = red.bajar("https://ejemplo.uy/x", tmp_path / "compras.csv")
        assert destino.read_bytes() == b"a;b\n1;2\n"
        assert len(intentos) == 2

    def test_si_siempre_llega_cortada_no_se_publica_y_el_error_da_las_cifras(self, monkeypatch, tmp_path):
        monkeypatch.setattr(
            red, "_abrir", lambda pedido, timeout: _Respuesta(b"a;b", headers={"Content-Length": "100"})
        )
        monkeypatch.setattr(red.time, "sleep", lambda s: None)
        with pytest.raises(OSError, match="Content-Length 100, recibidos 3 bytes"):
            red.bajar("https://ejemplo.uy/x", tmp_path / "compras.csv")
        assert not (tmp_path / "compras.csv").exists()
        assert list(tmp_path.iterdir()) == []  # tampoco queda el temporal

    def test_si_el_content_length_coincide_se_publica_normal(self, monkeypatch, tmp_path):
        monkeypatch.setattr(
            red, "_abrir", lambda pedido, timeout: _Respuesta(b"a;b\n1;2\n", headers={"Content-Length": "8"})
        )
        destino = red.bajar("https://ejemplo.uy/x", tmp_path / "compras.csv")
        assert destino.read_bytes() == b"a;b\n1;2\n"

    def test_sin_content_length_el_comportamiento_no_cambia(self, monkeypatch, tmp_path):
        """Sin `Content-Length` no hay promesa contra la que medir: lo que llego se publica tal cual."""
        monkeypatch.setattr(red, "_abrir", lambda pedido, timeout: _Respuesta(b"a;b\n"))
        destino = red.bajar("https://ejemplo.uy/x", tmp_path / "compras.csv")
        assert destino.read_bytes() == b"a;b\n"


class _Servidor:
    """Un servidor de juguete: sirve `cuerpo`, corta el primer intento en `corta_en` bytes y atiende `Range`."""

    def __init__(self, cuerpo: bytes, *, corta_en: int | None = None, respeta_range: bool = True, etag: str = '"v1"'):
        self.cuerpo, self.corta_en, self.respeta_range, self.etag = cuerpo, corta_en, respeta_range, etag
        self.pedidos: list[dict[str, str | None]] = []

    def __call__(self, pedido, timeout):
        rango, si_rango = pedido.get_header("Range"), pedido.get_header("If-range")
        self.pedidos.append({"range": rango, "if-range": si_rango})
        desde = 0
        status, headers = 200, {"ETag": self.etag}
        if rango and self.respeta_range and si_rango in (None, self.etag):
            desde = int(rango.removeprefix("bytes=").rstrip("-"))
            status = 206
            headers["Content-Range"] = f"bytes {desde}-{len(self.cuerpo) - 1}/{len(self.cuerpo)}"
        resto = self.cuerpo[desde:]
        headers["Content-Length"] = str(len(resto))
        corta = self.corta_en if len(self.pedidos) == 1 else None
        return _RespuestaServida(resto, headers, status, corta)


class _RespuestaServida(_Respuesta):
    def __init__(self, datos: bytes, headers: dict[str, str], status: int, corta_en: int | None):
        super().__init__(datos, headers)
        self.status, self._pos, self._corta = status, 0, corta_en

    def read(self, n=None) -> bytes:
        limite = len(self._datos) if self._corta is None else self._corta
        if self._pos >= limite:
            if self._corta is not None and self._pos >= self._corta:
                raise http.client.IncompleteRead(b"", len(self._datos) - self._pos)
            return b""
        trozo = self._datos[self._pos : min(limite, self._pos + (n or limite))]
        self._pos += len(trozo)
        return trozo


class TestReanudar:
    CUERPO = b"a;b\n" + b"1;2\n" * 50

    def test_una_bajada_cortada_retoma_desde_el_byte_recibido(self, monkeypatch, tmp_path):
        srv = _Servidor(self.CUERPO, corta_en=60)
        monkeypatch.setattr(red, "_abrir", srv)
        monkeypatch.setattr(red.time, "sleep", lambda s: None)
        destino = red.bajar("https://ejemplo.uy/x", tmp_path / "x.csv")
        assert destino.read_bytes() == self.CUERPO
        assert srv.pedidos[0]["range"] is None
        assert srv.pedidos[1]["range"] == "bytes=60-"
        assert srv.pedidos[1]["if-range"] == '"v1"'  # solo se retoma si el archivo no cambio

    def test_si_el_servidor_ignora_el_range_se_rebaja_entero_sin_duplicar(self, monkeypatch, tmp_path):
        srv = _Servidor(self.CUERPO, corta_en=60, respeta_range=False)
        monkeypatch.setattr(red, "_abrir", srv)
        monkeypatch.setattr(red.time, "sleep", lambda s: None)
        destino = red.bajar("https://ejemplo.uy/x", tmp_path / "x.csv")
        assert destino.read_bytes() == self.CUERPO

    def test_si_el_archivo_cambio_entre_intentos_no_mezcla_versiones(self, monkeypatch, tmp_path):
        srv = _Servidor(self.CUERPO, corta_en=60)

        def abrir(pedido, timeout):
            r = srv(pedido, timeout)
            if len(srv.pedidos) == 1:
                srv.etag = '"v2"'  # lo republican justo despues del corte
                srv.cuerpo = b"a;b\n" + b"9;9\n" * 50
            return r

        monkeypatch.setattr(red, "_abrir", abrir)
        monkeypatch.setattr(red.time, "sleep", lambda s: None)
        destino = red.bajar("https://ejemplo.uy/x", tmp_path / "x.csv")
        assert destino.read_bytes() == b"a;b\n" + b"9;9\n" * 50

    def test_un_206_con_otro_rango_no_se_publica(self, monkeypatch, tmp_path):
        srv = _Servidor(self.CUERPO, corta_en=60)

        def abrir(pedido, timeout):
            r = srv(pedido, timeout)
            if len(srv.pedidos) > 1:
                r.headers["Content-Range"] = "bytes 0-9/204"  # no empieza donde se pidio
            return r

        monkeypatch.setattr(red, "_abrir", abrir)
        monkeypatch.setattr(red.time, "sleep", lambda s: None)
        destino = red.bajar("https://ejemplo.uy/x", tmp_path / "x.csv")
        assert destino.read_bytes() == self.CUERPO

    def test_si_siempre_falla_no_queda_parcial(self, monkeypatch, tmp_path):
        monkeypatch.setattr(red, "_abrir", lambda pedido, timeout: _Servidor(self.CUERPO, corta_en=10)(pedido, timeout))
        monkeypatch.setattr(red.time, "sleep", lambda s: None)
        with pytest.raises(red.ErrorDeRed):
            red.bajar("https://ejemplo.uy/x", tmp_path / "x.csv")
        assert list(tmp_path.iterdir()) == []


class TestLentitud:
    """Un servidor que gotea bytes no dispara el timeout de socket: la guarda mira el ritmo."""

    class _Gotea(_Respuesta):
        def __init__(self, reloj):
            super().__init__(b"")
            self.reloj = reloj

        def read(self, n=None) -> bytes:
            self.reloj[0] += 10.0  # cada trozo tarda 10 s y trae 10 bytes: 1 B/s
            return b"x" * 10

    def test_una_bajada_que_gotea_se_corta_y_no_deja_parcial(self, monkeypatch, tmp_path):
        reloj = [0.0]
        monkeypatch.setattr(red.time, "monotonic", lambda: reloj[0])
        monkeypatch.setattr(red.time, "sleep", lambda s: None)
        monkeypatch.setattr(red, "_abrir", lambda pedido, timeout: self._Gotea(reloj))
        with pytest.raises(red.ErrorDeRed, match="demasiado lenta"):
            red.bajar("https://ejemplo.uy/x", tmp_path / "x.csv")
        assert list(tmp_path.iterdir()) == []

    def test_una_bajada_lenta_pero_sostenida_termina(self, monkeypatch, tmp_path):
        reloj = [0.0]
        trozos = [b"a" * 100_000] * 5  # 100 KB cada 10 s: 10 KB/s, por encima del minimo

        class _Lenta(_Respuesta):
            def read(self, n=None) -> bytes:
                if not trozos:
                    return b""
                reloj[0] += 10.0
                return trozos.pop()

        monkeypatch.setattr(red.time, "monotonic", lambda: reloj[0])
        monkeypatch.setattr(red, "_abrir", lambda pedido, timeout: _Lenta(b""))
        assert red.bajar("https://ejemplo.uy/x", tmp_path / "x.csv").stat().st_size == 500_000
