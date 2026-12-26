# Lectores agro de alto ROI bloqueados por red: hoja de ruta del 24/12/2026

Cuatro fuentes agropecuarias de alto valor quedaron fuera del manifiesto porque desde este contenedor no se
puede bajar el archivo que hay que medir. Este documento fija, para cada una, la fuente, la licencia, el
formato conocido y el motivo medido el 24/12/2026, para que el lector se escriba y se verifique cuando haya
una conexión que alcance al organismo. No es una medición de los archivos: es un plan con lo que ya se sabe.

No se escribe ninguna línea de base a mano ni se hace bypass de red (proxy, caché de terceros, espejos no
oficiales): un lector entra a `docs/fuentes.json` solo cuando `uydatos.verificar` baja la fuente real y la
mide. Lo que sigue no cambia esa regla.

## 1. `dicose_existencias` — DICOSE/SNIG (MGAP)

Declaración jurada de existencias ganaderas, lecheras y de uso y tenencia de la tierra, por establecimiento.

- **Fuente:** catálogo nacional `catalogodatos.gub.uy`, datasets por año `mgap-datos-...-dicose-snig-<año>`.
  Años publicados: 2019 y 2021 a 2025.
- **Recursos CSV por año:** `datosgenerales.csv`, `datosanimales.csv`, `datosanimalesdetallados.csv`,
  `datostenenciastierra.csv`, `datosusostierra.csv`, `datosmejoramientostierra.csv`,
  `datosproduccionleche.csv`, `datosproduccionlecheenestablecimiento.csv`, más las tablas de códigos.
- **Licencia:** **DAG-UY**, verificada con el scraper del catálogo.
- **Formato:** delimitador `;`, coma decimal, prefijo `ns1:` en las cabeceras, `-` como vacío. Frecuencia
  anual.
- **Qué falta para desbloquear:** correr `uydatos.verificar` desde una conexión uruguaya o desde un runner
  que alcance `catalogodatos.gub.uy`; recién entonces se escribe la línea de base a partir de lo medido.
  No se escribe a mano.
- **Motivo medido (24/12/2026):** `catalogodatos.gub.uy` da timeout desde este contenedor. `web_extract` sí
  lee la página del dataset (de ahí salen los nombres de recursos y la licencia), pero no sirve para medir
  sha256 ni bytes: hace falta el archivo.

## 2. `acg_reposicion` — Asociación de Consignatarios de Ganado

Precios semanales de reposición en pie y de gordo en 4ta balanza. Es la referencia del mercado de hacienda
que no cubre INAC.

- **Fuente:** `acg.com.uy`.
- **Qué trae:** promedios semanales de reposición en pie (semana 51 de 2026: ternero 4,52 / ternera 4,15 /
  vaca invernada 2,52 USD/kg) y gordo en 4ta balanza (novillo 5,68 / vaca 5,18 / vaquillona 5,60).
- **Licencia:** sin licencia abierta explícita. Verificar en la ficha o pedirla antes de publicar el lector;
  si no declara, queda en `null` como el resto de los casos de `docs/licencias.json`.
- **Motivo medido (24/12/2026):** `acg.com.uy` da timeout desde este contenedor.
- **Qué falta para desbloquear:** una conexión que alcance `acg.com.uy` para medir el recurso; además,
  resolver la licencia (consultar al organismo o dejar constancia de que no está declarada).

## 3. `coneat_padron` — MGAP-RENARE / IDE.uy

Índice de productividad CONEAT por padrón, la capa que cruza cualquier dato predial con suelo.

- **Fuente:** geoservicio WMS de IDE.uy (`ide.uy` / `visualizador.ide.uy`), índice CONEAT de MGAP-RENARE.
- **Qué trae:** índice CONEAT por padrón.
- **Licencia:** sin verificar; se lee de la ficha de la capa cuando responda el geoservicio.
- **Motivo medido (24/12/2026):** `ide.uy` y `visualizador.ide.uy` dan timeout desde este contenedor.
- **Qué falta para desbloquear:** conexión que alcance el geoservicio para medir la capa (y confirmar
  licencia y atribución antes de versionar). Antes ya se había anotado que CONEAT de RENARE no resolvía
  (ver `docs/2026-12-13-capas-geograficas.md`).

## 4. `opypa_leche_precio` — OPYPA/MGAP

Precio promedio de leche al productor, mensual: la serie de contexto para los datos de remisión.

- **Fuente:** OPYPA/MGAP, publicación en `www.gub.uy`.
- **Qué trae:** precio promedio de leche al productor, serie mensual.
- **Licencia:** sin verificar; se lee de la publicación cuando responda.
- **Motivo medido (24/12/2026):** `www.gub.uy` da timeout desde este contenedor.
- **Qué falta para desbloquear:** conexión que alcance `www.gub.uy` para ubicar el archivo y medirlo
  (formato, bytes, sha256); después, la línea de base sale de `uydatos.verificar`.

## Resumen

| lector | fuente | qué trae | licencia | motivo medido | qué falta para desbloquear |
|---|---|---|---|---|---|
| `dicose_existencias` | SNIG (CKAN) | existencias y tierra | DAG-UY | timeout catálogo | `verificar` en red UY |
| `acg_reposicion` | `acg.com.uy` | reposición y gordo | sin declarar | timeout sitio | red que alcance + licencia |
| `coneat_padron` | RENARE/IDE.uy | CONEAT por padrón | sin verificar | timeout IDE | red que alcance + licencia |
| `opypa_leche_precio` | OPYPA (gub.uy) | precio leche | sin verificar | timeout gub.uy | red que alcance |

Detalle de fuente, formato y motivo completo en las secciones 1 a 4 de arriba.

## Lo que no se hace

- No se escribe la línea de base a mano: `docs/fuentes.json` solo se actualiza con lo que devuelve
  `uydatos.verificar` contra la fuente real.
- No se hace bypass de red: nada de proxies, espejos no oficiales ni copias de terceros para «llegar» a la
  fuente. Si el contenedor no alcanza al organismo, el lector espera.
- No se inventan cifras ni se rellena un recurso que no se bajó. Los precios de ACG del punto 2 son los
  publicados por la fuente para la semana 51 de 2026; no son una medición del archivo del lector.
