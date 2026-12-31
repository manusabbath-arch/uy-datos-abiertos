# Estado de las fuentes

Snapshot de la línea de base commiteada (`docs/fuentes.json`, informe del **2026-12-14**).
Esta página **no es un ping** y no sale a la red: se regenera con
`python scripts/generar_estado.py` cuando cambia el JSON o un `SIN_VERIFICAR`.
El trabajo de los lunes compara contra esta misma línea de base; si una fuente se movió
o cambió de columnas, el resumen del workflow lo dice.

**69** con forma en la línea de base · **16** no se verifican o no tienen forma ·
**85** en el manifiesto.

## Cadencia

Fuentes que se republican solas: su fecha en el catálogo cambia todos los días y no dice
que el contrato se haya movido. El aviso semanal las distingue para no gritar en falso.

| Lector | Cadencia |
|---|---|
| `inumet` | diaria |

## Manifiesto

| Lector | Estado | Filas | sha256 |
|---|---|---:|---|
| `aliviaderos` | ok | 3 | `9b472adfa36c` |
| `ancap` | ok | 26618 | `aacfbc064d4a` |
| `ancap_gas` | ok | 186 | `1a40253b2389` |
| `ancap_ventas` | ok | 1223 | `a2654fbf667d` |
| `anep_egresos` | ok | 588 | `754a51d0d3cb` |
| `arce_adjudicaciones` | ok | 20 | `8327be277f14` |
| `arce_llamados` | ok | 634 | `32d6731bce5d` |
| `arroyos_montevideo` | ok | 1146 | `771b92ddacc0` |
| `bcu` | ok | 30 | `b03c29ed74e3` |
| `bps_observatorio` | no se verifica | 91 | `05d008f9e817` |
| `bps_valores` | no se verifica | 59 | `39dc57525c70` |
| `camara_granos` | ok | 3230 | `3c66c74f33fa` |
| `camara_raciones` | no se verifica | — | `—` |
| `capas` | ok | 237 | `ba773ff29ee6` |
| `catalogo` | no se verifica | — | `—` |
| `censo` | ok | 660 | `220933b37201` |
| `ciclovia` | ok | 8338 | `9a4f0dbe1992` |
| `comap` | ok | 951 | `2d336672701b` |
| `compras` | ok | 140144 | `7c0b8ed90611` |
| `dgi_tasas` | ok | 12 | `6d7b79a5b682` |
| `dgi_vencimientos` | ok | 28 | `4224861fb644` |
| `diea_anuario_existencias` | ok | 304 | `1e60c62c6e88` |
| `diea_tierra` | ok | 817 | `6d4a9aee6b69` |
| `dinagua` | ok | 111 | `75fdbd46d280` |
| `efluentes_im` | ok | 33 | `897254afe8ea` |
| `elecciones` | ok | 7352 | `a50cf3173b15` |
| `espacios_culturales` | ok | 249 | `b3de2ea3c9a7` |
| `feriados` | no se verifica | — | `—` |
| `funcionariado_im` | ok | 4015 | `3441f09245e3` |
| `hojas` | no se verifica | — | `—` |
| `ibge` | ok | 564 | `e16c5d12c55a` |
| `ideuy` | no se verifica | — | `—` |
| `impo_normas` | ok | 1 | `d0808c14c938` |
| `impo_valores` | ok | 628 | `635955fbe02d` |
| `ina` | ok | 32 | `2867e2105431` |
| `inac_dressing_semanal` | ok | 32024 | `85ae5002c5bb` |
| `inac_faena_semanal` | ok | 1146 | `d936d2a37646` |
| `inac_hacienda` | ok | 337 | `045c1970f5c8` |
| `inac_hacienda_semanal` | ok | 5788 | `f355b2f1387b` |
| `inac_imex_semanal` | ok | 1303 | `5a546d658041` |
| `inac_novillo_tipo` | ok | 180 | `0dec4e424076` |
| `inac_novillo_tipo_2` | ok | 58 | `7edee755f6fe` |
| `inac_rhe` | ok | 1145 | `04a1debd4680` |
| `inale_leche` | ok | 299 | `05531a0142b8` |
| `inale_poder_compra` | ok | 153 | `536cadd23412` |
| `inale_precio_industria` | ok | 129 | `3ad00ec752d1` |
| `indec` | ok | 119 | `68bd3e1b148e` |
| `ine_ech` | ok | 15 | `1c9bb2658cd5` |
| `ine_icc` | ok | 610 | `d918b37e3386` |
| `ine_ims` | ok | 706 | `4c9392c8b001` |
| `ine_ipc` | ok | 1073 | `74c22b61a0ec` |
| `ine_ippn` | ok | 1586 | `23ca6024d4d9` |
| `inia` | ok | 101154 | `1d046c3ba62f` |
| `inia_grilla` | ok | 179 | `03a903e0e17e` |
| `interconsultas_im` | no se verifica | — | `—` |
| `inumet` | ok | 402948 | `9905595c5a56` |
| `inumet_avisos` | no se verifica | — | `—` |
| `limites` | ok | 20 | `6fd42b161d19` |
| `limnigrafos` | ok | 2 | `6c4051e2e35e` |
| `lluvia_montevideo` | ok | 16 | `575a006e13aa` |
| `mef_deuda` | ok | 195 | `9fef6472aa29` |
| `mides` | no se verifica | — | `—` |
| `miem_electricidad` | ok | 61 | `a56aebaef96b` |
| `mtop_omnibus` | ok | 8353 | `cfb85ed99aca` |
| `observatorio` | no se verifica | — | `—` |
| `opp_fdi` | no se verifica | — | `—` |
| `ose` | no se verifica | — | `—` |
| `ose_consumo` | ok | 9044 | `7a6b969071b2` |
| `ose_metropolitano` | ok | 1437 | `8a32b58ab4b0` |
| `ose_reservas` | ok | 5157 | `52cbfcc56171` |
| `parlamento` | ok | 577 | `dac513ea5f57` |
| `parlamento_comisiones` | ok | 10 | `70102ff5d951` |
| `playas_montevideo` | ok | 27738 | `ac31810c04f9` |
| `polen` | ok | 508 | `2bb7e38cc110` |
| `presupuesto_montevideo` | ok | 21191 | `2b4690619073` |
| `residuos_playas_im` | ok | 1159 | `d094b62f86b7` |
| `rupe` | ok | 118749 | `c9cde3ab6bc6` |
| `rut` | no se verifica | — | `—` |
| `salto_grande` | no se verifica | — | `—` |
| `sanciones` | ok | 1835 | `238948135651` |
| `semanas` | no se verifica | — | `—` |
| `senaclaft_pep` | ok | 5595 | `431b2add20d1` |
| `tanques_im` | ok | 7 | `ee20229a0466` |
| `ursea` | ok | 590 | `40e0d3cddfac` |
| `ursea_sanciones` | ok | 2685 | `301de4b0c3dd` |

## No se verifican

Motivo medido (`verificar.PENDIENTES` / `SIN_VERIFICAR` en el módulo). No se inventa una
fila de línea de base ni se sortea un 403.

### `bps_observatorio`

los términos de BPS (https://bps.gub.uy/uso_internet, leídos el 21/12/2026) prohíben cualquier mecanismo automático de consulta o extracción de datos, y el control de los lunes es eso: no se corre hasta tener autorización de BPS

### `bps_valores`

los términos de BPS (https://bps.gub.uy/uso_internet, leídos el 21/12/2026) prohíben cualquier mecanismo automático de consulta o extracción de datos, y el control de los lunes es eso: no se corre hasta tener autorización de BPS

### `camara_raciones`

el GET del XLSX desde este entorno devolvió WAF HTML («One moment, please…», ~12 KB, text/html) el 2026-12-24; el scraper sí leyó la hoja ESPAÑOL. Sin sha256 del archivo real no entra a docs/fuentes.json.

### `catalogo`

no es una fuente: se mide con `python -m uydatos.catalogo --faltantes`

### `feriados`

no lee una fuente: calcula los feriados desde las leyes

### `hojas`

necesita un archivo de planilla

### `ideuy`

necesita una dirección

### `interconsultas_im`

el 2026-12-31, desde este entorno, ckan-data.montevideo.gub.uy no contestó (curl al CSV de 2026, 20 s, código 000, exit 28; issue #225). Sin línea de base hasta bajarlo.

### `inumet_avisos`

una lista vacía es legítima (sin avisos vigentes): `_forma` la rechazaría y el CI se pondría rojo por buen tiempo, un rojo del clima y no de la fuente. La forma la fija `tests/test_inumet_avisos.py`

### `mides`

necesita un número de indicador

### `observatorio`

necesita un slug de indicador

### `opp_fdi`

el tablero del FDI rechaza con 403 Forbidden los pedidos desde servidores fuera de Uruguay (medido el 15/12/2026; ver PR #75): no se puede verificar desde el CI, hace falta una conexión uruguaya

### `ose`

son 122 MB y el dataset se actualiza una vez al año: la señal de cambio sale gratis de `ose.recursos_vigentes()` (tamaño y last_modified que declara CKAN) y de `ose.hace_falta_bajar()`; la forma la fija el test `red` de `test_ose.py`

### `rut`

no lee una fuente: calcula el dígito verificador

### `salto_grande`

necesita una estación y una variable

### `semanas`

no lee una fuente: cuenta semanas ISO

## Qué no cubre

- Un host que no contesta en una corrida (eso va al resumen `No contestaron` del workflow).
- Fuentes retiradas: este paquete no tiene lectores dados de baja; si alguno sale del
  manifiesto, desaparece de esta página.

[← Inicio](index.md)
