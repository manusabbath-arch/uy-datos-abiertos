# Egresados de educación pública por departamento (ANEP): medición del 24/12/2026

Medido para agregar `anep_egresos` al manifiesto (#163).

## La fuente

- ANEP, Observatorio de la Educación, `https://observatorio.anep.edu.uy/resultados/egreso`.
- Tres XLSX de descarga directa (HTTP 200, sin autenticación):
  - 6.° de Primaria común: `https://observatorio.anep.edu.uy/sites/default/files/arch/Resul_Eg_Indi1.xlsx`
  - Ciclo Básico: `https://observatorio.anep.edu.uy/sites/default/files/arch/Resul_Eg_Indi2.xlsx`
  - Bachillerato: `https://observatorio.anep.edu.uy/sites/default/files/arch/Resul_Eg_Indi4.xlsx`
- Los tres declaran `Fecha actualización Ago 26` (`Last-Modified` del 10/09/2026).
- No están en el catálogo nacional: es URL directa, así que `datasets=()` y la vigilancia de cambios se mide a mano.

## Los archivos

| Nivel | Archivo | Bytes | sha256 | Hoja | Forma | Años |
|---|---|---:|---|---|---|---|
| `primaria_6to` | `Resul_Eg_Indi1.xlsx` | 61.875 | `c42e5f09f52fef5a4f60ce2899f5d63e36bc7ee2640c7cdf3935426f64aebf2b` | `Resul_Eg_Indi1` | 30×22 | 2015–2025 (11) |
| `ciclo_basico` | `Resul_Eg_Indi2.xlsx` | 61.986 | `dfa2cba4664df54a6eda244740a117a66abdedd226ee44c81114be96a604a9fc` | `Resul_Eg_Indi2` | 34×20 | 2017–2025 (9) |
| `bachillerato` | `Resul_Eg_Indi4.xlsx` | 62.611 | `4c643009a30851dccba26ab320c01338c22de7c60ce75d0b1bcc812dcd18cbd2` | `Resul_Eg_Indi4` | 34×29 | 2018–2025 (8) |

Conjunto (sello de carpeta): 186.472 bytes, sha256
`754a51d0d3cb41836b7e1a84e761cef33995158ec6086e9ca9ebdee7dadc3506`.

## Las filas

- Fila 1: `Fecha actualización Ago 26`; fila 2: título; fila 4: encabezado de años.
- Filas 5–25: 21 filas por año — `Total ...`, `MONTEVIDEO`, `INTERIOR` y los 18 departamentos del interior
  en orden alfabético (Artigas, Canelones, …, Treinta y Tres).
- Fila 26: `Fuente: ...`; después `Nota:` (Primaria) o `notas:` (Ciclo Básico y Bachillerato) y el pie
  institucional; luego filas vacías hasta `max_row`.
- 0 nulos y 0 `s/d` en las tres hojas.
- Tabla larga resultante: 588 filas (231 + 189 + 168); sin `Total` ni `Interior`, 532 (209 + 171 + 152).
- Extremos medidos: Primaria 2015 Total 41.993 y 2025 39.575; Ciclo Básico 2017 Total 24.456 y 2025 27.084;
  Bachillerato 2018 Total 9.738 y 2025 13.836. Mínimo 291, máximo 41.993.

## Las trampas

1. **Decimales de Excel en Primaria**: 89 celdas vienen como `float` (`39462.99999999999`,
   `12398.999999999998`, `7048.000000000004`), todas a menos de `7.3e-12` de un entero. Se redondean a `int`
   sólo si están a `1e-6` o menos; un `12.5`, un texto o un valor vacío se rechazan.
2. **Sufijos de nota en el año**: Ciclo Básico y Bachillerato traen `"2020 (b)"` y `"2021 (b)"`. El año queda
   como entero y el sufijo va a `nota_anio` (`"b"`).
3. **`MONTEVIDEO` en mayúsculas y agregados mezclados**: se normaliza a `Montevideo`; `Total ...` e `INTERIOR`
   quedan marcados con `es_total=True` y por defecto no se devuelven.
4. **Fórmulas con valor cacheado**: las celdas de Total e Interior de Ciclo Básico y Bachillerato son fórmulas
   (`=F6+F7`, `=SUM(F8:F25)`). `hojas.leer` usa `data_only=True` y lee el valor cacheado.
5. **Filas que no son datos**: después de la fila 25 aparecen `Fuente:`, `Nota:`/`notas:` y un pie
   institucional, más filas vacías hasta `max_row`. La lectura corta en `Fuente:`/`Nota:`/`notas:`.
6. **Coherencia obligatoria**: en todos los años y niveles se verificó `Total == Montevideo + Interior` e
   `Interior == suma de los 18 departamentos`. Si no cierra, se rechaza.

## La licencia

La fuente no declara licencia en los XLSX descargados. `docs/licencias.json` no tiene entrada para este lector
(`datasets=()`): no se le atribuye ninguna.
