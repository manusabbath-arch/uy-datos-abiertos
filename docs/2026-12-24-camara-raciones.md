# Cámara Mercantil: alimentos balanceados (raciones)

Lector: `uydatos.camara_raciones`. Página: <https://camaramercantil.com.uy/alimentos-balanceados/>.

Medido el 24/12/2026.

## Lo que hay

- Planilla vigente nombrada en la página: «Al viernes 18.12.2026», archivo
  `https://camaramercantil.com.uy/wp-content/uploads/2026/12/2026.12.18.xlsx`.
- 20 productos en español (aves, cerdos, conejos, terneros, toros, lecheras, carneros, equinos).
- Precio «para criadero por kilo y a retirar de plantas».
- Hoja `ESPAÑOL` y hoja `ENGLISH` (traducciones flojas: «Grill Terminator»). El lector solo lee `ESPAÑOL`.
- Años anteriores en la misma página: 2025 (`2025.12.12-.xlsx`, guion colgando), 2024 (`RACIONES_TODO-EL-2024.xlsx`, no entra al patrón fechado).

## Lo que no se pudo hashear

Un GET con `uydatos.red` y con urllib, el 24/12/2026, devolvió HTML de WAF:

- título «One moment, please…»
- `Content-Type: text/html`
- ~12.185 bytes (no es un ZIP/XLSX: no empieza con `PK`)

El scraper `web_extract` sí abrió el XLSX y mostró la hoja. El fixture de tests
(`tests/fixtures/camara_raciones.xlsx`) **reconstruye** esa hoja (20 productos, 6 columnas de
fecha con `2026-09-25` duplicada, celdas `USD …`, un cero y un vacío). No es el sha256 de la
fuente. Por eso el lector declara `SIN_VERIFICAR` y **no** entra a `docs/fuentes.json` hasta
que un runner baje el ZIP real.

## Trampas que el lector cubre

| Trampa | Qué hace el lector |
|---|---|
| Celda `USD 0.492` o `USD 0,323` | Parsea a float; no llama `float()` sobre el texto crudo |
| `USD 0.000` | `estado=cero`, `precio_usd_kg=None` (cero publicado, no interpolar) |
| Celda vacía | `estado=vacio` |
| `2026-09-25` en dos columnas seguidas | Se queda la de más a la derecha; no duplica filas |
| Hoja `ENGLISH` | No se lee |
| HTTP 200 de WAF | `descargar()` rechaza lo que no empieza con `PK` |
| URL `AAAA.MM.DD.xlsx` vs granos `_MIERCOLES` | Patrón propio; el guion colgando de 2025 cuenta como fecha |
| Sin licencia | `sello()["licencia"] is None` |

## Cómo verificar cuando el WAF afloje

```sh
python -m uydatos.camara_raciones bajar datos/raciones.xlsx
python -m uydatos.camara_raciones ver datos/raciones.xlsx 2026-12-18
```

Si el archivo es un XLSX real: quitar `SIN_VERIFICAR`, agregar `verificar_fuente`, correr
`python -m uydatos.verificar camara_raciones` y escribir la fila en `docs/fuentes.json`.
No inventar el sha256.
