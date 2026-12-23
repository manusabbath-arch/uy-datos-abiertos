"""Capas geográficas oficiales: cuencas, áreas protegidas, playas, aguas navegables y asentamientos.

Todas salen por WFS en GeoJSON y en grados (EPSG:4326). Qué hay, medido el 2026-12-13:

- `cuencas_1` a `cuencas_5` (DINAGUA): 6, 47, 298, 917 y 1.426 cuencas. El código de una cuenca tiene
  tantos dígitos como su nivel y los primeros son los de la cuenca que la contiene. Cada nivel suma
  unos 176.260 km².
- `areas_protegidas` (ambiente.gub.uy): 23 polígonos, con su estado respecto del SNAP. El ingreso más
  reciente que declara es del 2023-09-19.
- `playas` (ambiente.gub.uy): 237 puntos con nombre y departamento.
- `planos_balnearios` (MTOP): 1.110 planos de fraccionamiento de 206 balnearios en 5 departamentos,
  registrados entre 1912 y 2016.
- `cursos_navegables` (MTOP): 52 cursos de agua navegables y flotables, como líneas.
- `lagunas` (MTOP): las 7 lagunas públicas.
- `asentamientos` (PMB, publicados por el MIDES): 607 asentamientos irregulares. La capa se llama
  `ai_pmb_2014`: **es una foto vieja**, no la situación de hoy.

El catálogo de capas candidatas salió de revisar `geouy` (https://github.com/RichDeto/geouy); las
URL y los nombres de capa se volvieron a medir contra cada servidor.

Las trampas
-----------
1. **La capa que se llama «balnearios» no son balnearios.** Cada elemento es un plano de
   fraccionamiento: un balneario tiene muchos. Contarlos como balnearios da 1.110 donde hay 206.
2. **Esa capa trae nombres de propietarios y de agrimensores.** No se piden (`propertyName`) y, si el
   archivo los trae igual, el lector no los devuelve.
3. **Los departamentos de los asentamientos vienen mal codificados** ("RÃƒÂ\\x8dO NEGRO", "SAN JOS?"):
   el nombre sale de `coddepto`, el código del INE, y no del texto.
4. **Los departamentos de los planos vienen rellenos con espacios** ("CANELONES      ").
5. **Un WFS puede cortar la respuesta** en un máximo de elementos: si `totalFeatures` no coincide con
   los que llegaron, se rechaza.
6. **Una respuesta de error del WFS viene en XML**, con HTTP 200. Se rechaza al leer.
7. **Las áreas protegidas traen una tercera coordenada** (altura), que se descarta, y `N/A` como
   categoría, que es un nulo.

Las capas `playas` y `planos_balnearios` no tienen código oficial: se usa el `gid` del servidor, que
solo sirve para no repetir elementos dentro de una copia. `cursos_navegables` y `lagunas` no tienen
código.

Para saber en qué polígono cae un punto se usan `uydatos.limites.ubicar` y `mas_cercana`.

Uso:
    python -m uydatos.capas bajar cuencas_2 datos/cuencas_2.geojson
    python -m uydatos.capas ubicar cuencas_2 datos/cuencas_2.geojson -31.38 -57.96
    python -m uydatos.capas ver playas datos/playas.geojson --departamento Rocha
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Callable, Optional, Sequence

from uydatos import limites, red, registro
from uydatos.errores import DatosInvalidos

_WFS = "service=WFS&version=1.0.0&request=GetFeature&outputFormat=application/json&srsName=EPSG:4326"
_AMBIENTE = f"https://www.ambiente.gub.uy/geoserver/u19600217/ows?{_WFS}&typeName=u19600217:"
_MTOP = "https://geoservicios.mtop.gub.uy/geoserver/"

#: Los departamentos por su código del INE (1 a 19).
_DEPARTAMENTOS = (
    "MONTEVIDEO",
    "ARTIGAS",
    "CANELONES",
    "CERRO LARGO",
    "COLONIA",
    "DURAZNO",
    "FLORES",
    "FLORIDA",
    "LAVALLEJA",
    "MALDONADO",
    "PAYSANDÚ",
    "RÍO NEGRO",
    "RIVERA",
    "ROCHA",
    "SALTO",
    "SAN JOSÉ",
    "SORIANO",
    "TACUAREMBÓ",
    "TREINTA Y TRES",
)


class CapasInvalido(DatosInvalidos):
    """La capa no cumple el contrato de la fuente."""


def _texto(v: Any) -> Optional[str]:
    """Sin espacios en los bordes; un vacío o `N/A` es nulo."""
    s = "" if v is None else str(v).strip()
    return None if s in ("", "N/A") else s


def _numero(v: Any) -> Optional[float]:
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0:
        raise CapasInvalido(f"{v!r} no es un número mayor o igual a cero")
    return v


def _fecha(v: Any) -> Optional[str]:
    """`AAAA-MM-DD` a partir de "1961-05-11Z" o "1989-11-08T02:00:00Z"."""
    s = _texto(v)
    if s is None:
        return None
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}(T[\d:.]+)?Z?", s):
        raise CapasInvalido(f"fecha con un formato no medido: {s!r}")
    return s[:10]


def _departamento_ine(v: Any) -> str:
    if not isinstance(v, int) or not 1 <= v <= len(_DEPARTAMENTOS):
        raise CapasInvalido(f"código de departamento {v!r}: el INE usa de 1 a {len(_DEPARTAMENTOS)}")
    return _DEPARTAMENTOS[v - 1]


def _cuencas(nivel: int, tipo_nombre: str, nombre: str) -> dict:
    return {
        "url": _AMBIENTE + tipo_nombre,
        "fuente": f"DINAGUA, cuencas hidrográficas de nivel {nivel} (ambiente.gub.uy)",
        "geometria": "poligono",
        "codigo": "codcuenca",
        "nivel": nivel,
        "nombre": nombre,
        "departamento": None,
        "datos": {"area_km2": ("area", _numero), "cabecera": ("cabecera", _numero)},
    }


def _navegables(servicio: str, fuente: str, geometria: str, nombre: str) -> dict:
    return {
        "url": f"{_MTOP}rec_hidrograficos/{servicio}/ows?{_WFS}&typeName={servicio}",
        "fuente": fuente,
        "geometria": geometria,
        "codigo": None,
        "nombre": nombre,
        "departamento": None,
        "datos": {"regimen": ("regimen", _texto), "fecha_resolucion": ("fc_res", _fecha)},
    }


CAPAS: dict[str, dict] = {
    "cuencas_1": _cuencas(1, "c097", "nombrec1"),
    "cuencas_2": _cuencas(2, "c098", "nombre_cuenca"),
    "cuencas_3": _cuencas(3, "c099", "nombrec3"),
    "cuencas_4": _cuencas(4, "c261", "nombrec4"),
    "cuencas_5": _cuencas(5, "c262", "nombrec5"),
    "areas_protegidas": {
        "url": _AMBIENTE + "c397",
        "fuente": "Ministerio de Ambiente, áreas protegidas (ambiente.gub.uy)",
        "geometria": "poligono",
        "codigo": "idap",
        "nombre": "nombre",
        "departamento": None,
        "datos": {
            "categoria": ("categoria", _texto),
            "estado": ("estadoavan", _texto),
            "superficie_ha": ("supofha", _numero),
            "decreto": ("decreto", _texto),
            "fecha_ingreso": ("fechaingre", _fecha),
        },
    },
    "playas": {
        "url": _AMBIENTE + "c388",
        "fuente": "Ministerio de Ambiente, playas (ambiente.gub.uy)",
        "geometria": "punto",
        "codigo": "gid",
        "nombre": "nombre",
        "departamento": ("depto", _texto),
        "datos": {},
    },
    "planos_balnearios": {
        # `propertyName` deja fuera de la descarga los nombres de propietarios y agrimensores.
        "url": f"{_MTOP}mb_planos/v_balnearios/ows?{_WFS}&typeName=v_balnearios"
        "&propertyName=gid,balneario,departamento,fecha_reg,area_has,geom",
        "fuente": "MTOP, planos de fraccionamiento de balnearios (geoservicios.mtop.gub.uy)",
        "geometria": "poligono",
        "codigo": "gid",
        "nombre": "balneario",
        "departamento": ("departamento", _texto),
        "datos": {"fecha_registro": ("fecha_reg", _fecha), "area_ha": ("area_has", _numero)},
    },
    "cursos_navegables": _navegables(
        "cursos_nav_flot", "MTOP, cursos de agua navegables y flotables", "linea", "nombre"
    ),
    "lagunas": _navegables("lagunas_publicas", "MTOP, lagunas públicas", "poligono", "nam"),
    "asentamientos": {
        "url": f"https://mapas.mides.gub.uy/geoserver/ows?{_WFS}&typeName=IDE:ai_pmb_2014",
        "fuente": "PMB, asentamientos irregulares (capa 2014), publicados por el MIDES (mapas.mides.gub.uy)",
        "geometria": "poligono",
        "codigo": "cod_ast",
        "nombre": "nom_ast",
        "departamento": ("coddepto", _departamento_ine),
        "datos": {"tipo": ("tipo", _texto), "localidad": ("nombloc", _texto), "observacion": ("obs", _texto)},
    },
}

_TIPOS = {
    "poligono": ("Polygon", "MultiPolygon"),
    "linea": ("LineString", "MultiLineString"),
    "punto": ("Point",),
}


def _punto(par: Sequence[float], donde: str) -> tuple[float, float]:
    lon, lat = par[0], par[1]
    if not (limites._LAT[0] <= lat <= limites._LAT[1] and limites._LON[0] <= lon <= limites._LON[1]):
        raise CapasInvalido(
            f"{donde}: coordenada ({lon}, {lat}) fuera de Uruguay. Si son números grandes, la capa vino en metros: "
            "hay que pedirla con srsName=EPSG:4326."
        )
    return (lon, lat)


def _geometria(geom: Optional[dict], clase: str, donde: str) -> tuple[str, Any, list]:
    """La geometría normalizada: clave de salida, coordenadas (sin altura) y la lista de sus puntos."""
    tipo = (geom or {}).get("type")
    if tipo not in _TIPOS[clase]:
        raise CapasInvalido(f"{donde}: geometría {tipo}, se esperaba {clase}")
    c = geom.get("coordinates")
    if not c:
        raise CapasInvalido(f"{donde}: geometría sin coordenadas")
    if clase == "punto":
        p = _punto(c, donde)
        return "punto", p, [p]
    partes = c if tipo.startswith("Multi") else [c]
    if clase == "linea":
        lineas = [[_punto(p, donde) for p in linea] for linea in partes]
        if not all(lineas):
            raise CapasInvalido(f"{donde}: una línea sin puntos")
        return "lineas", lineas, [p for linea in lineas for p in linea]
    polis = [[[_punto(p, donde) for p in anillo] for anillo in poli] for poli in partes]
    if not all(poli and all(poli) for poli in polis):
        raise CapasInvalido(f"{donde}: un polígono sin puntos")
    return "poligonos", polis, [p for poli in polis for anillo in poli for p in anillo]


def _convertir(campo: str, convertir: Callable[[Any], Any], props: dict, donde: str) -> Any:
    try:
        return convertir(props[campo])
    except CapasInvalido as e:
        raise CapasInvalido(f"{donde}, campo {campo!r}: {e}") from None


def _exigir_capa(capa: str) -> dict:
    if capa not in CAPAS:
        raise CapasInvalido(f"capa {capa!r}: hay {', '.join(CAPAS)}")
    return CAPAS[capa]


def leer(capa: str, ruta: Path) -> list[dict]:
    """Lee una capa bajada. Cada elemento: `codigo`, `nombre`, `departamento` (o None), `datos`, `bbox`
    (lon_min, lat_min, lon_max, lat_max) y, según la capa, `poligonos`, `lineas` o `punto` en (lon, lat)."""
    c, ruta = _exigir_capa(capa), Path(ruta)
    try:
        crudo = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise CapasInvalido(f"{ruta.name}: no es GeoJSON (un error del WFS viene en XML con HTTP 200): {e}") from None
    features = crudo.get("features") if isinstance(crudo, dict) else None
    if not features:
        raise CapasInvalido(f"{ruta.name}: no es una FeatureCollection con elementos")
    total = crudo.get("totalFeatures")
    if isinstance(total, int) and total != len(features):
        raise CapasInvalido(f"{ruta.name}: respuesta recortada, {len(features)} elementos de {total}")

    requeridos = [c["nombre"], *(campo for campo, _ in c["datos"].values())]
    requeridos += [c["codigo"]] if c["codigo"] else []
    requeridos += [c["departamento"][0]] if c["departamento"] else []

    elementos, codigos = [], set()
    for i, f in enumerate(features):
        donde = f"{ruta.name} elemento {i}"
        p = f.get("properties") or {}
        faltan = [campo for campo in requeridos if campo not in p]
        if faltan:
            raise CapasInvalido(f"{donde}: faltan los campos {faltan}")
        nombre = _texto(p[c["nombre"]])
        if nombre is None:
            raise CapasInvalido(f"{donde}: sin nombre")
        codigo = p[c["codigo"]] if c["codigo"] else None
        if c["codigo"]:
            if codigo is None or codigo in codigos:
                raise CapasInvalido(f"{donde}: código {codigo!r} vacío o repetido")
            codigos.add(codigo)
        if "nivel" in c and len(str(codigo)) != c["nivel"]:
            raise CapasInvalido(f"{donde}: el código {codigo} no es de una cuenca de nivel {c['nivel']}")
        clave, coordenadas, puntos = _geometria(f.get("geometry"), c["geometria"], donde)
        elementos.append(
            {
                "codigo": codigo,
                "nombre": nombre,
                "departamento": _convertir(*c["departamento"], p, donde) if c["departamento"] else None,
                "datos": {k: _convertir(campo, fn, p, donde) for k, (campo, fn) in c["datos"].items()},
                "bbox": (
                    min(x[0] for x in puntos),
                    min(x[1] for x in puntos),
                    max(x[0] for x in puntos),
                    max(x[1] for x in puntos),
                ),
                clave: coordenadas,
            }
        )
    return elementos


def descargar(capa: str, destino: Path) -> Path:
    """Baja una capa en GeoJSON, en grados (EPSG:4326). **Sale a la red.** De 55 KB a 8 MB según la capa."""
    return red.bajar(_exigir_capa(capa)["url"], Path(destino))


def _sin_tildes(texto: str) -> str:
    return "".join(x for x in unicodedata.normalize("NFD", texto) if not unicodedata.combining(x)).upper().strip()


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m uydatos.capas", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    b = sub.add_parser("bajar", help="baja una capa en GeoJSON")
    b.add_argument("capa", choices=sorted(CAPAS))
    b.add_argument("destino", type=Path)
    v = sub.add_parser("ver", help="lista los elementos de una capa bajada")
    v.add_argument("capa", choices=sorted(CAPAS))
    v.add_argument("archivo", type=Path)
    v.add_argument("--departamento", help="solo en las capas que traen departamento")
    u = sub.add_parser("ubicar", help="en qué polígono cae un punto")
    u.add_argument("capa", choices=sorted(n for n, c in CAPAS.items() if c["geometria"] == "poligono"))
    u.add_argument("archivo", type=Path)
    u.add_argument("lat", type=float)
    u.add_argument("lon", type=float)
    args = ap.parse_args(argv)
    if args.orden == "bajar":
        print(f"bajado {descargar(args.capa, args.destino)}")
        return 0
    if args.orden == "ver" and args.departamento and not CAPAS[args.capa]["departamento"]:
        ap.error(f"la capa {args.capa} no trae departamento")
    elementos = leer(args.capa, args.archivo)
    if args.orden == "ver":
        for e in elementos:
            if args.departamento and _sin_tildes(e["departamento"] or "") != _sin_tildes(args.departamento):
                continue
            print(e["nombre"] + (f" ({e['departamento']})" if e["departamento"] else ""))
        return 0
    e = limites.ubicar(elementos, args.lat, args.lon)
    print(f"adentro de {e['nombre']} {e['datos']}" if e else "el punto no cae dentro de ningún polígono de la capa")
    return 0


if __name__ == "__main__":
    sys.exit(main())


REGISTRO: registro.Fuente = {
    "lector": "capas",
    "tipo": "url",
    "datasets": (),
    "recurso": None,
    "medido": "2026-12-13",
    "trampa": (
        "La capa «balnearios» son 1.110 planos de fraccionamiento de 206 balnearios, con nombres de propietarios "
        "que no se piden. Los asentamientos son de 2014 y traen los departamentos mal codificados."
    ),
}

# medir_desde_uruguay(d) conserva la medición de antes: el registro no la ve (no entra al CI),
# se corre a mano desde una conexión uruguaya.
SIN_VERIFICAR = (
    "el geoservidor de DINAGUA (ambiente.gub.uy) responde 403 Forbidden desde esta red (medido "
    "el 20/12/2026): no se verifica hasta tener acceso a ese host"
)


def medir_desde_uruguay(d: Path) -> dict:
    """Una sola de las once, la más liviana: las demás las miden los tests `red` de `test_capas.py`."""
    ruta = descargar("playas", d / "playas.json")
    return {"ruta": ruta, **registro.forma(leer("playas", ruta))}
