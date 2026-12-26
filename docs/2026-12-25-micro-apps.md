# Micro apps posibles sobre uydatos

Fecha: 2026-12-25. Exploración de escritorio. Las cifras de mercado salen de resúmenes de un buscador, no de leer
cada página entera: **hay que abrir el enlace antes de citarlas**. Nadie entrevistado todavía.

## Qué se ve

1. **Avisar de licitaciones ya se vende en Uruguay.** Gubly tiene plan gratis y uno de
   [USD 25 + IVA por mes](https://gubly.com.uy/alertas-licitaciones-uruguay), con historial de adjudicaciones y
   precio de referencia. LicitaUY cobra
   [USD 100 a 200 por mes más 1 a 5 % si se gana](https://www.egu.org.uy/post/marianne-meleras-se-cans%C3%B3-de-perder-licitaciones-por-formalidades-y-arm%C3%B3-un-negocio-para-que-no-le-p)
   y declara 100 clientes. Hay quien paga, y hay quien ya atiende.
2. **Las dos se concentran en ganar la licitación.** Después quedan ajustar el precio, pedir prórrogas y cobrar.
3. **Un dato público crudo no se vende solo.** Lo resume
   [API Evangelist](https://apievangelist.com/2015/09/14/are-there-really-any-monetization-opportunities-around-open-data-and-apis/):
   el valor está en sumarlo a un trabajo que alguien ya hace.

## Las cinco ideas

El orden es criterio propio: hueco visible, licencia y lo que el repo ya lee.

| # | Idea | Quién pagaría | A favor | En contra |
|---|---|---|---|---|
| 1 | **Ajuste paramétrico** | Proveedores del Estado (limpieza, vigilancia, obra) y sus contadores | Hay fórmulas como [95 % IMS + 5 % IPC](https://www.impo.com.uy/diariooficial/2026/10/06/documentos.pdf) y [80 % laudo + 20 % IPC](https://www.bps.gub.uy/bps/file/21535/1/8-4-2024---contratacion-de-un-servicio-de-limpieza-para-edificios-del-bps-en-montevideo---autorizacion-licitacion-y-aprobacion-bases.pdf). La búsqueda solo devolvió calculadoras de alquiler | El paquete no lee el IMS privado ni los laudos. El INE no declara licencia |
| 2 | **Lluvia en obra**: informe de días perdidos para pedir prórroga | Constructoras, directores de obra | Un pliego del MTOP da [5 días hábiles para reclamar](https://www.comprasestatales.gub.uy/Pliegos/pliego_613675.pdf). El Met Office vende un [informe parecido a £160 + IVA](https://acct.metoffice.gov.uk/services/business-industry/construction/downtime-report-for-extension-of-time). INUMET e INIA son `odc-uy` | Siete estaciones de INUMET y cinco de INIA: lejos de una, prueba poco |
| 3 | **Precios adjudicados de un rubro** | Distribuidores e importadores | `compras.precios_de_referencia` ya existe. En Brasil, organismos contratan [Banco de Preços](https://www.anater.org/wp-content/uploads/2021/03/2_TR-BANCO-DE-PRECOS.pdf) | Gubly ya lo ofrece. Hay importes imposibles en la fuente |
| 4 | **Control de clientes**: PEP, RUPE y sanciones con constancia | Escribanos, inmobiliarias | La Senaclaft [cambió las pautas de sanción en 2026](https://brumcosta.com/media/pages/notes/modificacion-de-las-pautas-para-la-aplicacion-de-sanciones-a-los-sujetos-obligados-no-financieros-por-parte-de-la-senaclaft/6c84787021-1783092351/nueva-resolucion-061-2026-senaclaft-1.pdf) | Datos personales. Faltan las listas de la ONU: sería un control incompleto |
| 5 | **Tablero agro**: carne, leche, granos | Productores, consignatarios | Es donde el paquete tiene más lectores | INAC [prohíbe la explotación sin permiso escrito](2026-12-24-licencias-inac.md); INALE y la Cámara no declaran licencia |

El BCU también prohíbe comercializar sin autorización
([medición de licencias](2026-12-21-licencias-medicion.md)): el dólar no puede ser la base de un producto pago.

## Para reutilizar

- [Cardinal](https://www.open-contracting.org/2024/06/12/cardinal-an-open-source-library-to-calculate-public-procurement-red-flags/),
  de Open Contracting: banderas rojas sobre OCDS, el formato que publica ARCE.
- La redeterminación de precios argentina ([Vialidad Nacional](https://www.argentina.gob.ar/transporte/vialidad-nacional/tramites/redeterminacion-de-precios))
  tiene aplicativo oficial: el mismo problema, resuelto del lado del organismo.

## Qué se hizo

La idea 1, gratis y pública, para difundir uydatos: [ajuste paramétrico](ajuste-parametrico.md).

## Cómo saber si sirve

Mostrarla a cinco proveedores o contadores con una factura ya ajustada, y anotar:

1. ¿El resultado coincide con el que aceptó el organismo? Si no, ¿por mes, decimales o índice?
2. ¿Qué índice tuvieron que poner a mano? Si es casi siempre el laudo o el IMS privado, ese es el próximo lector.
3. ¿Cómo lo hacen hoy y cuánto tardan? ¿Alguna vez dejaron de pedir un ajuste?

Si tres de cinco no la volverían a usar, no vale la pena sumarle funciones. Si alguien quiere cobrarla más
adelante, los canales naturales son contadores y las dos plataformas de arriba, que ya tienen a esos clientes.

## Lo que no se pudo comprobar

- Reddit: las búsquedas no devolvieron ningún hilo útil.
- Cuántos contratos vigentes tienen paramétrica, y cuánto se pierde por no ajustar.
- Que no exista otra calculadora de paramétricas en Uruguay: no apareció, que no es lo mismo.
