# Onboarding medido: de cero al primer número, sin ayuda

Medido el 2026-12-09 en Windows, con Python 3.13. El protocolo fue el de un tercero que solo tiene
el paquete: un entorno vacío, `pip install uydatos` y el primer ejemplo del README, sin leer el
código ni los tests. **No es un tercero real**: quien midió conoce el paquete y eso acorta la
búsqueda. Vale como piso y como lista de tropiezos, no como prueba de adopción.

## Resultado

| Paso | Tiempo | Salida |
|---|---|---|
| Crear el entorno (`python -m venv`) | 35,4 s | — |
| `pip install uydatos` | 11,4 s | una sola dependencia: ninguna |
| Primer ejemplo del README (UI del BCU, 21 meses) | 5,5 s | `{'2025-01': 1075.0117921952253}` |
| **De cero al primer número** | **52,3 s** | 21 archivos XML en `datos/bcu` |

La meta del plan era el primer resultado sin ayuda en menos de 15 minutos. Se cumple con margen en
el camino base, en una máquina con red y sin proxy.

El segundo camino, la línea de comandos del README, también funcionó: `python -m uydatos.bcu bajar
datos/bcu2225 2225 2026-01 2026-09` bajó 9 archivos en 2,9 s y `serie` respondió en 1,1 s. `python -m
uydatos` lista los 35 lectores sin salir a la red.

## Tropiezos

1. **`python` no está en el PATH de esta máquina** (el alias de la Microsoft Store lo intercepta) y
   no hay launcher `py`. Es del entorno, no del paquete, pero es lo primero que encuentra alguien en
   Windows y el README no dice nada. Un renglón con `py -3 -m venv .venv` o el enlace a Python lo
   cubre.
2. **`uv` puede resolver contra un índice cacheado** y no ver un release recién subido: con `uv pip
   install uydatos` después de publicar la 0.22.1 instaló la 0.22.0 hasta usar `--no-cache`. Quien
   instala justo después de un release puede ver la versión anterior sin ningún aviso. No es
   accionable desde el paquete, pero sí desde la Release (nota de «recién publicado, puede tardar
   unos minutos»).
3. **La salida de `python -m uydatos.bcu serie` no trae encabezado**: `2026-09;40.207455;22` obliga a
   adivinar que la última columna es la cantidad de lecturas. Un encabezado de una línea lo resuelve.
4. **El demo económico necesita el extra `hojas`**, y eso solo está escrito en `demos/README.md`. Un
   lector del README del paquete que quiera reajustar por IPC se topa con el mensaje del lector
   («pip install uydatos[hojas]»), que al menos dice qué hacer.
5. **`pip` avisa de una versión nueva de sí mismo** en la instalación limpia. Ruido menor, no
   confunde.

## Lo que no se midió

- **Un tercero de verdad.** No hubo observación de alguien que no conozca el paquete ni test con
  usuarios reales. La meta de 15 minutos debería reconfirmarse con una persona ajena.
- **Otras plataformas y redes.** Solo Windows, Python 3.13 y la red de esta máquina; sin proxy, sin
  firewall corporativo.
- **La instalación desde cero con `pip` de un sistema viejo.** El paquete pide Python 3.10 o
  posterior y no se probó contra un pip antiguo.
- **El camino de los demos desde PyPI**: los demos no entran en el wheel, así que un tercero los
  corre clonando el repositorio, no instalando el paquete.

## Qué cambia la decisión

El cuello de botella no es instalar. Es **qué preguntar**: el paquete no trae un recorrido guiado y
los demos viven en el repositorio. Para el siguiente tramo, el canal con más retorno es el registro
MCP y una guía de tres preguntas, no más lectores.
