---
name: nuevo-lector
description: "Trigger: nuevo lector, agregar fuente, leer un dataset, migrar lector al registro. Escribe un lector estricto de uydatos midiendo la fuente real antes de codificar."
license: MIT
metadata:
  author: "manusabbath-arch"
  version: "1.0"
---

## Activation Contract

Cargar al crear un módulo lector en `src/uydatos/`, al sumar una fuente de datos, o al migrar un
lector existente de las tablas centrales al registro.

## Hard Rules

- Leer `docs/plantilla-lector.md` completo antes de escribir. Es la fuente normativa; este skill no la reemplaza.
- Medir el archivo real antes de codificar: fecha (hora de Montevideo), sha256, tamaño, líneas, codificación y delimitador.
- Un punto sin medición se escribe «sin medir». Nunca una suposición ni un número de memoria.
- Rechazar en vez de arreglar. Fila fuera de contrato: levantar con columna, fila y valor medido.
- Un vacío es `None`, nunca `0`.
- La excepción del lector hereda de `uydatos.errores.DatosInvalidos` y lleva el nombre del dominio (`InumetInvalido`).
- Salir a la red solo con `uydatos.red` (`pedir`, `bajar`). Sin `urllib` suelto.
- Toda función pública que devuelve un número cierra con el sello de `uydatos.procedencia`.
- Sin dependencias nuevas en el paquete base. Si hace falta una, va como extra opcional.
- No hacer push ni cambiar la versión del paquete.

## Decision Gates

| Situación | Acción |
|-----------|--------|
| Existe `src/uydatos/registro.py` | Declarar `REGISTRO` en el módulo; no tocar `fuentes.py`, `verificar.py` ni `__main__.py` |
| No existe `registro.py` | Agregar la fila y el adaptador en las tablas centrales |
| La fuente se verifica sin parámetros | Definir `verificar_fuente(d: Path) -> dict` |
| La fuente necesita parámetros | Definir `SIN_VERIFICAR = "<motivo>"` en lugar del adaptador |
| Fila sin fecha | No es fila de dato: saltear y contar |
| Defecto que cambia el dominio (columna o entidad nueva) | Rechazar el archivo entero |
| Valor imposible aislado en una columna | Dejar la columna sin rango y declararlo en los extremos del resumen |

## Execution Steps

1. Medir el archivo real y anotar las trampas, cada una con el número que la prueba.
2. Escribir los tests (fixtures en `tmp_path`, red reemplazada con `monkeypatch`) y verlos en rojo. Dejar un recorte de la
   fuente en `tests/fixtures/<lector>_….<ext>`: `tests/test_corrupcion.py` lo rompe y falla si no está.
3. Sumar un test contra el archivo real con el marcador `red` y el número medido adentro.
4. Implementar lo mínimo; llenar el docstring del módulo con los puntos 1 a 5 de la plantilla.
5. Declarar el lector según la tabla de arriba.
6. Correr `uv run --with pytest --with-editable . pytest -m red -q` sobre el test nuevo.
7. Correr `uvx ruff check src tests` y `uv run --with pytest --with-editable . pytest -q`.
8. Registrar lo medido en `docs/AAAA-MM-DD-<lector>.md` y agregar la entrada bajo «Sin publicar» en `CHANGELOG.md`.

## Output Contract

Devolver:
- Archivos creados o modificados.
- Las trampas medidas, con su número y su fecha.
- Resultado observado de cada comando: tests en rojo, suite, `ruff`, test `red`.
- Lo que quedó «sin medir» o sin correr, dicho explícitamente.

## References

- `docs/plantilla-lector.md` — los ocho puntos del lector, con el motivo medido de cada uno.
- `CONTRIBUTING.md` — comandos, reglas del paquete, nombres y formato de commits.
- `src/uydatos/registro.py` — forma de `REGISTRO` (`registro.Fuente`) y qué se rechaza al importar.
- `src/uydatos/ancap.py` — lector migrado de ejemplo.
