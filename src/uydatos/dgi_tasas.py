"""Tasas de interés mensuales de la DGI: recargo por mora, facilidades y reducida.

La DGI no tiene API: publica una tabla HTML por serie en su página de datos, con el año en curso.
Medido el 13/12/2026, hora de Montevideo:

- mora (Art. 94 C.T.): 12 filas, enero a diciembre de 2026, sin encabezado; la vigencia es texto
  «01 al 31.01.2026» y la tasa va con coma («1,00»). Página completa: 40.798 bytes, sha256
  `19b4813d…`; el fixture versionado es el recorte de su tabla (1.424 bytes, sha256 `86df03d2…`).
- facilidades (Art. 33 C.T.): encabezado «Vigencia | Tasa mensual %», una fila «Año 2026» y 12
  meses: 0,80 de enero a abril y 0,70 de mayo a diciembre. Página completa: 40.525 bytes; fixture,
  el recorte de la tabla (1.198 bytes, sha256 `b7705ec1…`).
- reducida: encabezado «Vigencia | Tasa mensual capitalizable cuatrimestralmente %», «Año 2026» y
  12 meses: 0,90 en enero, 0,80 hasta abril y 0,70 después. Página completa: 40.175 bytes; fixture,
  el recorte de la tabla (1.237 bytes, sha256 `38cb6676…`).

Los fixtures son el recorte de la tabla y no la página entera: las páginas de Drupal traen números
que pueden validar como cédula por azar y el paquete no versiona eso (lo exige `test_privacidad`).

El `?date=` de las páginas de detalle se ignora (probado 1990, 2010 y 2025: siempre el año en curso).
La historia vive solo en los `.ods` y en el ZIP de adjuntos (`…/download/node/field_documento/474`
para mora): este lector no la lee y lo dice en vez de devolver una serie corta que parezca completa.

Las trampas, y por qué el lector las corta
------------------------------------------
1. **La tabla no trae el período como columna**: sale de la vigencia («01 al 31.01.2026») y, en dos
   series, de una fila separadora «Año 2026» que no es un dato y se descarta.
2. **Los números van en formato uruguayo**: coma decimal («0,80»). El valor es un **porcentaje
   mensual**: no se divide por 100 ni se reescala.
3. **Mora no tiene encabezado**: la tabla arranca directo en enero; exigir encabezado habría
   rechazado la serie entera.
4. **El año entero va publicado por adelantado**: diciembre de 2026 ya está en la tabla el
   13/12/2026; un mes futuro no es un dato faltante. Un mes repetido o una vigencia mal formada se
   rechazan.

Uso:
    python -m uydatos.dgi_tasas bajar mora.html mora
    python -m uydatos.dgi_tasas leer mora.html mora
"""

from __future__ import annotations

import argparse
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Optional, Sequence

from uydatos import errores, red, registro
from uydatos.errores import DatosInvalidos

URL = "https://www.gub.uy/direccion-general-impositiva/datos-y-estadisticas/datos"
SERIES = {
    "mora": f"{URL}/tasas-interes-mensual-recargos-art-94-ct-recargo-mora",
    "facilidades": f"{URL}/tasas-interes-mensual-facilidades-art-33o-ct-convenios",
    "reducida": f"{URL}/tasas-interes-mensual-reducida-recargos",
}

_VIGENCIA = re.compile(r"^\d{1,2} al \d{1,2}\.(\d{2})\.(\d{4})$")
_TASA = re.compile(r"^\d{1,2},\d{2}$")
_ANIO = re.compile(r"^Año (\d{4})$")


class DgiTasasInvalido(DatosInvalidos):
    """La página no es una tabla de tasas de la DGI."""


class _Tabla(HTMLParser):
    """Las filas y celdas de la primera tabla de una página, como texto normalizado."""

    def __init__(self) -> None:
        super().__init__()
        self.filas: list[list[str]] = []
        self._fila: Optional[list[str]] = None
        self._celda: Optional[list[str]] = None

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag == "tr":
            self._fila = []
        elif tag in ("td", "th") and self._fila is not None:
            self._celda = []

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self._celda is not None:
            if self._fila is not None:
                self._fila.append(" ".join("".join(self._celda).split()))
            self._celda = None
        elif tag == "tr" and self._fila is not None:
            if self._fila:
                self.filas.append(self._fila)
            self._fila = None

    def handle_data(self, data: str) -> None:
        if self._celda is not None:
            self._celda.append(data)


def _serie_valida(serie: str) -> str:
    if serie not in SERIES:
        raise DgiTasasInvalido(f"serie {serie!r}: las medidas son {', '.join(SERIES)}")
    return serie


def descargar(destino: Path, serie: str = "mora") -> Path:
    """Baja la página de la serie a `destino`. **Única función que sale a la red.**"""
    return red.bajar(SERIES[_serie_valida(serie)], Path(destino))


def _tabla_de(raw: str, ruta: Path) -> list[list[str]]:
    parser = _Tabla()
    parser.feed(raw)
    if not parser.filas:
        raise DgiTasasInvalido(f"{ruta.name}: no se encontró ninguna tabla")
    if len(parser.filas[0]) < 2:
        raise DgiTasasInvalido(f"{ruta.name}: la primera tabla no tiene dos columnas ({parser.filas[0]!r})")
    return parser.filas


def leer(ruta: Path, serie: str = "mora") -> list[dict]:
    """La serie del archivo: `[{"periodo": "AAAA-MM", "tasa": float}, ...]`, ordenada por mes.

    La `tasa` es el **porcentaje mensual tal como lo publica la DGI** (0,80 es 0,80 %), no una
    fracción. Devuelve los meses que la tabla trae; no completa el año si falta alguno.
    """
    _serie_valida(serie)
    ruta = Path(ruta)
    raw = ruta.read_bytes()
    try:
        texto = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise DgiTasasInvalido(f"{ruta.name}: no es UTF-8 (empieza con {raw[:40]!r})") from None
    filas = _tabla_de(texto, ruta)
    valores: dict[tuple[int, int], float] = {}
    anio_declarado: Optional[int] = None
    for n, fila in enumerate(filas, 1):
        if len(fila) == 1 and _ANIO.match(fila[0]):
            anio_declarado = int(_ANIO.match(fila[0]).group(1))  # type: ignore[union-attr]
            continue
        if fila[0].lower() == "vigencia":
            continue
        if len(fila) != 2:
            raise DgiTasasInvalido(f"{ruta.name}: fila {n} con {len(fila)} celdas: {fila!r}")
        vigencia, tasa = fila
        m = _VIGENCIA.match(vigencia)
        if not m:
            raise DgiTasasInvalido(f"{ruta.name}: fila {n}, vigencia {vigencia!r} no es «dd al dd.MM.aaaa»")
        mes, anio = int(m.group(1)), int(m.group(2))
        if not 1 <= mes <= 12:
            raise DgiTasasInvalido(f"{ruta.name}: fila {n}, mes {mes} fuera de 1-12 en {vigencia!r}")
        if anio_declarado is not None and anio != anio_declarado:
            raise DgiTasasInvalido(f"{ruta.name}: fila {n} es de {anio} y la tabla declara {anio_declarado}")
        if not _TASA.match(tasa):
            raise DgiTasasInvalido(f"{ruta.name}: fila {n}, tasa {tasa!r} no es «d,dd»")
        if (anio, mes) in valores:
            raise DgiTasasInvalido(f"{ruta.name}: {anio}-{mes:02d} aparece dos veces")
        valores[(anio, mes)] = float(tasa.replace(",", "."))
    if not valores:
        raise DgiTasasInvalido(f"{ruta.name}: la tabla no trae ninguna tasa")
    return [{"periodo": f"{anio}-{mes:02d}", "tasa": valores[(anio, mes)]} for anio, mes in sorted(valores)]


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.dgi_tasas", description=__doc__.splitlines()[0])
    ap.add_argument("orden", choices=["bajar", "leer"])
    ap.add_argument("archivo", type=Path)
    ap.add_argument("serie", nargs="?", default="mora", choices=sorted(SERIES))
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(f"bajado {descargar(args.archivo, args.serie)}")
        return 0
    serie = leer(args.archivo, args.serie)
    print(f"{args.serie}: {len(serie)} meses, {serie[0]['periodo']} a {serie[-1]['periodo']}")
    for punto in serie[-3:]:
        print(f"  {punto['periodo']}: {punto['tasa']:.2f} %")
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "dgi_tasas",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-13",
    "trampa": (
        "La tabla HTML trae el año en curso completo (diciembre incluido por adelantado), el período sale "
        "de la vigencia «01 al 31.01.2026» y el valor es un porcentaje mensual con coma; la historia solo "
        "está en los .ods y no se lee."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """Los meses de la tasa de mora del año en curso: 12 el 13/12/2026; cero no es una fuente sana."""
    ruta = descargar(d / "mora.html", "mora")
    return {"ruta": ruta, **registro.forma(leer(ruta, "mora"))}
