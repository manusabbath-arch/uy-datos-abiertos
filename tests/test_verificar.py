"""El contrato de forma de las fuentes: filas, columnas, bytes y sha256. Sin red salvo el marcado."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from uydatos import capas, errores, fuentes, limites, red, verificar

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


def _respuesta_wfs(hora: str, elementos: list[int]):
    def descargar(_capa, destino):
        cuerpo = {"type": "FeatureCollection", "timeStamp": hora, "features": elementos}
        destino.write_text(json.dumps(cuerpo), encoding="utf-8")
        return destino

    return descargar


@pytest.mark.parametrize("modulo", [limites, capas])
def test_la_hora_del_servidor_no_cambia_el_sello_y_un_dato_si(monkeypatch, tmp_path, modulo):
    """El WFS escribe su hora en `timeStamp`. Medido el 21 y el 28/12/2026: `limites` dio dos sha256
    distintos con los mismos 4.709.102 bytes y las mismas 20 filas."""
    monkeypatch.setattr(modulo, "leer", lambda capa, ruta: [{"a": 1}])
    lector = modulo.REGISTRO["lector"]

    def sello(hora, elementos):
        monkeypatch.setattr(modulo, "descargar", _respuesta_wfs(hora, elementos))
        r = verificar.verificar(lector, tmp_path)
        assert r["ok"] is True, r["motivo"]
        assert "ignorar" not in r
        return r["bytes"], r["sha256"]

    antes = sello("2026-12-21T09:20:00Z", [1, 2])
    assert sello("2026-12-28T09:25:31Z", [1, 2]) == antes
    assert sello("2026-12-21T09:20:00Z", [1, 3]) != antes


def test_un_lector_que_no_declara_ruido_se_sella_por_sus_bytes(monkeypatch, tmp_path):
    contenido = b'{"timeStamp": "2026-12-21T09:20:00Z", "b": 1, "a": 2}'

    def adaptador(d):
        (d / "x.json").write_bytes(contenido)
        return {"ruta": d / "x.json", "filas": 1, "columnas": ["a"]}

    monkeypatch.setitem(verificar.VERIFICAR, "ancap", adaptador)
    r = verificar.verificar("ancap", tmp_path)
    assert (r["bytes"], r["sha256"]) == (len(contenido), hashlib.sha256(contenido).hexdigest())


def test_verificar_dice_que_falta_un_parametro():
    r = verificar.verificar("ideuy")
    assert r["ok"] is False
    assert "dirección" in r["motivo"]


def test_verificar_atrapa_el_rechazo_del_lector(monkeypatch, tmp_path):
    monkeypatch.setitem(verificar.VERIFICAR, "ancap", _escritor([], 0, errores.DatosInvalidos("faltan columnas")))
    r = verificar.verificar("ancap", tmp_path)
    assert r["ok"] is False
    assert "faltan columnas" in r["motivo"]


@pytest.mark.parametrize(
    "falla",
    [KeyError("columna"), UnicodeDecodeError("utf-8", b"\xff", 0, 1, "byte"), IndexError("fuera"), TypeError("x")],
)
def test_verificar_nunca_levanta(monkeypatch, tmp_path, falla):
    """Un lector que se cae con un error que nadie previó no puede llevarse el informe de las otras fuentes."""
    monkeypatch.setitem(verificar.VERIFICAR, "ancap", _escritor([], 0, falla))
    r = verificar.verificar("ancap", tmp_path)
    assert r["ok"] is False
    assert r["motivo"].startswith(type(falla).__name__)


@pytest.mark.parametrize("codigo", [None, 403, 405, 503])
def test_verificar_anota_que_la_fuente_no_contesto(monkeypatch, tmp_path, codigo):
    falla = red.ErrorDeRed("https://x.uy/a: sin respuesta", codigo=codigo)
    monkeypatch.setitem(verificar.VERIFICAR, "ancap", _escritor([], 0, falla))
    r = verificar.verificar("ancap", tmp_path)
    assert r["ok"] is False and r["estado"] == "no contestó"


@pytest.mark.parametrize(
    "falla", [red.ErrorDeRed("https://x.uy/a: 404", codigo=404), errores.DatosInvalidos("faltan columnas")]
)
def test_una_direccion_que_ya_no_existe_o_un_contrato_roto_no_es_falta_de_respuesta(monkeypatch, tmp_path, falla):
    monkeypatch.setitem(verificar.VERIFICAR, "ancap", _escritor([], 0, falla))
    r = verificar.verificar("ancap", tmp_path)
    assert r["ok"] is False and "estado" not in r


def test_verificar_anota_lo_que_no_se_verifica_a_proposito():
    assert verificar.verificar("bps_valores")["estado"] == "no se verifica"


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
def test_dos_fuentes_reales_se_verifican(verificar_real):
    """Contra el catálogo de verdad. Medido el 2026-10-19: ANCAP 893.940 bytes, sanciones 168.759."""
    for lector in ("ancap", "sanciones"):
        r = verificar_real(lector)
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


def test_una_fuente_que_no_contesta_no_figura_como_rota_pero_la_corrida_no_sale_bien(monkeypatch, tmp_path, capsys):
    """No se midió, así que el código de salida sigue siendo 1; lo que cambia es lo que dice la tabla."""
    falla = red.ErrorDeRed("https://x.uy/a: el servidor respondio 403 Forbidden", codigo=403)
    monkeypatch.setitem(verificar.VERIFICAR, "ancap", _escritor([], 0, falla))
    base = _linea_de_base(tmp_path / "base.json", 100, ["a", "b"])
    assert verificar.main(["--salida", str(tmp_path / "hoy.json"), "--baseline", str(base), "ancap"]) == 1
    texto = capsys.readouterr().out
    assert "| `ancap` | no contestó |" in texto and "rompió" not in texto


def test_el_cambio_de_orden_de_columnas_llega_al_codigo_de_salida(monkeypatch, tmp_path, capsys):
    """El mismo juego en otro orden es un cambio de forma y tiene que fallar con `--falla-si-cambio`."""
    monkeypatch.setitem(verificar.VERIFICAR, "ancap", _escritor(["b", "a"], 3))
    base = _linea_de_base(tmp_path / "base.json", 3, ["a", "b"])
    salida = tmp_path / "hoy.json"
    argumentos = ["--salida", str(salida), "--baseline", str(base)]
    assert verificar.main([*argumentos, "ancap"]) == 0
    assert "| `ancap` | columnas | mismo juego en otro orden |" in capsys.readouterr().out
    assert verificar.main([*argumentos, "--falla-si-cambio", "ancap"]) == 1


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


def test_destino_compartido_no_contamina_adquisiciones(monkeypatch, tmp_path):
    """El sello de cada fuente solo cubre su propia adquisición."""

    def escritor(nombre, contenido):
        def escribir(d):
            (d / nombre).write_bytes(contenido)
            return {"ruta": d, "filas": 1, "columnas": ["valor"]}

        return escribir

    monkeypatch.setitem(verificar.VERIFICAR, "bcu", escritor("bcu.csv", b"bcu"))
    monkeypatch.setitem(verificar.VERIFICAR, "inia", escritor("inia.csv", b"inia"))
    (tmp_path / "ajeno.txt").write_bytes(b"ajeno")
    a = verificar.verificar("bcu", tmp_path)
    b = verificar.verificar("inia", tmp_path)
    c = verificar.verificar("bcu", tmp_path)
    assert all(r["ok"] for r in (a, b, c))
    assert a["bytes"] == c["bytes"] == 3
    assert b["bytes"] == 4
    assert a["sha256"] == c["sha256"] != b["sha256"]
    assert len([p for p in tmp_path.iterdir() if p.is_dir()]) == 3


def test_la_muestra_de_arce_no_se_vacia_al_cambiar_de_mes(monkeypatch, tmp_path):
    """Revisión del PR #69: pedir solo el mes en curso daba un RSS vacío el día 1, y `_forma` lo rechazaba."""
    from datetime import timedelta

    from uydatos import arce_adjudicaciones

    pedidos = {}

    def adj(destino, inciso=None, desde=None, hasta=None):
        pedidos["adj"] = (desde, hasta)
        raise OSError("sin red")

    monkeypatch.setattr(arce_adjudicaciones, "descargar", adj)
    with pytest.raises(OSError):
        verificar.VERIFICAR["arce_adjudicaciones"](tmp_path)
    desde, hasta = pedidos["adj"]
    assert (hasta - desde) >= timedelta(days=60)


def test_opp_fdi_declara_el_motivo_del_403():
    """Medido el 15/12/2026: el tablero del FDI rechaza con 403 los pedidos de fuera de Uruguay (PR #75)."""
    assert "opp_fdi" not in verificar.VERIFICAR
    assert "403" in verificar.PENDIENTES["opp_fdi"]
    assert "PR #75" in verificar.PENDIENTES["opp_fdi"]


def test_todo_lector_del_manifiesto_tiene_linea_de_base_o_motivo():
    """Un lector del manifiesto sin entrada en `docs/fuentes.json` ni motivo en `PENDIENTES` queda
    fuera del monitoreo semanal sin que nadie lo note. Medido el 20/12: faltaban 14."""
    base = json.loads((Path(__file__).resolve().parent.parent / "docs" / "fuentes.json").read_text(encoding="utf-8"))
    con_base = {entrada["lector"] for entrada in base["fuentes"]}
    faltan = sorted(set(fuentes.FUENTES) - con_base - set(verificar.PENDIENTES))
    assert not faltan, f"lectores sin línea de base ni motivo en PENDIENTES: {faltan}"


@pytest.mark.parametrize("lector", ["bps_valores", "bps_observatorio"])
def test_bps_queda_fuera_del_control_automatico_por_sus_terminos(lector):
    """Leído el 2026-12-21 en bps.gub.uy/uso_internet: BPS prohíbe cualquier mecanismo automático de
    consulta o extracción de datos. El control de los lunes es exactamente eso, así que no lo corre."""
    assert lector not in verificar.VERIFICAR
    assert "uso_internet" in verificar.PENDIENTES[lector]
    assert "automático" in verificar.PENDIENTES[lector]
