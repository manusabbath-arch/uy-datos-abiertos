# Para agentes que trabajan en `uydatos`

Este archivo enlaza; las reglas viven en los documentos de abajo. Si algo de acá los contradice, valen ellos.

## Antes de tocar nada

- [`CONTRIBUTING.md`](CONTRIBUTING.md): comandos, reglas del paquete, nombres y commits.
- [`docs/plantilla-lector.md`](docs/plantilla-lector.md): para un lector nuevo, o la skill `nuevo-lector`.
- [`docs/principios.md`](docs/principios.md): el motivo medido de cada regla.
- [`docs/README.md`](docs/README.md): mediciones y planes. Un plan puede estar hecho: comprobalo en el código.

## Constitución

Tres páginas para juzgar. No reemplazan a `docs/principios.md`: si chocan, valen los principios.

- [`docs/agentes/decisiones.md`](docs/agentes/decisiones.md): cómo se elige entre dos caminos.
- [`docs/agentes/objetivos.md`](docs/agentes/objetivos.md): cuándo el paquete y cada parte están hechos.
- [`docs/agentes/evidencia.md`](docs/agentes/evidencia.md): qué salida cuenta como verificado.

## Lo que no se negocia

Rechazar en vez de arreglar, vacío es nulo, sin dependencias en el paquete base y toda salida a la red por
`uydatos.red`. El detalle está en [las reglas del paquete](CONTRIBUTING.md#las-reglas-del-paquete).

## Trabajo en bucle

Cuando se repite arreglar, probar y arreglar sin nadie mirando:

1. La meta es «tests en verde **y** ningún test borrado, salteado o debilitado».
2. Quien escribe el cambio no lo aprueba.
3. Tres intentos sobre la misma falla; después se para y se informa qué se probó.
4. Las dudas se resuelven antes de arrancar.

## Decide una persona

Push, merge y publicación de una versión.
