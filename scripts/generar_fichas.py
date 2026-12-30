"""Genera `docs/fichas/<lector>.md` y `docs/fichas.md` desde el manifiesto.

No sale a la red: lee `fuentes.FUENTES`, `docs/fuentes.json`, `docs/licencias.json`,
el README (fuente y qué trae) y `docs/cli.md` (ejemplo, si hay).

    python scripts/generar_fichas.py
    python scripts/generar_fichas.py --check
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DIR = RAIZ / "docs" / "fichas"
INDICE = RAIZ / "docs" / "fichas.md"
BASELINE = RAIZ / "docs" / "fuentes.json"
LICENCIAS = RAIZ / "docs" / "licencias.json"
README = RAIZ / "README.md"
CLI = RAIZ / "docs" / "cli.md"

FILA = re.compile(
    r"^\| `uydatos\.([a-z0-9_]+)` \| ([^|]+) \| ([^|]+) \| ([^|]+) \|",
    re.MULTILINE,
)
CLI_LINEA = re.compile(r"python -m uydatos\.([a-z0-9_]+)\b.*")

SOLO_BIBLIOTECA = frozenset({"rut", "semanas"})


def _readme() -> dict[str, tuple[str, str]]:
    texto = README.read_text(encoding="utf-8")
    return {m.group(1): (m.group(2).strip(), m.group(3).strip()) for m in FILA.finditer(texto)}


def _cli() -> dict[str, str]:
    por: dict[str, str] = {}
    for linea in CLI.read_text(encoding="utf-8").splitlines():
        encontrada = CLI_LINEA.search(linea.strip())
        if encontrada and encontrada.group(1) not in por:
            por[encontrada.group(1)] = linea.strip()
    return por


def _licencias() -> dict[str, list[dict]]:
    datos = json.loads(LICENCIAS.read_text(encoding="utf-8"))
    por: dict[str, list[dict]] = defaultdict(list)
    # Los catálogos propios no forman parte del control semanal del catálogo nacional.
    for fila in [*datos["licencias"], *datos.get("otros_catalogos", [])]:
        por[fila["lector"]].append(fila)
    return por


def _ficha(
    nombre: str,
    fuente: dict,
    baseline: dict | None,
    readme: dict[str, tuple[str, str]],
    cli: dict[str, str],
    licencias: dict[str, list[dict]],
    fecha_informe: str,
) -> str:
    origen, que = readme.get(nombre, ("", ""))
    lineas = [
        f"# `uydatos.{nombre}`",
        "",
        f"- **Tipo:** `{fuente['tipo']}`",
        f"- **Medido:** {fuente['medido']}",
    ]
    if origen:
        lineas.append(f"- **Fuente:** {origen}")
    if que:
        lineas.append(f"- **Qué trae:** {que}")
    if fuente["datasets"]:
        ds = ", ".join(f"`{d}`" for d in fuente["datasets"])
        lineas.append(f"- **Datasets:** {ds}")
    lineas += ["", "## Trampa principal", "", fuente["trampa"], ""]

    lineas += [f"## Línea de base (informe del {fecha_informe})", ""]
    if baseline and baseline.get("ok"):
        cols = ", ".join(f"`{c}`" for c in baseline["columnas"])
        lineas.append(f"{baseline['filas']} filas · {baseline['bytes']} bytes · `sha256:{baseline['sha256']}`")
        lineas.append("")
        lineas.append(f"Columnas: {cols}")
    elif baseline:
        lineas.append(baseline.get("motivo") or "sin forma en la línea de base")
    else:
        lineas.append("No figura en `docs/fuentes.json`.")
    lineas.append("")

    lineas += ["## Licencia", ""]
    filas_lic = licencias.get(nombre, [])
    if not filas_lic:
        lineas.append(
            "No figura en `docs/licencias.json`: la fuente no pasa por el catálogo nacional, "
            "o no se midió todavía. Ver [licencias-medicion](../2026-12-21-licencias-medicion.md)."
        )
    else:
        lineas.append("| Dataset | Proveedor | Licencia |")
        lineas.append("|---|---|---|")
        for f in filas_lic:
            lic = f.get("licencia") or "no declara"
            ds = f.get("dataset") or "—"
            recurso = f" / `{f['recurso']}`" if f.get("recurso") else ""
            lineas.append(f"| `{ds}`{recurso} | {f.get('proveedor') or '—'} | {lic} |")
        notas = []
        for f in filas_lic:
            detalles = []
            if f.get("fecha_revision"):
                detalles.append(f"Revisión: {f['fecha_revision']}")
            if f.get("evidencia"):
                detalles.append(f"[Evidencia]({f['evidencia']})")
            if f.get("motivo_sin_licencia"):
                detalles.append(f"Motivo: {f['motivo_sin_licencia']}")
            if f.get("terminos"):
                detalles.append(f"Términos: «{f['terminos']}»")
            if detalles:
                alcance = f.get("recurso") or f.get("dataset") or f["proveedor"]
                notas.append(f"- `{alcance}`: " + " · ".join(detalles))
        if notas:
            lineas += ["", *notas]
    lineas.append("")

    lineas += ["## CLI", ""]
    if nombre in SOLO_BIBLIOTECA:
        lineas.append("No tiene CLI: es un módulo de biblioteca (`python -m uydatos` no lo lista).")
    elif nombre in cli:
        lineas.append("```sh")
        lineas.append(cli[nombre])
        lineas.append("```")
    else:
        lineas.append("Sin ejemplo en `docs/cli.md`.")
    lineas += ["", "[Referencia de la API](../referencia.md)", ""]
    return "\n".join(lineas) + "\n"


def render() -> dict[str, str]:
    sys.path.insert(0, str(RAIZ / "src"))
    from uydatos import fuentes

    informe = json.loads(BASELINE.read_text(encoding="utf-8"))
    por_base = {f["lector"]: f for f in informe["fuentes"]}
    readme = _readme()
    cli = _cli()
    licencias = _licencias()
    fecha = informe["fecha"]

    archivos: dict[str, str] = {}
    indice = [
        "# Fichas de los lectores",
        "",
        "Una página por lector del manifiesto, generada con `python scripts/generar_fichas.py`",
        "desde `fuentes.FUENTES`, `docs/fuentes.json`, `docs/licencias.json` y el README.",
        "No sale a la red.",
        "",
        "| Lector | Tipo | Medido | Trampa |",
        "|---|---|---|---|",
    ]
    for nombre in sorted(fuentes.FUENTES):
        fila = fuentes.FUENTES[nombre]
        archivos[nombre] = _ficha(nombre, fila, por_base.get(nombre), readme, cli, licencias, fecha)
        trampa = fila["trampa"].replace("|", "\\|")
        if len(trampa) > 120:
            trampa = trampa[:117] + "…"
        indice.append(f"| [`{nombre}`](fichas/{nombre}.md) | `{fila['tipo']}` | {fila['medido']} | {trampa} |")
    indice += ["", "[← Inicio](index.md)", ""]
    archivos["__indice__"] = "\n".join(indice)
    return archivos


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    archivos = render()
    indice = archivos.pop("__indice__")
    if args.check:
        problemas = []
        if not INDICE.exists() or INDICE.read_text(encoding="utf-8") != indice:
            problemas.append("docs/fichas.md")
        existentes = {p.stem for p in DIR.glob("*.md")} if DIR.exists() else set()
        esperados = set(archivos)
        if existentes != esperados:
            problemas.append(f"set de fichas {sorted(esperados ^ existentes)[:8]}")
        for nombre, texto in archivos.items():
            ruta = DIR / f"{nombre}.md"
            if not ruta.exists() or ruta.read_text(encoding="utf-8") != texto:
                problemas.append(f"docs/fichas/{nombre}.md")
        if problemas:
            print("fichas desactualizadas: corré python scripts/generar_fichas.py")
            print("  " + ", ".join(problemas[:12]))
            return 1
        print("docs/fichas al día")
        return 0
    DIR.mkdir(parents=True, exist_ok=True)
    INDICE.write_text(indice, encoding="utf-8")
    for nombre, texto in archivos.items():
        (DIR / f"{nombre}.md").write_text(texto, encoding="utf-8")
    huérfanas = {p.stem for p in DIR.glob("*.md")} - set(archivos)
    for h in huérfanas:
        (DIR / f"{h}.md").unlink()
    print(f"escribió {len(archivos)} fichas y {INDICE.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
