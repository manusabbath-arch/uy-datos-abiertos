"""Tests del lector del funcionariado de la Intendencia de Montevideo, sin red salvo `red`.

`fixtures/funcionariado_im_demograficos_2026.csv` es el CSV real completo de 2026 (198 filas, 6.726
bytes, sha256 `c8ce3bf9df4e48d97ab6272fbd61c0b4804facc9df24f35dffa09d36271148ed`).
`fixtures/funcionariado_im_vinculos_2026.csv` es un recorte real del CSV de vínculos 2026: 68 filas
que conservan las 23 dependencias, 23 escalafones, 7 regímenes y los 11 meses publicados. Las filas
de los casos de error se arman en `tmp_path`; no se inventan datos que digan ser reales.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from uydatos import catalogo, fuentes, procedencia, registro, verificar
from uydatos import funcionariado_im as fn
from uydatos.errores import DatosInvalidos
from uydatos.funcionariado_im import FuncionariadoInvalido

FIX = Path(__file__).parent / "fixtures"
DEMO = FIX / "funcionariado_im_demograficos_2026.csv"
VINC = FIX / "funcionariado_im_vinculos_2026.csv"
ENC_DEMO = "sexo,rango_etario,periodo,cant_func"
ENC_VINC = "cod_dependencia,nom_dependencia,escalafon,reg_contratacion,periodo,cant_func"
MESES_2026 = [f"2026-{mes:02d}" for mes in range(1, 12)]


def _csv(tmp_path: Path, *lineas: str, encabezado: str = ENC_DEMO, nombre: str = "datos.csv") -> Path:
    ruta = tmp_path / nombre
    ruta.write_text("\n".join([encabezado, *lineas]) + "\n", encoding="utf-8", newline="\n")
    return ruta


def _r(nombre: str, archivo: str, id_: str = "id") -> dict:
    return {
        "id": id_,
        "name": nombre,
        "url": f"https://ckan-data.montevideo.gub.uy/dataset/{fn.DATASET}/resource/{id_}/download/{archivo}",
        "size": 123,
        "last_modified": "2026-12-20T10:00:00",
    }


def _recursos() -> list[dict]:
    return [
        _r("Metadatos funcionariado.txt", "metadatos-funcionariado.txt", "meta"),
        _r(
            "Datos demográficos del funcionariado - 2025",
            "datos_demograficos_del_funcionariado_2025.csv",
            "d25",
        ),
        _r(
            "Datos sobre los vínculos laborales del funcionariado - 2025",
            "datos_sobre_los_vinculos_laborales_del_funcionariado_2025.csv",
            "v25",
        ),
        _r(
            "Datos demográficos del funcionariado - 2026",
            "datos_demograficos_del_funcionariado_2026.csv",
            "d26",
        ),
        _r(
            "Datos sobre los vínculos laborales del funcionariado - 2026",
            "datos_sobre_los_vinculos_laborales_del_funcionariado_2026.csv",
            "v26",
        ),
    ]


def _paquete(monkeypatch, recursos: list[dict], llamadas: list | None = None) -> None:
    def accion(nombre, *, base=None, **params):
        if llamadas is not None:
            llamadas.append((nombre, base, params))
        return {"resources": recursos}

    monkeypatch.setattr(catalogo, "accion", accion)


class TestLeerDemograficos:
    def test_la_muestra_real_completa_de_2026(self):
        r = fn.leer_demograficos(DEMO)
        assert r["tabla"] == "demograficos"
        assert len(r["filas"]) == 198 and r["vacias"] == 0
        assert r["periodos"] == MESES_2026
        assert (r["desde"], r["hasta"]) == ("2026-01", "2026-11")
        assert r["filas"][0] == {
            "sexo": "F",
            "rango_etario": "ENTRE 20 y 24 AÑOS",
            "periodo": "2026-01",
            "cant_func": 12,
        }
        assert r["filas"][-1] == {
            "sexo": "M",
            "rango_etario": "MAYORES DE 59 AÑOS",
            "periodo": "2026-11",
            "cant_func": 1366,
        }
        assert all(isinstance(x["cant_func"], int) for x in r["filas"])
        assert {x["sexo"] for x in r["filas"]} == {"F", "M"}
        assert len({x["rango_etario"] for x in r["filas"]}) == 9
        assert r["procedencia"]["filas"] == 198
        assert r["procedencia"]["bytes"] == 6726
        assert r["procedencia"]["sha256"] == procedencia.sha256(DEMO)

    def test_los_totales_mensuales_reales(self):
        r = fn.leer_demograficos(DEMO)
        assert sum(x["cant_func"] for x in r["filas"] if x["periodo"] == "2026-01") == 7977
        assert sum(x["cant_func"] for x in r["filas"] if x["periodo"] == "2026-11") == 7894


class TestLeerVinculos:
    def test_el_recorte_real_de_2026_conserva_todas_las_categorias(self):
        r = fn.leer_vinculos(VINC)
        assert r["tabla"] == "vinculos"
        assert len(r["filas"]) == 68 and r["vacias"] == 0
        assert r["periodos"] == MESES_2026
        assert (r["desde"], r["hasta"]) == ("2026-01", "2026-11")
        assert r["filas"][0] == {
            "cod_dependencia": "11",
            "nom_dependencia": "Dpto.MUNICIPIO A",
            "escalafon": "ADMINISTRATIVO",
            "reg_contratacion": "CONTRATADO A PRESUPUESTAR",
            "periodo": "2026-01",
            "cant_func": 8,
        }
        assert r["filas"][-1] == {
            "cod_dependencia": "9000",
            "nom_dependencia": "Dpto.CONTADOR GENERAL",
            "escalafon": "PROFESIONAL Y CIENTIFICO",
            "reg_contratacion": "PRESUPUESTADO",
            "periodo": "2026-11",
            "cant_func": 11,
        }
        assert all(isinstance(x["cant_func"], int) for x in r["filas"])
        assert all(isinstance(x["cod_dependencia"], str) for x in r["filas"])
        assert len({x["cod_dependencia"] for x in r["filas"]}) == 23
        assert len({x["nom_dependencia"] for x in r["filas"]}) == 23
        assert len({x["escalafon"] for x in r["filas"]}) == 23
        assert len({x["reg_contratacion"] for x in r["filas"]}) == 7
        assert r["procedencia"]["filas"] == 68
        assert r["procedencia"]["sha256"] == procedencia.sha256(VINC)

    def test_el_codigo_es_texto_y_conserva_ceros_a_la_izquierda(self, tmp_path):
        ruta = _csv(
            tmp_path,
            "0011,Dpto.X,ADMINISTRATIVO,PRESUPUESTADO,2026-01,5",
            encabezado=ENC_VINC,
        )
        r = fn.leer_vinculos(ruta)
        assert r["filas"][0]["cod_dependencia"] == "0011"
        assert r["filas"][0]["cant_func"] == 5

    def test_leer_elige_la_tabla(self):
        assert fn.leer(DEMO, "demograficos")["tabla"] == "demograficos"
        assert fn.leer(VINC, "vinculos")["tabla"] == "vinculos"
        with pytest.raises(FuncionariadoInvalido, match="tabla desconocida"):
            fn.leer(DEMO, "otra")

    def test_hereda_de_datos_invalidos(self):
        assert issubclass(FuncionariadoInvalido, DatosInvalidos)


class TestResumenYSello:
    def test_resumen_de_las_dos_muestras(self):
        demo = fn.resumen(fn.leer_demograficos(DEMO))
        assert demo == {
            "tabla": "demograficos",
            "filas": 198,
            "periodos": 11,
            "desde": "2026-01",
            "hasta": "2026-11",
            "min_cant_func": 4,
            "max_cant_func": 1378,
            "vacias": 0,
        }
        vinc = fn.resumen(fn.leer_vinculos(VINC))
        assert vinc["tabla"] == "vinculos" and vinc["filas"] == 68
        assert (vinc["min_cant_func"], vinc["max_cant_func"]) == (1, 32)

    def test_resumen_acepta_la_lista_de_filas_y_rechaza_vacia(self):
        r = fn.resumen(fn.leer_demograficos(DEMO)["filas"])
        assert r["tabla"] is None and r["filas"] == 198 and r["vacias"] == 0
        with pytest.raises(FuncionariadoInvalido, match="al menos una fila"):
            fn.resumen([])

    def test_sello_sin_red(self):
        leido = fn.leer_vinculos(VINC)
        s = fn.sello("vinculos", VINC, leido, url="https://x.uy/v.csv")
        assert s["filas"] == 68
        assert s["sha256"] == procedencia.sha256(VINC)
        assert s["url"] == "https://x.uy/v.csv"
        assert fn.sello("demograficos", DEMO, 198)["filas"] == 198
        with pytest.raises(FuncionariadoInvalido, match="tabla desconocida"):
            fn.sello("otra", DEMO)


class TestErroresDeFormato:
    @pytest.mark.parametrize(
        "encabezado,motivo",
        [
            ("sexo,rango_etario,periodo", "faltan"),
            (ENC_DEMO + ",extra", "sobran"),
            ("rango_etario,sexo,periodo,cant_func", "orden inesperado"),
        ],
    )
    def test_encabezado_distinto(self, tmp_path, encabezado, motivo):
        with pytest.raises(FuncionariadoInvalido, match=motivo):
            fn.leer_demograficos(_csv(tmp_path, "F,ENTRE 20 y 24 AÑOS,2026-01,5", encabezado=encabezado))

    @pytest.mark.parametrize(
        "linea,motivo",
        [
            ("F,ENTRE 20 y 24 AÑOS,2026-01", "3 columnas, se esperaban 4"),
            ("F,ENTRE 20 y 24 AÑOS,2026-01,5,extra", "5 columnas, se esperaban 4"),
        ],
    )
    def test_ancho_de_fila(self, tmp_path, linea, motivo):
        with pytest.raises(FuncionariadoInvalido, match=motivo):
            fn.leer_demograficos(_csv(tmp_path, linea))

    def test_ancho_de_fila_en_vinculos(self, tmp_path):
        ruta = _csv(tmp_path, "11,Dpto.X,ADMIN,PRESUPUESTADO,2026-01", encabezado=ENC_VINC)
        with pytest.raises(FuncionariadoInvalido, match="5 columnas, se esperaban 6"):
            fn.leer_vinculos(ruta)

    @pytest.mark.parametrize(
        "periodo,motivo",
        [
            ("", "ilegible"),
            ("2026-1", "ilegible"),
            ("26-01", "ilegible"),
            ("2026-01-01", "ilegible"),
            ("2026-13", "imposible"),
            ("2026-00", "imposible"),
            ("0000-01", "imposible"),
        ],
    )
    def test_periodo_invalido(self, tmp_path, periodo, motivo):
        with pytest.raises(FuncionariadoInvalido, match=motivo):
            fn.leer_demograficos(_csv(tmp_path, f"F,ENTRE 20 y 24 AÑOS,{periodo},5"))

    @pytest.mark.parametrize("valor", ["abc", "1.5", "-1", "+1", "", "1e3", "5 5"])
    def test_cant_func_no_es_entero_no_negativo(self, tmp_path, valor):
        with pytest.raises(FuncionariadoInvalido, match="cant_func no numérico o negativo"):
            fn.leer_demograficos(_csv(tmp_path, f"F,ENTRE 20 y 24 AÑOS,2026-01,{valor}"))

    @pytest.mark.parametrize(
        "linea,motivo",
        [
            ("F,,2026-01,5", "rango_etario vacío"),
            (",ENTRE 20 y 24 AÑOS,2026-01,5", "sexo vacío"),
        ],
    )
    def test_campos_de_texto_vacios_en_demograficos(self, tmp_path, linea, motivo):
        with pytest.raises(FuncionariadoInvalido, match=motivo):
            fn.leer_demograficos(_csv(tmp_path, linea))

    @pytest.mark.parametrize(
        "linea,motivo",
        [
            (",Dpto.X,ADMIN,PRESUPUESTADO,2026-01,5", "cod_dependencia vacío"),
            ("11,,ADMIN,PRESUPUESTADO,2026-01,5", "nom_dependencia vacío"),
            ("11,Dpto.X,,PRESUPUESTADO,2026-01,5", "escalafon vacío"),
            ("11,Dpto.X,ADMIN,,2026-01,5", "reg_contratacion vacío"),
        ],
    )
    def test_campos_de_texto_vacios_en_vinculos(self, tmp_path, linea, motivo):
        with pytest.raises(FuncionariadoInvalido, match=motivo):
            fn.leer_vinculos(_csv(tmp_path, linea, encabezado=ENC_VINC))

    def test_archivo_vacio_sin_filas_o_ausente(self, tmp_path):
        vacio = tmp_path / "vacio.csv"
        vacio.write_bytes(b"")
        with pytest.raises(FuncionariadoInvalido, match="archivo vacío"):
            fn.leer_demograficos(vacio)
        solo_encabezado = _csv(tmp_path, encabezado=ENC_DEMO, nombre="solo.csv")
        with pytest.raises(FuncionariadoInvalido, match="sin filas de datos"):
            fn.leer_demograficos(solo_encabezado)
        with pytest.raises(FuncionariadoInvalido, match="no está en el disco"):
            fn.leer_demograficos(tmp_path / "nada.csv")

    def test_linea_vacia_se_saltea_y_se_cuenta(self, tmp_path):
        r = fn.leer_demograficos(_csv(tmp_path, "F,ENTRE 20 y 24 AÑOS,2026-01,5", ",,,", ""))
        assert len(r["filas"]) == 1 and r["vacias"] == 2

    def test_no_utf8_se_rechaza(self, tmp_path):
        ruta = tmp_path / "latin.csv"
        ruta.write_bytes(ENC_DEMO.encode() + b"\nF,ENTRE 20 y 24 A\xd1OS,2026-01,5\n")
        with pytest.raises(FuncionariadoInvalido, match="no es UTF-8"):
            fn.leer_demograficos(ruta)

    def test_csv_mal_formado_se_rechaza(self, tmp_path):
        ruta = _csv(tmp_path, 'F,"ENTRE 20 y 24 AÑOS,2026-01,5')
        with pytest.raises(FuncionariadoInvalido, match="CSV inválido"):
            fn.leer_demograficos(ruta)


class TestRecursos:
    def test_resuelve_anios_y_tablas_por_nombre_sin_uuids_fijos(self, monkeypatch):
        llamadas: list = []
        _paquete(monkeypatch, _recursos(), llamadas)
        v = fn.recursos_vigentes()
        assert list(v) == [2025, 2026]
        assert set(v[2026]) == {"demograficos", "vinculos"}
        assert v[2026]["demograficos"]["archivo"] == "datos_demograficos_del_funcionariado_2026.csv"
        assert v[2026]["vinculos"]["recurso"] == "v26"
        assert v[2026]["demograficos"]["bytes"] == 123
        assert v[2026]["demograficos"]["modificado"] == "2026-12-20T10:00:00"
        assert llamadas == [("package_show", fn.ACCIONES, {"id": fn.DATASET})]

    def test_ignora_ajenos_y_tolera_un_anio_nuevo(self, monkeypatch):
        recursos = _recursos() + [
            _r("Mapa", "mapa.geojson", "mapa"),
            _r(
                "Datos demográficos del funcionariado - 2027",
                "datos_demograficos_del_funcionariado_2027.csv",
                "d27",
            ),
            _r(
                "Datos sobre los vínculos laborales del funcionariado - 2027",
                "datos_sobre_los_vinculos_laborales_del_funcionariado_2027.csv",
                "v27",
            ),
        ]
        _paquete(monkeypatch, recursos)
        assert list(fn.recursos_vigentes()) == [2025, 2026, 2027]

    def test_toma_el_anio_del_archivo_si_el_nombre_no_lo_trae(self, monkeypatch):
        recursos = [
            _r("Datos demográficos", "datos_demograficos_del_funcionariado_2026.csv", "d"),
            _r("Datos sobre los vínculos", "datos_sobre_los_vinculos_laborales_del_funcionariado_2026.csv", "v"),
        ]
        _paquete(monkeypatch, recursos)
        v = fn.recursos_vigentes()
        assert v[2026]["demograficos"]["recurso"] == "d"
        assert v[2026]["vinculos"]["recurso"] == "v"

    def test_rechaza_par_incompleto(self, monkeypatch):
        recursos = [r for r in _recursos() if r["id"] != "v26"]
        _paquete(monkeypatch, recursos)
        with pytest.raises(FuncionariadoInvalido, match=r"para 2026 no se encontró.*vinculos"):
            fn.recursos_vigentes()

    def test_rechaza_repetido_en_el_mismo_anio_y_tabla(self, monkeypatch):
        recursos = _recursos() + [
            _r(
                "Datos demográficos del funcionariado - 2026",
                "datos_demograficos_del_funcionariado_2026_otra.csv",
                "d26b",
            )
        ]
        _paquete(monkeypatch, recursos)
        with pytest.raises(FuncionariadoInvalido, match="más de un recurso"):
            fn.recursos_vigentes()

    def test_rechaza_recurso_de_datos_sin_anio(self, monkeypatch):
        _paquete(monkeypatch, [_r("Datos demográficos del funcionariado", "datos.csv", "d")])
        with pytest.raises(FuncionariadoInvalido, match="sin año"):
            fn.recursos_vigentes()

    def test_rechaza_si_no_hay_recursos_de_datos(self, monkeypatch):
        _paquete(monkeypatch, [_r("Metadatos funcionariado.txt", "metadatos-funcionariado.txt", "meta")])
        with pytest.raises(FuncionariadoInvalido, match="no se encontró ningún recurso"):
            fn.recursos_vigentes()


class TestDescargar:
    def test_baja_solo_el_anio_pedido_por_red(self, monkeypatch, tmp_path):
        recursos = _recursos()
        _paquete(monkeypatch, recursos)
        pedidas: list[tuple[str, Path]] = []

        def bajar(url, destino, **k):
            pedidas.append((url, destino))
            return destino

        monkeypatch.setattr(fn.red, "bajar", bajar)
        rutas = fn.descargar(tmp_path, 2026)
        assert set(rutas) == {"demograficos_2026", "vinculos_2026"}
        assert rutas["demograficos_2026"] == tmp_path / "demograficos_2026.csv"
        assert rutas["vinculos_2026"] == tmp_path / "vinculos_2026.csv"
        assert {url for url, _ in pedidas} == {recursos[3]["url"], recursos[4]["url"]}

    def test_baja_todos_los_anios_si_no_se_pide_uno(self, monkeypatch, tmp_path):
        _paquete(monkeypatch, _recursos())
        monkeypatch.setattr(fn.red, "bajar", lambda url, destino, **k: destino)
        rutas = fn.descargar(tmp_path)
        assert list(rutas) == [
            "demograficos_2025",
            "vinculos_2025",
            "demograficos_2026",
            "vinculos_2026",
        ]

    def test_anio_sin_recursos_o_invalido(self, monkeypatch, tmp_path):
        _paquete(monkeypatch, _recursos())
        monkeypatch.setattr(fn.red, "bajar", lambda *a, **k: pytest.fail("no debe bajar"))
        with pytest.raises(FuncionariadoInvalido, match="no hay recursos para el año"):
            fn.descargar(tmp_path, 2027)
        with pytest.raises(FuncionariadoInvalido, match="año inválido"):
            fn.descargar(tmp_path, "dos mil")


class TestVerificacion:
    def test_verificar_fuente_baja_el_anio_mas_nuevo_y_valida_ambas_tablas(self, monkeypatch, tmp_path):
        _paquete(monkeypatch, _recursos())
        contenidos = {"demograficos": DEMO.read_bytes(), "vinculos": VINC.read_bytes()}
        pedidas: list[str] = []

        def bajar(url, destino, **k):
            pedidas.append(url)
            tabla = "demograficos" if "demograficos" in url else "vinculos"
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(contenidos[tabla])
            return destino

        monkeypatch.setattr(fn.red, "bajar", bajar)
        r = fn.verificar_fuente(tmp_path)
        assert r["ruta"] == tmp_path
        assert r["filas"] == 198 + 68
        assert r["columnas"] == [
            "demograficos.sexo",
            "demograficos.rango_etario",
            "demograficos.periodo",
            "demograficos.cant_func",
            "vinculos.cod_dependencia",
            "vinculos.nom_dependencia",
            "vinculos.escalafon",
            "vinculos.reg_contratacion",
            "vinculos.periodo",
            "vinculos.cant_func",
        ]
        assert len(pedidas) == 2 and all("_2026.csv" in url for url in pedidas)
        assert (tmp_path / "demograficos_2026.csv").is_file()
        assert (tmp_path / "vinculos_2026.csv").is_file()


def test_se_declara_en_el_registro_y_el_manifiesto():
    declarado = registro.descubrir()["funcionariado_im"]
    assert declarado["fuente"] is fn.REGISTRO
    assert declarado["verificar"] is fn.verificar_fuente
    assert fuentes.FUENTES["funcionariado_im"] is fn.REGISTRO
    assert verificar.VERIFICAR["funcionariado_im"] is fn.verificar_fuente
    assert fn.REGISTRO["datasets"] == (fn.DATASET,)
    assert fn.REGISTRO["tipo"] == "catalogo"


class TestCLI:
    def test_resumen_de_las_dos_tablas(self, capsys):
        assert fn.main(["resumen", str(DEMO), "demograficos"]) == 0
        out = capsys.readouterr().out
        assert "demograficos: 198 filas de 2026-01 a 2026-11" in out
        assert "11 períodos" in out and "cant_func 4..1378" in out
        assert "Intendencia de Montevideo — funcionariado (demograficos)" in out
        assert fn.main(["resumen", str(VINC), "vinculos"]) == 0
        out = capsys.readouterr().out
        assert "vinculos: 68 filas de 2026-01 a 2026-11" in out
        assert "cant_func 1..32" in out

    def test_resumen_rechaza_un_archivo_invalido(self, tmp_path, capsys):
        ruta = _csv(tmp_path, "F,ENTRE 20 y 24 AÑOS,2026-13,5")
        assert fn.main(["resumen", str(ruta), "demograficos"]) == 1
        assert "rechazado:" in capsys.readouterr().err

    def test_bajar_imprime_las_rutas(self, monkeypatch, tmp_path, capsys):
        rutas = {
            "demograficos_2026": tmp_path / "demograficos_2026.csv",
            "vinculos_2026": tmp_path / "vinculos_2026.csv",
        }
        pedido: list = []
        monkeypatch.setattr(fn, "descargar", lambda destino, anio: pedido.append((destino, anio)) or rutas)
        assert fn.main(["bajar", str(tmp_path), "2026"]) == 0
        out = capsys.readouterr().out
        assert "demograficos_2026" in out and "vinculos_2026" in out
        assert pedido == [(tmp_path, 2026)]


@pytest.mark.red
def test_contra_el_catalogo_y_los_csv_reales(tmp_path):
    """Medido el 2026-12-21: demográficos 198 filas, vínculos 3.817 filas, ambos de 2026-01 a 2026-11.
    Los totales de 2026-01 no coinciden entre las dos tablas (7.977 contra 7.998)."""
    vigentes = fn.recursos_vigentes()
    assert 2025 in vigentes and 2026 in vigentes
    assert set(vigentes[2026]) == {"demograficos", "vinculos"}
    rutas = fn.descargar(tmp_path, 2026)
    demo = fn.leer_demograficos(rutas["demograficos_2026"])
    vinc = fn.leer_vinculos(rutas["vinculos_2026"])
    assert len(demo["filas"]) >= 198 and len(vinc["filas"]) >= 3817
    assert demo["desde"] == "2026-01" and demo["hasta"] >= "2026-11"
    assert vinc["desde"] == "2026-01" and vinc["hasta"] >= "2026-11"
    assert sum(x["cant_func"] for x in demo["filas"] if x["periodo"] == "2026-01") == 7977
    assert sum(x["cant_func"] for x in vinc["filas"] if x["periodo"] == "2026-01") == 7998
    assert len({x["cod_dependencia"] for x in vinc["filas"]}) >= 23
    assert len({x["reg_contratacion"] for x in vinc["filas"]}) >= 7
