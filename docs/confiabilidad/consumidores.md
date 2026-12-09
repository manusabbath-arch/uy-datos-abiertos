# Propuesta del recurso MCP `uru://confiabilidad`

**Estado propuesto.** El productor escribe el informe completo en un destino administrado,
validándolo antes de un reemplazo atómico. El servidor lee únicamente un archivo local fijo
configurado por quien opera la instancia. Registrar un recurso de solo lectura con tipo
`application/json`. La lectura valida versión y digest con `uydatos.confiabilidad.validar()` y
exige que `medido_en` sea una fecha ISO 8601 con zona horaria. El cliente recibe el informe intacto
dentro de un sobre con estos datos.

- `servido_en` en UTC y `antiguedad_segundos` como diferencia entre el reloj del servidor y
  `medido_en`. La edad del informe no sustituye la frescura de la fuente.
- `estado_artefacto` con `disponible`, `ausente`, `invalido` o `fecha_futura`. Si falta evidencia o
  la fecha es futura, devolver edad nula y un motivo estable. Para un archivo no válido se omite
  el informe.
- `vencimiento` nulo mientras no haya un presupuesto de antigüedad configurado por el operador.
  Si se configura, exponer el umbral y señalar que se excedió manteniendo la evidencia fechada.

La operación `resources/read` lee una vez, valida esos bytes y responde sobre ese objeto. Usar
el SHA del informe como identificador de contenido. Un límite de tamaño debe definirse en función
del despliegue. Pruebas propuestas en stdio para archivo presente, tampering, fecha futura, ausencia,
informe viejo y un transporte de red que falle el test si se intenta usar. La generación y
cualquier acceso al catálogo quedan fuera del proceso MCP.

## Compatibilidad de consumidores

| Consumidor | Contrato observado | Resultado y límite |
|---|---|---|
| MCP 0.21.0 | Procedencia es una lista plana de bloques, una entrada por copia leída cuando hay archivo. Usa `procedencia.sha256` para las copias. Compras consume la fecha de adjudicación de uydatos 0.21.4. | Pruebas dirigidas de procedencia, servidor y compras, más stdio instalado con una copia ANCAP sintética. El recurso propuesto requiere implementar `resources/read` en el repo MCP. |
| Rastro Público | Fija uydatos 0.17.0 por SHA. Usa contratos de INA, INIA, CTM y OSE, y separa edad de fuente de hora de armado de la página. | Pruebas de archivo y lectores con su pin y con reemplazo local del wheel. El pin real y la semántica del semáforo siguen intactos. |
| investigación-agentes-verificadores | Evidencia y casos de desarrollo se pueden intercambiar como artefactos. | Proponer ingerir el catálogo v1 de desarrollo. Los futuros casos reservados se seleccionan y custodian por separado antes de ejecutar detectores. |

## Backlog priorizado

1. **P1 uydatos.** Cerrar la evidencia de BCU e INIA en el verificador histórico cuando se reutiliza
   un directorio explícito. Sus sellos de conjunto todavía pueden incluir archivos ajenos; la
   selección del mes de BCU también merece una prueba con copias anteriores presentes.
2. **P1 uydatos.** Acordar plazos de publicación por recurso cuando haya fuente documental. Ampliar
   a INIA e INA con perfiles específicos, dejando trazados el período pedido, el período recibido
   y la última carga. Evaluar finitud en el propio lector ANCAP ventas en una tanda independiente.
3. **P2 MCP.** Prototipar el recurso offline con estados del artefacto y pruebas de antigüedad.
   Adoptar una política explícita de distribución de informes y verificación de autenticidad.
4. **P2 Rastro Público.** Evaluar migración del pin en una rama propia con pruebas de archivo y
   reconstrucción por fecha. Considerar metadatos de salud para diagnóstico, fuera del semáforo.
5. **P2 investigación.** Prerregistrar el conjunto reservado y su protocolo de abstención antes
   de ejecutar detectores. Mantener el catálogo visible destinado a desarrollo.
