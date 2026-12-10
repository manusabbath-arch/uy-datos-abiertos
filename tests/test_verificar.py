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
    cuerpo = (",".join(ina.COLUMNAS) + f"\n42,puntual,79,{instante},{instante},,,,{instante},6.04\n").encode("utf-8")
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


def _sello_conjunto(archivos):
    huella = hashlib.sha256()
    total = 0
    for nombre, cuerpo in sorted(archivos.items()):
        huella.update(nombre.encode("utf-8"))
        huella.update(hashlib.sha256(cuerpo).digest())
        total += len(cuerpo)
    return total, huella.hexdigest()


def test_bcu_sella_solo_el_mes_cerrado_aunque_ya_este_en_cache(monkeypatch, tmp_path):
    from datetime import date

    from uydatos import red

    class Reloj(date):
        @classmethod
        def today(cls):
            return cls(2026, 1, 5)

    def xml(fecha):
        return (
            '<Salida xmlns="Cotiza"><respuestastatus><status>1</status><codigoerror>0</codigoerror>'
            "</respuestastatus><datoscotizaciones.dato>"
            f"<Fecha>{fecha}</Fecha><Moneda>9800</Moneda><TCC>6</TCC><TCV>6</TCV>"
            "</datoscotizaciones.dato></Salida>"
        ).encode("utf-8")

    monkeypatch.setattr(verificar, "date", Reloj)
    monkeypatch.setattr(red, "pedir", lambda *a, **k: pytest.fail("El mes ya estaba en caché"))
    nombre = "9800_2025-12.xml"
    cuerpo = xml("2025-12-02")
    (tmp_path / nombre).write_bytes(cuerpo)
    limpio = verificar.verificar("bcu", tmp_path)
    (tmp_path / "9800_2025-11.xml").write_bytes(xml("2025-11-03"))
    (tmp_path / "ajeno.txt").write_bytes(b"ajeno")
    informe = verificar.verificar("bcu", tmp_path)
    assert informe == limpio
    assert informe["ok"] and informe["filas"] == 1
    assert (informe["bytes"], informe["sha256"]) == _sello_conjunto({nombre: cuerpo})
    (tmp_path / nombre).write_bytes(xml("2025-12-03"))
    assert verificar.verificar("bcu", tmp_path)["sha256"] != informe["sha256"]


def test_inia_sella_solo_el_conjunto_descargado(monkeypatch, tmp_path):
    from uydatos import inia

    cabecera = ",".join(inia.COLUMNAS)
    cuerpos = {
        "ppt_tmax_tmin_sg_2024.csv": f"{cabecera}\n2024-12-31,30,20,1\n".encode(),
        "ppt_tmax_tmin_sg_2025.csv": f"{cabecera}\n2025-01-01,29,19,2\n".encode(),
    }

    def descargar(destino):
        rutas = []
        for nombre, cuerpo in reversed(tuple(cuerpos.items())):
            ruta = destino / nombre
            ruta.write_bytes(cuerpo)
            rutas.append(ruta)
        return rutas

    monkeypatch.setattr(inia, "descargar", descargar)
    limpio = verificar.verificar("inia", tmp_path)
    (tmp_path / "ppt_tmax_tmin_sg_2023.csv").write_text(f"{cabecera}\n2023-12-31,30,20,0\n", encoding="utf-8")
    (tmp_path / "ajeno.txt").write_bytes(b"ajeno")
    informe = verificar.verificar("inia", tmp_path)
    assert informe == limpio
    assert informe["ok"] and informe["filas"] == 2
    assert (informe["bytes"], informe["sha256"]) == _sello_conjunto(cuerpos)
    cuerpos["ppt_tmax_tmin_sg_2025.csv"] = f"{cabecera}\n2025-01-01,29,19,3\n".encode()
    assert verificar.verificar("inia", tmp_path)["sha256"] != informe["sha256"]


def test_inia_sello_y_lectura_no_cambian_si_se_reemplaza_el_original(monkeypatch, tmp_path):
    from uydatos import inia

    nombre = "ppt_tmax_tmin_sg_2025.csv"
    cuerpo = (",".join(inia.COLUMNAS) + "\n2025-01-01,29,19,2\n").encode()
    original = tmp_path / nombre
    leer = inia.leer_serie

    def descargar(destino):
        original.write_bytes(cuerpo)
        return [original]

    def reemplazar_original_y_leer(directorio):
        reemplazo = tmp_path / "reemplazo.csv"
        reemplazo.write_bytes(b"otra descarga")
        reemplazo.replace(original)
        return leer(directorio)

    monkeypatch.setattr(inia, "descargar", descargar)
    monkeypatch.setattr(inia, "leer_serie", reemplazar_original_y_leer)
    informe = verificar.verificar("inia", tmp_path)
    assert informe["ok"], informe["motivo"]
    assert (informe["bytes"], informe["sha256"]) == _sello_conjunto({nombre: cuerpo})
    assert original.read_bytes() == b"otra descarga"
