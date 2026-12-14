"""Los demos del repo: se pueden importar sin salir a la red y sin datos bajados.

Un demo que no se importa se pudre: el día que cambia una función del lector, el ejemplo queda
diciendo otra cosa. Estos tests no bajan nada: arman copias mínimas en `tmp_path` —una planilla
del IPC, un ZIP de compras, un CSV de la INA con su ventana— y comprueban el recorrido completo,
además de la ayuda y los rechazos.
"""

from __future__ import annotations

import json
import zipfile
from datetime import datetime

import pytest

from demos import agua, civica, economica, territorial

DEMOS = [economica, civica, territorial, agua]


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


# ------------------------------------------------------------------ economía


def _ipc(ruta):
    """Una planilla mínima con la forma que `ine_ipc` exige: base, 24 meses seguidos, variación vacía."""
    openpyxl = pytest.importorskip("openpyxl")
    libro = openpyxl.Workbook()
    hoja = libro.active
    assert hoja is not None
    hoja.append(["Base Octubre 2022 = 100"])
    for i in range(24):
        hoja.append([datetime(2025 + i // 12, i % 12 + 1, 1), 100.0 + i])
    libro.save(ruta)
    return ruta


def test_economica_reajusta_y_muestra_el_sello(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(economica, "ARCHIVO", _ipc(tmp_path / "ipc.xlsx"))
    assert economica.reajustar("1000", "2025-01", "2026-12") == 0
    texto = capsys.readouterr().out
    assert "1 230.00" in texto, "índice 100 → 123: el monto se multiplica por 1,23"
    assert "sha256:" in texto


def test_economica_rechaza_un_monto_que_no_es_numero(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(economica, "ARCHIVO", _ipc(tmp_path / "ipc.xlsx"))
    assert economica.reajustar("abc", "2025-01", "2026-12") == 1
    assert "rechazado" in capsys.readouterr().err


def test_economica_rechaza_un_monto_no_finito(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(economica, "ARCHIVO", _ipc(tmp_path / "ipc.xlsx"))
    assert economica.reajustar("NaN", "2025-01", "2026-12") == 1
    assert "finito" in capsys.readouterr().err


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


# -------------------------------------------------------------------- cívica


def _release(fecha="2025-03-05T10:00:00Z", precio=1.5):
    return {
        "tag": ["award"],
        "ocid": "ocds-yfs5dr-1",
        "id": "a-1",
        "date": fecha,
        "buyer": {"id": "53-1", "name": "Banco de Seguros del Estado"},
        "parties": [{"id": "53-1", "roles": ["buyer"], "name": "Banco de Seguros del Estado"}],
        "awards": [
            {
                "id": "x",
                "status": "active",
                "items": [
                    {
                        "id": 1,
                        "quantity": 2,
                        "classification": {"id": "37021", "description": "GUANTES DE LATEX", "scheme": "x"},
                        "unit": {"id": "22", "name": "UNIDAD", "value": {"amount": precio, "currency": "UYU"}},
                    }
                ],
            }
        ],
    }


def _compras(ruta, anio=2025, releases=None):
    with zipfile.ZipFile(ruta, "w") as z:
        cuerpo = [_release()] if releases is None else releases
        z.writestr(f"{anio}/a-03-{anio}.json", json.dumps({"version": "1.1", "releases": cuerpo}))
    return ruta


def test_civica_muestra_grupos_y_el_sello(monkeypatch, tmp_path, capsys):
    archivo = _compras(tmp_path / "compras-2025.zip")
    monkeypatch.setattr(civica, "_archivo", lambda _anio: archivo)
    assert civica.ver("guantes", 2025) == 0
    texto = capsys.readouterr().out
    assert "GUANTES DE LATEX" in texto
    assert "mediana 1.50" in texto
    assert "sha256:" in texto
    assert "sin modalidad" in texto


def test_civica_rechaza_un_zip_de_otro_anio(monkeypatch, tmp_path, capsys):
    """El nombre del archivo no prueba el año: el ZIP de 2024 no se puede rotular como 2025."""
    archivo = _compras(tmp_path / "compras-2025.zip", anio=2024, releases=[_release("2024-03-05T10:00:00Z")])
    monkeypatch.setattr(civica, "_archivo", lambda _anio: archivo)
    assert civica.ver("guantes", 2025) == 1
    assert "no trae adjudicaciones de 2025" in capsys.readouterr().err


def test_civica_rechaza_un_zip_sin_adjudicaciones(monkeypatch, tmp_path, capsys):
    archivo = _compras(tmp_path / "compras-2025.zip", releases=[])
    monkeypatch.setattr(civica, "_archivo", lambda _anio: archivo)
    assert civica.ver("guantes", 2025) == 1
    assert "no trae adjudicaciones" in capsys.readouterr().err


def test_civica_sin_grupos_sale_con_tres(monkeypatch, tmp_path, capsys):
    archivo = _compras(tmp_path / "compras-2025.zip")
    monkeypatch.setattr(civica, "_archivo", lambda _anio: archivo)
    assert civica.ver("zzzz", 2025) == 3
    assert "sin grupos" in capsys.readouterr().out


def test_civica_rechaza_una_busqueda_vacia_antes_de_leer(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    assert civica.ver("", 2025) == 1
    assert "hace falta un producto" in capsys.readouterr().err


def test_civica_sin_la_copia_lo_dice(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    assert civica.ver("guantes", 2025) == 1
    assert "rechazado" in capsys.readouterr().err


# ----------------------------------------------------------------------- agua

COLUMNAS_OSE = [
    "ANIO",
    "TRIMESTRE",
    "DEPARTAMENTO",
    "LOCALIDAD",
    "LABORATORIO",
    "AREA_ANALISIS",
    "PARAMETRO",
    "METODO",
    "ID_MUESTRA_M",
    "VALOR",
]

# Tres filas de Montevideo con punto decimal, una del interior con coma y el pH imposible de Melo.
FILAS_OSE = [
    ["2017", "trimestre 1", "Montevideo", "Montevideo", "Lab. Central", "Red", "PH", "SM", "m1", "7.2"],
    ["2017", "trimestre 1", "Montevideo", "Montevideo", "Lab. Central", "Red", "PH", "SM", "m2", "7.4"],
    ["2018", "trimestre 2", "Montevideo", "Montevideo", "Lab. Central", "Red", "PH", "SM", "m3", "6.9"],
    ["2017", "trimestre 1", "Salto", "Salto", "Lab. Central", "Red", "PH", "SM", "m4", "7,1"],
    ["2017", "trimestre 2", "Cerro Largo", "Melo", "Lab.Reg. Treinta y Tres", "Red", "PH", "SM", "m5", "251,0"],
]


def _ose(tmp_path, filas=None):
    carpeta = tmp_path / "datos" / "demos" / "ose"
    carpeta.mkdir(parents=True)
    ruta = carpeta / "fisicoquimico.csv"
    cuerpo = [";".join(COLUMNAS_OSE)]
    cuerpo += [";".join(f) for f in (FILAS_OSE if filas is None else filas)]
    ruta.write_text("\n".join(cuerpo) + "\n", encoding="utf-8")
    return ruta


def _sin_red(monkeypatch):
    """`ose.sello` consulta CKAN para la URL: el demo tiene que seguir sin red, y el test lo prueba."""

    def falla():
        raise OSError("sin red")

    monkeypatch.setattr(agua.ose, "recursos_vigentes", falla)


def test_agua_muestra_la_perdida_y_el_valor_imposible(monkeypatch, tmp_path, capsys):
    """El punto decimal de Montevideo se pierde sin error; el 251,0 se declara, no se corrige."""
    monkeypatch.chdir(tmp_path)
    _ose(tmp_path)
    _sin_red(monkeypatch)
    assert agua.trampa() == 0
    texto = capsys.readouterr().out
    assert "con punto decimal: 3" in texto
    assert "descartadas: 4" in texto, "los 3 de Montevideo con punto y el 251,0 de Melo"
    assert "Montevideo" in texto
    assert "pierde 3 de 3 (100,0 %)" in texto
    assert "251,0" in texto and "Melo" in texto
    assert "sha256:" in texto


def test_agua_sin_la_copia_lo_dice(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    assert agua.trampa() == 1
    assert "falta" in capsys.readouterr().err


def test_agua_rechaza_una_localidad_sin_lecturas(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    _ose(tmp_path)
    assert agua.trampa("Rivera") == 1
    assert "sin lecturas de pH" in capsys.readouterr().err


def test_agua_por_localidad_solo_cuenta_esa(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    _ose(tmp_path)
    _sin_red(monkeypatch)
    assert agua.trampa("Salto") == 0
    texto = capsys.readouterr().out
    assert "en Salto" in texto
    assert "descartadas: 0" in texto, "Salto viene con coma: el ingenuo no pierde nada ahí"


# ---------------------------------------------------------------- territorial


FILAS_INA = [
    "29528185196,puntual,77,2026-10-23T03:00:00.000Z,2026-10-23T03:00:00.000Z,upsertObservacionesPuntual,,,"
    "2026-10-23T14:32:35.256Z,35.06",
    "29539260580,puntual,77,2026-10-24T03:00:00.000Z,2026-10-24T03:00:00.000Z,upsertObservacionesPuntual,,,"
    "2026-10-24T16:33:30.641Z,34.92",
]


def _ina(tmp_path, desde="2026-10-20", hasta="2026-10-26", filas=None, series=(77,)):
    (tmp_path / "serie_77.csv").write_text(
        "\n".join(
            [
                "id,tipo,series_id,timestart,timeend,nombre,descripcion,unit_id,timeupdate,valor",
                *(FILAS_INA if filas is None else filas),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    (tmp_path / "ventana.json").write_text(
        json.dumps({"desde": desde, "hasta": hasta, "bajado": "2026-10-26T18:00:00+00:00", "series": list(series)}),
        encoding="utf-8",
    )
    return tmp_path


def test_territorial_resume_la_ventana_y_muestra_el_sello(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(territorial, "DIR", _ina(tmp_path))
    assert territorial.ver(77) == 0
    texto = capsys.readouterr().out
    assert "34.92" in texto, "la última lectura es la del 24/10"
    assert "2 lecturas" in texto
    assert "sha256:" in texto


def test_territorial_usa_la_ventana_de_la_copia_y_no_el_reloj(monkeypatch, tmp_path, capsys):
    """Una copia de octubre se puede leer en diciembre: el rango sale de la copia, no de hoy."""
    monkeypatch.setattr(territorial, "DIR", _ina(tmp_path))
    assert territorial.ver(77) == 0
    assert "de 2026-10-20 a 2026-10-26" in capsys.readouterr().out


def test_territorial_rechaza_si_falta_la_ventana(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(territorial, "DIR", tmp_path)
    assert territorial.ver(77) == 1
    assert "falta" in capsys.readouterr().err


def test_territorial_rechaza_una_serie_que_la_copia_no_tiene(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(territorial, "DIR", _ina(tmp_path, series=(928,)))
    assert territorial.ver(77) == 1
    assert "no trae la serie 77" in capsys.readouterr().err


def test_territorial_rechaza_una_serie_que_no_esta_declarada(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(territorial, "DIR", tmp_path)
    assert territorial.ver(1) == 1
    assert "no es una serie declarada" in capsys.readouterr().err


def test_territorial_rechaza_un_rango_invertido_antes_de_bajar(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(territorial, "DIR", tmp_path)
    assert territorial.bajar(-1) == 1
    assert "rango pedido" in capsys.readouterr().err
