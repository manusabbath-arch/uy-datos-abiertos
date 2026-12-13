# Capas geográficas por WFS

Medido el 2026-12-13 (hora de Montevideo), pidiendo GeoJSON en EPSG:4326. El sha256 es el de esa descarga: un WFS
no siempre serializa igual dos veces, así que lo que se fija en los tests es la cantidad de elementos.

## Las once capas de `uydatos.capas`

| Capa | Tipo en el servidor | Elementos | Bytes | sha256 (16) |
|---|---|---|---|---|
| `cuencas_1` | `u19600217:c097` | 6 | 1.496.240 | `8a52cac682739045` |
| `cuencas_2` | `u19600217:c098` | 47 | 2.285.150 | `e5f08fdf2c412a06` |
| `cuencas_3` | `u19600217:c099` | 298 | 4.273.962 | `8964ca95e18beef6` |
| `cuencas_4` | `u19600217:c261` | 917 | 6.521.218 | `44ee0e3cc5889db4` |
| `cuencas_5` | `u19600217:c262` | 1.426 | 8.401.080 | `458cb9f78dad62bf` |
| `areas_protegidas` | `u19600217:c397` | 23 | 3.291.121 | `791ac220848c671b` |
| `playas` | `u19600217:c388` | 237 | 54.779 | `2520a328d9ce2cb8` |
| `planos_balnearios` | `v_balnearios` | 1.110 | 1.577.515 (sin datos personales) | sin medir |
| `cursos_navegables` | `cursos_nav_flot` | 52 | 2.944.163 | `cf34ac925d721f99` |
| `lagunas` | `lagunas_publicas` | 7 | 218.828 | `7652dc24c85c62f9` |
| `asentamientos` | `IDE:ai_pmb_2014` | 607 | 505.870 | `a2b2484145a29977` |

## Las trampas

- **`v_balnearios` son planos, no balnearios:** 1.110 elementos, 206 nombres de balneario, 5 departamentos
  (Canelones 395, Maldonado 373, Rocha 177, San José 90, Colonia 75). Registrados entre 1912 y 2016.
- **Datos personales:** esa capa trae `propietario` y `agrimensor`. Se piden solo las columnas necesarias con
  `propertyName`.
- **Codificación rota en asentamientos:** `nombdepto` trae `RÃƒÂ\x8dO NEGRO` (1 fila) y `SAN JOS?` (4 filas, contra 5
  de `SAN JOSÉ`). `coddepto` está bien en las 607. No hay ninguno en Flores (código 7).
- **Relleno:** los departamentos de `v_balnearios` terminan en espacios.
- **Áreas protegidas:** coordenadas con altura, `categoria = N/A` en 5 de 23 y `fechaingre` vacío en 5. El ingreso
  más reciente es del 2023-09-19. `origenpoli` cita por nombre a un profesional y no se devuelve.
- **Cuencas:** cada nivel suma entre 176.256 y 176.262 km² y ningún código queda sin su cuenca del nivel anterior.
  `cabecera` puede apuntar a un código que no está en el mismo nivel (10 casos en nivel 3, 34 en 4, 45 en 5).

## Candidatas que no responden

Sobre el catálogo de 87 capas de [geouy](https://github.com/RichDeto/geouy): no responden SGM (el host no resuelve),
IGM (`srvgis.igm.gub.uy`, 499), CONEAT de RENARE (no resuelve), los municipios de DINOT (501) y seis zips de
educación en `mapas.mides.gub.uy/2shp/out/` (404).

## Sin medir

Cada cuánto actualiza cada organismo sus capas, y si `areas_protegidas` incluye todo lo ingresado al SNAP hoy.
