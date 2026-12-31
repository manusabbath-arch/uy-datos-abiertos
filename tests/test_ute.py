"""Tests de `uydatos.ute`: bandas horarias y costo de energía, sin red.

Los precios y los feriados salen de la fuente medida el 2026-12-31 (ver docs/2026-12-31-ute.md);
los esperados de acá se calculan a mano desde el pliego y la lista de UTE, no se leen del módulo.
"""

from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from uydatos import ute
from uydatos.errores import DatosInvalidos
from uydatos.ute import UteInvalido, banda, bandas, costo, leer_horas

CABECERA = "Fecha Hora;Energia Activa Entrante kWh;Tipo de medida;Energia Reactiva - Q1 kVArh;Tipo de medida"
FIXTURES = Path(__file__).parent / "fixtures"


# Viernes 13, sábado 14, domingo 15 y lunes 16 de febrero de 2026 (Carnaval): 1, 1, 1 y 2 kWh por hora.
# 96 horas seguidas, sin huecos: 120 kWh. Punta: solo el viernes 18 a 21 (4 kWh).
def _cuatro_dias() -> list[dict]:
    inicio = datetime(2026, 2, 13)
    valores = [1.0, 1.0, 1.0, 2.0]
    return [{"fecha_hora": inicio + timedelta(days=d, hours=h), "kwh": valores[d]} for d in range(4) for h in range(24)]


def _un_mes(anio: int, mes: int, kwh: float) -> list[dict]:
    inicio = datetime(anio, mes, 1)
    siguiente = datetime(anio + (mes == 12), mes % 12 + 1, 1)
    total = int((siguiente - inicio).total_seconds() // 3600)
    return [{"fecha_hora": inicio + timedelta(hours=h), "kwh": kwh} for h in range(total)]


def _csv(filas: list[str]) -> str:
    return "\n".join([CABECERA, *filas]) + "\n"


def _fila(momento: datetime, kwh: str) -> str:
    return f"{momento:%d-%m-%Y %H:%M:%S};{kwh};Real;0;Real"


class TestLeerHoras:
    def test_lee_el_csv_del_portal(self, tmp_path):
        ruta = tmp_path / "consumo.csv"
        filas = [_fila(datetime(2026, 2, 13, 0), "0,33"), _fila(datetime(2026, 2, 13, 1), "1,00")]
        ruta.write_text(_csv(filas), "utf-8")
        assert leer_horas(ruta) == [
            {"fecha_hora": datetime(2026, 2, 13, 0), "kwh": 0.33},
            {"fecha_hora": datetime(2026, 2, 13, 1), "kwh": 1.0},
        ]

    def test_ordena_por_hora(self, tmp_path):
        ruta = tmp_path / "consumo.csv"
        filas = [_fila(datetime(2026, 2, 13, 2), "1,00"), _fila(datetime(2026, 2, 13, 0), "2,00")]
        ruta.write_text(_csv(filas), "utf-8")
        assert [h["fecha_hora"].hour for h in leer_horas(ruta)] == [0, 2]

    def test_lee_bom_y_crlf(self, tmp_path):
        ruta = tmp_path / "consumo.csv"
        texto = _csv([_fila(datetime(2026, 2, 13, 0), "0,50")]).replace("\n", "\r\n")
        ruta.write_bytes(texto.encode("utf-8-sig"))
        assert leer_horas(ruta) == [{"fecha_hora": datetime(2026, 2, 13, 0), "kwh": 0.5}]

    def test_acepta_el_recorte_de_la_fuente(self):
        assert len(leer_horas(FIXTURES / "ute_consumo_recorte.csv")) == 48

    def test_rechaza_el_encabezado_cambiado(self, tmp_path):
        ruta = tmp_path / "consumo.csv"
        ruta.write_text("Fecha Hora;Consumo kWh\n13-02-2026 00:00:00;0,50\n", encoding="utf-8")
        with pytest.raises(UteInvalido, match="columnas inesperadas"):
            leer_horas(ruta)

    def test_rechaza_la_fila_con_columnas_de_mas_o_de_menos(self, tmp_path):
        ruta = tmp_path / "consumo.csv"
        ruta.write_text(_csv(["13-02-2026 00:00:00;0,50;Real;0"]), encoding="utf-8")
        with pytest.raises(UteInvalido, match="fila 2.*4 columnas"):
            leer_horas(ruta)

    @pytest.mark.parametrize(
        "fila,motivo",
        [
            ("31-02-2026 00:00:00;0,50;Real;0;Real", "fecha y hora ilegible"),
            ("13-02-2026 00:30:00;0,50;Real;0;Real", "no cae en la hora exacta"),
            ("13-02-2026 00:00:00;abc;Real;0;Real", "energía ilegible"),
            ("13-02-2026 00:00:00;-5;Real;0;Real", "energía negativa"),
            ("13-02-2026 00:00:00;NaN;Real;0;Real", "energía ilegible"),
            ("13-02-2026 00:00:00;1e400;Real;0;Real", "energía ilegible"),
            ("13-02-2026 00:00:00;1.234,5;Real;0;Real", "energía ilegible"),
        ],
    )
    def test_rechaza_la_fila_fuera_de_contrato(self, tmp_path, fila, motivo):
        ruta = tmp_path / "consumo.csv"
        ruta.write_text(_csv([fila]), encoding="utf-8")
        with pytest.raises(UteInvalido, match=f"fila 2.*{motivo}"):
            leer_horas(ruta)

    def test_rechaza_la_hora_repetida(self, tmp_path):
        ruta = tmp_path / "consumo.csv"
        fila = _fila(datetime(2026, 2, 13, 0), "0,50")
        ruta.write_text(_csv([fila, fila]), encoding="utf-8")
        with pytest.raises(UteInvalido, match="la hora 2026-02-13T00:00:00 ya estaba en la fila 2"):
            leer_horas(ruta)

    def test_rechaza_el_archivo_vacio(self, tmp_path):
        ruta = tmp_path / "consumo.csv"
        ruta.write_text("", encoding="utf-8")
        with pytest.raises(UteInvalido, match="archivo vacío"):
            leer_horas(ruta)

    def test_rechaza_el_archivo_sin_filas(self, tmp_path):
        ruta = tmp_path / "consumo.csv"
        ruta.write_text(CABECERA + "\n", encoding="utf-8")
        with pytest.raises(UteInvalido, match="sin filas de datos"):
            leer_horas(ruta)

    def test_el_archivo_que_no_esta_se_rechaza(self, tmp_path):
        with pytest.raises(UteInvalido, match="no está en el disco"):
            leer_horas(tmp_path / "no-existe.csv")


class TestBanda:
    @pytest.mark.parametrize(
        "hora,esperada",
        [
            (0, "valle"),
            (6, "valle"),
            (7, "llano"),
            (17, "llano"),
            (18, "punta"),
            (21, "punta"),
            (22, "llano"),
            (23, "llano"),
        ],
    )
    def test_un_dia_habil_con_punta_18(self, hora, esperada):
        assert banda(datetime(2026, 1, 5, hora), 18) == esperada  # lunes 5 de enero, no feriado

    @pytest.mark.parametrize(
        "inicio,punta,fuera",
        [(17, [17, 18, 19, 20], [16, 21]), (18, [18, 19, 20, 21], [17, 22]), (19, [19, 20, 21, 22], [18, 23])],
    )
    def test_las_tres_ventanas(self, inicio, punta, fuera):
        assert [banda(datetime(2026, 1, 5, h), inicio) for h in punta] == ["punta"] * 4
        assert [banda(datetime(2026, 1, 5, h), inicio) for h in fuera] == ["llano"] * len(fuera)

    def test_fin_de_semana_no_hay_punta(self):
        assert banda(datetime(2026, 1, 3, 18), 18) == "llano"  # sábado
        assert banda(datetime(2026, 1, 4, 18), 18) == "llano"  # domingo

    @pytest.mark.parametrize(
        "dia",
        [
            "2026-01-01",
            "2026-01-06",
            "2026-02-16",
            "2026-02-17",
            "2026-04-02",
            "2026-04-03",
            "2026-05-18",
            "2026-10-12",
            "2026-11-02",
        ],
    )
    def test_los_feriados_de_ute_no_tienen_punta(self, dia):
        assert banda(datetime.fromisoformat(f"{dia}T18:00:00"), 18) == "llano"

    def test_la_semana_de_turismo_de_ute_son_solo_jueves_y_viernes(self):
        # uydatos.feriados marca toda la semana (30/3 a 5/4); UTE publica solo el 2 y 3 de abril.
        assert banda(datetime(2026, 3, 31, 18), 18) == "punta"
        assert banda(datetime(2026, 4, 1, 18), 18) == "punta"
        assert banda(datetime(2026, 4, 2, 18), 18) == "llano"
        assert banda(datetime(2026, 4, 3, 18), 18) == "llano"

    def test_los_laborables_de_la_ley_tambien_quitan_la_punta(self):
        # 6/1, 18/5, 19/6, 12/10 y 2/11 son feriados laborables para la ley y UTE los incluye igual.
        for dia in ("2026-01-06", "2026-05-18", "2026-06-19", "2026-10-12", "2026-11-02"):
            assert banda(datetime.fromisoformat(f"{dia}T18:00:00"), 18) == "llano"

    def test_el_dia_siguiente_a_un_feriado_vuelve_la_punta(self):
        assert banda(datetime(2026, 5, 19, 18), 18) == "punta"
        assert banda(datetime(2026, 11, 3, 18), 18) == "punta"

    def test_rechaza_un_anio_sin_lista_medida(self):
        with pytest.raises(UteInvalido, match="2025.*feriados"):
            banda(datetime(2025, 12, 31, 18), 18)

    @pytest.mark.parametrize("inicio", [16, 20, "18", True])
    def test_rechaza_una_ventana_que_no_es_de_ute(self, inicio):
        with pytest.raises(ValueError, match="punta_inicio"):
            banda(datetime(2026, 1, 5, 18), inicio)

    def test_rechaza_una_hora_con_zona_horaria(self):
        from datetime import timezone

        with pytest.raises(ValueError, match="zona horaria"):
            banda(datetime(2026, 1, 5, 18, tzinfo=timezone.utc), 18)


class TestBandas:
    def test_totales_por_banda(self):
        assert bandas(_cuatro_dias(), 18) == {"punta": 4.0, "llano": 81.0, "valle": 35.0}

    def test_la_ventana_cambia_la_punta(self):
        horas = [{"fecha_hora": datetime(2026, 2, 13, h), "kwh": float(h + 1)} for h in range(24)]
        assert bandas(horas, 17)["punta"] == 78.0  # 18+19+20+21
        assert bandas(horas, 18)["punta"] == 82.0  # 19+20+21+22
        assert bandas(horas, 19)["punta"] == 86.0  # 20+21+22+23

    def test_rechaza_la_lista_vacia(self):
        with pytest.raises(UteInvalido, match="no hay horas"):
            bandas([], 18)

    def test_rechaza_la_hora_repetida(self):
        horas = _cuatro_dias()
        horas.append(dict(horas[0]))
        with pytest.raises(UteInvalido, match="repetida"):
            bandas(horas, 18)

    @pytest.mark.parametrize("kwh", [-1.0, float("nan"), float("inf")])
    def test_rechaza_un_kwh_imposible(self, kwh):
        with pytest.raises(UteInvalido, match="kwh"):
            bandas([{"fecha_hora": datetime(2026, 2, 13, 0), "kwh": kwh}], 18)

    def test_rechaza_una_hora_fuera_de_la_edicion(self):
        with pytest.raises(UteInvalido, match="2025-12-31"):
            bandas([{"fecha_hora": datetime(2025, 12, 31, 23), "kwh": 1.0}], 18)


class TestCosto:
    def test_trt(self):
        r = costo(_cuatro_dias(), "TRT", 18)
        assert r["tarifa"] == "TRT" and r["nombre"] == "Tarifa Residencial Triple Horario"
        assert r["edicion"] == "2026-01-01" and r["punta_inicio"] == 18
        assert (r["horas"], r["huecos"], r["completo"]) == (96, 0, True)
        assert (r["desde"], r["hasta"]) == (datetime(2026, 2, 13, 0), datetime(2026, 2, 16, 23))
        assert r["bandas_kwh"] == {"punta": 4.0, "llano": 81.0, "valle": 35.0}
        assert r["precios_sin_iva"] == {"punta": 12.034, "llano": 5.172, "valle": 2.443}
        # 4*12,034 + 81*5,172 + 35*2,443 = 552,573 sin IVA; con IVA 22 % sobre los 552,57 redondeados.
        assert r["costo_energia_sin_iva"] == 552.57
        assert r["costo_energia_con_iva"] == 674.14
        assert r["iva"] == 121.57
        assert (r["cargo_fijo_sin_iva"], r["cargo_potencia_sin_iva"]) == (488.0, 83.2)
        assert r["supuestos"] == []
        assert "no es una factura" in r["nota"]

    def test_trd(self):
        r = costo(_cuatro_dias(), "TRD", 18)
        assert r["nombre"] == "Tarifa Residencial Doble Horario"
        assert r["fuera_de_punta_kwh"] == 116.0
        assert r["precios_sin_iva"] == {"punta": 12.034, "fuera_de_punta": 4.771}
        # 4*12,034 + 116*4,771 = 601,572.
        assert r["costo_energia_sin_iva"] == 601.57
        assert r["costo_energia_con_iva"] == 733.92
        assert r["iva"] == 132.35

    def test_trs_por_mes_calendario(self):
        r = costo(_un_mes(2026, 2, 1.0), "TRS", 18)
        assert r["nombre"] == "Tarifa Residencial Simple"
        assert r["precios_sin_iva"] == {"bloque_1": 6.744, "bloque_2": 8.452, "bloque_3": 10.539}
        # 18 días hábiles (16 y 17 son Carnaval) por 4 horas de punta; 28 días por 7 horas de valle.
        assert r["bandas_kwh"] == {"punta": 72.0, "llano": 404.0, "valle": 196.0}
        # 672 kWh: 100*6,744 + 500*8,452 + 72*10,539 = 5.659,208.
        assert r["costo_energia_sin_iva"] == 5659.21
        assert r["costo_energia_con_iva"] == 6904.24
        assert r["iva"] == 1245.03
        assert r["supuestos"] and "mes calendario" in r["supuestos"][0]

    def test_trs_dos_meses_bloques_por_mes(self):
        r = costo(_un_mes(2026, 1, 1.0) + _un_mes(2026, 2, 1.0), "TRS", 18)
        # enero 744 kWh = 6.418,016; febrero 672 kWh = 5.659,208; total 12.077,224.
        assert r["costo_energia_sin_iva"] == 12077.22
        assert r["costo_energia_con_iva"] == 14734.21

    def test_trs_rechaza_un_mes_incompleto(self):
        with pytest.raises(UteInvalido, match="TRS.*2026-02"):
            costo(_cuatro_dias(), "TRS", 18)

    def test_huecos_se_informan_y_no_se_rellenan(self):
        horas = [h for h in _cuatro_dias() if h["fecha_hora"] != datetime(2026, 2, 13, 12)]
        r = costo(horas, "TRT", 18)
        assert (r["horas"], r["huecos"], r["completo"]) == (95, 1, False)
        assert r["bandas_kwh"] == {"punta": 4.0, "llano": 80.0, "valle": 35.0}
        assert r["costo_energia_sin_iva"] == 547.4

    def test_acepta_la_tarifa_en_minusculas(self):
        assert costo(_cuatro_dias(), "trt", 18)["tarifa"] == "TRT"

    def test_rechaza_una_tarifa_desconocida(self):
        with pytest.raises(ValueError, match="TRS, TRD, TRT"):
            costo(_cuatro_dias(), "TRX", 18)

    def test_rechaza_horas_antes_de_la_edicion(self):
        with pytest.raises(UteInvalido, match="2025-12-31"):
            costo([{"fecha_hora": datetime(2025, 12, 31, 23), "kwh": 1.0}], "TRT", 18)

    def test_rechaza_un_costo_no_representable(self):
        with pytest.raises(UteInvalido, match="costo"):
            costo([{"fecha_hora": datetime(2026, 2, 13, 0), "kwh": 1e308}], "TRT", 18)


class TestCLI:
    def _archivo(self, tmp_path) -> Path:
        ruta = tmp_path / "consumo.csv"
        filas = [_fila(h["fecha_hora"], str(h["kwh"]).replace(".", ",")) for h in _cuatro_dias()]
        ruta.write_text(_csv(filas), "utf-8")
        return ruta

    def test_texto_por_omision(self, tmp_path, capsys):
        assert ute.main(["costo", str(self._archivo(tmp_path)), "trt"]) == 0
        salida = capsys.readouterr().out
        assert "TRT" in salida and "Tarifa Residencial Triple Horario" in salida
        assert "punta 18" in salida and "552.57" in salida

    def test_json_con_tabla_y_sello(self, tmp_path, capsys):
        assert ute.main(["costo", str(self._archivo(tmp_path)), "TRT", "--formato", "json"]) == 0
        d = json.loads(capsys.readouterr().out)
        assert [c["nombre"] for c in d["columnas"]] == list(ute.COLUMNAS)
        assert d["filas"][0]["tarifa"] == "TRT" and d["filas"][0]["costo_energia_sin_iva"] == 552.57
        assert d["filas"][0]["desde"] == "2026-02-13T00:00:00"
        assert len(d["sello"]["sha256"]) == 64 and d["sello"]["transformacion"]

    def test_csv(self, tmp_path, capsys):
        assert ute.main(["costo", str(self._archivo(tmp_path)), "TRD", "--punta-inicio", "19", "--formato", "csv"]) == 0
        filas = list(csv.DictReader(io.StringIO(capsys.readouterr().out, newline="")))
        assert len(filas) == 1 and filas[0]["tarifa"] == "TRD" and filas[0]["punta_inicio"] == "19"

    def test_sello_aparte(self, tmp_path, capsys):
        aparte = tmp_path / "sello.json"
        args = ["costo", str(self._archivo(tmp_path)), "TRT", "--formato", "json", "--sello", str(aparte)]
        assert ute.main(args) == 0
        sello = json.loads(aparte.read_text(encoding="utf-8"))
        assert sello["sha256"] == ute.SHA256_PLIEGO and sello["filas"] == 96

    def test_ventana_invalida_sale_con_2(self, tmp_path, capsys):
        with pytest.raises(SystemExit) as e:
            ute.main(["costo", str(self._archivo(tmp_path)), "TRT", "--punta-inicio", "20"])
        assert e.value.code == 2

    def test_archivo_ilegible_sale_con_1(self, tmp_path, capsys):
        malo = tmp_path / "malo.csv"
        malo.write_text("no es el csv de UTE\n", encoding="utf-8")
        assert ute.main(["costo", str(malo), "TRT"]) == 1
        assert "error:" in capsys.readouterr().err


class TestRegistro:
    def test_declara_la_trampa_y_la_edicion(self):
        assert ute.REGISTRO["lector"] == "ute" and ute.REGISTRO["tipo"] == "offline"
        assert ute.REGISTRO["medido"] == "2026-12-31"
        assert "15" in ute.REGISTRO["trampa"]

    def test_los_feriados_de_ute_son_quince(self):
        assert len(ute.FERIADOS) == 15
        assert ute.FERIADOS[datetime(2026, 1, 6).date()] == "Día de Reyes"
        assert ute.FERIADOS[datetime(2026, 4, 2).date()] == "Semana de Turismo"
        assert datetime(2026, 4, 1).date() not in ute.FERIADOS

    def test_la_excepcion_es_del_paquete(self):
        assert issubclass(UteInvalido, DatosInvalidos)
