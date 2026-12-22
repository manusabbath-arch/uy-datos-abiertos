# Funcionariado de la Intendencia de Montevideo: medición (2026-12-21)

Lector: `uydatos.funcionariado_im`. Dataset `intendencia-montevideo-datos-funcionariado`
(`29c1de45-57c9-4ecf-ad12-c53fd107217a`) del catálogo nacional, publicado en
`ckan-data.montevideo.gub.uy`. El detalle de cada hallazgo está en el docstring del módulo; acá queda
lo medido.

## Archivos de 2026

| tabla | bytes | filas | sha256 |
|---|---|---|---|
| Datos demográficos del funcionariado - 2026 | 6.726 | 198 | `c8ce3bf9df4e48d97ab6272fbd61c0b4804facc9df24f35dffa09d36271148ed` |
| Datos sobre los vínculos laborales del funcionariado - 2026 | 301.581 | 3.817 | `2aaae60c08936a340a26ff8f2423131b822bb8a06026711d505a11f636e7678a` |
| Metadatos funcionariado.txt | 1.336 | — | `96b6ecb42ed49e8b747f4a228c47959ecc558457f7a2c21b55d65cdfb3814ac1` |

UTF-8 sin BOM, coma, LF. El catálogo modificó los recursos el 2026-12-20. 2025 tiene el mismo
esquema: 202 filas demográficas y 3.797 de vínculos, también de enero a noviembre.

## Resultados medidos

- Demográficos 2026: 2 sexos, 9 franjas etarias, 11 meses de 2026-01 a 2026-11 (18 filas por mes),
  `cant_func` de 4 a 1.378.
- Vínculos 2026: 23 dependencias, 23 escalafones, 7 regímenes, 11 meses de 2026-01 a 2026-11
  (340 a 356 filas por mes), `cant_func` de 1 a 1.019.
- **Los totales de las dos tablas no coinciden**: en 2026-01, demográficos suma 7.977 y vínculos
  7.998 (21 más); en 2026-11, 7.894 contra 7.914 (20 más). Se leen por separado y no se fuerzan.
- `cod_dependencia` se devuelve como texto: conserva ceros a la izquierda y no se confunde con
  `cant_func`. El mapeo código -> nombre es uno a uno en 2026.
- Una combinación ausente no se completa con 0: la fuente publica solo las combinaciones existentes.
- Los recursos se descubren por nombre y año; un año nuevo entra solo, y un par incompleto o un
  recurso repetido se rechaza. No hay UUID fijos.
- No hay PII: son tablas agregadas por sexo/franja y por dependencia/escalafón/régimen.

## Verificación

- 54 tests sin red y 1 `red` contra el catálogo real.
- Fixtures reales: demográficos 2026 completo (198 filas) y un recorte de vínculos 2026 (68 filas)
  que conserva las 23 dependencias, 23 escalafones, 7 regímenes y los 11 meses.
