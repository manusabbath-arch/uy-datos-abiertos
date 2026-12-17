"""El manifiesto de las fuentes: una fila por lector, y si la fuente se movió desde la medición.

Los ids de dataset no se escriben dos veces: se importan de la constante del módulo que ya los
declara (`ancap.DATASET`, `inumet.DATASETS`, `elecciones.ELECCIONES`, ...). Los lectores que no
pasan por el catálogo declaran `datasets=()` y su `deriva()` dice «se mide a mano»; `mides` también,
porque el dataset lo elige quien llama (`mides-indicador-NNNNN`) y no hay uno fijo que vigilar.

Medido el 2026-10-17 con `package_show`: de los ocho lectores con datasets fijos, cinco declaran
varios recursos por dataset — INIA 57 CSV (uno por año), Compras 24 ZIP que el catálogo declara
JSON, Parlamento hasta 10 CSV (uno por legislatura), Elecciones 4, URSEA 3. Por eso, cuando la fila
no nombra un archivo, la fecha que se mira es la del recurso más nuevo del dataset. La deriva avisa
que hay que mirar, no que el dato cambió.

Uso:
    python -m uydatos.fuentes            # el manifiesto, sin red
    python -m uydatos.fuentes estado     # el catálogo, lector por lector
"""

from __future__ import annotations

import argparse
import sys
from typing import Optional, Sequence, TypedDict, Union

from uydatos import (
    ancap,
    ancap_ventas,
    catalogo,
    compras,
    diea_tierra,
    elecciones,
    inia,
    inia_grilla,
    inumet,
    parlamento,
    sanciones,
    senaclaft_pep,
    ursea,
)


class Fuente(TypedDict):
    """Lo que hay que saber para preguntar «¿se movió?», sin recordar una URL."""

    lector: str
    tipo: str  # "catalogo" | "url" | "offline" | "archivo"
    datasets: tuple[str, ...]
    # el nombre del ARCHIVO a buscar entre los recursos, si el lector lo usa: uno solo o uno por dataset
    recurso: Optional[Union[str, dict[str, str]]]
    medido: str  # AAAA-MM-DD, hora de Montevideo
    trampa: str  # una línea, la de la tabla del README


FUENTES: dict[str, Fuente] = {
    "ancap": {
        "lector": "ancap",
        "tipo": "catalogo",
        "datasets": (ancap.DATASET,),
        "recurso": ancap.NOMBRE_CSV,
        "medido": "2026-10-17",
        "trampa": "Las columnas Unidad y Valor vienen invertidas, y el archivo apila publicaciones.",
    },
    "ancap_ventas": {
        "lector": "ancap_ventas",
        "tipo": "catalogo",
        "datasets": (ancap_ventas.DATASET,),
        "recurso": ancap_ventas.NOMBRE_CSV,
        "medido": "2026-10-17",
        "trampa": (
            "La columna Unidad mezcla miles de m³ con toneladas, y el archivo es una ventana móvil "
            "de cinco años con huecos en el medio, no sólo al final."
        ),
    },
    "bcu": {
        "lector": "bcu",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": "Una respuesta de error se guarda igual y parece un mes sin cotización.",
    },
    "catalogo": {
        "lector": "catalogo",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": "Las URLs de descarga cambian cuando el organismo resube un archivo.",
    },
    "compras": {
        "lector": "compras",
        "tipo": "catalogo",
        "datasets": (compras.DATASET,),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": (
            "Un solo ítem es el 77% de lo adjudicado en pesos en 2024 (y otro el 53% en 2025), con "
            "cantidad × precio imposible. El total es cantidad × precio; hay llamados y anulaciones "
            "mezclados; el ZIP cambia de estructura entre años."
        ),
    },
    "dinagua": {
        "lector": "dinagua",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-09",
        "trampa": (
            "Cada estación llega partida en trozos de un día que se repiten (3 de 803 lecturas con valor "
            "distinto), el -999.0 es sin dato, y la altura no es comparable entre estaciones: el cero cambia."
        ),
    },
    "inumet_avisos": {
        "lector": "inumet_avisos",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-09",
        "trampa": (
            "El texto viene escapado dos veces (`&nbsp;` hace de separador de párrafos), `active` es texto y "
            "`due_date` no trae hora. Una lista vacía no prueba calma: es lo que el sitio publica."
        ),
    },
    "elecciones": {
        "lector": "elecciones",
        "tipo": "catalogo",
        "datasets": tuple(e["dataset"] for e in elecciones.ELECCIONES.values()),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": (
            "Los observados no están en cada mesa: se escrutan en mesas especiales sin habilitados "
            "ni localidad. Sumar todo da el definitivo; un mapa por localidad nunca cierra con el total."
        ),
    },
    "hojas": {
        "lector": "hojas",
        "tipo": "archivo",
        "datasets": (),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": (
            "El formato que declara el catálogo miente: 23 de 24 recursos «XLS» son XLSX. El motor "
            "sale de la firma del archivo, no del metadato."
        ),
    },
    "feriados": {
        "lector": "feriados",
        "tipo": "offline",
        "datasets": (),
        "recurso": None,
        "medido": "2026-11-27",
        "trampa": (
            "El 19/4, el 18/5 y el 12/10 se observan el lunes más cercano (Ley 16.805): el 18/05/2027 "
            "es martes y el feriado es el lunes 17. Dos feriados pueden caer el mismo día."
        ),
    },
    "ibge": {
        "lector": "ibge",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": "La tabla trae varias variables; una variación leída como índice no da error.",
    },
    "ideuy": {
        "lector": "ideuy",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": (
            "Ante lo que no encuentra devuelve el centro de la localidad, una puerta vecina u otra calle, sin error."
        ),
    },
    "indec": {
        "lector": "indec",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": "La API sigue sirviendo las bases 2003 y 2008, discontinuadas.",
    },
    "inia": {
        "lector": "inia",
        "tipo": "catalogo",
        "datasets": (inia.DATASET,),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": "El día va de 9:00 a 9:00; un vacío es nulo, no cero.",
    },
    "inumet": {
        "lector": "inumet",
        "tipo": "catalogo",
        "datasets": tuple(v[0] for v in inumet.DATASETS.values()),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": (
            "La columna estacion_id trae el nombre y puede traer el texto de un error del servidor; "
            "la hora es UTC, no local."
        ),
    },
    "ina": {
        "lector": "ina",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-10-27",
        "trampa": (
            "El id es de serie, no de estación: la estación 283 «CONCORDIA (DNCPVN-61…)» es de Brasil, "
            "el API responde 200 con cuerpo vacío a series y rangos sin datos, no declara la unidad, "
            "el caudal de Concordia (928) trae 3,5 meses de atraso y la cadena de cache sirve "
            "versiones viejas a la primera consulta del día."
        ),
    },
    "censo": {
        "lector": "censo",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-11-21",
        "trampa": (
            "Datos ponderados: la capa de localidades trae otra cifra para la misma localidad (Salto "
            "112.527 acá, 114.043 en la capa), y las localidades de un departamento no suman su fila "
            "del cuadro 12 por una o dos personas. El INE corrigió las cifras en mayo de 2026."
        ),
    },
    "diea_tierra": {
        "lector": "diea_tierra",
        "tipo": "catalogo",
        "datasets": (diea_tierra.DATASET_COMPRAVENTAS, diea_tierra.DATASET_ARRENDAMIENTOS),
        "recurso": {
            diea_tierra.DATASET_COMPRAVENTAS: diea_tierra.NOMBRE_COMPRAVENTAS,
            diea_tierra.DATASET_ARRENDAMIENTOS: diea_tierra.NOMBRE_ARRENDAMIENTOS,
        },
        "medido": "2026-12-09",
        "trampa": (
            "El CSV de compraventas no trae el departamento y parte los decimales (coma); el semestre 999 es sin "
            "dato y se suma al año; una fila que falta no es un cero; solo operaciones de 10 o más hectáreas."
        ),
    },
    "bps_observatorio": {
        "lector": "bps_observatorio",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-13",
        "trampa": (
            "El menú trae días conmemorativos y nodos de prueba; de los 118 bloques de los paneles solo 16 "
            "devuelven datos (el resto, lista vacía) y la página 2 del bloque 2 también viene vacía; las "
            "respuestas son de Elasticsearch y el payload está en `_source`."
        ),
    },
    "bps_valores": {
        "lector": "bps_valores",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-09",
        "trampa": (
            "Un año sin datos devuelve la tabla actual sin error (el salario mínimo de 1991 sería el de 2026), el "
            "servidor responde gzip sin que se lo pidan, antes de 1993 los valores están en N$ y la UR del BPS "
            "difiere de la de IMPO en 8 meses."
        ),
    },
    "dgi_tasas": {
        "lector": "dgi_tasas",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-13",
        "trampa": (
            "La tabla HTML trae el año en curso completo (diciembre incluido por adelantado), el período sale "
            "de la vigencia «01 al 31.01.2026» y el valor es un porcentaje mensual con coma; la historia solo "
            "está en los .ods y no se lee."
        ),
    },
    "dgi_vencimientos": {
        "lector": "dgi_vencimientos",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-09",
        "trampa": (
            "Las celdas dicen «22» y el mes está en la columna; el `data-title` de CEDE y NO CEDE está corrido una "
            "columna; el asterisco es una prórroga con su resolución y se reinicia en cada ordinal; la página no "
            "trae fecha de actualización."
        ),
    },
    "impo_normas": {
        "lector": "impo_normas",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-13",
        "trampa": (
            "Un número inexistente contesta 200 con HTML (no 404), el JSON no es UTF-8 sino ISO-8859-1, y la "
            "búsqueda por texto ya no existe como JSON: /bases/search redirige a Google CSE y /bases es HTML."
        ),
    },
    "impo_valores": {
        "lector": "impo_valores",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-09",
        "trampa": (
            "El HTML deja celdas sin cerrar (correrían las columnas), la página es iso-8859-1, hay 9 celdas con "
            "typos, los valores anteriores a 1993 están en N$ y el CRA no siempre es el cociente del IPC "
            "(sí desde 2023-02)."
        ),
    },
    "inac_hacienda": {
        "lector": "inac_hacienda",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-09",
        "trampa": (
            "La columna Fecha no coincide con Año y Mes en 37 de 88 filas, el mes viene como «Set» y «set», la "
            "cabecera es de dos filas, y «en pie» y «en 4ta balanza» no son comparables."
        ),
    },
    "inale_leche": {
        "lector": "inale_leche",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-09",
        "trampa": (
            "La URL del .xls lleva el año y mes de subida y cambia cada mes; los sólidos son una cuenta (litros x "
            "1,03 x (grasa + proteína)); una parte de la serie es estimada y no dice qué meses."
        ),
    },
    "inia_grilla": {
        "lector": "inia_grilla",
        "tipo": "catalogo",
        "datasets": tuple(inia_grilla.DATASETS.values()),
        "recurso": {d: inia_grilla.nombre_de_archivo(v, 2025) for v, d in inia_grilla.DATASETS.items()},
        "medido": "2026-12-09",
        "trampa": (
            "El recurso «ANR 2022» baja el archivo de PAD, el IBH de 2003 viene vacío, el formato (id, coordenadas) "
            "cambia entre años y las columnas no están en orden; son salidas de un modelo para una pastura, no "
            "mediciones, y la fuente no declara umbrales de sequía."
        ),
    },
    "ine_icc": {
        "lector": "ine_icc",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-09",
        "trampa": (
            "La serie desde 1976 es la de participación pública, no el índice general (nace en 2023); hay una "
            "serie oficial y otra recalculada por el laudo; meses de 2017 corregidos; base junio 2023 = 100."
        ),
    },
    "ine_ims": {
        "lector": "ine_ims",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-09",
        "trampa": (
            "Es un .xls con fechas como seriales de Excel, base julio 2008 = 100 para toda la serie, los últimos "
            "meses redondeados, y es nominal: no descuenta la inflación."
        ),
    },
    "ine_ipc": {
        "lector": "ine_ipc",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-09",
        "trampa": (
            "Base octubre 2022 = 100 para toda la serie (1937 vale 1,6e-7); la hoja no es una tabla limpia y un "
            "mes que falta rompe los cocientes. Los espejos del catálogo llevan años congelados."
        ),
    },
    "capas": {
        "lector": "capas",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-13",
        "trampa": (
            "La capa «balnearios» son 1.110 planos de fraccionamiento de 206 balnearios, con nombres de propietarios "
            "que no se piden. Los asentamientos son de 2014 y traen los departamentos mal codificados."
        ),
    },
    "ine_ech": {
        "lector": "ine_ech",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-13",
        "trampa": (
            "La hoja declara 16.384 columnas y leerla sin tope pide 1,8 GB; las tres frecuencias están apiladas "
            "y el trimestre no se recalcula con los meses redondeados; las notas numeran 22 revisiones."
        ),
    },
    "limites": {
        "lector": "limites",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": (
            "Hay 20 polígonos de departamentos: uno es el límite contestado con Brasil, con el "
            "código de Artigas. Sin srsName=EPSG:4326 la capa llega en metros y ningún punto cae adentro."
        ),
    },
    "mides": {
        "lector": "mides",
        "tipo": "catalogo",
        "datasets": (),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": ("El CSV viene en cp1252, no en UTF-8: leerlo mal convierte la ñ en basura y no falla."),
    },
    "observatorio": {
        "lector": "observatorio",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": (
            "La copia del catálogo quedó en 2019; la página viva llega a 2024. Dos formatos de "
            "número (las páginas viejas usan punto decimal y se rechazan), `-` y `.` son «sin dato», "
            "las filas «Total» van mezcladas y los mapas por departamento muestran un solo año."
        ),
    },
    "ose": {
        "lector": "ose",
        "tipo": "catalogo",
        # El dataset `calidad-de-agua` vive en el CKAN **propio de OSE** (datos.ose.com.uy), no en
        # catalogodatos.gub.uy: `deriva()` consulta el catálogo nacional y no lo encontraría. Queda
        # sin datasets a propósito, como `mides`; lo vigila el test `red` de `test_ose.py`, que le
        # pregunta a su CKAN por los dos nombres de archivo.
        "datasets": (),
        "recurso": None,
        "medido": "2026-10-25",
        "trampa": (
            "El separador decimal se parte por localidad (35.062 de los 35.070 pH con punto son de "
            "Montevideo), el 93,7% de los valores de color son límites de detección `<5`, cuatro "
            "filas traen el signo al revés (`>0,2`), el pH llega a 251,0 en una escala de 0 a 14 y "
            "una misma muestra aparece con más de un laboratorio."
        ),
    },
    "ose_consumo": {
        "lector": "ose_consumo",
        "tipo": "catalogo",
        # Los tres datasets viven en el CKAN propio de OSE, no en catalogodatos.gub.uy: `deriva()`
        # consulta el catálogo nacional y no los encontraría. Quedan sin datasets a propósito, como
        # `ose`; los vigila el test `red` de `test_ose_consumo.py`, que le pregunta a su CKAN por los
        # seis nombres de archivo.
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-17",
        "trampa": (
            "Siete consumos negativos y dos ceros; las conexiones traen una quinta tarifa «Otros»; "
            "saneamiento no publica Montevideo; faltan combinaciones mes × departamento × tarifa y "
            "«fecha_foto» es el día de extracción, no el mes."
        ),
    },
    "parlamento": {
        "lector": "parlamento",
        "tipo": "catalogo",
        "datasets": tuple(parlamento.DATASETS.values()),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": (
            "Hay 3 a 4 veces más personas que bancas (los suplentes): un ranking sin un mínimo de "
            "citaciones no dice nada. No hay identificador de persona, así que los homónimos no se "
            "pueden separar. Todos los recursos se llaman csv."
        ),
    },
    "rut": {
        "lector": "rut",
        "tipo": "offline",
        "datasets": (),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": "Excel convierte el RUT en float y se come el cero inicial.",
    },
    "salto_grande": {
        "lector": "salto_grande",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": "El arreglo SOAP encoded se llama item: buscar Estacion da lista vacía sin error.",
    },
    "opp_fdi": {
        "lector": "opp_fdi",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-14",
        "trampa": (
            "Un departamento o año sin datos devuelve una página válida con todo en 0; un mes que no terminó "
            "viene en 0 y no vacío; el financiamiento OPP no es el costo de la obra."
        ),
    },
    "arce_adjudicaciones": {
        "lector": "arce_adjudicaciones",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-14",
        "trampa": (
            "El RSS corta en 1.000 publicaciones sin avisar (sin inciso son cuatro días); el monto puede ser una "
            "tarifa (1,00 HORA) y no el contrato; un proveedor extranjero no trae RUT."
        ),
    },
    "arce_llamados": {
        "lector": "arce_llamados",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-13",
        "trampa": (
            "El plazo no es un campo del RSS: va escrito en `description` con entidades HTML; un organismo "
            "inexistente contesta un RSS válido y vacío."
        ),
    },
    "rupe": {
        "lector": "rupe",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-13",
        "trampa": (
            "Un dataset por año y un recurso por mes: el vigente es el mes más alto por el nombre, no el último "
            "subido. La identificación va en solo dígitos y con puntos el filtro devuelve cero filas."
        ),
    },
    "senaclaft_pep": {
        "lector": "senaclaft_pep",
        "tipo": "catalogo",
        "datasets": (senaclaft_pep.DATASET,),
        "recurso": None,
        "medido": "2026-12-13",
        "trampa": (
            "La cédula está en solo dígitos: buscada con puntos y guion devuelve cero filas, que se lee como "
            "«no es PEP»."
        ),
    },
    "parlamento_comisiones": {
        "lector": "parlamento_comisiones",
        "tipo": "url",
        "datasets": (),
        "recurso": None,
        "medido": "2026-12-13",
        "trampa": (
            "A quién recibió una comisión no está en el export: está en el HTML, en texto libre. Una citación anulada "
            "sigue en la lista, las especiales tienen fecha de cese futura y los exports usan el nodo del sitio."
        ),
    },
    "sanciones": {
        "lector": "sanciones",
        "tipo": "catalogo",
        "datasets": (sanciones.DATASET,),
        # El lector elige el ÚNICO CSV del dataset: no hay nombre de archivo que vigilar.
        "recurso": None,
        "medido": "2026-11-27",
        "trampa": (
            "El nombre del recurso no es el nombre del archivo y el `rut` viene con relleno. Desde "
            "2026-11, 1.738 de 1.835 RUT vienen en notación científica (Excel perdió dígitos) y los "
            "apercibimientos de 2025 traen el monto vacío."
        ),
    },
    "semanas": {
        "lector": "semanas",
        "tipo": "offline",
        "datasets": (),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": "El 01/01/2027 es la 2026-W53.",
    },
    "ursea": {
        "lector": "ursea",
        "tipo": "catalogo",
        "datasets": tuple(dataset for dataset, _ in ursea.ARCHIVOS.values()),
        "recurso": None,
        "medido": "2026-10-17",
        "trampa": (
            "Se compara sin impuestos contra sin impuestos; el PPI de una ventana rige el mes "
            "siguiente; el archivo ex planta de ANCAP es un registro acumulado con tres formatos de "
            "fecha y 93 pares contradictorios (todos de gases); una ventana del PPI termina antes de "
            "empezar; el recurso «PPI al consumidor final» fue pisado con otro archivo."
        ),
    },
}


# Las fuentes que se republican solas: su fecha cambia todos los días y no dice nada. El aviso del
# lunes tiene que distinguirlas, porque un aviso que grita todas las semanas se ignora —y con él, las
# fuentes que sí importan. Medido el 17/10: los seis CSV de INUMET ya declaraban el 18/10.
CADENCIA: dict[str, str] = {"inumet": "diaria"}


def deriva(lector: str) -> dict:
    """¿El recurso que este lector usa se modificó después de la última medición? **Sale a la red.**

    No compara URLs: compara la fecha que el catálogo declara hoy contra `medido`. Una URL se
    pregunta al catálogo (lección de ANCAP 0.12.1: la republicación del 12/10 cambió el id) y una
    fecha no. `movido` significa «hay que volver a medir», no «el dato cambió»: el catálogo mueve
    `last_modified` cuando alguien vuelve a subir el mismo archivo.
    """
    f = FUENTES.get(lector)
    if f is None:
        raise KeyError(f"{lector}: no está en el manifiesto")
    if not f["datasets"]:
        return {"lector": lector, "movido": False, "motivo": "sin datasets fijos: se mide a mano", "detalle": []}

    def fecha(r: dict) -> str:
        return (r["modificado"] or "")[:10]

    detalle, movido = [], False
    for dataset in f["datasets"]:
        try:
            lista = catalogo.recursos(dataset)
        except catalogo.CatalogoInvalido as e:
            raise catalogo.CatalogoInvalido(f"{lector}/{dataset}: {e}") from e
        nombre = f["recurso"].get(dataset) if isinstance(f["recurso"], dict) else f["recurso"]
        if nombre:
            # El lector reconoce su archivo por el nombre: exigir exactamente uno es lo que ya
            # hace `ancap.descargar()`, y dos candidatos significan que la fuente cambió.
            elegidos = [r for r in lista if r["url"].split("?")[0].rsplit("/", 1)[-1] == nombre]
            if len(elegidos) != 1:
                raise catalogo.CatalogoInvalido(
                    f"{lector}/{dataset}: {len(elegidos)} recursos para {nombre}, se esperaba 1"
                )
            elegido = elegidos[0]
        else:
            # Sin nombre de archivo, la unidad es el dataset: el lector que no filtra por nombre
            # consume varios recursos (inia: 57 CSV, uno por año; compras: 24 ZIP que el catálogo
            # declara JSON; parlamento: 6 CSV, uno por legislatura). Se mira el CSV más nuevo —es
            # lo que el lector lee— y, si el dataset no declara ningún CSV (compras), todo recurso.
            candidatos = [r for r in lista if r["formato"] == "CSV"] or lista
            elegido = max(candidatos, key=fecha)
        modificado = fecha(elegido)
        cambio = bool(modificado) and modificado > f["medido"]
        detalle.append(
            {
                "dataset": dataset,
                "recurso": elegido["nombre"],
                "modificado": modificado,
                "cambio": cambio,
                "recursos": len(lista),
            }
        )
        movido = movido or cambio
    return {"lector": lector, "movido": movido, "motivo": "", "detalle": detalle}


def main(argv: Optional[Sequence[str]] = None) -> int:
    """`python -m uydatos.fuentes` lista el manifiesto; `... estado` pregunta al catálogo."""
    ap = argparse.ArgumentParser(prog="python -m uydatos.fuentes", description=__doc__.splitlines()[0])
    ap.add_argument("accion", nargs="?", default="lista", choices=["lista", "estado"])
    args = ap.parse_args(argv)
    if args.accion == "lista":
        for nombre in sorted(FUENTES):
            f = FUENTES[nombre]
            print(f"{nombre:<14} {f['tipo']:<9} {len(f['datasets']):>2} datasets  medido {f['medido']}")
        return 0
    for nombre in sorted(FUENTES):
        try:
            r = deriva(nombre)
        except (catalogo.CatalogoInvalido, OSError) as e:
            print(f"{nombre:<14} ERROR {e}")
            continue
        marca = "SE MOVIÓ" if r["movido"] else "igual"
        if r["movido"] and nombre in CADENCIA:
            marca = f"se movió ({CADENCIA[nombre]}, esperado)"
        print(f"{nombre:<14} {marca:<9} {r['motivo']}".rstrip())
        for d in r["detalle"]:
            if d["cambio"]:
                print(f"    {d['dataset']}  catálogo dice {d['modificado']}, medido {FUENTES[nombre]['medido']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
