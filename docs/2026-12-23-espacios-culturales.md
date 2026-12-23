# Espacios culturales de Montevideo: medición del 23/12/2026

Medido para sumar `espacios_culturales` al manifiesto (#127). El lector existía desde el 10/12/2026, pero ningún
control lo miraba.

## La fuente

- Dataset `intendencia-montevideo-espacios-culturales` del catálogo nacional, recurso CSV «Espacios Culturales».
  El original está en el catálogo de la Intendencia: https://ckan.montevideo.gub.uy/dataset/espacios-culturales
- Recurso modificado el 8/12/2026. El dataset trae además un TXT que solo explica las columnas.
- Cada cuánto cambia: sin medir.

## El archivo

| Qué | Medido |
|---|---|
| Tamaño | 47.063 bytes; dos descargas seguidas, idénticas |
| sha256 | `b3de2ea3c9a73b428139671697f1a62430cdb2c297e378fb2236c007018454c3` |
| Formato | UTF-8 sin BOM, delimitador `,`, CRLF |
| Filas | 249, todas de 11 columnas |
| Tipos | Espacio descentralizado 183, Biblioteca 16, Escenarios populares carnaval 16, Museo 12, Teatro 9, Parque 5, Otro 5, Complejo cultural 3 |
| Coordenadas | ninguna vacía ni fuera de Montevideo |
| Vacíos | Información 193, Web 179, Correo 155, Teléfono 84 |
| Filas repetidas | ninguna |

## Las trampas

- 183 de las 249 filas son «espacios descentralizados»: «el más cercano» sin filtrar por tipo casi nunca es una
  biblioteca o un museo.
- No hay agenda ni horarios: dice dónde está cada espacio, no qué pasa hoy.

## La licencia

No está declarada en ninguno de los dos catálogos. La ficha de la Intendencia dice «No se ha provisto de una
licencia» y su API devuelve `license_id` vacío. De los 159 datasets de la Intendencia, 136 declaran `dag-uy`, 2
`other-open` y 21 ninguna.

En `docs/licencias.json` queda en `null`. No se le atribuye la licencia de los otros datasets. Si la Intendencia la
completa, el control semanal lo informa como un cambio.
