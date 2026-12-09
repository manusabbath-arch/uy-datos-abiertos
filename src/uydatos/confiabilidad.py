"""Medición de salud de fuentes públicas. Por ahora ejecuta el perfil de ventas de ANCAP."""

from __future__ import annotations

import argparse
import csv
import hashlib
import http.client
import json
import math
import re
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError

from uydatos import __version__, ancap_ventas, errores, fuentes, procedencia, red, revisiones, verificar

LECTOR = "ancap_ventas"
CONTROLES = ("accesibilidad", "integridad", "esquema", "dominio", "cobertura", "frescura", "revisiones")


def _control(estado: str, motivo: str, **evidencia) -> dict:
    return {"estado": estado, "motivo": motivo, **evidencia}


def _huella(informe: dict) -> str:
    cuerpo = {k: v for k, v in informe.items() if k != "sha256"}
    datos = json.dumps(cuerpo, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(datos.encode("utf-8")).hexdigest()


def _mes(indice: int) -> str:
    anio, mes = divmod(indice, 12)
    return f"{anio:04d}-{mes + 1:02d}"


def _serie_csv(filas: list[dict], ruta: Path) -> int:
    # Orden estable para que permutar las filas no cambie el redondeo de una suma.
    filas = sorted(filas, key=lambda r: r["cantidad"] if r["cantidad"] is not None else 0)
    total = 0
    with ruta.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.writer(archivo, delimiter=";")
        escritor.writerow(("unidad", "anio", "mes", "cantidad"))
        for unidad in sorted({r["unidad"] for r in filas}):
            for r in ancap_ventas.serie_mensual(filas, unidad):
                if not math.isfinite(r["cantidad"]):
                    raise revisiones.RevisionInvalida("total fuera del rango numérico")
                escritor.writerow((unidad, r["anio"], r["mes"], r["cantidad"]))
                total += 1
    return total


def _dominio(ruta: Path) -> list[dict]:
    filas = ancap_ventas.leer(ruta)
    if any(
        not 1 <= r["anio"] <= 9999 or (r["cantidad"] is not None and not math.isfinite(r["cantidad"])) for r in filas
    ):
        raise errores.DatosInvalidos("año o cantidad fuera del dominio")
    return filas


def _evaluar(ruta: Path, anterior: Path | None, controles: dict, ahora: datetime) -> None:
    try:
        encabezado, _ = revisiones._leer(ruta, ";", "utf-8-sig")
        if encabezado != ancap_ventas.COLUMNAS_ESPERADAS:
            raise revisiones.RevisionInvalida("encabezado inesperado")
    except revisiones.RevisionInvalida:
        controles["esquema"] = _control("FAIL", "CSV ilegible o encabezado/ancho distinto del contrato")
        return
    controles["esquema"] = _control("PASS", "CSV y encabezado válidos", columnas=encabezado)
    try:
        filas = _dominio(ruta)
    except errores.DatosInvalidos:
        controles["dominio"] = _control("FAIL", "El lector rechazó las filas o los valores")
        return
    forma = verificar._forma(filas)
    controles["dominio"] = _control("PASS", "Meses, años, unidades presentes y cantidades válidos", forma=forma)
    resumen = ancap_ventas.resumen(filas)
    meses = {r["anio"] * 12 + r["mes"] - 1 for r in filas}
    primero, ultimo = min(meses), max(meses)
    faltantes = [_mes(i) for i in range(primero, ultimo + 1) if i not in meses]
    nulos = resumen["nulos"]
    controles["cobertura"] = _control(
        "WARNING" if faltantes or nulos else "PASS",
        "Huecos internos o cantidades nulas" if faltantes or nulos else "Ventana observada sin huecos ni nulos",
        desde=_mes(primero),
        hasta=_mes(ultimo),
        meses_ausentes=faltantes,
        cantidades_nulas=nulos,
    )
    edad = ahora.year * 12 + ahora.month - 1 - ultimo
    controles["frescura"] = _control(
        "WARNING" if edad < 0 else "UNKNOWN",
        "El último período es futuro" if edad < 0 else "Sin plazo de publicación documentado",
        ultimo_periodo=_mes(ultimo),
        meses_calendario_desde_ultimo=edad,
    )
    if anterior is None:
        controles["revisiones"] = _control("UNKNOWN", "No se presentó una copia anterior")
        return
    try:
        prev = ruta.parent / "anterior.csv"
        shutil.copyfile(anterior, prev)
        revisiones._leer(prev, ";", "utf-8-sig")
        antes, despues = ruta.parent / "serie-anterior.csv", ruta.parent / "serie-actual.csv"
        _serie_csv(_dominio(prev), antes)
        total = _serie_csv(filas, despues)
        cambios = revisiones.revisadas(antes, despues, clave=("unidad", "anio", "mes"), valor="cantidad", muestra=0)
    except OSError:
        controles["revisiones"] = _control("UNKNOWN", "No se pudo leer o procesar la copia anterior")
        return
    except (errores.DatosInvalidos, UnicodeError):
        controles["revisiones"] = _control("FAIL", "Copia anterior inválida o totales no comparables")
        return
    comunes = total - cambios["nuevas"]
    estado = ("WARNING" if cambios["revisadas"] else "PASS") if comunes else "UNKNOWN"
    controles["revisiones"] = _control(
        estado,
        "Totales por mes y unidad comparados" if comunes else "Sin pares mes/unidad en común",
        anterior_sha256=procedencia.sha256(prev),
        comunes=comunes,
        **{k: cambios[k] for k in ("revisadas", "nuevas", "borradas")},
    )


def _descarga_fallida(error: OSError, controles: dict) -> None:
    causa = error.__cause__
    if isinstance(causa, (red._CuerpoInvalido, http.client.IncompleteRead)):
        controles["accesibilidad"] = _control("PASS", "El servidor respondió")
        controles["integridad"] = _control("FAIL", "Cuerpo vacío o transferencia truncada")
    elif isinstance(causa, (URLError, TimeoutError, ConnectionError)):
        controles["accesibilidad"] = _control("FAIL", "Recurso inaccesible en este intento")
    else:
        controles["accesibilidad"] = _control("UNKNOWN", "Error sin evidencia suficiente de transporte")


def _medir(
    copia: Path | None,
    anterior: Path | None,
    en_red: bool,
    esperado: str | None,
    recurso: dict,
    controles: dict,
    ahora: datetime,
) -> dict | None:
    with tempfile.TemporaryDirectory() as directorio:
        ruta = Path(directorio) / "ventas.csv"
        if en_red:
            try:
                url = ancap_ventas.url_vigente()
                # Id público del recurso CKAN. La URL puede traer una query y no se exporta.
                coincidencia = re.search(r"/resource/([0-9a-fA-F-]{36})/download/", url.split("?", 1)[0])
                recurso["id"] = coincidencia[1].lower() if coincidencia else None
                ancap_ventas.descargar(ruta, url=url)
            except errores.DatosInvalidos:
                controles["accesibilidad"] = _control("UNKNOWN", "El catálogo no identificó el recurso")
                return None
            except OSError as e:
                _descarga_fallida(e, controles)
                return None
            controles["accesibilidad"] = _control("PASS", "Recurso descargado")
        else:
            controles["accesibilidad"] = _control("UNKNOWN", "Control de red no ejecutado")
            try:
                shutil.copyfile(copia, ruta)
            except OSError:
                controles["integridad"] = _control("UNKNOWN", "No se pudo leer la copia local")
                return None
        sello = procedencia.sello(
            LECTOR,
            ruta=ruta,
            bajado=datetime.now(timezone.utc) if en_red else None,
        )
        if not en_red:
            # El mtime de la copia privada no informa cuándo se descargó el original.
            sello["bajado"] = None
        coincide = esperado is None or esperado == sello["sha256"]
        controles["integridad"] = _control(
            "PASS" if coincide and sello["bytes"] else "FAIL",
            "Copia privada sellada" if coincide and sello["bytes"] else "Copia vacía o SHA-256 distinto",
            cotejo_sha256_esperado=None if esperado is None else coincide,
        )
        if controles["integridad"]["estado"] == "PASS":
            _evaluar(ruta, anterior, controles, ahora)
        return sello


def medir(
    *, copia: Path | None = None, anterior: Path | None = None, en_red: bool = False, sha256_esperado: str | None = None
) -> dict:
    """Registra todos los lectores y ejecuta el perfil ANCAP ventas si hay copia o red opt-in."""
    if copia is not None and en_red:
        raise ValueError("elegir una copia local o red")
    if sha256_esperado is not None:
        sha256_esperado = sha256_esperado.lower()
        if len(sha256_esperado) != 64 or set(sha256_esperado) - set("0123456789abcdef"):
            raise ValueError("SHA-256 esperado inválido")
    ahora = datetime.now(timezone.utc)
    mediciones = []
    for lector, fuente in sorted(fuentes.FUENTES.items()):
        motivo = verificar.PENDIENTES.get(lector, "Sin perfil de salud implementado")
        if lector == LECTOR:
            motivo = "Control no ejecutado: falta evidencia previa"
        controles = {c: _control("UNKNOWN", motivo) for c in CONTROLES}
        medicion = {
            "lector": lector,
            "recurso": {"datasets": list(fuente["datasets"]), "archivo": fuente["recurso"], "id": None},
            "parametros": {},
            "controles": controles,
            "sello": None,
        }
        if lector == LECTOR:
            modo = "red" if en_red else "local" if copia is not None else "sin_copia"
            medicion["parametros"] = {
                "modo": modo,
                "dialecto": "CSV ; utf-8-sig",
                "sha256_esperado": sha256_esperado,
                "copia_anterior": anterior is not None,
                "tolerancia_revision": 0,
            }
            if copia is not None or en_red:
                medicion["sello"] = _medir(
                    copia, anterior, en_red, sha256_esperado, medicion["recurso"], controles, ahora
                )
        mediciones.append(medicion)
    informe = {
        "version_esquema": 1,
        "lector_version": __version__,
        "medido_en": ahora.isoformat(timespec="microseconds"),
        "fuentes": mediciones,
    }
    return {**informe, "sha256": _huella(informe)}


def validar(informe: dict) -> None:
    """Verifica versión y huella antes de consumir un informe local."""
    if informe.get("version_esquema") != 1 or informe.get("sha256") != _huella(informe):
        raise ValueError("versión de informe o SHA-256 inválidos")


def comparar(antes: dict, despues: dict) -> dict:
    """Comparación descriptiva por recurso y control, con los parámetros de ambas mediciones."""
    validar(antes)
    validar(despues)
    if datetime.fromisoformat(antes["medido_en"]) > datetime.fromisoformat(despues["medido_en"]):
        raise ValueError("los informes se esperan en orden cronológico")
    a = {r["lector"]: r for r in antes["fuentes"]}
    d = {r["lector"]: r for r in despues["fuentes"]}
    cambios = []
    for lector in sorted(a.keys() & d.keys()):
        fa, fd = a[lector], d[lector]
        controles = {
            c: {"antes": fa["controles"][c], "despues": fd["controles"][c]}
            for c in CONTROLES
            if fa["controles"][c] != fd["controles"][c]
        }
        ha = (fa["sello"] or {}).get("sha256")
        hd = (fd["sello"] or {}).get("sha256")
        if controles or ha != hd or fa["recurso"] != fd["recurso"] or fa["parametros"] != fd["parametros"]:
            cambios.append(
                {
                    "lector": lector,
                    "controles": controles,
                    "recurso_antes": fa["recurso"],
                    "recurso_despues": fd["recurso"],
                    "parametros_antes": fa["parametros"],
                    "parametros_despues": fd["parametros"],
                    "sha256_antes": ha,
                    "sha256_despues": hd,
                }
            )
    return {
        "version_esquema": 1,
        "antes": antes["sha256"],
        "despues": despues["sha256"],
        "medido_antes": antes["medido_en"],
        "medido_despues": despues["medido_en"],
        "lector_version_antes": antes["lector_version"],
        "lector_version_despues": despues["lector_version"],
        "aparecen": sorted(d.keys() - a.keys()),
        "desaparecen": sorted(a.keys() - d.keys()),
        "cambios": cambios,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="accion", required=True)
    medir_cli = sub.add_parser("medir")
    entrada = medir_cli.add_mutually_exclusive_group()
    entrada.add_argument("--copia", type=Path)
    entrada.add_argument("--red", action="store_true")
    medir_cli.add_argument("--anterior", type=Path)
    medir_cli.add_argument("--sha256-esperado")
    comparar_cli = sub.add_parser("comparar")
    comparar_cli.add_argument("antes", type=Path)
    comparar_cli.add_argument("despues", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.accion == "medir":
            resultado = medir(
                copia=args.copia, anterior=args.anterior, en_red=args.red, sha256_esperado=args.sha256_esperado
            )
        else:
            resultado = comparar(*(json.loads(p.read_text(encoding="utf-8")) for p in (args.antes, args.despues)))
    except (OSError, ValueError, KeyError, TypeError) as e:
        parser.error(str(e))
    print(json.dumps(resultado, ensure_ascii=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
