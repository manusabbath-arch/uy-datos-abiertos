# uydatos

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/manusabbath-arch/uy-datos-abiertos/main/assets/banner-en-dark.svg" />
  <img alt="uydatos: strict public-data readers, in pure Python" src="https://raw.githubusercontent.com/manusabbath-arch/uy-datos-abiertos/main/assets/banner-en-light.svg" width="100%" />
</picture>

[![tests](https://github.com/manusabbath-arch/uy-datos-abiertos/actions/workflows/tests.yml/badge.svg?event=push)](https://github.com/manusabbath-arch/uy-datos-abiertos/actions/workflows/tests.yml)
[![docs](https://img.shields.io/badge/docs-GitHub%20Pages-1F6FB2)](https://manusabbath-arch.github.io/uy-datos-abiertos/)
[![PyPI](https://img.shields.io/badge/PyPI-uydatos-1F6FB2)](https://pypi.org/project/uydatos/)
[![Python](https://img.shields.io/pypi/pyversions/uydatos)](https://pypi.org/project/uydatos/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

**85 readers** · [Modules](#modules) · [Docs](https://manusabbath-arch.github.io/uy-datos-abiertos/) · [CLI](docs/cli.md) · [Demos](demos/README.md)

[Español](README.md) · **English**

</div>

**Strict** readers for public data from Uruguay and the region, in pure Python (no dependencies).

There is a single idea behind them: **reject instead of fixing**. Every source here has at least
one trap that raises no error and produces a believable but false series: an error response saved as
if it were a month with no data, columns with swapped names, a file that stacks publications
instead of being a series, an API that keeps serving discontinued indices. Each reader knows the
traps of its source, documents them and raises an exception with the reason.

## Where to start

**Journalism.** What can still be bid on today? `uydatos.arce_llamados`, `uydatos.compras`, `uydatos.arce_adjudicaciones`, `uydatos.parlamento`, `uydatos.sanciones`, `uydatos.elecciones`.

```python
from pathlib import Path
from uydatos import arce_llamados

arce_llamados.descargar(Path("datos/llamados.xml"))
v = arce_llamados.leer(Path("datos/llamados.xml"))
print(len(v), v[0]["cierra"], v[0]["organismo"])
```

**Accounting.** When is a business day, and does this RUT check out? `uydatos.bcu`, `uydatos.feriados`, `uydatos.rut`, `uydatos.dgi_vencimientos`, `uydatos.bps_valores`, `uydatos.impo_valores`.

```python
from uydatos.feriados import del_anio
from uydatos.rut import validar_ci

print([(f.fecha.isoformat(), f.nombre) for f in del_anio(2027) if f.trasladado])
print(validar_ci("1.234.567-2"))
```

**Research.** What is the CPI, without turning it into inflation? `uydatos.ine_ipc` (needs `uydatos[hojas]`), `uydatos.ine_ech`, `uydatos.censo`, `uydatos.limites`, `uydatos.inia`, `uydatos.inumet`, `uydatos.mides`.

```python
from pathlib import Path
from uydatos import ine_ipc

ine_ipc.descargar(Path("datos/ipc.xlsx"))
ipc = ine_ipc.leer(Path("datos/ipc.xlsx"))
print(ipc["indice"]["2026-11"], ipc["base"])
```

**Agents.** The same readers, as MCP tools in [mcp-uruguay](https://github.com/manusabbath-arch/mcp-uruguay). The public server (22 tools) or all 67 on your machine:

```sh
claude mcp add --transport http uruguay https://mcp.cuantocuestauruguay.com/mcp
claude mcp add uruguay -- uvx mcp-uruguay
```

## Modules

| Module | Source | What it brings | The main trap |
|---|---|---|---|
| `uydatos.bcu` | Central Bank of Uruguay (SOAP web service) | Dollar, Indexed Unit, Argentine peso, real | An error response is stored anyway and looks like a month with no quote. |
| `uydatos.ancap` | ANCAP, open data catalogue | Maximum retail fuel price | The `Unidad` and `Valor` columns are swapped, and the file stacks publications. |
| `uydatos.ancap_ventas` | ANCAP, open data catalogue | Fuel sales volume by market, product and month: the market denominator | The `Unidad` column **mixes thousands of m³ with tonnes**, and the file is a rolling five-year window with gaps in the middle, not only at the end. |
| `uydatos.ancap_gas` | ANCAP, open data catalogue | Monthly natural gas sales by geographic zone (LITORAL and SUR) in m³: firm transport, interruptible transport and gas consumed | Two rows (2023-02 and 2023-03, LITORAL) arrive with 5 fields: `TransporteInterrumpible` is missing and the 5th is `GasConsumido` (read as `None`); a `"0"` in `TransporteInterrumpible` is a real zero. |
| `uydatos.inia` | INIA-GRAS, five stations: Salto Grande (default), Las Brujas, La Estanzuela, Tacuarembó and Treinta y Tres | Daily rain and temperatures, normals and anomalies; each series starts between 1965 and 1978 depending on the station | The day runs 9:00 to 9:00; a gap is null, not zero. Tacuarembó has no temperatures until October 1986 |
| `uydatos.inumet` | INUMET, national network | Hourly observations of temperature, rain, humidity, wind and pressure at seven national stations | The `estacion_id` column carries the name and **can carry a server error message**; the time is UTC, not local. |
| `uydatos.ina` | INA (Argentina), INFORM alert system (`alerta.ina.gob.ar`) | Level and flow of the Uruguay River on the Prefecture scales (Salto Grande upstream/downstream and Concordia, since 1931), with upload date | The id is the **series**, not the station: by name you can read station 283 "CONCORDIA (DNCPVN-61…)", which is in Brazil. The API does not validate the range (200 with an empty body) and does not declare the unit; Concordia's flow (928) runs 3.5 months late and the cache chain serves old versions on the first query of the day. |
| `uydatos.dinagua` | DINAGUA, Hydrological Observatory (`ambiente.gub.uy/dinagua-obh/api`) | Level and flow of 106 river stations across the country (Negro, Santa Lucía, Cuareim, Yí, Laguna Merín...) from six providers, and OSE's reserves; about 6 days | **One station arrives split into one-day pieces that repeat** (662 series are 106 stations; 3 of 803 readings repeated with a different value). `-999.0` means no data, not a level. Height **is not comparable between stations** (the zero changes) and none is called "río Negro": they are searched by place. |
| `uydatos.inumet_avisos` | INUMET, `inumet.gub.uy/tiempo/avisos` | Current weather warnings (site JSON, no history) | The text is escaped twice and `&nbsp;` acts as a paragraph separator; `active` is text; `due_date` has no time. An empty list does not prove calm: it is what the site publishes. No zones or colours are inferred. |
| `uydatos.diea_tierra` | MGAP-DIEA, "Land price" series (open data catalogue) | Farm sales and leases of 10 hectares or more by department and semester, with USD amount, area and contracts | The sales CSV does not carry the department and splits decimals; semester 999 means no data; a missing row is not a zero |
| `uydatos.diea_anuario_existencias` | MGAP-DIEA, Statistical Yearbook of Agriculture 2026, Table 10 (XLSX from the Download Center) | Cattle and sheep stocks by agricultural year and department, in thousands of head, as of 30 June (2018–2025) | The XLSX is print-formatted: merged title, header with column A blank, and two blocks (cattle and sheep) with departments in different order; 2018 totals are off by 1 from the department sum; the source sheet declares no licence. [Source measurements](docs/2026-12-24-diea-anuario-mapa.md) |
| `uydatos.bps_valores` | BPS, historical values (`bps.gub.uy`) | National minimum wage, BPC, BFC and UR month by month since 1992 | A year with no data returns the current table with no error; the server responds gzip without being asked; before 1993 the values are in `N$` |
| `uydatos.bps_observatorio` | BPS, "BPS en Cifras" Observatory (JSON API) | Menu, panels and indicators (pensions, contributors) of the dashboard | Of the 118 blocks in the panels only 16 return data and the rest list an empty array; `pagina` does not always paginate; the values in `datos` are heterogeneous and are not converted |
| `uydatos.dgi_vencimientos` | DGI, general due-date calendar (`gub.uy/direccion-general-impositiva`) | The dates of each obligation for the year (CEDE, NO CEDE and by tax) with the resolution of each extension | The month is in the column and the `data-title` is offset; the asterisk restarts at each ordinal; no update date |
| `uydatos.dgi_tasas` | DGI, monthly interest rates (`gub.uy/direccion-general-impositiva`) | Late payment (Art. 94), payment facilities (Art. 33) and reduced, month by month for the current year | The table carries the whole year in advance; the period comes from the validity "01 al 31.01.2026"; the value is a percentage with a comma; history is only in the `.ods` files |
| `uydatos.impo_valores` | IMPO, `impo.com.uy/valores` | UR, URA and CRA month by month since 1974, with their decrees | The HTML leaves cells unclosed, there are 9 typos from the source, before 1993 the values are in `N$` and the CRA does not always come from the CPI |
| `uydatos.presupuesto_montevideo` | Municipality of Montevideo, 2025 budget statement (CKAN) | Revenue and expenditure for the fiscal year, with decimal amounts and provenance | Collected is not authorized; for expenditure, `monto_incorporado` does not establish payment. Negative amounts are valid. [Source measurements](docs/2026-12-18-presupuesto-montevideo.md) |
| `uydatos.impo_normas` | IMPO, open data JSON | The official text of a norm by type, year and number, with its articles | A non-existent number answers `200` with HTML (not 404), the JSON is `ISO-8859-1` and text search does not exist as JSON: `/bases/search` redirects to Google CSE and `/bases` is HTML |
| `uydatos.inac_faena_semanal` | INAC, weekly slaughter by species (site XLSX) | Heads slaughtered per week in licensed plants: cattle (steers, cows, heifers, calves, bulls) and sheep (lambs, wethers, rams, hoggets, ewes), since 2005 | Five rows with inconsistent dates (one ends on 2015-01-02), four half-head cells, 32 blanks in Ovinos and four totals that do not add up their categories; only two sheets, no pigs |
| `uydatos.inac_dressing_semanal` | INAC, weekly weights, yield and dressing series (site XLSX) | Average weight, 3rd/4th yield and the dressing gap by week, category (steers, cows) and establishment, since 2013-09 | The `Grafico` sheet is a truncated pivot for steers only; `Dressing` is `R4/R3 − 1` (negative), not the percentage; `Semana`, `Año`, `Trimestre` and `Mes` do not match the date; «TOTAL» and «Total», repeated keys and yields holding weight values |
| `uydatos.inac_hacienda` | INAC, monthly cattle price series (site XLSX) | Prices for steer, cow, heifer and sheep in USD per kilo, month by month since 1998 | The Date column does not match Year and Month; the month comes as `Set` and `set`; "en pie" and "en 4ta balanza" are not comparable |
| `uydatos.inac_imex_semanal` | INAC, weekly meat export series (site XLSX) | Weekly exports of beef, sheep meat and other products in million USD, thousand carcass-weight tonnes and USD/tonne, since 2002; it is the denominator of the RHE | Two header rows and three empty columns under OTROS PRODUCTOS; "Ton PC" is thousands of tonnes; the sheet's update date (16/12) is earlier than the last week (19/12); 3 rows without sheep data are `None` | [Measurement](docs/2026-12-24-inac-imex-semanal.md) |
| `uydatos.inac_hacienda_semanal` | INAC, weekly cattle price series (site XLSX) | Weekly prices for steer, cow, heifer, lamb and sheep in USD per kilo, since 2000; "en pie", "en predressing", "en 4ta balanza" and "en gancho" | Five sheets with three layouts and up to 16,384 declared columns; a text date (`31/02/2021`) in steer is skipped and counted; `Sem_Fin` is not always six days later; "en pie" and "en 4ta balanza" are not comparable. [Source measurements](docs/2026-12-24-inac-hacienda-semanal.md) |
| `uydatos.inac_novillo_tipo` | INAC, monthly Novillo Tipo series 2007-2021 (site XLS) | Novillo Tipo value, cattle value and industrial value added in USD per head, month by month from 2007 to 2021 | It is an `.xls` with Excel serial dates; the total does not always add up the two parts (±1 USD in 22 of 180 months) and the series ends in 2021 |
| `uydatos.inac_rhe` | INAC, weekly Hacienda/Exportación (RHE) (site XLSX) | The steer and cow RHE (3-week moving average of fourth-scale cattle price over beef export income, in USD/kg carcass), week by week since 2005 | The dated URL `serie-rhe-DD-MM-YYYY.xlsx` changes every week and the date in the name is the week end; two header rows with merged cells; it is not the spot ACG nor the monthly `inac_hacienda`; INAC terms restrict redistribution, so it stays local-use |
| `uydatos.inac_novillo_tipo_2` | INAC, monthly Novillo Tipo 2.0 series (site XLS) | Novillo Tipo 2.0 value, cattle value and industrial value added in USD per head, month by month since 2022-01 | It is an `.xls` with Excel serial dates and an eight-row header; in 3 of 58 months the total does not match the two parts to the cent; the XLS reaches 2026-10 and the PDF 2026-11; INAC's terms restrict redistribution, so it is read locally. [Source measurements](docs/2026-12-24-inac-novillo-tipo-2.md) |
| `uydatos.inale_leche` | INALE, plant delivery and milk composition (site XLS) | Litres, kilos of solids, fat and protein of milk delivered to plants, month by month since 2002 | The URL changes every month; solids are a calculation; part of the series is estimated and does not say which months |
| `uydatos.inale_poder_compra` | INALE, milk purchasing power index (site XLSX) | Milk purchasing power in pesos and US dollars, base March 2014 and March 2024, month by month since 2014-03 | The URL changes with the upload year and month; two side-by-side blocks (pesos and US dollars) with identical headers and two bases, almost equal but different in 10 months; the header is on row 11 |
| `uydatos.inale_precio_industria` | INALE, industry selling price per milk equivalent (site XLSX) | Price per litre of milk equivalent (average, domestic market and export) in USD and pesos, with the exchange rate, month by month since 2016-01 | The "farm price" page linked it by mistake, with one more month than the industry page; the header is on row 13 and the date is in column B; the peso price is not always USD × exchange rate |
| `uydatos.inia_grilla` | INIA-GRAS, water balance grid (open data catalogue) | IBH, ANR and PAD per 30 km cell, by decade and month, since 2000 | The "ANR 2022" resource downloads the PAD file; 2003's IBH comes empty; the format changes between years; it is a model and there are no drought thresholds |
| `uydatos.ine_icc` | INE, Construction Cost Index spreadsheet (`www5.ine.gub.uy`) | The general ICCV, with public and private shares, month by month (the public series since 1976), base June 2023 = 100 | The long series is not the general index; there is an official version and one recalculated by the arbitration award; 2017 months were corrected |
| `uydatos.ine_ims` | INE, Wage Index spreadsheet (`www5.ine.gub.uy`) | The nominal IMS month by month since 1968, base July 2008 = 100 | It is an `.xls` with Excel serial dates; the last months come rounded; it does not discount inflation |
| `uydatos.ine_ipc` | INE, CPI spreadsheet (`www5.ine.gub.uy`) | National CPI month by month since 1937, base October 2022 = 100 | A missing month breaks the ratios and is rejected; the catalogue's mirrors are frozen |
| `uydatos.ine_ech` | INE, ECH spreadsheet (`www5.ine.gub.uy`) | Unemployment rate by geographic area (whole country, Montevideo, interior and two locality sizes), monthly, quarterly and annual, since 2006 | The sheet declares 16,384 columns and reading it without a bound asks for 1.8 GB; the three frequencies are stacked and the quarter is not recomputed from the rounded months; 22 revision notes |
| `uydatos.salto_grande` | Salto Grande Mixed Technical Commission (SOAP) | Hydrometeorological stations in the Uruguay River basin | The SOAP encoded array is called `item`: searching for `Estacion` gives an empty list with no error. |
| `uydatos.indec` | data.gob.ar series API | Argentina's national CPI, base Dec-2016 | The API keeps serving bases 2003 and 2008, discontinued. |
| `uydatos.ibge` | IBGE SIDRA API | Brazil's IPCA, index number | The table carries several variables; a variation read as an index raises no error. |
| `uydatos.compras` | ARCE (OCDS 1.1) | State awards since 2002: agency, items, quantity, price, unit, currency, procurement method; reference prices by product | **A single item is 77% of what was awarded in pesos in 2024** (and another 53% in 2025), with an impossible quantity × price. The total is quantity × price; tenders and cancellations are mixed in; the ZIP changes structure between years. **Two out of three awards carry no procurement method**, and the same product is declared in different units (a "box" of gloves at $0.14). Five municipalities do not appear as buyers in 2025. |
| `uydatos.ursea` | URSEA and ANCAP, open data catalogue | Fuel import parity price (PPI), its breakdown from FOB, and ANCAP's ex-plant price, compared month by month | It compares **tax-free against tax-free**; a window's PPI applies the following month; ANCAP's ex-plant file is an accumulated log with three date formats and 93 contradictory pairs (all gases); one PPI window ends before it starts; the "PPI to final consumer" resource was overwritten with another file. |
| `uydatos.ursea_sanciones` | URSEA, open data catalogue | Sanctions applied by URSEA to regulated companies in fuels, electricity, steam generators, energy efficiency and water and sanitation | The CSV resource says `marzo-2025` but is updated in place and shares its name with the XLSX and XML; two headers carry a trailing space, 4 dates arrive unreadable (`None` with the raw text alongside), `Moneda` mixes `Unidades Idexadas`, `-` and blanks, and `Sector` alternates `Electricidad` and `Combustibles Líquidos`. |
| `uydatos.parlamento` | Parliament of Uruguay | Senate and Chamber attendance by legislature (since 2005), bills introduced (since 1985), enacted laws, **information requests from the Chamber** (one by one, with their status) and the roster | There are 3 to 4 times more people than seats (the substitutes): a ranking without a minimum number of citations says nothing. There is no person identifier, so homonyms cannot be told apart. Every resource is called `csv`. |
| `uydatos.elecciones` | Electoral Court | Results by polling station (totals, votes by party, circuit plan) for the 2024 national election, the 2024 runoff and the 2025 departmental elections, and the 2026 BPS (social security board) elections by constituency and list | Observed votes are not in each station: they are counted in **special stations** with no registered voters or locality. Adding everything gives the final figure; a map by locality never matches the total. |
| `uydatos.ose` | OSE, its own CKAN (`datos.ose.com.uy`) | Drinking-water quality by locality and quarter: coliforms, E. coli, pH, turbidity, colour and odour, 2017-Q1 to 2025-Q4 complete | **The decimal separator splits by locality**: 35,062 of the 35,070 pH values with a dot are from Montevideo, and a reader that assumes only one loses 26% with no error. 93.7% of colour values are detection limits (`<5`), four rows carry the sign the wrong way round (`>0.2`) and pH reaches **251.0** on a 0 to 14 scale. |
| `uydatos.parlamento_comisiones` | Parliament, open data and committee pages | When each committee meets and with what agenda, what it has under study, its email and what was recorded in each minute | Who was received is not in the export: it is in the HTML, as free text. A cancelled hearing stays in the list |
| `uydatos.arce_llamados` | ARCE, government purchasing RSS | Current tenders with their deadline, the one closing first at the top, for the whole State or one office | The deadline is written inside the description, with HTML entities; a non-existent office answers with an empty RSS |
| `uydatos.rupe` | ARCE (RUPE), open data catalogue | Whether a RUT or an ID is in the supplier registry, and with what status | Identification goes in digits only: with dots the filter returns zero rows. The current one is the highest month by resource name |
| `uydatos.senaclaft_pep` | SENACLAFT, open data catalogue | Whether an ID is on the Politically Exposed Persons list, and with what position | ID in digits only: with dots and a dash it returns zero rows, which reads as "not a PEP" |
| `uydatos.sanciones` | Consumer Defence (SIPC), open data catalogue | Sanctions applied to companies by Consumer Defence | The resource name is not the file name and the `rut` comes padded. Since 2026-11, **1,738 of 1,835 RUTs come in scientific notation** (Excel lost digits): they are returned as `None`, never rebuilt. |
| `uydatos.limites` | INE, via IDE and MIDES (WFS) | The 19 departments and 652 localities, with 2023 population and dwellings, and which one a point falls in | There are 20 department polygons: one is the **disputed border** with Brazil, with Artigas's code. Without `srsName=EPSG:4326` the layer arrives in metres and no point falls inside. |
| `uydatos.capas` | DINAGUA, Environment, MTOP and PMB (WFS) | Basins (5 levels), protected areas, beaches, resort plans, navigable waters, lagoons and irregular settlements | The "balnearios" layer is **1,110 plans of 206 resorts** and carries owners' names, which are not requested. The settlements are a **2014** snapshot. |
| `uydatos.censo` | INE, 2023 Census tables (XLSX) | Official population by department (table 12) and by locality (table 13), weighted data | The cartographic layer carries another figure for the same locality (Salto: 112,527 here, 114,043 in the layer), and the localities of a department do not add up to its row in table 12. |
| `uydatos.ideuy` | IDE.uy (direcciones.ide.uy) | Coordinates of an address or corner, with their quality | For what it cannot find it returns the town centre, a neighbouring door or another street, with no error. |
| `uydatos.rut` | Offline | Check digit of RUT and ID | Excel turns the RUT into a float and eats the leading zero. |
| `uydatos.semanas` | Offline | ISO 8601 weeks (`W41`) | 2027-01-01 is `2026-W53`. |
| `uydatos.feriados` | Offline (laws in IMPO) | National holidays (paid, working, moved) and business days | 2027-05-18 is a Tuesday: the holiday is observed on Monday the 17th. "Business day" has two definitions and both are returned. |
| `uydatos.catalogo` | catalogodatos.gub.uy (CKAN) | Current URLs of a dataset's resources | Download URLs change when the agency re-uploads a file. |
| `uydatos.observatorio` | MIDES, Social Observatory on gub.uy | The 1,264 live social indicators (poverty, employment, education, housing...), with their sheet: unit, source and calculation | **The catalogue's copy stayed in 2019**; the live page reaches 2024. Two number formats (older pages use a decimal dot and are rejected), `-` and `.` mean "no data", "Total" rows are mixed in and department maps show a single year. |
| `uydatos.mides` | MIDES, open data catalogue | The 1,869 indicators of the organisation, all with the same shape: free dimension and `year, value` at the end | The CSV comes in **cp1252**, not UTF-8: reading it wrong turns `ñ` into garbage and does not fail. |
| `uydatos.hojas` | The file you give it (optional: `openpyxl` and `xlrd`) | The rows of an XLSX or XLS spreadsheet, with values already typed | The `formato` the catalogue declares lies: **23 of 24** "XLS" resources are XLSX. The engine comes from the file signature, not from the metadata. |
| `uydatos.aliviaderos` | Montevideo city council | Level sensors at the Punta Carretas storm overflows, Montevideo | They are not overflows but three level sensors; the tide stopped reporting in 2026, some instants have two different values, and the 24 h view URL is misspelled in the catalogue (it returns JSON). |
| `uydatos.arce_adjudicaciones` | ARCE, RSS feed and detail page | Government procurement awards for the current year | The RSS cuts off at 1,000 publications without warning (without filtering by office it's four days); the amount can be a rate (1.00 HOUR) rather than the contract; a foreign supplier has no RUT. |
| `uydatos.arroyos_montevideo` | Montevideo city council, monitoring | Water quality in Montevideo's streams | The source does not declare units, carries 32 of the 65 points of the sheet, `nombre_arroyo` is the name of the basin's watercourse, ISCA is missing in 380 of 1,146 rows, and its last datum is from July 2026. |
| `uydatos.efluentes_im` | Montevideo city council, SECCA | Monitoring of industrial effluents in Montevideo | A number is sometimes the detection limit and a 0 in a metal means «not detectable» (the metadata says so), the schema changed 12 times, and there are files in cp1252, in UTF-8 and with broken text at the source. |
| `uydatos.espacios_culturales` | Montevideo city council | Libraries, museums, theatres and other cultural venues in Montevideo, and the nearest ones to a point | 183 of the 249 rows are decentralized venues: without filtering by type, the nearest one is rarely a library or a museum. There is no schedule or opening hours, and the source declares no licence. [Source measurements](docs/2026-12-23-espacios-culturales.md) |
| `uydatos.ciclovia` | Montevideo city council | Bicycles per hour and direction on one Montevideo bike lane, since August 2024 | It is **a single** counting point. A day with no rows is not a day with no bicycles (51 in 2025), and 217 daytime hours at zero look like camera outages. |
| `uydatos.limnigrafos` | Montevideo city council | Water level at two stations, measured by limnigraphs | Each station's zero is a floor (the one at Ejido y La Paz changed in 2025), there are whole years with a flat line and gaps of weeks; the unit is not declared. |
| `uydatos.lluvia_montevideo` | Montevideo city council, Montevideo Meteorological Network | Rain gauge network of the Montevideo city council | The value is a daily accumulation that resets at 00:00 (do not add it up), the unit is not declared, and the years 2019 to 2023 are .rar. |
| `uydatos.opp_fdi` | OPP, FDI execution dashboard | Project portfolio of the Interior Development Fund (FDI) by department | A department or year with no data returns a valid page with everything at 0; a month not yet finished comes as 0 rather than empty; OPP funding is not the cost of the work. |
| `uydatos.ose_consumo` | OSE | Water and sewerage consumption and connections by department and tariff | Seven negative consumptions and two zeros; connections come with a fifth tariff «Otros»; sanitation does not publish Montevideo; month × department × tariff combinations are missing, and «fecha_foto» is the extraction day, not the month. |
| `uydatos.ose_reservas` | OSE | Daily water reserves of the Metropolitan System (Paso Severino and Canelón Grande) | `-1` is no data (neither zero nor a number), Canelón Grande and the metropolitan total do not exist before 2022, and the data file name changed between 15 and 17/12. |
| `uydatos.ose_metropolitano` | OSE | Measured conductivity, and estimated chlorides and sodium, of the Metropolitan System water, daily since 2023 | Conductivity is measured; **chlorides and sodium are estimated** from it. Some published sodium values are negative, and between January and April 2026 the estimates do not follow the published formula. |
| `uydatos.playas_montevideo` | Montevideo city council, SECCA | Water monitoring at Montevideo's beaches | Pocitos has two points, an empty cell is not measured, cyanobacteria is text, and enterococci are not useful for control: the source does not publish each beach's authorisation. |
| `uydatos.polen` | Montevideo city council and Facultad de Ciencias, Udelar | Pollen and fungal spores in Montevideo's air | An empty cell is not zero, each date covers a 24 to 144 h window with gaps of months, the `otras` column changes meaning, and the row's level is not always the maximum of its groups. |
| `uydatos.residuos_playas_im` | Montevideo city council | Waste removed from Montevideo's beaches, in kg per month | Three repeated (month, beach) pairs that must not be added (one copies the previous month), kg estimated from bags, and 8 of 25 names that do not match the water monitoring. |
| `uydatos.funcionariado_im` | Montevideo city council (CKAN) | Active staff by year: demographics by sex and age bracket, and employment links by department, grade and contract type | Monthly totals differ between the two tables (2026-01: 7,977 vs 7,998); year and table come from the resource name, and a missing combination is not a zero. [Source measurements](docs/2026-12-21-funcionariado-im.md) |
| `uydatos.ine_ippn` | INE, Producer Price Index spreadsheet (`www5.ine.gub.uy`) | Producer prices of domestic products month by month since 2024-10, overall and 60 ISIC codes, base October 2024 = 100 | Some months come as text (`set-26`) and statistical secrecy is `(s)`, which is not a zero |
| `uydatos.miem_electricidad` | Ministry of Industry, Energy and Mining, National Energy Directorate (catalogue) | Electricity generation by source and year since 1965, in GWh: fossil, biomass, hydro, wind, solar and total | The CSV is latin-1 (`AÑO`), and an empty biomass, wind or solar cell means no data, not zero |
| `uydatos.ute` | UTE, 2026 tariff schedule and holidays (offline) | Hourly bands (punta, llano, valle) and energy cost of a UTE portal hourly CSV, for TRS, TRD and TRT | The days without punta are the 15 dates UTE publishes (including working holidays), not the 5 paid ones; peak hours start at 17, 18 or 19, and the schedule excludes VAT. [Measurement](docs/2026-12-31-ute.md) |
| `uydatos.mtop_omnibus` | Ministry of Transport, National Transport Directorate (catalogue) | Intercity and international bus timetables, stop by stop, with their validity period | The CSV is cp1252, `Id.Turno` does not identify a row and `Fe` in `Dias` means public holiday |
| `uydatos.tanques_im` | Montevideo city council | Level of the tanks in Montevideo's sanitation network | A 0 is not an empty tank (Viera records 0 in all its readings), the unit is not declared, and the semester weighs 47 MB: it is read in streaming. |
| `uydatos.camara_granos` | Cámara Mercantil de Productos del País, cereals and oilseeds board (site XLSX) | Price per tonne in US$ for wheat, corn, sorghum, oats, barley, sunflower, soy, canola and their products, placed in Montevideo, Nueva Palmira or at the establishment, twice a week | The dated URL (`AAAA.MM.DD_MIERCOLES.xlsx`) changes twice a week and the page stacks every year; the weekday label lies (2026-02-17 is a Tuesday and says Miércoles); there are no empty cells for «no price» but «Nominal», 5- and 6-asterisk marks and `180/190` ranges; a 180190 in U6 is not corrected. [Source measurements](docs/2026-12-24-camara-granos.md) |
| `uydatos.camara_raciones` | Cámara Mercantil de Productos del País, compound feed (site XLSX) | Price per kilo in US$ of 20 feeds (poultry, pigs, calves, dairy, rams, horses), pickup at plant | The URL is `AAAA.MM.DD.xlsx` (2025 has a trailing hyphen); cells are text `USD 0.492` or comma decimals; `USD 0.000` is a published zero; `2026-09-25` is duplicated; only the `ESPAÑOL` sheet is read; GET may return WAF HTML. [Source measurements](docs/2026-12-24-camara-raciones.md) |
| `uydatos.anep_egresos` | ANEP, Education Observatory (XLSX) | Public education graduates by department and year: 6th grade of Primary (2015–2025), Lower Secondary (2017–2025) and Upper Secondary/Bachillerato (2018–2025) | Primary carries Excel float artifacts (rounded only within 1e-6 of an integer), the years 2020 and 2021 come as «2020 (b)» and «2021 (b)», `MONTEVIDEO` is uppercase and totals are mixed with the 19 departments. [Source measurements](docs/2026-12-24-anep-egresos.md) |
| `uydatos.mef_deuda` | Ministry of Economy and Finance, Debt Management Unit (UGD site) | Central Government gross debt, financial assets (treasury liquidity and other assets) and net debt by period, in millions of USD, billions of UYU and % of GDP | The XLSX file name changes each quarter and is resolved from the page; labels sit in column B with leading spaces, there are 207 trailing empty columns, and the last `% of GDP` period carries a provisional ` (*)` |
| `uydatos.comap` | Ministry of Economy and Finance, COMAP (site XLSX) | Investment projects COMAP recommended for approval, one per row: company, tax ID, sector, ministry, decree and investment, since 2025 | It is the recommendation, not the approval nor the tax waived; a single project is 78% of the 2025 investment; that sheet declares 1,048,576 rows and holds 1,207; 2024 and earlier are PDF only. [Source measurements](docs/2026-12-30-comap.md) |

## Install

```sh
pip install uydatos
```

Requires Python 3.10 or later. The base package **has no dependencies**; reading spreadsheets needs
the extra:

```sh
pip install "uydatos[hojas]"
```

On Windows, if `python` is not on PATH (the Microsoft Store alias intercepts it), use
`py -3 -m venv .venv` or install Python from <https://www.python.org/downloads/>.

## Usage

Every module separates **download** (the only function that goes online) from **read** (which works
on the file on disk). That way what was downloaded stays exactly as it came, and what is read can be
verified again.

```python
from pathlib import Path
from uydatos import bcu

bcu.descargar(9800, "2025-01", "2026-09", Path("datos/bcu"))   # one XML per month
ui = bcu.leer_serie(Path("datos/bcu"), 9800)                    # {date: value}

ui_mensual = {f["mes"]: f["promedio"] for f in bcu.promedio_mensual(ui)}
bcu.a_pesos_de({"2025-01": 1000.0}, base="2026-09", ui=ui_mensual)  # constant pesos
```

```python
from uydatos.rut import validar_rut, validar_ci

validar_rut(12345678919.0)  # ('dv_ok_estructura_rara', '012345678919'): Excel had eaten the 0
validar_ci("1.234.567-2")    # ('valido', '12345672')
validar_ci("1.234.567-3")    # ('dv_no_valida', '12345673')
```

From the command line, every reader ships `bajar` plus a read or summary command: [the full
list](docs/cli.md) (in Spanish). Some also write CSV or JSON with `--formato`:
[which ones and how](docs/cli.md#csv-y-json) (in Spanish).

## Principles

A reader **rejects instead of fixing**: if the data breaks the contract it raises with the reason;
a gap is null and never zero; every figure can be cited. What these readers refuse to do —fill
gaps, turn an index into inflation, invent units, choose for you— and the rest of the rules are in
[design principles](docs/principios.md) (in Spanish).

## Demos

Four complete walkthroughs — an IPC adjustment, purchase prices, the river level and water's
decimal separator — that show the copy, its seal and a rejection case: see
[`demos/`](demos/README.md) (in Spanish).

## Personal data

`uydatos.sanciones` returns `razon_social` and `rut` of legal entities and, in some cases, of natural
persons: the file is public and sits in the open catalogue, but **what gets versioned and what gets
cross-referenced is not decided by the reader**. The repository does not publish that data.

## Tests

Offline, with test files: `pytest`. Against the real sources: `pytest -m red`. Once a week,
`uydatos.verificar` reports which source stopped reading or changed columns.
[How to run them and what each one measures](docs/tests.md) (in Spanish).

## Not official

`uydatos` is an independent project: **it does not belong to Agesic or to any public body**, and it does not speak for
the sources it reads. If a figure differs from the one the public body publishes, theirs prevails. Check the date of your
copy first, because some sources correct data they have already published; if the difference remains with today's file,
[open an issue](https://github.com/manusabbath-arch/uy-datos-abiertos/issues/new/choose).

## Data

This repository publishes **code**, not data. Each source has its own terms of use; data from
Uruguayan catalogues is published under Uruguay's Open Data Licence.

The docs site has one declared exception: the
[contract price adjustment calculator](https://manusabbath-arch.github.io/uy-datos-abiertos/ajuste-parametrico/)
(in Spanish) publishes INE's CPI, wage and construction cost series, cited and with their sha256. The
`docs` workflow downloads them when it publishes the site and they are not versioned here: a local `mkdocs build`
does not fetch them, and the calculator asks for the values by hand. To have them locally, run
`python scripts/generar_indices.py` first.

## How to cite

If you use `uydatos` in a work, cite the package with the information in
[`CITATION.cff`](CITATION.cff) (GitHub shows it under **Cite this repository**). The data is not
ours: each source has its own provider and licence, and `uydatos.origen` reads them from the source
so you can cite the data:

```sh
python -m uydatos origen ursea ex_planta
```

What was measured for each reader is in
[2026-12-21-licencias-medicion.md](docs/2026-12-21-licencias-medicion.md) (in Spanish).

## Contributing

There is [a guide](CONTRIBUTING.md) (in Spanish) with the package's rules and
[a template](docs/plantilla-lector.md) for writing a new reader, step by step. Issue and PR
templates cover reporting a bug or proposing a source. Every measurement, guide and plan is listed
in the [documents index](docs/README.md) (in Spanish).

## Security

To report a vulnerability, [see the policy](SECURITY.md). Only the latest published version
receives fixes.

## License

MIT. Use it, adapt it and share it; just keep the attribution notice.
