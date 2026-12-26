# Términos de INAC: prohibición de redistribución y política de los lectores

Verificado el 2026-12-24 en
<https://www.inac.uy/innovaportal/v/14571/37/innova.bs/terminos-y-condiciones-de-uso-del-portal-del-instituto-nacional-de-carnes-inac>,
punto 4 («Condiciones de acceso y utilización del sitio web») de los Términos y Condiciones de Uso del
Portal del Instituto Nacional de Carnes (INAC).

## La cita

> Cualquier distribución, publicación o explotación comercial o promocional del sitio web de INAC, o de cualquiera de sus contenidos, códigos, datos o materiales, está estrictamente prohibida, a menos de que el Usuario haya recibido el previo permiso expreso por escrito de INAC o de algún otro poseedor de derechos aplicable.

INAC no declara una licencia abierta: sus términos restringen expresamente la reutilización y la
redistribución. En `docs/licencias.json` la licencia de sus lectores queda en `null`; la URL de estos
términos va en `licencia_url`.

## Alcance

La prohibición no se limita al sitio como sitio: nombra **el sitio web de INAC** y **cualquiera de sus
contenidos, códigos, datos o materiales**. El párrafo siguiente del mismo punto 4 lo amplía:

> El Usuario no puede descargar, informar, exponer, publicar, copiar, reproducir, distribuir, transmitir,
> modificar, ejecutar, difundir, transferir, crear trabajos derivados de, vender o de cualquier otra
> manera explotar cualquiera de los contenidos, códigos, datos o materiales en o disponibles a través del
> sitio web de INAC.

También aclara que descargar un material no transfiere ningún derecho de propiedad, y que el uso distinto
del permitido puede violar las leyes de derechos de autor. El permiso tiene que ser **previo y por
escrito**, de INAC o del poseedor de derechos aplicable. Los dos archivos que leen los lectores
(`webinac---serie-mensual-precios-de-hacienda.xlsx` y `serie-mensual-novillo-tipo-de-2007-al-2021.xls`)
están alcanzados por «contenidos, códigos, datos o materiales».

## Comparación con DICOSE y con INALE

| Fuente | Licencia | Qué declara |
|---|---|---|
| DICOSE/MGAP (catálogo nacional) | `odc-uy` (Licencia de DAG de Uruguay, DAG-UY) | El catálogo nacional declara la licencia abierta; verificada con el scraper el 2026-12-24 (`docs/2026-12-24-roadmap-lectores-agro-bloqueados.md`). `odc-uy` es el `license_id` del catálogo para la «Licencia de DAG de Uruguay». |
| INAC | ninguna (`null`) | Prohíbe la distribución, publicación o explotación comercial o promocional de su sitio, contenidos, códigos, datos o materiales sin permiso previo por escrito. |
| INALE | ninguna (`null`) | No declara licencia en su sitio; medido el 2026-12-21 (`docs/2026-12-21-licencias-medicion.md`). Ausencia de licencia no es permiso: no se le atribuye `odc-uy` ni otra. |

DICOSE tiene una licencia abierta declarada en el catálogo; INALE no declara licencia; INAC, además de
no declarar licencia, publica términos que prohíben la redistribución sin autorización escrita.

## Política de redistribución

Hasta que INAC otorgue un permiso expreso por escrito:

- Los lectores `inac_hacienda` e `inac_novillo_tipo` **se mantienen en `uydatos`** para instalación
  local y verificación: tests con los fixtures y `python -m uydatos.verificar` pueden bajar y comprobar
  el archivo en la máquina de quien usa el paquete.
- **No se redistribuyen** los archivos ni los datos de INAC desde la URL pública del MCP
  (`mcp-uruguay`): no hay herramienta pública que los sirva, ni caché pública, ni copia en el repo,
  hasta tener permiso escrito.
- `precio_hacienda` **se retira de `AGUA_AGRO` en `mcp-uruguay`**: deja de estar en el paquete público
  de agua y agro de la API.
- Si INAC responde con una autorización escrita, se guarda junto con esta medición y se revisa la
  política; mientras tanto la licencia sigue en `null` y `licencia_url` apunta a los términos.

## Línea de base de licencias

Se agregaron a `docs/licencias.json` (la lectura base del 2026-12-21) dos filas el 2026-12-24, con la
misma forma que las existentes (`lector`, `dataset`, `proveedor`, `licencia`, `licencia_url`):

| Lector | Proveedor | Licencia | `licencia_url` |
|---|---|---|---|
| `inac_hacienda` | INAC | `null` | URL de los términos de INAC |
| `inac_novillo_tipo` | INAC | `null` | URL de los términos de INAC |

`dataset` queda en `null` porque ambos lectores bajan directamente de páginas de INAC (`tipo: "url"`,
`datasets: ()` en su `REGISTRO`) y no de un dataset del catálogo nacional. Los tests que leen
`docs/licencias.json` (`tests/test_inia.py`, `tests/test_espacios_culturales.py`) filtran por lector y
no imponen otra forma para estas filas; la restricción de la fuente es la de los términos, no una
licencia abierta.
