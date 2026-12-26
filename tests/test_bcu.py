"""Tests del lector de cotizaciones del BCU (`uydatos.bcu`).

Fijan las trampas que el docstring de `uydatos.bcu` declara:

- **`TestRespuestaMala`**: una respuesta con `status 0` o `codigoerror` distinto de 0 **igual
  se guarda** en `crudo/`. El lector la rechaza en vez de devolver una serie vacia que se lea
  como "no hubo cotizacion".
- **`TestUnaMonedaPorArchivo`**: un crudo que mezcla dos monedas, o que no es la moneda que
  se pidio, se rechaza. La UI (9800) leida como dolar daria un IVA absurdo sin error.
- **`TestDiaSinPublicacion`**: fines de semana y feriados no vienen. Que cotizacion le toca a
  un dia sin publicacion es una **decision explicita** (`hacia_atras=True`, el ultimo dia
  habil previo), nunca un hueco que se rellena en silencio.
- **`TestPromedioMensual`**: el promedio del mes declara cuantos dias lo forman; el mes en
  curso viene parcial y no puede pasar por un mes completo.
- **`TestFixtures`**: los tests leen archivos de `tmp_path`, no la red.
"""

from __future__ import annotations

import shutil
from datetime import date, timedelta
from pathlib import Path

import pytest

from uydatos.bcu import (
    MONEDAS,
    BcuInvalido,
    _meses,
    a_pesos_de,
    cotizacion_del_dia,
    descargar,
    leer_crudo,
    leer_serie,
    promedio_mensual,
)


def _xml(datos: list[tuple[str, int, float]], status: int = 1, codigo: int = 0) -> str:
    filas = "".join(
        f'<datoscotizaciones.dato xmlns="Cotiza"><Fecha>{f}</Fecha><Moneda>{m}</Moneda>'
        f"<Nombre>X</Nombre><CodigoISO>X</CodigoISO><Emisor>X</Emisor>"
        f"<TCC>{v:.6f}</TCC><TCV>{v:.6f}</TCV><ArbAct>1</ArbAct><FormaArbitrar>0</FormaArbitrar>"
        f"</datoscotizaciones.dato>"
        for f, m, v in datos
    )
    return (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<SOAP-ENV:Envelope xmlns:SOAP-ENV="http://schemas.xmlsoap.org/soap/envelope/"><SOAP-ENV:Body>'
        '<wsbcucotizaciones.ExecuteResponse xmlns="Cotiza"><Salida xmlns="Cotiza">'
        f"<respuestastatus><status>{status}</status><codigoerror>{codigo}</codigoerror><mensaje/></respuestastatus>"
        f"<datoscotizaciones>{filas}</datoscotizaciones>"
        "</Salida></wsbcucotizaciones.ExecuteResponse></SOAP-ENV:Body></SOAP-ENV:Envelope>"
    )


def _archivo(tmp_path: Path, nombre: str, contenido: str) -> Path:
    p = tmp_path / nombre
    p.write_text(contenido, encoding="utf-8")
    return p


class TestRespuestaMala:
    def test_status_cero_se_rechaza(self, tmp_path):
        p = _archivo(tmp_path, "2225_2026-01.xml", _xml([], status=0, codigo=104))
        with pytest.raises(BcuInvalido, match="104"):
            leer_crudo(p, moneda=2225)

    def test_respuesta_buena_sin_datos_se_rechaza(self, tmp_path):
        """Un mes sin un solo dia no es un mes sin cotizacion: es una respuesta inservible."""
        p = _archivo(tmp_path, "2225_2026-01.xml", _xml([]))
        with pytest.raises(BcuInvalido, match="sin datos"):
            leer_crudo(p, moneda=2225)


class TestUnaMonedaPorArchivo:
    def test_otra_moneda_se_rechaza(self, tmp_path):
        p = _archivo(tmp_path, "2225_2026-01.xml", _xml([("2026-01-02", 9800, 6.3)]))
        with pytest.raises(BcuInvalido, match="9800"):
            leer_crudo(p, moneda=2225)

    def test_dos_monedas_en_un_archivo_se_rechaza(self, tmp_path):
        p = _archivo(tmp_path, "501_2026-01.xml", _xml([("2026-01-02", 501, 0.03), ("2026-01-02", 500, 0.03)]))
        with pytest.raises(BcuInvalido):
            leer_crudo(p, moneda=501)

    def test_dia_repetido_se_rechaza(self, tmp_path):
        p = _archivo(tmp_path, "501_2026-01.xml", _xml([("2026-01-02", 501, 0.03), ("2026-01-02", 501, 0.04)]))
        with pytest.raises(BcuInvalido, match="repetid"):
            leer_crudo(p, moneda=501)

    def test_las_monedas_declaradas(self):
        assert MONEDAS[2225].startswith("DLS")
        assert "INDEXADA" in MONEDAS[9800]
        assert "ARG" in MONEDAS[501]
        assert MONEDAS[1001] == "REAL BILLETE"


class TestDiaSinPublicacion:
    def _serie(self, tmp_path):
        p = _archivo(
            tmp_path,
            "2225_2026-01.xml",
            _xml([("2026-01-02", 2225, 40.0), ("2026-01-05", 2225, 41.0)]),
        )
        return leer_crudo(p, moneda=2225)

    def test_dia_publicado(self, tmp_path):
        assert cotizacion_del_dia(self._serie(tmp_path), date(2026, 1, 5)) == 41.0

    def test_sabado_sin_decision_es_none(self, tmp_path):
        assert cotizacion_del_dia(self._serie(tmp_path), date(2026, 1, 3)) is None

    def test_sabado_hacia_atras_toma_el_viernes(self, tmp_path):
        assert cotizacion_del_dia(self._serie(tmp_path), date(2026, 1, 3), hacia_atras=True) == 40.0

    def test_antes_del_primer_dato_es_none_aun_hacia_atras(self, tmp_path):
        assert cotizacion_del_dia(self._serie(tmp_path), date(2026, 1, 1), hacia_atras=True) is None

    def test_hacia_atras_no_salta_mas_de_una_semana(self, tmp_path):
        """Un hueco de un mes no es un fin de semana: rellenarlo esconde un crudo que falta."""
        assert cotizacion_del_dia(self._serie(tmp_path), date(2026, 2, 20), hacia_atras=True) is None

    def test_hacia_atras_el_borde_es_exacto(self):
        """Siete días atrás todavía vale; ocho ya no. Los dos lados del borde.

        El borde va fijo y no con `MAX_DIAS_ATRAS`: si la constante bajara, el test tiene que fallar."""
        serie = {date(2026, 1, 2): 40.0}
        tope = date(2026, 1, 2) + timedelta(days=7)
        assert cotizacion_del_dia(serie, tope, hacia_atras=True) == 40.0
        assert cotizacion_del_dia(serie, tope + timedelta(days=1), hacia_atras=True) is None


class TestPromedioMensual:
    def test_promedio_declara_los_dias(self, tmp_path):
        p = _archivo(
            tmp_path,
            "2225_2026-01.xml",
            _xml([("2026-01-02", 2225, 40.0), ("2026-01-05", 2225, 42.0)]),
        )
        meses = promedio_mensual(leer_crudo(p, moneda=2225))
        assert meses == [{"mes": "2026-01", "promedio": 41.0, "dias": 2}]


class TestFixtures:
    def test_leer_serie_no_mezcla_monedas_por_nombre_de_archivo(self, tmp_path):
        _archivo(tmp_path, "2225_2026-01.xml", _xml([("2026-01-02", 2225, 40.0)]))
        _archivo(tmp_path, "9800_2026-01.xml", _xml([("2026-01-02", 9800, 6.3)]))
        assert leer_serie(tmp_path, moneda=9800) == {date(2026, 1, 2): 6.3}


class TestUnidadReajustable:
    """9900 con la respuesta real del 09/12/2026 (noviembre): un valor por mes, todos los dias."""

    def test_vale_lo_mismo_los_treinta_dias_de_noviembre_fines_de_semana_incluidos(self, tmp_path):
        shutil.copy(Path(__file__).parent / "fixtures" / "bcu_9900_2026-11.xml", tmp_path / "9900_2026-11.xml")
        serie = leer_serie(tmp_path, moneda=9900)
        assert len(serie) == 30 and set(serie.values()) == {1948.97}
        assert date(2026, 11, 28) in serie  # un sabado: el dolar no lo trae

    def test_esta_declarada_como_unidad_reajustable(self):
        assert MONEDAS[9900] == "UNIDAD REAJUSTAB"

    def test_leida_como_unidad_indexada_se_rechaza(self, tmp_path):
        p = tmp_path / "9800_2026-11.xml"
        shutil.copy(Path(__file__).parent / "fixtures" / "bcu_9900_2026-11.xml", p)
        with pytest.raises(BcuInvalido, match="9900"):
            leer_crudo(p, 9800)


class TestPesosConstantes:
    def test_lleva_cada_mes_a_los_pesos_del_mes_base(self):
        ui = {"2025-01": 6.0, "2026-01": 6.3}
        assert a_pesos_de({"2025-01": 100.0, "2026-01": 100.0}, "2026-01", ui=ui) == {
            "2025-01": pytest.approx(105.0),
            "2026-01": pytest.approx(100.0),
        }

    def test_mes_sin_ui_se_rechaza_en_vez_de_quedar_nominal(self):
        with pytest.raises(BcuInvalido, match="2021-12"):
            a_pesos_de({"2021-12": 100.0}, "2026-01", ui={"2026-01": 6.3})


def _xml_con_texto(fecha: str, tcc: str, tcv: str) -> str:
    """Una respuesta buena con el texto crudo de Fecha, TCC y TCV, sin pasar por float."""
    base = _xml([("2026-01-02", 2225, 40.0)])
    return (
        base.replace("<Fecha>2026-01-02</Fecha>", f"<Fecha>{fecha}</Fecha>")
        .replace("<TCC>40.000000</TCC>", f"<TCC>{tcc}</TCC>")
        .replace("<TCV>40.000000</TCV>", f"<TCV>{tcv}</TCV>")
    )


class TestContratoNumerico:
    """E5a/E5b de la campaña de propiedades y el contrato numérico del PR #15: todo rechazo de un
    archivo es `BcuInvalido` (lo que la caché del MCP borra), nunca un ValueError pelado ni una
    cotización imposible aceptada."""

    @pytest.mark.parametrize("fecha", ["2026-13-01", "02/01/2026", ""])
    def test_e5a_fecha_ilegible_es_bcu_invalido(self, tmp_path, fecha):
        p = _archivo(tmp_path, "2225_2026-01.xml", _xml_con_texto(fecha, "40.5", "40.5"))
        with pytest.raises(BcuInvalido, match="Fecha ilegible"):
            leer_crudo(p, moneda=2225)

    @pytest.mark.parametrize("valor", ["", "abc", "40,5"])
    def test_e5b_cotizacion_no_numerica_es_bcu_invalido(self, tmp_path, valor):
        p = _archivo(tmp_path, "2225_2026-01.xml", _xml_con_texto("2026-01-02", valor, valor))
        with pytest.raises(BcuInvalido, match="no numérica"):
            leer_crudo(p, moneda=2225)

    @pytest.mark.parametrize("valor", ["inf", "-inf", "nan", "0", "0.0", "-1"])
    def test_cotizacion_no_finita_o_no_positiva_es_bcu_invalido(self, tmp_path, valor):
        p = _archivo(tmp_path, "2225_2026-01.xml", _xml_con_texto("2026-01-02", valor, valor))
        with pytest.raises(BcuInvalido, match="no finita o no positiva"):
            leer_crudo(p, moneda=2225)

    def test_control_positivo_cotizacion_valida(self, tmp_path):
        p = _archivo(tmp_path, "2225_2026-01.xml", _xml_con_texto("2026-01-02", "40.5", "40.5"))
        assert leer_crudo(p, moneda=2225) == {date(2026, 1, 2): 40.5}

    @pytest.mark.parametrize("valor", ["inf", "0", "-1", "nan"])
    @pytest.mark.parametrize("operando", ["TCC", "TCV"])
    def test_cotizacion_invalida_en_un_solo_operando(self, tmp_path, valor, operando):
        tcc, tcv = (valor, "40.5") if operando == "TCC" else ("40.5", valor)
        p = _archivo(tmp_path, "2225_2026-01.xml", _xml_con_texto("2026-01-02", tcc, tcv))
        # La desigualdad por sí sola también rechaza estos pares, pero por otra causa.
        with pytest.raises(BcuInvalido, match="no finita o no positiva"):
            leer_crudo(p, moneda=2225)

    def test_cotizaciones_validas_distintas_se_rechazan_por_desigualdad(self, tmp_path):
        p = _archivo(tmp_path, "2225_2026-01.xml", _xml_con_texto("2026-01-02", "40.5", "41.25"))
        with pytest.raises(BcuInvalido, match=r"TCC .* != TCV"):
            leer_crudo(p, moneda=2225)

    def test_cotizaciones_validas_equivalentes_devuelven_una_serie(self, tmp_path):
        p = _archivo(tmp_path, "2225_2026-01.xml", _xml_con_texto("2026-01-02", "40.50", "4.05e1"))
        assert leer_crudo(p, moneda=2225) == {date(2026, 1, 2): 40.5}


class TestMeses:
    """`_meses` arma los intervalos que pide `descargar`: un mes corrido baja datos ajenos o salta uno."""

    def test_un_solo_mes_va_del_primero_al_ultimo_dia(self):
        assert _meses("2024-02", "2024-02") == [(date(2024, 2, 1), date(2024, 2, 29))]

    def test_cruza_diciembre_sin_saltar_ni_repetir(self):
        assert _meses("2025-11", "2026-02") == [
            (date(2025, 11, 1), date(2025, 11, 30)),
            (date(2025, 12, 1), date(2025, 12, 31)),
            (date(2026, 1, 1), date(2026, 1, 31)),
            (date(2026, 2, 1), date(2026, 2, 28)),
        ]

    def test_desde_posterior_a_hasta_no_da_meses(self):
        assert _meses("2026-03", "2026-02") == []


class TestDescargar:
    """Una respuesta de error se guardaba, y como el archivo ya existía nunca se volvía a pedir."""

    BUENA = _xml_con_texto("2026-01-02", "40.5", "40.5").encode("utf-8")

    def _servidor(self, monkeypatch, *cuerpos):
        pendientes = list(cuerpos)
        monkeypatch.setattr("uydatos.red.pedir", lambda *a, **k: pendientes.pop(0))
        return pendientes

    @pytest.mark.parametrize("mala", [b"<html>mantenimiento</html>", b"no es xml", b""])
    def test_una_respuesta_mala_no_se_guarda_y_se_puede_reintentar(self, tmp_path, monkeypatch, mala):
        pendientes = self._servidor(monkeypatch, mala, self.BUENA)
        with pytest.raises(BcuInvalido, match="2225_2026-01.xml"):
            descargar(2225, "2026-01", "2026-01", tmp_path)
        assert list(tmp_path.iterdir()) == []
        (p,) = descargar(2225, "2026-01", "2026-01", tmp_path)
        assert not pendientes and p.read_bytes() == self.BUENA

    def test_un_mes_malo_conserva_los_anteriores(self, tmp_path, monkeypatch):
        self._servidor(monkeypatch, self.BUENA, b"no es xml")
        with pytest.raises(BcuInvalido, match="2026-02"):
            descargar(2225, "2026-01", "2026-02", tmp_path)
        assert [p.name for p in tmp_path.iterdir()] == ["2225_2026-01.xml"]

    def test_no_pisa_un_archivo_que_ya_existe(self, tmp_path, monkeypatch):
        self._servidor(monkeypatch)
        (tmp_path / "2225_2026-01.xml").write_bytes(b"lo que habia")
        assert descargar(2225, "2026-01", "2026-01", tmp_path) == []
        assert (tmp_path / "2225_2026-01.xml").read_bytes() == b"lo que habia"

    @pytest.mark.parametrize(
        "desde, hasta",
        [
            ("2026-13", "2026-13"),
            ("2026-00", "2026-01"),
            ("enero", "2026-01"),
            ("2026-03", "2026-02"),
            ("0000-01", "0000-02"),
            ("2026-01", "9999-12"),
        ],
    )
    def test_un_rango_imposible_se_rechaza_sin_salir_a_la_red(self, tmp_path, monkeypatch, desde, hasta):
        self._servidor(monkeypatch)
        with pytest.raises(BcuInvalido, match="AAAA-MM|posterior"):
            descargar(2225, desde, hasta, tmp_path)
