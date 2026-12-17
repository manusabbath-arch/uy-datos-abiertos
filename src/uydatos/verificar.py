"""El contrato de forma de las fuentes: se baja cada una, se lee entera y se informa su forma.

`fuentes.deriva()` dice si la fecha del recurso se movió. Esto dice otra cosa: si el lector todavía
la lee. Medido el 2026-10-17, INUMET republica sus seis CSV todos los días, así que su fecha cambia
siempre y no es una alarma; una columna que falta, o 98.000 filas que se vuelven 12, sí.

La forma se mide sobre lo que el lector **devuelve**, no sobre el archivo: si el lector cambió de
columnas, el informe habla de los datos, no del nombre del CSV.

Medido el 2026-10-19: `limites` da un sha256 distinto en dos bajadas seguidas, con los mismos bytes
(4.709.102) y las mismas 20 filas —el WFS no serializa igual dos veces—. Ahí el sello no se compara
entre semanas; la forma sí.

    python -m uydatos.verificar                      # las que se verifican sin parámetros
    python -m uydatos.verificar ancap sanciones      # solo esas
    python -m uydatos.verificar --salida datos/fuentes-2026-10-18.json
    python -m uydatos.verificar --salida hoy.json --baseline docs/fuentes.json --falla-si-cambio
"""

from __future__ import annotations

import argparse
import hashlib
import json
import tempfile
from datetime import date, timedelta
from pathlib import Path
from typing import Callable, Optional, Sequence

from uydatos import (
    ancap,
    ancap_ventas,
    arce_adjudicaciones,
    arce_llamados,
    bcu,
    bps_observatorio,
    bps_valores,
    capas,
    catalogo,
    censo,
    compras,
    dgi_tasas,
    dgi_vencimientos,
    diea_tierra,
    dinagua,
    elecciones,
    errores,
    fuentes,
    ibge,
    impo_normas,
    impo_valores,
    ina,
    inac_hacienda,
    inale_leche,
    indec,
    ine_ech,
    ine_icc,
    ine_ims,
    ine_ipc,
    inia,
    inia_grilla,
    inumet,
    limites,
    opp_fdi,
    ose_consumo,
    parlamento,
    parlamento_comisiones,
    red,
    revisiones,
    rupe,
    sanciones,
    senaclaft_pep,
    ursea,
)


def _forma(filas: list[dict]) -> dict:
    """La forma de una lista de filas. Cero filas no es una fuente sana: es una fuente vacía."""
    if not filas:
        raise errores.DatosInvalidos("leyó cero filas: una fuente vacía no es una fuente sana")
    return {"filas": len(filas), "columnas": list(filas[0])}


def _serie(serie: dict) -> dict:
    """Una serie `{fecha: valor}` tiene la misma forma que una lista, con dos columnas."""
    if not serie:
        raise errores.DatosInvalidos("la serie llegó vacía")
    return {"filas": len(serie), "columnas": ["fecha", "valor"]}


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


# Un adaptador por fuente, con la API que esa fuente tiene. No se inventa una interfaz común: lo que
# se unifica es la SALIDA (filas, columnas, bytes, sha256), que es lo único que se compara entre
# semanas. Un lector nuevo agrega su adaptador o su motivo en PENDIENTES, y el test lo exige.


def _de_ancap(d: Path) -> dict:
    ruta = ancap.descargar(d / "ancap.csv")
    return {"ruta": ruta, **_forma(ancap.leer_publicaciones(ruta))}


def _de_ancap_ventas(d: Path) -> dict:
    ruta = ancap_ventas.descargar(d / "ventas.csv")
    return {"ruta": ruta, **_forma(ancap_ventas.leer(ruta))}


def _de_bcu(d: Path) -> dict:
    """Un mes cerrado: el corriente puede no tener datos todavía y el rojo sería del calendario."""
    ayer = date.today().replace(day=1) - timedelta(days=1)
    mes = f"{ayer.year}-{ayer.month:02d}"
    bcu.descargar(9800, mes, mes, d)  # 9800 = Unidad Indexada
    return {"ruta": d, **_serie(bcu.leer_serie(d, 9800))}


def _de_censo(d: Path) -> dict:
    """El cuadro 13 (localidades): con la fila Total incluida en el contrato, es el más exigente."""
    ruta = censo.descargar("localidades", d / "censo_localidades.xlsx")
    return {"ruta": ruta, **_forma(censo.leer_localidades(ruta))}


def _de_compras(d: Path) -> dict:
    """El año más nuevo que el catálogo declara, no el corriente.

    Medido el 2026-10-19: el dataset llega a «Compras 2025» y `date.today().year` da
    `ComprasInvalido: no hay «Compras 2026»`, un rojo del calendario y no de la fuente.
    """
    nombres = [r["nombre"].strip() for r in catalogo.recursos(compras.DATASET)]
    anios = sorted(int(n.split()[-1]) for n in nombres if n.startswith("Compras ") and n.split()[-1].isdigit())
    if not anios:
        raise errores.DatosInvalidos(f"{compras.DATASET}: el catálogo no declara ningún «Compras AAAA»")
    ruta = compras.descargar(anios[-1], d / "compras.zip")
    return {"ruta": ruta, **_forma(compras.leer_adjudicaciones(ruta))}


def _de_elecciones(d: Path) -> dict:
    ruta = elecciones.descargar("nacionales-2024", "totales", d / "totales.csv")
    return {"ruta": ruta, **_forma(elecciones.leer_totales(ruta))}


def _de_ibge(d: Path) -> dict:
    ruta = ibge.descargar(d / "ipca.csv")
    return {"ruta": ruta, **_forma(ibge.leer(ruta))}


def _de_ina(d: Path) -> dict:
    """Los 30 días que terminan 3 días atrás, de la altura de Concordia (serie 79).

    El dato del día entra en la tarde (medido el 2026-10-27: 12:43 a 18:01 UY), así que una
    ventana que lo incluya dependería de la hora del runner y sería un rojo del calendario, no
    de la fuente. El caudal de Concordia (928) está atrasado 3,5 meses: no entra al adaptador.
    El archivo se guarda: el sello tiene que ser de lo que se bajó, no del directorio vacío."""
    hoy = date.today()
    desde, hasta = hoy - timedelta(days=33), hoy - timedelta(days=3)
    ruta = red.bajar(ina.url_observaciones(79, desde, hasta), d / "serie_79.csv")
    return {"ruta": ruta, **_forma(ina.observaciones(79, desde, hasta, crudo=ruta))}


def _de_indec(d: Path) -> dict:
    ruta = indec.descargar(d / "ipc.json")
    return {"ruta": ruta, **_forma(indec.leer(ruta))}


def _de_inia(d: Path) -> dict:
    """57 CSV, uno por año: el sello es del conjunto (ver `_sha`)."""
    inia.descargar(d)
    return {"ruta": d, **_forma(inia.leer_serie(d))}


def _de_inumet(d: Path) -> dict:
    ruta = inumet.descargar("temperatura", d / "inumet.csv")
    return {"ruta": ruta, **_forma(inumet.leer_archivo(ruta, inumet.DATASETS["temperatura"][1]))}


def _de_capas(d: Path) -> dict:
    """Una sola de las once, la más liviana: las demás las miden los tests `red` de `test_capas.py`."""
    ruta = capas.descargar("playas", d / "playas.json")
    return {"ruta": ruta, **_forma(capas.leer("playas", ruta))}


def _de_limites(d: Path) -> dict:
    ruta = limites.descargar("departamentos", d / "deptos.json")
    return {"ruta": ruta, **_forma(limites.leer("departamentos", ruta))}


def _de_parlamento(d: Path) -> dict:
    """`proyectos` va por legislatura, no en un solo archivo.

    Medido el 2026-10-19: `descargar("proyectos", ...)` sin legislatura da
    `ParlamentoInvalido: no hay legislatura None; hay [42, ..., 50]`. Se mide la última publicada.
    `asistencias` pide además una cámara y va en PENDIENTES.
    """
    urls = parlamento.recursos_por_legislatura("proyectos")
    if not urls:
        raise errores.DatosInvalidos(f"{parlamento.DATASETS['proyectos']}: no declara ninguna legislatura")
    ruta = parlamento.descargar("proyectos", d / "proyectos.csv", max(urls))
    return {"ruta": ruta, **_forma(parlamento.leer_proyectos(ruta))}


def _de_sanciones(d: Path) -> dict:
    ruta = sanciones.descargar(d / "sanciones.csv")
    return {"ruta": ruta, **_forma(sanciones.leer(ruta))}


def _de_arce_adjudicaciones(d: Path) -> dict:
    # Noventa días de un inciso chico (Maldonado): el RSS general corta en 1.000, que son cuatro días, y solo el
    # mes en curso puede venir vacío el día 1 sin que la fuente falle.
    hoy = date.today()
    ruta = arce_adjudicaciones.descargar(d / "adjudicaciones.xml", 88, hoy - timedelta(days=90), hoy)
    return {"ruta": ruta, **_forma(arce_adjudicaciones.leer(ruta))}


def _de_opp_fdi(d: Path) -> dict:
    # Maldonado, el año de hace dos meses: en enero, el año nuevo puede devolver la página vacía.
    ruta = opp_fdi.descargar(d / "fdi.html", 29, (date.today() - timedelta(days=60)).year)
    return {"ruta": ruta, **_forma(opp_fdi.leer(ruta)["proyectos"])}


def _de_ose_consumo(d: Path) -> dict:
    """Baja los tres CSV y sus tres metadatos, y valida las tres formas y los tres metadatos.

    La forma que se informa es la del consumo (9.044 filas el 17/12/2026); el sello es del conjunto de
    seis archivos, así que un cambio en conexiones o en un metadato también mueve el sha256.
    """
    rutas = ose_consumo.descargar(d)
    consumo = ose_consumo.leer_consumo(rutas["consumo"])
    ose_consumo.leer_conexiones(rutas["agua"])
    ose_consumo.leer_conexiones(rutas["saneamiento"])
    for area in ("consumo", "agua", "saneamiento"):
        ose_consumo.leer_metadatos(area, rutas[f"{area}_metadatos"])
    return {"ruta": d, **_forma(consumo)}


def _de_arce_llamados(d: Path) -> dict:
    ruta = arce_llamados.descargar(d / "llamados.xml")
    return {"ruta": ruta, **_forma(arce_llamados.leer(ruta))}


def _resumen_sin_personas(ruta: Path, forma: dict) -> dict:
    """Guarda solo filas y columnas: el sello no escribe datos de nadie en el disco."""
    if not forma["filas"]:
        raise errores.DatosInvalidos("leyó cero filas: una fuente vacía no es una fuente sana")
    ruta.write_text(json.dumps(forma), encoding="utf-8")
    return {"ruta": ruta, **forma}


def _de_rupe(d: Path) -> dict:
    return _resumen_sin_personas(d / "rupe.json", rupe.comprobar(rupe.recurso_vigente()["id"]))


def _de_senaclaft_pep(d: Path) -> dict:
    recurso = senaclaft_pep.recurso_vigente()["id"]
    return _resumen_sin_personas(d / "pep.json", senaclaft_pep.comprobar(recurso))


def _de_parlamento_comisiones(d: Path) -> dict:
    """El recorrido entero sobre una comisión permanente (Diputados, Ganadería): catálogo, ficha y actas."""
    codigo = 212
    nodo = parlamento_comisiones.nodo("diputados", codigo)
    ruta = d / "actuacion.html"
    ruta.write_bytes(red.pedir(parlamento_comisiones.url_actuaciones(nodo)))
    parlamento_comisiones.ficha(nodo)
    return {"ruta": ruta, **_forma(parlamento_comisiones.leer_actuaciones(ruta.read_bytes())["actuaciones"])}


def _de_ursea(d: Path) -> dict:
    """`leer_ppi` devuelve `{"filas", "descartadas"}`, no una lista: el adaptador indexa las filas.

    Medido el 2026-10-19: pasarlo a `_forma` tal cual da `KeyError: 0` (el dict pasa el control de
    vacío y `filas[0]` no existe), que `main` informa como si el lector no estuviera en el manifiesto.
    """
    rutas = ursea.descargar(d)
    return {"ruta": d, **_forma(ursea.leer_ppi(rutas["ppi"])["filas"])}


def _de_bps(d: Path) -> dict:
    """La historia del salario mínimo (59 vigencias desde 1992); una tabla sin filas no es una fuente sana."""
    ruta = bps_valores.descargar(21, d / "salario_minimo.html")
    return {"ruta": ruta, **_forma(bps_valores.leer(ruta, 21)["filas"])}


def _de_bps_observatorio(d: Path) -> dict:
    """Los nodos del menú del tablero: 91 el 13/12/2026; cero no es una fuente sana."""
    ruta = bps_observatorio.descargar(d / "menu.json", "menu")
    return {"ruta": ruta, **_forma(bps_observatorio.menu(bps_observatorio.leer(ruta)))}


def _de_diea(d: Path) -> dict:
    """Los arrendamientos por departamento y semestre: más de ochocientas filas; cero no es una fuente sana."""
    ruta = diea_tierra.descargar("arrendamientos", d / "arrendamientos.xlsx")
    return {"ruta": ruta, **_forma(diea_tierra.leer(ruta, "arrendamientos"))}


def _de_dgi(d: Path) -> dict:
    """Los ordinales del calendario: 28 en 2026; una página sin ninguno no es el calendario."""
    ruta = dgi_vencimientos.descargar(d / "vencimientos.html")
    datos = dgi_vencimientos.leer(ruta)
    return {"ruta": ruta, **_forma([{"ordinal": s["ordinal"], "titulo": s["titulo"]} for s in datos["secciones"]])}


def _de_dgi_tasas(d: Path) -> dict:
    """Los meses de la tasa de mora del año en curso: 12 el 13/12/2026; cero no es una fuente sana."""
    ruta = dgi_tasas.descargar(d / "mora.html", "mora")
    return {"ruta": ruta, **_forma(dgi_tasas.leer(ruta, "mora"))}


def _de_impo(d: Path) -> dict:
    """Los meses con valor de la UR, la URA y el CRA: 600 y pico filas desde 1974; cero no es una fuente sana."""
    ruta = impo_valores.descargar(d / "valores.html")
    datos = impo_valores.leer(ruta)
    return {"ruta": ruta, **_forma(datos["filas"])}


def _de_impo_normas(d: Path) -> dict:
    """La ley 19.850/2019 no cambia: la forma de su articulado sirve de referencia semana a semana."""
    ruta = impo_normas.descargar(d / "ley-19850.json", "leyes", 2019, "19850")
    return {"ruta": ruta, **_forma(impo_normas.leer(ruta)["articulos"])}


def _de_inac_hacienda(d: Path) -> dict:
    """Los meses de la serie de hacienda: 337 desde 1998; un mes que falta rechaza la lectura."""
    ruta = inac_hacienda.descargar(d / "hacienda.xlsx")
    return {"ruta": ruta, **_forma([{"mes": m["mes"]} for m in inac_hacienda.leer(ruta)])}


def _de_inale_leche(d: Path) -> dict:
    """Los meses de remisión de leche: casi trescientos desde 2002; la URL cambia y se resuelve en la página."""
    ruta = inale_leche.descargar(d / "remision.xls")
    return {"ruta": ruta, **_forma(inale_leche.leer(ruta))}


def _de_inia_grilla(d: Path) -> dict:
    """Las celdas del IBH del último año cerrado: la grilla entera (179), no un archivo vacío."""
    anio = 2025
    ruta = inia_grilla.descargar("ibh", anio, d / f"ibh_{anio}.csv")
    celdas = inia_grilla.leer(ruta, "ibh", anio)["celdas"]
    return {"ruta": ruta, **_forma([{"lon": c["lon"], "lat": c["lat"]} for c in celdas])}


def _de_ine_icc(d: Path) -> dict:
    """Los meses de la serie larga del ICCV: más de seiscientos desde 1976; un mes que falta rechaza la lectura."""
    ruta = ine_icc.descargar(d / "icc.xlsx")
    return {"ruta": ruta, **_serie(ine_icc.leer(ruta)["series"]["iccv_pu"])}


def _de_ine_ims(d: Path) -> dict:
    """Los meses del IMS: más de setecientos desde 1968. Un mes que falta rechaza la lectura entera."""
    ruta = ine_ims.descargar(d / "ims.xls")
    return {"ruta": ruta, **_serie(ine_ims.leer(ruta)["indice"])}


def _de_ine_ipc(d: Path) -> dict:
    """Los meses del IPC: más de mil desde 1937. Un mes que falta rechaza la lectura entera."""
    ruta = ine_ipc.descargar(d / "ipc.xlsx")
    datos = ine_ipc.leer(ruta)
    return {"ruta": ruta, **_serie(datos["indice"])}


def _de_ine_ech(d: Path) -> dict:
    """Las quince series de ECH0013 (cinco áreas por tres frecuencias); una serie vacía rechaza el archivo."""
    ruta = ine_ech.descargar(d / "ech0013.xlsx")
    datos = ine_ech.leer(ruta)
    return {"ruta": ruta, **_forma(datos["series"])}


def _de_dinagua(d: Path) -> dict:
    """Las estaciones de nivel: una respuesta sin ninguna no es una fuente sana, y se mide sobre lo fusionado.

    Cuenta estaciones y no series: 662 series de nivel son 106 estaciones, y si el lector dejara de fusionar el
    número se multiplicaría por seis sin que ningún campo cambiara de nombre."""
    ruta = dinagua.descargar_datos(d / "datos.json")
    datos = dinagua.leer_datos(ruta)
    return {"ruta": ruta, **_forma([{"nombre": e["nombre"], "proveedor": e["proveedor"]} for e in datos["nivel"]])}


VERIFICAR: dict[str, Callable[[Path], dict]] = {
    "ancap": _de_ancap,
    "ancap_ventas": _de_ancap_ventas,
    "bcu": _de_bcu,
    "bps_observatorio": _de_bps_observatorio,
    "bps_valores": _de_bps,
    "censo": _de_censo,
    "compras": _de_compras,
    "dgi_tasas": _de_dgi_tasas,
    "dgi_vencimientos": _de_dgi,
    "diea_tierra": _de_diea,
    "dinagua": _de_dinagua,
    "elecciones": _de_elecciones,
    "ibge": _de_ibge,
    "impo_normas": _de_impo_normas,
    "impo_valores": _de_impo,
    "ina": _de_ina,
    "indec": _de_indec,
    "inac_hacienda": _de_inac_hacienda,
    "inale_leche": _de_inale_leche,
    "inia_grilla": _de_inia_grilla,
    "ine_icc": _de_ine_icc,
    "ine_ims": _de_ine_ims,
    "ine_ipc": _de_ine_ipc,
    "ine_ech": _de_ine_ech,
    "inia": _de_inia,
    "inumet": _de_inumet,
    "capas": _de_capas,
    "limites": _de_limites,
    "parlamento": _de_parlamento,
    "sanciones": _de_sanciones,
    "arce_adjudicaciones": _de_arce_adjudicaciones,
    "arce_llamados": _de_arce_llamados,
    "opp_fdi": _de_opp_fdi,
    "ose_consumo": _de_ose_consumo,
    "parlamento_comisiones": _de_parlamento_comisiones,
    "rupe": _de_rupe,
    "senaclaft_pep": _de_senaclaft_pep,
    "ursea": _de_ursea,
}

PENDIENTES: dict[str, str] = {
    "catalogo": "no es una fuente: se mide con `python -m uydatos.catalogo --faltantes`",
    "feriados": "no lee una fuente: calcula los feriados desde las leyes",
    "hojas": "necesita un archivo de planilla",
    "ideuy": "necesita una dirección",
    "inumet_avisos": (
        "una lista vacía es legítima (sin avisos vigentes): `_forma` la rechazaría y el CI se pondría rojo por "
        "buen tiempo, un rojo del clima y no de la fuente. La forma la fija `tests/test_inumet_avisos.py`"
    ),
    "mides": "necesita un número de indicador",
    "observatorio": "necesita un slug de indicador",
    "ose": (
        "son 122 MB y el dataset se actualiza una vez al año: la señal de cambio sale gratis de "
        "`ose.recursos_vigentes()` (tamaño y last_modified que declara CKAN) y de "
        "`ose.hace_falta_bajar()`; la forma la fija el test `red` de `test_ose.py`"
    ),
    "rut": "no lee una fuente: calcula el dígito verificador",
    "salto_grande": "necesita una estación y una variable",
    "semanas": "no lee una fuente: cuenta semanas ISO",
}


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
        return {**base, "ok": False, "motivo": PENDIENTES[lector]}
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
        bytes_, sha = _sha(ruta)
    except (errores.DatosInvalidos, OSError) as e:
        return {**base, "ok": False, "motivo": f"{type(e).__name__}: {e}"}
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
    raise SystemExit(main())
