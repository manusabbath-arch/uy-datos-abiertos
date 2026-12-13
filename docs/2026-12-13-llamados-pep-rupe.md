# Llamados de ARCE, lista PEP y RUPE

Medido el 13/12/2026, hora de Montevideo.

| Fuente | Medición |
|---|---|
| `comprasestatales.gub.uy/consultas/rss` | 711 llamados, 678.478 bytes, UTF-8, todos con plazo; cierres del 14/12/2026 al 18/03/2027; inciso 3: 74; inciso inexistente: RSS válido y vacío; inciso no numérico: HTML |
| `senaclaft-personas_expuestas_politicamente` (CSV) | 5.595 filas; `CI` en solo dígitos (5.573 de 8, 22 de 7); con puntos y guion el filtro da 0 filas |
| RUPE, recurso de noviembre de 2026 | 118.749 filas; `identificacion_prov` de 12 dígitos (RUT) o de 8; los del exterior traen letras |

ARCE responde 403 a `User-Agent: uydatos/x (+https://…)`, también con el prefijo `Mozilla/5.0 (compatible; …)`,
y 200 a `uydatos/x`. El lector manda el nombre y la versión.

Ningún fixture ni documento del repo trae datos de personas: los tests calculan sus números al vuelo.
