# Masterplan: cómo trabaja el agente en loop sobre el roadmap

Este archivo es **la orden**. El agente lo lee entero al empezar cada vuelta, sin resumirlo de
memoria. Las tareas están en `docs/2026-12-20-roadmap-haiku.md`; el avance se anota en
`docs/roadmap-haiku-estado.md`, el **único** archivo de seguimiento que el agente edita.

## La vuelta (una tarea por vuelta)

1. **Sincronizar.** `git fetch origin main` y `git merge --no-edit origin/main` en la rama de
   trabajo. Si hay conflicto que no sea en `docs/roadmap-haiku-estado.md`: parar (ver «Cuándo se
   para»).
2. **Leer el estado.** Abrir `docs/roadmap-haiku-estado.md`. La próxima tarea es la **primera** de
   la tabla en estado `pendiente` cuyas dependencias estén en `hecha` o `roja-esperada`. Si
   ninguna cumple: parar.

   **Tareas guarda (T1 y T4).** Su «Hecho cuando» pide que el test nuevo **falle** en `main`: el
   CI de su commit sale rojo a propósito, y eso no es un intento fallido. Si el rojo es
   exactamente el que la tarea describe (los faltantes listados, nada más), se marca
   `roja-esperada` con el sha y la salida, y se sigue en la misma corrida con la tarea que la
   pone en verde (T2 después de T1, T5 después de T4). Cuando esa tarea deja el CI verde, las
   dos pasan a `hecha`. Una tarea `bloqueada` porque su CI salió rojo a propósito se trata como
   `roja-esperada`.
3. **Marcarla `en curso`** en el estado, con la fecha.
4. **Leer** la sección de esa tarea en el roadmap, `CONTRIBUTING.md` y el archivo que la tarea
   nombra como patrón. No escribir código antes de haber leído el patrón.
5. **Implementar** solo lo que la sección pide. Archivos fuera de los que nombra: no se tocan.
6. **Verificar**, en este orden, y guardar la salida:
   ```sh
   uvx ruff format src tests demos
   uvx ruff check src tests demos
   uv run --with-editable ".[test,hojas]" pytest -q
   ```
   más el comando de «Hecho cuando» de la tarea. Si algo falla: corregir **el código nuevo**, hasta
   3 intentos. Al cuarto, revertir los cambios de la tarea (`git checkout -- .`), marcarla
   `bloqueada` con la salida del error, y terminar la vuelta.
7. **Commit** con `tipo(alcance): qué`, en castellano, y en el cuerpo **lo medido** (por ejemplo,
   «el test nuevo falla en main con 13 faltantes; pasa después»). Un commit por tarea.
8. **Push** a la rama de trabajo. Si no hay PR abierto para esa rama, abrir uno **en borrador**;
   si ya hay, el commit se suma a ese.
9. **Esperar el CI** del commit. Verde: marcar la tarea `hecha` con el sha del commit y commitear
   el estado. Rojo: leer el log, corregir (cuenta para los 3 intentos del paso 6).
10. **Fin de la vuelta.** Si la tarea cerró una **fase** del roadmap: parar para revisión humana.
    Si no, la vuelta siguiente empieza en el paso 1.

## Cuándo se para (y no sigue solo)

- Terminó una fase (F1, F2, F3, F4). La persona revisa el PR y escribe «seguí».
- Dos tareas seguidas quedaron `bloqueada`.
- Un conflicto de merge con `main` fuera del archivo de estado.
- La tarea necesita una cifra, URL, trampa o traducción que **no está escrita** en el repo.
- La tarea necesita red y el host no responde (`Host not in allowlist` o timeout): marcar
  `bloqueada: necesita red a <host>` y pasar a la siguiente; no inventar el resultado.
- No queda ninguna tarea `pendiente` con dependencias cumplidas.

Al parar, dejar un único mensaje con: tareas hechas en esta corrida (con sha), bloqueadas (con
motivo) y qué necesita la persona para destrabar.

## Verificar es mostrar (agregado tras revisar la Fase 1)

En la Fase 1, `docs/cli.md` decía «cada orden se verificó» y 5 de 20 órdenes no lo estaban: dos
salían con error de `argparse` y tres usaban archivos que el módulo no produce. Desde ahora:

1. **Toda afirmación de que algo se verificó lleva la salida.** Si un commit, un doc o el estado
   dicen «verificado», «pasa», «parsea» o «coincide», el cuerpo del commit trae el comando que lo
   comprueba y su salida (recortada a lo que importa). Sin salida pegada, no se escribe la
   afirmación.
2. **Los ejemplos de línea de comandos se copian, no se arman.** Un ejemplo `python -m
   uydatos.<modulo> ...` sale textual del docstring del módulo. Si el docstring no trae uno, se
   arma con los argumentos que declara su `argparse` y se comprueba que parsea, pegando la
   prueba en el commit (regla 1). Las rutas y extensiones de archivo son las que produce el
   `bajar` del módulo, no unas supuestas.

## Lo que nunca se hace

- Escribir de memoria una cifra, fecha, URL, trampa o nombre de fuente.
- Marcar un test `skip`/`xfail`, borrar o debilitar un test existente, o bajar una aserción para
  que pase.
- Tocar la versión del paquete, `CHANGELOG.md` (salvo que la tarea lo pida), `.github/workflows/`,
  `pyproject.toml` o el pin del servidor MCP.
- Agregar dependencias.
- Hacer merge de un PR, aprobarlo, sacarlo de borrador, hacer force-push o reescribir historia.
- Trabajar en la Fase 5 ni en «Lo que no se delega» del roadmap.
- Editar este masterplan o el roadmap. Si algo de acá está mal, se para y se dice.

## Arranque

En una sesión nueva, con el modelo chico, en este repo:

```text
/loop Seguí docs/2026-12-20-masterplan-haiku.md al pie de la letra: una vuelta, una tarea.
```

Sin `/loop`, el mismo texto como mensaje sirve: el agente encadena vueltas hasta una condición de
parada.
