"""El contrato de forma de las fuentes: filas, columnas, bytes y sha256. Sin red salvo el marcado."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from uydatos import errores, fuentes, verificar

CONTENIDO = "a;b\n1;2\n"


def _escritor(columnas, filas, falla=None, directorio=False):
    # `newline="\n"`: en Windows `write_text` traduce el salto a CRLF y el archivo mide 10 bytes
    # donde el test pide 8. El sello se mide sobre los bytes que hay en disco, así que la fixture
    # tiene que dejar los mismos bytes en cualquier sistema.
    def escribir(d: Path) -> dict:
        if falla:
            raise falla
        if directorio:
            (d / "sub").mkdir()
            (d / "sub" / "uno.csv").write_text(CONTENIDO, encoding="utf-8", newline="\n")
            (d / "dos.csv").write_text(CONTENIDO, encoding="utf-8", newline="\n")
            return {"ruta": d, "filas": filas, "columnas": columnas}
        ruta = d / "x.csv"
        ruta.write_text(CONTENIDO, encoding="utf-8", newline="\n")
        return {"ruta": ruta, "filas": filas, "columnas": columnas}

    return escribir


def test_verificar_devuelve_la_forma_y_el_sello(monkeypatch, tmp_path):
    monkeypatch.setitem(verificar.VERIFICAR, "ancap", _escritor(["a", "b"], 12))
    r = verificar.verificar("ancap", tmp_path)
    assert r["ok"] is True
    assert r["filas"] == 12 and r["columnas"] == ["a", "b"]
    assert r["bytes"] == len(CONTENIDO.encode("utf-8"))
    assert r["sha256"] == hashlib.sha256(CONTENIDO.encode("utf-8")).hexdigest()


def test_verificar_sella_un_conjunto_de_archivos(monkeypatch, tmp_path):
    """INIA son 57 CSV en un directorio: el sello tiene que ser del conjunto, no del último archivo."""
    monkeypatch.setitem(verificar.VERIFICAR, "inia", _escritor(["a"], 5, directorio=True))
    r1 = verificar.verificar("inia", tmp_path / "a")
    r2 = verificar.verificar("inia", tmp_path / "b")
    assert r1["ok"] is True and r1["bytes"] == 2 * len(CONTENIDO)
    assert r1["sha256"] == r2["sha256"], "el mismo conjunto tiene que dar el mismo sha256"


def test_verificar_dice_que_falta_un_parametro():
    r = verificar.verificar("ideuy")
    assert r["ok"] is False
    assert "dirección" in r["motivo"]


def test_verificar_atrapa_el_rechazo_del_lector(monkeypatch, tmp_path):
    monkeypatch.setitem(verificar.VERIFICAR, "ancap", _escritor([], 0, errores.DatosInvalidos("faltan columnas")))
    r = verificar.verificar("ancap", tmp_path)
    assert r["ok"] is False
    assert "faltan columnas" in r["motivo"]


def test_verificar_no_deja_pasar_una_fuente_vacia(monkeypatch, tmp_path):
    monkeypatch.setitem(verificar.VERIFICAR, "ancap", _escritor(["a"], 0))
    assert verificar.verificar("ancap", tmp_path)["ok"] is False


def test_los_adaptadores_y_las_pendientes_parten_el_manifiesto():
    """Igual que el manifiesto con `LECTORES`: una fuente nueva sin adaptador ni motivo se cae acá."""
    assert set(verificar.VERIFICAR) | set(verificar.PENDIENTES) == set(fuentes.FUENTES)
    assert not set(verificar.VERIFICAR) & set(verificar.PENDIENTES)


def test_el_informe_json_es_comparable(monkeypatch, tmp_path):
    monkeypatch.setitem(verificar.VERIFICAR, "ancap", _escritor(["a"], 3))
    monkeypatch.setitem(verificar.VERIFICAR, "sanciones", _escritor(["a"], 4))
    destino = tmp_path / "fuentes-2026-10-18.json"
    assert verificar.main(["--json", str(destino), "sanciones", "ancap"]) == 0
    datos = json.loads(destino.read_text(encoding="utf-8"))
    assert datos["fecha"]
    assert [f["lector"] for f in datos["fuentes"]] == ["ancap", "sanciones"], "el informe va ordenado"
    assert {f["ok"] for f in datos["fuentes"]} == {True}


@pytest.mark.red
def test_dos_fuentes_reales_se_verifican():
    """Contra el catálogo de verdad. Medido el 2026-10-19: ANCAP 893.940 bytes, sanciones 168.759."""
    for lector in ("ancap", "sanciones"):
        r = verificar.verificar(lector)
        assert r["ok"] is True, (lector, r["motivo"])
        assert r["filas"] > 100
        assert r["sha256"]


def _linea_de_base(ruta: Path, filas: int, columnas: list[str]) -> Path:
    ruta.write_text(
        json.dumps(
            {
                "fecha": "2026-10-12",
                "fuentes": [
                    {
                        "lector": "ancap",
                        "ok": True,
                        "filas": filas,
                        "columnas": columnas,
                        "bytes": 1,
                        "sha256": "x",
                        "motivo": "",
                    }
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return ruta


def test_el_informe_se_compara_contra_la_linea_de_base(monkeypatch, tmp_path, capsys):
    monkeypatch.setitem(verificar.VERIFICAR, "ancap", _escritor(["a"], 3))
    base = _linea_de_base(tmp_path / "base.json", 100, ["a", "b"])
    salida = tmp_path / "hoy.json"
    assert verificar.main(["--salida", str(salida), "--baseline", str(base), "ancap"]) == 0
    texto = capsys.readouterr().out
    assert "| `ancap` | columnas | -b |" in texto
    assert "| `ancap` | filas | 100 → 3 |" not in texto, "un cambio de columnas ya explica las filas"


def test_falla_si_cambio_solo_cuenta_rompieron_y_columnas(monkeypatch, tmp_path):
    monkeypatch.setitem(verificar.VERIFICAR, "ancap", _escritor(["a"], 3))
    base = _linea_de_base(tmp_path / "base.json", 100, ["a", "b"])
    salida = tmp_path / "hoy.json"
    assert verificar.main(["--salida", str(salida), "--baseline", str(base), "--falla-si-cambio", "ancap"]) == 1


def test_el_esquema_se_lee_de_un_informe_y_no_baja_nada(tmp_path, capsys):
    informe = tmp_path / "fuentes.json"
    informe.write_text(
        json.dumps(
            {
                "fecha": "2026-10-19",
                "fuentes": [
                    {
                        "lector": "ancap",
                        "ok": True,
                        "filas": 26618,
                        "columnas": ["fecha", "producto"],
                        "bytes": 1,
                        "sha256": "x",
                        "motivo": "",
                    },
                    {
                        "lector": "ideuy",
                        "ok": False,
                        "filas": 0,
                        "columnas": [],
                        "bytes": 0,
                        "sha256": "",
                        "motivo": "requiere una dirección",
                    },
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    assert verificar.main(["--esquema", str(informe)]) == 0
    salida = capsys.readouterr().out
    assert "informe del 2026-10-19" in salida
    assert "ancap" in salida and "fecha, producto" in salida
    assert "ideuy" in salida and "requiere una dirección" in salida


def test_ina_sella_el_cuerpo_que_parsea(monkeypatch, tmp_path):
    from datetime import date, timedelta

    from uydatos import ina, red

    dia = (date.today() - timedelta(days=10)).isoformat()
    instante = f"{dia}T03:00:00.000Z"
    cuerpo = (
        ",".join(ina.COLUMNAS) + "\n"
        f"42,puntual,79,{instante},{instante},,,,{instante},6.04\n"
    ).encode("utf-8")
    monkeypatch.setattr(red, "pedir", lambda url: cuerpo)
    (tmp_path / "ajeno.txt").write_bytes(b"no es el cuerpo de INA")
    r = verificar.verificar("ina", tmp_path)
    assert r["ok"], r
    assert r["filas"] == 1
    assert (r["bytes"], r["sha256"]) == (len(cuerpo), hashlib.sha256(cuerpo).hexdigest())


def test_ursea_sella_solo_el_ppi_leido(monkeypatch, tmp_path):
    from uydatos import ursea

    def descargar(directorio):
        ppi = directorio / "ppi.csv"
        ppi.write_bytes(b"ppi sintetico")
        ex_planta = directorio / "ex-planta.csv"
        ex_planta.write_bytes(b"otra serie")
        return {"ppi": ppi, "ex_planta": ex_planta}

    monkeypatch.setattr(ursea, "descargar", descargar)
    monkeypatch.setattr(ursea, "leer_ppi", lambda ruta: {"filas": [{"valor": 1}]})
    r = verificar.verificar("ursea", tmp_path)
    assert r["ok"], r
    assert (r["bytes"], r["sha256"]) == (13, hashlib.sha256(b"ppi sintetico").hexdigest())
