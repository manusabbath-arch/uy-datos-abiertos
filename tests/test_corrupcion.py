"""Ningún lector deja pasar un archivo corrupto como bueno ni falla con un error que no es del paquete.

Por cada lector se toma una muestra sana, se la rompe de a un lugar por vez y se la vuelve a leer. Hay dos finales
válidos: el lector la rechaza con un `DatosInvalidos`, o devuelve datos sin `NaN` ni infinitos. Medido el 2026-12-26,
esta prueba encontró cinco lectores que leían `NaN` o infinito como dato y 35 que fallaban con otro error.

**Un lector nuevo entra solo** si su muestra está en `tests/fixtures/<lector>_….<ext>` y una función pública la lee
sin más argumentos que la ruta. Si no, se declara en `DECLARADAS`. `SIN_MUESTRA` es la deuda: no se agranda.

No prueba que la cifra leída sea la correcta: un `12` cambiado por un `13` pasa. Eso lo cubren los tests del lector.

Las variantes son siempre las mismas (la semilla es el nombre de la muestra): si falla, falla en todas las corridas.
"""

from __future__ import annotations

import csv
import inspect
import io
import math
import random
import re
import zipfile
from decimal import Decimal
from pathlib import Path
from typing import Callable, Iterator, NamedTuple, Union

import pytest

from uydatos import (
    ancap,
    ancap_ventas,
    arce_adjudicaciones,
    arce_llamados,
    arroyos_montevideo,
    bcu,
    bps_valores,
    comap,
    compras,
    diea_anuario_existencias,
    diea_tierra,
    efluentes_im,
    elecciones,
    espacios_culturales,
    hojas,
    impo_normas,
    inac_dressing_semanal,
    inac_hacienda,
    inac_novillo_tipo,
    inale_leche,
    inia,
    inia_grilla,
    inumet,
    mides,
    opp_fdi,
    ose,
    ose_consumo,
    parlamento,
    playas_montevideo,
    presupuesto_montevideo,
    residuos_playas_im,
    sanciones,
    ursea,
)
from uydatos.__main__ import LECTORES
from uydatos.errores import DatosInvalidos

FIXTURES = Path(__file__).parent / "fixtures"
PLANILLAS = (".xlsx", ".xls")

# Lo que se pone en lugar de una celda o de un número. Cada uno hizo caer a algún lector, o es primo de uno que sí.
# Un entero de cientos de dígitos no está en `CELDAS` porque lo rechaza `hojas.exigir_enteros` (ver `test_hojas`).
TEXTOS = ("NaN", "inf", "1e400", "²", "-5", "", "x\x00", "9" * 5000)
CELDAS = (float("nan"), float("inf"), "NaN", "²", -5, None, True, "", "9" * 5000)
LUGARES = 12  # números cambiados por muestra, además de una fila entera si es un CSV


class Muestra(NamedTuple):
    leer: Callable[[Path], object]
    contenido: Union[str, bytes, dict]  # un nombre de `fixtures`, los bytes, o `{miembro: bytes}` de un ZIP
    nombre: str = "muestra.csv"
    cargador: tuple = (hojas, "leer")  # quién abre la planilla, si no es `hojas.leer`


def _csv(texto: str, codificacion: str = "utf-8") -> bytes:
    return texto.encode(codificacion)


_RSS = (
    '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Consulta</title><item>'
    "<title>Compra Directa 1/2026 - Intendencia de Ejemplo | Dirección de Pruebas</title><description>"
    "Compra de pruebas&lt;br/&gt; Recepción de ofertas hasta: 20/01/2027 10:00hs&lt;br/&gt;"
    "Publicado:&amp;nbsp;09/12/2026 10:00hs</description>"
    "<link>https://www.comprasestatales.gub.uy/consultas/detalle/id/1</link></item></channel></rss>"
).encode()
_INGRESOS = (
    "ejercicio,cuenta,descripcion_cuenta,balance,financiamiento,capitulo,descripcion_capitulo,monto_autorizado,"
    "monto_recaudado,capitulo_corr,desc_capitulo_corr,capitulo_agrup,desc_capitulo_agrup\r\n"
    "2025,11200008,,,Provenientes del Gobierno Nacional,,,100.50,20.25,,,ING_GOB,\r\n"
)
_EGRESOS = (
    "ejercicio,centro_gestor,descripcion_centro_gestor,area_funcional,descripcion_area_funcional,pos_presupuestaria,"
    "descripcion_pos_presupuestaria,fondos,descripcion_fondos,anio_incorporado,anio_presupuesto,codigo_departamento,"
    "descripcion_departamento,codigo_actividad,descripcion_actividad,codigo_derivado,descripcion_derivado,"
    "tipo_financiamiento,balance,clasificacion_egresos,monto_incorporado,monto_autorizado\r\n"
    "2025,,,,,,,,,,,,,,,,,,,,0,100.50\r\n"
)
_PPI = (
    "Inicio,Fin,Premium_ExP,Premium_ExP_AC,Premium_ExP_imp,Super_ExP,Super_ExP_AC,Super_ExP_imp,Gasoil50S_ExP,"
    "Gasoil50S_ExP_AC,F_Gasoil50S,Gasoil50S_ExP_imp,Gasoil10S_ExP,Gasoil10S_ExP_AC,F_Gasoil10S,Gasoil10S_ExP_imp,"
    "GLP_PD,GLP_PD_imp,Propano_PD,Propano_PD_imp,FuelM_PD,FuelM_ExP_imp,FuelP_PD,FuelP_ExP,Etanol,Biodiesel\n"
    "2026-06-26,2026-07-25,1,1,1,1,35.7,1,1,37.05,1,1,1,1,1,1,1,1,1,1,1,1,1,99,1,1\n"
    "2026-07-26,2026-08-25,1,1,1,1,37.04,1,1,39.85,1,1,1,1,1,1,1,1,1,1,1,1,1,99,1,1\n"
)
_ADJUDICACIONES = (
    b'{"version": "1.1", "releases": [{"tag": ["award"], "ocid": "ocds-yfs5dr-1", "id": "adjudicacion-1", '
    b'"date": "2025-03-05T10:00:00Z", "parties": [{"id": "53-1", "roles": ["buyer"], "name": "Banco"}], '
    b'"awards": [{"id": "R/210000000019", "status": "active", "items": [{"id": 1, "quantity": 1, "classification": '
    b'{"id": "10233", "description": "X", "scheme": "x_catalogo_arce"}, "unit": {"id": "22", "name": "UNIDAD", '
    b'"value": {"amount": 100, "currency": "UYU"}}}], "suppliers": [{"id": "R/210000000019", "name": "EMPRESA SA"}]}], '
    b'"buyer": {"id": "53-1", "name": "Banco"}}]}'
)

DECLARADAS: dict[str, list[Muestra]] = {
    "ancap": [
        Muestra(
            ancap.leer_publicaciones,
            _csv("Año;Mes;Producto;Unidad;Valor\n2026;7;GASOIL 50-S *;58,68;$/lt\n2026;6;GASOIL 50-S *;57,10;$/lt\n"),
        )
    ],
    "ancap_ventas": [
        Muestra(
            ancap_ventas.leer,
            _csv(
                "Mercado;Mes;Anio;FamiliaDeProducto;LineaDeProducto;Bandera;CantidadCorregida;Unidad\n"
                "INTERNO;01;2026;BLANCOS;GAS OIL;B/N;10;Miles de m3\n"
            ),
        )
    ],
    "arce_adjudicaciones": [
        Muestra(arce_adjudicaciones.leer, _RSS, "a.xml"),
        Muestra(
            arce_adjudicaciones.leer_incisos,
            b'<select name="inciso"><option value="">Todos los Incisos</option>'
            b'<option value="88">88 - Intendencia de Maldonado</option></select>',
            "i.html",
        ),
    ],
    "arce_llamados": [Muestra(arce_llamados.leer, _RSS, "v.xml")],
    "arroyos_montevideo": [Muestra(arroyos_montevideo.leer, "arroyos_recorte.csv")],
    "bcu": [Muestra(lambda p: bcu.leer_crudo(p, 9900), "bcu_9900_2026-11.xml")],
    "bps_valores": [Muestra(lambda p: bps_valores.leer(p, 21), "bps_21_todos.html")],
    "compras": [
        Muestra(
            compras.leer_adjudicaciones,
            {"2025/a-03-2025.json": _ADJUDICACIONES, "2025/l-03-2025.json": b'{"version": "1.1", "releases": []}'},
            "compras2025.zip",
        )
    ],
    "diea_anuario_existencias": [
        Muestra(diea_anuario_existencias.leer, "diea_anuario_2026_existencias_por_departamento.xlsx")
    ],
    "diea_tierra": [
        Muestra(lambda p: diea_tierra.leer(p, "arrendamientos"), "diea_arrendamientos_por_departamento.xlsx"),
        Muestra(
            lambda p: diea_tierra.leer(p, "compraventas"), "diea_compraventas_por_semestre_anio_y_departamento.xlsx"
        ),
    ],
    "efluentes_im": [Muestra(efluentes_im.leer, "efluentes_2026_11.csv", "efluentes_2026_11.csv")],
    "elecciones": [
        Muestra(
            elecciones.leer_totales,
            _csv(
                "Departamento,CRV,Serie,TotalHabilitados,TotalVotosEmitidos,TotalVotosNoObservados,"
                "TotalVotosObservados,TotalAnulados,TotalEnBlanco,TotalSoloSi,SiArt11,SiArt67\n"
                "SA,12,BAA,397,311,307,4,2,0,7,149,106\n"
            ),
        ),
        Muestra(
            elecciones.leer_desglose,
            _csv(
                "TipoRegistro,Departamento,CRV,Series,Lema,Descripcion1,CantidadVotos\n"
                "HOJA_EN,MO,1,AAA,Partido A,609,100\nVOTO_LEMA,MO,1,AAA,Partido A,609;90,3\n"
            ),
        ),
        Muestra(
            elecciones.leer_plan,
            _csv(
                "Departamento,NroCircuito,Serie,Desde,Hasta,Localidad,Local ,Accesibilidad,TipoCircuito\n"
                'SA,12,BAA,1,300,SALTO,"ESCUELA 1 - URUGUAY 100",S,U\n'
            ),
        ),
        Muestra(lambda p: elecciones.leer_mesas_bps(p, "pasivos"), "elecciones_bps_pasivos_recorte.csv"),
    ],
    "espacios_culturales": [
        Muestra(
            espacios_culturales.leer,
            _csv(
                "Tipo de espacio,Gestión,Nombre,Dirección,Teléfono,Web,Correo,Información,Municipio,"
                "Latitud,Longitud\r\n"
                "Museo,IM,Museo del Cerro,Cerro 1,,,,,A,-34.8800000,-56.2600000\r\n"
            ),
        )
    ],
    "impo_normas": [Muestra(impo_normas.leer, "impo_ley_19850_2019.json")],
    "inac_dressing_semanal": [
        Muestra(
            inac_dressing_semanal.leer,
            "inac_dressing_semanal_recorte.xlsx",
            cargador=(inac_dressing_semanal, "_filas"),
        )
    ],
    "comap": [Muestra(comap.leer, "comap_inventado.xlsx", cargador=(hojas, "iterar"))],
    "inac_hacienda": [Muestra(inac_hacienda.leer, "inac_serie_mensual_hacienda.xlsx")],
    "inac_novillo_tipo": [Muestra(inac_novillo_tipo.leer, "inac_novillo_tipo_2007_2021.xls")],
    "inale_leche": [Muestra(inale_leche.leer, "inale_remision_a_planta.xls")],
    "inia": [
        Muestra(
            lambda p: inia.leer_archivo(p, 2020),
            _csv(
                "fecha,temperaturaMaxima,temperaturaMinima,pluviometro\n"
                "2020-01-01,30.0,15.0,0.0\n2020-01-03,30.0,15.0,0.0\n"
            ),
        )
    ],
    "inia_grilla": [
        Muestra(lambda p: inia_grilla.leer(p, "ibh", 2025, celdas_esperadas=12), "inia_gras_ibh2025_recorte.csv")
    ],
    "inumet": [
        Muestra(
            lambda p: inumet.leer_archivo(p, ("temp_aire",)),
            _csv("fecha;estacion_id;temp_aire\n2026-10-01 00:00;Salto G3;20.0\n2026-10-01 01:00;Salto G3;19.5\n"),
        )
    ],
    "mides": [
        Muestra(
            mides.leer_archivo,
            _csv("departamento,año,valor\nSalto,2000,1048612\nSalto,2001,999.5\nArtigas,2000,10\n", "latin-1"),
        )
    ],
    "opp_fdi": [
        Muestra(
            opp_fdi.leer_departamentos,
            (
                '<select id="organismo">'
                + "".join(f'<option value="{n + 20}">Depto {n}</option>' for n in range(1, 20))
                + "</select>"
            ).encode(),
            "t.html",
        )
    ],
    "ose": [
        Muestra(
            ose.leer,
            _csv(
                "ANIO;TRIMESTRE;DEPARTAMENTO;LOCALIDAD;LABORATORIO;AREA_ANALISIS;PARAMETRO;METODO;ID_MUESTRA_M;VALOR\n"
                "2017;trimestre 1;Montevideo;Montevideo;Lab. Central;Red;PH;SM;m1;7.2\n"
                "2017;trimestre 2;Rivera;Rivera;Lab. Central;Red;TURBIDEZ;SM;m3;>0,2\n"
            ),
        )
    ],
    "ose_consumo": [
        Muestra(ose_consumo.leer_consumo, "ose_consumos_m3_departamento.csv"),
        Muestra(ose_consumo.leer_conexiones, "ose_conexiones_uh_agua.csv"),
    ],
    "parlamento": [
        Muestra(
            parlamento.leer_asistencias,
            _csv(
                "Nombre,Citaciones,Asistencias,Porcentaje de asistencias,Faltas c/Aviso\t,Porcentaje de faltas,"
                "Cantidad de faltas sin aviso,Porcentaje de faltas s/ aviso,No citado por Licencia,"
                'Pasajes a Presidente de la República\n"X, Y",10,9,90,1,10,0,0,0,0\n'
            ),
        ),
        Muestra(
            parlamento.leer_leyes,
            _csv(
                "Fecha,Numero_de_Ley,Texto_Original,Texto_Actualizado,Titulo,Asunto,Leyes_Referenciadas,"
                "Leyes_que_referencia\n2026-10-01,20531,https://p/20531,https://impo/20531,RENDICIÓN.,173797,2,0\n"
            ),
        ),
        Muestra(
            parlamento.leer_proyectos,
            _csv('Fecha,Asunto,Carpetas,Titulo\n2026-10-07,175435,"CSS   : 696 / 2026","X (PROYECTO DE LEY)"\n'),
        ),
        Muestra(
            parlamento.leer_nomina,
            _csv(
                "Nombre,Genero,Edad,PartidoPolitico,Departamento,HojaVotacion\n"
                '"EJEMPLO PRUEBA, ANA ",Mujer,50,Partido A,Montevideo,71.0\n'
            ),
        ),
        Muestra(
            parlamento.leer_pedidos,
            _csv(
                "Organismo,Fecha,Autores,Tema,Estado,URLoficio,URLcontestacion\n"
                "MINISTERIO DE EJEMPLO,2025/03/01,Ana Ejemplo,TEMA A,CONTESTADO,https://x/o1.pdf,https://x/c1.pdf\n"
            ),
        ),
    ],
    "playas_montevideo": [
        Muestra(playas_montevideo.leer, "playas_recorte.csv"),
        Muestra(lambda p: playas_montevideo.leer_media(p, "coliformes"), "playas_media_coliformes_recorte.csv"),
    ],
    "presupuesto_montevideo": [
        Muestra(
            presupuesto_montevideo.leer,
            {"ingresos_2025.csv": _INGRESOS.encode(), "egresos_2025v2.csv": _EGRESOS.encode()},
            "balancepresupuesto2025.zip",
        )
    ],
    "residuos_playas_im": [Muestra(residuos_playas_im.leer, "residuos_playas_recorte.csv")],
    "sanciones": [
        Muestra(
            sanciones.leer,
            _csv(
                "razon_social;nombre_comercial;rut;departamento;fecha_resolucion;motivo_sancion;tipo_sancion;monto_ur\n"
                "EMPRESA DE PRUEBA LTDA;MARCA;219000000004    ;MONTEVIDEO;31/5/2018;Precio no informado;Multa;120\n",
                "cp1252",
            ),
        )
    ],
    "ursea": [
        Muestra(ursea.leer_ppi, _csv(_PPI)),
        Muestra(
            ursea.leer_componentes,
            _csv(
                "producto,fecha_cierre,fecha_vigencia,subtotal_3_precio_ex_planta_con_biocombustible,"
                "total_precio_ex_planta_1,tipo_cambio_promedio,total_precio_ex_planta_2\n"
                "Gas Oil 50S,2026-08-25,2026-09-01,1131.35,1475.74,40.25,59.39\n"
            ),
        ),
        Muestra(
            ursea.leer_ex_planta,
            _csv("Año-Mes;Producto;Unidad;PrecioExPlantaUYU\r\n2026-08;Gasolina Super 95;$/lt;37,98\r\n"),
        ),
    ],
}

# La deuda, con su motivo. Un lector nuevo no se suma acá: trae su muestra.
SIN_MUESTRA = {
    "capas": "lee una capa geográfica; sin muestra en el repo",
    "catalogo": "no lee un archivo: interpreta la respuesta de CKAN",
    "censo": "su planilla la arma su propio test",
    "feriados": "no lee un archivo: calcula los feriados desde las leyes",
    "hojas": "no es una fuente: los XLSX y XLS dañados los prueba test_hojas.py",
    "ideuy": "no lee un archivo: interpreta la respuesta del geocodificador",
    "ina": "lee series de la API; sin muestra en el repo",
    "inac_hacienda_semanal": "su planilla pesa 1,1 MB y cada lectura tarda demasiado para repetirla",
    "ine_ech": "su planilla pesa 3,5 MB y cada lectura tarda demasiado para repetirla",
    "limites": "lee una capa geográfica; sin muestra en el repo",
    "observatorio": "lee el texto de una página, no un archivo",
    "parlamento_comisiones": "lee los bytes de una respuesta, no un archivo",
    "red": "no es una fuente",
    "rupe": "sin muestra en el repo",
    "senaclaft_pep": "sin muestra en el repo",
}


def _muestras(lector: str) -> list[Muestra]:
    """Las declaradas o, si no hay, cada archivo de `fixtures` con cada función pública que lo lea."""
    if lector in DECLARADAS:
        return DECLARADAS[lector]
    modulo = LECTORES[lector]
    otros = [
        n for n in LECTORES if n.startswith(f"{lector}_")
    ]  # `inac_novillo_tipo_2_….xls` no es de `inac_novillo_tipo`
    salida = []
    for ruta in sorted(FIXTURES.iterdir()):
        if not re.match(rf"{lector}[_.]", ruta.name) or any(re.match(rf"{o}[_.]", ruta.name) for o in otros):
            continue
        for nombre, funcion in vars(modulo).items():
            if not (inspect.isfunction(funcion) and funcion.__module__ == modulo.__name__):
                continue
            if not nombre.startswith(("leer", "iterar")):
                continue
            primero, *resto = inspect.signature(funcion).parameters.values()
            if "Path" not in str(primero.annotation) or any(p.default is p.empty for p in resto):
                continue
            muestra = Muestra(funcion, ruta.name, ruta.name)
            try:
                _leer(muestra, ruta)
            except DatosInvalidos:  # un archivo de otra función del mismo lector, o de un rechazo a propósito
                continue
            salida.append(muestra)
    return salida


def _leer(muestra: Muestra, ruta: Path) -> object:
    leido = muestra.leer(ruta)
    return list(leido) if inspect.isgenerator(leido) else leido


def _no_finito(valor: object, donde: str = "") -> str:
    """Dónde hay un `NaN` o un infinito, o `""`."""
    if isinstance(valor, float) and not math.isfinite(valor):
        return donde or "."
    if isinstance(valor, Decimal) and not valor.is_finite():
        return donde or "."
    if isinstance(valor, dict):
        pares: Iterator = iter(valor.items())
    elif isinstance(valor, (list, tuple)):
        pares = enumerate(valor)
    else:
        return ""
    return next((d for k, v in pares if (d := _no_finito(v, f"{donde}[{k!r}]"))), "")


def _romper_texto(crudo: bytes, rnd: random.Random) -> Iterator[tuple[str, bytes]]:
    medio = len(crudo) // 2
    yield "vacío", b""
    yield "cortado", crudo[: len(crudo) * 2 // 3]
    yield "bytes ilegibles", crudo[:medio] + b"\xff\x81\x8d\xfe" + crudo[medio:]
    yield "un NUL", crudo[:medio] + b"\x00" + crudo[medio:]
    yield "un campo enorme", crudo[:medio] + b"a" * 200_000 + crudo[medio:]
    try:
        texto, codificacion = crudo.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        texto, codificacion = crudo.decode("cp1252"), "cp1252"
    es_json = texto.lstrip()[:1] in "{["
    if es_json:
        for otro in ("null", "[]", "{}", "3", "[1]"):
            yield f"JSON {otro}", otro.encode()
    elif texto.lstrip("\ufeff \r\n")[:1] != "<":
        yield from _romper_fila(texto, codificacion)
    numeros = list(re.finditer(r"(?<![\w.,-])-?\d+(?:[.,]\d+)*(?![\w])", texto))
    valores = ("NaN", "Infinity", "1e400", "null", '"NaN"', "{}", "9" * 5000) if es_json else TEXTOS
    for m in rnd.sample(numeros, min(LUGARES, len(numeros))):
        for v in valores:
            nuevo = texto[: m.start()] + v + texto[m.end() :]
            yield f"{texto[max(0, m.start() - 30) : m.end()]!r} → {v[:12]!r}", nuevo.encode(codificacion, "replace")


def _romper_fila(texto: str, codificacion: str) -> Iterator[tuple[str, bytes]]:
    """La última fila de un CSV, columna por columna: así no queda ninguna sin probar."""
    lineas = texto.splitlines()
    separador = max(";,\t", key=lineas[0].count)
    columnas = next(csv.reader([lineas[0]], delimiter=separador))
    ultima = max(i for i, linea in enumerate(lineas) if linea.count(separador) >= len(columnas) - 1)
    celdas = next(csv.reader([lineas[ultima]], delimiter=separador))

    def con(fila: list[str]) -> bytes:
        # A mano: en Python 3.10 `csv.writer` no sabe escribir un NUL.
        nueva = separador.join('"' + c.replace('"', '""') + '"' if separador in c or '"' in c else c for c in fila)
        return "\n".join([*lineas[:ultima], nueva, *lineas[ultima + 1 :], ""]).encode(codificacion, "replace")

    yield "una columna de menos", con(celdas[:-1])
    yield "una columna de más", con([*celdas, "z"])
    for j in range(len(celdas)):
        for v in TEXTOS:
            yield (
                f"columna {columnas[j] if j < len(columnas) else j!r} → {v[:12]!r}",
                con([*celdas[:j], v, *celdas[j + 1 :]]),
            )


def _probar(muestra: Muestra, ruta: Path, que: str) -> str:
    """El defecto que muestra esta variante, o `""`."""
    try:
        donde = _no_finito(_leer(muestra, ruta))
    except DatosInvalidos:
        return ""
    except Exception as e:
        return f"{que}: {type(e).__name__} en vez de DatosInvalidos ({str(e)[:80]})"
    return f"{que}: devolvió un número no finito en {donde}" if donde else ""


def _defectos_planilla(muestra: Muestra, ruta: Path, rnd: random.Random, monkeypatch) -> tuple[int, list[str]]:
    """Cambia celdas ya leídas en vez de regrabar la planilla: abrir un XLSX por variante llevaría minutos."""
    nombres, abiertas = hojas.nombres(ruta), {}
    modulo, funcion = muestra.cargador
    leer_de_verdad = getattr(modulo, funcion)

    def leer(r, hoja=None):
        clave = nombres[0] if hoja is None else hoja
        if clave not in abiertas:
            abiertas[clave] = list(leer_de_verdad(r, *([hoja] if hoja else [])))
        return [list(fila) for fila in abiertas[clave]]

    with monkeypatch.context() as m:
        m.setattr(hojas, "nombres", lambda r: list(nombres))
        m.setattr(modulo, funcion, leer)
        _leer(muestra, ruta)
        assert abiertas, f"no pasa por {modulo.__name__}.{funcion}: declaralo con su `cargador`"
        lugares = [
            (hoja, i, j)
            for hoja, filas in abiertas.items()
            for i, fila in enumerate(filas)
            for j, celda in enumerate(fila)
            if celda not in (None, "")
        ]
        defectos, probadas = [], 0
        for hoja, i, j in rnd.sample(lugares, min(LUGARES, len(lugares))):
            sana = abiertas[hoja][i][j]
            for v in CELDAS:
                abiertas[hoja][i][j] = v
                probadas += 1
                defectos.append(_probar(muestra, ruta, f"{hoja} fila {i + 1} columna {j + 1} → {str(v)[:12]!r}"))
            abiertas[hoja][i][j] = sana
    return probadas, [d for d in defectos if d]


def _defectos(muestra: Muestra, carpeta: Path, monkeypatch) -> tuple[int, list[str]]:
    contenido = muestra.contenido
    nombre = contenido if isinstance(contenido, str) else muestra.nombre
    rnd = random.Random(nombre)
    ruta = carpeta / nombre
    if isinstance(contenido, dict):
        partes = contenido
    else:
        partes = {"": (FIXTURES / contenido).read_bytes() if isinstance(contenido, str) else contenido}

    def grabar(cambiadas: dict[str, bytes]) -> None:
        if isinstance(contenido, dict):
            with zipfile.ZipFile(ruta, "w") as z:
                for miembro, datos in cambiadas.items():
                    z.writestr(miembro, datos)
        else:
            ruta.write_bytes(cambiadas[""])

    grabar(partes)
    if ruta.suffix in PLANILLAS:
        return _defectos_planilla(muestra, ruta, rnd, monkeypatch)
    _leer(muestra, ruta)  # la muestra sana se tiene que leer: si no, todo rechazo sería un falso bien
    probadas, defectos = 0, []
    for miembro, crudo in partes.items():
        for que, roto in _romper_texto(crudo, rnd):
            grabar({**partes, miembro: roto})
            probadas += 1
            defectos.append(_probar(muestra, ruta, f"{miembro} {que}".strip()))
    return probadas, [d for d in defectos if d]


@pytest.mark.parametrize("lector", sorted(set(LECTORES) - set(SIN_MUESTRA)))
def test_un_archivo_corrupto_se_rechaza_o_se_lee_sin_inventar(lector, tmp_path, monkeypatch):
    muestras = _muestras(lector)
    assert muestras, (
        f"{lector} no tiene una muestra para corromper: dejá un recorte de la fuente en "
        f"tests/fixtures/{lector}_….<ext> o declaralo en DECLARADAS, en este archivo"
    )
    for muestra in muestras:
        probadas, defectos = _defectos(muestra, tmp_path, monkeypatch)
        assert probadas >= 10
        assert not defectos, f"{len(defectos)} de {probadas} variantes:\n" + "\n".join(defectos[:12])


def test_la_deuda_no_nombra_lectores_que_ya_no_estan_ni_que_ya_tienen_muestra():
    assert set(SIN_MUESTRA) <= set(LECTORES)
    assert not set(SIN_MUESTRA) & set(DECLARADAS)
    assert set(DECLARADAS) <= set(LECTORES)


@pytest.mark.parametrize(
    "leer",
    [
        lambda ruta: [float(fila[1]) for fila in csv.reader(io.StringIO(ruta.read_text(encoding="utf-8")))],
        lambda ruta: [_o_rechazo(fila[1]) for fila in csv.reader(io.StringIO(ruta.read_bytes().decode("latin-1")))],
    ],
    ids=["deja escapar un ValueError", "deja pasar un NaN"],
)
def test_la_prueba_encuentra_a_un_lector_que_no_cumple(leer, tmp_path, monkeypatch):
    """Sin esto, una prueba que dejara de romper archivos seguiría en verde."""
    muestra = Muestra(leer, b"1,2.5\n2,3.5\n3,4.5\n")
    _, defectos = _defectos(muestra, tmp_path, monkeypatch)
    assert defectos


def _o_rechazo(texto: str) -> float:
    try:
        return float(texto)
    except ValueError as e:
        raise DatosInvalidos(str(e)) from None
