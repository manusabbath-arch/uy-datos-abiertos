# Protocolo experimental prerregistrado — UYDataFuzz Fase 1

Fecha: 2026-11-29. Rama `exp/uydatafuzz` @ 87aa625. Este protocolo se escribe ANTES de la
campaña sistemática (propiedades + mutaciones) y define qué cuenta como resultado.

## Estado honesto del descubrimiento (anti-minería)

Un probe exploratorio (L4 del feature doc) YA observó cinco hechos E1-E5 antes de este
protocolo. No se pretende «descubrirlos» con la campaña: la campaña mide si las propiedades
los capturan de forma GENERAL (no solo en el ejemplo puntual), busca clases nuevas, y cuantifica
con mutation score cuánto blindaje agregan las propiedades a la suite existente. E1-E5 se
cuentan como confirmados sólo tras la verificación independiente (T5).

## Claim (lo que el experimento juzga)

Propiedades derivadas de especificación + generadores Hypothesis + mutaciones deliberadas
encuentran defectos reales que la suite actual no cubre, a costo bajo y de forma reproducible;
y el paquete (propiedades + contraejemplos) es transferible a los otros repos.

## Métrica de veredicto (un juez, un norte)

Juez único: **defectos nuevos confirmados independientemente** (E1-E5 + lo que aparezca).
Métricas secundarias: mutation score de la suite vieja vs vieja+propiedades sobre los tres
módulos; delta de cobertura de línea de los tres módulos (informativa, nunca objetivo único).

## Criterios fijados ANTES de la campaña

- Éxito: (a) ≥ 1 defecto nuevo confirmado por el verificador independiente, y (b) ≥ 2
  mutantes que sobreviven a la suite vieja y mueren con las propiedades (hipótesis previa:
  TCC≠TCV y solape de `leer_serie` ya identificadas como huecos; si la campaña encuentra otros,
  mejor).
- Resultado negativo útil: si las propiedades no capturan E1-E5 de forma general (falsos
  negativos del enfoque), o si ningún mutante adicional muere, se registra así — no se ajustan
  las propiedades hasta que parezca.
- Kill de iteración (S6): máximo 2 iteraciones de mejora de generadores; se corta antes si una
  iteración completa no agrega ni una clase de contraejemplo nueva ni un mutante muerto nuevo.
- Iteración permitida: solo estrategias/generadores. Los oráculos y las propiedades en sí son
  intocables durante las iteraciones (S7: quedan fuera del alcance del «agente que mejora»);
  una propiedad solo se cambia si se demuestra que estaba MAL DERIVADA de la especificación,
  y el cambio se registra con su motivo en el Log.

## No-goals

- No arreglar el código de `uydatos` en esta fase: se registran contraejemplos y se agregan
  regresiones `xfail(strict)`; el fix es decisión del dueño del repo.
- No perseguir cobertura por sí misma; no agregar dependencias más allá de `hypothesis`
  (extra `test`, nunca producción); no tocar evaluadores ni tests reservados.
- No publicar/pushear: todo vive en la rama experimental local.

## Presupuesto

Tope del programa: USD 30 de gasto externo. Gasto externo hasta acá: 0 (solo rutas internas de
delegación). Sin APIs pagas; sin datos empresariales; sin ejecutar código externo no revisado.

## Oráculos: de dónde salen (rastreables)

- RUT: algoritmo y trampas documentados en el docstring de `rut.py` (pesos DGI, módulo 11,
  trampa del float de Excel); garantías algebraicas del mod 11 con pesos distintos (toda
  sustitución de un dígito y toda transposición de adyacentes desiguales se detectan).
- Cédula: algoritmo oficial (mod 10 por producto) — por diseño NO atrapa sustituciones por 5
  en la posición de peso 6; se registra como debilidad de la especificación, no como bug.
- BCU: contrato declarado en el docstring de `bcu.py` (status 1/codigoerror 0, una moneda por
  archivo, TCC==TCV, sin repetidos, conservación exacta fecha→valor).
- OSE: semántica del dataset medida en el docstring de `ose.py` (separador decimal por
  localidad, censura en campo aparte, muestra ≠ laboratorio, bordes del trimestre como
  intervalo).
