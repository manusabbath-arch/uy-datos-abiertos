"""Una sola forma de salir a la red: `User-Agent`, timeout y reintentos, en un lugar.

Los lectores no llaman a `urllib` directamente. Motivo medido el 2026-10-09: `bcu.descargar()`
mandaba `Content-Type` y `SOAPAction` pero **ningun `User-Agent`**, y los timeouts iban de 60 a 90
segundos segun el archivo. Un servidor que bloquee `Python-urllib` bloqueaba una fuente y no las
 otras, sin que nada lo dijera.

    python -m uydatos.red https://catalogodatos.gub.uy/api/3/action/package_list
"""

from __future__ import annotations

import argparse
import http.client
import os
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Optional, Sequence

from uydatos import USER_AGENT, errores

TIMEOUT = 60
TIMEOUT_DESCARGA = 180
# Un servidor que gotea bytes no dispara el timeout de socket (cada `recv` recibe algo). Medido el 2026-12-17 en
# `ckan-data.montevideo.gub.uy`: ~50 KB/s normal. Si en una ventana de 60 s el ritmo cae bajo 2 KB/s, se corta.
VENTANA_LENTA = 60.0
MINIMO_BYTES_S = 2048
INTENTOS = 3
ESPERA = 2.0
CHUNK = 64 * 1024  # el pico de una bajada: un trozo mas el buffer, nunca el archivo entero


class ErrorDeRed(OSError):
    """No se pudo traer la respuesta. `codigo` es el estado HTTP, o `None` si no hubo respuesta.

    Un 404 o un 410 dicen que la direccion cambio y que esperar no la arregla; un 5xx o un `None`
    (DNS, corte, lectura truncada, respuesta vacia) dicen que la fuente no responde ahora. El texto
    ya traia el codigo, pero quien consume no tiene por que leerlo de un mensaje. Hereda de
    `OSError` a proposito: un `except OSError` escrito contra una version anterior sigue valiendo.
    """

    def __init__(self, mensaje: str, *, codigo: Optional[int] = None) -> None:
        super().__init__(mensaje)
        self.codigo = codigo


# Los 4xx que dicen «a vos no» o «ahora no». Medidos en el CI: 403 (Ambiente, OPP) y 405 (Parlamento).
_BLOQUEO = frozenset({403, 405, 408, 429})


def no_contesto(error: ErrorDeRed) -> bool:
    """Si la fuente no respondio: sin estado HTTP (DNS, corte), un 5xx o un bloqueo.

    Un 404 o un 410 no cuentan: son una respuesta, la direccion cambio.
    """
    return error.codigo is None or error.codigo >= 500 or error.codigo in _BLOQUEO


def _abrir(pedido: urllib.request.Request, timeout: int):
    """La unica llamada de red del paquete. Los tests la reemplazan con `monkeypatch`."""
    return urllib.request.urlopen(pedido, timeout=timeout)  # noqa: S310 - la URL la fija el lector


def pedido(
    url: str,
    *,
    datos: Optional[bytes] = None,
    cabeceras: Optional[dict[str, str]] = None,
) -> urllib.request.Request:
    """El `Request` con el `User-Agent` del paquete, sin salir a la red.

    Lo usan los lectores que necesitan el objeto armado (los tests miran su `User-Agent`); quien
    sale de verdad es `pedir()`.
    """
    return urllib.request.Request(url, data=datos, headers={"User-Agent": USER_AGENT, **(cabeceras or {})})


def codificar(params: dict[str, str]) -> str:
    """El query string de `params`, como lo espera una URL. No sale a la red.

    Vive acá para que ningun lector le hable a `urllib` ni para armar la dirección.
    """
    return urllib.parse.urlencode(params)


def _con_reintentos(lo_que_intenta, url: str):
    """El bucle comun de reintentos: `lo_que_intenta()` consume la respuesta.

    Un 4xx **no** se reintenta: la URL o el recurso estan mal y esperar no los arregla. Todo lo
    demas (5xx, DNS, corte de conexion, lectura truncada) se reintenta con una espera creciente.
    `http.client.HTTPException` (la lectura truncada, `IncompleteRead`) **no** hereda de `OSError`
    y se atrapa aparte: el 2026-11-16 tumbo el cron de `mcp-uruguay` con el archivo de compras de
    27 MB. El mensaje final incluye `ultimo`, asi que nombra la causa.
    """
    ultimo: Optional[Exception] = None
    for intento in range(INTENTOS):
        if intento:
            time.sleep(ESPERA * intento)
        try:
            return lo_que_intenta()
        except urllib.error.HTTPError as e:
            if 400 <= e.code < 500:
                raise ErrorDeRed(f"{url}: el servidor respondio {e.code} {e.reason}", codigo=e.code) from e
            ultimo = e
        except OSError as e:
            ultimo = e
        except http.client.HTTPException as e:
            ultimo = e
    codigo = ultimo.code if isinstance(ultimo, urllib.error.HTTPError) else None
    raise ErrorDeRed(f"{url}: {ultimo} (tras {INTENTOS} intentos)", codigo=codigo) from ultimo


def pedir(
    url: str,
    *,
    datos: Optional[bytes] = None,
    cabeceras: Optional[dict[str, str]] = None,
    timeout: int = TIMEOUT,
) -> bytes:
    """Devuelve el cuerpo de la respuesta. Reintenta lo que puede mejorar solo (ver `_con_reintentos`)."""
    req = pedido(url, datos=datos, cabeceras=cabeceras)

    def lo_pide() -> bytes:
        with _abrir(req, timeout) as r:
            return r.read()

    return _con_reintentos(lo_pide, url)


def _publicar(parcial: Path, destino: Path) -> None:
    """`os.replace` con reintentos: en Windows falla con `PermissionError` si otro hilo o proceso
    estaba reemplazando el mismo destino justo ahora. Si aun así no se puede y ya hay una copia del
    mismo tamaño, esa la publicó otro con los mismos bytes y el parcial propio se descarta."""
    for intento in range(6):
        try:
            os.replace(parcial, destino)
            return
        except PermissionError:
            if intento == 5:
                if destino.exists() and destino.stat().st_size == parcial.stat().st_size:
                    parcial.unlink(missing_ok=True)
                    return
                raise
            time.sleep(0.05 * (intento + 1))


def bajar(
    url: str, destino: Path, *, timeout: int = TIMEOUT_DESCARGA, cabeceras: Optional[dict[str, str]] = None
) -> Path:
    """Baja a `destino`, creando las carpetas que falten. **Una respuesta vacia no se escribe.**

    El cuerpo se escribe en trozos a un temporal en la misma carpeta, y el temporal se publica
    con `os.replace` solo si la bajada salio entera: nunca queda un `destino` parcial (el corte
    del 2026-11-16 no debe dejar un archivo que parezca bueno) y el pico de memoria es un trozo,
    no el archivo. Medido el 2026-11-21 con un cuerpo de 27 MB: `pedir` pica 27.1 MiB y `bajar`
    134 KB (207x menos). `pedir` mantiene su pico: su contrato devuelve el cuerpo entero.

    Entera es, si la respuesta declara `Content-Length`, solo la que llega a esa cifra: con menos
    bytes se lanza una lectura truncada adentro del bucle de reintentos y el `destino` no se
    publica. **Un reintento retoma, no reinicia**: el temporal se conserva y se pide `Range: bytes=N-` con
    `If-Range` (el validador de la primera respuesta); un 200 en vez de 206 significa que el servidor no
    puede retomar o que el archivo cambio, y entonces se rebaja entero.

    Sin `Content-Length` no hay promesa contra la que medir y el comportamiento no cambia.
    """
    destino = Path(destino)
    if destino.is_dir():
        raise IsADirectoryError(f"{destino}: es una carpeta; `destino` tiene que ser la ruta del archivo")
    destino.parent.mkdir(parents=True, exist_ok=True)
    # El temporal lleva sufijo propio: con un nombre fijo (`.<archivo>.parcial`), dos bajadas del
    # mismo destino a la vez escriben el mismo archivo y una publica la copia mezclada de las dos.
    parcial = destino.parent / f".{destino.name}.{secrets.token_hex(4)}.parcial"

    validador: list[str] = []  # el ETag o Last-Modified de la primera respuesta: con eso se pide `If-Range`

    def lo_baja() -> int:
        ya = parcial.stat().st_size if parcial.exists() else 0
        cab = dict(cabeceras or {})
        if ya and validador:
            cab["Range"] = f"bytes={ya}-"
            cab["If-Range"] = validador[0]
        else:
            ya = 0
        with _abrir(pedido(url, cabeceras=cab), timeout=timeout) as r:
            if ya and getattr(r, "status", 200) == 206:
                # Solo se acepta si el rango empieza justo donde quedo el parcial; cualquier otra cosa
                # mezclaria trozos de lugares distintos y publicaria un archivo que parece bueno.
                if not str(r.headers.get("Content-Range", "")).startswith(f"bytes {ya}-"):
                    parcial.unlink(missing_ok=True)
                    raise OSError(f"{url}: el servidor devolvio un rango distinto del pedido (bytes={ya}-)")
                modo = "ab"
            else:  # 200: bajada nueva, o el servidor ignoro el Range, o el archivo cambio (If-Range)
                ya, modo = 0, "wb"
                validador[:] = [v for v in (r.headers.get("ETag"), r.headers.get("Last-Modified")) if v][:1]
            try:
                esperado = int(r.headers.get("Content-Length", "")) + ya
            except ValueError:  # no lo declara (chunked) o no es un numero: no hay promesa que verificar
                esperado = None
            total = ya
            marca, en_marca = time.monotonic(), total
            with open(parcial, modo) as f:
                while trozo := r.read(CHUNK):
                    f.write(trozo)
                    total += len(trozo)
                    ahora = time.monotonic()
                    # Entera no se corta, por lenta que haya sido: no queda nada que retomar, y pedir `Range`
                    # desde el final da un 416.
                    if ahora - marca >= VENTANA_LENTA and total != esperado:
                        if (total - en_marca) / (ahora - marca) < MINIMO_BYTES_S:
                            raise OSError(
                                f"bajada demasiado lenta: menos de {MINIMO_BYTES_S} B/s durante {VENTANA_LENTA:.0f} s"
                            )
                        marca, en_marca = ahora, total
        if esperado is not None and total != esperado:
            raise OSError(f"lectura truncada: Content-Length {esperado}, recibidos {total} bytes")
        return total

    try:
        total = _con_reintentos(lo_baja, url)
    except OSError:
        parcial.unlink(missing_ok=True)
        raise
    if not total:
        parcial.unlink(missing_ok=True)
        raise ErrorDeRed(f"{url}: la respuesta vino vacia; no se escribio nada")
    try:
        _publicar(parcial, destino)
    except OSError:
        parcial.unlink(missing_ok=True)
        raise
    return destino


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.red", description=__doc__.splitlines()[0])
    ap.add_argument("url")
    ap.add_argument("-o", "--salida", type=Path)
    args = ap.parse_args(argv)
    if args.salida:
        print(bajar(args.url, args.salida))
    else:
        sys.stdout.buffer.write(pedir(args.url))
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))
