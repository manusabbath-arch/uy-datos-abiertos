"""Precios semanales de la hacienda de INAC en cinco hojas: novillo, vaca, vaquillona, cordero y oveja.

La serie semanal es el hermano de `inac_hacienda`: misma página de precios de INAC
(<https://www.inac.uy/innovaportal/v/5541/37/innova.bs/precios>) y otro XLSX,
`https://www.inac.uy/innovaportal/file/10952/1/webinac---serie-semanal-precios-de-hacienda.xlsx`
(HTTP 200; 1.151.501 bytes; sha256 `f355b2f1387ba0dba3283fdd1a095b0cef63a05afd73197eebbc82854006dfaf`). Se reescribe
cada semana en la misma URL y no tiene fecha de corte declarada: la última semana medida es la que empieza el
2026-12-13. **Medido el 24/12/2026 (hora de Montevideo)**: XLSX (ZIP OOXML, sin codificación ni delimitador),
siete hojas —cinco de datos (`NOVILLO`, `VACA`, `VAQUILLONA`, `CORDERO`, `OVEJA`) y dos de gráficos
(`Gráfico Bovinos`, `Gráfico Ovinos`)—, con **5.788 filas de datos**: 1.403 de novillo, 1.404 de vaca, 1.404 de
vaquillona, 900 de cordero y 677 de oveja. Los precios son **USD por kilo**, contado puesto en frigorífico, y la
planilla distingue «en pie», «en predressing», «en 4ta balanza» y «en gancho» (ovinos), además de las series
corrientes a 45 días (bovinos) y a 30 días (cordero).

El esquema **no** coincide con el mensual: el mensual tiene una sola hoja `HACIENDA` con una fila por producto y
13 columnas de precio; el semanal tiene una hoja por producto, cabeceras distintas, y columnas de precio
distintas en cada una. Por eso no se reutiliza su parser; sí se comparte el contrato de rechazo y el sello.

Las trampas, y por qué el lector las corta
-----------------------------------------
1. **Cinco hojas, tres layouts y columnas declaradas hasta XFD.** `NOVILLO`, `VACA` y `VAQUILLONA` tienen las
   cabeceras en las filas 10 a 13 (datos desde la 14) y `CORDERO` y `OVEJA` en las filas 8 a 10 (datos desde la
   11). `VAQUILLONA`, `CORDERO` y `OVEJA` declaran **16.384 columnas** (solo usan 21, 12 y 8) y leerlas sin tope
   materializa millones de celdas vacías (medido: `hojas.leer` sobre `VAQUILLONA` murió por falta de memoria);
   `VACA` usa 17, `NOVILLO` 21. El lector abre el XLSX una vez con el motor de `hojas` y lee solo las columnas
   acotadas de cada hoja: **2,35 s** medidos para el archivo de 1,15 MB (2,97 s la primera lectura). Las celdas
   sueltas fuera de la tabla se
   ignoran y están medidas: `#DIV/0!` en `VAQUILLONA` columnas 22–25 (filas 1274–1275), valores sueltos en
   `VACA` columnas 18–21 (fila 2023-06-11), y fechas y números en `OVEJA` columnas 9–18 y 21–25 (filas
   605–606). Las cabeceras exactas de las filas de grupo, subgrupo, unidad y nombres se comparan normalizadas:
   una columna corrida o renombrada rechaza el archivo.
2. **Una fecha en texto y los 31 de febrero no existen.** En `NOVILLO`, fila 1111, `Sem_Inicio` es el texto
   `31/02/2021`, mientras `Sem_Fin` es 2021-02-06; `VACA` y `VAQUILLONA` traen esa misma semana como
   2021-01-31. El lector **no la corrige ni la deduce**: una fila sin fecha válida no es fila de dato, se saltea
   y se cuenta (`sin_fecha = 1`), y por eso `NOVILLO` tiene 1.403 filas contra 1.404 de vaca y vaquillona.
3. **`Sem_Fin` no siempre son seis días después.** En las tres hojas de bovinos, fila 58 (semana que empieza
   2000-11-03), `Sem_Fin` es 2000-12-09: 36 días y fuera de la secuencia (la fila siguiente empieza 2000-11-05);
   en `OVEJA`, la semana 2021-11-07 termina 2021-11-14, el mismo día en que empieza la siguiente. Además los
   bovinos tienen saltos de 2, 5, 14 y 28 días entre filas (2000-10 a 2001-05) y `CORDERO`/`OVEJA` son
   semanales corridas (7 días). La clave es `Sem_Inicio`; `Sem_Fin` se conserva tal cual, sin exigir seis días
   ni continuidad.
4. **`Año`, `Mes` y `Sem` están a medio llenar y no son el período.** En `NOVILLO` (1.403 filas con fecha),
   `Año` sólo aparece en 27 filas (la primera de cada año), `Mes` en 802 (se llena al cambiar de mes y no es el
   mes de inicio en 222: la semana que empieza el 2000-01-30 dice 2) y `Sem` no es la semana ISO (coincide con
   `isocalendar()` en 50 de 1.403). Se ignoran: el período sale de `Sem_Inicio`.
5. **Las series empiezan en años distintos y un vacío es `None`, nunca cero.** Bovinos desde 2000-01-02;
   `CORDERO` desde 2009-09-20 (900 filas); `OVEJA` desde 2013-12-29 (677 filas) pero sin precio hasta
   2017-01-01: 160 filas iniciales con `None`. `CORDERO` tiene cuatro semanas con fecha y sin precio (2016-05-22,
   2020-04-05, 2020-04-26 y 2026-07-26), que quedan en `None`. En los bovinos las series corrientes a 45 días
   empiezan el 2005-01-02 (puesto en frigorífico y a levantar); «a campo» el 2017-01-01 (2017-12-31 la de campo a
   levantar). En `CORDERO` las corrientes a 30 días empiezan el 2018-12-30 («a campo») y el 2021-01-03 («campo a
   levantar»).
6. **«En pie» y «en 4ta balanza» no son comparables.** El novillo en 4ta balanza contado cuesta entre 1,77 y
   1,95 veces el novillo en pie en las 1.403 semanas; la vaca entre 1,84 y 2,12 (1.404 semanas) y la vaquillona
   entre 1,78 y 2,04 (1.404). La planilla no define «4ta balanza» (dice que equivale a la «2da. balanza» de
   publicaciones anteriores) y este lector no la traduce a otra cosa. Tampoco son comparables las series
   contado con las corrientes a 45 o 30 días.
7. **Las columnas de porcentajes no se leen.** `% participación` y `% rendimiento` acompañan a los precios (19
   columnas en novillo/vaquillona, 17 en vaca, 12 en cordero, 8 en oveja); no son precios y una participación
   medida llega a 105,6 % en cordero, así que no se les pone rango de precio. Se validan sus cabeceras para
   detectar corrimientos, pero no se exponen. Los precios medidos van de 0,431 a 6,722 USD/kg (cordero) y se
   rechaza fuera de `0 < precio < 30`. Son precios corrientes en dólares: no descuentan inflación ni son pesos.
8. **INAC no declara una licencia abierta.** Sus términos y condiciones de uso están en
   <https://www.inac.uy/innovaportal/v/14571/37/innova.bs/terminos-y-condiciones-de-uso-del-portal-del-instituto-nacional-de-carnes-inac>;
   el sello queda con `licencia=None` y esa URL en `licencia_url`. El lector es local: no publica una URL
   propia ni redistribuye los datos.

Contrato de `leer()`
--------------------
Devuelve un diccionario con:

- `filas`: una fila por (producto, semana que empieza), ordenadas por `semana_inicio` y, dentro de cada fecha,
  en el orden de las hojas (`novillo`, `vaca`, `vaquillona`, `cordero`, `oveja`).
- `producto`: `novillo`, `vaca`, `vaquillona`, `cordero` u `oveja`.
- `semana_inicio`, `semana_fin`: `AAAA-MM-DD`, de `Sem_Inicio` y `Sem_Fin` (la clave y el orden usan sólo
  `semana_inicio`).
- `en_pie_usd_kg`, `en_predressing_usd_kg`, `en_4ta_balanza_usd_kg`: contado en bovinos; `None` en ovinos.
- `en_gancho_usd_kg`: contado en cordero y oveja; `None` en bovinos.
- `corriente_a_campo_usd_kg`, `corriente_puesto_usd_kg`, `corriente_a_levantar_usd_kg`,
  `corriente_campo_a_levantar_usd_kg`: las corrientes a 45 días (bovinos) o 30 días (cordero); `None` si la
  columna no existe en esa hoja o la celda está vacía. Nunca cero.
- `sin_fecha`: filas no vacías con `Sem_Inicio` que no es una fecha (medido: 1).
- `desde`, `hasta`: primera y última `semana_inicio` de las filas devueltas.

Rechaza el archivo entero (`HaciendaSemanalInvalida`) si falta alguna de las cinco hojas, si una cabecera
cambió de forma, si `Sem_Fin` no es fecha o no es posterior a `Sem_Inicio`, si una semana se repite o retrocede,
si un precio es `<= 0`, `>= 30`, infinito, `NaN`, booleano o texto, o si una hoja trae menos de 100 semanas.

Uso:
    python -m uydatos.inac_hacienda_semanal bajar hacienda_semanal.xlsx
    python -m uydatos.inac_hacienda_semanal ver hacienda_semanal.xlsx 2026-11-01 2026-12-13
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Optional, Sequence

from uydatos import errores, hojas, procedencia, red, registro
from uydatos.errores import DatosInvalidos

PAGINA = "https://www.inac.uy/innovaportal/v/5541/37/innova.bs/precios"
NOMBRE = "webinac---serie-semanal-precios-de-hacienda.xlsx"
# La última URL conocida, por si la página no responde.
URL_RESPALDO = "https://www.inac.uy/innovaportal/file/10952/1/" + NOMBRE
TERMINOS = (
    "https://www.inac.uy/innovaportal/v/14571/37/innova.bs/"
    "terminos-y-condiciones-de-uso-del-portal-del-instituto-nacional-de-carnes-inac"
)
PRECIO_MAXIMO = 30.0  # USD/kg: lo más caro de la serie es 6,722316
MINIMO_SEMANAS = 100

CAMPOS = (
    "producto",
    "semana_inicio",
    "semana_fin",
    "en_pie_usd_kg",
    "en_predressing_usd_kg",
    "en_4ta_balanza_usd_kg",
    "en_gancho_usd_kg",
    "corriente_a_campo_usd_kg",
    "corriente_puesto_usd_kg",
    "corriente_a_levantar_usd_kg",
    "corriente_campo_a_levantar_usd_kg",
)

# Las cabeceras exactas, normalizadas con `_texto`, desde la fila de grupo hasta la de nombres.
_BOVINO = {
    "filas_cabecera": (10, 11, 12, 13),
    "cabeceras": (
        (
            "Semana",
            None,
            "Año",
            "Mes",
            "Sem",
            "VALORES CONTADO - PUESTO EN FRIGORIFICO",
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            "VALORES CORRIENTES - 45 DÍAS",
            None,
            None,
            None,
            None,
            None,
            None,
        ),
        (
            None,
            None,
            None,
            None,
            None,
            "EN PIE",
            "EN PRE-DRESSING",
            None,
            None,
            "EN CUARTA BALANZA",
            None,
            None,
            "A CAMPO",
            None,
            "PUESTO EN FRIGORIFICO",
            None,
            "A LEVANTAR",
            None,
            None,
            "CAMPO A LEVANTAR",
            None,
        ),
        (
            None,
            None,
            None,
            None,
            None,
            "USD/kg",
            "USD/Kg (a)",
            "% participación (a)",
            "% rendimiento (a)",
            "USD/Kg (b)",
            "% participación (b)",
            "% rendimiento (b)",
            "USD/kg en cuarta balanza",
            "% rendimiento",
            "USD/kg en cuarta balanza",
            "% participación (c)",
            "USD/kg en cuarta balanza",
            "% participación (d)",
            "% rendimiento",
            "USD/kg en cuarta balanza",
            "% rendimiento",
        ),
        (
            "Sem_Inicio",
            "Sem_Fin",
            "Año",
            "Mes",
            "Sem",
            "Pie-Contado-Puesto-USD/kg",
            "Predressing-Contado-Puesto-USD/kg",
            "Predressing-Contado-Puesto-%Participación",
            "Predressing-Contado-Puesto-%Rendimiento",
            "Cuarta-Contado-Puesto-USD/kg",
            "Cuarta-Contado-Puesto-%Particiación",
            "Cuarta-Contado-Puesto-%Rendimiento",
            "Cuarta-corriente45-ALevantar-USD/kg",
            "Cuarta-corriente45-ALevantar-USD/kg",
            "Cuarta-ValCorrientes45-Puesto-USD/kg",
            "Cuarta-ValCorrientes45-Puesto-%Participación",
            None,
            None,
            None,
            "Cuarta-corriente45-ALevantar-USD/kg",
            "Cuarta-corriente45-ALevantar-USD/kg",
        ),
    ),
    "primera_fila": 14,
    "columnas": 21,
}

_VACA = {
    "filas_cabecera": (10, 11, 12, 13),
    "cabeceras": (
        (
            "Semana",
            None,
            "Año",
            "Mes",
            "Sem",
            "VALORES CONTADO - PUESTO EN FRIGORIFICO",
            None,
            None,
            None,
            None,
            None,
            None,
            "VALORES CORRIENTES - 45 DÍAS",
            None,
            None,
            None,
            None,
        ),
        (
            None,
            None,
            None,
            None,
            None,
            "EN PIE",
            "EN PRE-DRESSING",
            None,
            None,
            "EN CUARTA BALANZA",
            None,
            None,
            "PUESTO EN FRIGORIFICO",
            None,
            "A LEVANTAR",
            None,
            None,
        ),
        (
            None,
            None,
            None,
            None,
            None,
            "USD/kg",
            "USD/Kg (a)",
            "% participación (a)",
            "% rendimiento (a)",
            "USD/Kg (b)",
            "% participación (b)",
            "% rendimiento (b)",
            "USD/kg en cuarta balanza",
            "% participación (c)",
            "USD/kg en cuarta balanza",
            "% participación (d)",
            "% rendimiento",
        ),
        (
            "Sem_Inicio",
            "Sem_Fin",
            "Año",
            "Mes",
            "Sem",
            "Pie-Contado-Puesto-USD/kg",
            "Predressing-Contado-Puesto-USD/kg",
            "Predressing-Contado-Puesto-%Participación",
            "Predressing-Contado-Puesto-%Rendimiento",
            "Cuarta-Contado-Puesto-USD/kg",
            "Cuarta-Contado-Puesto-%Particiación",
            "Cuarta-Contado-Puesto-%Rendimiento",
            "Cuarta-ValCorrientes45-Puesto-USD/kg",
            "Cuarta-ValCorrientes45-Puesto-%Participación",
            "Cuarta-corriente45-ALevantar-USD/kg",
            "Cuarta-corriente45-ALevantar-%Particiación",
            None,
        ),
    ),
    "primera_fila": 14,
    "columnas": 17,
}

_VAQUILLONA = {
    "filas_cabecera": (10, 11, 12, 13),
    "cabeceras": (
        (
            "Semana",
            None,
            "Año",
            "Mes",
            "Sem",
            "VALORES CONTADO - PUESTO EN FRIGORIFICO",
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            "VALORES CORRIENTES - 45 DÍAS",
            None,
            None,
            None,
            None,
            None,
            None,
        ),
        (
            None,
            None,
            None,
            None,
            None,
            "EN PIE",
            "EN PRE-DRESSING",
            None,
            None,
            "EN CUARTA BALANZA",
            None,
            None,
            "A CAMPO",
            None,
            "PUESTO EN FRIGORIFICO",
            None,
            "A LEVANTAR",
            None,
            None,
            "CAMPO A LEVANTAR",
            None,
        ),
        (
            None,
            None,
            None,
            None,
            None,
            "USD/kg",
            "USD/Kg (a)",
            "% participación (a)",
            "% rendimiento (a)",
            "USD/Kg (b)",
            "% participación (b)",
            "% rendimiento (b)",
            "USD/kg en cuarta balanza",
            "% rendimiento",
            "USD/kg en cuarta balanza",
            "% participación (c)",
            "USD/kg en cuarta balanza",
            "% participación (d)",
            "% rendimiento",
            "USD/kg en cuarta balanza",
            "% rendimiento",
        ),
        (
            "Sem_Inicio",
            "Sem_Fin",
            "Año",
            "Mes",
            "Sem",
            "Pie-Contado-Puesto-USD/kg",
            "Predressing-Contado-Puesto-USD/kg",
            "Predressing-Contado-Puesto-%Participación",
            "Predressing-Contado-Puesto-%Rendimiento",
            "Cuarta-Contado-Puesto-USD/kg",
            "Cuarta-Contado-Puesto-%Particiación",
            "Cuarta-Contado-Puesto-%Rendimiento",
            None,
            None,
            "Cuarta-ValCorrientes45-Puesto-USD/kg",
            "Cuarta-ValCorrientes45-Puesto-%Participación",
            "Cuarta-corriente45-ALevantar-USD/kg",
            "Cuarta-corriente45-ALevantar-%Particiación",
            None,
            None,
            None,
        ),
    ),
    "primera_fila": 14,
    "columnas": 21,
}

_CORDERO = {
    "filas_cabecera": (8, 9, 10),
    "cabeceras": (
        (
            "Semana",
            None,
            "Año",
            "Mes",
            "Sem",
            "VALORES CONTADO - PUESTO EN FRIGORIFICO",
            None,
            None,
            None,
            None,
            "VALORES CORRIENTES- 30 DÍAS",
            None,
        ),
        (
            None,
            None,
            None,
            None,
            None,
            "EN GANCHO USD/kg",
            "% participación (a)",
            "% rendimiento (a)",
            "A CAMPO",
            None,
            "CAMPO A LEVANTAR",
            None,
        ),
        (
            "Sem_Inicio",
            "Sem_Fin",
            "Año",
            "Mes",
            "Sem",
            "En Gancho-Contado-Puesto-USD/kg",
            "En Gancho-Contado-Puesto-Participación",
            "En Gancho-Contado-Puesto-Rendimeinto",
            "USD/kg en Gancho",
            "% rendimiento",
            "USD/kg en Gancho",
            "% Participación (b)",
        ),
    ),
    "primera_fila": 11,
    "columnas": 12,
}

_OVEJA = {
    "filas_cabecera": (8, 9, 10),
    "cabeceras": (
        (
            "Semana",
            None,
            "Año",
            "Mes",
            "Sem",
            "VALORES CONTADO - PUESTO EN FRIGORIFICO",
            None,
            None,
        ),
        (
            None,
            None,
            None,
            None,
            None,
            "EN GANCHO USD/kg",
            "% participación (a)",
            "% rendimiento (a)",
        ),
        (
            "Sem_Inicio",
            "Sem_Fin",
            "Año",
            "Mes",
            "Sem",
            "En Gancho-Contado-Puesto-USD/kg",
            "En Gancho-Contado-Puesto-Participación",
            "En Gancho-Contado-Puesto-Rendimeinto",
        ),
    ),
    "primera_fila": 11,
    "columnas": 8,
}

#: hoja del libro -> layout, producto y columna (1-based) -> campo de precio
HOJAS = {
    "NOVILLO": {
        **_BOVINO,
        "producto": "novillo",
        "precios": {
            6: "en_pie_usd_kg",
            7: "en_predressing_usd_kg",
            10: "en_4ta_balanza_usd_kg",
            13: "corriente_a_campo_usd_kg",
            15: "corriente_puesto_usd_kg",
            17: "corriente_a_levantar_usd_kg",
            20: "corriente_campo_a_levantar_usd_kg",
        },
    },
    "VACA": {
        **_VACA,
        "producto": "vaca",
        "precios": {
            6: "en_pie_usd_kg",
            7: "en_predressing_usd_kg",
            10: "en_4ta_balanza_usd_kg",
            13: "corriente_puesto_usd_kg",
            15: "corriente_a_levantar_usd_kg",
        },
    },
    "VAQUILLONA": {
        **_VAQUILLONA,
        "producto": "vaquillona",
        "precios": {
            6: "en_pie_usd_kg",
            7: "en_predressing_usd_kg",
            10: "en_4ta_balanza_usd_kg",
            13: "corriente_a_campo_usd_kg",
            15: "corriente_puesto_usd_kg",
            17: "corriente_a_levantar_usd_kg",
            20: "corriente_campo_a_levantar_usd_kg",
        },
    },
    "CORDERO": {
        **_CORDERO,
        "producto": "cordero",
        "precios": {
            6: "en_gancho_usd_kg",
            9: "corriente_a_campo_usd_kg",
            11: "corriente_campo_a_levantar_usd_kg",
        },
    },
    "OVEJA": {
        **_OVEJA,
        "producto": "oveja",
        "precios": {6: "en_gancho_usd_kg"},
    },
}
_ORDEN = {nombre: i for i, nombre in enumerate(("novillo", "vaca", "vaquillona", "cordero", "oveja"))}
_ENLACE = re.compile(r'href="([^"]*serie-semanal-precios-de-hacienda\.xlsx)"')


class HaciendaSemanalInvalida(DatosInvalidos):
    """La planilla no tiene la forma que el lector exige."""


def _texto(celda: object) -> Optional[str]:
    if celda is None:
        return None
    texto = " ".join(str(celda).replace("\xa0", " ").split())
    return texto or None


def _vacia(celda: object) -> bool:
    return celda is None or (isinstance(celda, str) and not celda.strip())


def _fecha(celda: object) -> Optional[date]:
    if isinstance(celda, bool):
        return None
    if isinstance(celda, datetime):
        if (celda.hour, celda.minute, celda.second, celda.microsecond) != (0, 0, 0, 0):
            return None
        return celda.date()
    if isinstance(celda, date):
        return celda
    return None


def _precio(celda: object, donde: str) -> Optional[float]:
    if _vacia(celda):
        return None
    if isinstance(celda, bool) or not isinstance(celda, (int, float)):
        raise HaciendaSemanalInvalida(f"{donde}: {celda!r} no es un precio entre 0 y {PRECIO_MAXIMO} USD/kg")
    valor = float(celda)
    if not math.isfinite(valor) or not 0 < valor < PRECIO_MAXIMO:
        raise HaciendaSemanalInvalida(f"{donde}: {celda!r} no es un precio entre 0 y {PRECIO_MAXIMO} USD/kg")
    return valor


def _cabecera(fila: list, n: int) -> tuple:
    valores = list(fila) + [None] * (n - len(fila))
    return tuple(_texto(v) for v in valores[:n])


def _leer_hoja(ruta: Path, hoja: str, filas: list[list], cfg: dict) -> tuple[list[dict], int]:
    n = cfg["columnas"]
    for numero, esperada in zip(cfg["filas_cabecera"], cfg["cabeceras"]):
        if numero > len(filas):
            raise HaciendaSemanalInvalida(f"{ruta.name}: la hoja `{hoja}` no tiene la fila de cabecera {numero}")
        real = _cabecera(filas[numero - 1], n)
        if real != esperada:
            col = next(i for i, (a, b) in enumerate(zip(real, esperada), 1) if a != b)
            raise HaciendaSemanalInvalida(
                f"{ruta.name}: la hoja `{hoja}` cambió de forma en la fila {numero}, columna {col}: "
                f"dice {real[col - 1]!r} y se esperaba {esperada[col - 1]!r}"
            )
    salida: list[dict] = []
    sin_fecha = 0
    vistas: set[str] = set()
    anterior: Optional[date] = None
    for numero, fila in enumerate(filas[cfg["primera_fila"] - 1 :], cfg["primera_fila"]):
        completa = list(fila) + [None] * (n - len(fila))
        completa = completa[:n]
        if all(_vacia(v) for v in completa):
            continue
        inicio = _fecha(completa[0])
        if inicio is None:
            sin_fecha += 1
            continue
        donde = f"{ruta.name}: hoja {hoja}, fila {numero}"
        fin = _fecha(completa[1])
        if fin is None:
            raise HaciendaSemanalInvalida(f"{donde}: Sem_Fin {completa[1]!r} no es una fecha")
        if fin <= inicio:
            raise HaciendaSemanalInvalida(
                f"{donde}: semana_fin {fin.isoformat()} no es posterior a semana_inicio {inicio.isoformat()}"
            )
        clave = inicio.isoformat()
        if clave in vistas:
            raise HaciendaSemanalInvalida(f"{donde}: la semana {clave} aparece dos veces")
        if anterior is not None and inicio < anterior:
            raise HaciendaSemanalInvalida(
                f"{donde}: las semanas no están en orden: {clave} después de {anterior.isoformat()}"
            )
        vistas.add(clave)
        anterior = inicio
        valores: dict[str, Optional[float]] = {}
        for columna, campo in cfg["precios"].items():
            valores[campo] = _precio(completa[columna - 1], f"{donde}, columna {columna} ({campo})")
        fila_out = {
            "producto": cfg["producto"],
            "semana_inicio": clave,
            "semana_fin": fin.isoformat(),
        }
        for campo in CAMPOS[3:]:
            fila_out[campo] = valores.get(campo)
        salida.append(fila_out)
    if len(salida) < MINIMO_SEMANAS:
        raise HaciendaSemanalInvalida(
            f"{ruta.name}: la hoja `{hoja}` trae {len(salida)} semanas, no es la serie semanal de hacienda"
        )
    return salida, sin_fecha


def leer(ruta: Path) -> dict:
    """Las semanas de las cinco hojas de productos, con `sin_fecha` y el rango `desde`/`hasta`.

    Ver el contrato y las trampas en el docstring del módulo. Lee sólo las columnas acotadas de cada hoja:
    el XLSX declara hasta 16.384 columnas y materializarlas sin tope agota la memoria.
    """
    ruta = Path(ruta)
    if hojas.firma(ruta) != "xlsx":
        raise HaciendaSemanalInvalida(
            f"{ruta.name}: no es un XLSX. La extensión no alcanza para decidirlo, así que se mira la firma "
            "del archivo, y la firma dice otra cosa."
        )
    filas_por_hoja: dict[str, list[list]] = {}
    try:
        motor = hojas._motor(ruta)
        with ruta.open("rb") as f:
            libro = motor.load_workbook(f, data_only=True, read_only=True)
            try:
                nombres = [str(n) for n in libro.sheetnames]
                faltan = [hoja for hoja in HOJAS if hoja not in nombres]
                if faltan:
                    raise HaciendaSemanalInvalida(f"{ruta.name}: no tiene la hoja `{faltan[0]}`; tiene {nombres}")
                for hoja, cfg in HOJAS.items():
                    planilla = libro[hoja]
                    filas_por_hoja[hoja] = hojas.exigir_enteros(
                        [
                            list(fila)
                            for fila in planilla.iter_rows(
                                min_row=1, min_col=1, max_col=cfg["columnas"], values_only=True
                            )
                        ],
                        ruta,
                    )
            finally:
                libro.close()
    except hojas.HojasInvalido as e:
        raise HaciendaSemanalInvalida(str(e)) from None
    except HaciendaSemanalInvalida:
        raise
    except Exception as e:  # según dónde caiga el daño falla el ZIP, zlib o el XML: ver `hojas._abrir_xlsx`
        raise HaciendaSemanalInvalida(f"{ruta.name}: el XLSX no se puede leer ({type(e).__name__})") from None

    todas: list[dict] = []
    sin_fecha = 0
    for hoja, cfg in HOJAS.items():
        filas, cuenta = _leer_hoja(ruta, hoja, filas_por_hoja[hoja], cfg)
        todas.extend(filas)
        sin_fecha += cuenta
    todas.sort(key=lambda f: (f["semana_inicio"], _ORDEN[f["producto"]]))
    return {
        "filas": todas,
        "sin_fecha": sin_fecha,
        "desde": todas[0]["semana_inicio"],
        "hasta": todas[-1]["semana_inicio"],
    }


def url_vigente() -> str:
    """La URL del XLSX que INAC publica hoy, sacada de su página de precios. **Sale a la red.**"""
    try:
        html = red.pedir(PAGINA).decode("utf-8", "replace")
    except OSError:
        return URL_RESPALDO
    enlaces = sorted(set(_ENLACE.findall(html)))
    if len(enlaces) != 1:
        raise HaciendaSemanalInvalida(f"{PAGINA}: {len(enlaces)} enlaces a la serie semanal de hacienda, se esperaba 1")
    return enlaces[0] if enlaces[0].startswith("http") else "https://www.inac.uy" + enlaces[0]


def descargar(destino: Path, url: Optional[str] = None) -> Path:
    """Baja la planilla a `destino`. **Sale a la red.**"""
    return red.bajar(url or url_vigente(), destino)


def sello(ruta: Path, *, url: Optional[str] = None, filas: Optional[int] = None) -> procedencia.Sello:
    """El sello de procedencia de una copia: fuente, URL, fecha de la copia, sha256, filas y términos de INAC."""
    return procedencia.sello(
        "INAC, serie semanal de precios de hacienda",
        ruta=Path(ruta),
        url=url or URL_RESPALDO,
        filas=filas,
        proveedor="INAC",
        licencia=None,
        licencia_url=TERMINOS,
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.inac_hacienda_semanal", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja la serie semanal de hacienda (sale a la red)")
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="los precios de los cinco productos entre dos semanas de un archivo")
    v.add_argument("archivo", type=Path)
    v.add_argument("desde")
    v.add_argument("hasta")
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(descargar(args.destino))
        return 0
    try:
        datos = leer(args.archivo)
    except (HaciendaSemanalInvalida, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    print(f"# {len(datos['filas'])} filas, {datos['desde']} a {datos['hasta']}")
    for f in datos["filas"]:
        if args.desde <= f["semana_inicio"] <= args.hasta:
            print(
                f"{f['semana_inicio']} {f['producto']} en pie {f['en_pie_usd_kg']} "
                f"4ta balanza {f['en_4ta_balanza_usd_kg']} en gancho {f['en_gancho_usd_kg']}"
            )
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "inac_hacienda_semanal",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-24",
    "trampa": (
        "Cinco hojas con tres layouts y hasta 16.384 columnas declaradas; una fecha en texto (31/02/2021) en "
        "NOVILLO se saltea y se cuenta; Sem_Fin no siempre son seis días; Año/Mes/Sem están a medio llenar; "
        "«en pie» y «en 4ta balanza» no son comparables."
    ),
}


def verificar_fuente(d: Path) -> dict:
    """Las 5.788 filas de las cinco hojas; un precio o una cabecera que cambie rechaza la lectura."""
    ruta = descargar(d / "hacienda_semanal.xlsx")
    return {"ruta": ruta, **registro.forma(leer(ruta)["filas"])}
