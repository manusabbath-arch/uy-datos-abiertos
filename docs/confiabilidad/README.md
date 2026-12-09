# Confiabilidad de fuentes

**ACCEPT_WITH_LIMITATIONS.** Perfil ejecutable para el CSV de cantidad de ventas de ANCAP.
El informe enumera el manifiesto completo. Los demás lectores quedan en `UNKNOWN` con su motivo.
La medición de ejemplo usa dos CSV sintéticos y conserva la hora UTC real de ejecución.

## Contrato v1

`python -m uydatos.confiabilidad medir` imprime JSON. La descarga se habilita con `--red`.
En modo local se puede proporcionar `--copia`, `--anterior` y un digest independiente por
`--sha256-esperado`. El código 0 informa que se produjo el JSON. Los resultados de los controles
están en el cuerpo del informe. Un error de uso de la CLI sale con 2.

| Control | Qué mide el perfil |
|---|---|
| Accesibilidad | Disponibilidad del recurso desde este proceso en este intento. Un error de transporte comprobado da `FAIL`. Un HTTP con cuerpo incompleto acredita respuesta y falla en integridad. La copia local deja accesibilidad `UNKNOWN`. |
| Integridad | Longitud no nula, huella de los bytes en una copia temporal privada y cotejo con el digest esperado si se suministra. El transporte aplica la longitud declarada cuando existe. La huella local por sí sola acredita identidad de la copia. |
| Esquema | CSV válido para el dialecto explícito, ancho de las filas y encabezado ordenado del lector. |
| Dominio | Contrato de `ancap_ventas.leer`, años de calendario representables y cantidades finitas. Se conservan cantidades nulas y correcciones negativas. |
| Cobertura | Meses dentro de los extremos observados y cantidad de valores nulos. Un hueco interno o un nulo da `WARNING`. La cobertura por producto, unidad, segmento y bordes de la ventana queda sin verificar. |
| Frescura | Último período y diferencia en meses calendario UTC al inicio de la medición. Un período futuro da `WARNING`. El plazo de publicación queda `UNKNOWN` por falta de compromiso documentado. |
| Revisiones | Compara totales de cantidad por mes y unidad entre copias, con tolerancia cero. Cambios en pares comunes dan `WARNING`. Altas y bajas se cuentan por separado. Sin copia anterior o sin pares comunes da `UNKNOWN`. Cambios compensados dentro de un total pueden quedar ocultos. |

Cada control incluye estado y motivo. `PASS` significa que se ejecutó y se cumplió el control indicado.
`WARNING` señala una observación que requiere interpretación. `FAIL` identifica un incumplimiento
medido. `UNKNOWN` indica evidencia insuficiente o control pendiente. Un rechazo impide evaluar los
controles que dependen de esa evidencia. El informe solo contiene metadatos y agregados. Omite
filas originales, muestras de claves, rutas y mensajes de excepción que puedan contener datos.

`medido_en` es la hora UTC real de inicio, `lector_version` es la versión declarada por el paquete y
`version_esquema` versiona el formato. La combinación lector/dataset/archivo identifica el recurso
seleccionado. En modo red se añade el ID CKAN pedido cuando se puede extraer. El sello local deja
`bajado: null`. En red registra el momento de obtención, sin inferir fecha de publicación ni URL
final de una redirección. El sello se calcula sobre la misma copia privada que se abre para validar
y leer. Si un escritor modifica in situ el archivo original mientras se copia, la consistencia con
una publicación concreta requiere una entrega atómica externa o un digest esperado confiable.

El `sha256` del informe se calcula sobre el objeto sin esa propiedad, serializado en UTF-8 con
`sort_keys=True`, separadores `(",", ":")`, `ensure_ascii=False` y `allow_nan=False`.
`confiabilidad.validar()` coteja la versión y el digest. El SHA detecta discrepancias contra la
evidencia disponible. La autenticidad exige un canal de distribución confiable o una firma.
La comparación temporal valida ambas huellas, exige orden cronológico y conserva los parámetros
y sellos de ambos informes. Sus cambios de estado, evidencia o digest son descriptivos. La
interpretación de una revisión editorial exige copias comparables y la comprobación de los pares.

## Reproducción

Desde este worktree. Después de instalar el entorno, estos comandos operan sobre archivos locales.

```bash
uv sync --locked --extra test --extra hojas
uv run --offline --locked --extra test --extra hojas pytest -q
uvx ruff check
uv run --offline --locked --extra test python tests/reproductores/mutantes_revisiones.py
uv build --out-dir /workspace/scratch/uydatos-final

A=tests/fixtures/confiabilidad/ventas-a.csv
B=tests/fixtures/confiabilidad/ventas-b.csv
python_uy=.venv/bin/python
"$python_uy" -m uydatos.confiabilidad medir --copia "$A" > /tmp/salud-a.json
"$python_uy" -m uydatos.confiabilidad medir --copia "$B" --anterior "$A" > /tmp/salud-b.json
"$python_uy" -m uydatos.confiabilidad comparar /tmp/salud-a.json /tmp/salud-b.json
```

El ejemplo dejó el hueco de febrero en la primera copia, un par revisado y dos pares nuevos en la
segunda. El cambio de huella permite distinguir archivos con forma similar. Volver a ejecutar
produce una hora real nueva y, por lo tanto, otro SHA de informe.

- [Informe de ejemplo](informe-ejemplo.json)
- [Catálogo de incidentes de desarrollo](incidentes.json)
- [Propuesta para MCP y consumidores](consumidores.md)
- [Evidencia de entrega](entrega.md)

## Criterios de diseño

Las dimensiones se inspiran en MQA y las obligaciones de evidencia y abstención en el artículo
sobre sistemas de datos agénticos. Las clases de incidentes se describieron con casos propios,
usando las trampas del manifiesto. La comprobación de huellas sigue la idea de un manifiesto de
integridad de BagIt. El archivo JSON usa su propia versión y serialización.
[Artículo](https://arxiv.org/abs/2611.36738) · [MQA](https://data.europa.eu/mqa/) ·
[Quartz Bad Data Guide](https://github.com/Quartz/bad-data-guide) · [RFC 8493](https://www.rfc-editor.org/rfc/rfc8493)
