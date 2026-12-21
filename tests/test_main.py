"""El punto de entrada unico: `python -m uydatos`."""

from __future__ import annotations

import subprocess
import sys

import pytest

from uydatos.__main__ import LECTORES, main


def test_sin_argumentos_lista_los_lectores(capsys):
    assert main([]) == 0
    salida = capsys.readouterr().out
    assert "inumet" in salida and "catalogo" in salida and "Lectores" in salida


def test_un_lector_que_no_existe_lo_dice_y_devuelve_dos(capsys):
    assert main(["no-existe"]) == 2
    err = capsys.readouterr().err
    assert "no existe" in err and "inumet" in err


@pytest.mark.parametrize("lector", sorted(LECTORES))
def test_cada_lector_acepta_ayuda_sin_salir_a_la_red(lector, capsys):
    """`--help` es el humo mas barato que hay: prueba el despacho entero sin tocar internet."""
    with pytest.raises(SystemExit) as salida:
        main([lector, "--help"])
    assert salida.value.code == 0
    assert capsys.readouterr().out


def test_python_m_uydatos_funciona_de_verdad():
    """El subproceso es lo unico que prueba que el `__main__.py` esta en su lugar."""
    r = subprocess.run([sys.executable, "-m", "uydatos"], capture_output=True, text=True)
    assert r.returncode == 0
    assert "inumet" in r.stdout


# --- `python -m uydatos origen`: la nota de origen de un lector, para citarla -----------------------

ODC = {"proveedor": "Parlamento del Uruguay", "licencia": "odc-uy", "licencia_url": "https://ejemplo.invalid/l.pdf"}


def test_origen_imprime_proveedor_licencia_y_url(monkeypatch, capsys):
    from uydatos import parlamento

    pedidos = []
    monkeypatch.setattr(parlamento, "origen", lambda *a: pedidos.append(a) or dict(ODC))
    assert main(["origen", "parlamento", "leyes"]) == 0
    assert pedidos == [("leyes",)]
    assert capsys.readouterr().out.strip() == "Parlamento del Uruguay · licencia odc-uy · https://ejemplo.invalid/l.pdf"


def test_origen_dice_cuando_la_fuente_no_declara_licencia(monkeypatch, capsys):
    """`None` es «la fuente no lo declara»: se dice, no se inventa una licencia."""
    from uydatos import limites

    monkeypatch.setattr(limites, "origen", lambda capa: {"proveedor": "MIDES", "licencia": None, "licencia_url": None})
    assert main(["origen", "limites", "localidades"]) == 0
    assert capsys.readouterr().out.strip() == "MIDES · la fuente no declara licencia"


def test_origen_sin_proveedor_lo_dice(monkeypatch, capsys):
    from uydatos import ancap

    monkeypatch.setattr(ancap, "origen", lambda: {"proveedor": None, "licencia": "odc-uy", "licencia_url": None})
    assert main(["origen", "ancap"]) == 0
    assert capsys.readouterr().out.strip() == "proveedor no declarado · licencia odc-uy"


def test_origen_de_un_lector_que_no_lee_su_licencia_lo_dice_y_devuelve_dos(capsys):
    assert main(["origen", "bcu"]) == 2
    err = capsys.readouterr().err
    assert "bcu" in err and "licencias-medicion" in err


def test_origen_de_un_lector_que_no_existe_devuelve_dos(capsys):
    assert main(["origen", "no-existe"]) == 2
    assert "no existe" in capsys.readouterr().err


def test_origen_con_argumentos_de_menos_muestra_la_forma_y_devuelve_dos(monkeypatch, capsys):
    from uydatos import catalogo

    monkeypatch.setattr(catalogo, "origen", lambda *a, **k: pytest.fail("no debía salir a la red"))
    assert main(["origen", "ursea"]) == 2
    assert capsys.readouterr().err.strip() == "uso: python -m uydatos origen ursea <clave>"


def test_origen_con_una_clave_invalida_devuelve_dos_con_el_motivo(monkeypatch, capsys):
    from uydatos import catalogo

    monkeypatch.setattr(catalogo, "origen", lambda *a, **k: pytest.fail("no debía salir a la red"))
    assert main(["origen", "ursea", "gas"]) == 2
    assert "gas" in capsys.readouterr().err


def test_origen_sin_red_devuelve_uno_con_el_motivo(monkeypatch, capsys):
    from uydatos import ancap

    def sin_red():
        raise OSError("sin conexión")

    monkeypatch.setattr(ancap, "origen", sin_red)
    assert main(["origen", "ancap"]) == 1
    assert "sin conexión" in capsys.readouterr().err


def test_origen_sin_lector_lista_los_que_leen_su_licencia(capsys):
    assert main(["origen"]) == 0
    salida = capsys.readouterr().out
    assert "  ursea <clave>" in salida and "  indec [id_serie]" in salida and "  ancap\n" in salida
    assert "  catalogo <dataset>" in salida and "bcu" not in salida.split()


def test_la_ayuda_general_menciona_origen(capsys):
    assert main([]) == 0
    assert "origen" in capsys.readouterr().out
