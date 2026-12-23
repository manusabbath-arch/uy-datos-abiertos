"""Tests del lector de horarios de ómnibus interdepartamentales de la DNT (MTOP).

`fixtures/mtop_omnibus_recorte.csv` son 36 filas reales del CSV medido el 2026-12-19, en los bytes
originales cp1252 y en el orden de la fuente: incluye `Bº. LAS FLORES` (byte 0xBA), `EL NORTEÑO`
(byte 0xD1), un destino internacional (`BUENOS AIRES`), filas con y sin `Fe`, y las dos filas de
FLORIDA del turno 8483 que comparten `Cod_Empresa`, `Cod_Linea`, `Id.Turno`, `F.Inicio` y `Cod_Lugar`.
"""

from __future__ import annotations

import io
from datetime import date, time
from pathlib import Path

import pytest

from uydatos import catalogo, fuentes, registro, verificar
from uydatos import mtop_omnibus as a
from uydatos.errores import DatosInvalidos
from uydatos.mtop_omnibus import MtopOmnibusInvalido

FIX = Path(__file__).parent / "fixtures" / "mtop_omnibus_recorte.csv"

BASE = {
    "Empresa": "CAUVI",
    "Origen": "MONTEVIDEO",
    "Depto.Origen": "MONTEVIDEO",
    "Destino": "BUENOS AIRES",
    "Depto.Destino": "BUENOS AIRES",
    "H.Salida": "21:30",
    "H.Llegada": "05:00",
    "Recorrido": "1,2",
    "Dias": "Lu,Ma,Mi,Ju,Vi,Sa,Do,Fe",
    "Lugar": "BUENOS AIRES",
    "Depto.Lugar": "BUENOS AIRES",
    "Hora": "05:00",
    "F.Inicio": "2026-12-19",
    "F.Fin": "2027-02-28",
    "Id.Turno": "2136",
    "Cod_Empresa": "7",
    "Cod_Linea": "49",
    "Cod_Origen": "62",
    "Cod_Destino": "346",
    "Cod_Lugar": "346",
}


def _csv(tmp_path: Path, *filas: dict, columnas=None) -> Path:
    cols = columnas or a.COLUMNAS
    salida = io.StringIO()
    salida.write(";".join(cols) + "\r\n")
    for f in filas:
        d = {**BASE, **f}
        salida.write(";".join(d.get(c, "") for c in cols) + "\r\n")
    ruta = tmp_path / "a.csv"
    ruta.write_bytes(salida.getvalue().encode("cp1252"))
    return ruta


def _filas(tmp_path, *filas: dict, columnas=None):
    return a.leer(_csv(tmp_path, *filas, columnas=columnas))["filas"]


class TestLeer:
    def test_el_recorte_conserva_los_bytes_cp1252(self):
        raw = FIX.read_bytes()
        assert b"B\xba. LAS FLORES" in raw
        assert b"EL NORTE\xd1O" in raw
        assert raw.count(b"\r\n") == 37  # encabezado + 36 filas
        with pytest.raises(UnicodeDecodeError):
            raw.decode("utf-8")

    def test_una_fila_real_completa(self):
        f = next(f for f in a.leer(FIX)["filas"] if f["empresa"] == "CAUVI")
        assert f["empresa"] == "CAUVI"
        assert (f["origen"], f["depto_origen"]) == ("MONTEVIDEO", "MONTEVIDEO")
        assert (f["destino"], f["depto_destino"]) == ("BUENOS AIRES", "BUENOS AIRES")
        assert (f["h_salida"], f["h_llegada"]) == (time(21, 30), time(5, 0))
        assert f["recorrido"] == ("1", "2")
        assert f["dias"] == ("Lu", "Ma", "Mi", "Ju", "Vi", "Sa", "Do", "Fe")
        assert (f["lugar"], f["depto_lugar"], f["hora"]) == ("BUENOS AIRES", "BUENOS AIRES", time(5, 0))
        assert (f["f_inicio"], f["f_fin"]) == (date(2026, 12, 19), date(2027, 2, 28))
        assert (
            f["id_turno"],
            f["cod_empresa"],
            f["cod_linea"],
            f["cod_origen"],
            f["cod_destino"],
            f["cod_lugar"],
        ) == (2136, 7, 49, 62, 346, 346)

    def test_tipos_parseados_y_registro_de_origen(self):
        r = a.leer(FIX)
        f = r["filas"][0]
        assert type(f["f_inicio"]) is date and type(f["h_salida"]) is time
        codigos = ("id_turno", "cod_empresa", "cod_linea", "cod_origen", "cod_destino", "cod_lugar")
        assert all(isinstance(f[k], int) for k in codigos)
        assert r["empresas"] == ["AGENCIA CENTRAL", "BERRUTTI", "CAUVI", "CHADRE", "COPSA", "EL NORTEÑO"]
        assert len(r["filas"]) == 36 and r["vacias"] == 0

    def test_las_filas_mantienen_el_orden_de_la_fuente(self):
        filas = a.leer(FIX)["filas"]
        assert filas[0]["empresa"] == "AGENCIA CENTRAL" and filas[0]["hora"] == time(0, 30)
        assert filas[-1]["empresa"] == "CHADRE" and filas[-1]["lugar"] == "FLORIDA"
        assert filas[-1]["hora"] == time(1, 35)

    def test_el_nombre_con_latin1_queda_exacto(self):
        filas = a.leer(FIX)["filas"]
        b = next(f for f in filas if f["lugar"] == "Bº. LAS FLORES")
        assert (b["empresa"], b["depto_lugar"], b["hora"], b["cod_lugar"]) == ("COPSA", "MALDONADO", time(16, 35), 221)
        assert any(f["empresa"] == "EL NORTEÑO" for f in filas)

    def test_los_destinos_internacionales_son_filas_normales(self):
        filas = a.leer(FIX)["filas"]
        intl = [f for f in filas if f["depto_destino"] == "BUENOS AIRES"]
        assert len(intl) == 4 and all(f["destino"] == "BUENOS AIRES" for f in intl)

    def test_id_turno_no_es_unico_y_no_se_deduplica(self):
        filas = a.leer(FIX)["filas"]
        assert len({f["id_turno"] for f in filas}) < len(filas)
        grupo = [f for f in filas if f["id_turno"] == 8483]
        assert len(grupo) == 5
        florida = [f for f in grupo if f["lugar"] == "FLORIDA"]
        assert len(florida) == 2 and [f["hora"] for f in florida] == [time(1, 25), time(1, 35)]
        claves = {(f["cod_empresa"], f["cod_linea"], f["id_turno"], f["f_inicio"], f["cod_lugar"]) for f in florida}
        assert claves == {(103, 359, 8483, date(2026, 12, 19), 77)}

    def test_los_multivalor_se_parsean_por_coma(self):
        filas = a.leer(FIX)["filas"]
        copsa = next(f for f in filas if f["empresa"] == "COPSA")
        assert copsa["recorrido"] == ("INTERB.", "10")
        assert copsa["dias"] == ("Vi", "Sa", "Do")
        chadre = next(f for f in filas if f["empresa"] == "CHADRE")
        assert chadre["recorrido"] == ("INTERB.", "10", "9", "8", "80", "12", "6", "12", "5", "14", "3")


class TestFiltros:
    def test_por_empresa_ignora_mayusculas_y_tildes(self):
        r = a.leer(FIX)
        assert len(a.filtrar(r, empresa="cauvi")) == 8
        assert len(a.filtrar(r, empresa="el norteno")) == 6
        assert len(a.filtrar(r["filas"], empresa="COPSA")) == 7
        with pytest.raises(MtopOmnibusInvalido, match="desconocid"):
            a.filtrar(r, empresa="NO EXISTE")

    def test_por_departamento_de_origen_y_destino(self):
        r = a.leer(FIX)
        assert len(a.filtrar(r, depto_origen="montevideo")) == 17
        assert len(a.filtrar(r, depto_destino="buenos aires")) == 4
        assert len(a.filtrar(r, depto_destino="artigas")) == 6
        assert all(f["depto_destino"] == "BUENOS AIRES" for f in a.filtrar(r, depto_destino="buenos aires"))
        with pytest.raises(MtopOmnibusInvalido, match="desconocido"):
            a.filtrar(r, depto_origen="NARNIA")
        with pytest.raises(MtopOmnibusInvalido, match="desconocido"):
            a.filtrar(r, depto_destino="NARNIA")

    def test_por_localidad_intermedia_y_su_departamento(self):
        r = a.leer(FIX)
        b = a.filtrar(r, lugar="bº. las flores")
        assert len(b) == 1 and b[0]["lugar"] == "Bº. LAS FLORES"
        assert len(a.filtrar(r, depto_lugar="MALDONADO")) == 3
        assert len(a.filtrar(r, lugar="FLORIDA")) == 2
        assert len(a.filtrar(r, depto_lugar="canelones")) == 6
        with pytest.raises(MtopOmnibusInvalido, match="desconocido"):
            a.filtrar(r, lugar="NARNIA")
        with pytest.raises(MtopOmnibusInvalido, match="desconocido"):
            a.filtrar(r, depto_lugar="NARNIA")

    def test_por_dia_y_feriado(self):
        r = a.leer(FIX)
        fe = a.filtrar(r, dia="Fe")
        assert len(fe) == 18 and all("Fe" in f["dias"] for f in fe)
        assert len(a.filtrar(r, dia="feriado")) == 18
        assert len(a.filtrar(r, dia="lunes")) == 27
        assert len(a.filtrar(r, dia="Lu")) == 27
        assert all("Lu" in f["dias"] for f in a.filtrar(r, dia="Lu"))
        assert len(a.filtrar(r, feriado=True)) == 18
        sin = a.filtrar(r, feriado=False)
        assert len(sin) == 18 and all("Fe" not in f["dias"] for f in sin)
        with pytest.raises(MtopOmnibusInvalido, match="día desconocido"):
            a.filtrar(r, dia="Xx")
        with pytest.raises(MtopOmnibusInvalido, match="feriado"):
            a.filtrar(r, feriado="sí")

    def test_filtros_combinados_sin_perder_repetidos(self):
        r = a.leer(FIX)
        assert len(a.filtrar(r, empresa="CAUVI", depto_destino="BUENOS AIRES", dia="Fe")) == 4
        assert len(a.filtrar(r, empresa="CAUVI", depto_origen="BUENOS AIRES")) == 4
        florida = a.filtrar(r, empresa="CHADRE", depto_origen="MALDONADO", depto_destino="SALTO", lugar="FLORIDA")
        assert len(florida) == 2 and [f["hora"] for f in florida] == [time(1, 25), time(1, 35)]


class TestRechazos:
    def test_archivo_ausente_vacio_o_sin_filas(self, tmp_path):
        with pytest.raises(MtopOmnibusInvalido, match="no está en el disco"):
            a.leer(tmp_path / "nada.csv")
        vacio = tmp_path / "vacio.csv"
        vacio.write_bytes(b"")
        with pytest.raises(MtopOmnibusInvalido, match="archivo vacío"):
            a.leer(vacio)
        with pytest.raises(MtopOmnibusInvalido, match="sin filas"):
            a.leer(_csv(tmp_path))

    def test_no_es_cp1252(self, tmp_path):
        ruta = _csv(tmp_path, {})
        ruta.write_bytes(ruta.read_bytes().replace(b"CAUVI", b"CAU\x81VI", 1))
        with pytest.raises(MtopOmnibusInvalido, match="cp1252"):
            a.leer(ruta)

    def test_columnas_distintas(self, tmp_path):
        with pytest.raises(MtopOmnibusInvalido, match="columnas inesperadas"):
            a.leer(_csv(tmp_path, {}, columnas=a.COLUMNAS + ["Extra"]))
        with pytest.raises(MtopOmnibusInvalido, match="columnas inesperadas"):
            a.leer(_csv(tmp_path, {}, columnas=a.COLUMNAS[:-1]))
        with pytest.raises(MtopOmnibusInvalido, match="columnas inesperadas"):
            a.leer(_csv(tmp_path, {}, columnas=list(reversed(a.COLUMNAS))))

    def test_una_fila_con_otro_ancho(self, tmp_path):
        ruta = _csv(tmp_path, {})
        ruta.write_bytes(ruta.read_bytes() + b"CAUVI;MONTEVIDEO;MONTEVIDEO\r\n")
        with pytest.raises(MtopOmnibusInvalido, match="columnas"):
            a.leer(ruta)

    def test_una_linea_vacia_se_saltea_y_se_cuenta(self, tmp_path):
        ruta = _csv(tmp_path, {})
        ruta.write_bytes(ruta.read_bytes() + b"\r\n   \r\n")
        r = a.leer(ruta)
        assert len(r["filas"]) == 1 and r["vacias"] == 2

    @pytest.mark.parametrize("campo", [c for c in BASE if c not in {"Recorrido", "Dias"}])
    def test_ningun_campo_vacio(self, tmp_path, campo):
        with pytest.raises(MtopOmnibusInvalido, match="vacío"):
            a.leer(_csv(tmp_path, {campo: ""}))

    @pytest.mark.parametrize(
        "cambio,motivo",
        [
            ({"F.Inicio": "19/12/2026"}, "fecha ilegible"),
            ({"F.Fin": "2027-2-28"}, "fecha ilegible"),
            ({"F.Inicio": "2026-13-19"}, "fecha imposible"),
            ({"F.Fin": "2027-02-30"}, "fecha imposible"),
            ({"F.Inicio": "2027-03-01"}, "posterior"),
        ],
    )
    def test_fechas_fuera_de_contrato(self, tmp_path, cambio, motivo):
        with pytest.raises(MtopOmnibusInvalido, match=motivo):
            a.leer(_csv(tmp_path, cambio))

    @pytest.mark.parametrize(
        "cambio",
        [
            {"H.Salida": "24:00"},
            {"H.Llegada": "05:60"},
            {"Hora": "5:00"},
            {"Hora": "05:00:00"},
        ],
    )
    def test_horas_fuera_de_contrato(self, tmp_path, cambio):
        with pytest.raises(MtopOmnibusInvalido, match="hora ilegible"):
            a.leer(_csv(tmp_path, cambio))

    @pytest.mark.parametrize(
        "cambio",
        [
            {"Id.Turno": "2000.0"},
            {"Id.Turno": "-1"},
            {"Cod_Empresa": "7.0"},
            {"Cod_Linea": "abc"},
            {"Cod_Origen": "+62"},
            {"Cod_Destino": "0xDD"},
            {"Cod_Lugar": "1_000"},
        ],
    )
    def test_codigos_que_no_son_enteros(self, tmp_path, cambio):
        with pytest.raises(MtopOmnibusInvalido, match="no es un entero"):
            a.leer(_csv(tmp_path, cambio))

    def test_cero_es_un_codigo_valido(self, tmp_path):
        f = _filas(tmp_path, {"Cod_Origen": "0", "Cod_Destino": "0", "Cod_Lugar": "0"})[0]
        assert (f["cod_origen"], f["cod_destino"], f["cod_lugar"]) == (0, 0, 0)

    @pytest.mark.parametrize(
        "cambio,motivo",
        [
            ({"Dias": "Lu,Ma,Xx"}, "día desconocido"),
            ({"Dias": "Lu,Lu"}, "repite"),
            ({"Dias": "Lu,,Ma"}, "vacío"),
            ({"Dias": "Lu, Ma"}, "día desconocido"),
            ({"Recorrido": "1,,3"}, "vacío"),
            ({"Recorrido": "1, ,3"}, "vacío"),
        ],
    )
    def test_listas_multivalor_fuera_de_contrato(self, tmp_path, cambio, motivo):
        with pytest.raises(MtopOmnibusInvalido, match=motivo):
            a.leer(_csv(tmp_path, cambio))

    def test_hereda_de_datos_invalidos(self):
        assert issubclass(MtopOmnibusInvalido, DatosInvalidos)


class TestResumenYSello:
    def test_resumen(self):
        s = a.resumen(a.leer(FIX))
        assert s["filas"] == 36 and s["empresas"] == 6 and s["con_feriado"] == 18
        assert s["turnos"] == 8
        assert (s["desde"], s["hasta"]) == (date(2026, 12, 19), date(2027, 2, 28))
        with pytest.raises(MtopOmnibusInvalido):
            a.resumen({"filas": []})

    def test_sello_sin_red(self):
        s = a.sello(FIX, 36, url="https://x.uy/a.csv")
        assert s["filas"] == 36 and s["bytes"] == FIX.stat().st_size
        assert s["sha256"] == "dd1cddccbcbdc089f3dc8783ee3e5423779bdc088a166610ee5ed91086c02365"
        assert "MTOP" in s["fuente"] and s["url"] == "https://x.uy/a.csv"
        assert a.sello(FIX, a.leer(FIX))["filas"] == 36


class TestRegistroYRed:
    def _paquete(self, monkeypatch, lista):
        monkeypatch.setattr(catalogo, "recursos", lambda *x, **k: lista)

    def _r(self, nombre, formato="CSV", url="https://x.uy/horarios_largadistancia_dnt.csv"):
        return {"nombre": nombre, "formato": formato, "url": url, "modificado": "2026-12-18T22:47:05"}

    def test_resuelve_el_recurso_por_titulo_y_formato(self, monkeypatch):
        self._paquete(
            monkeypatch,
            [self._r("Interdepartamentales nacionales e internacionales", "TXT"), self._r(a.NOMBRE_RECURSO)],
        )
        assert a.recursos_vigentes()["url"] == "https://x.uy/horarios_largadistancia_dnt.csv"

    def test_falta_o_se_repite(self, monkeypatch):
        self._paquete(monkeypatch, [self._r("Otro")])
        with pytest.raises(MtopOmnibusInvalido, match="no se encontró"):
            a.recursos_vigentes()
        self._paquete(
            monkeypatch,
            [self._r(a.NOMBRE_RECURSO), self._r(a.NOMBRE_RECURSO, url="https://x.uy/otro.csv")],
        )
        with pytest.raises(MtopOmnibusInvalido, match="más de un recurso"):
            a.recursos_vigentes()

    def test_descargar_usa_red_bajar_y_el_nombre_del_archivo(self, monkeypatch, tmp_path):
        self._paquete(monkeypatch, [self._r(a.NOMBRE_RECURSO)])
        pedidas = []
        monkeypatch.setattr(a.red, "bajar", lambda url, destino, **k: pedidas.append((url, destino.name)) or destino)
        ruta = a.descargar(tmp_path)
        assert pedidas == [("https://x.uy/horarios_largadistancia_dnt.csv", a.NOMBRE_ARCHIVO)]
        assert ruta == tmp_path / a.NOMBRE_ARCHIVO

    def test_se_declara_en_el_registro(self):
        d = registro.descubrir()
        assert "mtop_omnibus" in d
        assert d["mtop_omnibus"]["fuente"] is a.REGISTRO
        assert fuentes.FUENTES["mtop_omnibus"] is a.REGISTRO
        assert verificar.VERIFICAR["mtop_omnibus"] is a.verificar_fuente
        assert a.REGISTRO["datasets"] == (a.DATASET,)
        assert a.REGISTRO["recurso"] == a.NOMBRE_ARCHIVO

    def test_verificar_fuente_lee_y_devuelve_la_forma(self, monkeypatch, tmp_path):
        monkeypatch.setattr(a, "descargar", lambda d: FIX)
        r = a.verificar_fuente(tmp_path)
        assert r["ruta"] == FIX and r["filas"] == 36
        assert r["columnas"] == list(a.leer(FIX)["filas"][0])


def test_cli(capsys):
    assert a.main(["filas", str(FIX), "--lugar", "Bº. LAS FLORES"]) == 0
    assert "Bº. LAS FLORES" in capsys.readouterr().out
    assert a.main(["resumen", str(FIX)]) == 0
    salida = capsys.readouterr().out
    assert "36 filas" in salida and "18" in salida
    assert a.main(["filas", str(FIX), "--dia", "Xx"]) == 1
    assert "rechazado" in capsys.readouterr().err


@pytest.mark.red
def test_contra_el_catalogo_real(tmp_path):
    """Medido el 2026-12-19: 1.342.543 bytes, 8.300 filas, 58 empresas, 1.203 Id.Turno."""
    ruta = a.descargar(tmp_path)
    r = a.leer(ruta)
    assert len(r["filas"]) >= 8300 and len(r["empresas"]) >= 58
    assert any(f["lugar"] == "Bº. LAS FLORES" for f in r["filas"])
    assert any(f["depto_destino"] == "BUENOS AIRES" for f in r["filas"])
    assert len({f["id_turno"] for f in r["filas"]}) < len(r["filas"])
    assert a.sello(ruta, r)["bytes"] == ruta.stat().st_size
