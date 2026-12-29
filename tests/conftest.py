"""Tells apart "the source did not answer" from "the source changed" in the `red` tests.

A `red` test that fails because the source is down or blocks the runner is reported as xfail, never
as passed, and listed in `informes/no-contesta.json`. Anything else still fails: that is the alarm. A
404 or a 410 is an answer too, "that address is gone", so it also fails.
"""

import json
import re

import pytest

from uydatos import verificar
from uydatos.red import ErrorDeRed, no_contesto

_URL = re.compile(r"https?://\S+?(?=:(?:\s|$)|\s|$)")
_CODIGO = re.compile(r"(?:respondio|HTTP Error) (\d{3})\b")
_NO_CONTESTA = pytest.StashKey[list]()


@pytest.fixture
def verificar_real():
    """`verificar.verificar` for `red` tests: returns the report of a healthy source.

    `verificar` reports a failure instead of raising. A network one is raised again, so an unreachable
    source is told apart from a broken contract.
    """

    def _verificar(lector):
        r = verificar.verificar(lector)
        tipo, _, mensaje = r["motivo"].partition(": ")
        if tipo == "ErrorDeRed":
            codigo = _CODIGO.search(mensaje)
            raise ErrorDeRed(mensaje, codigo=int(codigo[1]) if codigo else None)
        assert r["ok"] is True, (lector, r["motivo"])
        return r

    return _verificar


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    resultado = yield
    informe = resultado.get_result()
    if item.get_closest_marker("red") is None:
        return
    casos = item.config.stash.setdefault(_NO_CONTESTA, [])
    if call.excinfo is None or not call.excinfo.errisinstance(ErrorDeRed):
        return
    error = call.excinfo.value
    if not no_contesto(error):
        return
    url = _URL.search(str(error))
    casos.append(
        {"test": item.nodeid, "url": url.group() if url else None, "codigo": error.codigo, "error": str(error)}
    )
    informe.outcome = "skipped"
    informe.wasxfail = f"no contestó: {error}"


def pytest_sessionfinish(session):
    casos = session.config.stash.get(_NO_CONTESTA, None)
    if casos is None:  # no `red` test ran
        return
    destino = session.config.rootpath / "informes" / "no-contesta.json"
    destino.parent.mkdir(exist_ok=True)
    destino.write_text(json.dumps(casos, ensure_ascii=False, indent=2), encoding="utf-8")
