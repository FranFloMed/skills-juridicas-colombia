#!/usr/bin/env node
/**
 * generar_doc.js — Generador de documentos disciplinarios con identidad institucional.
 *
 *   node generar_doc.js <spec.json> <salida.docx>
 *
 * La idea: tú escribes SOLO el contenido jurídico en un JSON; la maquetación
 * (identidad, encabezado, barras de sección, tablas, firmas, constancias,
 * pie con paginación) la pone este script. Así no se reescribe el layout en
 * cada documento, que es donde se cuelan las inconsistencias entre piezas
 * del mismo expediente.
 *
 * Requiere: npm install docx   (si falta, el script lo dice y sale)
 *
 * MARCAS EN LÍNEA (dentro de cualquier "x"):
 *   **negrita**      → texto en negrita
 *   {{campo}}        → campo por diligenciar: se resalta en amarillo
 *   //cursiva//      → cursiva
 *
 * BLOQUES disponibles (campo "t"):
 *   seccion      {"t":"seccion","x":"1. OBJETO DE LA COMUNICACIÓN"}
 *   parrafo      {"t":"parrafo","x":"texto con **negrita** y {{campo}}"}
 *   vineta       {"t":"vineta","x":"ítem de lista"}
 *   cita         {"t":"cita","x":"«cargo formulado»"}        (sangrado + negrita)
 *   nota         {"t":"nota","x":"aclaración"}                (cursiva gris)
 *   pregunta     {"t":"pregunta","n":1,"x":"...","rta":"..."} (rta opcional; si falta, deja líneas)
 *   resuelve     {"t":"resuelve","o":"PRIMERO.","x":"..."}
 *   centrado     {"t":"centrado","x":"RESUELVE:"}
 *   tabla        {"t":"tabla","cols":["Norma","Texto"],"filas":[["a","b"]],"anchos":[3000,0]}
 *   firmas       {"t":"firmas","f":[{"rol":"...","n":"...","c":"...","cc":"..."}]}  (rejilla 2 col.)
 *   constancia   {"t":"constancia","nombre":"...","cc":"...","clase":"citacion|decision"}
 *   salto        {"t":"salto"}
 */

const fs = require("fs");
const path = require("path");

let D;
try {
  D = require("docx");
} catch (e) {
  console.error("Falta la librería 'docx'. Instálala con:\n  npm install docx");
  process.exit(1);
}
const {
  Document, Packer, Paragraph, TextRun, AlignmentType, BorderStyle, ShadingType,
  Table, TableRow, TableCell, WidthType, VerticalAlign, Footer, Header, PageNumber,
} = D;

// ---------- Identidad: la entrega el usuario en spec.empleador ----------
const DEF = {
  razon_social: "{{RAZÓN SOCIAL DEL EMPLEADOR}}",
  nit: "{{NIT}}",
  linea2: "",
  linea3: "",
  pie: "",
  encabezado: "CONFIDENCIAL — Documento de proceso disciplinario",
  fuente: "Calibri",
  colores: { primario: "1F2A44", acento: "8A8F98" },
  nota_firma: "",
};
const GREY = "6B7280", DARK = "1F2937", LIGHT = "F3F4F6", RULE = "D1D5DB", WHITE = "FFFFFF";
const PAGE_W = 12240, MARGIN = 1134;
const CONTENT_W = PAGE_W - MARGIN * 2;

// ---------- Marcas en línea → TextRun[] ----------
function inline(txt, base = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|\{\{[^}]+\}\}|\/\/[^/]+\/\/)/g;
  let last = 0, m;
  const push = (text, extra) => {
    if (!text) return;
    out.push(new TextRun({
      text,
      bold: extra.bold ?? base.bold ?? false,
      italics: extra.italics ?? base.italics ?? false,
      color: extra.color ?? base.color ?? DARK,
      size: base.size ?? 22,
      highlight: extra.highlight,
      font: base.font,
    }));
  };
  while ((m = re.exec(txt)) !== null) {
    push(txt.slice(last, m.index), {});
    const tok = m[0];
    if (tok.startsWith("**")) {
      const dentro = tok.slice(2, -2);   // puede traer campos: **{{nombre}}**
      if (dentro.includes("{{")) out.push(...inline(dentro, { ...base, bold: true }));
      else push(dentro, { bold: true });
    }
    else if (tok.startsWith("{{")) push(tok.slice(2, -2), { bold: true, color: "7A0C0C", highlight: "yellow" });
    else push(tok.slice(2, -2), { italics: true });
    last = m.index + tok.length;
  }
  push(txt.slice(last), {});
  return out.length ? out : [new TextRun({ text: "", size: base.size ?? 22 })];
}

// ---------- Helpers de bloque ----------
const P = (children, o = {}) => new Paragraph({
  alignment: o.align ?? AlignmentType.JUSTIFIED,
  spacing: { after: o.after ?? 140, before: o.before ?? 0, line: o.line ?? 276 },
  indent: o.indent,
  border: o.border,
  keepNext: o.junto,
  children,
});
const lineaPunteada = () => new Paragraph({
  spacing: { after: 40, line: 300 },
  border: { bottom: { style: BorderStyle.DOTTED, size: 4, color: "C7CBD1" } },
  children: [new TextRun({ text: "" })],
});
const lineaFirma = (before = 300, junto = false) => new Paragraph({
  spacing: { before, after: 0 },
  keepNext: junto,
  border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: DARK } },
  children: [new TextRun({ text: "" })],
});
const borde = (c = RULE) => ({
  top: { style: BorderStyle.SINGLE, size: 4, color: c },
  bottom: { style: BorderStyle.SINGLE, size: 4, color: c },
  left: { style: BorderStyle.SINGLE, size: 4, color: c },
  right: { style: BorderStyle.SINGLE, size: 4, color: c },
  insideHorizontal: { style: BorderStyle.SINGLE, size: 4, color: c },
  insideVertical: { style: BorderStyle.SINGLE, size: 4, color: c },
});
const sinBorde = {
  top: { style: BorderStyle.NONE }, bottom: { style: BorderStyle.NONE },
  left: { style: BorderStyle.NONE }, right: { style: BorderStyle.NONE },
  insideHorizontal: { style: BorderStyle.NONE }, insideVertical: { style: BorderStyle.NONE },
};
const celda = (hijos, { w, fill, valign = VerticalAlign.CENTER } = {}) => new TableCell({
  width: { size: w, type: WidthType.DXA },
  verticalAlign: valign,
  shading: fill ? { type: ShadingType.CLEAR, color: "auto", fill } : undefined,
  margins: { top: 60, bottom: 60, left: 110, right: 110 },
  children: Array.isArray(hijos) ? hijos : [hijos],
});

// ---------- Construcción ----------
function construir(spec) {
  const E = Object.assign({}, DEF, spec.empleador || {});
  E.colores = Object.assign({}, DEF.colores, (spec.empleador || {}).colores || {});
  const NAVY = E.colores.primario, GOLD = E.colores.acento;

  const kids = [];

  // Encabezado institucional
  kids.push(new Table({
    width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: [CONTENT_W], borders: borde(NAVY),
    rows: [new TableRow({ children: [new TableCell({
      width: { size: CONTENT_W, type: WidthType.DXA },
      shading: { type: ShadingType.CLEAR, color: "auto", fill: LIGHT },
      margins: { top: 100, bottom: 100, left: 160, right: 160 },
      children: [
        new Paragraph({ spacing: { after: 0, line: 252 }, children: [
          ...inline(E.razon_social + "  ", { bold: true, color: NAVY, size: 22 }),
          ...inline([E.nit, E.linea2].filter(Boolean).join("  ·  "), { size: 18 }),
        ] }),
        ...(E.linea3 ? [new Paragraph({ spacing: { after: 0, line: 252 }, children: [new TextRun({ text: E.linea3, color: GREY, size: 18 })] })] : []),
      ],
    })] })],
  }));

  // Título / subtítulo
  if (spec.titulo) kids.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 160, after: 40 },
    children: inline(spec.titulo, { bold: true, color: NAVY, size: 26 }) }));
  if (spec.subtitulo) kids.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 },
    children: inline(spec.subtitulo, { italics: true, color: GREY, size: 18 }) }));

  // Tabla de datos del expediente
  if (spec.datos && spec.datos.length) {
    const wL = spec.ancho_etiqueta || 3200, wR = CONTENT_W - wL;
    kids.push(new Table({
      width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: [wL, wR], borders: borde(),
      rows: spec.datos.map(([k, v]) => new TableRow({ children: [
        celda(new Paragraph({ spacing: { after: 0, line: 264 }, children: [new TextRun({ text: k, bold: true, color: NAVY, size: 20 })] }), { w: wL, fill: LIGHT }),
        celda(new Paragraph({ spacing: { after: 0, line: 264 }, children: inline(v, { size: 20 }) }), { w: wR }),
      ] })),
    }));
    kids.push(P([new TextRun({ text: "" })], { after: 120 }));
  }

  // Bloques
  for (const b of spec.bloques || []) {
    switch (b.t) {
      case "seccion":
        kids.push(new Paragraph({ spacing: { before: 200, after: 120 },
          shading: { type: ShadingType.CLEAR, color: "auto", fill: NAVY },
          keepNext: true,
          children: inline("  " + b.x, { bold: true, color: WHITE, size: 22 }) }));
        break;
      case "parrafo":
        kids.push(P(inline(b.x), { after: b.after }));
        break;
      case "centrado":
        kids.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 100 },
          children: inline(b.x, { bold: true, color: NAVY, size: 22 }) }));
        break;
      case "vineta":
        kids.push(new Paragraph({ alignment: AlignmentType.JUSTIFIED, bullet: { level: 0 },
          spacing: { after: 90, line: 268 }, children: inline(b.x) }));
        break;
      case "cita":
        kids.push(P(inline(b.x, { bold: true }), { indent: { left: 340, right: 340 } }));
        break;
      case "nota":
        kids.push(P(inline(b.x, { italics: true, color: GREY, size: 20 })));
        break;
      case "pregunta":
        kids.push(new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { before: 140, after: 40, line: 272 },
          children: [new TextRun({ text: `PREGUNTA ${b.n}. `, bold: true, color: NAVY, size: 22 }), ...inline(b.x)] }));
        kids.push(new Paragraph({ spacing: { before: 20, after: 20 },
          children: [new TextRun({ text: "RTA: ", bold: true, size: 22 }), ...(b.rta ? inline(b.rta) : [])] }));
        if (!b.rta) { kids.push(lineaPunteada()); kids.push(lineaPunteada()); }
        break;
      case "resuelve":
        kids.push(new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { before: 120, after: 120, line: 276 },
          children: [new TextRun({ text: b.o + " ", bold: true, color: NAVY, size: 22 }), ...inline(b.x)] }));
        break;
      case "tabla": {
        const n = b.cols.length;
        let anchos = b.anchos && b.anchos.length === n ? b.anchos.slice() : new Array(n).fill(0);
        const fijo = anchos.reduce((a, c) => a + c, 0);
        const libres = anchos.filter((a) => !a).length;
        if (libres) { const resto = Math.floor((CONTENT_W - fijo) / libres); anchos = anchos.map((a) => a || resto); }
        kids.push(new Table({
          width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: anchos, borders: borde(),
          rows: [
            new TableRow({ tableHeader: true, children: b.cols.map((c, i) =>
              celda(new Paragraph({ children: inline(c, { bold: true, color: WHITE, size: 20 }) }), { w: anchos[i], fill: NAVY })) }),
            ...b.filas.map((f) => new TableRow({ children: f.map((v, i) =>
              celda(new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 0, line: 260 }, children: inline(v, { size: 19 }) }),
                { w: anchos[i], fill: i === 0 ? LIGHT : undefined, valign: VerticalAlign.TOP })) })),
          ],
        }));
        kids.push(P([new TextRun({ text: "" })], { after: 120 }));
        break;
      }
      case "firmas": {
        const mitad = Math.floor(CONTENT_W / 2);
        const mk = (f) => {
          const c = [lineaFirma()];
          if (f.rol) c.push(new Paragraph({ spacing: { before: 40, after: 0, line: 248 }, children: inline(f.rol, { bold: true, color: NAVY, size: 20 }) }));
          for (const l of [f.n, f.c, f.cc]) if (l) c.push(new Paragraph({ spacing: { after: 0, line: 248 }, children: inline(l, { size: 20 }) }));
          return new TableCell({ width: { size: mitad, type: WidthType.DXA }, margins: { top: 40, bottom: 120, left: 120, right: 200 }, verticalAlign: VerticalAlign.TOP, children: c });
        };
        const filas = [];
        for (let i = 0; i < b.f.length; i += 2) {
          const par = [mk(b.f[i])];
          par.push(b.f[i + 1] ? mk(b.f[i + 1]) : new TableCell({ width: { size: mitad, type: WidthType.DXA }, children: [new Paragraph({ children: [new TextRun({ text: "" })] })] }));
          filas.push(new TableRow({ cantSplit: true, children: par }));
        }
        kids.push(new Table({ width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: [mitad, mitad], borders: sinBorde, rows: filas }));
        break;
      }
      case "constancia": {
        const esDecision = b.clase === "decision";
        kids.push(P([new TextRun({ text: "" })], { before: 200, after: 0 }));
        kids.push(new Paragraph({ spacing: { before: 200, after: 120 }, keepNext: true,
          shading: { type: ShadingType.CLEAR, color: "auto", fill: NAVY },
          children: [new TextRun({ text: "  " + (esDecision ? "CONSTANCIA DE NOTIFICACIÓN" : "CONSTANCIA DE NOTIFICACIÓN / RECIBIDO"), bold: true, color: WHITE, size: 22 })] }));
        kids.push(P(inline(`Recibí original ${esDecision ? "de la presente decisión" : "de la presente citación"} el día {{___}} del mes de {{______}} de ${b.anio || "{{____}}"}, a las {{____}}.`), { after: 200, junto: true }));
        kids.push(lineaFirma(200, true));
        kids.push(P(inline(`Firma — ${b.nombre || "{{nombre}}"} · C.C. N.° ${b.cc || "{{cédula}}"}`), { after: 60, junto: true }));
        kids.push(P(inline(`Nota: la firma acredita únicamente el recibo y no implica aceptación de su contenido${E.nota_firma ? ` (${E.nota_firma})` : ""}. En caso de negativa a firmar, se deja constancia con testigo:`, { italics: true, color: GREY, size: 19 }), { after: 160, junto: true }));
        kids.push(lineaFirma(160, true));
        kids.push(P(inline("Testigo (en caso de negativa a firmar) — Nombre y C.C.: {{COMPLETAR}}"), { after: 40 }));
        break;
      }
      case "salto":
        kids.push(P([new TextRun({ text: "" })], { after: 120 }));
        break;
      default:
        throw new Error(`Bloque desconocido: "${b.t}"`);
    }
  }

  return new Document({
    creator: spec.empleador?.razon_social || "",
    title: spec.titulo || "Documento disciplinario",
    styles: { default: { document: { run: { font: E.fuente, size: 22, color: DARK } } } },
    sections: [{
      properties: { page: { size: { width: PAGE_W, height: 15840 }, margin: { top: MARGIN, bottom: MARGIN, left: MARGIN, right: MARGIN, header: 567, footer: 567 } } },
      headers: { default: new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, spacing: { after: 0 },
        children: [new TextRun({ text: E.encabezado, color: GREY, size: 15, italics: true })] })] }) },
      footers: { default: new Footer({ children: [
        new Paragraph({ spacing: { before: 40, after: 20 }, border: { top: { style: BorderStyle.SINGLE, size: 6, color: GOLD } }, children: [new TextRun({ text: "" })] }),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 0 }, children: [
          ...(E.pie ? inline(E.pie + "     |     ", { color: GREY, size: 15 }) : []),
          new TextRun({ text: "Página ", color: GREY, size: 15 }),
          new TextRun({ children: [PageNumber.CURRENT], color: GREY, size: 15 }),
          new TextRun({ text: " de ", color: GREY, size: 15 }),
          new TextRun({ children: [PageNumber.TOTAL_PAGES], color: GREY, size: 15 }),
        ] }),
      ] }) },
      children: kids,
    }],
  });
}

// ---------- CLI ----------
if (require.main === module) {
  const [specPath, outPath] = process.argv.slice(2);
  if (!specPath || !outPath) {
    console.error("Uso: node generar_doc.js <spec.json> <salida.docx>");
    process.exit(1);
  }
  let spec;
  try {
    spec = JSON.parse(fs.readFileSync(specPath, "utf8"));
  } catch (e) {
    console.error(`No se pudo leer ${specPath}: ${e.message}`);
    process.exit(1);
  }
  Packer.toBuffer(construir(spec)).then((buf) => {
    fs.mkdirSync(path.dirname(path.resolve(outPath)), { recursive: true });
    fs.writeFileSync(outPath, buf);
    console.log(`OK → ${outPath} (${buf.length} bytes)`);
  }).catch((e) => { console.error("Error generando el documento:", e.message); process.exit(1); });
}

module.exports = { construir, inline };
