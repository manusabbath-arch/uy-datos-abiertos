"""Cartera de proyectos del Fondo de Desarrollo del Interior (FDI) por departamento, del tablero de la OPP.

La fuente es el tablero de ejecución que la OPP incrusta en `https://opp.gub.uy/fondo-desarrollo-interior`:
`https://www.opp.gub.uy/dashboard_fdi/ejecucion_2.php?publico=&id_programa=2&id_organismo={n}&mes={m}&anio={a}`.
Devuelve HTML con cuatro tablas: el presupuesto del departamento en el año, los proyectos por categoría,
la cartera (código, nombre, categoría, estado, financiamiento, certificado y saldo) y las certificaciones
de cada proyecto mes a mes. El número de cada departamento sale del `<select id="organismo">` de
`https://www.opp.gub.uy/dashboard_fdi/`.

No hay dataset en el catálogo nacional: medido el 14/12/2026, la búsqueda «FDI intendencias» no devuelve
nada. Las noticias de la Comisión Sectorial de Descentralización traen los proyectos aprobados, pero
algunas sesiones sin montos; el Mirador Ciudadano del OTU (`otu.opp.gub.uy/mirador`) responde 403 a un
cliente automático.

Medido el 15/12/2026, fuera de Uruguay: el tablero y su raíz respondieron 403 Forbidden (el 14/12
respondían 200). Por eso el lector está en `SIN_VERIFICAR`: no se verifica desde el CI (ver PR #75).

Medido el 14/12/2026, hora de Montevideo
----------------------------------------
- 19 departamentos (21 Artigas a 39 Treinta y Tres). Con `anio=2026` y `mes=12`: 239 proyectos, 153 en
  EJECUCIÓN, 49 SUSPENDIDO, 36 CIERRE, 1 APROBADO. Maldonado: 2 proyectos, presupuesto $ 97.242.496,
  alícuota 2,93 %.
- `mes` es el corte: con `mes=6` la tabla de certificaciones trae las columnas 1 a 6 y el acumulado a junio.

Las trampas, y por qué el lector las corta
------------------------------------------
1. **Un departamento o un año sin datos devuelve una página válida con ceros**: Montevideo (30, que no
   recibe FDI), un número inexistente (99) o 2027 traen el departamento vacío, alícuota «0,00%» y todo en 0.
   El lector la rechaza: cero proyectos no es lo mismo que «el tablero no sabe».
2. **«Financiamiento OPP» no es el costo de la obra.** El FDI paga el 85 % y la intendencia el 15 %, y el
   monto se ajusta con ampliaciones: la Rambla Los Iracundos (FDI2026/1084) figura con $ 94.691.432 y la
   noticia de su aprobación decía $ 125,7 millones.
3. **La cartera de un año incluye proyectos de años anteriores** todavía abiertos (FDI2022/1100 en 2026).
4. **Un mes que todavía no terminó viene en 0**, no vacío: el 14/12/2026, diciembre figuraba con 0 en
   todos los proyectos. El lector lo devuelve como `None`.
5. Los montos van con punto de miles y sin decimales; los porcentajes no se devuelven: se derivan.
6. **El tablero puede rechazar el pedido entero.** El 15/12/2026 respondió 403 desde servidores fuera de
   Uruguay a la consulta y a la raíz `/dashboard_fdi/`, cuando el 14/12 respondía 200. Puede ser un bloqueo
   a pedidos del exterior; no está confirmado. `descargar` lo dice con `FdiSinAcceso` en vez de un error
   genérico de red.

Uso:
    python -m uydatos.opp_fdi bajar cartera.html 29 2026
    python -m uydatos.opp_fdi ver cartera.html
"""

from __future__ import annotations

import argparse
import html
import math
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Optional, Sequence

from uydatos import __version__, errores, red, registro
from uydatos.errores import DatosInvalidos, legible

URL = "https://www.opp.gub.uy/dashboard_fdi/ejecucion_2.php"
URL_TABLERO = "https://www.opp.gub.uy/dashboard_fdi/"
PROGRAMA_FDI = 2
PRIMER_ANIO = 2015
#: La hora de la fuente. Uruguay no tiene horario de verano desde 2015: un desfase fijo no necesita la base
#: de zonas (`tzdata`), que en Windows no viene con Python y este paquete no tiene dependencias.
MONTEVIDEO = timezone(timedelta(hours=-3))
ESTADOS = frozenset({"APROBADO", "EJECUCIÓN", "SUSPENDIDO", "CIERRE", "FINALIZADO", "CERRADO"})
#: Las cabeceras medidas el 14/12/2026, completas: los montos se leen por posición y una columna cambiada
#: de lugar cruzaría certificado y saldo sin cambiar el ancho (con la errata «acumuldas» de la fuente).
_CARTERA = [
    "Código",
    "Nombre",
    "Categoría",
    "Estado",
    "Financiamiento OPP del proyecto",
    "Certificaciones acumuladas (precios básicos)",
    "%",
    "Saldo a ejecutar (precios básicos)",
    "%",
]


def _cabecera_presupuesto(anio: int) -> list[str]:
    return [
        "Departamento",
        "Alicuota",
        f"Presupuesto {anio} ($)",
        f"Presupuesto comprometido {anio} ($)",
        "Presupuesto sin ejecución ($)",
        "Certificaciones acumuldas precios básicos ($)",
        "Certificaciones acumuldas con ajustes ($)",
    ]


class FdiInvalido(DatosInvalidos):
    """El tablero no devolvió la forma medida, o devolvió la página vacía de un departamento o año sin datos."""


class FdiSinAcceso(red.ErrorDeRed):
    """El tablero rechazó el pedido (401, 403 o 451): no es un problema de los datos ni del lector.

    Es un `ErrorDeRed`, con el estado HTTP en `codigo`: la corrida semanal la cuenta como «no contestó».
    """


#: Las respuestas que dicen «no te dejo pasar», no «esto no existe» ni «estoy caído».
_RECHAZOS = frozenset({401, 403, 451})


def _bajar(url_pedida: str, destino: Path) -> Path:
    try:
        return red.bajar(url_pedida, destino, cabeceras={"User-Agent": f"uydatos/{__version__}"})
    except red.ErrorDeRed as e:
        if e.codigo in _RECHAZOS:
            raise FdiSinAcceso(
                f"el tablero del FDI de la OPP rechazó el acceso (HTTP {e.codigo}) a {url_pedida}. No es un "
                "problema de los datos: el servidor no deja pasar el pedido. El 15/12/2026 respondió 403 desde "
                "servidores fuera de Uruguay, cuando el 14/12 respondía 200; puede ser un bloqueo a pedidos desde "
                "el exterior (no confirmado). Probar desde una conexión en Uruguay.",
                codigo=e.codigo,
            ) from e
        raise


def url(departamento: int, anio: int, mes: int = 12) -> str:
    if isinstance(departamento, bool) or not isinstance(departamento, int) or departamento <= 0:
        raise FdiInvalido(f"departamento {departamento!r}: se espera el número del tablero (21 a 39)")
    if not PRIMER_ANIO <= anio <= date.today().year:
        raise FdiInvalido(f"año {anio}: el tablero va de {PRIMER_ANIO} al año en curso")
    if not 1 <= mes <= 12:
        raise FdiInvalido(f"mes {mes}: de 1 a 12")
    return f"{URL}?publico=&id_programa={PROGRAMA_FDI}&id_organismo={departamento}&mes={mes}&anio={anio}"


def descargar(destino: Path, departamento: int, anio: int, mes: int = 12) -> Path:
    """Baja la página del tablero. **Sale a la red.** Si el tablero rechaza el pedido, `FdiSinAcceso`."""
    return _bajar(url(departamento, anio, mes), destino)


def descargar_departamentos(destino: Path) -> Path:
    """Baja el tablero, que trae la lista de departamentos. **Sale a la red.** Si lo rechaza, `FdiSinAcceso`."""
    return _bajar(URL_TABLERO, destino)


def _texto(fragmento: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragmento)).replace("\xa0", " ").split())


def _tablas(h: str) -> list[list[list[str]]]:
    return [
        [
            [_texto(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", fila, re.S)]
            for fila in re.findall(r"<tr.*?</tr>", t, re.S)
        ]
        for t in re.findall(r"<table.*?</table>", h, re.S)
    ]


def _pesos(texto: str, donde: str) -> int:
    if not re.fullmatch(r"-?\d{1,3}(\.\d{3})*", texto):
        raise FdiInvalido(f"{donde}: {texto!r} no es un monto en pesos con punto de miles")
    return int(texto.replace(".", ""))


@errores.lectura(FdiInvalido)
def leer_departamentos(ruta: Path) -> dict[int, str]:
    """Número del tablero → departamento, del `<select id="organismo">`."""
    ruta = Path(ruta)
    with legible(FdiInvalido, ruta):
        h = ruta.read_text(encoding="utf-8")
    select = re.search(r'<select id="organismo"[^>]*>(.*?)</select>', h, re.S)
    if not select:
        raise FdiInvalido(f"{ruta.name}: no trae el selector de departamentos: el tablero cambió de forma")
    deptos = {int(v): _texto(n) for v, n in re.findall(r'<option value="(\d+)">(.*?)</option>', select.group(1), re.S)}
    if len(deptos) != 19:
        raise FdiInvalido(f"{ruta.name}: {len(deptos)} departamentos en el selector, se esperan 19")
    return deptos


def leer(ruta: Path, bajado: Optional[date] = None) -> dict:
    """El presupuesto del departamento, su cartera de proyectos y las certificaciones por mes.

    Rechaza la página vacía que el tablero devuelve para un departamento o un año sin datos. `bajado` es la
    fecha de la copia (por defecto, la de modificación del archivo en hora de Montevideo): un mes que no
    había terminado ese día viene en 0 y se devuelve `None`. Se usa la fecha de la copia y no la de hoy
    para que la misma copia se lea igual en enero que en diciembre.
    """
    ruta = Path(ruta)
    try:
        h = ruta.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        raise FdiInvalido(f"{ruta.name}: ilegible ({e})") from None
    donde = ruta.name
    tablas = _tablas(h)
    if len(tablas) != 4:
        raise FdiInvalido(f"{donde}: {len(tablas)} tablas, se esperan 4: el tablero cambió de forma")
    presupuesto, _, cartera, certificaciones = tablas
    anio_pagina = re.search(r"acumulada (\d{4})", h)
    if not anio_pagina:
        raise FdiInvalido(f"{donde}: no dice de qué año es")
    anio = int(anio_pagina.group(1))
    if len(presupuesto) != 2 or len(presupuesto[1]) != 7:
        raise FdiInvalido(f"{donde}: la tabla de presupuesto no tiene una fila de 7 columnas")
    if presupuesto[0] != _cabecera_presupuesto(anio):
        raise FdiInvalido(f"{donde}: el presupuesto tiene otras columnas o en otro orden: {presupuesto[0]}")
    fila = presupuesto[1]
    if not fila[0]:
        raise FdiInvalido(
            f"{donde}: el tablero devolvió la página vacía (sin departamento, todo en 0): ese departamento o año "
            "no tiene datos del FDI, que no es lo mismo que cero proyectos"
        )
    if not cartera or cartera[0] != _CARTERA:
        raise FdiInvalido(f"{donde}: la cartera tiene otras columnas o en otro orden: {cartera[0] if cartera else []}")
    proyectos = []
    for f in cartera[1:]:
        if len(f) != 9:
            raise FdiInvalido(f"{donde}: un proyecto con {len(f)} columnas, se esperan 9")
        if not re.fullmatch(r"[A-Z]+\d{4}/\d+", f[0]):
            raise FdiInvalido(f"{donde}: código de proyecto {f[0]!r}")
        if f[3] not in ESTADOS:
            raise FdiInvalido(f"{donde}: {f[0]} con estado {f[3]!r} desconocido")
        d = f"{donde} {f[0]}"
        proyectos.append(
            {
                "codigo": f[0],
                "nombre": f[1],
                "categoria": f[2],
                "estado": f[3],
                "financiamiento_opp": _pesos(f[4], d),
                "certificado": _pesos(f[5], d),
                "saldo": _pesos(f[7], d),
            }
        )
    if bajado is None:
        # En hora de Montevideo y no en la de quien lee: 01:00 UTC del 1/1 todavía es diciembre acá.
        bajado = datetime.fromtimestamp(ruta.stat().st_mtime, MONTEVIDEO).date()
    # Un mes que no había terminado cuando se bajó la copia trae 0 en vez de vacío.
    abierto = (lambda m: m >= bajado.month) if anio == bajado.year else (lambda m: anio > bajado.year)
    cab = next((f for f in certificaciones if f[:3] == ["Código", "Nombre", "Estado"]), None)
    if cab is None:
        raise FdiInvalido(f"{donde}: la tabla de certificaciones no trae su encabezado")
    try:
        meses = [int(m) for m in cab[3:-1]]
    except ValueError:
        raise FdiInvalido(f"{donde}: un mes no numérico en las certificaciones: {cab[3:-1]}") from None
    por_mes = {}
    for f in certificaciones:
        if f and re.fullmatch(r"[A-Z]+\d{4}/\d+", f[0]):
            if len(f) != len(cab):
                raise FdiInvalido(f"{donde}: {f[0]} con {len(f)} columnas de certificación, se esperan {len(cab)}")
            por_mes[f[0]] = {m: None if abierto(m) else _pesos(v, f"{donde} {f[0]}") for m, v in zip(meses, f[3:-1])}
    try:
        alicuota = float(fila[1].rstrip("%").replace(",", "."))
    except ValueError:
        raise FdiInvalido(f"{donde}: alícuota {fila[1]!r} no es un porcentaje") from None
    if not math.isfinite(alicuota):  # float() acepta «NaN» e «Infinity»
        raise FdiInvalido(f"{donde}: alícuota {fila[1]!r} no es un porcentaje finito")
    return {
        "departamento": fila[0],
        "anio": anio,
        "alicuota_pct": alicuota,
        "presupuesto": _pesos(fila[2], donde),
        "comprometido": _pesos(fila[3], donde),
        "sin_ejecucion": _pesos(fila[4], donde),
        "certificado_precios_basicos": _pesos(fila[5], donde),
        "certificado_con_ajustes": _pesos(fila[6], donde),
        "hasta_mes": max(meses) if meses else None,
        "proyectos": proyectos,
        "certificaciones_por_mes": por_mes,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.opp_fdi", description=(__doc__ or "").split("\n")[0])
    ap.add_argument("orden", choices=["bajar", "ver"])
    ap.add_argument("archivo", type=Path)
    ap.add_argument("departamento", nargs="?", type=int)
    ap.add_argument("anio", nargs="?", type=int)
    args = ap.parse_args(argv)
    try:
        if args.orden == "bajar":
            print(descargar(args.archivo, args.departamento, args.anio or date.today().year))
            return 0
        cartera = leer(args.archivo)
    except (FdiInvalido, OSError) as e:
        print(f"rechazado: {e}", file=sys.stderr)
        return 1
    print(
        f"# {cartera['departamento']}: {len(cartera['proyectos'])} proyectos, presupuesto $ {cartera['presupuesto']:,}"
    )
    for p in cartera["proyectos"]:
        print(p["codigo"], p["estado"], p["financiamiento_opp"], p["nombre"])
    return 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))


REGISTRO: registro.Fuente = {
    "lector": "opp_fdi",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-14",
    "trampa": (
        "Un departamento o año sin datos devuelve una página válida con todo en 0; un mes que no terminó "
        "viene en 0 y no vacío; el financiamiento OPP no es el costo de la obra."
    ),
}


SIN_VERIFICAR = (
    "el tablero del FDI rechaza con 403 Forbidden los pedidos desde servidores fuera de Uruguay "
    "(medido el 15/12/2026; ver PR #75): no se puede verificar desde el CI, hace falta una conexión uruguaya"
)
