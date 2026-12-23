"""Tells apart "the source did not answer" from "the source changed" in the `red` tests.

A `red` test that fails with `ErrorDeRed` is reported as xfail, never as passed, and listed in
`informes/no-contesta.json`. Any other exception still fails: that is the alarm.
"""

import json
import re

import pytest

from uydatos.red import ErrorDeRed

_URL = re.compile(r"https?://\S+?(?=:(?:\s|$)|\s|$)")
_NO_CONTESTA = pytest.StashKey[list]()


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
