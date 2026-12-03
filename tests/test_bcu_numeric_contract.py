"""Regression tests for malformed BCU quotes; synthetic XML, no network."""
from datetime import date

import pytest

from uydatos.bcu import BcuInvalido, leer_crudo


def _fixture(tmp_path, tcc, tcv):
    path = tmp_path / "2225_2026-01.xml"
    path.write_text(
        '<Salida xmlns="Cotiza"><respuestastatus><status>1</status>'
        '<codigoerror>0</codigoerror></respuestastatus>'
        '<datoscotizaciones.dato><Fecha>2026-01-02</Fecha><Moneda>2225</Moneda>'
        f'<TCC>{tcc}</TCC><TCV>{tcv}</TCV></datoscotizaciones.dato></Salida>',
        encoding="utf-8",
    )
    return path


@pytest.mark.parametrize("value", ["inf", "-inf", "nan", "0", "-1", "", "invalid"])
def test_reject_invalid_quote(tmp_path, value):
    with pytest.raises(BcuInvalido):
        leer_crudo(_fixture(tmp_path, value, value), 2225)


def test_accept_positive_finite_quote(tmp_path):
    assert leer_crudo(_fixture(tmp_path, "40.5", "40.5"), 2225) == {
        date(2026, 1, 2): 40.5
    }
