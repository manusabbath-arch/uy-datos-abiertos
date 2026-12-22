from __future__ import annotations

import csv
import io
import struct
import zipfile
from decimal import Decimal
from importlib import import_module

import pytest

from uydatos import procedencia
from uydatos.errores import DatosInvalidos

INGRESOS = (
    "ejercicio cuenta descripcion_cuenta balance financiamiento capitulo descripcion_capitulo "
    "monto_autorizado monto_recaudado capitulo_corr desc_capitulo_corr capitulo_agrup desc_capitulo_agrup"
).split()
EGRESOS = (
    "ejercicio centro_gestor descripcion_centro_gestor area_funcional descripcion_area_funcional "
    "pos_presupuestaria descripcion_pos_presupuestaria fondos descripcion_fondos anio_incorporado "
    "anio_presupuesto codigo_departamento descripcion_departamento codigo_actividad descripcion_actividad "
    "codigo_derivado descripcion_derivado tipo_financiamiento balance clasificacion_egresos "
    "monto_incorporado monto_autorizado"
).split()


def armar_zip(
    ruta, *, monto="-1.25", ejercicio="2025", incluir_egresos=True, compresion=zipfile.ZIP_STORED, ingresos=None
):
    def tabla(columnas, filas):
        salida = io.StringIO(newline="")
        escritor = csv.DictWriter(salida, fieldnames=columnas)
        escritor.writeheader()
        escritor.writerows({"ejercicio": ejercicio, "monto_autorizado": "100.50", **fila} for fila in filas)
        return salida.getvalue()

    if ingresos is None:
        ingresos = [{"cuenta": "00123", "monto_recaudado": monto}]
    with zipfile.ZipFile(ruta, "w", compression=compresion) as archivo:
        archivo.writestr("ingresos_2025.csv", tabla(INGRESOS, ingresos))
        if incluir_egresos:
            archivo.writestr("egresos_2025v2.csv", tabla(EGRESOS, [{"monto_incorporado": "0"}]))
    return ruta


def test_lee_las_dos_tablas_sin_perder_signo_ni_codigo(tmp_path):
    lector = import_module("uydatos.presupuesto_montevideo")
    ruta = armar_zip(tmp_path / "balance.zip")
    salida = lector.leer(ruta)
    assert salida["ejercicio"] == 2025
    assert salida["moneda"] == "UYU"
    assert salida["ingresos"][0]["cuenta"] == "00123"
    assert salida["ingresos"][0]["monto_recaudado"] == Decimal("-1.25")
    assert salida["egresos"][0]["monto_incorporado"] == Decimal(0)
    assert "monto_pagado" not in salida["egresos"][0]
    assert salida["procedencia"]["filas"] == 2
    assert salida["procedencia"]["sha256"] == procedencia.sha256(ruta)


@pytest.mark.parametrize("monto", ["", "NaN", "Infinity", "1,25", "1e3", " 1"])
def test_rechaza_importe_fuera_del_formato(tmp_path, monto):
    lector = import_module("uydatos.presupuesto_montevideo")
    ruta = armar_zip(tmp_path / "mal.zip", monto=monto)
    with pytest.raises(DatosInvalidos, match=r"ingresos_2025\.csv:2: monto_recaudado"):
        lector.leer(ruta)


def test_rechaza_ejercicio_distinto_aunque_el_zip_se_llame_2025(tmp_path):
    lector = import_module("uydatos.presupuesto_montevideo")
    ruta = armar_zip(tmp_path / "mal.zip", ejercicio="2024")
    with pytest.raises(DatosInvalidos, match="ejercicio distinto de 2025"):
        lector.leer(ruta)


def test_rechaza_zip_sin_egresos(tmp_path):
    lector = import_module("uydatos.presupuesto_montevideo")
    ruta = armar_zip(tmp_path / "mal.zip", incluir_egresos=False)
    with pytest.raises(DatosInvalidos, match="egresos_2025v2.csv"):
        lector.leer(ruta)


@pytest.mark.parametrize(
    ("cuerpo", "motivo"),
    [
        (",".join(INGRESOS) + "\n", "tabla sin filas"),
        (",".join(INGRESOS) + "\n2025,01\n", "ancho de fila"),
        (",".join(INGRESOS + ["cuenta"]) + "\n", "encabezado inválido"),
        ("ejercicio,monto_autorizado\n2025,0\n", "encabezado inválido"),
    ],
)
def test_rechaza_csv_de_forma_invalida(tmp_path, cuerpo, motivo):
    lector = import_module("uydatos.presupuesto_montevideo")
    ruta = tmp_path / "mal.zip"
    with zipfile.ZipFile(ruta, "w") as archivo:
        archivo.writestr("ingresos_2025.csv", cuerpo)
    with pytest.raises(DatosInvalidos, match=motivo):
        lector.leer(ruta)


def test_rechaza_html_guardado_como_zip(tmp_path):
    lector = import_module("uydatos.presupuesto_montevideo")
    ruta = tmp_path / "error.zip"
    ruta.write_bytes(b"<html>Servicio no disponible</html>")
    with pytest.raises(DatosInvalidos, match="ZIP o CSV inválido"):
        lector.leer(ruta)


def test_verificador_declara_forma_de_las_dos_tablas(monkeypatch, tmp_path):
    from uydatos import red, registro

    lector = import_module("uydatos.presupuesto_montevideo")
    declaracion = registro.descubrir()["presupuesto_montevideo"]
    assert declaracion["fuente"]["tipo"] == "url"

    def bajar(url, destino):
        assert url == lector.URL_ZIP
        return armar_zip(destino)

    monkeypatch.setattr(red, "bajar", bajar)
    estado = declaracion["verificar"](tmp_path)
    assert estado["filas"] == 2
    assert "ingresos.cuenta" in estado["columnas"]
    assert "egresos.monto_incorporado" in estado["columnas"]


def test_verificador_informa_un_miembro_comprimido_corrupto(monkeypatch):
    from uydatos import red, verificar

    def bajar(url, destino):
        armar_zip(destino, compresion=zipfile.ZIP_DEFLATED)
        with zipfile.ZipFile(destino) as archivo:
            cabecera = archivo.getinfo("ingresos_2025.csv").header_offset
        datos = bytearray(destino.read_bytes())
        nombre, extra = struct.unpack_from("<HH", datos, cabecera + 26)
        # BTYPE=3 es inválido en DEFLATE; el directorio central del ZIP queda intacto.
        datos[cabecera + 30 + nombre + extra] = 0b111
        destino.write_bytes(datos)
        return destino

    monkeypatch.setattr(red, "bajar", bajar)
    estado = verificar.verificar("presupuesto_montevideo")
    assert estado["ok"] is False
    assert "PresupuestoMontevideoInvalido" in estado["motivo"]


def test_cli_muestra_filas_y_sello_sin_sumar_importes(tmp_path, capsys):
    from uydatos.__main__ import main

    ruta = armar_zip(tmp_path / "balance.zip")
    assert main(["presupuesto_montevideo", "resumen", str(ruta)]) == 0
    salida = capsys.readouterr().out
    assert "2025 · UYU · filas de ingresos: 1 · filas de egresos: 1" in salida
    assert f"sha256:{procedencia.sha256(ruta)[:12]}" in salida
    assert "100.50" not in salida


def _cuentas_nacionales():
    return [
        {
            "cuenta": cuenta,
            "capitulo_agrup": "ING_GOB",
            "financiamiento": "Provenientes del Gobierno Nacional",
            "monto_recaudado": monto,
        }
        for cuenta, monto in [("11200008", "10"), ("11200009", "20.25"), ("11200017", "-0.25")]
    ]


def test_ingresos_nacionales_excluyen_fondos_y_filas_sin_cuenta(tmp_path):
    lector = import_module("uydatos.presupuesto_montevideo")
    ingresos = [
        *_cuentas_nacionales(),
        {"cuenta": "11200049", "financiamiento": "Fondos Externos", "monto_recaudado": "100"},
        {"cuenta": "", "financiamiento": "OTROS INGRESOS ", "monto_recaudado": "200"},
    ]
    ruta = armar_zip(tmp_path / "balance.zip", ingresos=ingresos)
    ac = lector.ingresos_gobierno_nacional(ruta)
    assert ac["ejercicio"] == 2025
    assert ac["moneda"] == "UYU"
    assert ac["cuentas"] == ["11200008", "11200009", "11200017"]
    assert ac["monto_autorizado"] == Decimal("301.50")
    assert ac["monto_recaudado"] == Decimal("30.00")
    assert ac["conciliado_con_rendicion"] is False
    assert ac["procedencia"]["sha256"] == procedencia.sha256(ruta)
    # T4: el subtotal es una cifra calculada, y su sello lo dice; el del balance no.
    assert "11200008, 11200009 y 11200017" in ac["procedencia"]["transformacion"]
    assert lector.leer(ruta)["procedencia"]["transformacion"] is None


@pytest.mark.parametrize("cambio", ["falta", "duplicada", "fuera_del_rubro", "origen_distinto", "cuenta_extra"])
def test_ingresos_nacionales_rechazan_un_subtotal_no_conciliable(tmp_path, cambio):
    lector = import_module("uydatos.presupuesto_montevideo")
    ingresos = _cuentas_nacionales()
    if cambio == "falta":
        ingresos.pop()
    elif cambio == "duplicada":
        ingresos.append(dict(ingresos[0]))
    elif cambio == "fuera_del_rubro":
        ingresos[0]["capitulo_agrup"] = "OTROS"
    elif cambio == "origen_distinto":
        ingresos[0]["financiamiento"] = "Fondos Externos"
    else:
        ingresos.append({**ingresos[0], "cuenta": "11299999"})
    ruta = armar_zip(tmp_path / "balance.zip", ingresos=ingresos)
    with pytest.raises(DatosInvalidos, match="ING_GOB"):
        lector.ingresos_gobierno_nacional(ruta)


@pytest.mark.red
def test_balance_2025_publicado(tmp_path):
    from uydatos import red

    lector = import_module("uydatos.presupuesto_montevideo")
    ruta = red.bajar(lector.URL_ZIP, tmp_path / "balance.zip")
    salida = lector.leer(ruta)
    assert salida["procedencia"]["sha256"] == "2b4690619073bae5295f77ddcdeb628c1031a9b555886c1b89605e9a699ff575"
    assert (len(salida["ingresos"]), len(salida["egresos"])) == (242, 20949)
    # Rendición 2025, estado 3.4.1 B, página física 586 (Subtotal Origen Nacional).
    nacional = lector.ingresos_gobierno_nacional(ruta)
    assert nacional["conciliado_con_rendicion"] is True
    assert nacional["monto_autorizado"] == Decimal("3230745810")
    assert nacional["monto_recaudado"] == Decimal("3151084614")
