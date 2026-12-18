# ARCE: adjudicaciones del año en curso (14/12/2026)

## Por qué

`uydatos.compras` lee el archivo anual del catálogo (`arce-datos-historicos-de-compras`), que se publica
cuando el año termina: el dataset se modificó por última vez el 19/01/2026 y no hay «Compras 2026». En
2025, además, no figuran las intendencias de Durazno, Lavalleja, Maldonado, Rocha y Soriano. Una lista de
leads armada por fuera (590 adjudicaciones de intendencias de 2026) no se podía validar con este paquete.

## Las fuentes

| Qué | URL |
|---|---|
| Publicaciones de adjudicación | `https://www.comprasestatales.gub.uy/consultas/rss/tipo-pub/ADJ[/inciso/N][/tipo-fecha/PUB/rango-fecha/AAAA-MM-DD 00:00:00_AAAA-MM-DD 23:59:59]` |
| Detalle de una compra | `https://www.comprasestatales.gub.uy/consultas/detalle/id/{id}` (`1371708` o `i492735`) |
| Número de cada organismo | `<select name="inciso">` de `https://www.comprasestatales.gub.uy/consultas/` |

`rango-fecha` no está documentado: aparece en los enlaces RSS del propio formulario de consultas.

## Lo medido

| Pedido | Publicaciones | Desde | Hasta |
|---|---|---|---|
| RSS sin inciso ni rango | 1.000 | 09/12/2026 | 12/12/2026 |
| Inciso 88 (Maldonado), sin rango | 13 | 30/11/2026 | 11/12/2026 |
| Inciso 88, rango 01/01 a 14/12/2026 | 68 | 16/01/2026 | 11/12/2026 |
| Inciso 3 (Defensa), mismo rango | **1.000** | 11/08/2026 | 11/12/2026 |

- Mil es el tope de la fuente y no lo avisa.
- `adj_88.xml`, sin rango: sha256 `1615aff8…199d`.
- 60 páginas de detalle, más 7 elegidas a mano, todas leídas por el lector:
  - Estados: «Adjudicada totalmente» (48), «Adjudicada parcialmente» (8), «Declarada sin efecto» (3) y «Todas las ofertas rechazadas» (1). Las dos últimas no traen ítems.
  - Monedas: `$` y `U$S`.
  - Hasta 49 ítems en una página. La paginación es del lado del navegador: ningún bloque `#pagination` trae enlaces.
  - Fechas: «Fecha Resolución» (11 de 60, licitaciones) o «Fecha de Compra» (49 de 60, compras directas).
- Incisos: 74 opciones. Las intendencias van del 80 (Artigas) al 98 (Montevideo); el 79 es «Intendencias Municipales (sin discriminar)».

## Las trampas

1. **Una tarifa no es un contrato.** La licitación 1375153 (vigilancia, Intendencia de Maldonado)
   figura con «Monto Total de la Compra: $ 361,45», que es 1,00 HORA a $ 296,2704 sin impuestos
   (sha256 de la página `899ec347…5e1d`). El lector devuelve la cantidad con su unidad en cada ítem.
2. **Un proveedor extranjero no trae RUT**: «(Empresa Extranjera USA26-4955000)». La primera versión del
   lector rechazaba esas páginas (2 de 60).
3. **El tope de 1.000** del RSS. Sin inciso, son cuatro días.
4. **Mojibake de origen** («tipo ¿H¿»): se conserva.
5. **ARCE responde 403** a un `User-Agent` con la URL del proyecto (ver `arce_llamados`).

## Qué no hace

- No sigue la paginación de ítems: si algún día aparecen enlaces, rechaza la página en vez de leer una sola.
- No suma ítems contra «Monto Total de la Compra»: con variantes y adjudicaciones parciales no tienen por qué cerrar.
