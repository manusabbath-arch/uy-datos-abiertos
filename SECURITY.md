# Seguridad

## Qué versión recibe arreglos

Solo la última versión publicada en PyPI. `uydatos` no mantiene ramas viejas.

## Cómo avisar de una vulnerabilidad

En privado, por el aviso de seguridad de GitHub: pestaña **Security** del repositorio, botón
**Report a vulnerability**. No abras un issue público: queda a la vista antes de que haya arreglo.

Contá qué versión usás, qué hiciste y qué pasó. Si tenés un caso mínimo que lo reproduce, mejor.

## Qué cuenta como vulnerabilidad en este paquete

- Un lector que ejecuta o escribe algo fuera de lo que se le pidió a partir del contenido de una fuente
  (una ruta, un nombre de archivo dentro de un ZIP, una URL).
- Una salida a la red que no pase por `uydatos.red`.
- Un secreto o un dato personal que haya quedado en el repositorio o en un paquete publicado.

Un número mal leído no es una vulnerabilidad: es un error del lector y va por un issue común.

## Cómo se publica

- La publicación en PyPI sale de `.github/workflows/publicar.yml`, por *trusted publishing*: no hay
  tokens guardados en el repositorio.
- El job que publica no corre código del repositorio: baja lo que construyó otro job sin credenciales.
- Cada archivo publicado lleva una atestación PEP 740, que dice de qué workflow y de qué commit salió.
- Las acciones de GitHub están fijadas por SHA.
