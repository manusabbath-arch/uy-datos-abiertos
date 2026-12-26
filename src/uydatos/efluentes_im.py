"""Monitoreo de efluentes industriales de Montevideo (Intendencia de Montevideo, SECCA).

Cada fila es una muestra tomada en una empresa durante una inspección: pH, temperatura, DBO5, DQO, grasas y
aceites, sulfuros, sólidos, amonio, fósforo, coliformes fecales y cuatro metales, más la cuenca, el tipo de
vertido, el ramo y el padrón. **Contiene razones sociales de empresas, no datos personales.**

## 1. La fuente

Dataset `intendencia-montevideo-monitoreo-de-efluentes-industriales1` del catálogo nacional, publicado por la
Intendencia en `ckan-data.montevideo.gub.uy`. **87 recursos**: el metadato (TXT), un consolidado `2013 - 2018`,
dos archivos de 2019 (enero a setiembre, octubre a diciembre) y **un CSV por mes** desde enero de 2020. Los
nombres de archivo no siguen un patrón (`datosabiertosuei-2026-11.csv`, `datosabiertosuei-2026-1.csv`,
`datosabiertos-2021-12.csv`, `da_uei_2013-2018.csv`): se resuelven por el **nombre del recurso** del catálogo.

## 2. La medición (2026-12-18, hora de Montevideo)

Se bajaron los 87 recursos. De los 86 CSV: **6.803 filas** de datos (de 3 a 3.107 por archivo; el consolidado
2013-2018 es el de 3.107), 45 archivos en cp1252 y 41 en UTF-8, 67 con fin de línea LF y 19 con CRLF.

## 3. Las trampas

- **Lo que dice el metadato oficial y cambia cómo se lee un número**: «en caso que el laboratorio informe
  mayor o menor a un cierto valor, **se completa con dicho valor**». Un `<0,5` figura como `0,5`: **el número no
  es siempre una medición exacta**. Para Cr, Pb, Cd y Cu, «No detectable» **se completa con `0`**: un `0` en un
  metal es «no detectable», no concentración cero (`METALES_ND`): pasa en 1.572 a 2.236 filas según el metal.
  Solo 5 celdas traen el signo (`>2200` dos veces, `< 180` y `< 270` en DBO5, y un `<` en `pH in situ`): ahí queda
  en `censura`. En el resto no hay forma de saberlo.
- **El esquema cambió 12 veces.** Hay 12 encabezados distintos de 30 a 35 columnas: `EMPRESA` solo está en los
  archivos de 2022 en adelante (antes solo `N°`, el número de empresa), `Zn`, `COLOR` y `FILTRO` aparecen a
  partir de 2021 y 2022, hay una columna `INSPECCIÓN` en 2019 y 2020, y un archivo de 2022 trae una columna sin
  nombre. Los encabezados se reconocen **por su contenido** (`campo_de_encabezado`), no por el texto exacto, y un
  encabezado que no se reconoce se rechaza.
- **El metadato no describe `Zn`, `COLOR` ni `FILTRO`**, que sí están en los datos: no se les inventa unidad.
  `Zn` se llama `zn_mg_l` porque el encabezado de los datos dice `Zn (mg/L)`.
- **Dos codificaciones, y texto roto en la fuente.** 45 archivos son cp1252 y 41 UTF-8; 8 archivos UTF-8
  traen el carácter de reemplazo `�` ya grabado (el `°` de `N°` y de `T (°C)`) y uno trae el `º` doble-codificado
  (`NÂº`). Los encabezados se comparan sin acentos ni caracteres rotos. En el texto de los datos (nombres de
  empresa, punto de muestreo) se repara el doble-codificado y **el `�` no se puede recuperar**.
- **Los decimales vienen con coma y con punto**, mezclados hasta dentro de una misma columna (`6,85` y `6.85`).
  Ambos son decimales; `0.475` o `22.863` no son miles. Un número con los dos (`1.400,5`) no se interpreta:
  queda como texto.
- **Hay 70 celdas que no son números**: 68 en `pH in situ` (67 son rangos de la tira de pH, como `6,5-7,0`, y una
  es `S/D`) y 2 en la temperatura (`S/D`, en la misma fila, y `24,,3`, un error de tipeo). No se rechaza el
  archivo: la celda queda `None` y el texto en `textos` (el campo y lo que decía).
- **Las fechas tienen tres formatos** (`03/11/2026`, `03/11/26`, `3/11/26`; el año de dos cifras es 20AA) y la
  `HORA` puede ser un rango (`09:00-10:00`, `09:00 a 10:00`), estar vacía (2.390 filas) o traer segundos.
  `hora` solo se completa con una hora exacta (4.401 filas); las otras 12 quedan con el texto en `hora_texto`.
- **Las mayúsculas y los acentos varían**: `Puntual`, `puntual` y `PUNTUAL`; `Inspección` e `INSPECCION`.
  `tipo_muestra` se normaliza a `puntual`, `compuesta` o `sin_muestra` (la fila `s/muestra` no tiene análisis:
  426 filas) y `motivo_clave` queda en minúsculas, sin acentos ni punto final (`Seg. Op.` y `Seg. Op` son lo mismo:
  532 y 14 filas;
  `Inspecci�n` con el carácter roto se une a `inspeccion`, 23 filas).
- **Hay 50 filas con una celda menos que el encabezado** (en 2019): se aceptan si lo que falta es una columna
  opcional del final, y se rechazan si no.
- **27 claves `(empresa, fecha, hora, acta, punto)` se repiten, todas en el consolidado 2013-2018 y con valores
  distintos**: son muestras distintas de una misma inspección, no duplicados. **No se deduplica**.
- **Los nombres de punto de muestreo son texto libre** (1.090 distintos): no sirven de clave.

## 4. El contrato

Rechaza con `EfluentesInvalido`: un encabezado que no se reconoce, la falta de `fecha` o `tipo de muestra`, un
encabezado repetido, una fila más larga que el encabezado o más corta en una columna que no es opcional, una fecha
ilegible o imposible, un tipo de muestra desconocido, una medición fuera de un rango muy amplio (0 a 100 millones,
temperatura de -5 a 120 °C) y un archivo sin filas. **No rechaza** un pH o una temperatura físicamente imposibles
(`imposibles`: hay dos, `ph_in_situ` de 15 y de 26,1), una celda que no es un número (`textos`) ni la columna sin
nombre, que trae `SI` en 9 filas y cuyo significado la fuente no dice (`columna_sin_nombre`).

## 5. La salida

`muestras()` y `leer()` devuelven filas con una clave por cada medición, con la unidad en el nombre, y nunca un
cero donde la celda estaba vacía. `descargar()` baja los meses que se pidan (el servidor rinde unos 50 KB/s: los 87
recursos tardan una media hora). Ninguna función dice «cumple» ni «excede»: la fuente no publica los límites.

    python -m uydatos.efluentes_im bajar datos/efluentes 2026-01 2026-11
    python -m uydatos.efluentes_im resumen datos/efluentes/efluentes_2026-11.csv
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
import unicodedata
from collections import Counter
from datetime import date, time
from pathlib import Path
from typing import Any, Optional, Sequence

from uydatos import catalogo, errores, procedencia, red, registro
from uydatos.errores import DatosInvalidos

ACCIONES = catalogo.ACCIONES
DATASET = "intendencia-montevideo-monitoreo-de-efluentes-industriales1"

MESES = {
    "enero": 1,
    "febrero": 2,
    "marzo": 3,
    "abril": 4,
    "mayo": 5,
    "junio": 6,
    "julio": 7,
    "agosto": 8,
    "setiembre": 9,
    "septiembre": 9,
    "octubre": 10,
    "noviembre": 11,
    "diciembre": 12,
}

# (campo de salida, unidad, mínimo, máximo)
ANALISIS = {
    "ph_in_situ": ("ph_in_situ", "", 0.0, 100.0),
    "temp": ("temperatura_c", "°C", -5.0, 120.0),
    "ph": ("ph", "", 0.0, 100.0),
    "dbo5": ("dbo5_mg_l", "mg/L O2", 0.0, 1e8),
    "dqo": ("dqo_mg_l", "mg/L O2", 0.0, 1e8),
    "grasas": ("grasas_aceites_mg_l", "mg/L", 0.0, 1e8),
    "sulfuros": ("sulfuros_mg_l", "mg/L S", 0.0, 1e8),
    "ss1h": ("ss1h_ml_l", "mL/L", 0.0, 1e8),
    "sst": ("sst_mg_l", "mg/L", 0.0, 1e8),
    "st": ("solidos_totales_mg_l", "mg/L", 0.0, 1e8),
    "amonio": ("amonio_mg_l", "mg/L N-NH4", 0.0, 1e8),
    "fosforo": ("fosforo_mg_l", "mg/L P", 0.0, 1e8),
    "cf": ("coliformes_fecales_ufc_100ml", "ufc/100 mL", 0.0, 1e12),
    "cr": ("cr_mg_l", "mg/L Cr", 0.0, 1e8),
    "pb": ("pb_mg_l", "mg/L Pb", 0.0, 1e8),
    "cd": ("cd_mg_l", "mg/L Cd", 0.0, 1e8),
    "cu": ("cu_mg_l", "mg/L Cu", 0.0, 1e8),
    "zn": ("zn_mg_l", "mg/L", 0.0, 1e8),  # el metadato no describe Zn: la unidad es la del encabezado
}
CAMPOS_ANALISIS = [campo for campo, *_ in ANALISIS.values()]
UNIDADES = {campo: unidad for campo, unidad, _, _ in ANALISIS.values()}
# Valores físicamente imposibles: se **marcan** en `imposibles` y se leen igual (medido: pH in situ de 15 y de 26,1).
FISICOS = {"ph_in_situ": (0.0, 14.0), "ph": (0.0, 14.0), "temperatura_c": (-5.0, 100.0)}
METALES_ND = ("cr_mg_l", "pb_mg_l", "cd_mg_l", "cu_mg_l")  # según el metadato, «No detectable» se completa con 0
OPCIONALES_AL_FINAL = {"inspeccion", "color", "filtro", "_vacio"}

_REGLAS = [
    ("inspeccion", r"inspecci"),
    ("acta", r"acta"),
    ("numero_empresa", r"^n(a?o?)?$"),
    ("empresa", r"^empresa"),
    ("fecha", r"^fecha"),
    ("hora", r"^hora"),
    ("motivo", r"^motivo"),
    ("tipo_muestra", r"^tipo de muestra"),
    ("contramuestra", r"^contramuestra"),
    ("punto", r"^punto de muestreo"),
    ("ph_in_situ", r"^ph in situ"),
    ("temp", r"^t \("),
    ("ph", r"^ph$"),
    ("dbo5", r"^dbo5"),
    ("dqo", r"^dqo"),
    ("grasas", r"^grasas"),
    ("sulfuros", r"^s \("),
    ("ss1h", r"^ss1h"),
    ("sst", r"^sst"),
    ("st", r"lidos totales"),
    ("amonio", r"^amonio"),
    ("fosforo", r"sforo"),
    ("cf", r"^cf"),
    ("cr", r"^cr \("),
    ("pb", r"^pb \("),
    ("cd", r"^cd \("),
    ("cu", r"^cu \("),
    ("zn", r"^zn \("),
    ("cuenca", r"^cuenca"),
    ("vertido", r"^vertido"),
    ("ramo", r"^ramo"),
    ("subramo", r"^subramo"),
    ("padron", r"^padr"),
    ("color", r"^color"),
    ("filtro", r"^filtro"),
]
OBLIGATORIAS = ("fecha", "tipo_muestra")

_FECHA = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{2}|\d{4})$")
_HORA = re.compile(r"^(\d{1,2}):(\d{2})(?::(\d{2}))?$")
_NUMERO = re.compile(r"^(?P<signo>[<>])?\s*(?P<n>-?\d+(?:[.,]\d+)?)$")


class EfluentesInvalido(DatosInvalidos):
    """Los CSV de efluentes no tienen la forma medida o un dato no cumple el contrato."""


def _plano(texto: str) -> str:
    """Minúsculas, sin acentos y sin caracteres rotos: para comparar encabezados y categorías."""
    t = unicodedata.normalize("NFKD", texto).lower()
    return re.sub(r"[^a-z0-9 ()/.\-]", "", t).strip()


# Una categoría con el carácter roto de la fuente (`Inspecci\ufffdn`) pierde la letra al normalizarse.
_CATEGORIAS_ROTAS = {"inspeccin": "inspeccion"}


def _clave_texto(texto: str) -> Optional[str]:
    """Minúsculas, sin acentos ni caracteres rotos, sin punto final y con las comas conservadas (`a, b`).

    Une `Seg. Op.` con `Seg. Op`, `Inspección` con `INSPECCION` y `INSPECCION,DENUNCIA` con `inspeccion, denuncia`.
    """
    t = unicodedata.normalize("NFKD", texto).lower()
    t = re.sub(r"[^a-z0-9 .,/()\-]", "", t)
    t = re.sub(r"\s*,\s*", ", ", t)
    t = re.sub(r"\s+", " ", t).strip().rstrip(".").strip()
    return _CATEGORIAS_ROTAS.get(t, t) or None


def campo_de_encabezado(encabezado: str) -> Optional[str]:
    """El campo al que corresponde un encabezado de columna, sin importar acentos ni caracteres rotos.

    Devuelve `None` para un encabezado en blanco (una columna sin nombre) y levanta `EfluentesInvalido` si no se
    reconoce: una columna nueva cambia el dominio y no se ignora.
    """
    clave = _plano(encabezado).replace("-", "")
    if not clave:
        return None
    for campo, rx in _REGLAS:
        if re.search(rx, clave):
            return campo
    raise EfluentesInvalido(f"encabezado desconocido {encabezado!r}")


def decodificar(datos: bytes) -> str:
    """UTF-8 si lo es, y si no cp1252 (45 de los 86 archivos medidos). Un BOM se descarta."""
    if datos[:3] == b"\xef\xbb\xbf":
        datos = datos[3:]
    try:
        return datos.decode("utf-8")
    except UnicodeDecodeError:
        return datos.decode("cp1252", errors="replace")


def _reparar(texto: str) -> str:
    """Deshace un doble-codificado (`NÂº` por `Nº`) si el texto sobrevive al viaje de ida y vuelta."""
    if re.search("[ÃÂ]", texto):
        try:
            return texto.encode("cp1252").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            return texto
    return texto


def _numero(crudo: str) -> tuple[Optional[float], Optional[str], Optional[str]]:
    """`(valor, signo de censura, texto no numérico)`. Una celda vacía es `(None, None, None)`."""
    t = crudo.strip()
    if not t:
        return None, None, None
    m = _NUMERO.match(t)
    if not m:
        return None, None, t
    return float(m["n"].replace(",", ".")), m["signo"], None


def _fecha(texto: str, ruta: Path, n: int) -> date:
    m = _FECHA.match(texto.strip())
    if not m:
        raise EfluentesInvalido(f"{ruta.name} fila {n}: fecha ilegible {texto!r}; se esperaba dd/mm/aa o dd/mm/aaaa")
    anio = int(m[3]) + (2000 if len(m[3]) == 2 else 0)
    try:
        return date(anio, int(m[2]), int(m[1]))
    except ValueError:
        raise EfluentesInvalido(f"{ruta.name} fila {n}: fecha imposible {texto!r}") from None


def _hora(texto: str) -> Optional[time]:
    m = _HORA.match(texto.strip())
    if not m:
        return None
    h, mi, s = int(m[1]), int(m[2]), int(m[3] or 0)
    return time(h, mi, s) if h < 24 and mi < 60 and s < 60 else None


def _tipo_muestra(texto: str, ruta: Path, n: int) -> Optional[str]:
    k = _plano(texto)
    if not k:
        return None
    if k in ("puntual", "compuesta"):
        return k
    if k == "s/muestra":
        return "sin_muestra"
    raise EfluentesInvalido(f"{ruta.name} fila {n}: tipo de muestra desconocido {texto!r}")


@errores.lectura(EfluentesInvalido)
def leer(ruta: Path) -> dict:
    """Lee un CSV de efluentes (cualquiera de los 86) y devuelve sus muestras, ordenadas por fecha.

    Cada fila: `numero_empresa`, `empresa` (`None` si el archivo no la trae), `fecha` (`date`), `hora` (`time` o
    `None`), `hora_texto`, `acta`, `motivo`, `motivo_clave`, `tipo_muestra` (`puntual`, `compuesta`, `sin_muestra` o
    `None`), `contramuestra`, `punto`, las 18 mediciones con la unidad en el nombre (`float` o `None`), `censura`
    (`{campo: '<' | '>'}` solo donde la celda traía el signo), `textos` (`{campo: texto}` donde la celda no era un
    número), `imposibles` (`{campo: valor}` de un pH o una temperatura físicamente imposibles, que se leen igual),
    `columna_sin_nombre`, `cuenca`, `vertido`, `ramo`, `subramo` y `padron`. `columnas` dice qué trajo el archivo.

    Rechaza: encabezado desconocido o faltante (`fecha`, `tipo de muestra`), una fila más larga que el encabezado o
    más corta en una columna que no es opcional, fecha ilegible o imposible, tipo de muestra desconocido, un
    número con coma y punto, una medición fuera del rango físico, una columna sin nombre con contenido y un
    archivo sin filas. Una fila totalmente vacía se saltea y se cuenta.
    """
    ruta = Path(ruta)
    if not ruta.is_file():
        raise EfluentesInvalido(f"{ruta}: el archivo no está en el disco")
    texto = decodificar(ruta.read_bytes())
    lector = csv.reader(io.StringIO(texto, newline=""))
    try:
        encabezado = next(lector)
    except StopIteration:
        raise EfluentesInvalido(f"{ruta.name}: archivo vacío") from None
    campos = [campo_de_encabezado(h) or "_vacio" for h in encabezado]
    vistos = [c for c in campos if c != "_vacio"]
    if len(vistos) != len(set(vistos)):
        raise EfluentesInvalido(
            f"{ruta.name}: encabezados repetidos {sorted({c for c in vistos if vistos.count(c) > 1})}"
        )
    for obligatoria in OBLIGATORIAS:
        if obligatoria not in campos:
            raise EfluentesInvalido(f"{ruta.name}: falta la columna {obligatoria!r}")
    filas: list[dict] = []
    vacias = 0
    for n, crudas in enumerate(lector, start=2):
        if not any(c.strip() for c in crudas):
            vacias += 1
            continue
        if len(crudas) > len(campos):
            raise EfluentesInvalido(f"{ruta.name} fila {n}: {len(crudas)} celdas, el encabezado tiene {len(campos)}")
        faltan = campos[len(crudas) :]
        if faltan and not set(faltan) <= OPCIONALES_AL_FINAL:
            raise EfluentesInvalido(f"{ruta.name} fila {n}: le faltan celdas de {faltan}, que no son opcionales")
        d = dict(zip(campos, [_reparar(c) for c in crudas] + [""] * len(faltan)))
        fila: dict[str, Any] = {
            "numero_empresa": d.get("numero_empresa", "").strip() or None,
            "empresa": (d.get("empresa", "").strip() or None) if "empresa" in d else None,
            "fecha": _fecha(d["fecha"], ruta, n),
            "hora": _hora(d.get("hora", "")),
            "hora_texto": d.get("hora", "").strip() or None,
            "acta": d.get("acta", "").strip() or None,
            "motivo": d.get("motivo", "").strip() or None,
            "motivo_clave": _clave_texto(d.get("motivo", "")),
            "tipo_muestra": _tipo_muestra(d["tipo_muestra"], ruta, n),
            "contramuestra": _clave_texto(d.get("contramuestra", "")),
            "punto": d.get("punto", "").strip() or None,
            "columna_sin_nombre": d.get("_vacio", "").strip() or None,
        }
        censura: dict[str, str] = {}
        textos: dict[str, str] = {}
        imposibles: dict[str, float] = {}
        for columna, (campo, _, lo, hi) in ANALISIS.items():
            crudo = d.get(columna, "")
            valor, signo, texto_ = _numero(crudo)
            if valor is not None and not lo <= valor <= hi:
                raise EfluentesInvalido(f"{ruta.name} fila {n}: {campo}={valor:g} fuera de rango {lo:g}..{hi:g}")
            fila[campo] = valor
            if valor is not None and campo in FISICOS and not FISICOS[campo][0] <= valor <= FISICOS[campo][1]:
                imposibles[campo] = valor
            if signo:
                censura[campo] = signo
            if texto_:
                textos[campo] = texto_
        fila["censura"] = censura
        fila["textos"] = textos
        fila["imposibles"] = imposibles
        for columna in ("cuenca", "vertido", "ramo", "subramo", "padron"):
            fila[columna] = d.get(columna, "").strip() or None
        filas.append(fila)
    if not filas:
        raise EfluentesInvalido(f"{ruta.name}: archivo sin filas de datos")
    filas.sort(key=lambda x: (x["fecha"], x["hora"] or time(0, 0), x["numero_empresa"] or ""))
    return {
        "filas": filas,
        "columnas": [c for c in campos if c != "_vacio"],
        "unidades": dict(UNIDADES),
        "vacias": vacias,
        "desde": filas[0]["fecha"],
        "hasta": filas[-1]["fecha"],
    }


def _periodo_de_nombre(nombre: str) -> Optional[tuple[str, tuple[str, str]]]:
    """`(rol, (desde, hasta))` de un recurso según su nombre, o `None` si no es de datos ni metadato."""
    k = _plano(nombre)
    if k.startswith("metadata"):
        return "metadatos", ("", "")
    m = re.search(r"(\d{4})\s*-\s*(\d{4})\s*$", k)
    if m:
        return "consolidado", (f"{m[1]}-01", f"{m[2]}-12")
    meses = "|".join(MESES)
    m = re.search(rf"({meses})\s*-\s*({meses})\s+de\s+(\d{{4}})\s*$", k)
    if m:
        return "periodo", (f"{m[3]}-{MESES[m[1]]:02d}", f"{m[3]}-{MESES[m[2]]:02d}")
    m = re.search(rf"({meses})\s+(\d{{4}})\s*$", k)
    if m:
        mes = f"{m[2]}-{MESES[m[1]]:02d}"
        return "mensual", (mes, mes)
    return None


def recursos_vigentes() -> dict:
    """Los recursos del dataset, con lo que el catálogo declara de cada uno. **Sale a la red.**

    Devuelve `metadatos` y `periodos`: una lista ordenada con `desde` y `hasta` (`AAAA-MM`), `rol`
    (`consolidado`, `periodo` o `mensual`), `url`, `bytes` y `modificado`. El período sale del **nombre del
    recurso**, nunca del nombre del archivo. Un recurso desconocido se ignora; un período repetido o la falta del
    metadato o de datos se rechaza.
    """
    paquete = catalogo.accion("package_show", base=ACCIONES, id=DATASET)
    metadatos: Optional[dict] = None
    periodos: list[dict] = []
    for r in paquete.get("resources") or []:
        clasificado = _periodo_de_nombre(r.get("name") or "")
        if clasificado is None:
            continue
        rol, (desde, hasta) = clasificado
        ficha = {
            "recurso": r.get("id") or "",
            "nombre": (r.get("name") or "").strip(),
            "archivo": (r.get("url") or "").rsplit("/", 1)[-1],
            "url": r.get("url") or "",
            "bytes": r.get("size"),
            "modificado": r.get("last_modified") or r.get("metadata_modified") or "",
        }
        if rol == "metadatos":
            if metadatos is not None:
                raise EfluentesInvalido(f"{DATASET}: más de un metadato")
            metadatos = ficha
            continue
        if any(p["desde"] == desde and p["hasta"] == hasta for p in periodos):
            raise EfluentesInvalido(f"{DATASET}: el período {desde} a {hasta} figura dos veces")
        periodos.append({**ficha, "rol": rol, "desde": desde, "hasta": hasta})
    if metadatos is None or not periodos:
        raise EfluentesInvalido(f"{DATASET}: no se encontró {'el metadato' if metadatos is None else 'ningún dato'}")
    periodos.sort(key=lambda p: (p["desde"], p["hasta"]))
    return {"metadatos": metadatos, "periodos": periodos}


def _mes(valor: Any, nombre: str) -> str:
    if isinstance(valor, date):
        return f"{valor:%Y-%m}"
    m = re.match(r"^(\d{4})-(\d{2})(?:-\d{2})?$", str(valor).strip())
    if not m or not 1 <= int(m[2]) <= 12:
        raise EfluentesInvalido(f"{nombre} {valor!r}: se espera AAAA-MM o AAAA-MM-DD")
    return f"{m[1]}-{m[2]}"


def periodos_que_tocan(desde: Any, hasta: Any, vigentes: Optional[dict] = None) -> list[dict]:
    """Los recursos que se cruzan con `[desde, hasta]`. Un rango sin recurso, o que queda a medias fuera de lo
    publicado, se rechaza diciendo qué cubre la fuente: una lista vacía parecería «no hubo muestras»."""
    a, b = _mes(desde, "desde"), _mes(hasta, "hasta")
    if a > b:
        raise EfluentesInvalido(f"rango al revés: {a} es posterior a {b}")
    vigentes = vigentes if vigentes is not None else recursos_vigentes()
    cobertura = (vigentes["periodos"][0]["desde"], max(p["hasta"] for p in vigentes["periodos"]))
    tocan = [p for p in vigentes["periodos"] if p["desde"] <= b and p["hasta"] >= a]
    if not tocan or a < cobertura[0] or b > cobertura[1]:
        raise EfluentesInvalido(f"{a} a {b}: fuera de lo que publica la fuente ({cobertura[0]} a {cobertura[1]})")
    return tocan


def descargar(destino: Path, desde: Any, hasta: Any) -> dict[str, Path]:
    """Baja el metadato y los recursos que tocan `[desde, hasta]` a `destino`. **Sale a la red.** Sin URL fija.

    Los archivos se llaman `efluentes_AAAA-MM.csv` (un mes) o `efluentes_AAAA-MM_AAAA-MM.csv` (el consolidado y los
    de 2019). El servidor rinde unos 50 KB/s: un mes son segundos, los 87 recursos media hora.
    """
    destino = Path(destino)
    v = recursos_vigentes()
    salida = {"metadatos": red.bajar(v["metadatos"]["url"], destino / "metadatos.txt")}
    for p in periodos_que_tocan(desde, hasta, v):
        nombre = (
            f"efluentes_{p['desde']}.csv" if p["desde"] == p["hasta"] else f"efluentes_{p['desde']}_{p['hasta']}.csv"
        )
        salida[f"{p['desde']}_{p['hasta']}"] = red.bajar(p["url"], destino / nombre)
    return salida


def _como_fecha(valor: Any, extremo: str) -> Optional[date]:
    if valor is None:
        return None
    if isinstance(valor, date):
        return valor
    try:
        return date.fromisoformat(str(valor).strip())
    except ValueError:
        raise EfluentesInvalido(f"{extremo} {valor!r}: se espera AAAA-MM-DD") from None


def muestras(
    rutas: Any,
    desde: Any = None,
    hasta: Any = None,
    *,
    cuenca: Optional[str] = None,
    solo_con_analisis: bool = False,
) -> list[dict]:
    """Las muestras de uno o varios CSV, filtradas por fecha (inclusive) y cuenca, de la más vieja a la más nueva.

    **No se deduplica**: las 27 claves repetidas del consolidado son muestras distintas. `cuenca` se compara sin
    acentos ni mayúsculas. `solo_con_analisis` deja afuera las filas `sin_muestra`. No sale a la red.
    """
    lista = [rutas] if isinstance(rutas, (str, Path)) else list(rutas)
    ini, fin = _como_fecha(desde, "desde"), _como_fecha(hasta, "hasta")
    if ini is not None and fin is not None and ini > fin:
        raise EfluentesInvalido(f"rango al revés: {ini} es posterior a {fin}")
    filas: list[dict] = []
    for ruta in lista:
        filas.extend(leer(ruta)["filas"])
    clave = _plano(cuenca) if cuenca else None
    salida = [
        x
        for x in filas
        if (ini is None or x["fecha"] >= ini)
        and (fin is None or x["fecha"] <= fin)
        and (clave is None or _plano(x["cuenca"] or "") == clave)
        and (not solo_con_analisis or x["tipo_muestra"] != "sin_muestra")
    ]
    salida.sort(key=lambda x: (x["fecha"], x["hora"] or time(0, 0), x["numero_empresa"] or ""))
    return salida


def resumen(filas: Any) -> dict:
    """Cobertura, tipos de muestra, cuencas, extremos por medición y cuántas celdas no eran un número."""
    lista = filas["filas"] if isinstance(filas, dict) and "filas" in filas else list(filas)
    if not lista:
        raise EfluentesInvalido("resumen() necesita al menos una fila: la serie vino vacía")
    extremos = {}
    for campo in CAMPOS_ANALISIS:
        v = [x[campo] for x in lista if x[campo] is not None]
        if v:
            extremos[campo] = {"min": min(v), "max": max(v), "n": len(v), "unidad": UNIDADES[campo]}
    return {
        "filas": len(lista),
        "desde": min(x["fecha"] for x in lista),
        "hasta": max(x["fecha"] for x in lista),
        "tipos": dict(Counter(x["tipo_muestra"] for x in lista)),
        "cuencas": dict(Counter(x["cuenca"] for x in lista)),
        "sin_muestra": sum(1 for x in lista if x["tipo_muestra"] == "sin_muestra"),
        "con_censura": sum(1 for x in lista if x["censura"]),
        "con_texto": sum(1 for x in lista if x["textos"]),
        "imposibles": [(x["fecha"], c, v) for x in lista for c, v in x["imposibles"].items()],
        "metales_no_detectables": {m: sum(1 for x in lista if x[m] == 0.0) for m in METALES_ND},
        "extremos": extremos,
    }


def origen() -> dict:
    """Quién publica el dataset y bajo qué licencia, para `sello(..., origen=origen())`. **Sale a la red.**"""
    return catalogo.origen(DATASET, base=ACCIONES)


def sello(
    ruta: Path, filas: Any = None, *, url: Optional[str] = None, origen: Optional[dict] = None
) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha, sha256, bytes y filas. Con `url` no sale a la red."""
    if filas is not None and not isinstance(filas, int):
        filas = len(filas["filas"] if isinstance(filas, dict) else filas)
    fuente = "Intendencia de Montevideo — monitoreo de efluentes industriales"
    return procedencia.sello(fuente, ruta=Path(ruta), url=url, filas=filas, **(origen or {}))


REGISTRO: registro.Fuente = {
    "lector": "efluentes_im",
    "tipo": "catalogo",
    "datasets": (DATASET,),
    "recurso": None,
    "medido": "2026-12-18",
    "trampa": (
        "Un número es a veces el límite de detección y un 0 en un metal es «no detectable» (lo dice el metadato), el "
        "esquema cambió 12 veces y hay archivos en cp1252, en UTF-8 y con texto roto en la fuente."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """El adaptador del informe semanal (`uydatos.verificar`): baja el mes más reciente (unos 10 KB) y lo valida."""
    ultimo = recursos_vigentes()["periodos"][-1]
    ruta = red.bajar(ultimo["url"], Path(d) / "efluentes.csv")
    return {"ruta": ruta, **registro.forma(leer(ruta)["filas"])}


def _linea(x: dict) -> str:
    emp = x["empresa"] or f"empresa {x['numero_empresa']}"
    return f"{x['fecha']:%Y-%m-%d}  {emp:<34} {x['tipo_muestra'] or '—':<11} {x['cuenca'] or '—'}"


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.efluentes_im", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja el metadato y los recursos que tocan un rango de meses (sale a la red)")
    b.add_argument("destino", type=Path)
    b.add_argument("desde")
    b.add_argument("hasta")
    r = sub.add_parser("resumen", help="cobertura, tipos y extremos de un CSV")
    r.add_argument("archivo", type=Path)
    m = sub.add_parser("muestras", help="las muestras de un CSV, con filtro de cuenca opcional")
    m.add_argument("archivo", type=Path)
    m.add_argument("--cuenca")
    args = ap.parse_args(argv)
    try:
        if args.orden == "bajar":
            for rol, ruta in descargar(args.destino, args.desde, args.hasta).items():
                print(f"{rol:20} {ruta}")
            return 0
        if args.orden == "resumen":
            res = resumen(leer(args.archivo))
            print(
                f"{res['filas']} muestras de {res['desde']} a {res['hasta']} · tipos {res['tipos']} · "
                f"con censura explícita {res['con_censura']} · con texto no numérico {res['con_texto']}"
            )
            print(f"  metales en 0 (no detectable, según el metadato): {res['metales_no_detectables']}")
            for campo, e in res["extremos"].items():
                print(f"  {campo:<30} min {e['min']:g} · max {e['max']:g} {e['unidad']}")
            for fecha, campo, valor in res["imposibles"]:
                print(f"  imposible: {campo}={valor:g} el {fecha}")
            return 0
        for x in muestras(args.archivo, cuenca=args.cuenca):
            print(_linea(x))
        return 0
    except (EfluentesInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(errores.correr(main))
