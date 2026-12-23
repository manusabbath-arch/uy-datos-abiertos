"""The weekly job must tell apart "the source did not answer" from "the source changed"."""

import json
from pathlib import Path

pytest_plugins = "pytester"

CONFTEST = Path(__file__).with_name("conftest.py")

SUITE = """
import pytest
from uydatos.red import ErrorDeRed

@pytest.mark.red
def test_no_contesta():
    raise ErrorDeRed("https://x.uy/a?b=1: el servidor respondio 405 Not Allowed", codigo=405)

@pytest.fixture
def bajada():
    raise ErrorDeRed("https://x.uy/b: timed out")

@pytest.mark.red
def test_no_contesta_en_el_fixture(bajada):
    pass

@pytest.mark.red
def test_cambio_la_fuente():
    assert 283233 > 300000

@pytest.mark.red
def test_otro_error_de_os():
    raise OSError("disco")

def test_sin_marca():
    raise ErrorDeRed("https://x.uy/c: el servidor respondio 403 Forbidden", codigo=403)
"""


def _correr(pytester, suite):
    pytester.makeconftest(CONFTEST.read_text(encoding="utf-8"))
    pytester.makeini("[pytest]\nmarkers = red: network")
    pytester.makepyfile(suite)
    return pytester.runpytest("-rx")


def _informe(pytester):
    return json.loads((pytester.path / "informes" / "no-contesta.json").read_text(encoding="utf-8"))


def test_solo_el_error_de_red_de_un_test_red_no_falla(pytester):
    resultado = _correr(pytester, SUITE)

    resultado.assert_outcomes(xfailed=2, failed=3)
    assert resultado.ret == 1
    resultado.stdout.fnmatch_lines(["XFAIL*test_no_contesta*no contestó*"])


def test_el_informe_nombra_test_url_y_codigo(pytester):
    _correr(pytester, SUITE)

    casos = {c["test"].split("::")[-1]: (c["url"], c["codigo"]) for c in _informe(pytester)}
    assert casos == {
        "test_no_contesta": ("https://x.uy/a?b=1", 405),
        "test_no_contesta_en_el_fixture": ("https://x.uy/b", None),
    }


def test_si_solo_hay_fuentes_que_no_contestan_la_corrida_queda_en_verde(pytester):
    resultado = _correr(pytester, SUITE.split("@pytest.fixture")[0])

    assert resultado.ret == 0
    resultado.assert_outcomes(xfailed=1)


def test_una_corrida_sin_tests_red_no_escribe_informe(pytester):
    _correr(pytester, "def test_local(): pass")

    assert not (pytester.path / "informes").exists()
