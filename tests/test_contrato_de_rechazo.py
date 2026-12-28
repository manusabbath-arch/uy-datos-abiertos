"""Lo que un archivo roto no puede hacer: pasar por bueno, ni escapar con un error que no es del paquete.

Medido el 2026-12-26 corrompiendo de a una celda los archivos que leen los tests (24.339 variantes): `NaN` e
`inf` entraban como dato en siete lectores (`float()` los acepta), y un byte ilegible salía como
`UnicodeDecodeError`, que no es `DatosInvalidos`: el `except` único que promete `uydatos.errores` no lo atrapaba.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import zipfile
from datetime import date
from pathlib import Path

import pytest

from uydatos import (
    aliviaderos,
    ancap,
    ancap_ventas,
    arce_adjudicaciones,
    arce_llamados,
    arroyos_montevideo,
    bcu,
    ciclovia,
    compras,
    errores,
    espacios_culturales,
    hojas,
    ibge,
    impo_normas,
    ina,
    indec,
    inia,
    inumet,
    limites,
    limnigrafos,
    lluvia_montevideo,
    mides,
    opp_fdi,
    ose,
    ose_metropolitano,
    ose_reservas,
    parlamento,
    playas_montevideo,
    polen,
    residuos_playas_im,
    revisiones,
    rut,
    salto_grande,
    tanques_im,
    ursea,
)
from uydatos.__main__ import main

FIXTURES = Path(__file__).parent / "fixtures"
ILEGIBLE = b"\xff\xfe\x00\x81" * 50  # ni UTF-8 ni cp1252: 0x81 no existe en ninguna de las dos

LECTURAS = {
    "aliviaderos": aliviaderos.leer,
    "ancap": ancap.leer_publicaciones,
    "ancap_ventas": ancap_ventas.leer,
    "arce_adjudicaciones": arce_adjudicaciones.leer_incisos,
    "espacios_culturales": espacios_culturales.leer,
    "ibge": ibge.leer,
    "indec": indec.leer,
    "inia": lambda p: inia.leer_archivo(p, 2024),
    "inumet": lambda p: inumet.leer_archivo(p, ("temp_aire",)),
    "inumet_sin_dato": inumet.filas_sin_dato,
    "limites": lambda p: limites.leer("departamentos", p),
    "limnigrafos": limnigrafos.leer,
    "lluvia_montevideo": lluvia_montevideo.leer,
    "mides": mides.leer_archivo,
    "mides_encabezado": mides.encabezado,
    "mides_en_blanco": mides.filas_en_blanco,
    "opp_fdi": opp_fdi.leer_departamentos,
    "ose": ose.leer,
    "ciclovia": ciclovia.leer,
    "ose_metropolitano": ose_metropolitano.leer,
    "ose_reservas": ose_reservas.leer,
    "playas_montevideo": playas_montevideo.leer,
    "polen": polen.leer_umbrales,
    "residuos_playas_im": residuos_playas_im.leer,
    "revisiones": lambda p: revisiones.desde_json(p, p),
    "tanques_im": tanques_im.leer,
    "ursea_componentes": ursea.leer_componentes,
    "ursea_ex_planta": ursea.leer_ex_planta,
    "ursea_ppi": ursea.leer_ppi,
}


@pytest.mark.parametrize("lector", sorted(LECTURAS))
def test_un_archivo_ilegible_se_rechaza_con_el_error_del_paquete(lector, tmp_path):
    ruta = tmp_path / "roto.csv"
    ruta.write_bytes(ILEGIBLE)
    with pytest.raises(errores.DatosInvalidos, match="roto.csv"):
        LECTURAS[lector](ruta)


def test_un_byte_ilegible_en_el_medio_del_archivo_tambien(tmp_path):
    """El encabezado sano no alcanza: la lectura es de a tramos y el byte malo aparece recién en el cuerpo."""
    bueno = (FIXTURES / "playas_recorte.csv").read_bytes()
    lineas = bueno.splitlines(keepends=True)
    ruta = tmp_path / "playas.csv"
    ruta.write_bytes(lineas[0] + b"".join(lineas[1:]) * 40 + b"\xff\xfe\x81\n")
    with pytest.raises(playas_montevideo.PlayasInvalido, match="playas.csv"):
        playas_montevideo.leer(ruta)


@pytest.mark.parametrize("corte", [0.5, 2 / 3, 0.9])
@pytest.mark.parametrize("nombre", ["ine_ims_base_2008.xls", "inac_novillo_tipo_2007_2021.xls"])
def test_un_xls_cortado_se_rechaza(nombre, corte, tmp_path):
    """xlrd no siempre levanta `XLRDError`: con un OLE2 cortado escapan `IndexError` y `AssertionError`."""
    crudo = (FIXTURES / nombre).read_bytes()
    ruta = tmp_path / "cortado.xls"
    ruta.write_bytes(crudo[: int(len(crudo) * corte)])
    with pytest.raises(hojas.HojasInvalido, match="roto"):
        hojas.leer(ruta)


def test_un_zip_de_compras_con_el_contenido_danado_se_rechaza(tmp_path):
    ruta = tmp_path / "compras.zip"
    with zipfile.ZipFile(ruta, "w", zipfile.ZIP_STORED) as z:
        z.writestr("a.json", json.dumps({"releases": []}))
    ruta.write_bytes(ruta.read_bytes().replace(b"releases", b"relXases", 1))  # el CRC ya no coincide
    with zipfile.ZipFile(ruta) as z, pytest.raises(compras.ComprasInvalido, match="a.json"):
        compras._releases(z, "a.json", "compras.zip")


# --- NaN e infinito no son una medición -------------------------------------------------------------

NO_FINITOS = ["NaN", "inf", "-inf", "1e400"]


@pytest.mark.parametrize("valor", NO_FINITOS)
def test_ancap_no_toma_un_no_finito_por_precio(valor):
    assert ancap.numero_europeo(valor) is None


@pytest.mark.parametrize("valor", NO_FINITOS)
def test_ancap_ventas_rechaza_un_no_finito(valor, tmp_path):
    ruta = tmp_path / "ventas.csv"
    fila = ["Interno", "1", "2026", "F", "L", "B/N", valor, "Miles de m3"]
    ruta.write_text(";".join(ancap_ventas.COLUMNAS_ESPERADAS) + "\n" + ";".join(fila) + "\n", encoding="utf-8")
    with pytest.raises(ancap_ventas.AncapVentasInvalido, match="cantidad ilegible"):
        ancap_ventas.leer(ruta)


@pytest.mark.parametrize("valor", NO_FINITOS)
def test_ursea_rechaza_un_no_finito(valor):
    """Con `NaN` la guarda de los componentes no corta: `abs(nan) > tolerancia` es falso."""
    with pytest.raises(ursea.UrseaInvalido, match="no es un número"):
        ursea._numero(valor, "fila 2")


@pytest.mark.parametrize("valor", NO_FINITOS)
def test_mides_rechaza_un_no_finito(valor, tmp_path):
    ruta = tmp_path / "indicador.csv"
    ruta.write_text(f"{','.join(mides.COLUMNAS_FIJAS)}\n2010,{valor}\n", encoding="cp1252")
    with pytest.raises(mides.MidesInvalido, match="no es un numero"):
        mides.leer_archivo(ruta)


def _ibge(tmp_path, valor, **otros):
    fila = {"MN": ibge.UNIDAD, "V": valor, "D2C": ibge.VARIABLE, "D3C": "202201", **otros}
    ruta = tmp_path / "ipca.json"
    ruta.write_text(json.dumps([{"V": "Valor"}, fila]), encoding="utf-8")
    return ruta


@pytest.mark.parametrize("valor", [*NO_FINITOS, "²", 6153.09])
def test_ibge_rechaza_un_valor_que_no_es_un_numero_finito(valor, tmp_path):
    with pytest.raises(ibge.IpcaInvalido, match="valor"):
        ibge.leer(_ibge(tmp_path, valor))


@pytest.mark.parametrize("periodo", [None, "", "2022", "202213", 202201])
def test_ibge_rechaza_un_periodo_ilegible(periodo, tmp_path):
    with pytest.raises(ibge.IpcaInvalido, match="período"):
        ibge.leer(_ibge(tmp_path, "6153.09", D3C=periodo))


@pytest.mark.parametrize("valor", [float("nan"), float("inf"), "100", True, {}])
def test_indec_rechaza_un_valor_que_no_es_un_numero_finito(valor, tmp_path):
    ruta = tmp_path / "ipc.json"
    ruta.write_text(json.dumps({"data": [["2017-10-01", valor]], "count": 1, "meta": [{}]}), encoding="utf-8")
    with pytest.raises(indec.IpcInvalido, match="2017-10"):
        indec.leer(ruta)


@pytest.mark.parametrize("cuerpo", ["null", "[]", "3"])
def test_indec_rechaza_un_json_que_no_es_un_objeto(cuerpo, tmp_path):
    ruta = tmp_path / "ipc.json"
    ruta.write_text(cuerpo, encoding="utf-8")
    with pytest.raises(indec.IpcInvalido):
        indec.leer(ruta)


@pytest.mark.parametrize("valor", NO_FINITOS)
def test_salto_grande_trata_un_no_finito_como_ilegible(valor):
    assert salto_grande._float(valor) is None


# --- Dígitos que `int()` no lee ---------------------------------------------------------------------


@pytest.mark.parametrize("valor", ["21²", "1234567²", "1234567٢"])
def test_rut_y_cedula_solo_aceptan_digitos_ascii(valor):
    """`"²".isdigit()` es verdadero e `int("²")` levanta: una celda así tumbaba la planilla entera."""
    assert rut.validar_rut(valor) == ("no_numerico", None)
    assert rut.validar_ci(valor) == ("no_numerico", None)


@pytest.mark.parametrize("valor", ["12345678919.0", "12345678919,0", " 12345678919.00 ", "211234560018.0"])
def test_un_rut_con_decimales_en_texto_se_rechaza(valor):
    """El float de Excel ya pasado a texto: borrar el punto corría los dígitos e inventaba un cero al final."""
    assert rut.validar_rut(valor) == ("no_entero", None)


def test_los_separadores_de_presentacion_se_siguen_leyendo():
    assert rut.validar_rut("012.345.678.919")[1] == "012345678919"
    assert rut.validar_rut("12.345.678.919")[1] == "012345678919"
    assert rut.validar_rut("0.0") == ("vacio_o_cero", None)
    assert rut.validar_ci("1234567.0")[1] == "12345670"  # en una cédula puede ser el dígito verificador


def test_un_superindice_no_es_un_entero_para_los_lectores(tmp_path):
    with pytest.raises(arroyos_montevideo.ArroyosInvalido, match="isca"):
        arroyos_montevideo._valor("²", "isca", tmp_path / "a.csv", 2)
    with pytest.raises(parlamento.ParlamentoInvalido, match="no es un entero"):
        parlamento._entero("²", "fila 2")
    with pytest.raises(ursea.UrseaInvalido, match="año-mes"):
        ursea._mes_ancap("20260²", "fila 2")
    with pytest.raises(impo_normas.NormaInvalida, match="solo dígitos"):
        impo_normas._url("leyes", 2019, "1985²")


# --- La línea de comandos: un mensaje, no un traceback ----------------------------------------------


def test_la_cli_muestra_el_rechazo_y_devuelve_uno(tmp_path, capsys):
    ruta = tmp_path / "ancap.csv"
    ruta.write_text("otra;cosa\n1;2\n", encoding="utf-8")
    assert main(["ancap", "serie", str(ruta), "Super 95"]) == 1
    salida = capsys.readouterr()
    assert salida.out == "" and salida.err.startswith("error: ") and "columnas inesperadas" in salida.err


def test_la_cli_muestra_un_archivo_que_no_se_puede_abrir(tmp_path, capsys):
    assert main(["hojas", "ver", str(tmp_path / "no-esta.xlsx")]) == 1
    assert "no-esta.xlsx" in capsys.readouterr().err


def test_un_error_de_programacion_no_se_disfraza_de_mensaje():
    """Solo se traduce lo que es de la fuente o del disco; un `KeyError` sigue mostrando dónde está el bug."""

    def roto(argv=None):
        raise KeyError("bug")

    with pytest.raises(KeyError):
        errores.correr(roto)


def test_el_modulo_suelto_tampoco_muestra_un_traceback(tmp_path):
    """La documentación usa `python -m uydatos.ancap`, que no pasa por el despachador."""
    ruta = tmp_path / "ancap.csv"
    ruta.write_text("otra;cosa\n1;2\n", encoding="utf-8")
    r = subprocess.run(
        [sys.executable, "-m", "uydatos.ancap", "serie", str(ruta), "Super 95"], capture_output=True, text=True
    )
    assert r.returncode == 1
    assert "Traceback" not in r.stderr and "columnas inesperadas" in r.stderr


def test_una_salida_que_no_tiene_la_flecha_no_corta_el_informe(tmp_path):
    """En Windows, redirigir la salida usa cp1252, que no tiene el `→` que imprime `revisiones`."""
    for dia, filas in (("2026-01-05", 1000), ("2026-01-12", 12)):
        fuente = {"lector": "ancap", "ok": True, "filas": filas, "columnas": ["a"], "motivo": "", "sha256": dia}
        informe = {"fecha": dia, "fuentes": [{**fuente, "bytes": 1}]}
        (tmp_path / f"fuentes-{dia}.json").write_text(json.dumps(informe), encoding="utf-8")
    r = subprocess.run(
        [sys.executable, "-m", "uydatos.revisiones", "desde-json", str(tmp_path)],
        capture_output=True,
        env={**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"},
    )
    assert b"Traceback" not in r.stderr
    assert b"fuentes-2026-01-05.json \\u2192 fuentes-2026-01-12.json" in r.stdout


def test_sin_salida_estandar_la_cli_no_explota(monkeypatch):
    """`>&-` o `pythonw`: Python deja `sys.stdout` y `sys.stderr` en `None`."""
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(sys, "stderr", None)
    assert errores.correr(lambda argv: 0) == 0


def test_ancap_serie_con_un_producto_que_no_esta_no_sale_con_cero(tmp_path, capsys):
    ruta = tmp_path / "ancap.csv"
    ruta.write_text("Año;Mes;Producto;Unidad;Valor\n2026;7;GASOIL;58,68;$/lt\n", encoding="utf-8")
    assert main(["ancap", "serie", str(ruta), "NAFTA"]) == 1
    salida = capsys.readouterr()
    assert salida.out == "" and salida.err.startswith("error: ") and "NAFTA" in salida.err
    assert main(["ancap", "serie", str(ruta), "GASOIL"]) == 0
    assert capsys.readouterr().out == (
        "1 publicaciones, 1 meses distintos (producto x año x mes)\nanio;mes;precio;unidad\n2026;07;58.68;$/lt\n"
    )


def test_todo_modulo_con_linea_de_comandos_sale_por_correr():
    """Un lector nuevo que llame a `main()` a secas vuelve a mostrar el traceback."""
    fuente = Path(errores.__file__).parent
    sueltos = [
        p.name
        for p in sorted(fuente.glob("*.py"))
        if 'if __name__ == "__main__":' in (t := p.read_text(encoding="utf-8")) and "errores.correr(main)" not in t
    ]
    assert not sueltos


@pytest.mark.parametrize("mes", ["2026", "2026-13", "2026-01-01", "enero"])
def test_bcu_rechaza_un_mes_mal_escrito(mes, tmp_path):
    with pytest.raises(bcu.BcuInvalido, match="AAAA-MM"):
        bcu.descargar(2225, mes, mes, tmp_path)


def test_salto_grande_rechaza_un_pedido_mal_armado_con_su_error(tmp_path):
    with pytest.raises(salto_grande.SaltoGrandeInvalido, match="se espera un id"):
        salto_grande.descargar_datos("2024-01-01", date(2026, 1, 1), date(2026, 1, 2), tmp_path / "x.xml")


XML = {
    "arce_adjudicaciones": arce_adjudicaciones.leer,
    "arce_llamados": arce_llamados.leer,
    "bcu": lambda r: bcu.leer_crudo(r, 2225),
    "salto_grande.leer_datos": salto_grande.leer_datos,
    "salto_grande.leer_estaciones": salto_grande.leer_estaciones,
}


@pytest.mark.parametrize("declarada", ["no-existe", "shift_jis"])
@pytest.mark.parametrize("lector", sorted(XML))
def test_un_xml_que_declara_una_codificacion_que_no_se_lee_se_rechaza(lector, declarada, tmp_path):
    """El analizador de XML levanta `LookupError` o `ValueError`, no `ParseError`."""
    ruta = tmp_path / "raro.xml"
    ruta.write_bytes(f'<?xml version="1.0" encoding="{declarada}"?><a/>'.encode())
    with pytest.raises(errores.DatosInvalidos, match="raro.xml"):
        XML[lector](ruta)


def test_un_archivo_guardado_del_ina_ilegible_se_rechaza(tmp_path):
    ruta = tmp_path / "serie_79.csv"
    ruta.write_bytes(b"id;a\xf1o\n")
    with pytest.raises(ina.InaInvalido, match="serie_79.csv"):
        ina.observaciones(79, date(2026, 1, 1), date(2026, 1, 2), crudo=ruta)
