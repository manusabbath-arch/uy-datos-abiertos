# Hasta qué período llega una copia

La fecha de bajada no dice hasta cuándo llegan los datos: una copia de hoy puede traer una serie que se cortó hace dos años.
`cobertura_temporal()` lo calcula de las filas ya leídas, sin otra descarga.

```python
from uydatos import ine_ipc

ine_ipc.cobertura_temporal(ine_ipc.leer("datos/ipc.xlsx"))
# {'fuente': 'INE, IPC del total del país', 'granularidad': 'mensual', 'desde': '2022-01', 'hasta': '2026-11',
#  'estado': 'disponible', 'motivo': None, 'tipo': 'observado', 'parcial': None}
```

| Campo | Qué dice |
|---|---|
| `fuente` | La misma que en el sello, cuando el lector tiene sello |
| `granularidad` | `diaria`, `mensual`, `trimestral` o `anual` |
| `desde`, `hasta` | El primer y el último período con algún dato: `AAAA-MM-DD`, `AAAA-MM`, `AAAA-T1` o `AAAA` |
| `estado` | `disponible`, `desconocido` (la copia no dice de qué período es) o `no aplica` (no es una serie) |
| `motivo` | Por qué no hay rango, o cómo leer el que hay |
| `tipo` | `observado`, o `prospectivo` si son vencimientos o avisos: ahí `hasta` no es un último dato |
| `parcial` | Si el último período está incompleto. `None`: el lector no lo sabe |

- **Es el rango de esa copia**, no el de todo lo que publica la fuente.
- Un período sin ningún valor no cuenta. Un 0 sí: es un dato.
- Que haya `desde` y `hasta` no quiere decir que no falte nada en el medio.
- Se calcula antes de filtrar: `ine_ipc ver … 2023-01 2023-02 --formato json` muestra dos meses y la cobertura de todo el archivo.
- Lo que no se sabe no se completa con la fecha de bajada.
- `inia` y `salto_grande` ya tenían una función `cobertura()`: es otra cosa, los huecos de sus series, y no cambió.

## Qué lectores lo informan

| Lector | Qué mide | A tener en cuenta |
|---|---|---|
| `ancap_gas` | Meses con algún volumen en alguna zona | Un 0 cuenta; el interrumpible ausente no borra el mes |
| `ancap_ventas` | Meses con cantidad | Los meses que faltan en el medio están en `resumen()["cobertura"]` |
| `bcu` | Días de lo bajado | La UR se publica por adelantado: `hasta` puede ser un día futuro |
| `bps_valores` | Meses en que cambió el valor | `hasta` es la última vigencia, no el último mes comprobado |
| `censo` | No aplica | Es una sola foto, 2023 |
| `comap` | Fechas de las actas | |
| `dgi_vencimientos` | Vencimientos con fecha | Prospectivo |
| `diea_tierra` | Años | `parcial` si al último le falta un semestre |
| `ibge`, `indec` | Meses del índice | |
| `impo_valores` | Meses con algún valor de UR, URA o CRA | `parcial` si al último le falta alguno |
| `ine_ims`, `ine_ipc` | Meses del índice | |
| `inumet_avisos` | De la primera emisión al último vencimiento | Prospectivo; sin avisos, `desconocido` |
| `parlamento` | Fechas de proyectos, leyes y pedidos | Las asistencias no dicen hasta qué día llegan: `desconocido` |
| `ursea` | Meses en que rige el precio, o del precio ex planta | |

## Los que faltan

`aliviaderos`, `ancap`, `anep_egresos`, `arce_adjudicaciones`, `arce_llamados`, `arroyos_montevideo`,
`bps_observatorio`, `camara_granos`, `camara_raciones`, `capas`, `catalogo`, `ciclovia`, `compras`, `dgi_tasas`,
`diea_anuario_existencias`, `dinagua`, `efluentes_im`, `elecciones`, `espacios_culturales`, `feriados`,
`funcionariado_im`, `hojas`, `ideuy`, `impo_normas`, `ina`, `inac_dressing_semanal`, `inac_faena_semanal`,
`inac_hacienda`, `inac_hacienda_semanal`, `inac_imex_semanal`, `inac_novillo_tipo`, `inac_novillo_tipo_2`, `inac_rhe`,
`inale_leche`, `inale_poder_compra`, `inale_precio_industria`, `ine_ech`, `ine_icc`, `ine_ippn`, `inia`,
`inia_grilla`, `inumet`, `limites`, `limnigrafos`, `lluvia_montevideo`, `mef_deuda`, `mides`, `miem_electricidad`,
`mtop_omnibus`, `observatorio`, `opp_fdi`, `ose`, `ose_consumo`, `ose_metropolitano`, `ose_reservas`,
`parlamento_comisiones`, `playas_montevideo`, `polen`, `presupuesto_montevideo`, `residuos_playas_im`, `rupe`, `rut`,
`salto_grande`, `sanciones`, `semanas`, `senaclaft_pep`, `tanques_im`, `ursea_sanciones`.
