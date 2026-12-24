# Shapefile CONEAT de `descargas.mgap.gub.uy`: medición (2026-12-24)

Spike de la carpeta `DGRN/Comunicaciones/CONEAT_17_8_2026` del MGAP-DGRN, medido el 2026-12-24. Se
hizo para ver si ese archivo desbloquea el `coneat_padron` que quedó pendiente en
[`docs/2026-12-24-roadmap-lectores-agro-bloqueados.md`](2026-12-24-roadmap-lectores-agro-bloqueados.md)
por timeout de IDE.uy. **No se escribió lector en esta ronda.**

## La fuente

- URL de la carpeta: <https://descargas.mgap.gub.uy/DGRN/Comunicaciones/CONEAT_17_8_2026>. Responde
  **302** a una vista de SharePoint (`/DGRN/Comunicaciones/Forms/AllItems.aspx`, 200, 108.031 bytes de
  HTML). El host `descargas.mgap.gub.uy` sí alcanza desde este contenedor.
- Los archivos están en
  `https://descargas.mgap.gub.uy/DGRN/Comunicaciones/CONEAT_17_8_2026/CONEAT_17_8_2026.<ext>` (200,
  `application/octet-stream`).
- Fechas: el nombre de la carpeta dice `17_8_2026`; la cabecera del DBF dice **2026-07-08** (bytes 1–3:
  126, 7, 8) y el HTTP `Last-Modified` de los archivos es **2026-09-24 20:35 UTC**. No hay una fecha de
  corte única declarada.
- Licencia: la página medida no declara ninguna. No se verificó el catálogo nacional (no alcanzado el
  2026-12-24).
- `src/uydatos/capas.py` **no tiene CONEAT**: son 11 capas WFS de `ambiente.gub.uy`, `mtop.gub.uy` y
  `mides.gub.uy`; el CONEAT de RENARE ya figuraba sin responder en
  [`docs/2026-12-13-capas-geograficas.md`](2026-12-13-capas-geograficas.md). En la carpeta hermana
  `DGRN/Comunicaciones` (200, 149.562 bytes de listado) hay otros shapefiles de suelos (Carta de suelos,
  Aptitud de uso pastoril, Soil Taxonomy), pero ningún índice CONEAT por padrón.

## Archivos medidos

| recurso | bytes | sha256 |
|---|---|---|
| `CONEAT_17_8_2026.cpg` | 5 | `3ad3031f5503a4404af825262ee8232cc04d4ea6683d42c5dd0a2f2a27ac9824` |
| `CONEAT_17_8_2026.dbf` | 2.248.714 | `82b4dae2f6243d1fe20f2da0e9ff4fed2f03094c6ea0d2f66aada7093d664cea` |
| `CONEAT_17_8_2026.prj` | 409 | `d26a953b5eb0782c31f0c8148f48177508cd0bf977e8667eaf7bf36b0ce97a5e` |
| `CONEAT_17_8_2026.sbn` | 363.188 | `59f69c16e88158401b41df6b35748a8f50b74ea68740630fc4e941c05222f64b` |
| `CONEAT_17_8_2026.sbx` | 29.852 | `8c646e4a6e323f3a8de7603d86fd05f121f3df9a7db587421c41a879f79c3935` |
| `CONEAT_17_8_2026.shp` | 116.790.136 | `b23d85fe7c38f701a5d83d46618320ab5bd5692352eb9335b3ee6cd907e9b8c9` |
| `CONEAT_17_8_2026.shx` | 268.580 | `48c5feb5a8f0e3469fcbdf9163c6e2480e93c93ef2f6cea5f275c42db9b28830` |

Total: **119.700.884 bytes**. `cpg` contiene `UTF-8`; `prj` es
`WGS_1984_UTM_Zone_21S` (EPSG:32721, meridiano central −57, falso este 500.000, falso norte 10.000.000).
`sbn`/`sbx` son índices espaciales y no se leyeron.

## Geometría del SHP

- Cabecera: versión 1000, tipo **5 (Polygon)**, 33.560 registros, `file length` 58.395.068 palabras =
  116.790.136 bytes (coincide con el archivo), bbox UTM 21S x 366.581,8–858.018,1 / y 6.133.733,3–6.671.739,5.
- Todos los registros son tipo 5: **33.560 polígonos**, 38.381 anillos (`parts`), 7.180.712 vértices,
  1.520 multipart y 4.821 anillos interiores (huecos, orientación CCW). Ningún anillo degenerado.
- El `.shx` tiene 33.560 entradas, igual que el DBF.

## Campos del DBF

dBASE III (`0x03`), 33.560 registros, cabecera de 193 bytes, registro de 67 bytes, 0 borrados; el tamaño
esperado `193 + 33.560 × 67 + 1` coincide exacto con los 2.248.714 bytes. Campos:

| campo | tipo (ancho, dec) | qué trae |
|---|---|---|
| `AREA` | `F` (19, 11) | área del polígono en m², en notación científica (`4.00210408919e+05`) |
| `PERIMETER` | `F` (19, 11) | perímetro en m, también en notación científica |
| `SUE_UTM_AJ` | `N` (10, 0) | id secuencial del polígono (0–33.596; faltan 41; 4 repetidos) |
| `SUE_UTM__1` | `N` (10, 0) | copia idéntica de `SUE_UTM_AJ` en las 33.560 filas |
| `SC` | `C` (8, 0) | símbolo del grupo de suelos CONEAT: 188 valores no vacíos (`1.10b`, `5.02b`, `2.11a`, `G03.21`, `09.4`, …) y 1 vacío |

**Respuesta a (b): solo grupos de suelos.** No hay campo de padrón rural, departamento, índice CONEAT
numérico ni superficie en hectáreas. `SC` es el código del grupo CONEAT (los mismos valores que usa la
capa «Grupos CONEAT (1:40.000)» de `mapas.mgap.gub.uy`), no un índice de productividad por padrón.
`SUE_UTM_AJ`/`SUE_UTM__1` son solo identificadores de polígono, y `AREA`/`PERIMETER` son las medidas del
polígono, no del padrón.

## Trampas medidas

- **Fila final dummy:** el registro 33.560 (índice 33.559) tiene `AREA=0`, `PERIMETER=0`, id `0` y `SC`
  vacío; aun así el SHP trae en esa posición un polígono válido de 156 puntos y 442.864 m². DBF y SHP no
  están perfectamente sincronizados.
- **44 áreas no coinciden con el contorno:** calculando el área por shoelace en UTM 21S, 33.516 de
  33.560 polígonos coinciden con `AREA` a menos de 1 m², pero 44 difieren. La mayor diferencia está en
  el registro 33.559: `AREA=16.830.123` m² en el DBF contra 3.248.388 m² del contorno; el registro
  19.186 dice 1.799.294 m² contra 13.602.924 m². No se corrige: se informa.
- **Ids repetidos al final:** `SUE_UTM_AJ` repite 4155 (2 filas), 24193 (2) y 29449 (3). Las cuatro
  filas extra son los registros 33.556–33.559, tienen geometrías distintas entre sí y sus `AREA` tampoco
  coinciden con el contorno. El id de polígono no es clave única. No hay geometrías duplicadas
  (bbox + vértices + área idénticos: 0 casos).
- **Notación científica en campos `F`:** `AREA` y `PERIMETER` vienen como `1.68301233185e+007`, no como
  decimal fijo; un parser de DBF de ancho fijo que asuma solo dígitos y punto falla.
- **Columna duplicada:** `SUE_UTM_AJ` y `SUE_UTM__1` tienen el mismo valor en todas las filas; una de
  las dos sobra.
- **Suma de `AREA`:** 17.450.358 ha (174.503,6 km²), unos 1.700 km² menos que la superficie continental
  del país; no usar esa suma como cifra oficial sin revisar los 44 registros que no cierran.

## Viabilidad sin dependencias

- **DBF puro: viable y barato.** Leer el DBF con la biblioteca estándar (`struct` + bytes) son unas
  60–100 líneas: dBASE III simple, 5 campos de ancho fijo, 33.560 filas, codificación UTF-8/ASCII. En
  la prueba de este spike, recorrer todo el DBF tardó menos de 1 s. No hace falta ninguna dependencia
  externa. **Pero solo devuelve atributos** (`SC`, `AREA`, `PERIMETER`, id): no sirve para responder
  «qué grupo de suelo cae en este punto» ni «qué índice tiene este padrón».
- **SHP puro: posible pero más caro.** Parsear los polígonos también es posible con `struct` (tipo 5,
  33.560 registros, 7,18 M de vértices; el barrido secuencial tardó ~1,4 s en este spike), pero hay que
  armar anillos, huecos y multipart, y para consultar un punto hace falta point-in-polygon con
  pre-filtro por bbox. Cargar los 7,18 M de puntos en Python ocupa cientos de MB. Es un lector de
  esfuerzo medio/alto comparado con las planillas del resto del paquete.
- **Alternativa medida (misma capa, sin bajar 116 MB):** la ficha REST de ArcGIS
  <https://mapas.mgap.gub.uy/arcgis/rest/services/SNIA_Temas/Suelos/MapServer/1?f=json> respondió
  **200** (62.943 bytes) el 2026-12-24: capa «Grupos CONEAT (1:40.000)», polígonos, EPSG:32721, campos
  `OBJECTID`, `SC`, `Shape`, `Shape.STArea()`, `Shape.STLength()`, `maxRecordCount=2000` (33.560
  polígonos ⇒ ~17 páginas). `copyrightText` vacío: tampoco declara licencia. No se bajaron features.
  Sigue siendo solo `SC`, sin padrón ni índice.

## Go / no-go

**NO-GO** para el objetivo `coneat_padron`: este shapefile **no trae índice CONEAT por padrón** ni
padrón rural, departamento o superficie predial; solo polígonos de grupos de suelos con su código `SC`.
No desbloquea la fila `coneat_padron` de la hoja de ruta (sigue bloqueada por IDE.uy) y no debe
anunciarse como que lo hace.

**NO-GO** también para escribir un lector de este shapefile en esta ronda: 116,8 MB de geometría para
una tabla de atributos de 5 campos sin padrón, con DBF y SHP desincronizados en 44 áreas y una fila
dummy; y si en el futuro se pide «grupo de suelo CONEAT por punto», el servicio ArcGIS REST de
`mapas.mgap.gub.uy` (medido alcanzable) expone la misma capa `SC` sin descargar el archivo completo.
El shapefile queda como respaldo documentado, no como fuente principal.
