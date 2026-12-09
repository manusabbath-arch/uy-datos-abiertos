"""Los demos del repo: se pueden importar sin salir a la red y sin datos bajados.

Un demo que no se importa se pudre: el día que cambia una función del lector, el ejemplo queda
diciendo otra cosa. Estos tests no bajan nada: comprueban el contrato del demo (ayuda, falta de
la copia, rechazo del argumento) y dejan la ejecución real para la línea de comandos.
"""

from __future__ import annotations

import pytest

from demos import civica, economica, territorial

DEMOS = [economica, civica, territorial]


@pytest.mark.parametrize("demo", DEMOS, ids=[d.__name__.rsplit(".", 1)[-1] for d in DEMOS])
def test_el_demo_tiene_ayuda(demo, capsys):
    with pytest.raises(SystemExit) as salida:
        demo.main(["--help"])
    assert salida.value.code == 0
    # argparse traduce («uso:»/«usage:») según el locale: se comprueba lo que no cambia.
    salida_texto = capsys.readouterr().out
    assert "usage:" in salida_texto.lower() or "uso:" in salida_texto.lower()
    assert demo.__name__.rsplit(".", 1)[-1] in salida_texto


@pytest.mark.parametrize("demo", DEMOS, ids=[d.__name__.rsplit(".", 1)[-1] for d in DEMOS])
def test_sin_orden_el_demo_sale_con_dos(demo):
    with pytest.raises(SystemExit) as salida:
        demo.main([])
    assert salida.value.code == 2


def test_economica_sin_la_copia_lo_dice_y_no_deja_traceback(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    assert economica.reajustar("1000", "2020-01", "2026-11") == 1
    assert "rechazado" in capsys.readouterr().err


def test_economica_rechaza_un_archivo_que_no_es_la_planilla(monkeypatch, tmp_path, capsys):
    """El rechazo tiene que llegar del lector, no de un `KeyError` del demo."""
    monkeypatch.setattr(economica, "ARCHIVO", tmp_path / "ipc.xlsx")
    (tmp_path / "ipc.xlsx").write_bytes(b"no es un xlsx")
    assert economica.reajustar("1000", "2020-01", "2026-11") == 1
    assert "rechazado" in capsys.readouterr().err


def test_civica_rechaza_una_busqueda_vacia_antes_de_leer(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    assert civica.ver("", 2025) == 1
    assert "hace falta un producto" in capsys.readouterr().err


def test_civica_sin_la_copia_lo_dice(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    assert civica.ver("guantes", 2025) == 1
    assert "rechazado" in capsys.readouterr().err


def test_territorial_rechaza_un_rango_invertido_antes_de_leer(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(territorial, "DIR", tmp_path)
    assert territorial.ver(77, -1) == 1
    assert "rango pedido" in capsys.readouterr().err


def test_territorial_rechaza_una_serie_que_no_esta_declarada(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(territorial, "DIR", tmp_path)
    assert territorial.ver(1, 30) == 1
    assert "no es una serie declarada" in capsys.readouterr().err


def test_territorial_sin_la_copia_lo_dice(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(territorial, "DIR", tmp_path)
    assert territorial.ver(77, 1) == 1
    assert "no está en el disco" in capsys.readouterr().err
