"""Horarios de ómnibus interdepartamentales e internacionales de la DNT (MTOP).

## 1. La fuente

Dataset `ministerio-de-transporte-y-obras-publicas-horarios-de-omnibus-en-lineas-interdepartamentales`
del catálogo nacional (`catalogodatos.gub.uy`, UUID `1d50ccf7-121d-48a7-951e-28a02858d24e`). Publica
la Dirección Nacional de Transporte (DNT) del Ministerio de Transporte y Obras Públicas (MTOP): los
horarios autorizados de servicios regulares interdepartamentales (corta, media y larga distancia),
internacionales y conexiones fluviales. Se resuelve por catálogo y por el título del recurso
(`NOMBRE_RECURSO`); el CSV bajado se guarda como `horarios_largadistancia_dnt.csv`. El mismo dataset
trae además `horarios_metropolitanos_dnt.csv` (10 MB) y recursos auxiliares de códigos, que este
lector no consume. Se actualiza por temporada y los horarios tienen vigencia declarada.

## 2. La medición (2026-12-19, hora de Montevideo)

Se bajó entero el CSV: **1.342.543 bytes**, sha256
`4b323373574fff1cf76c473c3e2dc78d02b1bcbf1d5765b06b143906bd12cf7c`, **8.301 líneas** (encabezado y
**8.300 filas de datos**), con fin de línea CRLF y **8.300 filas de 20 columnas** (ninguna con otro
ancho). Codificación **cp1252 / Latin-1** (316 filas con caracteres no ASCII: `º` = 0xBA, `Ñ` = 0xD1),
delimitador `;`, sin BOM, sin comillas ni celdas vacías. Todas las fechas `F.Inicio` son `2026-12-19`
y `F.Fin` toma tres valores (`2027-02-14`, `2027-02-15`, `2027-02-28`). 58 empresas, 258 `Cod_Linea`,
1.203 `Id.Turno` distintos, 26 departamentos en origen y destino (25 en `Depto.Lugar`), 51
combinaciones de `Dias` y 160 `Recorrido` distintos; ningún duplicado exacto de fila.

## 3. Las trampas

- **La codificación es cp1252, no UTF-8.** `Bº. LAS FLORES` (byte 0xBA) y `EL NORTEÑO` / `NUÑEZ T. Y
  T.` (byte 0xD1) fallan al decodificar como UTF-8 o se vuelven texto roto. Se decodifica explícitamente
  como cp1252 y un byte inválido se rechaza.
- **`Id.Turno` no es una clave única.** Se repite en las paradas de un mismo servicio: 1.203 valores
  distintos en 8.300 filas, hasta 18 filas por turno. La combinación `(Cod_Empresa, Cod_Linea,
  Id.Turno, F.Inicio)` tampoco identifica una fila: es el servicio con sus paradas. Incluso agregando
  `Cod_Lugar` hay un repetido real: dos filas de `CHADRE` (`Id.Turno` 8483, `Cod_Lugar` 77, `FLORIDA`)
  con horas distintas (01:25 y 01:35). El lector **no deduplica** ni ordena: conserva todas las filas
  en el orden de la fuente.
- **`Recorrido` y `Dias` son listas separadas por coma.** `Recorrido` trae tramos como `1,3` o
  `INTERB.,10,9,8,80,12,6,12,5,14,3` (hasta 11 elementos) y los tokens pueden llevar punto. `Dias`
  usa solo los códigos medidos `Lu,Ma,Mi,Ju,Vi,Sa,Do,Fe`; **`Fe` es feriado** (5.940 filas lo traen).
  No hay espacios entre tokens. Se devuelven como tuplas.
- **Hay destinos internacionales.** `Depto.Destino` no es solo un departamento uruguayo: trae
  `BUENOS AIRES`, `CORDOBA`, `ASUNCION`, `ENTRE RIOS`, `MENDOZA`, `RIO GRANDE DO SUL` y `SANTA
  CATARINA` (53 filas), en mayúsculas y sin tildes. No se valida contra una lista de departamentos.
- **Una llegada puede parecer anterior a la salida.** `CAUVI` sale 21:30 y llega 05:00, y una parada
  intermedia de `CHADRE` (salida 22:30, llegada 06:30) es a las 00:15. La fuente no trae desfase de
  día: se devuelven las horas tal cual, sin inferir si la parada es del día siguiente.
- **Los códigos admiten cero.** `Id.Turno`, `Cod_Empresa`, `Cod_Linea`, `Cod_Origen`, `Cod_Destino` y
  `Cod_Lugar` son enteros no negativos; 0 aparece en los códigos de origen, destino y lugar (por
  ejemplo 62, 100, 102 no son necesariamente únicos de un nombre).

## 4. El contrato

Encabezado exacto de 20 columnas (`COLUMNAS`), cada fila con 20 campos, sin celdas vacías:
`F.Inicio` y `F.Fin` en `AAAA-MM-DD` y fechas válidas con `F.Inicio <= F.Fin`; `H.Salida`,
`H.Llegada` y `Hora` en `HH:MM` (00:00 a 23:59); los seis códigos como enteros decimales no
negativos; `Recorrido` como lista no vacía de elementos no vacíos; `Dias` como lista no vacía de
códigos de `DIAS`, sin repetidos. Cualquier columna inesperada o faltante, fila con otro ancho,
celda vacía, fecha u hora ilegible o imposible, rango de vigencia al revés, código no entero, día
desconocido o repetido, elemento vacío en `Recorrido`, archivo ausente, vacío o sin filas, y bytes
que no son cp1252 se rechazan con `MtopOmnibusInvalido` (hereda de `DatosInvalidos`). Las líneas en
blanco se saltean y se cuentan en `vacias`.

## 5. La salida

`leer()` devuelve `filas` (en el orden de la fuente, una por parada, con fechas `date`, horas `time`,
códigos `int`, `recorrido` y `dias` como tuplas), `empresas` y `vacias`. `filtrar()` acepta el
resultado o una lista de filas y filtra por `empresa`, `depto_origen`, `depto_destino`, `lugar`,
`depto_lugar`, `dia` (código `Lu`..`Fe` o nombre, `Fe` = feriado) y `feriado` booleano, sin asumir
unicidad de `Id.Turno`. `resumen()` cuenta filas, empresas, departamentos, turnos y filas con
feriado, y da las fechas extremas de vigencia. `sello()` cierra con `uydatos.procedencia`: fuente,
URL, fecha de la copia, sha256, bytes y filas.

    python -m uydatos.mtop_omnibus bajar datos/mtop_omnibus
    python -m uydatos.mtop_omnibus resumen datos/mtop_omnibus/horarios_largadistancia_dnt.csv
    python -m uydatos.mtop_omnibus filas datos/mtop_omnibus/horarios_largadistancia_dnt.csv --empresa COPSA \\
--dia Fe

## 6. La red

Sale solo por `uydatos.red` y pregunta la URL al catálogo (`uydatos.catalogo`): no fija URLs ni llama
a `urllib` por su cuenta.

## 7. Los tests

`tests/test_mtop_omnibus.py` usa un recorte real de 36 filas en los bytes originales cp1252 (con
`Bº. LAS FLORES`, `EL NORTEÑO`, `BUENOS AIRES`, filas con y sin `Fe` y el par repetido de FLORIDA),
además de un test marcado `red` contra el catálogo real.

## 8. El registro

Se declara en `REGISTRO` en este módulo, con `verificar_fuente`, para que `fuentes`, `verificar` y
`python -m uydatos` lo descubran sin tocar tablas centrales.
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any, Optional, Sequence

from uydatos import catalogo, errores, procedencia, red, registro
from uydatos.errores import DatosInvalidos

DATASET = "ministerio-de-transporte-y-obras-publicas-horarios-de-omnibus-en-lineas-interdepartamentales"
NOMBRE_RECURSO = "Interdepartamentales nacionales e internacionales"
NOMBRE_ARCHIVO = "horarios_largadistancia_dnt.csv"
CODIFICACION = "cp1252"

COLUMNAS = [
    "Empresa",
    "Origen",
    "Depto.Origen",
    "Destino",
    "Depto.Destino",
    "H.Salida",
    "H.Llegada",
    "Recorrido",
    "Dias",
    "Lugar",
    "Depto.Lugar",
    "Hora",
    "F.Inicio",
    "F.Fin",
    "Id.Turno",
    "Cod_Empresa",
    "Cod_Linea",
    "Cod_Origen",
    "Cod_Destino",
    "Cod_Lugar",
]

DIAS = ("Lu", "Ma", "Mi", "Ju", "Vi", "Sa", "Do", "Fe")

_ALIAS_DIAS = {
    "lu": "Lu",
    "lunes": "Lu",
    "ma": "Ma",
    "martes": "Ma",
    "mi": "Mi",
    "miercoles": "Mi",
    "ju": "Ju",
    "jueves": "Ju",
    "vi": "Vi",
    "viernes": "Vi",
    "sa": "Sa",
    "sabado": "Sa",
    "do": "Do",
    "domingo": "Do",
    "fe": "Fe",
    "feriado": "Fe",
    "feriados": "Fe",
}

_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_HORA = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")
_ENTERO = re.compile(r"^\d+$")


class MtopOmnibusInvalido(DatosInvalidos):
    """El CSV de horarios de la DNT no tiene la forma medida o un dato no cumple el contrato."""


def _clave(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", "", t)).strip()


def _fecha(texto: str, campo: str, ruta: Path, n: int):
    if not _FECHA.match(texto):
        raise MtopOmnibusInvalido(f"{ruta.name} fila {n}: fecha ilegible en {campo}: {texto!r}; se esperaba AAAA-MM-DD")
    try:
        return datetime.strptime(texto, "%Y-%m-%d").date()
    except ValueError:
        raise MtopOmnibusInvalido(f"{ruta.name} fila {n}: fecha imposible en {campo}: {texto!r}") from None


def _hora(texto: str, campo: str, ruta: Path, n: int):
    if not _HORA.match(texto):
        raise MtopOmnibusInvalido(f"{ruta.name} fila {n}: hora ilegible en {campo}: {texto!r}; se esperaba HH:MM")
    return datetime.strptime(texto, "%H:%M").time()


def _entero(texto: str, campo: str, ruta: Path, n: int) -> int:
    if not _ENTERO.match(texto):
        raise MtopOmnibusInvalido(f"{ruta.name} fila {n}: {campo} no es un entero: {texto!r}")
    return int(texto)


def _dias(texto: str, ruta: Path, n: int) -> tuple[str, ...]:
    tokens = tuple(texto.split(","))
    if any(not t for t in tokens):
        raise MtopOmnibusInvalido(f"{ruta.name} fila {n}: Dias tiene un elemento vacío: {texto!r}")
    for t in tokens:
        if t not in DIAS:
            raise MtopOmnibusInvalido(f"{ruta.name} fila {n}: Dias trae un día desconocido {t!r}; hay {list(DIAS)}")
    if len(set(tokens)) != len(tokens):
        raise MtopOmnibusInvalido(f"{ruta.name} fila {n}: Dias repite un día: {texto!r}")
    return tokens


def _recorrido(texto: str, ruta: Path, n: int) -> tuple[str, ...]:
    tokens = tuple(texto.split(","))
    if any(not t.strip() for t in tokens):
        raise MtopOmnibusInvalido(f"{ruta.name} fila {n}: Recorrido tiene un elemento vacío: {texto!r}")
    return tokens


@errores.lectura(MtopOmnibusInvalido)
def leer(ruta: Path) -> dict:
    """Lee el CSV de la DNT y devuelve `filas` en el orden de la fuente (ver el docstring del módulo)."""
    ruta = Path(ruta)
    if not ruta.is_file():
        raise MtopOmnibusInvalido(f"{ruta}: el archivo no está en el disco")
    try:
        texto = ruta.read_bytes().decode(CODIFICACION)
    except UnicodeDecodeError:
        raise MtopOmnibusInvalido(f"{ruta.name}: no es {CODIFICACION} (el archivo medido es Latin-1)") from None
    lector = csv.reader(io.StringIO(texto, newline=""), delimiter=";")
    try:
        encabezado = [c.strip() for c in next(lector)]
    except StopIteration:
        raise MtopOmnibusInvalido(f"{ruta.name}: archivo vacío") from None
    if encabezado != COLUMNAS:
        faltan = sorted(set(COLUMNAS) - set(encabezado))
        sobran = sorted(set(encabezado) - set(COLUMNAS))
        raise MtopOmnibusInvalido(f"{ruta.name}: columnas inesperadas; faltan {faltan} y sobran {sobran}")
    filas: list[dict] = []
    vacias = 0
    for n, c in enumerate(lector, start=2):
        if not c or all(not x.strip() for x in c):
            vacias += 1
            continue
        if len(c) != len(COLUMNAS):
            raise MtopOmnibusInvalido(f"{ruta.name} fila {n}: {len(c)} columnas, se esperaban {len(COLUMNAS)}")
        d = {col: val.strip() for col, val in zip(COLUMNAS, c)}
        for col in COLUMNAS:
            if not d[col]:
                raise MtopOmnibusInvalido(f"{ruta.name} fila {n}: {col} vacío")
        f_inicio = _fecha(d["F.Inicio"], "F.Inicio", ruta, n)
        f_fin = _fecha(d["F.Fin"], "F.Fin", ruta, n)
        if f_inicio > f_fin:
            raise MtopOmnibusInvalido(f"{ruta.name} fila {n}: F.Inicio {f_inicio} es posterior a F.Fin {f_fin}")
        filas.append(
            {
                "empresa": d["Empresa"],
                "origen": d["Origen"],
                "depto_origen": d["Depto.Origen"],
                "destino": d["Destino"],
                "depto_destino": d["Depto.Destino"],
                "h_salida": _hora(d["H.Salida"], "H.Salida", ruta, n),
                "h_llegada": _hora(d["H.Llegada"], "H.Llegada", ruta, n),
                "recorrido": _recorrido(d["Recorrido"], ruta, n),
                "dias": _dias(d["Dias"], ruta, n),
                "lugar": d["Lugar"],
                "depto_lugar": d["Depto.Lugar"],
                "hora": _hora(d["Hora"], "Hora", ruta, n),
                "f_inicio": f_inicio,
                "f_fin": f_fin,
                "id_turno": _entero(d["Id.Turno"], "Id.Turno", ruta, n),
                "cod_empresa": _entero(d["Cod_Empresa"], "Cod_Empresa", ruta, n),
                "cod_linea": _entero(d["Cod_Linea"], "Cod_Linea", ruta, n),
                "cod_origen": _entero(d["Cod_Origen"], "Cod_Origen", ruta, n),
                "cod_destino": _entero(d["Cod_Destino"], "Cod_Destino", ruta, n),
                "cod_lugar": _entero(d["Cod_Lugar"], "Cod_Lugar", ruta, n),
            }
        )
    if not filas:
        raise MtopOmnibusInvalido(f"{ruta.name}: archivo sin filas de datos")
    return {
        "filas": filas,
        "empresas": sorted({f["empresa"] for f in filas}),
        "vacias": vacias,
    }


def _como_filas(valor: Any) -> list[dict]:
    filas = valor["filas"] if isinstance(valor, dict) else valor
    if not isinstance(filas, (list, tuple)):
        raise MtopOmnibusInvalido("se esperaba el resultado de leer() o una lista de filas")
    return list(filas)


def _filtro_texto(filas: list[dict], campo: str, valor: Optional[str], etiqueta: str) -> Optional[str]:
    if valor is None:
        return None
    if not isinstance(valor, str):
        raise MtopOmnibusInvalido(f"{etiqueta} {valor!r}: se esperaba un nombre")
    clave = _clave(valor)
    disponibles = {_clave(f[campo]) for f in filas}
    if clave not in disponibles:
        nombres = sorted({f[campo] for f in filas})
        raise MtopOmnibusInvalido(f"{etiqueta} desconocido {valor!r}; hay {nombres}")
    return clave


def _codigo_dia(valor: Optional[str]) -> Optional[str]:
    if valor is None:
        return None
    if not isinstance(valor, str):
        raise MtopOmnibusInvalido(f"día {valor!r}: se esperaba un código o un nombre")
    codigo = _ALIAS_DIAS.get(_clave(valor))
    if codigo is None:
        raise MtopOmnibusInvalido(f"día desconocido {valor!r}; hay {list(DIAS)} o sus nombres")
    return codigo


def filtrar(
    res: Any,
    *,
    empresa: Optional[str] = None,
    depto_origen: Optional[str] = None,
    depto_destino: Optional[str] = None,
    lugar: Optional[str] = None,
    depto_lugar: Optional[str] = None,
    dia: Optional[str] = None,
    feriado: Optional[bool] = None,
) -> list[dict]:
    """Filtra filas por empresa, departamentos, lugar intermedio y día o feriado.

    `res` puede ser lo que devuelve `leer()` o una lista de filas. Los nombres se comparan sin
    mayúsculas, tildes ni puntuación; un valor que no existe en las filas se rechaza. `dia` acepta
    `Lu`, `Ma`, `Mi`, `Ju`, `Vi`, `Sa`, `Do`, `Fe` o el nombre completo (`lunes`, `feriado`, ...).
    `feriado=True` deja las filas con `Fe` y `feriado=False` las que no lo traen. Conserva el orden
    y los repetidos: no usa `Id.Turno` como clave única.
    """
    filas = _como_filas(res)
    filtros = {
        "empresa": _filtro_texto(filas, "empresa", empresa, "empresa"),
        "depto_origen": _filtro_texto(filas, "depto_origen", depto_origen, "depto_origen"),
        "depto_destino": _filtro_texto(filas, "depto_destino", depto_destino, "depto_destino"),
        "lugar": _filtro_texto(filas, "lugar", lugar, "lugar"),
        "depto_lugar": _filtro_texto(filas, "depto_lugar", depto_lugar, "depto_lugar"),
    }
    codigo = _codigo_dia(dia)
    if feriado is not None and not isinstance(feriado, bool):
        raise MtopOmnibusInvalido(f"feriado {feriado!r}: se esperaba un booleano")
    salida = []
    for f in filas:
        if any(clave is not None and _clave(f[campo]) != clave for campo, clave in filtros.items()):
            continue
        if codigo is not None and codigo not in f["dias"]:
            continue
        if feriado is True and "Fe" not in f["dias"]:
            continue
        if feriado is False and "Fe" in f["dias"]:
            continue
        salida.append(f)
    return salida


def resumen(res: Any) -> dict:
    """Cuenta filas, empresas, departamentos, turnos y filas con feriado, y las fechas extremas de vigencia.

    `turnos` cuenta tuplas `(cod_empresa, cod_linea, id_turno, f_inicio)`: agrupa las paradas de un
    servicio, no afirma que cada fila sea un servicio distinto.
    """
    filas = _como_filas(res)
    if not filas:
        raise MtopOmnibusInvalido("resumen() necesita al menos una fila: no hay filas")
    return {
        "filas": len(filas),
        "empresas": len({f["empresa"] for f in filas}),
        "deptos_origen": len({f["depto_origen"] for f in filas}),
        "deptos_destino": len({f["depto_destino"] for f in filas}),
        "turnos": len({(f["cod_empresa"], f["cod_linea"], f["id_turno"], f["f_inicio"]) for f in filas}),
        "desde": min(f["f_inicio"] for f in filas),
        "hasta": max(f["f_fin"] for f in filas),
        "con_feriado": sum(1 for f in filas if "Fe" in f["dias"]),
    }


def recursos_vigentes() -> dict:
    """El recurso CSV tal como lo declara el catálogo (por título y formato). **Sale a la red.**"""
    hallados = [r for r in catalogo.recursos(DATASET) if _clave(r.get("nombre") or "") == _clave(NOMBRE_RECURSO)]
    hallados = [r for r in hallados if (r.get("formato") or "").upper() == "CSV"]
    if not hallados:
        raise MtopOmnibusInvalido(f"{DATASET}: no se encontró el recurso CSV {NOMBRE_RECURSO!r}")
    if len(hallados) > 1:
        raise MtopOmnibusInvalido(f"{DATASET}: más de un recurso CSV titulado {NOMBRE_RECURSO!r}")
    return hallados[0]


def descargar(destino: Path) -> Path:
    """Baja el CSV a `destino/horarios_largadistancia_dnt.csv`. **Sale a la red.** Sin URL fija."""
    return red.bajar(recursos_vigentes()["url"], Path(destino) / NOMBRE_ARCHIVO)


def sello(ruta: Path, filas: Any = None, *, url: Optional[str] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha, sha256, bytes y filas."""
    if filas is not None and not isinstance(filas, int):
        filas = len(filas["filas"] if isinstance(filas, dict) else filas)
    return procedencia.sello(
        "MTOP — horarios de ómnibus interdepartamentales (DNT)",
        ruta=Path(ruta),
        url=url,
        filas=filas,
    )


REGISTRO: registro.Fuente = {
    "lector": "mtop_omnibus",
    "tipo": "catalogo",
    "datasets": (DATASET,),
    "recurso": NOMBRE_ARCHIVO,
    "medido": "2026-12-19",
    "trampa": (
        "El CSV viene en cp1252 (`Bº. LAS FLORES`, `EL NORTEÑO`), `Id.Turno` se repite en cada parada "
        "(1.203 turnos en 8.300 filas), `Recorrido` y `Dias` son listas separadas por coma (`Fe` = "
        "feriados) y 53 filas tienen destinos internacionales."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """El adaptador del informe semanal (`uydatos.verificar`): baja el CSV y lo valida."""
    ruta = descargar(d)
    return {"ruta": ruta, **registro.forma(leer(ruta)["filas"])}


def _linea(f: dict) -> str:
    return (
        f"{f['empresa']:<16} {f['origen']} ({f['depto_origen']}) -> {f['destino']} ({f['depto_destino']})  "
        f"{f['h_salida']:%H:%M}-{f['h_llegada']:%H:%M}  {f['lugar']} ({f['depto_lugar']}) {f['hora']:%H:%M}  "
        f"{','.join(f['dias'])}  turno {f['id_turno']} linea {f['cod_linea']} emp {f['cod_empresa']}"
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.mtop_omnibus", description=(__doc__ or "").splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja el CSV (sale a la red)")
    b.add_argument("destino", type=Path)
    f_ = sub.add_parser("filas", help="las filas que cumplen los filtros")
    f_.add_argument("archivo", type=Path)
    f_.add_argument("--empresa")
    f_.add_argument("--depto-origen")
    f_.add_argument("--depto-destino")
    f_.add_argument("--lugar")
    f_.add_argument("--depto-lugar")
    f_.add_argument("--dia")
    f_.add_argument("--feriado", action="store_true", help="solo servicios habilitados en feriados (Fe)")
    f_.add_argument("--limite", type=int, default=10)
    r = sub.add_parser("resumen", help="cuentas y extremos de las fechas de vigencia")
    r.add_argument("archivo", type=Path)
    args = ap.parse_args(argv)
    try:
        if args.orden == "bajar":
            print(descargar(args.destino))
            return 0
        if args.orden == "resumen":
            s = resumen(leer(args.archivo))
            print(
                f"{s['filas']} filas · {s['empresas']} empresas · {s['turnos']} turnos · "
                f"feriado {s['con_feriado']} · vigencia {s['desde']} a {s['hasta']}"
            )
            return 0
        filas = filtrar(
            leer(args.archivo),
            empresa=args.empresa,
            depto_origen=args.depto_origen,
            depto_destino=args.depto_destino,
            lugar=args.lugar,
            depto_lugar=args.depto_lugar,
            dia=args.dia,
            feriado=args.feriado or None,
        )
        for f in filas[: args.limite]:
            print(_linea(f))
        return 0
    except (MtopOmnibusInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(errores.correr(main))
