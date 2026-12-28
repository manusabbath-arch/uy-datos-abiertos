# Los documentos

Cada medicion entra con la fecha en el nombre, y se agrega a la tabla. Un numero sin su archivo y
su fecha no se cita.

## Mediciones

| Archivo | Que mide |
|---|---|
| `2026-10-09-fuentes-candidatas.md` | qué fuentes externas ya probadas se aplican a este paquete, con los numeros medidos por HTTP contra el catalogo |
| `2026-10-09-mides-medicion.md` | la forma de cinco indicadores de MIDES, medidos antes de escribir el lector de la familia |
| `2026-10-10-datos-civicos.md` | elecciones, Parlamento y compras del Estado: qué hay, las trampas medidas, los datos personales y por dónde empezar |
| `2026-10-10-hojas-medicion.md` | las planillas de cálculo del catálogo: cuántas hay, que el `formato` declarado miente 23 de 24 veces, y el XLSX de MIDES con sus dos hojas |
| `2026-10-17-oportunidades.md` | qué se toma de los proyectos y la literatura externa, y qué datos de Uruguay queda por leer, con las mediciones del catálogo del 17/10 |
| `2026-10-17-mapa-del-catalogo.md` | el catálogo por sus dos endpoints (2.777 contra 2.716), qué son los 61 que el buscador no ve, y el histograma de formatos |
| `2026-10-18-opp-medicion.md` | los 19 datasets de la OPP: 18 congelados desde 2021 o antes, y la decisión de no escribir el lector |
| `2026-10-19-informe-de-fuentes.md` | qué compara el informe semanal, qué no mide, y cómo se actualiza la línea de base |
| `2026-12-09-onboarding.md` | de cero al primer número en un entorno limpio: 52,3 s y cinco tropiezos, con lo que no se midió |
| `2026-12-13-capas-geograficas.md` | las once capas WFS de `capas`, sus trampas, y las capas candidatas que están caídas |
| `2026-12-21-funcionariado-im.md` | el funcionariado activo de la Intendencia: dos tablas anuales que no suman lo mismo, recursos por nombre y año |
| `2026-12-24-camara-granos.md` | la pizarra de granos de la Cámara Mercantil: 34 productos por 95 fechas, 3.230 celdas de precio y las trampas del XLSX (el día que miente, «Nominal», asteriscos y rangos) |
| `2026-12-24-coneat-spike.md` | el shapefile CONEAT de `descargas.mgap.gub.uy`: 7 archivos, 119.700.884 bytes, 33.560 polígonos y un DBF de 5 campos con solo grupos de suelo (`SC`), sin padrón ni índice CONEAT |
| `2026-12-24-inac-faena-semanal.md` | la faena semanal de INAC: dos hojas (bovinos y ovinos, sin porcinos), 1146 semanas, medias cabezas, fechas incoherentes y totales que no suman |
| `2026-12-24-inac-imex-semanal.md` | la evolución semanal de exportaciones de INAC (IMEx), denominador del RHE: 1.303 semanas, dos cabeceras, tres columnas vacías y 3 filas sin ovina (`None`) |
| `2026-12-24-inac-hacienda-semanal.md` | los precios semanales de hacienda de INAC: cinco hojas, 5.788 filas, una fecha en texto y «en pie» contra «4ta balanza» |
| `2026-12-24-inac-dressing-semanal.md` | la serie semanal de faena de INAC: 32.024 filas, 689 semanas, el pivote truncado, las columnas derivadas que no coinciden y el dressing que no es el porcentaje |
| `2026-12-24-diea-anuario-mapa.md` | el Anuario Estadístico Agropecuario 2026 de DIEA-MGAP: capítulos, el Cuadro 10 de existencias por departamento y las trampas del XLSX (bloques en orden distinto, totales de 2018 por 1, año al 30 de junio) |
| `2026-12-24-camara-raciones.md` | raciones de la Cámara Mercantil: 20 productos, celdas `USD 0.492`, cero publicado, fecha duplicada y WAF HTML |
| `2026-12-28-elecciones-bps.md` | Elecciones BPS 2026: un archivo ancho por orden, 97 mesas de observados, 6.362 filas que cierran |
| `2026-12-28-ose-metropolitano.md` | salinidad del agua del Sistema Metropolitano: lo medido y lo estimado, nueve sodios negativos y cuatro meses de 2026 que no salen de la fórmula publicada |
| `2026-12-28-ciclovia.md` | conteo de bicicletas en un punto de Montevideo: cobertura por año, días que faltan y 217 horas de día en cero |
| `2026-12-24-inac-novillo-tipo.md` | el Novillo Tipo de INAC 2007-2021 en `.xls` y los spikes de RHE bovinos/ovinos, que solo publican PowerBI y PDF |
| `2026-12-24-inac-rhe.md` | la Relación Hacienda/Exportación semanal de INAC: 1.145 semanas (2005-2026), promedio móvil de 3 semanas y los términos que la dejan de uso local |
| `2026-12-24-inac-novillo-tipo-2.md` | el Valor Novillo Tipo 2.0 de INAC (XLS desde 2022-01): 58 meses, las tres series y el centavo que no cierra en 3 meses |
| `2026-12-24-inale-poder-compra.md` | el poder de compra de la leche de INALE: 153 meses, dos bloques lado a lado, dos bases y la URL que cambia cada mes |
| `2026-12-24-inale_precio_industria.md` | el precio de la leche a la industria de INALE |
| `2026-12-24-licencias-inac.md` | términos de INAC contra la redistribución: cita, alcance, comparación con DICOSE e INALE y política de los lectores |
| `2026-12-25-ursea-sanciones.md` | las sanciones de URSEA: 2.685 filas, encabezados con espacio, 4 fechas ilegibles, variantes de `Moneda`/`Sector`/`Sancion aplicada` y 9 duplicadas |

## Micro apps

| Archivo | Para que |
|---|---|
| `2026-12-25-micro-apps.md` | cinco micro apps posibles: quién pagaría, qué ya se vende, licencias y cómo validarlas |
| `ajuste-parametrico.md` | la calculadora de ajuste paramétrico del sitio |

## El corpus de fallos

| Archivo | Para que |
|---|---|
| `fallos.json` | los once casos reproducibles: categoría, contrato, esperado, test y comando |
| `2026-12-09-corpus-de-fallos.md` | qué es el corpus, cómo se reproduce, cómo crece y qué no prueba |

## El metodo

| Archivo | Para que |
|---|---|
| `index.md` | la portada del sitio publicado (MkDocs Material) |
| `cli.md` | la línea de comandos de cada lector |
| `tests.md` | cómo correr los tests con y sin red, y qué hace el monitoreo semanal |
| `plantilla-lector.md` | la lista de control de un lector nuevo, cada punto con su motivo medido |
| `referencia.md` | docstring y firmas de cada lector, para el sitio |
| `estado-fuentes.md` | snapshot de la línea de base: ok / no se verifica, cadencia y motivos medidos (generado) |
| `fichas.md` | índice de las fichas generadas (una por lector: trampa, línea de base, licencia, CLI) |
| `2026-12-24-roadmap-lectores-agro-bloqueados.md` | cuatro fuentes agro de alto ROI bloqueadas por red: plan, no medición |
