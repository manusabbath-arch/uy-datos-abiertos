# Evidencia de entrega del 9 de diciembre de 2026

**ACCEPT_WITH_LIMITATIONS.** Salud ejecutable para ventas ANCAP, con el resto del manifiesto en
`UNKNOWN`. Respuesta real de las fuentes, garantía editorial de cobertura, plazo de publicación
de ANCAP y autenticidad externa de las copias quedan sin medir. Se probaron los estados de
transporte con respuestas controladas. El seguimiento descrito al final cierra los problemas
de procedencia de BCU e INIA en directorios de destino reutilizados.

## Refs y baseline

| Repo | Ref resuelta | SHA |
|---|---|---|
| uy-datos-abiertos | `origin/main`, `v0.21.4` | `9ce4cc7024279c51f1c23ac0ba7ed1f2c474b843` |
| mcp-uruguay | `origin/main`, `v0.21.0` | `b77bdc05bddfc6c0d16bd4e6fd20839d1f462d4b` |
| investigacion-agentes-verificadores | `origin/main` | `f51fa9043d43cca60f2986b7ad00919447f2120d` |
| investigacion-agentes-verificadores | `origin/exp/04-incident-mining` | `0b012c94bd5b05cb2065c483fe42d04093c0b5dc` |
| Rastro Público | `origin/main` | `90c66ea1c84ee77d064655de23800d203701f418` |
| Rastro Público | Pin de uydatos en `requirements.txt` | `07c8527c92e4d5f4433573ae7c6a1acae603afb9` |
| uydatos candidato | Código y pruebas formateados | `0fab02791d726d08ba5730bdd0bd56603086ba0b` |

Se verificaron las refs anunciadas por remotos y las ramas con cambios pendientes mediante
`git branch -r --no-merged origin/main` y `git log origin/main..REF`. En uydatos, los seis
hallazgos cerrados de RUT/BCU de `exp/uydatafuzz` constan en main mediante `29f304b` y
`88ebd64`. El cambio de longitud de transporte de `fix/red-content-length-truncado` ya está
incorporado por `e2454ff`. MCP mantenía, entre otras, `agente/despliegue-docker` y
`feature/http-transport`. Rastro mantenía `fix/exp05-qartod-lluvia`. Los humos comparan los
puntos de integración publicados por los remotos. Se leyeron `AGENTS.md` de MCP y Rastro y
`docs/sesiones-paralelas.md` de MCP. El chequeo de sesión de MCP aceptó el worktree propio.
En uy-datos-abiertos e investigación no había `AGENTS.md` en los árboles inspeccionados.

| Verificación offline | Baseline | Candidato |
|---|---|---|
| uydatos CPython 3.12 | 660 pasaron, 39 de red excluidas | 702 pasaron, 39 de red excluidas |
| uydatos CPython 3.10 | — | 702 pasaron, 39 de red excluidas |
| MCP procedencia, compras y servidor | 140 pasaron, 1 excluida | 140 pasaron, 1 excluida |
| MCP instalado por stdio | 33 herramientas y sello ANCAP verificado | 33 herramientas y mismo sello |
| Rastro Público, archivo y lectores seleccionados | 185 pasaron con pin 0.17.0 | 185 pasaron con wheel candidato |

Los tests de uydatos detectaron antes del arreglo 21 fallos en el banco focalizado, tres por umbrales
de `desde_json()` y dos por procedencia. Se conservó el test de comportamiento contractual para
reordenamiento de campos de salida en `desde_json()`. El arnés ejecutó seis mutantes y detectó
la pérdida del filtro de valores no finitos, la falta de validación del umbral, el ancho ignorado,
la admisión de claves vacías, la inclusión errónea del valor igual al umbral y el desborde del delta.
El catálogo liga cada incidente con el contrato, la entrada sintética, el comando y lo que
el caso deja abierto.

## Cambio contractual

- `comparar()` mantiene rechazo de reordenamientos y el conteo `sin_clave` de filas con alguna
  parte vacía. `revisadas()` rechaza claves de fila vacías o repetidas tras normalizar espacios.
  Ambos rechazan una clave solicitada ambigua y un CSV malformado con `RevisionInvalida`.
  Los no finitos de pares comunes se cuentan en `no_numericas`. Un delta desbordado se rechaza.
- `desde_json()` conserva la semántica de conjunto de campos normalizados descrita en el informe
  del 19/10 y el formato vigente. Los umbrales inválidos se rechazan antes de la comparación.
- `verificar` conserva la forma JSON y las familias de error. INA deja `serie_79.csv` al usar
  `--destino` y sella ese cuerpo. URSEA sella el archivo PPI efectivamente leído. Los SHA históricos
  para estos dos casos no son comparables con el sello corregido como si ambos cubrieran los mismos bytes.
- Los errores públicos de transporte conservan `OSError`. La causa encadenada distingue cuerpo
  incompleto de acceso fallido. El nuevo módulo usa biblioteca estándar y APIs de uydatos.
  `__version__` sigue en 0.21.4 para la verificación local previa a cualquier release.

## Comandos de contraste entre consumidores

En el worktree de MCP, preparar con `uv sync --locked --extra test`. En el de Rastro, preparar con
`uv venv` y `uv pip install -r requirements.txt -r requirements-dev.txt`. Ejecutar cada contraste
primero con sus dependencias declaradas y, luego, instalar el wheel candidato en el mismo entorno
aislado con `uv pip install --reinstall --no-deps RUTA_AL_WHEEL`.

```bash
# MCP
.venv/bin/pytest -q tests/test_contrato_procedencia.py tests/test_procedencia_memos.py tests/test_compras.py tests/test_servidor.py
uv build --wheel --out-dir /workspace/scratch/mcp-wheel
uv pip install --reinstall --no-deps /workspace/scratch/mcp-wheel/mcp_uruguay-0.21.0-py3-none-any.whl
.venv/bin/python /workspace/uydatos-confiabilidad/tests/reproductores/humo_mcp_uydatos.py "$PWD/.venv/bin/mcp-uruguay"

# Rastro Público
.venv/bin/pytest -q pruebas/test_rastro.py pruebas/test_clima_inia.py pruebas/test_hidrometria.py pruebas/test_ose.py
```

## Diff y rollback

`git diff 9ce4cc7024279c51f1c23ac0ba7ed1f2c474b843..HEAD` en la rama
`hardening-confiabilidad` muestra la entrega. La línea base permanece disponible en el checkout
original y se puede reconstruir en un worktree nuevo con
`git worktree add --detach ../uydatos-baseline 9ce4cc7024279c51f1c23ac0ba7ed1f2c474b843`.
Para un entorno que haya instalado el candidato, reinstalar la distribución original fijada por el
consumidor. `uv sync --locked --reinstall-package uydatos` restaura el pin de MCP. La instalación
de Rastro se restaura con `uv pip install --reinstall-package uydatos -r requirements.txt`.
Los commits se mantuvieron locales en el worktree de esta entrega.

## Seguimiento de procedencia y dominio

La segunda tanda parte de `11d0d7507178eacf933ef1065b43bcf72424169d`. Sus regresiones
reprodujeron cuatro cantidades no finitas aceptadas en ventas ANCAP, la incorporación de un mes
ajeno al verificar BCU y un rechazo espurio de INIA causado por un año residual.

- BCU verifica el XML del último mes cerrado. Reutiliza ese archivo si ya está en el destino.
- INIA verifica el conjunto de CSV devuelto por la descarga vigente. Un año residual queda fuera
  de la lectura y del sello. Las comprobaciones de huecos y duplicados se aplican al conjunto vigente.
- Ambos adaptadores copian la selección a un directorio temporal privado y operan sobre esa copia
  para leer y sellar. Conservan el formato del informe y el algoritmo histórico de sellado por
  conjunto. Los informes anteriores que incluyeron archivos adicionales pueden tener otras huellas
  y otros conteos. El sello acredita los bytes de la copia procesada y no una instantánea
  transaccional de toda una publicación remota.
- `ancap_ventas.leer()` rechaza NaN, infinitos y números desbordados con `AncapVentasInvalido`
  que identifica la fila. Las cantidades vacías siguen siendo nulas y las correcciones negativas
  se aceptan. El control de dominio del informe usa ese mismo contrato.

```bash
uv run --offline --locked --extra test --extra hojas pytest -q
uv run --offline --locked --extra test pytest -q tests/test_verificar.py -k 'sella_solo or reemplaza_el_original'
uv run --offline --locked --extra test pytest -q tests/test_ancap_ventas.py -k 'no_finita or vacia or negativos'
```

Para revertir solo este seguimiento, partir del SHA anterior en otro worktree o revertir el
commit de seguimiento en la rama que lo haya incorporado.
