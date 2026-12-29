# Cómo se trabaja en `uydatos`

Lectores estrictos de datos públicos de Uruguay y la región. **Sin dependencias**: biblioteca
estándar y nada más.

## Los comandos

```bash
uvx ruff check src tests demos                            # All checks passed!
uvx ruff format --check src tests demos                   # y sin --check, si querés que escriba
uv run --with-editable ".[test,hojas]" pytest -q          # la suite sin red
uv run --with-editable ".[test,hojas]" pytest -m red -q   # contra las fuentes reales, minutos
uv run --with-editable . --with-requirements requirements-docs.txt mkdocs build --strict
python scripts/generar_estado.py                              # snapshot de docs/fuentes.json
python scripts/generar_fichas.py                              # una ficha por lector
```

Son los mismos que corre el CI (`.github/workflows/tests.yml`).

## Las reglas del paquete

1. **Un lector rechaza en vez de arreglar.** Si el dato no cumple el contrato, levanta con el
   motivo. Un número plausible pero falso es peor que un error.
2. **Un vacío es nulo, nunca cero.**
3. **Toda cifra se puede citar**: de qué archivo salió, de cuándo es y con qué sha256. Para eso
   está `uydatos.procedencia`.
4. **Nada sale a la red si no es por `uydatos.red`.** Un solo lugar para el encabezado
   `User-Agent`, los timeouts y los reintentos.
5. **Si algo necesita una dependencia** (leer `.xlsx`, por ejemplo), entra como extra opcional
   (se instala con `uydatos[hojas]`) y el error explica cómo hacerlo. El paquete base no engorda.
6. **No ordenes los imports a mano**: los ordena `ruff`.
7. **Nada de re-tipear un número de memoria.** Los números van medidos con su fecha, y los tests
   marcados como de red los fijan para que se note si el mundo cambió.

## Cómo se escribe un lector nuevo

Está en [`docs/plantilla-lector.md`](docs/plantilla-lector.md), punto por punto, con el motivo
medido de cada uno. Los issues y los PR tienen plantillas: la de lector nuevo pide la trampa medida,
y la de PR repite estas reglas.

## Cómo se llaman las cosas

- Módulos y funciones en castellano: `resumen`, `valor_por_estacion`, `filas_sin_dato`.
- La excepción de cada fuente lleva su nombre: `BcuInvalido`, `InumetInvalido`.
- Todo archivo abre con `from __future__ import annotations`.

## Commits

Chicos, en castellano, con el formato `tipo(alcance): qué`, y el cuerpo diciendo **qué se midió**,
no qué se tocó:

```
feat(inumet): observaciones horarias de INUMET, con la trampa del error del servidor
fix(catalogo): el 0 del filtro por etiqueta no es "no hay datos"
```

## Asistentes de IA

Se pueden usar, con la misma regla que todo lo demás: **quien abre el PR responde por cada número**. Una cifra que puso
un asistente se mide igual que una propia, con el comando al lado, y un cambio que no se puede explicar sin el asistente
no entra. Un PR, una cosa. Lo que tiene que leer el asistente está en [`AGENTS.md`](AGENTS.md).

## Documentación

El índice está en [`docs/README.md`](docs/README.md): cada medición con fecha entra ahí y en su
tabla. Lo que no es una medición (planes, guías, líneas de base) tiene su propia sección.

`llms.txt` y `docs/fallos.md` se generan con `python scripts/generar_docs.py`; si cambia la tabla de
módulos del README o `docs/fallos.json`, se corre y se commitea el resultado (`--check` lo verifica,
y la suite sin red también).

## Seguridad

Las vulnerabilidades van en privado, por el aviso de seguridad de GitHub, no en un issue público:
ver [`SECURITY.md`](SECURITY.md).

## El push y la publicación los decide una persona

Las ramas y los commits locales son de quien trabaja; publicar una versión no. Si el cambio toca la
versión del paquete, mirar antes el `CHANGELOG.md` y el pin del servidor MCP: el
`pyproject.toml` de `mcp-uruguay` fija un rango de `uydatos`, y una versión fuera de ese rango no se
resuelve hasta que el pin se mueva a mano. La versión y la fecha de `CITATION.cff` van con la del paquete.
