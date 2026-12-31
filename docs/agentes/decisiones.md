# Cómo se decide

[`principios.md`](../principios.md) es la ley del paquete. Esta página no la repite: dice cómo
elegir cuando hay dos caminos. Si chocan, valen los principios.

1. **Se rechaza antes que dejar un número.** Un camino que produce una serie creíble pero falsa
   no se elige, aunque el otro sea un error. El motivo medido de cada trampa está en
   [`fallos.md`](../fallos.md).
2. **La segunda corrección igual no es otro párrafo.** Pasa a un test sin red, a una fila de
   [`fallos.json`](../fallos.json), o a un motivo en `PENDIENTES`. Un aviso en el chat no cuenta.
3. **El commit no publica.** Publica el GitHub Release (`.github/workflows/publicar.yml`). La
   versión del paquete, el `CHANGELOG.md` y el pin de `mcp-uruguay` no se tocan salvo que la
   tarea lo pida. Push, merge y publicación los decide una persona
   ([`AGENTS.md`](../../AGENTS.md)).
4. **Este repo no es el servidor MCP.** Que un lector esté acá no lo pone en el endpoint
   público. Eso se decide en `mcp-uruguay`.
5. **Lo que el paquete se niega a hacer, un agente tampoco.** Rellenar huecos, convertir un
   índice en inflación, inventar unidades o versionar datos personales está en
   [`principios.md`](../principios.md), secciones 7 y 8.

[← Para agentes](../../AGENTS.md)
