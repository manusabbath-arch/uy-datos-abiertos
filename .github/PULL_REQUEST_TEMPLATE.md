<!--
Un PR que cambia un lector se revisa contra estas reglas (ver CONTRIBUTING.md):

1. El lector rechaza en vez de arreglar: el motivo está escrito.
2. Un vacío es nulo, nunca cero.
3. Toda cifra se puede citar (archivo, fecha, sha256): `uydatos.procedencia`.
4. La red sale solo por `uydatos.red`.
5. Una dependencia nueva entra como extra opcional.
6. Los números van medidos con su fecha, no re-tipeados de memoria.

Si el cambio toca la versión del paquete, mirá antes el CHANGELOG.md y el pin del servidor MCP.
-->

## Qué cambia

<!-- una frase -->

## Qué se midió

<!-- el antes/después medido, con la fecha de la medición -->

## Pruebas

<!-- `pytest -q` (y `pytest -m red` si tocó la fuente real), con el conteo -->

## Referencias

<!-- el issue que cierra (ej. Closes #72) y el doc de medición si lo hay -->
