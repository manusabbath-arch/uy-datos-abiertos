"""El cálculo de `docs/javascripts/parametrica.js`, contra `fractions.Fraction`.

El navegador no corre Python: acá Node ejecuta el mismo archivo que publica el sitio. Sin Node se omite.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from decimal import ROUND_HALF_UP, Decimal, localcontext
from fractions import Fraction
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
JS = RAIZ / "docs" / "javascripts" / "parametrica.js"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="hace falta Node para ejecutar el JS del sitio")

_GUION = """
const p = require(process.argv[1]);
const {funcion, args} = JSON.parse(require('fs').readFileSync(0, 'utf8'));
try { console.log(JSON.stringify({ok: p[funcion](...args)})); }
catch (e) { if (!(e instanceof p.Rechazo)) throw e; console.log(JSON.stringify({rechazo: e.message})); }
"""


def js(funcion: str, *args) -> dict:
    r = subprocess.run(
        [NODE, "-e", _GUION, str(JS)],
        input=json.dumps({"funcion": funcion, "args": args}),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def comp(peso, base=None, ajuste=None, nombre="X") -> dict:
    return {"nombre": nombre, "peso": peso, "fija": base is None, "base": base, "ajuste": ajuste}


def esperado(precio: str, componentes: list[dict]) -> str:
    coef = sum(
        Fraction(c["peso"]) / 100 * (1 if c["fija"] else Fraction(c["ajuste"]) / Fraction(c["base"]))
        for c in componentes
    )
    exacto = Fraction(precio) * coef
    with localcontext() as ctx:
        ctx.prec = 80
        return str((Decimal(exacto.numerator) / exacto.denominator).quantize(Decimal("0.01"), ROUND_HALF_UP))


@pytest.mark.parametrize(
    "precio, componentes",
    [
        ("100000", [comp("95", "505.31", "533.15"), comp("5", "115.60218", "120.18978447")]),
        ("1234567.89", [comp("70", "505.31", "533.15"), comp("20", "115.6", "120.19"), comp("10")]),
        ("361.45", [comp("33.33", "3", "7"), comp("66.67", "0.00016", "0.00075")]),
        ("999999999999.99", [comp("100", "7", "3")]),
    ],
    ids=["95-5", "parte-fija", "periodicos", "grande"],
)
def test_coincide_con_la_cuenta_exacta(precio, componentes):
    assert js("calcular", precio, componentes)["ok"]["ajustado"] == esperado(precio, componentes)


def test_el_medio_centavo_redondea_hacia_arriba():
    # 1,005 exacto: en flotantes es 1,00499… y daría 1,00.
    assert js("calcular", "1", [comp("100", "1000", "1005")])["ok"]["ajustado"] == "1.01"


def test_un_indice_que_baja_baja_el_precio():
    r = js("calcular", "100", [comp("100", "100", "90")])["ok"]
    assert (r["ajustado"], r["coeficiente"], r["variacion"]) == ("90.00", "0.900000", "-10.00")


@pytest.mark.parametrize(
    "precio, componentes, motivo",
    [
        ("100", [comp("95", "1", "2")], "95"),
        ("100", [comp("95", "1", "2"), comp("5.01", "1", "2")], "100,01"),
        ("100", [], "componente"),
        ("0", [comp("100", "1", "2")], "precio"),
        ("100", [comp("100", "0", "2")], "mayor que cero"),
        ("100", [comp("100", "1", "0")], "mayor que cero"),
        ("100", [comp("0", "1", "2"), comp("100", "1", "2")], "mayor que cero"),
        ("100", [comp("100", "1", "")], "ajuste"),
    ],
)
def test_lo_que_no_cierra_se_rechaza_con_motivo(precio, componentes, motivo):
    assert motivo in js("calcular", precio, componentes)["rechazo"]


@pytest.mark.parametrize(
    "escrito, leido",
    [("100.000,50", "100000.50"), ("100000", "100000"), ("1.234", "1234"), ("120,19", "120.19"), (" 95 ", "95")],
)
def test_lee_numeros_como_se_escriben_en_uruguay(escrito, leido):
    assert js("leerNumero", escrito, "precio")["ok"] == leido


@pytest.mark.parametrize("escrito", ["100.5", "0.987", "1,2,3", "10.00,5", "abc", "-5", "1e3", ""])
def test_un_numero_ambiguo_se_rechaza(escrito):
    assert "precio" in js("leerNumero", escrito, "precio")["rechazo"]


def test_un_mes_que_la_serie_no_tiene_se_rechaza_con_el_rango():
    serie = {"nombre": "IPC", "valores": {"2025-01": "100", "2025-02": "101"}}
    assert js("valorDe", serie, "2025-02")["ok"] == "101"
    motivo = js("valorDe", serie, "2025-03")["rechazo"]
    assert "2025-03" in motivo and "2025-01" in motivo and "2025-02" in motivo


def test_escribe_numeros_como_se_leen_en_uruguay():
    assert js("mostrar", "1234567.80")["ok"] == "1.234.567,80"
    assert js("mostrar", "0.900000")["ok"] == "0,900000"
    assert js("mostrar", "-1000.5")["ok"] == "-1.000,5"
