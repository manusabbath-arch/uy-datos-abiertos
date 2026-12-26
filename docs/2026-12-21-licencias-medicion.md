# Licencias de las fuentes que no pasan por el catálogo nacional

Medido el 2026-12-21, para la T3 de la nota de origen (`odd/tasks/nota-de-origen.md`). Regla: el sello
lleva lo que la fuente declara; `None` es «la fuente no lo declara», nunca una licencia supuesta. La
regla del catálogo nacional (lo publicado sin licencia queda bajo `odc-uy`) alcanza a lo que está **en
el catálogo**, no a estas lecturas directas.

## Lo que se lee en vivo

| Lector | Dónde lo declara | Proveedor | Licencia | URL de la licencia |
|---|---|---|---|---|
| `limites` (departamentos) | `AccessConstraints` del WFS de IDEuy | Presidencia de la República | Licencia de Datos Abiertos Uruguay | PDF de AGESIC |
| `limites` (localidades) | `AccessConstraints` del WFS del MIDES | MIDES | `None` (dice `NONE`) | `None` |
| `presupuesto_montevideo` | `package_show` del CKAN de la Intendencia | Recursos Financieros | `dag-uy` | `None` (el CKAN no la da) |
| `indec` | API de series con `metadata=full` | Subsecretaría de Programación Macroeconómica | Creative Commons Attribution 4.0 | `None` (la API no la da) |

Cada uno tiene `origen()` y su `sello()` acepta `origen=`. `dag-uy` no figura en el `license_list` de ese
CKAN. INDEC aparece en esa API como `source` y no como `publisher`.

## Vigilancia semanal

`docs/licencias.json` es la lectura del 2026-12-21: 39 datasets del manifiesto, todos con `odc-uy`.
Cada lunes, `python -m uydatos.fuentes licencias --baseline docs/licencias.json` compara contra ella y
escribe en el resumen del trabajo qué proveedor, licencia o URL cambió. Para tomar una lectura nueva
como base: `python -m uydatos.fuentes licencias --salida docs/licencias.json`.

## Lo que no declara licencia

Quedan en `None`. Para cada fuente se indica qué declara, si declara algo.

- **Sitios de `gub.uy`** (ARCE, INE, DGI, MIDES; también OPP en su sitio): solo tienen la plantilla de «Términos y
  condiciones de uso». Dice que la información es «de carácter público», pero no nombra ninguna licencia.
- **WFS de MTOP, MIDES y Ambiente (`capas`):** `AccessConstraints: NONE`, `Fees: NONE`.
- **INUMET:** su página de políticas solo habla de las marcas.
- **INAC:** sus términos de uso prohíben la distribución sin permiso previo por escrito; ver
  `docs/2026-12-24-licencias-inac.md`.
- **INALE, OBH de DINAGUA, API de direcciones de IDEuy, INA (Argentina):** no se encontró ningún texto de términos.
- **Salto Grande:** solo tiene «© 2013 Comisión Técnica Mixta de Salto Grande».
- **IBGE:** la URL de términos que dio la primera búsqueda devuelve 404, y la página de datos abiertos
  (`ibge.gov.br/acesso-informacao/dados-abertos.html`, leída en el navegador) no nombra ninguna licencia.

## Parlamento: dos regímenes

Leído en el navegador el 2026-12-21 (la lectura automática devolvía 403).

- **Los endpoints de datos abiertos** (comisiones y actividad, en JSON y CSV) están en el catálogo con
  `odc-uy`, un dataset por cámara. `parlamento_comisiones.origen("comisiones" | "citaciones", camara)`
  lee esa licencia.
- **El resto del sitio** (https://parlamento.gub.uy/condiciones) reserva todos los derechos. Permite el uso
  personal, informativo y no comercial, y prohíbe copiar, redistribuir y crear obras derivadas. Esto alcanza
  a la ficha de la comisión, la citación, los asuntos y las actas, que el lector toma del HTML.

## Términos que restringen el uso

No son licencias y no van al campo `licencia`, pero hay que tenerlos presentes:

- **BCU** (https://www.bcu.gub.uy/Paginas/Condiciones-de-uso.aspx): permite reproducir sin fines de lucro y
  citando la fuente. Prohíbe redistribuir o comercializar sin autorización expresa.
- **IMPO** (https://www.impo.com.uy/politica-de-privacidad-y-seguridad/): «Todos los derechos reservados».
  Prohíbe la copia, la reproducción y la cesión a terceros.
- **BPS** (https://bps.gub.uy/uso_internet): prohíbe cualquier mecanismo automático de consulta o extracción
  de datos. `bps_valores` y `bps_observatorio` leen de ahí. Desde el 2026-12-21 están fuera del control de los
  lunes (`SIN_VERIFICAR`) y su `descargar()` advierte la restricción. Leído en
  el navegador el 2026-12-21. Los datasets de BPS en el catálogo (`odc-uy`) son de jubilaciones y pensiones y
  no se actualizan desde 2019.

## Decisión del 2026-12-25: series del INE en el sitio

La calculadora de [ajuste paramétrico](ajuste-parametrico.md) publica el IPC, el IMS general y el ICCV. El INE **no
declara licencia** para esas planillas y eso no cambió: el mantenedor decidió publicar las series citando al INE,
con URL, fecha y sha256, sin versionarlas. El permiso de reproducir mencionando la fuente que trae el Anuario
Estadístico es del Anuario; no se le atribuye a estas planillas. Si el INE objeta, se quita el paso «Índices del INE»
de `.github/workflows/docs.yml` y la página sigue funcionando con valores a mano.
