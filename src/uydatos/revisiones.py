"""Comparar dos copias de la misma fuente: qué cambió, y si el cambio es de dominio.

`procedencia.sello()` dice de dónde salió un número; esto contesta la otra mitad. Medido el
2026-10-17: el archivo de sanciones del DSS declara `metadata_modified` del 2026-03-22 y su sha256
es el mismo del 2026-10-09 — la fecha se movió sin que el archivo cambiara. Al revés también pasa:
ANCAP republicó el 2026-10-12 y cambió el id del recurso. Un sello sin comparación dice «algo».

La regla es la de `docs/plantilla-lector.md`: **un cambio de columnas no es una revisión, es otra
fuente**, y se rechaza. Una fila con una clave repetida tampoco se compara: no se puede decir cuál
de las dos cambió.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path
from typing import Optional, Sequence

from uydatos import errores
from uydatos.errores import DatosInvalidos


class RevisionInvalida(DatosInvalidos):
    """Las dos copias no se pueden comparar con la clave pedida."""


def _leer(ruta: Path, delimitador: str, codificacion: str) -> tuple[list[str], list[list[str]], list[int]]:
    """Encabezado, filas con algún valor, y la línea del archivo donde empieza cada una.

    Una fila sin ningún valor (línea en blanco, o `;;`) no se compara ni se cuenta en ninguna
    parte. El número de línea se guarda antes de filtrar: el rechazo nombra la fila del archivo,
    no la posición entre las que quedaron.
    """
    ruta = Path(ruta)
    if not ruta.is_file():
        raise RevisionInvalida(f"{ruta}: no está en el disco")
    try:
        with ruta.open(encoding=codificacion, newline="") as f:
            lector = csv.reader(f, delimiter=delimitador)
            try:
                encabezado = [c.replace("\ufeff", "").strip() for c in next(lector)]
            except StopIteration:
                raise RevisionInvalida(f"{ruta}: archivo vacío") from None
            filas: list[list[str]] = []
            numeros: list[int] = []
            inicio = lector.line_num + 1
            for campos in lector:
                if any(c.strip() for c in campos):
                    filas.append(campos)
                    numeros.append(inicio)
                inicio = lector.line_num + 1
    except csv.Error as e:
        raise RevisionInvalida(f"{ruta}: CSV ilegible ({e})") from None
    except UnicodeDecodeError as e:
        # La codificación se pide explícita porque no se adivina el dialecto: si no coincide, el
        # rechazo dice qué archivo es y con qué se intentó, en vez de dejar escapar el codec.
        raise RevisionInvalida(f"{ruta}: no se puede leer como {codificacion} ({e})") from None
    return encabezado, filas, numeros


def comparar(
    antes: Path,
    despues: Path,
    *,
    clave: Sequence[str],
    delimitador: str = ";",
    codificacion: str = "utf-8",
    muestra: int = 20,
) -> dict:
    """Compara dos copias por `clave` y declara qué cambió.

    `delimitador` y `codificacion` se piden explícitos: la mayoría de los archivos del catálogo
    viene con `;`, y el de sanciones con cp1252 (medido). Adivinar el dialecto es exactamente lo
    que este paquete no hace, y si la codificación no coincide el rechazo nombra el archivo que no
    se pudo leer.
    """
    enc_a, filas_a, num_a = _leer(antes, delimitador, codificacion)
    enc_d, filas_d, num_d = _leer(despues, delimitador, codificacion)
    if enc_a != enc_d:
        agregadas = [c for c in enc_d if c not in enc_a]
        quitadas = [c for c in enc_a if c not in enc_d]
        if not agregadas and not quitadas:
            # Mismo juego de columnas en otro orden: el motivo lo dice, porque la comparación es
            # por posición y el mismo dato en otra columna es otro dato.
            raise RevisionInvalida(
                f"columnas distintas: las mismas en otro orden ({enc_a} → {enc_d}). "
                "Un cambio de columnas es otra fuente."
            )
        raise RevisionInvalida(
            f"columnas distintas: agregadas {agregadas}, quitadas {quitadas}. Un cambio de columnas es otra fuente."
        )
    _columnas_completas(enc_a, filas_a, num_a, antes, "antes")
    _columnas_completas(enc_d, filas_d, num_d, despues, "después")
    if not all(c in enc_a for c in clave):
        raise RevisionInvalida(f"la clave {list(clave)} no está en las columnas {enc_a}")
    ta, td = _por_clave(enc_a, filas_a, num_a, clave, antes), _por_clave(enc_d, filas_d, num_d, clave, despues)
    cambiadas = sorted(k for k in ta.keys() & td.keys() if ta[k] != td[k])
    agregadas = sorted(td.keys() - ta.keys())
    quitadas = sorted(ta.keys() - td.keys())
    sin_clave = (len(filas_a) - len(ta)) + (len(filas_d) - len(td))
    return {
        "columnas": enc_a,
        "cambio": bool(cambiadas or agregadas or quitadas),
        "filas_agregadas": len(agregadas),
        "filas_quitadas": len(quitadas),
        "filas_cambiadas": len(cambiadas),
        "claves_cambiadas": [list(k) for k in cambiadas[:muestra]],
        "claves_agregadas": [list(k) for k in agregadas[:muestra]],
        "claves_quitadas": [list(k) for k in quitadas[:muestra]],
        "sin_clave": sin_clave,
    }


def _numero(texto: str) -> Optional[float]:
    """El valor como número finito, o `None`. No adivina separadores de miles: si no es un número
    limpio, la fila se cuenta en `no_numericas` y no se compara.

    `nan` e `inf` no son números para restar: `float("nan")` se aceptaba como valor y después
    `abs(delta) > tolerancia` daba falso, así que un cambio de `nan` a un número desaparecía sin
    contarse en ninguna parte (medido el 2026-12-09). Un `inf - inf` da `nan`, y un número real
    contra `inf` da `inf`.
    """
    limpio = texto.strip().replace(" ", "")
    if not limpio:
        return None
    try:
        valor = float(limpio)
    except ValueError:
        return None
    return valor if math.isfinite(valor) else None


def _columnas_completas(
    encabezado: list[str], filas: list[list[str]], numeros: list[int], ruta: Path, nombre: str
) -> None:
    """Una fila con otra cantidad de columnas se rechaza con el archivo y la fila: corta, el dato
    que falta no se puede comparar; larga, no se sabe qué columna se corrió."""
    for n, campos in zip(numeros, filas):
        if len(campos) != len(encabezado):
            raise RevisionInvalida(
                f"{ruta} ({nombre}) fila {n}: {len(campos)} columnas, se esperaban {len(encabezado)}"
            )


def _por_clave(
    encabezado: list[str], filas: list[list[str]], numeros: list[int], clave: Sequence[str], ruta: Path
) -> dict[tuple[str, ...], list[str]]:
    """Las filas por su clave, sin los espacios de los bordes: `A1 ` y `A1` son la misma fila.

    Una fila sin clave no es una fila de dato: se saltea, y el llamador la cuenta aparte por la
    diferencia entre filas leídas y filas indexadas. Una clave repetida se rechaza, porque no se
    puede decir cuál de las dos cambió. Las filas ya tienen que venir con todas sus columnas.
    """
    faltan = [c for c in clave if c not in encabezado]
    if faltan:
        raise RevisionInvalida(f"no están las columnas de la clave: {faltan}")
    posiciones = [encabezado.index(c) for c in clave]
    indice: dict[tuple[str, ...], list[str]] = {}
    for n, campos in zip(numeros, filas):
        k = tuple(campos[i].strip() for i in posiciones)
        if any(not v for v in k):
            continue
        if k in indice:
            raise RevisionInvalida(f"{ruta} fila {n}: clave repetida {k}")
        indice[k] = campos
    return indice


def revisadas(
    antes: Path,
    despues: Path,
    *,
    clave: Sequence[str],
    valor: str,
    delimitador: str = ";",
    codificacion: str = "utf-8",
    tolerancia: float = 0.0,
    muestra: int = 20,
) -> dict:
    """Qué filas que YA estaban cambiaron de `valor`: la revisión del pasado, no las altas y bajas.

    Un archivo que crece agrega filas al final y se nota; uno que se reprocesa **reescribe el
    pasado** y el total no cambia, así que nadie se entera. Medido el 2026-10-17: el archivo de
    sanciones declara `metadata_modified` 2026-03-22 y su sha256 es el del 09/10 — la fecha se movió
    sin que el archivo cambiara; al revés, una fuente puede cambiar el archivo sin mover la fecha.

    `tolerancia` está para la fuente que publica con redondeo: por debajo de eso, no es revisión.
    Las filas con un valor que no es número se cuentan en `no_numericas`, no se saltean en silencio.
    La clave se lee como en `comparar()`: sin espacios en los bordes, las filas sin clave se cuentan
    en `sin_clave`, y una fila con otra cantidad de columnas se rechaza con el archivo y la fila.
    """
    enc_a, filas_a, num_a = _leer(antes, delimitador, codificacion)
    enc_d, filas_d, num_d = _leer(despues, delimitador, codificacion)
    if enc_a != enc_d:
        raise RevisionInvalida(f"los encabezados no coinciden: {antes.name} contra {despues.name}")
    if valor not in enc_d:
        raise RevisionInvalida(f"no hay columna `{valor}`: están {enc_d}")
    i_valor = enc_d.index(valor)
    _columnas_completas(enc_a, filas_a, num_a, antes, "antes")
    _columnas_completas(enc_d, filas_d, num_d, despues, "después")
    a = _por_clave(enc_d, filas_a, num_a, clave, antes)
    d = _por_clave(enc_d, filas_d, num_d, clave, despues)
    revisadas_, no_numericas = [], 0
    for k in sorted(a.keys() & d.keys()):
        va, vd = _numero(a[k][i_valor]), _numero(d[k][i_valor])
        if va is None or vd is None:
            no_numericas += 1
            continue
        delta = vd - va
        if abs(delta) > tolerancia:
            revisadas_.append({"clave": list(k), "antes": va, "despues": vd, "delta": round(delta, 6)})
    mayores = sorted(revisadas_, key=lambda r: abs(r["delta"]), reverse=True)[:muestra]
    return {
        "revisadas": len(revisadas_),
        "nuevas": len(d.keys() - a.keys()),
        "borradas": len(a.keys() - d.keys()),
        "no_numericas": no_numericas,
        "sin_clave": (len(filas_a) - len(a)) + (len(filas_d) - len(d)),
        "mayores": mayores,
    }


def desde_json(antes: Path, despues: Path, *, variacion: float = 0.2, minimo: int = 10) -> dict:
    """Qué cambió entre dos informes de `python -m uydatos.verificar --json`.

    El umbral de filas es `max(minimo, variación × las de antes)`: una fuente que agrega cien filas
    por semana no es noticia; una que pierde el 20% sí. Un cambio de columnas se informa antes que
    el de filas, porque explica el otro; el mismo juego en otro orden también es un cambio
    (`{"nuevas": [], "idas": [], "orden": True}`), porque la comparación por clave es posicional.
    """

    def cargar(p: Path) -> dict[str, dict]:
        try:
            datos = json.loads(p.read_text(encoding="utf-8"))
            return {f["lector"]: f for f in datos["fuentes"]}
        except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError) as e:
            raise RevisionInvalida(f"{p}: no es un informe de `uydatos.verificar` ({type(e).__name__}: {e})") from None

    a, d = cargar(antes), cargar(despues)
    rompieron, sin_medir, volvieron, columnas, filas = [], [], [], [], []
    for lector in sorted(a.keys() & d.keys()):
        fa, fd = a[lector], d[lector]
        if fa["ok"] and fd.get("estado"):
            # No contestó, o ya no se verifica: no se midió, y eso no dice que se haya roto.
            sin_medir.append({"lector": lector, "estado": fd["estado"], "motivo": fd["motivo"]})
            continue
        if fa["ok"] and not fd["ok"]:
            rompieron.append({"lector": lector, "motivo": fd["motivo"]})
            continue
        if not fd["ok"]:
            continue
        if not fa["ok"]:
            # Antes no se pudo medir, así que no hay columnas ni filas contra las que comparar: todas
            # parecerían nuevas. Que vuelva es una noticia, no un cambio de forma.
            volvieron.append(lector)
            continue
        nuevas = sorted(set(fd["columnas"]) - set(fa["columnas"]))
        idas = sorted(set(fa["columnas"]) - set(fd["columnas"]))
        if nuevas or idas:
            columnas.append({"lector": lector, "nuevas": nuevas, "idas": idas})
            continue
        # Mismo juego de columnas en otro orden es un cambio de forma, no un informe sano: la
        # comparación de `comparar()` es por posición y el mismo dato en otra columna es otro dato.
        if fd["columnas"] != fa["columnas"]:
            columnas.append({"lector": lector, "nuevas": [], "idas": [], "orden": True})
            continue
        umbral = max(minimo, int(fa["filas"] * variacion))
        if abs(fd["filas"] - fa["filas"]) > umbral:
            filas.append({"lector": lector, "antes": fa["filas"], "despues": fd["filas"]})
    tocados = (
        set(volvieron)
        | {r["lector"] for r in rompieron}
        | {c["lector"] for c in columnas}
        | {f["lector"] for f in filas}
    )
    return {
        "aparecen": sorted(set(d) - set(a)),
        "desaparecen": sorted(set(a) - set(d)),
        "rompieron": rompieron,
        "sin_medir": sin_medir,
        "volvieron": volvieron,
        "columnas": columnas,
        "filas": filas,
        # Sanas son las que se midieron y no cambiaron. Una fuente que pide un parámetro no está sana:
        # está sin medir, y contarla infla el verde (medido el 19/10: «sanas 19» con 8 sin medir).
        "sanos": sorted(lector for lector in a.keys() & d.keys() if d[lector]["ok"] and lector not in tocados),
    }


def markdown(comparacion: dict, titulo: str = "") -> str:
    """La comparación como tabla, para el resumen del CI o para un documento.

    Las fuentes sanas se cuentan, no se listan: trece filas verdes esconden la que importa. Y un
    informe sin cambios lo dice con una frase, porque un texto vacío no se distingue de uno que no
    se pudo hacer.
    """
    lineas = [f"## {titulo}", ""] if titulo else []
    filas = []
    for r in comparacion["rompieron"]:
        filas.append((r["lector"], "rompió", r["motivo"]))
    for s in comparacion.get("sin_medir", []):
        filas.append((s["lector"], s["estado"], s["motivo"]))
    for lector in comparacion.get("volvieron", []):
        filas.append((lector, "volvió", ""))
    for c in comparacion["columnas"]:
        # Las que se fueron primero: se lee como un diff.
        partes = [f"-{x}" for x in c["idas"]] + [f"+{x}" for x in c["nuevas"]]
        detalle = " ".join(partes) or ("mismo juego en otro orden" if c.get("orden") else "")
        filas.append((c["lector"], "columnas", detalle))
    for f in comparacion["filas"]:
        filas.append((f["lector"], "filas", f"{f['antes']} → {f['despues']}"))
    for lector in comparacion["aparecen"]:
        filas.append((lector, "aparece", ""))
    for lector in comparacion["desaparecen"]:
        filas.append((lector, "desaparece", ""))
    if filas:
        lineas += ["| fuente | qué pasó | detalle |", "|---|---|---|"]
        lineas += [f"| `{a}` | {b} | {c} |" for a, b, c in filas]
        lineas.append("")
    else:
        lineas += ["Sin cambios de forma.", ""]
    # Ordenadas acá y no confiando en el llamador: la tabla no cambia porque cambie el orden del dict.
    lineas.append(f"sanas {len(comparacion['sanos'])}: {', '.join(sorted(comparacion['sanos'])) or 'ninguna'}")
    return "\n".join(lineas) + "\n"


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.revisiones", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    j = sub.add_parser("desde-json", help="compara los dos últimos informes de verificar de un directorio")
    j.add_argument("directorio", type=Path)
    args = ap.parse_args(argv)
    informes = sorted(args.directorio.glob("fuentes-*.json"))
    if len(informes) < 2:
        print(f"hacen falta dos informes en {args.directorio}: hay {len(informes)}")
        return 2
    r = desde_json(informes[-2], informes[-1])
    print(f"# {informes[-2].name} → {informes[-1].name}")
    for clave in ("rompieron", "volvieron", "columnas", "filas", "aparecen", "desaparecen"):
        for fila in r[clave]:
            print(f"{clave:<12} {fila}")
    print(f"sanos {len(r['sanos'])}: {', '.join(r['sanos']) or 'ninguno'}")
    return 0 if not r["rompieron"] and not r["columnas"] else 1


if __name__ == "__main__":
    sys.exit(errores.correr(main))
