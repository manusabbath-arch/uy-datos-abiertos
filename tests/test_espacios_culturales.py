"""Tests de `uydatos.espacios_culturales`, sin red, con un CSV sintetico de la forma del real."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from uydatos import catalogo, fuentes, red, verificar
from uydatos import espacios_culturales as ec
from uydatos.espacios_culturales import EspaciosInvalido, cerca_de, leer

CABECERA = ",".join(ec.COLUMNAS)


def _csv(tmp_path: Path, filas: list[str], cabecera: str = CABECERA) -> Path:
    ruta = tmp_path / "espacios.csv"
    # bytes y no write_text: en Windows write_text vuelve "\r\n" en "\r\r\n" y mete filas vacias.
    ruta.write_bytes(("\r\n".join([cabecera, *filas]) + "\r\n").encode("utf-8"))
    return ruta


FLORENCIO = (
    'Teatro,IM,Centro Cultural Florencio Sánchez,Grecia 3281,1950 interno 8921,,,"Talleres, ciclos",A,-34.8922,-56.2478'
)
VIANA = "Biblioteca,IM,Biblioteca Javier de Viana,Grecia 3190,,,,,A,-34.8941,-56.2472"
CERRO = "Museo,IM,Museo del Cerro,Cerro 1,,,,,A,-34.8800000,-56.2600000"


def test_lee_las_filas_con_vacios_como_nulo_y_coordenadas_como_numero(tmp_path):
    filas = leer(_csv(tmp_path, [FLORENCIO, VIANA]))
    assert [f["nombre"] for f in filas] == ["Centro Cultural Florencio Sánchez", "Biblioteca Javier de Viana"]
    assert filas[0]["informacion"] == "Talleres, ciclos"
    assert filas[1]["telefono"] is None  # un vacio es nulo, nunca cero ni ""
    assert filas[0]["lat"] == pytest.approx(-34.8922)
    assert filas[0]["lon"] == pytest.approx(-56.2478)


def test_rechaza_una_columna_cambiada(tmp_path):
    ruta = _csv(tmp_path, [FLORENCIO], cabecera=CABECERA.replace("Latitud", "Lat"))
    with pytest.raises(EspaciosInvalido, match="columnas"):
        leer(ruta)


def test_rechaza_una_fila_sin_coordenadas_con_su_numero(tmp_path):
    sin_lat = "Teatro,IM,Sin lat,X 1,,,,,A,,-56.2"
    with pytest.raises(EspaciosInvalido, match="fila 3"):
        leer(_csv(tmp_path, [FLORENCIO, sin_lat]))


def test_rechaza_un_punto_fuera_de_montevideo(tmp_path):
    en_salto = "Teatro,IM,Teatro Larrañaga,X 1,,,,,A,-31.38,-57.96"
    with pytest.raises(EspaciosInvalido, match="fuera de Montevideo"):
        leer(_csv(tmp_path, [en_salto]))


def test_rechaza_una_fila_de_ancho_distinto(tmp_path):
    with pytest.raises(EspaciosInvalido, match="fila 2"):
        leer(_csv(tmp_path, ["Teatro,IM,Roto"]))


def test_rechaza_un_archivo_sin_filas(tmp_path):
    with pytest.raises(EspaciosInvalido, match="sin filas"):
        leer(_csv(tmp_path, []))


def test_cerca_de_ordena_por_distancia_y_la_informa(tmp_path):
    filas = leer(_csv(tmp_path, [CERRO, FLORENCIO, VIANA]))
    cercanos = cerca_de(filas, -34.8941, -56.2471, cantidad=2)
    assert [f["nombre"] for f, _ in cercanos] == ["Biblioteca Javier de Viana", "Centro Cultural Florencio Sánchez"]
    assert cercanos[0][1] < 0.05 < cercanos[1][1]


def test_cerca_de_filtra_por_tipo_sin_importar_mayusculas(tmp_path):
    filas = leer(_csv(tmp_path, [CERRO, FLORENCIO, VIANA]))
    cercanos = cerca_de(filas, -34.8941, -56.2471, tipo="MUSEO")
    assert [f["nombre"] for f, _ in cercanos] == ["Museo del Cerro"]


def test_cerca_de_rechaza_un_tipo_que_no_existe_y_dice_cuales_hay(tmp_path):
    filas = leer(_csv(tmp_path, [CERRO, VIANA]))
    with pytest.raises(EspaciosInvalido, match="Biblioteca, Museo"):
        cerca_de(filas, -34.9, -56.2, tipo="Cine")


def test_cerca_de_rechaza_un_punto_que_no_es_de_montevideo(tmp_path):
    filas = leer(_csv(tmp_path, [VIANA]))
    with pytest.raises(EspaciosInvalido, match="Montevideo"):
        cerca_de(filas, -31.38, -57.96)


def test_cerca_de_rechaza_una_cantidad_invalida(tmp_path):
    filas = leer(_csv(tmp_path, [VIANA]))
    with pytest.raises(EspaciosInvalido, match="cantidad"):
        cerca_de(filas, -34.9, -56.2, cantidad=0)


URL_CSV = "https://ckan-data.montevideo.gub.uy/dataset/x/resource/y/download/espacios_culturales.csv"


def _recurso(nombre: str, formato: str, archivo: str) -> dict:
    url = f"https://ckan-data.montevideo.gub.uy/dataset/x/resource/y/download/{archivo}"
    return {"nombre": nombre, "formato": formato, "url": url, "modificado": "2026-12-08T19:28:55"}


def _con_red_falsa(monkeypatch, fixture: Path) -> list[str]:
    """El catálogo con los dos recursos que publica la fuente, y una descarga que copia `fixture`."""
    pedidas: list[str] = []
    recursos = [
        _recurso("Metadata Espacios Culturales", "TXT", "metadata_espacios_culturales.txt"),
        _recurso("Espacios Culturales", "CSV", "espacios_culturales.csv"),
    ]
    monkeypatch.setattr(catalogo, "recursos", lambda dataset: recursos)

    def bajar(url, destino, **_):
        pedidas.append(url)
        shutil.copyfile(fixture, destino)
        return destino

    monkeypatch.setattr(red, "bajar", bajar)
    return pedidas


def test_el_control_semanal_baja_el_csv_vigente_y_devuelve_su_forma(tmp_path, monkeypatch):
    pedidas = _con_red_falsa(monkeypatch, _csv(tmp_path, [FLORENCIO, VIANA]))
    r = verificar.verificar("espacios_culturales", tmp_path / "salida")
    assert r["ok"], r["motivo"]
    assert pedidas == [URL_CSV]
    assert r["filas"] == 2
    assert r["columnas"] == [*ec._CLAVES, "lat", "lon"]
    assert r["bytes"] > 0 and len(r["sha256"]) == 64


def test_el_control_semanal_informa_una_columna_cambiada(tmp_path, monkeypatch):
    _con_red_falsa(monkeypatch, _csv(tmp_path, [FLORENCIO], cabecera=CABECERA.replace("Latitud", "Lat")))
    r = verificar.verificar("espacios_culturales", tmp_path / "salida")
    assert not r["ok"]
    assert "EspaciosInvalido" in r["motivo"] and "columnas" in r["motivo"]


def test_la_deriva_mira_el_csv_y_no_el_txt_de_metadatos(tmp_path, monkeypatch):
    _con_red_falsa(monkeypatch, _csv(tmp_path, [VIANA]))
    r = fuentes.deriva("espacios_culturales")
    assert [d["recurso"] for d in r["detalle"]] == ["Espacios Culturales"]
    assert r["movido"] is False


def test_la_licencia_queda_vacia_en_la_linea_de_base():
    """La Intendencia no la declara (leído el 2026-12-23): se anota nula, no la de sus otros datasets."""
    ruta = Path(__file__).resolve().parent.parent / "docs" / "licencias.json"
    filas = json.loads(ruta.read_text(encoding="utf-8"))["licencias"]
    propias = [f for f in filas if f["lector"] == "espacios_culturales"]
    assert propias == [
        {
            "lector": "espacios_culturales",
            "dataset": ec.DATASET,
            "proveedor": "Intendencia de Montevideo",
            "licencia": None,
            "licencia_url": None,
        }
    ]


@pytest.mark.red
def test_el_control_semanal_lee_la_fuente_real():
    """Medido el 2026-12-23: 249 filas y 11 columnas, el mismo archivo del 2026-12-08."""
    r = verificar.verificar("espacios_culturales")
    assert r["ok"], r["motivo"]
    assert r["filas"] >= 200
    assert len(r["columnas"]) == 11


@pytest.mark.red
def test_el_archivo_real_tiene_la_forma_medida(tmp_path):
    """Medido el 2026-12-10 (recurso del 2026-12-08): 249 filas, 8 tipos y todas con coordenadas en
    Montevideo. Los 183 «espacios descentralizados» son casi tres de cada cuatro filas: si esto
    cambia de forma, la fuente se movio y hay que volver a medir."""
    ruta = ec.descargar(tmp_path / "espacios.csv")
    filas = leer(ruta)
    assert len(filas) >= 200
    assert {"Biblioteca", "Museo", "Teatro", "Parque"} <= set(ec.tipos(filas))
    # 18 de Julio y Ejido: tiene que haber una biblioteca a menos de 2 km.
    (_, km), *_ = cerca_de(filas, -34.9058, -56.1913, tipo="Biblioteca")
    assert km < 2
    assert ec.sello(ruta, filas)["sha256"]
