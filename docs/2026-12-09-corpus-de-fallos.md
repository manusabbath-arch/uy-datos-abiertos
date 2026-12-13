# Corpus de fallos: once defectos reproducibles de datos públicos

Medido el 2026-12-09. El corpus vive en [`fallos.json`](fallos.json) y esta página explica qué es,
cómo se reproduce y qué no prueba.

## Qué es

Una colección de fallos de datos que **no dan error** y producen una respuesta creíble pero falsa:
la fuente contesta con un texto de error y el archivo parece un mes sin dato, la unidad y el valor
vienen invertidos, un `nan` se parsea como número y se come una revisión, un archivo llega cortado y
se publica igual.

Cada caso declara la categoría, el lector, el origen (cuándo se midió), la entrada que lo provoca, el
contrato que el lector promete, lo que se observa, el test que lo reproduce, el comando para correrlo
y lo que el caso **no** prueba.

No es un benchmark de fuentes, ni una auditoría de los organismos, ni un paquete de evidencia
completo: no incluye manifiesto de bytes, hashes ni permisos. Es la mitad barata y verificable: qué
falla, cómo se reproduce y qué se decidió hacer.

## Cómo se reproduce

Cada caso corre solo, sin red, porque el archivo roto se arma con `tmp_path` dentro del test:

```
pytest -q tests/test_revisiones.py::test_revisadas_no_pierde_el_cambio_de_nan_a_un_numero
pytest -q tests/test_trampas.py -k "inumet and servidor"
```

El campo `comando` de cada caso es el que se corrió. Medido el 2026-12-09: **los once comandos
pasan, uno por caso**, con la suite sin red. Un caso que necesita más de un test declara los otros
en `tambien`, y la guarda verifica que existan igual que el principal.

`tests/test_corpus_fallos.py` es la guarda del corpus: comprueba que cada caso tenga los campos, que
la categoría esté declarada, que el lector exista en el manifiesto y que el test al que apunta siga
existiendo con ese nombre. Si se renombra una trampa o se borra un test, la suite falla en vez de
dejar un documento desactualizado.

## Los once casos

| Caso | Categoría | Qué protege |
|---|---|---|
| `inumet-fila-de-error` | respuesta de error que parece ausencia | una fila con `please try again later.` en `estacion_id` se saltea y se cuenta, no se lee como observación |
| `bcu-respuesta-mala` | respuesta de error que parece ausencia | un XML con `status=2` en el cuerpo no se lee como un mes sin cotización |
| `ancap-unidad-invertida` | unidad invertida | un archivo con `Valor` y `Unidad` cambiados se rechaza en vez de leer 58,68 litros |
| `revisiones-nan` | dato no finito | un cambio de `nan` a un número se cuenta en `no_numericas` y no desaparece de los dos conteos |
| `red-cuerpo-corto` | archivo truncado | una respuesta más corta que su `Content-Length` se reintenta y no se publica el archivo cortado |
| `revisiones-clave-repetida` | clave duplicada | con dos filas para la misma clave no se elige una: se rechaza con el archivo y la fila |
| `compras-llamados-y-anulaciones` | semántica incompatible | llamados y anulaciones no suman como gasto |
| `compras-unidad-mezclada` | unidad mezclada | el precio de referencia agrupa por catálogo, unidad y moneda, y no compara una caja con una unidad |
| `ose-separador-decimal` | separación decimal | una columna con coma y punto se lee por fila y el formato se informa (`punto_decimal`) |
| `mides-codificacion` | codificación | un UTF-8 leído como cp1252 renombraría `año` a `aÃ±o`; el encabezado lo detecta y rechaza |
| `revisiones-orden-columnas` | orden de columnas | el mismo juego de columnas en otro orden es un cambio de forma, no un informe sano |

## Reglas para agregar un caso

1. **La categoría ya existe o se agrega con su definición** en `categorias` de `fallos.json`. La
   lista es cerrada a propósito: sin dos casos de la misma clase no hay corpus, hay anécdotas.
2. **Hay un test que lo reproduce sin red**, y el test falla si se revierte el arreglo. Un caso sin
   test no entra: es una advertencia, no un fallo.
3. **El campo `limitaciones` no se deja vacío.** Un caso que dice qué no cubre sirve para decidir;
   uno que no lo dice se lee como una garantía.
4. **Se escribe la fecha del origen**, no la de hoy: el corpus registra cuándo se midió el defecto.

## Qué no cubre

- **Frecuencia en producción.** Los once casos son sintéticos y reproducen la trampa; no dicen
  cuántas filas reales se pierden ni con qué cadencia aparece.
- **Fuentes caídas y errores de red** como clase aparte: acá se cubre el cuerpo corto, no el
  timeout, el 403 ni el certificado roto.
- **Evidencia portable.** No hay manifiesto, hashes, permisos ni originales: eso es el paquete de
  evidencia que el corpus todavía no arma.
- **Comparación entre lectores o entre modelos.** El corpus mide contratos del paquete, no tasas de
  acierto de agentes ni de otras implementaciones.
