# Principios de diseño

Los lectores de `uydatos` comparten una sola idea: **rechazar en vez de arreglar**. Si el dato no
cumple el contrato, el lector levanta una excepción con el motivo; un número plausible pero falso es
peor que un error. Estas son las reglas que se aplican en todo el paquete, con el motivo medido
detrás de cada una.

## 1. Un lector rechaza en vez de arreglar

Cada fuente de acá tiene al menos una trampa que no da error y produce una serie creíble pero falsa:
una respuesta de error guardada como si fuera un mes sin datos, columnas con los nombres
invertidos, un archivo que apila publicaciones en vez de ser una serie, una API que sigue sirviendo
índices discontinuados. El lector conoce la trampa, la documenta y rechaza.

- BCU devuelve `200` con un estado de error en el cuerpo: eso no es un mes sin cotización.
- ANCAP trae `Valor` en la columna `Unidad` y `$/lt` en `Valor`: un precio leído así sería una
  cantidad de litros.
- OSE publica un pH de **251,0** en una escala de 0 a 14: el lector lo devuelve para que se vea, no
  lo corrige.
- INUMET puede traer el texto de un error del servidor en `estacion_id`: una fila sin fecha no es
  una observación, se saltea y se cuenta.

Los once casos reproducibles están en [`fallos.json`](fallos.json) y su vista humana en
[`fallos.md`](fallos.md); cada uno tiene un test sin red que lo reproduce.

## 2. Un vacío es nulo, nunca cero

Donde la fuente no publica un dato, el lector devuelve `None`. `-999.0` (DINAGUA), `-1` (reservas de
OSE), `(s)` (secreto estadístico del IPPN), una celda vacía (generación eléctrica del MIEM) o una
fila que falta no son ceros: son ausencia de dato. Sumar o promediar `None` obliga a decidir qué
hacer con el hueco; un cero lo esconde.

## 3. Toda cifra se puede citar

Cada lectura se puede rastrear hasta el archivo del que salió, con su fecha y su sha256:
`uydatos.procedencia` arma el sello. `uydatos.origen` lee del catálogo el proveedor y la licencia
que la fuente declara, en el momento de la consulta; si la fuente no declara licencia, devuelve
`None` y no supone una. Lo medido por lector está en
[`2026-12-21-licencias-medicion.md`](2026-12-21-licencias-medicion.md).

Los datos no son del paquete: el repositorio publica código. Para citar el paquete está
[`CITATION.cff`](../CITATION.cff); para citar un dato, `python -m uydatos origen <lector> ...`.

## 4. La red pasa por un solo lugar

Todo lo que sale a internet pasa por `uydatos.red`: un solo lugar para el encabezado `User-Agent`,
los timeouts y los reintentos. Además cada módulo separa **bajar** (la única función que sale a la
red) de **leer** (que trabaja sobre el archivo en disco), así lo bajado queda guardado tal cual vino
y lo leído se puede volver a verificar.

## 5. El paquete base no engorda

El paquete base no tiene dependencias. Si una lectura necesita una biblioteca (leer planillas
`.xlsx` o `.xls`, por ejemplo), entra como extra opcional (`uydatos[hojas]`) y el error explica cuál
falta y con qué se instala.

## 6. Los números van medidos con su fecha

Nada de re-tipear un número de memoria: cada cifra va medida con su fecha, y los tests de red la
fijan para que se note si el mundo cambió. La línea de base del contrato de forma está en
[`fuentes.json`](fuentes.json); el control semanal (`uydatos.verificar`) avisa qué fuente dejó de
leerse, cambió de columnas o se movió, y distingue «hay que volver a medir» de «el dato cambió».

## 7. Lo que estos lectores se niegan a hacer

- **Rellenar huecos.** Un fin de semana sin cotización devuelve `None`, salvo que se pida
  explícitamente el último día hábil (`hacia_atras=True`), y aun así no salta más de una semana.
- **Convertir un índice en inflación.** Eso es una decisión de análisis, no una lectura.
- **Inventar unidades** que la fuente no declara.
- **Elegir por vos** qué cotización corresponde a un fin fiscal.

## 8. Los datos personales no los decide el lector

`uydatos.sanciones` devuelve `razon_social` y `rut` de personas jurídicas y, en algunos casos, de
personas físicas: el archivo es público y está en el catálogo abierto, pero qué se versiona y qué se
cruza no lo decide el lector. El repositorio no publica esos datos.

## Dónde se hace cumplir

- [`CONTRIBUTING.md`](../CONTRIBUTING.md): las reglas del paquete y los comandos del CI.
- [`plantilla-lector.md`](plantilla-lector.md): la lista de control de un lector nuevo, con el
  motivo medido de cada punto.
- `tests/test_trampas.py`: las trampas declaradas, reproducidas sin red sobre archivos armados.
- [`fallos.json`](fallos.json) y [`fallos.md`](fallos.md): el corpus de defectos reproducibles.
- El trabajo semanal de los lunes (`.github/workflows/tests.yml`): tests de red, contrato de forma
  contra la línea de base y aviso de licencias.

[← Volver al README](../README.md)
