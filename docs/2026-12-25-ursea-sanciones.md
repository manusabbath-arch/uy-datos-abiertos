# Sanciones de URSEA: medición (2026-12-25)

Lector `ursea_sanciones`, dataset `ursea-ursea_basesanciones2019` del catálogo nacional. Medido el
2026-12-25 sobre el recurso CSV que devuelve `package_show`.

## Lo medido

- El dataset publica cuatro recursos con el nombre «Registro de sanciones» (XLSX, CSV, XML y JSON de
  metadatos), todos modificados el 2026-12-24. El lector elige el único recurso con `formato ==
  "CSV"`; no usa nombre ni URL fija.
- URL del CSV:
  `registro-de-sanciones-marzo-2025.csv`. El nombre dice marzo de 2025, pero el archivo se actualiza
  en el lugar y ya trae resoluciones hasta el **2026-12-21**.
- **285.680 bytes**, sha256
  `301de4b0c3dd50786e4c9e84452232b7c5251ea892155ca2f15132bd92e2822f`, **2.685 filas de datos**
  (2.686 líneas), UTF-8 sin BOM, coma, LF, 8 columnas en todas las filas.
- Encabezado crudo: `Fecha,Empresa,Resolucion,Sancion aplicada,Importe ,Moneda ,Sector,Motivo`.
  `Importe ` y `Moneda ` traen espacio final.

## Trampas

- **4 fechas ilegibles**: fila 1249 vacía (`229/023`), `25/07/0202` (`400/023`), `10/10/0023`
  (`553/023`) y `39-04-2026` (`153/026`). El lector las deja en `fecha = None` con `fecha_cruda`.
- **`Moneda`**: `Unidades Indexadas` 1.620, `Unidades Idexadas` 29 (typo), `-` 1.021 (centinela en
  apercibimientos con importe 0), `UBT` 11, vacío 3 y `Dólares Norteamericanos` 1. El `-` y el vacío
  quedan en `None`, con el crudo al lado.
- **`Sector`**: `Combustibles líquidos` 1.678, `Combustibles Líquidos` 10, `Combustiles líquidos` 5
  (typo), `Generadores de Vapor` 417, `Energía Eléctrica` 287, `Electricidad` 115 (desde 2025),
  `Eficiencia Energética` 161, vacío 7, `Agua y Saneamiento` 4 e `Institucional` 1.
- **`Sancion aplicada`**: `Apercibimiento` 988, `Multa` 845, `Monetaria` 811, `UBT` 8, `Observación`
  6 y variantes con espacios o mayúsculas distintas en `/sin efecto` y `/modificación de sanción`.
- **Importes**: enteros de 0 a 2.315.539; 1 fila con `Importe` vacío (`405/024`, `Monetaria`), 0 no
  numéricos. **9 filas duplicadas** exactas, conservadas.

## Línea de base

`docs/fuentes.json`: 2.685 filas, 285.680 bytes, sha256 `301de4b0…e2822f`. Licencia `odc-uy` del
dataset, registrada en `docs/licencias.json`.
