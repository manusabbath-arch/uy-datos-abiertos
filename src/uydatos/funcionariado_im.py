"""Datos del funcionariado activo de la Intendencia de Montevideo, por año.

## 1. La fuente

Dataset `intendencia-montevideo-datos-funcionariado` del catálogo nacional
(`29c1de45-57c9-4ecf-ad12-c53fd107217a`), publicado por la Intendencia en
`ckan-data.montevideo.gub.uy`. Cada año trae dos CSV y un metadato TXT:

- `Datos demográficos del funcionariado - AAAA`: columnas `sexo,rango_etario,periodo,cant_func`.
- `Datos sobre los vínculos laborales del funcionariado - AAAA`: columnas
  `cod_dependencia,nom_dependencia,escalafon,reg_contratacion,periodo,cant_func`.

Los recursos se descubren por el nombre del recurso y su año, nunca por UUID. Los metadatos dicen que
es **funcionariado activo** (excluye inactivos por cargo reservado, incapacidad, etc.), que `sexo` es
biológico y no identidad de género, que `rango_etario` agrupa de a cinco años y que `dependencia` es
departamento o municipio.

## 2. La medición (2026-12-21, hora de Montevideo)

- Demográficos 2026: **6.726 bytes**, sha256 `c8ce3bf9df4e48d97ab6272fbd61c0b4804facc9df24f35dffa09d36271148ed`,
  **198 filas** de datos, UTF-8 sin BOM, coma, LF. 2 sexos, 9 franjas etarias, 11 meses de 2026-01 a
  2026-11 (18 filas por mes), `cant_func` de 4 a 1.378.
- Vínculos 2026: **301.581 bytes**, sha256 `2aaae60c08936a340a26ff8f2423131b822bb8a06026711d505a11f636e7678a`,
  **3.817 filas** de datos, UTF-8 sin BOM, coma, LF. 23 dependencias, 23 escalafones, 7 regímenes,
  11 meses de 2026-01 a 2026-11 (340 a 356 filas por mes), `cant_func` de 1 a 1.019.
- 2025 tiene el mismo esquema: 202 filas demográficas y 3.797 de vínculos, también de enero a
  noviembre. El catálogo modificó los recursos el 2026-12-20.
- Metadato: 1.336 bytes, sha256 `96b6ecb42ed49e8b747f4a228c47959ecc558457f7a2c21b55d65cdfb3814ac1`, UTF-8.

## 3. Las trampas

- **Los totales de las dos tablas no coinciden.** En 2026-01, demográficos suma **7.977** funcionarios
  y vínculos **7.998** (21 más); en 2026-11, 7.894 contra 7.914 (20 más). Las dos tablas se leen
  separadas: no se cruzan, no se suman entre sí ni se fuerza una a la otra.
- **Hay un recurso por año y por tabla**, con nombres con acentos y año al final. Un año nuevo se
  descubre solo; un recurso de datos sin año o un par incompleto se rechaza. El metadato y cualquier
  recurso ajeno se ignoran.
- **`cod_dependencia` es un código, no una cantidad**: se devuelve como texto para no perder ceros a
  la izquierda ni confundirlo con `cant_func`. El mapeo código -> nombre es uno a uno en 2026.
- **Los conteos no son cero cuando falta la fila**: la fuente publica solo combinaciones existentes
  (por ejemplo, 340 filas en 2026-03 contra 356 en 2026-11). Una combinación ausente no se completa
  con 0.
- **No hay PII**: son tablas agregadas por sexo/franja y por dependencia/escalafón/régimen.

## 4. El contrato

Rechaza con `FuncionariadoInvalido`: columnas faltantes, sobrantes o en otro orden, una fila con otro
ancho, `periodo` que no sea `AAAA-MM` válido, `cant_func` no numérico o negativo, campos de texto
vacíos, un archivo que no es UTF-8 o sin filas, y un recurso anual duplicado o incompleto. Una línea
totalmente vacía se saltea y se cuenta.

## 5. La salida

`leer_demograficos()` y `leer_vinculos()` devuelven las filas tipadas (`cant_func` entero,
`cod_dependencia` texto), los períodos y el sello de procedencia. `resumen()` agrega los extremos de
`cant_func` por tabla. `sello()` arma el sello de una copia. `descargar()` baja los años pedidos (o
todos) por `uydatos.red`.

    python -m uydatos.funcionariado_im bajar datos/funcionariado 2026
    python -m uydatos.funcionariado_im resumen datos/funcionariado/demograficos_2026.csv demograficos
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any, Optional, Sequence

from uydatos import catalogo, errores, procedencia, red, registro
from uydatos.errores import DatosInvalidos

ACCIONES = catalogo.ACCIONES
DATASET = "intendencia-montevideo-datos-funcionariado"
FICHA = f"https://catalogodatos.gub.uy/dataset/{DATASET}"
CODIFICACION = "utf-8-sig"
TABLAS = ("demograficos", "vinculos")
COLUMNAS = {
    "demograficos": ["sexo", "rango_etario", "periodo", "cant_func"],
    "vinculos": [
        "cod_dependencia",
        "nom_dependencia",
        "escalafon",
        "reg_contratacion",
        "periodo",
        "cant_func",
    ],
}

_PERIODO = re.compile(r"^(\d{4})-(\d{2})$")
_ENTERO = re.compile(r"^[0-9]+$")
_EXTENSION = re.compile(r"\.(?:csv|txt)$", re.IGNORECASE)


class FuncionariadoInvalido(DatosInvalidos):
    """Las tablas del funcionariado no tienen la forma medida o un dato no cumple el contrato."""


def _plano(texto: str) -> str:
    """Minúsculas, sin acentos y con separadores normalizados, para leer nombres de recurso."""
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def _clasificar(recurso: dict) -> Optional[tuple[str, int]]:
    """`(tabla, año)` de un recurso según su nombre o el archivo de la URL, o `None` si no es dato."""
    url = (recurso.get("url") or "").split("?", 1)[0]
    candidatos = [recurso.get("name") or "", url.rsplit("/", 1)[-1]]
    sin_anio: Optional[str] = None
    for candidato in candidatos:
        clave = _plano(_EXTENSION.sub("", candidato.strip()))
        if "demografic" in clave:
            tabla = "demograficos"
        elif "vinculo" in clave:
            tabla = "vinculos"
        else:
            continue
        m = re.search(r"(?:^|\s)(\d{4})$", clave)
        if m:
            return tabla, int(m[1])
        sin_anio = tabla
    if sin_anio is not None:
        raise FuncionariadoInvalido(f"{DATASET}: recurso de {sin_anio} sin año en el nombre: {recurso.get('name')!r}")
    return None


def recursos_vigentes() -> dict[int, dict[str, dict]]:
    """Los recursos anuales del dataset, por año y tabla. **Sale a la red.**

    Devuelve `{año: {"demograficos": ficha, "vinculos": ficha}}` en orden de año. El año y la tabla
    salen del nombre del recurso o del archivo de su URL. Un recurso ajeno se ignora; un par
    incompleto o un recurso repetido se rechaza.
    """
    paquete = catalogo.accion("package_show", base=ACCIONES, id=DATASET)
    por_anio: dict[int, dict[str, dict]] = {}
    for r in paquete.get("resources") or []:
        clasificado = _clasificar(r)
        if clasificado is None:
            continue
        tabla, anio = clasificado
        archivo = (r.get("url") or "").split("?", 1)[0].rsplit("/", 1)[-1]
        ficha = {
            "recurso": r.get("id") or "",
            "nombre": (r.get("name") or "").strip(),
            "archivo": archivo,
            "url": r.get("url") or "",
            "bytes": r.get("size"),
            "modificado": r.get("last_modified") or r.get("metadata_modified") or "",
        }
        tablas_anio = por_anio.setdefault(anio, {})
        if tabla in tablas_anio:
            raise FuncionariadoInvalido(
                f"{DATASET}: más de un recurso para {tabla} de {anio}: {tablas_anio[tabla]['archivo']!r} y {archivo!r}"
            )
        tablas_anio[tabla] = ficha
    if not por_anio:
        raise FuncionariadoInvalido(f"{DATASET}: no se encontró ningún recurso de datos")
    for anio in sorted(por_anio):
        faltan = [tabla for tabla in TABLAS if tabla not in por_anio[anio]]
        if faltan:
            raise FuncionariadoInvalido(f"{DATASET}: para {anio} no se encontró el recurso de {faltan}")
    return {anio: por_anio[anio] for anio in sorted(por_anio)}


def _bajar_anios(vigentes: dict[int, dict[str, dict]], destino: Path, anios: Sequence[int]) -> dict[str, Path]:
    salida: dict[str, Path] = {}
    for a in anios:
        for tabla in TABLAS:
            ruta = destino / f"{tabla}_{a}.csv"
            salida[f"{tabla}_{a}"] = red.bajar(vigentes[a][tabla]["url"], ruta)
    return salida


def descargar(destino: Path, anio: Optional[int] = None) -> dict[str, Path]:
    """Baja a `destino` los dos CSV de un año, o de todos si `anio` es `None`. **Sale a la red.**

    Los archivos se llaman `demograficos_AAAA.csv` y `vinculos_AAAA.csv`. Devuelve las rutas por
    `tabla_AAAA`. Un año sin recursos publicados se rechaza.
    """
    destino = Path(destino)
    vigentes = recursos_vigentes()
    try:
        anios = sorted(vigentes) if anio is None else [int(anio)]
    except (TypeError, ValueError):
        raise FuncionariadoInvalido(f"año inválido {anio!r}; se espera un entero AAAA") from None
    faltan = [a for a in anios if a not in vigentes]
    if faltan:
        raise FuncionariadoInvalido(f"{DATASET}: no hay recursos para el año {faltan}; hay {sorted(vigentes)}")
    return _bajar_anios(vigentes, destino, anios)


def _periodo(texto: str, ruta: Path, n: int) -> str:
    t = texto.strip()
    m = _PERIODO.match(t)
    if not m:
        raise FuncionariadoInvalido(f"{ruta.name} fila {n}: periodo ilegible {texto!r}; se esperaba AAAA-MM")
    try:
        date(int(m[1]), int(m[2]), 1)
    except ValueError:
        raise FuncionariadoInvalido(f"{ruta.name} fila {n}: periodo imposible {texto!r}") from None
    return t


def _texto(texto: str, campo: str, ruta: Path, n: int) -> str:
    t = texto.strip()
    if not t:
        raise FuncionariadoInvalido(f"{ruta.name} fila {n}: {campo} vacío")
    return t


def _entero(texto: str, ruta: Path, n: int) -> int:
    t = texto.strip()
    if not _ENTERO.match(t):
        raise FuncionariadoInvalido(f"{ruta.name} fila {n}: cant_func no numérico o negativo: {texto!r}")
    return int(t)


def _leer_tabla(ruta: Path, tabla: str) -> dict:
    ruta = Path(ruta)
    if not ruta.is_file():
        raise FuncionariadoInvalido(f"{ruta}: el archivo no está en el disco")
    columnas = COLUMNAS[tabla]
    filas: list[dict] = []
    vacias = 0
    try:
        with ruta.open(encoding=CODIFICACION, newline="") as f:
            lector = csv.reader(f, strict=True)
            try:
                encabezado = [c.strip() for c in next(lector)]
            except StopIteration:
                raise FuncionariadoInvalido(f"{ruta.name}: archivo vacío") from None
            if encabezado != columnas:
                faltan = [c for c in columnas if c not in encabezado]
                sobran = [c for c in encabezado if c not in columnas]
                if faltan or sobran:
                    raise FuncionariadoInvalido(f"{ruta.name}: columnas inesperadas: faltan {faltan} y sobran {sobran}")
                raise FuncionariadoInvalido(
                    f"{ruta.name}: columnas en orden inesperado {encabezado}, se esperaban {columnas}"
                )
            for n, c in enumerate(lector, start=2):
                if not c or not any(valor.strip() for valor in c):
                    vacias += 1
                    continue
                if len(c) != len(columnas):
                    raise FuncionariadoInvalido(
                        f"{ruta.name} fila {n}: {len(c)} columnas, se esperaban {len(columnas)}"
                    )
                d = dict(zip(columnas, c))
                if tabla == "demograficos":
                    filas.append(
                        {
                            "sexo": _texto(d["sexo"], "sexo", ruta, n),
                            "rango_etario": _texto(d["rango_etario"], "rango_etario", ruta, n),
                            "periodo": _periodo(d["periodo"], ruta, n),
                            "cant_func": _entero(d["cant_func"], ruta, n),
                        }
                    )
                else:
                    filas.append(
                        {
                            "cod_dependencia": _texto(d["cod_dependencia"], "cod_dependencia", ruta, n),
                            "nom_dependencia": _texto(d["nom_dependencia"], "nom_dependencia", ruta, n),
                            "escalafon": _texto(d["escalafon"], "escalafon", ruta, n),
                            "reg_contratacion": _texto(d["reg_contratacion"], "reg_contratacion", ruta, n),
                            "periodo": _periodo(d["periodo"], ruta, n),
                            "cant_func": _entero(d["cant_func"], ruta, n),
                        }
                    )
    except UnicodeDecodeError as exc:
        raise FuncionariadoInvalido(f"{ruta.name}: no es UTF-8: {exc}") from exc
    except csv.Error as exc:
        raise FuncionariadoInvalido(f"{ruta.name}: CSV inválido: {exc}") from exc
    if not filas:
        raise FuncionariadoInvalido(f"{ruta.name}: archivo sin filas de datos")
    periodos = sorted({fila["periodo"] for fila in filas})
    return {
        "tabla": tabla,
        "filas": filas,
        "vacias": vacias,
        "periodos": periodos,
        "desde": periodos[0],
        "hasta": periodos[-1],
        "procedencia": procedencia.sello(
            f"Intendencia de Montevideo — funcionariado ({tabla})", ruta=ruta, filas=len(filas)
        ),
    }


@errores.lectura(FuncionariadoInvalido)
def leer_demograficos(ruta: Path) -> dict:
    """Lee el CSV de datos demográficos del funcionariado. No sale a la red."""
    return _leer_tabla(ruta, "demograficos")


@errores.lectura(FuncionariadoInvalido)
def leer_vinculos(ruta: Path) -> dict:
    """Lee el CSV de vínculos laborales del funcionariado. No sale a la red."""
    return _leer_tabla(ruta, "vinculos")


@errores.lectura(FuncionariadoInvalido)
def leer(ruta: Path, tabla: str) -> dict:
    """Lee una de las dos tablas (`demograficos` o `vinculos`) según `tabla`. No sale a la red."""
    if tabla not in TABLAS:
        raise FuncionariadoInvalido(f"tabla desconocida {tabla!r}; hay {list(TABLAS)}")
    return _leer_tabla(ruta, tabla)


def resumen(leido: Any) -> dict:
    """Cantidad de filas, períodos y extremos de `cant_func` de una tabla leída."""
    filas = leido["filas"] if isinstance(leido, dict) and "filas" in leido else list(leido)
    if not filas:
        raise FuncionariadoInvalido("resumen() necesita al menos una fila: la tabla vino vacía")
    cantidades = [fila["cant_func"] for fila in filas]
    periodos = sorted({fila["periodo"] for fila in filas})
    return {
        "tabla": leido.get("tabla") if isinstance(leido, dict) else None,
        "filas": len(filas),
        "periodos": len(periodos),
        "desde": periodos[0],
        "hasta": periodos[-1],
        "min_cant_func": min(cantidades),
        "max_cant_func": max(cantidades),
        "vacias": leido.get("vacias", 0) if isinstance(leido, dict) else 0,
    }


def sello(tabla: str, ruta: Path, filas: Any = None, *, url: Optional[str] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia de una tabla. No sale a la red: la URL se pasa explícita."""
    if tabla not in TABLAS:
        raise FuncionariadoInvalido(f"tabla desconocida {tabla!r}; hay {list(TABLAS)}")
    if filas is not None and not isinstance(filas, int):
        filas = len(filas["filas"] if isinstance(filas, dict) else filas)
    return procedencia.sello(
        f"Intendencia de Montevideo — funcionariado ({tabla})", ruta=Path(ruta), url=url, filas=filas
    )


REGISTRO: registro.Fuente = {
    "lector": "funcionariado_im",
    "tipo": "catalogo",
    "datasets": (DATASET,),
    "recurso": None,
    "medido": "2026-12-21",
    "trampa": (
        "Dos tablas anuales sin PII cuyos totales por mes no coinciden (2026-01: 7.977 contra 7.998); "
        "el año y la tabla salen del nombre del recurso y una combinación ausente no es un cero."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """El adaptador del informe semanal (`uydatos.verificar`): baja el año más nuevo y valida ambas tablas."""
    vigentes = recursos_vigentes()
    anio = max(vigentes)
    rutas = _bajar_anios(vigentes, Path(d), [anio])
    demograficos = leer_demograficos(rutas[f"demograficos_{anio}"])
    vinculos = leer_vinculos(rutas[f"vinculos_{anio}"])
    return {
        "ruta": Path(d),
        "filas": len(demograficos["filas"]) + len(vinculos["filas"]),
        "columnas": [f"demograficos.{c}" for c in COLUMNAS["demograficos"]]
        + [f"vinculos.{c}" for c in COLUMNAS["vinculos"]],
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.funcionariado_im", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja los dos CSV de un año, o de todos (sale a la red)")
    b.add_argument("destino", type=Path)
    b.add_argument("anio", nargs="?", type=int)
    r = sub.add_parser("resumen", help="filas, períodos y extremos de un CSV")
    r.add_argument("archivo", type=Path)
    r.add_argument("tabla", choices=TABLAS)
    args = ap.parse_args(argv)
    try:
        if args.orden == "bajar":
            for clave, ruta in sorted(descargar(args.destino, args.anio).items()):
                print(f"{clave:20} {ruta}")
            return 0
        leido = leer(args.archivo, args.tabla)
        res = resumen(leido)
        print(
            f"{res['tabla']}: {res['filas']} filas de {res['desde']} a {res['hasta']} "
            f"· {res['periodos']} períodos · cant_func {res['min_cant_func']}..{res['max_cant_func']}"
        )
        print(procedencia.como_linea(leido["procedencia"]))
        return 0
    except (FuncionariadoInvalido, catalogo.CatalogoInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(errores.correr(main))
