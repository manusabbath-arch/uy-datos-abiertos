"""Tests del lector de residuos retirados por playa (Intendencia de Montevideo), sin red salvo `red`.

`fixtures/residuos_playas_recorte.csv` son filas reales bajadas el 2026-12-18: todo noviembre de 2026,
los tres meses alrededor de cada (mes, playa) repetido, el mes sin sector de Honda, Capurro y Del Gas
en los dos sectores, el máximo (127.138 kg) y los meses más viejos (2023-01). El metadato es el TXT entero.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from uydatos import catalogo, registro
from uydatos import residuos_playas_im as rp
from uydatos.errores import DatosInvalidos
from uydatos.playas_montevideo import clave_playa
from uydatos.residuos_playas_im import ResiduosInvalido

FIX = Path(__file__).parent / "fixtures"
DATOS = FIX / "residuos_playas_recorte.csv"
ENC = "fecha,playa,sector,kg_retirados"


def _csv(tmp_path: Path, *lineas: str, encabezado: str = ENC) -> Path:
    ruta = tmp_path / "datos.csv"
    ruta.write_text("\n".join([encabezado, *lineas]) + "\n", encoding="utf-8")
    return ruta


def _kg(leido, mes, playa):
    return [x["kg"] for x in leido["filas"] if x["mes"] == mes and x["playa"] == playa]


class TestLeer:
    def test_la_muestra_real_sale_ordenada_y_tipada(self):
        r = rp.leer(DATOS)
        meses = [x["mes"] for x in r["filas"]]
        assert meses == sorted(meses) and isinstance(meses[0], date)
        assert r["desde"] == date(2023, 1, 1) and r["hasta"] == date(2026, 11, 1)
        x = next(f for f in r["filas"] if f["playa"] == "PLAYA BRAVA" and f["mes"] == date(2026, 11, 1))
        assert x["kg"] == 4008 and x["sector"] == "Este" and x["clave"] == "brava"

    def test_buceo_2026_10_descarta_la_copia_de_septiembre(self):
        r = rp.leer(DATOS)
        assert _kg(r, date(2026, 10, 1), "PLAYA BUCEO") == [39645]
        assert [d["kg"] for d in r["descartadas"] if d["playa"] == "PLAYA BUCEO" and d["mes"] == date(2026, 10, 1)] == [
            38299
        ]
        assert _kg(r, date(2026, 9, 1), "PLAYA BUCEO") == [38299]  # septiembre queda intacto

    def test_ramirez_2025_03_descarta_la_copia_de_febrero(self):
        r = rp.leer(DATOS)
        assert _kg(r, date(2025, 3, 1), "PLAYA RAMIREZ") == [29243]
        assert _kg(r, date(2025, 2, 1), "PLAYA RAMIREZ") == [38329]

    def test_buceo_2025_03_descarta_el_cero(self):
        r = rp.leer(DATOS)
        assert _kg(r, date(2025, 3, 1), "PLAYA BUCEO") == [7196]
        assert [d["kg"] for d in r["descartadas"] if d["playa"] == "PLAYA BUCEO" and d["mes"] == date(2025, 3, 1)] == [
            0
        ]

    def test_no_se_suma_nunca(self):
        r = rp.leer(DATOS)
        assert 38299 + 39645 not in {x["kg"] for x in r["filas"]}
        assert len(r["descartadas"]) == 3

    def test_una_fila_por_mes_y_playa(self):
        filas = rp.leer(DATOS)["filas"]
        assert len({(x["mes"], x["playa"]) for x in filas}) == len(filas)

    def test_honda_2025_02_sin_sector_es_none(self):
        x = next(f for f in rp.leer(DATOS)["filas"] if f["playa"] == "PLAYA HONDA" and f["mes"] == date(2025, 2, 1))
        assert x["sector"] is None and x["kg"] == 10791

    def test_el_sector_va_por_fila_y_no_por_playa(self):
        sectores = {x["sector"] for x in rp.leer(DATOS)["filas"] if x["playa"] in ("PLAYA CAPURRO", "PLAYA DEL GAS")}
        assert {"Este", "Oeste"} <= sectores

    def test_el_maximo_real_no_se_rechaza(self):
        assert rp.resumen(rp.leer(DATOS))["max_kg"] == 127138

    def test_un_repetido_sin_regla_se_rechaza(self, tmp_path):
        with pytest.raises(ResiduosInvalido, match="sin regla"):
            rp.leer(_csv(tmp_path, "2026-01,PLAYA X,Este,100", "2026-01,PLAYA X,Este,200"))

    def test_un_repetido_con_el_cero_y_un_valor_se_decide(self, tmp_path):
        r = rp.leer(_csv(tmp_path, "2026-01,PLAYA X,Este,0", "2026-01,PLAYA X,Este,200"))
        assert [x["kg"] for x in r["filas"]] == [200]

    def test_dos_valores_iguales_al_mes_anterior_no_se_deciden_por_la_regla(self, tmp_path):
        with pytest.raises(ResiduosInvalido, match="sin regla"):
            rp.leer(_csv(tmp_path, "2025-12,PLAYA X,Este,50", "2026-01,PLAYA X,Este,50", "2026-01,PLAYA X,Este,50"))

    def test_el_mes_anterior_cruza_el_cambio_de_anio(self, tmp_path):
        r = rp.leer(_csv(tmp_path, "2025-12,PLAYA X,Este,500", "2026-01,PLAYA X,Este,500", "2026-01,PLAYA X,Este,700"))
        assert _kg(r, date(2026, 1, 1), "PLAYA X") == [700]

    @pytest.mark.parametrize(
        "linea,motivo",
        [
            ("26-11,PLAYA X,Este,5", "mes ilegible"),
            ("2026-13,PLAYA X,Este,5", "mes imposible"),
            ("2026-11,,Este,5", "sin playa"),
            ("2026-11,PLAYA X,Norte,5", "sector desconocido"),
            ("2026-11,PLAYA X,Este,5.5", "kg no entero"),
            ("2026-11,PLAYA X,Este,-5", "kg no entero"),
            ("2026-11,PLAYA X,Este,", "kg no entero"),
            (f"2026-11,PLAYA X,Este,{rp.KG_MAXIMO + 1}", "fuera de rango"),
            ("2026-11,PLAYA X,Este", "columnas, se esperaban 4"),
        ],
    )
    def test_rechaza_lo_que_cambia_el_dominio(self, tmp_path, linea, motivo):
        with pytest.raises(ResiduosInvalido, match=motivo):
            rp.leer(_csv(tmp_path, linea))

    def test_columnas_distintas_vacio_y_ausente(self, tmp_path):
        with pytest.raises(ResiduosInvalido, match="columnas inesperadas"):
            rp.leer(_csv(tmp_path, "2026-11,PLAYA X,Este,5", encabezado=ENC + ",x"))
        with pytest.raises(ResiduosInvalido, match="sin filas"):
            rp.leer(_csv(tmp_path))
        with pytest.raises(ResiduosInvalido, match="no está en el disco"):
            rp.leer(tmp_path / "nada.csv")

    def test_linea_sin_mes_se_saltea_y_se_cuenta(self, tmp_path):
        r = rp.leer(_csv(tmp_path, "2026-11,PLAYA X,Este,5", ",,,"))
        assert len(r["filas"]) == 1 and r["sin_mes"] == 1

    def test_hereda_de_datos_invalidos(self):
        assert issubclass(ResiduosInvalido, DatosInvalidos)


class TestUnirConElAgua:
    def test_diecisiete_coinciden_por_clave(self):
        assert rp.clave_agua("PLAYA RAMIREZ") == clave_playa("Ramirez") == "ramirez"
        assert rp.clave_agua("PLAYA DE LOS INGLESES") == clave_playa("De Los Ingleses")

    def test_las_dos_iguales_con_otro_nombre(self):
        assert rp.clave_agua("PLAYA DEL NACIONAL") == clave_playa("Del Nacional (o Frigonal)")
        assert rp.clave_agua("PLAYA LA ZABALA") == clave_playa("Zabala")

    def test_los_probables_solo_con_pedido_explicito(self):
        assert rp.clave_agua("PLAYA PUERTITO DEL BUCEO") is None
        assert rp.clave_agua("PLAYA PUERTITO DEL BUCEO", probables=True) == clave_playa("Puerto Del Buceo")
        assert rp.clave_agua("PUNTA YEGUAS (GRANDE Y CHICA)", probables=True) == clave_playa("Punta Yeguas")

    @pytest.mark.parametrize(
        "playa", ["PLAYA CAPURRO", "PLAYA DEL GAS", "PLAYA LA ESTACADA", "SECTOR EXPLANADA (EJIDO/MINAS)"]
    )
    def test_sin_punto_de_agua_da_none_aun_con_probables(self, playa):
        assert rp.clave_agua(playa, probables=True) is None

    def test_la_tabla_no_se_pisa_a_si_misma(self):
        grupos = [set(rp.IGUALES), set(rp.PROBABLES), set(rp.SIN_PUNTO_DE_AGUA)]
        assert sum(len(g) for g in grupos) == len(set().union(*grupos))  # ninguna playa en dos categorías
        destinos = set(rp.IGUALES.values()) | set(rp.PROBABLES.values())
        # los destinos son playas del monitoreo de agua (medido el 18/12)
        assert destinos == {"del nacional (o frigonal)", "zabala", "puerto del buceo", "punta yeguas"}


class TestConsultas:
    def test_por_playa_con_prefijo_o_sin_el(self):
        r = rp.leer(DATOS)
        con_prefijo = rp.por_playa(r, "PLAYA BUCEO")
        assert con_prefijo and con_prefijo == rp.por_playa(r, "buceo") == rp.por_playa(r, "  Buceo ")
        assert all(x["playa"] == "PLAYA BUCEO" for x in con_prefijo)

    def test_rango_de_meses_incluye_los_extremos(self):
        r = rp.por_playa(rp.leer(DATOS), "Ramirez", "2025-02", "2025-03")
        assert [x["mes"] for x in r] == [date(2025, 2, 1), date(2025, 3, 1)]

    def test_playa_desconocida_y_rango_al_reves(self):
        r = rp.leer(DATOS)
        with pytest.raises(ResiduosInvalido, match="playa desconocida"):
            rp.por_playa(r, "Pocitoz")
        with pytest.raises(ResiduosInvalido, match="al revés"):
            rp.por_playa(r, "Buceo", "2026-11", "2026-01")

    def test_total_mensual_cuenta_lo_que_suma(self):
        t = rp.total_mensual(rp.leer(DATOS), "2026-11")
        assert t["playas"] >= 20 and t["kg"] > 0
        with pytest.raises(ResiduosInvalido, match="no hay filas"):
            rp.total_mensual(rp.leer(DATOS), "2030-01")

    def test_resumen_cuenta_ceros_y_sin_sector(self):
        r = rp.resumen(rp.leer(DATOS))
        assert r["sin_sector"] == 1 and r["ceros"] >= 1
        with pytest.raises(ResiduosInvalido):
            rp.resumen([])


class TestRecursos:
    def _r(self, nombre, archivo):
        return {"id": archivo, "name": nombre, "url": f"https://x.uy/{archivo}"}

    def _paquete(self, monkeypatch, recursos):
        monkeypatch.setattr(catalogo, "accion", lambda *a, **k: {"resources": recursos})

    def _todos(self):
        return [
            self._r("Residuos (en kg) retirados en playas", "d.csv"),
            self._r("Metadatos: residuos retirados por playa", "m.txt"),
        ]

    def test_resuelve_por_nombre(self, monkeypatch):
        self._paquete(monkeypatch, self._todos())
        v = rp.recursos_vigentes()
        assert v["datos"]["archivo"] == "d.csv" and v["metadatos"]["archivo"] == "m.txt"

    def test_ignora_lo_desconocido_y_rechaza_faltante_o_repetido(self, monkeypatch):
        self._paquete(monkeypatch, self._todos() + [self._r("Mapa", "m.geojson")])
        assert set(rp.recursos_vigentes()) == set(rp.ROLES)
        self._paquete(monkeypatch, self._todos()[:1])
        with pytest.raises(ResiduosInvalido, match="no se encontró"):
            rp.recursos_vigentes()
        self._paquete(monkeypatch, self._todos() + [self._r("Residuos (en kg) 2", "d2.csv")])
        with pytest.raises(ResiduosInvalido, match="más de un recurso"):
            rp.recursos_vigentes()

    def test_descargar_usa_las_urls_del_catalogo(self, monkeypatch, tmp_path):
        self._paquete(monkeypatch, self._todos())
        pedidas = []
        monkeypatch.setattr(rp.red, "bajar", lambda url, destino, **k: pedidas.append(url) or destino)
        rutas = rp.descargar(tmp_path)
        assert {p.name for p in rutas.values()} == {"datos.csv", "metadatos.txt"}
        assert set(pedidas) == {"https://x.uy/d.csv", "https://x.uy/m.txt"}

    def test_sello_sin_red(self):
        s = rp.sello("datos", DATOS, 5, url="https://x.uy/d.csv")
        assert s["filas"] == 5 and len(s["sha256"]) == 64


def test_se_declara_en_el_registro():
    assert "residuos_playas_im" in registro.descubrir()


def test_cli(capsys):
    assert rp.main(["resumen", str(DATOS)]) == 0
    assert "repetidas descartadas" in capsys.readouterr().out
    assert rp.main(["playa", str(DATOS), "Buceo"]) == 0
    assert rp.main(["playa", str(DATOS), "Nadie"]) == 1


@pytest.mark.red
def test_contra_el_catalogo_y_el_csv_real(tmp_path):
    """Medido el 2026-12-18: 1.162 filas crudas de 2023-01 a 2026-11, 25 playas, 3 repetidos (las tres
    se descartan: 1.159 filas únicas), 194 ceros y una fila sin sector. Los mínimos dejan crecer la fuente."""
    rutas = rp.descargar(tmp_path)
    r = rp.leer(rutas["datos"])
    assert len(r["filas"]) + len(r["descartadas"]) >= 1162 and len(r["descartadas"]) >= 3
    assert r["desde"] == date(2023, 1, 1) and r["hasta"] >= date(2026, 11, 1)
    assert len(r["playas"]) >= 25
    assert rp.resumen(r)["ceros"] >= 193  # el cero de Buceo 2025-03 es una de las descartadas
    assert "estimado por cantidad de bolsas" in rutas["metadatos"].read_text(encoding="utf-8")
