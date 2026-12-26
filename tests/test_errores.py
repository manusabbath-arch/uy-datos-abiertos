"""El contrato de errores: una sola base para los rechazos de las 21 fuentes."""

from __future__ import annotations

import csv
import importlib
import inspect
import io
import json
import pkgutil

import pytest

import uydatos
from uydatos import ancap, errores


def _modulos():
    for info in pkgutil.iter_modules(uydatos.__path__):
        yield importlib.import_module(f"uydatos.{info.name}")


def _clases_de_rechazo():
    """Toda clase del paquete que se llame `*Invalido`/`*Invalida` y sea un `ValueError`.

    Se descubre por introspección a propósito: un lector nuevo con su `*Invalido` suelto cae acá sin
    que nadie se acuerde de agregarlo a una lista.
    """
    for modulo in _modulos():
        for nombre, clase in inspect.getmembers(modulo, inspect.isclass):
            if (
                clase.__module__ == modulo.__name__
                and nombre.endswith(("Invalido", "Invalida"))
                and issubclass(clase, ValueError)
            ):
                yield clase


def test_el_paquete_tiene_las_clases_de_rechazo_que_se_esperan():
    clases = list(_clases_de_rechazo())
    assert len(clases) >= 19, f"solo {len(clases)}: el contrato cambió y este test no se enteró"


def test_todas_las_clases_de_rechazo_heredan_de_datos_invalidos():
    sueltas = sorted(c.__name__ for c in _clases_de_rechazo() if not issubclass(c, errores.DatosInvalidos))
    assert not sueltas, f"no heredan de DatosInvalidos: {sueltas}"


def test_una_sola_base_atrapa_el_rechazo_de_cualquier_lector(tmp_path):
    """Lo que el consumidor necesita: un `except` y no diecinueve. El mensaje sigue siendo del
    dominio (lo dice `AncapInvalido`), pero el tipo que se atrapa es uno."""
    ruta = tmp_path / "mala.csv"
    ruta.write_text("otra;cosa\n1;2\n", encoding="utf-8")
    with pytest.raises(errores.DatosInvalidos):
        ancap.leer_publicaciones(ruta)


@pytest.mark.parametrize(
    "roto", ["NaN", "[Infinity]", '{"a": -Infinity}', "1e400", pytest.param("9" * 5000, id="entero")]
)
def test_json_finito_rechaza_lo_que_json_loads_acepta_o_no_sabe_decir(roto):
    with pytest.raises(json.JSONDecodeError):
        errores.json_finito(roto)


def test_json_finito_lee_igual_que_json_loads_un_json_sano():
    texto = '{"a": [1, 2.5, -3e2, null, "NaN"], "b": true}'
    assert errores.json_finito(texto) == json.loads(texto)


@pytest.mark.parametrize("contenido", [b"\xff\xfe", b"a" * 200_000, b"9" * 5000], ids=["bytes", "campo", "entero"])
def test_lectura_traduce_el_archivo_ilegible_y_nombra_la_ruta(contenido, tmp_path):
    @errores.lectura(ancap.AncapInvalido)
    def leer(ruta):
        return [int(c) for fila in csv.reader(io.StringIO(ruta.read_bytes().decode("utf-8"))) for c in fila]

    ruta = tmp_path / "roto.csv"
    ruta.write_bytes(contenido)
    with pytest.raises(ancap.AncapInvalido, match="roto.csv"):
        leer(ruta)


def test_lectura_no_tapa_un_error_de_programacion(tmp_path):
    @errores.lectura(ancap.AncapInvalido)
    def leer(ruta):
        return int("doce")

    with pytest.raises(ValueError) as e:
        leer(tmp_path)
    assert not isinstance(e.value, errores.DatosInvalidos)
