# Los documentos

Cada medición entra con la fecha en el nombre y se agrega a la tabla. Un número sin su archivo y su
fecha no se cita.

## Mediciones

| Archivo | Qué mide |
|---|---|
| `2026-10-09-fuentes-candidatas.md` | qué fuentes externas ya probadas se aplican a este paquete, con los números medidos por HTTP contra el catálogo |
| `2026-10-09-mides-medicion.md` | la forma de cinco indicadores de MIDES, medidos antes de escribir el lector de la familia |
| `2026-10-10-datos-civicos.md` | elecciones, Parlamento y compras del Estado: qué hay, las trampas medidas, los datos personales y por dónde empezar |
| `2026-10-10-hojas-medicion.md` | las planillas de cálculo del catálogo: cuántas hay, que el `formato` declarado miente 23 de 24 veces, y el XLSX de MIDES con sus dos hojas |
| `2026-10-17-mapa-del-catalogo.md` | el catálogo por sus dos endpoints (2.777 contra 2.716), qué son los 61 que el buscador no ve, y el histograma de formatos |
| `2026-10-17-oportunidades.md` | qué se toma de los proyectos y la literatura externa, y qué datos de Uruguay queda por leer, con las mediciones del catálogo del 17/10 |
| `2026-10-18-opp-medicion.md` | los 19 datasets de la OPP: 18 congelados desde 2021 o antes, y la decisión de no escribir el lector |
| `2026-10-19-informe-de-fuentes.md` | qué compara el informe semanal, qué no mide, y cómo se actualiza la línea de base |
| `2026-10-25-ose-medicion.md` | medición previa al lector `ose`: calidad del agua potable, separador decimal partido por localidad, pH fuera de escala y color como límite de detección |
| `2026-10-27-ina-a5-medicion.md` | medición previa al lector `ina` (INFORM): nivel y caudal del río Uruguay, id de serie y no de estación, caudal de Concordia atrasado y la cadena de cache |
| `2026-11-17-purga-datos-de-terceros.md` | qué datos de terceros quedaron expuestos en `tests/`, `docs/` y la historia, y qué los elimina |
| `2026-12-09-onboarding.md` | de cero al primer número en un entorno limpio: 52,3 s y cinco tropiezos, con lo que no se midió |
| `2026-12-13-capas-geograficas.md` | las once capas WFS de `capas`, sus trampas, y las capas candidatas que están caídas |
| `2026-12-13-comisiones-parlamento.md` | comisiones del Parlamento: agenda, orden del día y actas, medidos antes del lector |
| `2026-12-13-corpus-dorado-ine.md` | corpus dorado del INE: cada valor esperado leído de la celda del archivo oficial, para decidir si el catálogo genérico se justifica |
| `2026-12-13-llamados-pep-rupe.md` | llamados de ARCE, lista PEP y RUPE: forma de cada fuente, identificaciones en solo dígitos y RSS vacío sin error |
| `2026-12-14-arce-adjudicaciones.md` | adjudicaciones del año en curso por RSS: el corte en 1.000 publicaciones, el monto que puede ser una tarifa y el proveedor extranjero sin RUT |
| `2026-12-14-opp-fdi.md` | cartera del FDI: el tablero que devuelve ceros con página válida, el mes en curso en cero y el 403 desde fuera de Uruguay |
| `2026-12-17-im-medicion.md` | medición previa a los lectores de la Intendencia de Montevideo (issues #39 a #90): cada número sale de bajar el archivo real |
| `2026-12-17-ose-consumo.md` | consumo y conexiones de agua y saneamiento de OSE por departamento y tarifa: consumos negativos, tarifa «Otros» y saneamiento sin Montevideo |
| `2026-12-18-arroyos-montevideo.md` | calidad de agua en los arroyos de Montevideo: unidades que la fuente no declara, ISCA faltante y último dato de julio de 2026 |
| `2026-12-18-conciliacion-ingresos-montevideo.md` | ingresos 2025 de Montevideo contra la Rendición de Cuentas (estado 3.4.1, páginas 580 a 586) |
| `2026-12-18-polen.md` | polen y esporas de Montevideo: ventanas de 24 a 144 h, huecos de meses y la columna `otras` que cambia de significado |
| `2026-12-18-presupuesto-montevideo.md` | balance de ejecución presupuestal 2025 de la Intendencia: recurso, ZIP, sha256 y filas de ingresos y egresos |
| `2026-12-20-miem-electricidad.md` | generación de electricidad por fuente del BEN-MIEM: CSV en latin-1 y celdas vacías que son sin dato, no cero |
| `2026-12-21-funcionariado-im.md` | funcionariado activo de la Intendencia: dos tablas anuales que no suman lo mismo, recursos por nombre y año |
| `2026-12-21-licencias-medicion.md` | licencias de las fuentes que no pasan por el catálogo nacional: lo que la fuente declara, o `null` |
| `2026-12-23-espacios-culturales.md` | espacios culturales de Montevideo para sumar su lector al manifiesto: 249 filas y una fuente que no declara licencia |
| `2026-12-23-inumet-temperatura-medicion.md` | por qué la temperatura de INUMET falló el 21/12 y por qué el umbral no se toca |

## Guías y referencia

| Archivo | Para qué |
|---|---|
| `cli.md` | la línea de comandos de cada lector, `origen` para citar la fuente, y la advertencia de los tres módulos que son sólo biblioteca |
| `tests.md` | cómo correr los tests con y sin red, y qué hace el monitoreo semanal |
| `plantilla-lector.md` | la lista de control de un lector nuevo, cada punto con su motivo medido |
| `principios.md` | los principios de diseño del paquete, con el motivo medido detrás de cada uno y dónde se hace cumplir |
| `fuentes.md` | el diccionario de `fuentes.json` en texto: filas y columnas observadas de cada fuente |

## El corpus de fallos

| Archivo | Para qué |
|---|---|
| `fallos.json` | los once casos reproducibles: categoría, contrato, esperado, test y comando |
| `fallos.md` | la vista humana de `fallos.json` (generada): categorías, casos, cómo se reproduce cada uno y qué no cubre |
| `2026-12-09-corpus-de-fallos.md` | qué es el corpus, cómo se reproduce, cómo crece y qué no prueba |

## Líneas de base

| Archivo | Para qué |
|---|---|
| `fuentes.json` | el último informe completo de `uydatos.verificar`: filas, columnas, bytes y sha256 de cada fuente; con él compara el trabajo de los lunes |
| `licencias.json` | proveedor y licencia que declara cada dataset del catálogo, para que `uydatos.fuentes licencias` avise qué cambió |

## Planes y seguimiento

No son mediciones: son órdenes de trabajo y su avance. El estado vive en `roadmap-haiku-estado.md`.

| Archivo | Para qué |
|---|---|
| `2026-12-20-masterplan-haiku.md` | cómo trabaja el agente en loop sobre el roadmap, y qué no decide |
| `2026-12-20-roadmap-haiku.md` | las tareas acotadas y verificables del roadmap delegado |
| `roadmap-haiku-estado.md` | el estado de cada tarea, con el sha del commit o el motivo de bloqueo |
| `2026-12-21-plan-alarma-semanal.md` | plan para que la corrida semanal vuelva a avisar |
| `2026-12-21-plan-readme-por-perfil.md` | plan para una entrada al README por lo que cada uno quiere hacer |
| `2026-12-21-plan-salida-uniforme.md` | plan de salida uniforme en CSV y JSON, con esquema declarado |

[← Volver al README](../README.md)
