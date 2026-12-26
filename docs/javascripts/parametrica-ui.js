/* La página «Ajuste paramétrico»: arma el formulario y la nota. El cálculo está en parametrica.js.
 *
 * Todo texto entra al documento con textContent. Nada de lo que se escribe se guarda ni se envía.
 */
(function () {
  "use strict";

  const P = window.Parametrica;
  const raiz = document.getElementById("parametrica");
  if (!P || !raiz) return;

  const AVISO_IMS =
    "Es el índice general. Si tu pliego pide el IMS del sector privado o el laudo de tu rama, elegí «Otro índice».";
  let series = {};
  let filas = [];
  let cuenta = 0;

  function el(etiqueta, props, ...hijos) {
    const nodo = document.createElement(etiqueta);
    for (const [clave, valor] of Object.entries(props || {})) {
      if (clave in nodo) nodo[clave] = valor;
      else nodo.setAttribute(clave, valor);
    }
    nodo.append(...hijos);
    return nodo;
  }

  function campo(texto, control) {
    return el("label", { className: "pm-campo" }, el("span", {}, texto), control);
  }

  const entrada = (props) => el("input", { type: "text", autocomplete: "off", ...props });
  const numero = (props) => entrada({ inputMode: "decimal", ...props });

  const precio = numero({ placeholder: "100.000,00" });
  const moneda = el("select", {}, el("option", { value: "$" }, "$"), el("option", { value: "U$S" }, "U$S"));
  const datos = {
    proveedor: entrada({}),
    organismo: entrada({}),
    contrato: entrada({ placeholder: "Licitación, compra o contrato" }),
    periodo: entrada({ placeholder: "Factura o período que se ajusta" }),
  };
  const cajaFilas = el("div", {});
  const suma = el("p", { className: "pm-suma" });
  const resultado = el("div", { className: "pm-resultado" });
  resultado.setAttribute("aria-live", "polite");
  const nota = el("pre", { className: "pm-nota" });
  const copiado = el("span", { role: "status" });
  const cajaNota = el("div", { hidden: true });

  function selectorMes(serie, elegido) {
    const s = el("select", {}, el("option", { value: "" }, "Elegí…"));
    for (const mes of Object.keys(serie.valores).sort().reverse()) s.append(el("option", { value: mes }, mes));
    s.value = elegido && elegido in serie.valores ? elegido : "";
    return s;
  }

  function nuevaFila(inicial) {
    const disponibles = Object.entries(series).filter(([, s]) => s.disponible);
    const n = ++cuenta;
    const fila = { caja: el("fieldset", { className: "pm-fila" }) };
    fila.tipo = el(
      "select",
      {},
      ...disponibles.map(([clave, s]) => el("option", { value: clave }, s.nombre)),
      el("option", { value: "manual" }, "Otro índice (valores a mano)"),
      el("option", { value: "fija" }, "Parte fija, sin ajuste")
    );
    fila.peso = numero({ placeholder: "80" });
    const quitar = el("button", { type: "button", className: "pm-quitar" }, "Quitar");
    quitar.setAttribute("aria-label", `Quitar el componente ${n}`);
    const detalle = el("div", { className: "pm-detalle" });
    const aviso = el("p", { className: "pm-aviso" }, AVISO_IMS);
    fila.caja.append(
      el("legend", {}, "Componente"),
      campo("Índice", fila.tipo),
      campo("Peso (%)", fila.peso),
      detalle,
      aviso,
      quitar
    );

    fila.dibujar = (previo = {}) => {
      detalle.replaceChildren();
      const tipo = fila.tipo.value;
      aviso.hidden = tipo !== "ims";
      if (tipo === "fija") return;
      if (tipo === "manual") {
        fila.nombre = entrada({ placeholder: "Laudo grupo 19, IMS privado…" });
        fila.base = numero({});
        fila.ajuste = numero({});
        detalle.append(
          campo("Nombre del índice", fila.nombre),
          campo("Valor base", fila.base),
          campo("Valor del ajuste", fila.ajuste)
        );
        return;
      }
      fila.base = selectorMes(series[tipo], previo.base);
      fila.ajuste = selectorMes(series[tipo], previo.ajuste);
      detalle.append(campo("Mes base", fila.base), campo("Mes del ajuste", fila.ajuste));
    };

    if (inicial) {
      // Un índice que no se pudo cargar pasa a «Otro índice», nunca a una serie distinta.
      fila.tipo.value = series[inicial.tipo]?.disponible ? inicial.tipo : "manual";
      fila.peso.value = inicial.peso || "";
    }
    fila.dibujar(inicial);
    // «input» y no «change»: tiene que redibujar antes de que el evento suba a `raiz` y recalcule.
    fila.tipo.addEventListener("input", () => fila.dibujar());
    quitar.addEventListener("click", () => {
      filas = filas.filter((f) => f !== fila);
      fila.caja.remove();
      actualizar();
      agregar.focus();
    });
    filas.push(fila);
    cajaFilas.append(fila.caja);
  }

  /** Lo que dice una fila: el componente para el cálculo y lo que hay que citar de él. */
  function leerFila(fila, n) {
    const tipo = fila.tipo.value;
    const serie = series[tipo];
    const nombre =
      tipo === "fija" ? "Parte fija" : serie ? serie.nombre : fila.nombre.value.trim() || `Índice a mano ${n}`;
    const c = { nombre, fija: tipo === "fija", serie, peso: P.leerNumero(fila.peso.value, `peso de ${nombre}`) };
    if (c.fija) return c;
    if (serie) {
      if (!fila.base.value || !fila.ajuste.value) throw new P.Rechazo(`Falta elegir los meses de ${nombre}.`);
      c.mesBase = fila.base.value;
      c.mesAjuste = fila.ajuste.value;
      c.base = P.valorDe(serie, c.mesBase);
      c.ajuste = P.valorDe(serie, c.mesAjuste);
    } else {
      c.base = P.leerNumero(fila.base.value, `valor base de ${nombre}`);
      c.ajuste = P.leerNumero(fila.ajuste.value, `valor del ajuste de ${nombre}`);
    }
    return c;
  }

  function textoNota(p0, componentes, r) {
    const $ = moneda.value;
    const l = ["AJUSTE PARAMÉTRICO DE PRECIO", ""];
    for (const [rotulo, control] of [
      ["Proveedor", datos.proveedor],
      ["Organismo", datos.organismo],
      ["Contrato", datos.contrato],
      ["Factura o período", datos.periodo],
    ]) {
      if (control.value.trim()) l.push(`${rotulo}: ${control.value.trim()}`);
    }
    if (l.length > 2) l.push("");
    l.push(`Precio original (P0): ${$} ${P.mostrar(p0)}`);
    l.push(`Precio ajustado (P1): ${$} ${P.mostrar(r.ajustado)}`);
    l.push(`Coeficiente: ${P.mostrar(r.coeficiente)} (${P.mostrar(r.variacion)} %)`, "");
    l.push("Fórmula: P1 = P0 × Σ (peso × índice del ajuste / índice base)", "");
    componentes.forEach((c, i) => {
      l.push(`${i + 1}. ${c.nombre}, peso ${P.mostrar(c.peso)} %`);
      if (!c.fija) {
        l.push(`   Base${c.mesBase ? " " + c.mesBase : ""}: ${P.mostrar(c.base)}`);
        l.push(`   Ajuste${c.mesAjuste ? " " + c.mesAjuste : ""}: ${P.mostrar(c.ajuste)}`);
      }
      l.push(`   Cociente ${P.mostrar(r.pasos[i].cociente)}; aporte ${P.mostrar(r.pasos[i].aporte)}`);
      for (const mes of new Set([c.mesBase, c.mesAjuste])) {
        if (c.serie && c.serie.notas[mes]) l.push(`   Nota del INE para ${mes}: ${c.serie.notas[mes]}`);
      }
    });
    l.push("", "Los cocientes y aportes se muestran con 6 decimales.");
    l.push("La cuenta usa los valores completos y redondea solo al final, a 2 decimales.", "", "Fuentes:");
    const citadas = new Map(componentes.filter((c) => c.serie).map((c) => [c.serie.sha256, c.serie]));
    for (const s of citadas.values()) {
      l.push(`- ${s.fuente} (base ${s.base}).`, `  Descargado el ${s.bajado.slice(0, 10)}; sha256 ${s.sha256}`);
      l.push(`  ${s.url}`);
    }
    for (const c of componentes) {
      if (!c.fija && !c.serie) l.push(`- ${c.nombre}: valores cargados por quien hizo la cuenta, sin verificar.`);
    }
    if (componentes.every((c) => c.fija)) l.push("- Ninguna: la fórmula no usa índices.");
    l.push("", "La fórmula, los índices y los meses que valen son los del pliego o contrato.");
    l.push("Calculado con uydatos: https://manusabbath-arch.github.io/uy-datos-abiertos/ajuste-parametrico/");
    return l.join("\n");
  }

  function actualizar() {
    copiado.textContent = "";
    try {
      const p0 = P.leerNumero(precio.value, "precio original");
      const componentes = filas.map((f, i) => leerFila(f, i + 1));
      const r = P.calcular(p0, componentes);
      suma.textContent = "Los pesos suman 100 %.";
      resultado.replaceChildren(
        el("span", { className: "pm-rotulo" }, "Precio ajustado"),
        el("strong", {}, `${moneda.value} ${P.mostrar(r.ajustado)}`),
        el("span", {}, `Coeficiente ${P.mostrar(r.coeficiente)} (${P.mostrar(r.variacion)} %)`)
      );
      nota.textContent = textoNota(p0, componentes, r);
      cajaNota.hidden = false;
    } catch (e) {
      if (!(e instanceof P.Rechazo)) throw e;
      suma.textContent = "";
      // Sin resultado viejo a la vista: un número que ya no corresponde a lo escrito es peor que ninguno.
      resultado.replaceChildren(el("span", {}, e.message));
      nota.textContent = "";
      cajaNota.hidden = true;
    }
  }

  function vaciar() {
    filas = [];
    cajaFilas.replaceChildren();
  }

  function ejemplo() {
    const haceUnAnio = (mes) => `${Number(mes.slice(0, 4)) - 1}${mes.slice(4)}`;
    vaciar();
    for (const [tipo, peso] of [["ims", "80"], ["ipc", "20"]]) {
      const ultimo = Object.keys(series[tipo].valores).sort().pop();
      nuevaFila({ tipo, peso, base: haceUnAnio(ultimo), ajuste: ultimo });
    }
    precio.value = "100.000,00";
    actualizar();
  }

  const agregar = el("button", { type: "button", className: "md-button" }, "Agregar componente");
  agregar.addEventListener("click", () => {
    nuevaFila();
    actualizar();
    filas[filas.length - 1].tipo.focus();
  });

  const copiar = el("button", { type: "button", className: "md-button md-button--primary" }, "Copiar nota");
  copiar.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(nota.textContent);
      copiado.textContent = "Nota copiada.";
    } catch {
      copiado.textContent = "El navegador no dejó copiar: seleccioná el texto de la nota.";
    }
  });
  const imprimir = el("button", { type: "button", className: "md-button" }, "Imprimir");
  imprimir.addEventListener("click", () => window.print());

  function armar(aviso) {
    const botonera = el("div", { className: "pm-botones" }, agregar);
    if (["ims", "ipc"].every((c) => series[c] && series[c].disponible)) {
      const ver = el("button", { type: "button", className: "md-button" }, "Ver un ejemplo");
      ver.addEventListener("click", ejemplo);
      botonera.append(ver);
    }
    cajaNota.append(
      el("h2", {}, "Nota para presentar"),
      nota,
      el("div", { className: "pm-botones" }, copiar, imprimir, copiado)
    );
    raiz.replaceChildren(
      ...(aviso ? [el("p", { className: "pm-aviso", role: "status" }, aviso)] : []),
      el("div", { className: "pm-precio" }, campo("Precio original", precio), campo("Moneda", moneda)),
      cajaFilas,
      suma,
      botonera,
      resultado,
      el(
        "details",
        {},
        el("summary", {}, "Datos para la nota (opcional)"),
        el(
          "div",
          { className: "pm-detalle" },
          campo("Proveedor", datos.proveedor),
          campo("Organismo", datos.organismo),
          campo("Contrato", datos.contrato),
          campo("Factura o período", datos.periodo)
        )
      ),
      cajaNota
    );
    nuevaFila({ tipo: "ims" });
    nuevaFila({ tipo: "ipc" });
    raiz.addEventListener("input", actualizar);
    actualizar();
  }

  fetch(raiz.dataset.indices)
    .then((r) => {
      if (!r.ok) throw new Error(String(r.status));
      return r.json();
    })
    .then((d) => {
      series = d.series;
      const faltan = Object.values(series).filter((s) => !s.disponible).map((s) => s.nombre);
      return faltan.length
        ? `No se pudieron cargar estos índices: ${faltan.join("; ")}. Podés poner sus valores a mano con «Otro índice».`
        : "";
    })
    .catch(() => {
      series = {};
      return "Los índices del INE no están cargados en esta copia del sitio. Podés poner los valores a mano.";
    })
    .then(armar);
})();
