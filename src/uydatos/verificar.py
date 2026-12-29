"""El contrato de forma de las fuentes: se baja cada una, se lee entera y se informa su forma.

`fuentes.deriva()` dice si la fecha del recurso se movió. Esto dice otra cosa: si el lector todavía
la lee. Medido el 2026-10-17, INUMET republica sus seis CSV todos los días, así que su fecha cambia
siempre y no es una alarma; una columna que falta, o 98.000 filas que se vuelven 12, sí.

La forma se mide sobre lo que el lector **devuelve**, no sobre el archivo: si el lector cambió de
columnas, el informe habla de los datos, no del nombre del CSV.

Medido el 2026-10-19: `limites` da un sha256 distinto en dos bajadas seguidas, con los mismos bytes
(4.709.102) y las mismas 20 filas. La causa es que el WFS escribe su hora en `timeStamp`. Un adaptador
declara esos campos en `"ignorar"` y el sello se calcula sin ellos.

Una fuente sin medir lleva `estado`: `no contestó` (`red.no_contesto`) o `no se verifica` (`PENDIENTES`).
Las dos son `ok: False`, pero no dicen que la fuente se haya roto.

    python -m uydatos.verificar                      # las que se verifican sin parámetros
    python -m uydatos.verificar ancap sanciones      # solo esas
    python -m uydatos.verificar --salida datos/fuentes-2026-10-18.json
    python -m uydatos.verificar --salida hoy.json --baseline docs/fuentes.json --falla-si-cambio
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from datetime import date
from pathlib import Path
from typing import Callable, Optional, Sequence

from uydatos import (
    errores,
    fuentes,
    red,
    registro,
    revisiones,
)

# Viven en `registro` para que un lector que se declara en su módulo las use sin importar este.
_forma = registro.forma
_serie = registro.serie


def _sha(ruta: Path) -> tuple[int, str]:
    """Bytes y sha256 de un archivo, o del conjunto si es un directorio (por nombre y contenido).

    El sello de un directorio no puede ser el del último archivo: tiene que cambiar si cambia
    cualquiera, y no cambiar si se baja dos veces el mismo conjunto.
    """
    if ruta.is_file():
        datos = ruta.read_bytes()
        return len(datos), hashlib.sha256(datos).hexdigest()
    if ruta.is_dir():
        h, total = hashlib.sha256(), 0
        for p in sorted(ruta.rglob("*")):
            if p.is_file():
                b = p.read_bytes()
                total += len(b)
                h.update(p.relative_to(ruta).as_posix().encode())
                h.update(hashlib.sha256(b).digest())
        return total, h.hexdigest()
    raise OSError(f"el adaptador no dejó nada en {ruta}")


def _sello(ruta: Path, ignorar: Sequence[str]) -> tuple[int, str]:
    """Bytes y sha256; con `ignorar`, los del objeto JSON sin esos campos de primer nivel.

    Los bytes son los del JSON normalizado (claves ordenadas, sin espacios), no los del archivo: así
    el par dice lo mismo de dos bajadas del mismo dato.
    """
    if not ignorar:
        return _sha(ruta)
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    for campo in ignorar:
        datos.pop(campo, None)
    normalizado = json.dumps(datos, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return len(normalizado), hashlib.sha256(normalizado).hexdigest()


# Un adaptador por fuente, con la API que esa fuente tiene. No se inventa una interfaz común: lo que
# se unifica es la SALIDA (filas, columnas, bytes, sha256), que es lo único que se compara entre
# semanas. Un lector nuevo declara su adaptador (`verificar_fuente`) o su motivo (`SIN_VERIFICAR`) en
# su propio módulo, y `registro` lo suma a estas tablas; el test exige que no falte ninguno.


_ADAPTADORES: dict[str, Callable[[Path], dict]] = {}

_MOTIVOS: dict[str, str] = {}

_DECLARADOS = registro.descubrir()
VERIFICAR: dict[str, Callable[[Path], dict]] = registro.unir(
    _ADAPTADORES, {n: d["verificar"] for n, d in _DECLARADOS.items() if d["verificar"]}, "los adaptadores"
)
PENDIENTES: dict[str, str] = registro.unir(
    _MOTIVOS, {n: d["pendiente"] for n, d in _DECLARADOS.items() if d["pendiente"]}, "los pendientes"
)


def verificar(lector: str, destino: Optional[Path] = None) -> dict:
    """Baja y lee una fuente; devuelve su forma y su sello. **Sale a la red.**

    `destino` deja los archivos en un subdirectorio nuevo por adquisición (para mirarlos);
    si no se pasa, se usa un directorio temporal que se borra. Nunca levanta: un rechazo del
    lector se informa con `ok: False` y el motivo, porque el informe semanal tiene que decirlas
    todas aunque una esté rota.
    """
    if lector not in fuentes.FUENTES:
        raise KeyError(f"{lector}: no está en el manifiesto")
    base = {"lector": lector, "filas": 0, "columnas": [], "bytes": 0, "sha256": ""}
    if lector in PENDIENTES:
        return {**base, "ok": False, "motivo": PENDIENTES[lector], "estado": "no se verifica"}
    if destino is not None:
        destino.mkdir(parents=True, exist_ok=True)
        # Cada adquisición tiene su propio directorio, incluso al repetir un lector.
        captura = Path(tempfile.mkdtemp(prefix=f"{lector}-", dir=destino))
        return _en(lector, captura, base)
    with tempfile.TemporaryDirectory() as tmp:
        return _en(lector, Path(tmp), base)


def _en(lector: str, directorio: Path, base: dict) -> dict:
    try:
        forma = VERIFICAR[lector](directorio)
        if forma.get("filas", 0) <= 0:
            raise errores.DatosInvalidos("leyó cero filas: una fuente vacía no es una fuente sana")
        ruta = forma.pop("ruta")
        bytes_, sha = _sello(ruta, forma.pop("ignorar", ()))
    except Exception as e:  # no solo `DatosInvalidos`: un lector con un bug no se lleva el informe de los demás
        roto = {**base, "ok": False, "motivo": f"{type(e).__name__}: {e}"}
        if isinstance(e, red.ErrorDeRed) and red.no_contesto(e):
            roto["estado"] = "no contestó"
        return roto
    return {**base, **forma, "ok": True, "motivo": "", "bytes": bytes_, "sha256": sha}


def esquema(informe: dict) -> str:
    """El diccionario observado: qué columnas devuelve hoy cada fuente, con su fecha.

    No declara tipos a propósito: el paquete no los declara en ningún lado, y un tipo inventado
    sería una promesa que el lector no cumple. Es el contrato tal como se midió, no como se desearía.
    """
    lineas = [f"# El contrato observado de las fuentes (informe del {informe['fecha']})"]
    for f in informe["fuentes"]:
        if f["ok"]:
            lineas.append(f"{f['lector']:<14} {f['filas']:>7} filas  {', '.join(f['columnas'])}")
        else:
            lineas.append(f"{f['lector']:<14} {'--':>7}       {f['motivo']}")
    return "\n".join(lineas) + "\n"


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.verificar", description=__doc__.splitlines()[0])
    ap.add_argument("lectores", nargs="*", help="por defecto, todas las del manifiesto")
    ap.add_argument(
        "--salida",
        "--json",
        dest="salida",
        type=Path,
        help="deja el informe en este archivo, para comparar semanas (`--json` es el nombre viejo)",
    )
    ap.add_argument("--destino", type=Path, help="deja los archivos bajados en este directorio")
    ap.add_argument("--baseline", type=Path, help="compara contra este informe y escribe qué cambió")
    ap.add_argument("--esquema", type=Path, help="lee un informe ya hecho y lo muestra como diccionario, sin red")
    ap.add_argument(
        "--falla-si-cambio",
        action="store_true",
        help="sale 1 si una fuente se rompió o cambió de columnas",
    )
    args = ap.parse_args(argv)
    if args.esquema:
        print(esquema(json.loads(args.esquema.read_text(encoding="utf-8"))), end="")
        return 0
    informe = []
    for lector in sorted(args.lectores or fuentes.FUENTES):
        try:
            r = verificar(lector, args.destino)
        except KeyError as e:
            print(f"{lector:<14} --  {e}")
            return 2
        informe.append(r)
        if r["ok"]:
            detalle = (
                f"{r['filas']:>7} filas  {len(r['columnas']):>2} columnas  {r['bytes']:>10} bytes  {r['sha256'][:12]}"
            )
        else:
            detalle = r["motivo"]
        print(f"{lector:<14} {'ok' if r['ok'] else '--':<3} {detalle}")
    if args.salida:
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        cuerpo = {"fecha": date.today().isoformat(), "fuentes": informe}
        args.salida.write_text(json.dumps(cuerpo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    fallaron = [r["lector"] for r in informe if not r["ok"] and r["lector"] in VERIFICAR]
    cambio = False
    if args.baseline:
        if not args.salida:
            print("--baseline necesita --salida: sin el informe de hoy no hay nada que comparar")
            return 2
        comparacion = revisiones.desde_json(args.baseline, args.salida)
        print(revisiones.markdown(comparacion), end="")
        cambio = bool(comparacion["rompieron"] or comparacion["columnas"])
    return 1 if fallaron or (args.falla_si_cambio and cambio) else 0


if __name__ == "__main__":
    sys.exit(errores.correr(main))
