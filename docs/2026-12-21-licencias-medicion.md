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

## Lo que no declara licencia

Quedan en `None`. Para cada fuente se indica qué declara, si declara algo.

- **Sitios de `gub.uy`** (ARCE, INE, DGI, MIDES; también OPP en su sitio): solo tienen la plantilla de «Términos y
  condiciones de uso». Dice que la información es «de carácter público», pero no nombra ninguna licencia.
- **WFS de MTOP, MIDES y Ambiente (`capas`):** `AccessConstraints: NONE`, `Fees: NONE`.
- **INUMET:** su página de políticas solo habla de las marcas.
- **INAC, INALE, OBH de DINAGUA, API de direcciones de IDEuy, INA (Argentina):** no se encontró ningún texto de términos.
- **Salto Grande:** solo tiene «© 2013 Comisión Técnica Mixta de Salto Grande».
- **IBGE:** la página de términos está detrás de Cloudflare y no se pudo leer. Hay que verificarla a mano.
- **Parlamento:** respondió 403 a la lectura automática. No se pudo verificar.

## Términos que restringen el uso

No son licencias y no van al campo `licencia`, pero hay que tenerlos presentes:

- **BCU** (https://www.bcu.gub.uy/Paginas/Condiciones-de-uso.aspx): permite reproducir sin fines de lucro y
  citando la fuente. Prohíbe redistribuir o comercializar sin autorización expresa.
- **IMPO** (https://www.impo.com.uy/politica-de-privacidad-y-seguridad/): «Todos los derechos reservados».
  Prohíbe la copia, la reproducción y la cesión a terceros.
- **BPS** (https://bps.gub.uy/uso_internet): prohíbe cualquier mecanismo automático de consulta o extracción
  de datos. `bps_valores` y `bps_observatorio` leen de ahí.
