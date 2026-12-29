# uydatos — documentación

Sitio de los **lectores estrictos** de datos públicos de Uruguay y la región. El paquete vive en
[GitHub](https://github.com/manusabbath-arch/uy-datos-abiertos) y en
[PyPI](https://pypi.org/project/uydatos/). Este sitio publica las guías, las mediciones fechadas y
la referencia de cada módulo; **no reemplaza** el README ni copia su tabla de 65 lectores.

La idea es una sola: **rechazar en vez de arreglar**. Si el dato no cumple el contrato, el lector
levanta una excepción con el motivo. Un vacío es nulo, nunca cero. Toda cifra se puede citar.

Es un proyecto independiente: no es de Agesic ni de ningún organismo. Si una cifra no coincide con la que publica el
organismo, manda la del organismo.

## Instalar

```sh
pip install uydatos
```

Python 3.10 o posterior. El paquete base no tiene dependencias. Para planillas: `pip install "uydatos[hojas]"`.

## Por dónde seguir

- [Ajuste paramétrico](ajuste-parametrico.md) — calculadora para contratos con el Estado, con los índices del INE.
- [Línea de comandos](cli.md) — `python -m uydatos.<modulo>` con `bajar` y una orden de lectura.
- [Referencia](referencia.md) — docstring y firmas de cada lector.
- [Plantilla de lector](plantilla-lector.md) — lista de control para una fuente nueva.
- [Tests](tests.md) — suite sin red, tests contra las fuentes reales y el control semanal.
- [Estado de las fuentes](estado-fuentes.md) — snapshot de la línea de base, sin ping.
- [Fichas](fichas.md) — una página por lector: trampa, línea de base, licencia y CLI.
- [Corpus de fallos](2026-12-09-corpus-de-fallos.md) — once defectos reproducibles.
- [Índice de documentos](https://github.com/manusabbath-arch/uy-datos-abiertos/blob/main/docs/README.md) — cada medición con su fecha.

La tabla de módulos, con la trampa principal de cada fuente, está en el
[README](https://github.com/manusabbath-arch/uy-datos-abiertos/blob/main/README.md).
