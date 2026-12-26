/* Cálculo del ajuste paramétrico: P1 = P0 × Σ (peso × índice del ajuste / índice base).
 *
 * Sin dependencias y sin flotantes: todo son fracciones de BigInt y se redondea una sola vez, al final.
 * Lo que no cierra se rechaza con el motivo; nada se estima. Lo prueba tests/test_parametrica.py con Node.
 */
(function (raiz) {
  "use strict";

  class Rechazo extends Error {}

  const DECIMAL = /^\d+(\.\d+)?$/;

  /** Texto decimal con punto («120.19») a fracción [numerador, denominador]. */
  function fraccion(texto, donde) {
    if (!DECIMAL.test(texto || "")) throw new Rechazo(`Falta un número en ${donde}.`);
    const [entero, resto = ""] = texto.split(".");
    return [BigInt(entero + resto), 10n ** BigInt(resto.length)];
  }

  function positiva(texto, donde) {
    const f = fraccion(texto, donde);
    if (f[0] === 0n) throw new Rechazo(`${donde}: tiene que ser mayor que cero.`);
    return f;
  }

  const sumar = (a, b) => [a[0] * b[1] + b[0] * a[1], a[1] * b[1]];
  const por = (a, b) => [a[0] * b[0], a[1] * b[1]];
  const entre = (a, b) => [a[0] * b[1], a[1] * b[0]];

  /** Fracción a texto con `n` decimales, mitad hacia arriba (en valor absoluto). */
  function redondear([num, den], n) {
    const negativo = num < 0n;
    const abs = negativo ? -num : num;
    const unidades = (2n * abs * 10n ** BigInt(n) + den) / (2n * den);
    const digitos = unidades.toString().padStart(n + 1, "0");
    return (negativo && unidades > 0n ? "-" : "") + digitos.slice(0, -n) + "." + digitos.slice(-n);
  }

  /** Lo que escribe una persona en Uruguay: coma decimal y punto de miles. Devuelve texto con punto decimal. */
  function leerNumero(escrito, donde) {
    const t = String(escrito).trim();
    if (!t) throw new Rechazo(`Falta completar: ${donde}.`);
    if (!/^(\d+|[1-9]\d{0,2}(\.\d{3})+)(,\d+)?$/.test(t)) {
      throw new Rechazo(`${donde}: «${t}» no se entiende. Usá coma para los decimales, por ejemplo 1.234,56.`);
    }
    return t.replace(/\./g, "").replace(",", ".");
  }

  /** Texto con punto decimal a la forma uruguaya: 1234.5 → 1.234,5. */
  function mostrar(texto) {
    const [entero, resto] = texto.split(".");
    return entero.replace(/\B(?=(\d{3})+$)/g, ".") + (resto === undefined ? "" : "," + resto);
  }

  function valorDe(serie, mes) {
    const valor = serie.valores[mes];
    if (valor === undefined) {
      const meses = Object.keys(serie.valores).sort();
      throw new Rechazo(`${serie.nombre} no tiene ${mes || "ese mes"} (va de ${meses[0]} a ${meses[meses.length - 1]}).`);
    }
    return valor;
  }

  /**
   * `precio` y los campos de cada componente ({nombre, peso, fija, base, ajuste}) son textos con punto decimal.
   * Una parte fija no lleva índices: su cociente es 1.
   */
  function calcular(precio, componentes) {
    const p0 = positiva(precio, "el precio original");
    if (!componentes.length) throw new Rechazo("La fórmula necesita al menos un componente.");
    let pesos = [0n, 1n];
    let coeficiente = [0n, 1n];
    const pasos = componentes.map((c) => {
      const peso = positiva(c.peso, `el peso de ${c.nombre}`);
      const cociente = c.fija
        ? [1n, 1n]
        : entre(
            positiva(c.ajuste, `el índice del ajuste de ${c.nombre}`),
            positiva(c.base, `el índice base de ${c.nombre}`)
          );
      const aporte = por(por(peso, [1n, 100n]), cociente);
      pesos = sumar(pesos, peso);
      coeficiente = sumar(coeficiente, aporte);
      return { nombre: c.nombre, cociente: redondear(cociente, 6), aporte: redondear(aporte, 6) };
    });
    if (pesos[0] !== 100n * pesos[1]) {
      const suma = redondear(pesos, 6).replace(/\.?0+$/, "");
      throw new Rechazo(`Los pesos suman ${mostrar(suma)} %: tienen que sumar exactamente 100 %.`);
    }
    return {
      ajustado: redondear(por(p0, coeficiente), 2),
      coeficiente: redondear(coeficiente, 6),
      variacion: redondear([(coeficiente[0] - coeficiente[1]) * 100n, coeficiente[1]], 2),
      pasos,
    };
  }

  const api = { Rechazo, calcular, leerNumero, mostrar, valorDe };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.Parametrica = api;
})(typeof self !== "undefined" ? self : this);
