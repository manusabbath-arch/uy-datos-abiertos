# Diseño: calculadora de ajuste paramétrico

Aprobado el 2026-12-25. Contexto y mercado: `docs/2026-12-25-micro-apps.md`.

**Para qué.** Difundir uydatos con una herramienta que un proveedor del Estado pueda usar sin saber programar.

**Qué hace.** Precio, componentes (índice, peso, mes base, mes del ajuste) → precio ajustado, cálculo y nota citable.

**Reglas.** `P1 = P0 × Σ (peso × ajuste / base)`; pesos que suman exactamente 100 %; un mes inexistente se rechaza;
un solo redondeo, al final; un índice que no cargó pasa a carga manual, nunca a otra serie; nada sale del navegador.

**No hace.** Leer pliegos, umbrales y topes, laudos, dólar del BCU (sus términos prohíben redistribuir), cuentas,
cobros ni analítica. No debe parecer oficial del INE.

**De dónde salen los índices.**

| Opción | A favor | En contra |
|---|---|---|
| **Se cargan al publicar (elegida)** | Cómoda y muestra el paquete trabajando | Publica series sin licencia declarada |
| Los escribe la persona | No publica datos | Incómoda; muestra poco |
| Programa local | Respeta «código, no datos» | Solo llega a quien usa Python |

**Piezas.** `scripts/generar_indices.py` (lectores → JSON), `docs/javascripts/parametrica.js` (cuenta exacta),
`docs/javascripts/parametrica-ui.js` (formulario y nota), `docs/ajuste-parametrico.md`, `.github/workflows/docs.yml`.
