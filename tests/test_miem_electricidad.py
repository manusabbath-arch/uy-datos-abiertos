"""Tests del lector de generación eléctrica por fuente del BEN (MIEM), sin red salvo los marcados `red`.

`fixtures/miem_electricidad.csv` es el CSV real entero bajado el 2026-12-20: 2.581 bytes en latin-1, CRLF,
61 años de 1965 a 2025. Fija las trampas: `AÑO` en latin-1, celdas vacías de biomasa (desde 2000), eólica
(desde 2008) y solar (desde 2014) como `None`, y los tres recursos de datos con el mismo nombre.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from uydatos import catalogo, registro
from uydatos import miem_electricidad as m
from uydatos.errores import DatosInvalidos
from uydatos.miem_electricidad import MiemElectricidadInvalido

FIX = Path(__file__).parent / "fixtures" / "miem_electricidad.csv"
ENCABEZADO = "AÑO;EE_F;EE_B;EE_H;EE_Eo;EE_S;TOTAL"


def _csv(tmp_path: Path, *lineas: str, encabezado: str = ENCABEZADO) -> Path:
    ruta = tmp_path / "datos.csv"
    ruta.write_bytes(("\r\n".join([encabezado, *lineas]) + "\r\n").encode("latin-1"))
    return ruta


class TestLeer:
    def test_la_muestra_real_esta_en_latin1_y_trae_61_anios(self):
        crudo = FIX.read_bytes()
        assert "AÑO".encode("latin-1") in crudo
        with pytest.raises(UnicodeDecodeError):
            crudo.decode("utf-8")
        r = m.leer(FIX)
        assert len(r["filas"]) == 61
        assert [f["anio"] for f in r["filas"]] == list(range(1965, 2026))
        assert (r["desde"], r["hasta"]) == (1965, 2025)

    def test_1965_trae_none_en_biomasa_eolica_y_solar(self):
        fila = m.leer(FIX)["filas"][0]
        assert fila == {
            "anio": 1965,
            "fosil_gwh": 1104.651,
            "biomasa_gwh": None,
            "hidraulica_gwh": 610.465,
            "eolica_gwh": None,
            "solar_gwh": None,
            "total_gwh": 1715.116,
        }
        assert all(isinstance(fila[c], float) for c in ("fosil_gwh", "hidraulica_gwh", "total_gwh"))

    def test_los_anios_recientes_son_float_con_todos_los_datos(self):
        por_anio = {f["anio"]: f for f in m.leer(FIX)["filas"]}
        assert por_anio[2023] == {
            "anio": 2023,
            "fosil_gwh": 1020.6,
            "biomasa_gwh": 3083.284,
            "hidraulica_gwh": 3516.321,
            "eolica_gwh": 4764.819,
            "solar_gwh": 489.549,
            "total_gwh": 12874.573,
        }
        assert por_anio[2024]["hidraulica_gwh"] == 7331.382 and por_anio[2024]["fosil_gwh"] == 184.684
        assert por_anio[2025]["total_gwh"] == 15854.568
        assert all(isinstance(por_anio[2025][c], float) for c in m.NUMERICOS)

    def test_vacios_por_fuente_y_anio_de_arranque(self):
        r = m.leer(FIX)
        assert r["vacios"] == {
            "fosil_gwh": 0,
            "biomasa_gwh": 35,
            "hidraulica_gwh": 0,
            "eolica_gwh": 43,
            "solar_gwh": 49,
            "total_gwh": 0,
        }
        for campo, anio in (("biomasa_gwh", 2000), ("eolica_gwh", 2008), ("solar_gwh", 2014)):
            con_dato = [f["anio"] for f in r["filas"] if f[campo] is not None]
            assert con_dato[0] == anio
            assert all(f[campo] is None for f in r["filas"] if f["anio"] < anio)

    def test_un_vacio_no_se_convierte_en_cero(self, tmp_path):
        r = m.leer(_csv(tmp_path, "2020;1.5;;2.5;;;4.0"))
        fila = r["filas"][0]
        assert fila["biomasa_gwh"] is None and fila["eolica_gwh"] is None and fila["solar_gwh"] is None
        assert r["vacios"]["biomasa_gwh"] == 1

    def test_el_total_es_la_suma_de_las_fuentes_con_dato(self):
        for fila in m.leer(FIX)["filas"]:
            suma = sum(fila[c] for c in m.NUMERICOS[:-1] if fila[c] is not None)
            assert fila["total_gwh"] == pytest.approx(suma)

    def test_unidades_declaradas(self):
        r = m.leer(FIX)
        assert r["unidades"] == {c: "GWh" for c in m.NUMERICOS}

    def test_filtro_opcional_por_rango_de_anios(self):
        assert [f["anio"] for f in m.leer(FIX, 2020, 2025)["filas"]] == list(range(2020, 2026))
        assert [f["anio"] for f in m.leer(FIX, desde=2024)["filas"]] == [2024, 2025]
        assert [f["anio"] for f in m.leer(FIX, hasta=1965)["filas"]] == [1965]
        assert m.leer(FIX, 2020, 2020)["vacios"]["biomasa_gwh"] == 0

    def test_rango_al_reves_o_vacio_se_rechaza(self):
        with pytest.raises(MiemElectricidadInvalido, match="al revés"):
            m.leer(FIX, 2025, 2020)
        with pytest.raises(MiemElectricidadInvalido, match="sin filas"):
            m.leer(FIX, 2050, 2060)

    @pytest.mark.parametrize("valor", ["2020", 2020.0, True])
    def test_un_limite_que_no_es_entero_se_rechaza(self, valor):
        with pytest.raises(MiemElectricidadInvalido, match="año entero"):
            m.leer(FIX, desde=valor)

    def test_una_linea_sin_anio_se_saltea_y_se_cuenta(self, tmp_path):
        r = m.leer(_csv(tmp_path, "2020;1.5;;2.5;;;4.0", ";1;2;3;4;5;6"))
        assert len(r["filas"]) == 1 and r["sin_anio"] == 1

    def test_resumen(self):
        s = m.resumen(m.leer(FIX))
        assert (s["filas"], s["desde"], s["hasta"]) == (61, 1965, 2025)
        assert s["vacios"]["solar_gwh"] == 49
        assert s["extremos"]["total_gwh"] == {"min": 1715.116, "max": 17204.27}
        assert s["extremos"]["fosil_gwh"]["min"] == 6.604
        with pytest.raises(MiemElectricidadInvalido):
            m.resumen({"filas": []})


class TestRechazos:
    @pytest.mark.parametrize(
        "linea,motivo",
        [
            ("20A0;1;;2;;;3", "año ilegible"),
            ("65;1;;2;;;3", "año ilegible"),
            ("1800;1;;2;;;3", "fuera de rango"),
            ("2020;1,5;;2;;;3", "no numérico"),
            ("2020;-1;;2;;;3", "no numérico"),
            ("2020;nan;;2;;;3", "no numérico"),
            ("2020;1;;2;;;1000001", "fuera de rango"),
            ("2020;1;;2;;", "columnas"),
            ("2020;1;;2;;;3;4", "columnas"),
        ],
    )
    def test_rechaza_lo_que_cambia_el_dominio(self, tmp_path, linea, motivo):
        with pytest.raises(MiemElectricidadInvalido, match=motivo):
            m.leer(_csv(tmp_path, linea))

    def test_un_anio_repetido(self, tmp_path):
        with pytest.raises(MiemElectricidadInvalido, match="duplicado"):
            m.leer(_csv(tmp_path, "2020;1;;2;;;3", "2020;4;;5;;;9"))

    def test_columnas_distintas_incluido_el_encabezado_en_utf8(self, tmp_path):
        with pytest.raises(MiemElectricidadInvalido, match="columnas inesperadas"):
            m.leer(_csv(tmp_path, "2020;1;;2;;;3", encabezado=ENCABEZADO + ";x"))
        utf8 = tmp_path / "utf8.csv"
        utf8.write_bytes((ENCABEZADO + "\r\n2020;1;;2;;;3\r\n").encode("utf-8"))
        with pytest.raises(MiemElectricidadInvalido, match="columnas inesperadas"):
            m.leer(utf8)

    def test_archivo_vacio_sin_filas_ausente(self, tmp_path):
        vacio = tmp_path / "v.csv"
        vacio.write_bytes(b"")
        with pytest.raises(MiemElectricidadInvalido, match="archivo vacío"):
            m.leer(vacio)
        with pytest.raises(MiemElectricidadInvalido, match="sin filas"):
            m.leer(_csv(tmp_path))
        with pytest.raises(MiemElectricidadInvalido, match="no está en el disco"):
            m.leer(tmp_path / "nada.csv")

    def test_hereda_de_datos_invalidos(self):
        assert issubclass(MiemElectricidadInvalido, DatosInvalidos)


class TestRecursos:
    def _paquete(self, monkeypatch, lista):
        monkeypatch.setattr(catalogo, "recursos", lambda *x, **k: lista)

    def _r(self, nombre=m.NOMBRE_RECURSO, formato="CSV", url="https://x.uy/a.csv"):
        return {"nombre": nombre, "formato": formato, "url": url, "modificado": "2026-07-31"}

    def test_elige_el_csv_entre_recursos_con_el_mismo_nombre(self, monkeypatch):
        self._paquete(
            monkeypatch,
            [
                self._r(formato="XLSX", url="https://x.uy/a.xlsx"),
                self._r(formato="XML", url="https://x.uy/a.xml"),
                self._r(url="https://x.uy/a.csv"),
            ],
        )
        assert m.recursos_vigentes()["url"] == "https://x.uy/a.csv"

    def test_un_recurso_con_el_mismo_nombre_pero_otro_formato_no_cuenta(self, monkeypatch):
        json_ = self._r(formato="JSON", url="https://x.uy/a.json")
        self._paquete(monkeypatch, [json_])
        with pytest.raises(MiemElectricidadInvalido, match="no se encontró"):
            m.recursos_vigentes()

    def test_falta_o_se_repite(self, monkeypatch):
        self._paquete(monkeypatch, [self._r(nombre="Otro")])
        with pytest.raises(MiemElectricidadInvalido, match="no se encontró"):
            m.recursos_vigentes()
        self._paquete(monkeypatch, [self._r(), self._r(url="https://x.uy/b.csv")])
        with pytest.raises(MiemElectricidadInvalido, match="más de un recurso"):
            m.recursos_vigentes()

    def test_descargar_usa_la_url_del_catalogo(self, monkeypatch, tmp_path):
        self._paquete(monkeypatch, [self._r()])
        pedidas = []
        monkeypatch.setattr(m.red, "bajar", lambda url, destino, **k: pedidas.append((url, destino.name)) or destino)
        ruta = m.descargar(tmp_path)
        assert pedidas == [("https://x.uy/a.csv", "miem_electricidad.csv")]
        assert ruta == tmp_path / "miem_electricidad.csv"

    def test_el_sello_dice_de_donde_sale(self):
        s = m.sello(FIX, 61, url="https://x.uy/a.csv")
        assert "MIEM" in s["fuente"]
        assert s["sha256"] == hashlib.sha256(FIX.read_bytes()).hexdigest()
        assert (s["filas"], s["bytes"], s["url"]) == (61, 2581, "https://x.uy/a.csv")

    def test_verificar_fuente_devuelve_la_forma(self, monkeypatch, tmp_path):
        monkeypatch.setattr(m, "descargar", lambda d: FIX)
        r = m.verificar_fuente(tmp_path)
        assert r["ruta"] == FIX and r["filas"] == 61 and r["columnas"][0] == "anio"


def test_se_declara_en_el_registro():
    declarado = registro.descubrir()["miem_electricidad"]
    assert declarado["fuente"] is m.REGISTRO
    assert declarado["fuente"]["recurso"] == m.NOMBRE_ARCHIVO
    assert declarado["verificar"] is m.verificar_fuente


def test_cli(capsys):
    assert m.main(["resumen", str(FIX)]) == 0
    out = capsys.readouterr().out
    assert "61 filas de 1965 a 2025" in out and "biomasa_gwh=35" in out
    assert m.main(["resumen", str(FIX), "2023", "2025"]) == 0
    assert "3 filas de 2023 a 2025" in capsys.readouterr().out
    assert m.main(["resumen", str(FIX), "2025", "2020"]) == 1
    assert "al revés" in capsys.readouterr().err


@pytest.mark.red
def test_contra_el_catalogo_real(tmp_path):
    """Medido el 2026-12-20: 2.581 bytes, 61 filas, 1965 a 2025, 35/43/49 vacíos."""
    ruta = m.descargar(tmp_path)
    assert ruta.stat().st_size == 2581
    r = m.leer(ruta)
    assert len(r["filas"]) >= 61 and (r["desde"], r["hasta"]) >= (1965, 2025)
    assert r["vacios"]["biomasa_gwh"] >= 35 and r["vacios"]["eolica_gwh"] >= 43 and r["vacios"]["solar_gwh"] >= 49
    assert r["filas"][0]["biomasa_gwh"] is None
