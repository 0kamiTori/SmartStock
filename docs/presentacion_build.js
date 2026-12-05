// Presentación reestructurada de SmartStock AI (sustentación). Uso: node build.js <salida.pptx> <carpeta_capturas>
const pptxgen = require('pptxgenjs');
const path = require('path');
const OUT = process.argv[2];
const CAPS = process.argv[3];

const C = { navy: '112C3B', ink: '183746', grey: '526A77', line: 'DCE6E9', teal: '138C82', orange: 'B85336',
  light: 'EEF5F5', lteal: 'B8DAD5', white: 'FFFFFF', soft: 'F6F9F9', mid: '8FA3AD', bar: 'A9BAC2' };
const JULIAN = 'Julian Hernando Perez Villamizar', JOHN = 'John Eduardo Ortiz Castellanos', JUAN = 'Juan David Paredes Cubides';

const pres = new pptxgen();
pres.layout = 'LAYOUT_WIDE'; // 13,33 x 7,5 pulgadas
pres.author = 'Grupo D192P';
pres.title = 'SmartStock AI — Sustentación';
pres.theme = { headFontFace: 'Arial', bodyFontFace: 'Arial' };

pres.defineSlideMaster({
  title: 'CONTENIDO', background: { color: C.white }, margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { line: { x: 0.6, y: 2.22, w: 12.13, h: 0, line: { color: C.line, width: 1 } } },
    { text: { text: 'SmartStock AI · Grupo D192P · Sustentación', options: { x: 0.6, y: 7.0, w: 7, h: 0.3, fontSize: 10, color: C.mid, fontFace: 'Arial', margin: 0 } } },
    { placeholder: { options: { name: 'title', type: 'title', x: 0.6, y: 0.62, w: 12.13, h: 0.72, fontSize: 28, bold: true, color: C.navy, fontFace: 'Arial', valign: 'middle', align: 'left', margin: 0 }, text: '' } },
    { placeholder: { options: { name: 'lead', type: 'body', x: 0.6, y: 1.38, w: 12.13, h: 0.8, fontSize: 16, color: C.ink, fontFace: 'Arial', valign: 'top', align: 'left', margin: 0 }, text: '' } },
  ],
  slideNumber: { x: 12.13, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: C.mid, align: 'right' },
});
pres.defineSlideMaster({ title: 'PORTADA', background: { color: C.navy }, objects: [] });

// ---------- utilidades ----------
let section = '';
function startSection(t) { section = t; pres.addSection({ title: t }); }
function notes(who, say, src) { return `Presenta: ${who}\n\n${say}` + (src ? `\n\nFuente: ${src}` : ''); }
function content(tag, title, lead, note) {
  const s = pres.addSlide({ masterName: 'CONTENIDO', sectionTitle: section });
  s.addText(tag.toUpperCase(), { x: 0.6, y: 0.3, w: 10, h: 0.3, fontSize: 11, bold: true, color: C.teal, charSpacing: 1, margin: 0, isTextBox: true });
  s.addText(title, { placeholder: 'title' });
  s.addText(lead, { placeholder: 'lead' });
  s.addNotes(note);
  return s;
}
function box(s, x, y, w, h, fill, name) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill }, rectRadius: 0.08, objectName: name });
}
function card(s, x, y, w, h, head, body, o = {}) {
  box(s, x, y, w, h, o.fill || C.light, 'tarjeta');
  let top = y + 0.2;
  if (o.kicker) { s.addText(o.kicker.toUpperCase(), { x: x + 0.25, y: top, w: w - 0.5, h: 0.28, fontSize: 11, bold: true, color: o.kc || C.grey, charSpacing: 1, margin: 0, isTextBox: true }); top += 0.32; }
  s.addText(head, { x: x + 0.25, y: top, w: w - 0.5, h: o.hh || 0.45, fontSize: o.hs || 17, bold: true, color: o.hc || C.teal, margin: 0, valign: 'top', isTextBox: true });
  top += (o.hh || 0.45) + 0.08;
  const txt = Array.isArray(body) ? bullets(body, o.bs || 14, o.tc) : body;
  s.addText(txt, { x: x + 0.25, y: top, w: w - 0.5, h: y + h - top - 0.15, fontSize: o.bs || 14, color: o.tc || C.ink, margin: 0, valign: 'top', isTextBox: true, paraSpaceAfter: 4 });
}
function bullets(items, size = 14, color = C.ink) {
  return items.map((t, i) => ({ text: t, options: { bullet: { indent: 14 }, breakLine: i < items.length - 1, paraSpaceAfter: 6, fontSize: size, color } }));
}
function stat(s, x, y, w, val, label, color, vs = 40) {
  s.addText(val, { x, y, w, h: 0.8, fontSize: vs, bold: true, color: color || C.navy, margin: 0, valign: 'bottom', isTextBox: true });
  s.addText(label, { x, y: y + 0.86, w, h: 0.75, fontSize: 14, color: C.grey, margin: 0, valign: 'top', isTextBox: true });
}
function note(s, text, color = C.orange) {
  s.addText(text, { x: 0.6, y: 6.42, w: 12.13, h: 0.42, fontSize: 13, bold: true, color, margin: 0, valign: 'middle', isTextBox: true });
}
function table(s, rows, x, y, w, colW, o = {}) {
  const fs = o.fs || 14;
  const hdr = rows[0].map(t => ({ text: t, options: { bold: true, color: C.white, fill: { color: C.navy }, fontSize: fs } }));
  const body = rows.slice(1).map((r, i) => r.map(t => ({ text: String(t), options: { fontSize: fs, color: C.ink, fill: { color: i === o.hi ? 'DDEFEC' : (i % 2 ? C.white : C.soft) }, bold: i === o.hi } })));
  s.addTable([hdr, ...body], { x, y, w, colW, border: { type: 'solid', pt: 0.75, color: C.line }, margin: [3, 8, 3, 8], rowH: o.rowH || 0.42, valign: 'middle', fontFace: 'Arial' });
}
function bar(s, labels, values, x, y, w, h, hi, o = {}) {
  const his = Array.isArray(hi) ? hi : [hi];
  s.addChart(pres.charts.BAR, [{ name: o.name || 'MAE', labels, values }], {
    x, y, w, h, barDir: 'col', chartColors: labels.map((_, i) => (his.includes(i) ? C.teal : C.bar)), barGapWidthPct: 60,
    showValue: true, dataLabelPosition: 'outEnd', dataLabelFormatCode: o.fmt || '0.00', dataLabelFontSize: 14, dataLabelColor: C.ink, dataLabelFontBold: true,
    catAxisLabelColor: C.ink, catAxisLabelFontSize: 13, catAxisLabelFontFace: 'Arial', valAxisHidden: true, valAxisMinVal: 0, valAxisMaxVal: o.max,
    valGridLine: { style: 'none' }, catGridLine: { style: 'none' }, catAxisLineShow: true, catAxisLineColor: C.line, showLegend: false,
    showTitle: !!o.title, title: o.title, titleFontSize: 14, titleColor: C.grey, titleFontFace: 'Arial',
  });
}
function arrow(s, x, y, w = 0.5, h = 0.45) { s.addShape(pres.shapes.RIGHT_ARROW, { x, y, w, h, fill: { color: C.lteal }, line: { color: C.lteal } }); }

// =====================================================================
startSection('Problema y método');
// 1 · Portada
{
  const s = pres.addSlide({ masterName: 'PORTADA', sectionTitle: section });
  s.addText('GRUPO D192P · SUSTENTACIÓN DEL PROYECTO', { x: 0.8, y: 0.8, w: 11, h: 0.35, fontSize: 13, bold: true, color: C.lteal, charSpacing: 2, margin: 0, isTextBox: true });
  s.addText('SmartStock AI', { x: 0.8, y: 1.35, w: 11, h: 1.1, fontSize: 56, bold: true, color: C.white, margin: 0, isTextBox: true });
  s.addText('Pronóstico de consumo, apoyo a la reposición y auditoría de inventario', { x: 0.8, y: 2.5, w: 11.5, h: 0.55, fontSize: 24, color: C.lteal, margin: 0, isTextBox: true });
  s.addText('Una aplicación web que estima cuánto se venderá de cada producto mientras llega el pedido, sugiere cuánto pedir y permite auditar el inventario de los almacenes. La sugerencia la revisa siempre una persona.',
    { x: 0.8, y: 3.35, w: 10.5, h: 1.0, fontSize: 17, color: 'D9E4E8', margin: 0, valign: 'top', isTextBox: true });
  s.addText([
    { text: JULIAN, options: { breakLine: true } }, { text: JOHN, options: { breakLine: true } }, { text: JUAN },
  ], { x: 0.8, y: 4.85, w: 8, h: 1.1, fontSize: 16, bold: true, color: C.white, margin: 0, valign: 'top', paraSpaceAfter: 4, isTextBox: true });
  s.addText('Metodologías CRISP-DM y cascada · Aplicación 0.3.0 en la nube · Diciembre de 2026', { x: 0.8, y: 6.55, w: 11, h: 0.35, fontSize: 13, color: C.mid, margin: 0, isTextBox: true });
  s.addNotes(notes(JULIAN, 'Saludar y presentar al equipo. Frase central: «SmartStock AI pronostica el consumo de inventario de cada producto, sugiere cuánto pedir para cumplir el 90 % de servicio y permite auditar el inventario de almacenes, con acceso por roles. Todo el proceso es verificable y reproducible, pero los datos son sintéticos: demostramos el procedimiento, no un beneficio económico.»'));
}
// 2 · Agenda
{
  const s = content('Agenda', 'Qué vamos a presentar',
    'La exposición sigue el orden en que se construyó el proyecto: primero el problema y los datos, luego los modelos y la evaluación, después la aplicación y al final las conclusiones.',
    notes(JULIAN, 'Presentar el recorrido y quién habla en cada parte. Al final hay un anexo y un glosario para responder preguntas.'));
  const items = [
    ['1', 'Problema y método', 'Qué resolvemos y cómo trabajamos', 'Julian'],
    ['2', 'Negocio y datos', 'Fases 1 a 3 de CRISP-DM', 'Julian'],
    ['3', 'Modelos y evaluación', 'Qué método usar y cuánto pedir', 'John'],
    ['4', 'La aplicación', 'Cómo funciona, con demostración en vivo', 'Juan David'],
    ['5', 'Conclusiones', 'Qué logramos y qué falta', 'Julian'],
  ];
  const w = (12.13 - 4 * 0.2) / 5;
  items.forEach(([n, t, d, who], i) => {
    const x = 0.6 + i * (w + 0.2), y = 2.6;
    box(s, x, y, w, 3.4, i === 0 ? C.light : C.soft, 'agenda');
    s.addText(n, { x: x + 0.25, y: y + 0.25, w: 0.9, h: 0.8, fontSize: 40, bold: true, color: C.teal, margin: 0, isTextBox: true });
    s.addText(t, { x: x + 0.25, y: y + 1.15, w: w - 0.5, h: 0.75, fontSize: 18, bold: true, color: C.navy, margin: 0, valign: 'top', isTextBox: true });
    s.addText(d, { x: x + 0.25, y: y + 1.95, w: w - 0.5, h: 0.8, fontSize: 14, color: C.ink, margin: 0, valign: 'top', isTextBox: true });
    s.addText(who, { x: x + 0.25, y: y + 2.85, w: w - 0.5, h: 0.35, fontSize: 13, bold: true, color: C.grey, margin: 0, isTextBox: true });
  });
}
// 3 · Problema
{
  const s = content('1 · Problema y método', 'El problema: decidir cuánto pedir',
    'Cada pocos días, el encargado de inventario decide cuánto pedir de cada producto. Si se equivoca, el error cuesta en cualquiera de las dos direcciones.',
    notes(JULIAN, 'Explicar el dilema con un ejemplo cotidiano: si se pide poco, el producto se acaba antes de que llegue el pedido; si se pide mucho, se inmoviliza dinero. Hoy la decisión se toma con la experiencia y el stock del día, sin estimar cuánto se venderá mientras llega el pedido.', 'docs/entrega/01_CRISP-DM_Fase1_Comprension_del_Negocio, sección 2.'));
  card(s, 0.6, 2.5, 5.95, 2.1, 'Si pide poco', 'El producto se agota antes de que llegue el pedido. Se pierden ventas y los clientes no encuentran lo que buscan.', { hc: C.orange, hs: 20, bs: 16 });
  card(s, 6.78, 2.5, 5.95, 2.1, 'Si pide mucho', 'El dinero queda inmovilizado en la bodega y ocupa espacio que otros productos necesitan.', { hc: C.orange, hs: 20, bs: 16 });
  box(s, 0.6, 4.85, 12.13, 1.35, C.navy, 'pregunta');
  s.addText([{ text: 'Pregunta del proyecto: ', options: { bold: true, color: C.lteal } },
    { text: '¿cuántas unidades conviene pedir de cada producto para no quedarse sin existencias mientras llega el pedido, sin acumular inventario de más?', options: { color: C.white } }],
  { x: 0.95, y: 4.95, w: 11.4, h: 1.15, fontSize: 18, margin: 0, valign: 'middle', isTextBox: true });
}
// 4 · Qué hace
{
  const s = content('1 · Problema y método', 'SmartStock AI sugiere; la persona decide',
    'La aplicación combina el historial de ventas con el stock y el plazo del proveedor para proponer un pedido. No compra sola: cada sugerencia la revisa una persona.',
    notes(JULIAN, 'Recorrer el flujo de izquierda a derecha. Insistir en que es una herramienta de apoyo a la decisión. Mencionar que después se añadió la auditoría de almacenes, el acceso por roles y la publicación en la nube.', 'README.md y CRISP_DM.md, sección 1.'));
  const steps = [
    ['1 · Recibe', ['Ventas diarias de cada producto', 'Stock actual', 'Plazo del proveedor']],
    ['2 · Pronostica', ['Ventas de los próximos 30 días', 'Consumo mientras llega el pedido']],
    ['3 · Sugiere', ['Cuántas unidades pedir', 'Qué día se agotaría', 'Historial de cada decisión']],
  ];
  const w = 3.6;
  steps.forEach(([h, b], i) => {
    const x = 0.6 + i * (w + 0.665);
    card(s, x, 2.5, w, 2.45, h, b, { hs: 20, bs: 15, fill: i === 2 ? 'DDEFEC' : C.light });
    if (i < 2) arrow(s, x + w + 0.08, 3.5);
  });
  card(s, 0.6, 5.15, 12.13, 1.05, 'Además, desde las versiones 0.2.0 y 0.3.0', 'Auditoría de inventario en tres almacenes ficticios, inicio de sesión con roles y publicación en la nube.', { hs: 15, bs: 14, hh: 0.32, fill: C.soft, hc: C.navy });
}
// 5 · Metodología
{
  const s = content('1 · Problema y método', 'Dos metodologías, cada una para su parte',
    'CRISP-DM guía la parte de inteligencia artificial (datos y modelos) y el modelo en cascada guía la construcción de la aplicación. Todo quedó documentado en nueve informes.',
    notes(JULIAN, 'CRISP-DM tiene seis fases y es iterativo: se puede volver atrás. Ejemplo real: la evaluación mostró que el supuesto de llegada del pedido estaba mal y se volvió a la fase 1 para confirmarlo con el usuario (04/12/2026). La cascada avanza por etapas cerradas: requisitos, diseño, desarrollo, pruebas y despliegue. Informes 01 a 06 (CRISP-DM) y 07 a 09 (cascada).', 'docs/entrega/ y CRISP_DM.md.'));
  const ph = [['1', 'Negocio', 'Objetivos y criterios acordados'], ['2', 'Datos', 'Fuentes y calidad revisadas'], ['3', 'Preparación', '1.455 ejemplos sin fuga'],
    ['4', 'Modelado', 'Cuatro métodos reproducibles'], ['5', 'Evaluación', 'Reglas fijadas antes de evaluar'], ['6', 'Despliegue', 'App 0.3.0 en la nube']];
  s.addText('CRISP-DM · inteligencia artificial', { x: 0.6, y: 2.4, w: 7.7, h: 0.35, fontSize: 15, bold: true, color: C.navy, margin: 0, isTextBox: true });
  const w = 2.45, h = 1.55;
  ph.forEach(([n, t, d], i) => {
    const x = 0.6 + (i % 3) * (w + 0.18), y = 2.85 + Math.floor(i / 3) * (h + 0.18);
    box(s, x, y, w, h, C.light, 'fase');
    s.addText(n, { x: x + 0.2, y: y + 0.15, w: 0.5, h: 0.5, fontSize: 24, bold: true, color: C.teal, margin: 0, isTextBox: true });
    s.addText(t, { x: x + 0.7, y: y + 0.18, w: w - 0.85, h: 0.45, fontSize: 16, bold: true, color: C.navy, margin: 0, valign: 'middle', isTextBox: true });
    s.addText(d, { x: x + 0.2, y: y + 0.75, w: w - 0.4, h: 0.7, fontSize: 13, color: C.ink, margin: 0, valign: 'top', isTextBox: true });
  });
  card(s, 8.6, 2.4, 4.13, 3.85, 'Cascada · la aplicación', ['Requisitos', 'Diseño', 'Desarrollo', 'Pruebas', 'Despliegue', 'Cada etapa se cierra antes de pasar a la siguiente.'], { hs: 16, bs: 15, hc: C.navy });
  note(s, 'CRISP-DM es iterativo: cuando la evaluación mostró un supuesto equivocado, volvimos a la fase 1 a confirmarlo.', C.teal);
}

// =====================================================================
startSection('Negocio y datos');
// 6 · Fase 1
{
  const s = content('2 · Negocio y datos · Fase 1', 'Fase 1: acordamos qué significa tener éxito',
    'Antes de modelar, fijamos con el usuario el objetivo de servicio y cómo opera la reposición. Estos acuerdos son la vara con la que medimos todo lo demás.',
    notes(JULIAN, 'Los tres acuerdos se confirmaron con el usuario el 04/12/2026. «En cada producto» significa que ninguno puede quedar por debajo del 90 %, aunque el promedio sea alto. La regla del 5 % se fijó antes de ver resultados para no acomodarla después.', 'docs/entrega/01_CRISP-DM_Fase1_Comprension_del_Negocio, secciones 5 y 6.'));
  stat(s, 0.6, 2.4, 3.8, '90 %', 'de servicio en cada producto, no en promedio', C.teal, 44);
  stat(s, 4.75, 2.4, 3.8, '3 a 5 días', 'entre un pedido al proveedor y el siguiente', C.navy, 44);
  stat(s, 8.9, 2.4, 3.83, 'Día del plazo', 'es cuando llega el pedido (si el plazo es 7 días, llega el día 7)', C.navy, 44);
  card(s, 0.6, 4.2, 5.95, 2.05, 'Criterio técnico', 'Un modelo solo reemplaza al promedio de 28 días si reduce el error al menos 5 % con evidencia estadística.', { hs: 16, bs: 15 });
  card(s, 6.78, 4.2, 5.95, 2.05, 'Fuera del alcance', 'Inspección visual, gestión de flotas, seguimiento de conductores y compras automáticas.', { hs: 16, bs: 15, hc: C.orange });
  note(s, 'Tasa de servicio = unidades vendidas ÷ unidades que los clientes quisieron comprar.', C.teal);
}
// 7 · Fase 2
{
  const s = content('2 · Negocio y datos · Fase 2', 'Fase 2: conocimos los datos antes de usarlos',
    'Trabajamos con datos sintéticos de 12 productos durante 150 días. Revisamos su calidad y buscamos los patrones que el modelo tendría que aprender.',
    notes(JULIAN, 'El gráfico muestra la venta media por producto según el día: el fin de semana se vende más, así que el día de la semana es una variable del modelo. Tres productos (detergente 58 %, atún 74 % y chocolate 79 % de días sin venta) tienen demanda intermitente, la más difícil de pronosticar. Calidad: 0 duplicados, 0 negativos; las 63 celdas vacías son de 9 días anteriores a la primera venta de dos productos; el stock mínimo fue 29 unidades.', 'docs/entrega/02_CRISP-DM_Fase2_Comprension_de_los_Datos (cifras recalculadas el 05/12/2026).'));
  stat(s, 0.6, 2.35, 2.6, '1.997', 'movimientos registrados', C.navy, 36);
  stat(s, 0.6, 3.75, 2.6, '12', 'productos (SKU)', C.navy, 36);
  stat(s, 0.6, 5.0, 2.6, '150 días', 'del 13/05 al 09/10/2026', C.navy, 30);
  bar(s, ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom'], [12.96, 11.63, 12.27, 13.56, 15.67, 20.16, 17.82], 3.3, 2.35, 5.2, 3.95, [5, 6],
    { title: 'Venta media por producto según el día (unidades)', fmt: '0.0', max: 23 });
  card(s, 8.75, 2.35, 3.98, 3.95, 'Qué encontramos', [
    'El fin de semana se vende más: el sábado, 20,2 unidades; el martes, 11,6.',
    'Tres productos venden de forma intermitente: no venden en más de la mitad de los días.',
    'Sin duplicados ni negativos, y ningún día cerró sin stock.'], { hs: 16, bs: 14 });
  note(s, 'Datos sintéticos: sirven para demostrar el procedimiento, no para medir un beneficio real.');
}
// 8 · Fase 3
{
  const s = content('2 · Negocio y datos · Fase 3', 'Fase 3: convertimos movimientos en ejemplos',
    'Cada ejemplo es un producto en un día. Para predecir un día solo usamos lo que se sabía hasta el día anterior; así el modelo nunca «ve» el futuro.',
    notes(JULIAN, 'De 1.800 filas (12 productos × 150 días) se quitan 9 días anteriores a la primera venta y 336 de calentamiento, porque cada ejemplo necesita 28 días previos: quedan 1.455. Los días sin movimiento se rellenan con cero (supuesto de registro completo). Los picos de venta se conservan porque son ventas reales. No se usan el stock del mismo día, los costos ni los plazos para predecir: sería información que no se tendría a tiempo (fuga de información).', 'docs/entrega/03_CRISP-DM_Fase3_Preparacion_de_los_Datos.'));
  const steps = [['1.800', 'filas: 12 productos × 150 días', C.light, C.navy], ['− 9', 'días antes de la primera venta', C.soft, C.grey],
    ['− 336', 'días de calentamiento: cada ejemplo necesita 28 días previos', C.soft, C.grey], ['1.455', 'ejemplos completos para entrenar y evaluar', 'DDEFEC', C.teal]];
  steps.forEach(([n, t, f, c], i) => {
    const y = 2.4 + i * 0.98;
    box(s, 0.6, y, 6.3, 0.85, f, 'paso');
    s.addText(n, { x: 0.8, y, w: 1.6, h: 0.85, fontSize: 26, bold: true, color: c, margin: 0, valign: 'middle', isTextBox: true });
    s.addText(t, { x: 2.45, y, w: 4.3, h: 0.85, fontSize: 14, color: C.ink, margin: 0, valign: 'middle', isTextBox: true });
  });
  card(s, 7.15, 2.4, 5.58, 3.79, 'Qué sabe el modelo de cada día', [
    'Ventas de hace 1, 7, 14 y 28 días',
    'Promedios de los últimos 7 y 28 días',
    'Qué tan seguido se vende (intermitencia)',
    'Día de la semana y mes',
    'De qué producto se trata',
    'En total, 24 columnas de entrada.'], { hs: 17, bs: 15 });
  note(s, 'No usamos el stock del mismo día, los costos ni los plazos para predecir: el modelo no los tendría a tiempo.', C.teal);
}
// 9 · Partición
{
  const s = content('2 · Negocio y datos · Fase 3', 'Separamos pasado, validación y prueba',
    'En un pronóstico no se mezclan los días al azar: se entrena con el pasado y se evalúa con días posteriores, como ocurriría en la realidad.',
    notes(JULIAN, 'Si se mezclaran los días al azar, el modelo aprendería con días posteriores a los que pronostica y el error se vería menor de lo real. La prueba final se usó una sola vez, para comparar el promedio de 28 días con SBA; reabrirla para elegir los modelos nuevos inflaría los resultados. Por eso, después se evaluó con períodos nuevos (fases 6 a 10). Aquí termina la parte de Julian.', 'training/datos_preparados/ (train.csv, validation.csv) y fase_05/protocolo_congelado.json.'));
  const seg = [['Entrenamiento', '13 may – 10 ago', '735 ejemplos', 90, C.navy], ['Validación', '11 ago – 9 sep', '360 ejemplos', 30, C.teal], ['Prueba final', '10 sep – 9 oct', '360 ejemplos', 30, C.grey]];
  let x = 0.6;
  seg.forEach(([t, d, n, days, col]) => {
    const w = 12.13 * days / 150;
    s.addShape(pres.shapes.RECTANGLE, { x, y: 2.5, w: w - 0.05, h: 1.3, fill: { color: col }, line: { color: col } });
    s.addText([{ text: t, options: { bold: true, fontSize: 17, breakLine: true } }, { text: d, options: { fontSize: 13, breakLine: true } }, { text: n, options: { fontSize: 13, bold: true } }],
      { x: x + 0.2, y: 2.5, w: w - 0.4, h: 1.3, color: C.white, margin: 0, valign: 'middle', isTextBox: true });
    x += w;
  });
  const cw = (12.13 - 2 * 0.2) / 3;
  card(s, 0.6, 4.1, cw, 2.1, 'Entrenamiento', 'Los modelos aprenden aquí los patrones de venta.', { hs: 16, bs: 14, hc: C.navy });
  card(s, 0.6 + cw + 0.2, 4.1, cw, 2.1, 'Validación', 'Comparamos los modelos con días que no vieron al entrenar.', { hs: 16, bs: 14 });
  card(s, 0.6 + 2 * (cw + 0.2), 4.1, cw, 2.1, 'Prueba final', 'Se usó una sola vez (promedio de 28 días frente a SBA). No se reabre para elegir modelos nuevos.', { hs: 16, bs: 14, hc: C.grey });
  note(s, 'Reutilizar la prueba inflaría los resultados: por eso evaluamos después con períodos nuevos (fases 6 a 10).');
}

// =====================================================================
startSection('Modelos y evaluación');
// 10 · Métodos
{
  const s = content('3 · Modelos y evaluación · Fase 4', 'Fase 4: comparamos cuatro métodos',
    'Partimos de un método simple como referencia y probamos tres modelos de aprendizaje automático. Un modelo complejo solo vale la pena si supera a la referencia.',
    notes(JOHN, 'Presentar cada método en una frase. Los hiperparámetros se fijaron antes de entrenar y no hubo búsqueda de hiperparámetros (detalle en el anexo A). El árbol y el bosque son implementaciones propias en NumPy. Al reentrenar desde cero, el árbol y el bosque salieron idénticos byte a byte (mismo SHA-256). En la comparación original también se probaron promedio de 7 días, referencia semanal, Croston y SBA (anexo D).', 'training/entrenar_experimento_03.py y models/*.json.'));
  const m = [
    ['Referencia', 'Promedio de 28 días', 'Pronostica cada día como el promedio de las últimas cuatro semanas. Es simple y fácil de explicar.'],
    ['Lineal', 'Ridge', 'Combina las 24 variables con pesos. Una penalización evita que dependa demasiado de una sola.'],
    ['Reglas', 'Árbol de regresión', 'Aprende reglas del tipo «si las ventas recientes superan X, entonces…».'],
    ['Conjunto', 'Bosque aleatorio', 'Promedia 80 árboles entrenados con muestras distintas del pasado.'],
  ];
  const w = (12.13 - 3 * 0.2) / 4;
  m.forEach(([k, h, b], i) => card(s, 0.6 + i * (w + 0.2), 2.45, w, 3.75, h, b, { kicker: k, hs: 18, bs: 15, hh: 0.7, fill: i === 0 ? 'DDEFEC' : C.light, hc: i === 0 ? C.teal : C.navy }));
  note(s, 'Los tres modelos aprenden con los mismos 735 ejemplos y se guardan con semilla fija: el entrenamiento se puede repetir.', C.teal);
}
// 11 · Cómo medimos
{
  const s = content('3 · Modelos y evaluación · Fase 4', 'Cómo medimos el error',
    'Usamos el MAE: el promedio de cuánto se equivoca el pronóstico, en unidades. Menor MAE significa mejor pronóstico. Lo medimos de dos formas, porque responden preguntas distintas.',
    notes(JOHN, 'Explicar el MAE con el ejemplo. Lo importante: para reponer no interesa acertar un día suelto, sino el total que se consumirá mientras llega el pedido; ese total se suma por producto antes de calcular el error. El RMSE también se calculó: castiga más los errores grandes.', 'data/metrics.json.'));
  box(s, 0.6, 2.5, 3.9, 3.7, C.navy, 'ejemplo');
  s.addText([{ text: 'Ejemplo', options: { bold: true, color: C.lteal, fontSize: 17, breakLine: true } },
    { text: ' ', options: { fontSize: 8, breakLine: true } },
    { text: 'Se vendieron 10 unidades y el modelo dijo 8.', options: { color: C.white, fontSize: 16, breakLine: true } },
    { text: ' ', options: { fontSize: 8, breakLine: true } },
    { text: 'Error absoluto = 2 unidades.', options: { color: C.white, fontSize: 16, bold: true, breakLine: true } },
    { text: ' ', options: { fontSize: 8, breakLine: true } },
    { text: 'El MAE promedia esos errores en todos los días y productos.', options: { color: 'D9E4E8', fontSize: 15 } }],
  { x: 0.9, y: 2.75, w: 3.3, h: 3.25, margin: 0, valign: 'top', isTextBox: true });
  card(s, 4.75, 2.5, 3.85, 3.7, 'Error diario', '¿Cuánto se equivoca el modelo al pronosticar un día?', { hs: 20, bs: 18, hc: C.navy });
  card(s, 8.85, 2.5, 3.88, 3.7, 'Error en el plazo', '¿Cuánto se equivoca al sumar el consumo de los días que tarda el proveedor (3 a 15)? Es el que define el pedido.', { hs: 20, bs: 18, fill: 'DDEFEC' });
}
// 12 · Resultado
{
  const s = content('3 · Modelos y evaluación · Fase 4', 'El mejor día a día no es el mejor para reponer',
    'En validación, el bosque tuvo el menor error diario. Pero al sumar el consumo durante el plazo del proveedor, el promedio de 28 días se equivocó menos. Para reponer, usamos el promedio.',
    notes(JOHN, 'Es el resultado central. Izquierda: error diario en la validación (11/08 a 09/09/2026, 360 ejemplos): bosque 4,87; Ridge 4,91; promedio 5,23; árbol 5,34. Derecha: error del consumo durante el plazo en tres cortes (36 ventanas de producto): promedio 11,25; Ridge 12,42; bosque 14,51; árbol 19,48. En el pronóstico de varios días, los modelos usan sus propias predicciones como historia; nunca ventas futuras reales.', 'training/experimento_03 (resumen.json y metricas_por_corte.csv).'));
  const L = ['Promedio 28', 'Ridge', 'Árbol', 'Bosque'];
  bar(s, L, [5.23, 4.91, 5.34, 4.87], 0.6, 2.4, 5.9, 3.85, 3, { title: 'Error diario (MAE, unidades)', max: 6.4 });
  bar(s, L, [11.25, 12.42, 19.48, 14.51], 6.83, 2.4, 5.9, 3.85, 0, { title: 'Error en el plazo (MAE, unidades)', max: 23 });
  note(s, 'Diario: 360 ejemplos de validación. En el plazo: 3 cortes × 12 productos = 36 ventanas.', C.grey);
}
// 13 · Fase 6
{
  const s = content('3 · Modelos y evaluación · Fase 5', 'Un período nuevo confirmó al promedio de 28 días',
    'Para no reutilizar la prueba, generamos 90 días nuevos en tres escenarios de demanda, con 30 réplicas cada uno. La regla de decisión se fijó antes de generar los datos.',
    notes(JOHN, 'Fase 6. Protocolo sellado con huella SHA-256 antes de generar los datos. El generador se calibró solo con datos hasta el 09/09/2026, sin tocar la prueba. En los tres escenarios el promedio de 28 días tuvo el menor error en el plazo; ningún modelo cumplió la regla (mejora de al menos 5 % con significancia).', 'training/fase_06/resultados_fase06.json.'));
  table(s, [['Método', 'Estable', 'Crecimiento', 'Caída'], ['Promedio de 28 días', '16,1', '18,9', '16,7'], ['Bosque aleatorio', '16,7', '19,5', '20,1'], ['Ridge', '19,4', '19,8', '24,1'], ['Árbol de regresión', '23,4', '25,6', '27,3']],
    0.6, 2.5, 7.4, [2.75, 1.4, 1.85, 1.4], { hi: 0, rowH: 0.62, fs: 16 });
  s.addText('Error en el plazo (MAE, unidades) en cada escenario', { x: 0.6, y: 5.75, w: 7.4, h: 0.35, fontSize: 13, color: C.grey, margin: 0, isTextBox: true });
  card(s, 8.3, 2.5, 4.43, 3.7, 'Regla fijada antes', 'Un modelo reemplaza al promedio solo si mejora al menos 5 % con significancia estadística. Ninguno lo logró.', { hs: 17, bs: 16 });
  note(s, 'Datos de un generador sintético: validan el procedimiento, no el desempeño real.');
}
// 14 · Fase 7
{
  const s = content('3 · Modelos y evaluación · Fase 5', 'El colchón de inventario pesa más que el modelo',
    'Simulamos día a día la fórmula de pedido. Cambiar el stock de seguridad movió el servicio mucho más que cambiar de método de pronóstico.',
    notes(JOHN, 'Fase 7: 20 réplicas por escenario. El stock de seguridad es el colchón para cubrir la variación de la demanda. Sin colchón, el servicio cae a 55,5 %; con el del catálogo llega a 99,8 %, pero el valor del inventario se multiplica. A igual colchón, los métodos casi empatan. Esta fase suponía la llegada un día después del plazo; la fase 8 lo corrigió al día del plazo, como confirmó el usuario.', 'training/fase_07 y fase_08.'));
  table(s, [['Stock de seguridad', 'Servicio', 'Valor del inventario'], ['Sin stock de seguridad', '55,5 %', '0,5 millones'], ['La mitad del catálogo', '98,3 %', '1,6 millones'], ['El del catálogo', '99,8 %', '3,3 millones'], ['1,5 veces el del catálogo', '100 %', '5,1 millones']],
    0.6, 2.5, 7.4, [3.3, 1.7, 2.4], { rowH: 0.7, fs: 16 });
  card(s, 8.3, 2.5, 4.43, 3.7, 'Cómo leerlo', ['Más colchón sube el servicio, pero también el dinero inmovilizado.', 'Con el mismo colchón, los métodos casi empatan.', 'Hay que buscar el colchón justo.'], { hs: 17, bs: 15 });
  note(s, 'Esta fase suponía la llegada un día después del plazo; la fase 8 la corrigió al día del plazo.', C.grey);
}
// 15 · Política 1,25
{
  const s = content('3 · Modelos y evaluación · Fases 8 y 9', 'La política: 1,25 × el stock de seguridad',
    'Con los supuestos acordados, buscamos el menor multiplicador del stock de seguridad que lleva a cada producto al 90 % de servicio. El resultado fue 1,25.',
    notes(JOHN, 'Leer la fórmula término a término. Con el multiplicador 1, el agua (SKU-1011) bajaba a 87,9 % con pedidos cada 5 días. Se eligió 1,25 con unas réplicas (semillas 9000+) y se confirmó con otras (9500+), con un mínimo de 96 %; la fase 10 lo volvió a confirmar (mínimo 95,3 %). Se aplicó en la app 0.1.2 con aprobación del usuario; la versión anterior se conserva en versiones_previas/0.1.1.', 'training/fase_08 y fase_09.'));
  box(s, 0.6, 2.45, 12.13, 1.3, C.navy, 'formula');
  s.addText([{ text: 'Pedido sugerido = ', options: { bold: true, color: C.lteal } },
    { text: 'consumo esperado en el plazo + 1,25 × stock de seguridad − stock actual − pedidos en camino', options: { color: C.white } }],
  { x: 0.9, y: 2.45, w: 11.6, h: 1.3, fontSize: 20, margin: 0, valign: 'middle', isTextBox: true });
  stat(s, 0.6, 3.95, 3.8, '1,25', 'multiplicador elegido para el stock de seguridad', C.teal, 44);
  stat(s, 4.75, 3.95, 3.8, '96 %', 'servicio mínimo por producto al confirmar con réplicas nuevas', C.navy, 44);
  stat(s, 8.9, 3.95, 3.83, '87,9 %', 'con multiplicador 1, el agua bajaba a este servicio', C.orange, 44);
  note(s, 'Se eligió con unas réplicas y se confirmó con otras. Se aplicó en la app con aprobación del usuario.', C.teal);
}
// 16 · Fase 10
{
  const s = content('3 · Modelos y evaluación · Fase 10', 'Tres mejoras que no pasaron la prueba',
    'Probamos tres ideas que prometían ahorrar inventario. Al comprobarlas con réplicas nuevas, ninguna sostuvo el 90 % en todos los productos, así que no se adoptaron.',
    notes(JOHN, 'Híbrido: promedio de 28 días en los productos intermitentes (1006, 1007 y 1012) y bosque en el resto; empeoró 2,7 % y 4,5 % en crecimiento y caída. Semillas 12200+ (híbrido), 12000+ (selección) y 12500+ (confirmación). Mensaje: es un ejemplo de control del sobreajuste. Aquí termina la parte de John.', 'training/fase_10.'));
  table(s, [['Mejora probada', 'Lo que prometía', 'Con datos nuevos'], ['Método híbrido', 'Menos error', '+1,2 %, sin significancia'], ['Stock de seguridad por producto', '−28 % de inventario', '3 productos bajo 90 %'], ['Pedir según plazo + días hasta el pedido', '−15 % a −40 % de inventario', 'Atún al 87,8 %']],
    0.6, 2.5, 7.6, [3.0, 2.2, 2.4], { rowH: 0.85, fs: 15 });
  card(s, 8.45, 2.5, 4.28, 3.7, 'Por qué importa', 'Lo que se elige con unos datos debe confirmarse con otros. Si no, se cae en el sobreajuste: resultados que solo se ven bien en los datos usados para elegir.', { hs: 17, bs: 15 });
  note(s, 'Se mantienen el promedio de 28 días y el multiplicador 1,25 para todos los productos.', C.teal);
}

// =====================================================================
startSection('La aplicación');
// 17 · Seguimiento
{
  const s = content('4 · La aplicación · Fase 6', 'La app mide su propio error',
    'Cada vez que se importan ventas nuevas, la aplicación compara lo que pronosticó con lo que realmente se vendió. Así se puede detectar si un método empieza a fallar.',
    notes(JUAN, 'Cada 7 días desde el 09/10/2026, cada método pronostica con la historia hasta esa fecha y se compara con lo vendido. Se excluyen las ventanas con días sin stock (85 válidas por método). WAPE = suma de errores ÷ suma de lo vendido. El orden coincide con la validación: el promedio de 28 días se equivoca menos en el plazo.', 'GET /api/tracking e INFORME_CAMBIOS.md, entrada 6.'));
  const v = [['13,9', 'Promedio 28 días', C.teal], ['15,3', 'Bosque', C.navy], ['17,9', 'Ridge', C.navy], ['20,7', 'Árbol', C.navy]];
  const w = (12.13 - 3 * 0.2) / 4;
  v.forEach(([n, l, c], i) => stat(s, 0.6 + i * (w + 0.2), 2.4, w, n + ' u', l + ': error en el plazo', c, 40));
  card(s, 0.6, 4.2, 12.13, 2.0, 'Cómo leerlo', [
    'Demostración con 55 días sintéticos (10/10 al 03/12/2026). El error total del promedio equivale al 14,6 % de lo vendido (WAPE).',
    'Las ventanas con días sin stock se excluyen: esas ventas no muestran lo que los clientes querían comprar.'], { hs: 16, bs: 15 });
  note(s, 'Datos de demostración: muestran el procedimiento, no evidencia real.');
}
// 18 · Auditoría
{
  const s = content('4 · La aplicación', 'La app también audita los almacenes',
    'Además de pronosticar, la aplicación controla que el inventario registrado coincida con el físico. Usa tres almacenes ficticios con 48 ubicaciones de producto.',
    notes(JUAN, 'Mostrar en vivo la pestaña Almacenes y auditoría. ABC: A hasta el 80 % del valor consumido, B hasta el 95 %, C el resto. IRA (exactitud del registro de inventario) = líneas dentro de la tolerancia ÷ líneas contadas. El kárdex es el registro de entradas y salidas: los ajustes van ahí, no a las ventas. Almacenes: Bucaramanga 50 %, Floridablanca 30 %, Girón 20 %.', 'docs/entrega/07_Cascada_Fase3_Desarrollo, sección 6.'));
  const st = [['1 · Programar', 'Clase ABC: lo de más valor (A) se cuenta cada 30 días; B, cada 90; C, cada 180.'], ['2 · Contar a ciegas', 'El auditor cuenta sin ver la cantidad del sistema, para no dejarse influir.'],
    ['3 · Revisar', 'Se compara el conteo con el sistema, con una tolerancia.'], ['4 · Cerrar', 'Un aprobador distinto cierra y ajusta el kárdex.']];
  const w = 2.7;
  st.forEach(([h, b], i) => {
    const x = 0.6 + i * (w + 0.443);
    card(s, x, 2.45, w, 2.55, h, b, { hs: 16, bs: 14, fill: i === 3 ? 'DDEFEC' : C.light });
    if (i < 3) arrow(s, x + w + 0.03, 3.5, 0.38, 0.4);
  });
  card(s, 0.6, 5.2, 5.95, 1.1, 'IRA', 'Porcentaje de líneas contadas dentro de la tolerancia.', { hs: 15, bs: 14, hh: 0.3, fill: C.soft, hc: C.navy });
  card(s, 6.78, 5.2, 5.95, 1.1, 'Cadena SHA-256', 'Detecta si alguien altera una auditoría ya cerrada.', { hs: 15, bs: 14, hh: 0.3, fill: C.soft, hc: C.navy });
  note(s, 'Los almacenes son ficticios y no cambian el pronóstico ni la política de pedido.');
}
// 19 · Roles
{
  const s = content('4 · La aplicación', 'Cada acción queda a nombre de una persona',
    'Para usar la aplicación hay que iniciar sesión. Cada rol puede hacer más que el anterior, y nadie aprueba su propio trabajo: es la separación de funciones.',
    notes(JUAN, 'Los permisos se validan en el servidor: sin sesión responde 401 y sin el rol necesario, 403. Quien crea una auditoría no puede cerrarla. PBKDF2 es un método lento a propósito para guardar contraseñas; con sal, dos contraseñas iguales no quedan iguales. La cookie es HttpOnly, SameSite y Secure. Hay registro de accesos.', 'auth.py, tests_seguridad.py e informe 08.'));
  const r = [['Consulta', 'Ve datos y genera pronósticos. No modifica nada.'], ['Auditor', 'Además, crea auditorías y registra conteos. No puede cerrarlas.'], ['Aprobador', 'Además, cierra auditorías, aplica ajustes y descarga respaldos. No aprueba lo que creó.']];
  const w = (12.13 - 2 * 0.2) / 3;
  r.forEach(([h, b], i) => card(s, 0.6 + i * (w + 0.2), 2.45, w, 2.1, h, b, { hs: 19, bs: 15, kicker: 'Rol ' + (i + 1), hc: C.navy }));
  stat(s, 0.6, 4.75, 3.8, '240.000', 'iteraciones de PBKDF2: la contraseña nunca se guarda en claro', C.teal, 32);
  stat(s, 4.75, 4.75, 3.8, '8 horas', 'dura la sesión, en una cookie protegida', C.teal, 32);
  stat(s, 8.9, 4.75, 3.83, '5 intentos', 'fallidos bloquean la cuenta durante 5 minutos', C.teal, 32);
}
// 20 · Comprobaciones
{
  const s = content('4 · La aplicación', 'Comprobamos lo que afirmamos',
    'No basta con decir que algo funciona: lo verificamos con pruebas automáticas, reentrenando los modelos desde cero y restaurando un respaldo real de la base de datos.',
    notes(JUAN, '43 = 16 + 3 + 14 + 10 pruebas. Reproducción: training/reproduccion_2026-12-05/resultado_comparacion.json. Restauración: docs/evidencias/prueba_restauracion_2026-12-05.json (2.451 días, 48 ubicaciones, 4 usuarios), en PostgreSQL y SQLite vacíos.', 'tests*.py y docs/evidencias/.'));
  const k = [['43 de 43', 'pruebas automáticas aprobadas: cálculos, importación, auditorías y seguridad'], ['2 de 2', 'modelos reentrenados desde cero idénticos byte a byte (árbol y bosque)'], ['11,7 s', 'para restaurar el respaldo de Neon en bases vacías: todas las tablas idénticas']];
  const w = (12.13 - 2 * 0.2) / 3;
  k.forEach(([n, l], i) => { const x = 0.6 + i * (w + 0.2); box(s, x, 2.45, w, 2.3, C.light, 'dato'); stat(s, x + 0.25, 2.55, w - 0.5, n, l, C.teal, 38); });
  card(s, 0.6, 4.95, 12.13, 1.3, 'Las pruebas encontraron un defecto real', 'Los intentos fallidos de inicio de sesión no se guardaban, así que el bloqueo no se activaba. Se corrigió y ahora hay una prueba que lo verifica.', { hs: 16, bs: 15, hh: 0.32, hc: C.orange, fill: C.soft });
  note(s, 'Las pruebas verifican el software, no un beneficio para el negocio.');
}
// 21 · Nube
{
  const s = content('4 · La aplicación', 'Publicada en la nube con una sola base de datos',
    'El código está en GitHub. Cada cambio se publica solo en Render y en Vercel, y ambas versiones usan la misma base de datos en Neon.',
    notes(JUAN, 'Render se duerme en el plan gratuito: abrirlo unos 30 minutos antes. La cadena de conexión a Neon nunca está en el repositorio, que es público: va en variables de entorno.', 'DESPLIEGUE.md.'));
  const node = (x, y, w, h, t, d, fill, tc) => { box(s, x, y, w, h, fill, t); s.addText([{ text: t, options: { bold: true, fontSize: 18, color: tc, breakLine: true } }, { text: d, options: { fontSize: 13, color: tc } }], { x: x + 0.2, y, w: w - 0.4, h, margin: 0, valign: 'middle', isTextBox: true }); };
  node(0.6, 3.6, 2.8, 1.2, 'GitHub', 'Código fuente (rama main)', C.light, C.navy);
  node(4.6, 2.45, 3.4, 1.1, 'Render', 'smartstock-ai-tvbw.onrender.com', C.light, C.navy);
  node(4.6, 4.85, 3.4, 1.1, 'Vercel', 'smart-stock-teto14.vercel.app', C.light, C.navy);
  node(9.2, 3.45, 3.53, 1.5, 'Neon', 'Base de datos PostgreSQL compartida', C.navy, C.white);
  const ln = { color: C.mid, width: 2, endArrowType: 'triangle' };
  s.addShape(pres.shapes.LINE, { x: 3.4, y: 3.0, w: 1.2, h: 1.2, flipV: true, line: ln });
  s.addShape(pres.shapes.LINE, { x: 3.4, y: 4.2, w: 1.2, h: 1.2, line: ln });
  s.addShape(pres.shapes.LINE, { x: 8.0, y: 3.0, w: 1.2, h: 1.2, line: ln });
  s.addShape(pres.shapes.LINE, { x: 8.0, y: 4.2, w: 1.2, h: 1.2, flipV: true, line: ln });
  s.addText('Por eso, una auditoría creada en Render se puede aprobar en Vercel.', { x: 9.2, y: 5.1, w: 3.53, h: 0.9, fontSize: 14, bold: true, color: C.teal, margin: 0, valign: 'top', isTextBox: true });
  note(s, 'La contraseña de la base nunca está en el código: se guarda en variables de entorno.', C.grey);
}
// 22 · Capturas
{
  const s = content('4 · La aplicación', 'Así se ve la aplicación',
    'A la izquierda, un pronóstico con su pedido sugerido; a la derecha, una auditoría cerrada por un aprobador. A continuación lo mostramos en vivo.',
    notes(JUAN, 'Pasar a la demostración en vivo: inicio de sesión, pronóstico con el promedio de 28 días, recepciones pendientes, seguimiento, la cuenta de consulta no puede auditar, el auditor crea y cuenta, no puede cerrar, un aprobador distinto cierra en la otra plataforma, IRA y kárdex, verificación de integridad y respaldo. Si falla la red, usar estas capturas (docs/capturas/). Al terminar, Julian presenta las conclusiones.', 'docs/capturas/ (05/12/2026).'));
  const W = 5.95, H = W * 915 / 1600;
  s.addImage({ path: path.join(CAPS, '02_pronostico_y_pedido.png'), x: 0.6, y: 2.42, w: W, h: H, altText: 'Pronóstico con pedido sugerido' });
  s.addImage({ path: path.join(CAPS, '06_auditoria_cerrada_aprobador.png'), x: 6.78, y: 2.42, w: W, h: H, altText: 'Auditoría cerrada por un aprobador' });
  s.addShape(pres.shapes.RECTANGLE, { x: 0.6, y: 2.42, w: W, h: H, fill: { type: 'none' }, line: { color: C.line, width: 1 } });
  s.addShape(pres.shapes.RECTANGLE, { x: 6.78, y: 2.42, w: W, h: H, fill: { type: 'none' }, line: { color: C.line, width: 1 } });
  s.addText('Pronóstico: consumo en el plazo, 1,25 × stock de seguridad y pedido sugerido', { x: 0.6, y: 2.52 + H, w: W, h: 0.5, fontSize: 13, color: C.grey, margin: 0, valign: 'top', isTextBox: true });
  s.addText('Auditoría cerrada: IRA, exactitud en valor y diferencias encontradas', { x: 6.78, y: 2.52 + H, w: W, h: 0.5, fontSize: 13, color: C.grey, margin: 0, valign: 'top', isTextBox: true });
}

// =====================================================================
startSection('Conclusiones');
// 23 · Conclusiones
{
  const s = content('5 · Conclusiones', 'Conclusiones',
    'El procedimiento está completo, verificado y publicado. Lo que falta es probarlo con datos reales de una empresa.',
    notes(JULIAN, 'Cerrar con las cuatro ideas. No afirmar ahorro económico ni desempeño en producción: las fases 6 a 10 validan el procedimiento con datos sintéticos. La sección de seguimiento convertirá las ventas reales futuras en una evaluación independiente.'));
  const c = [['01', 'Método para reponer', 'El promedio de 28 días se equivocó menos en el consumo durante el plazo: en validación, en el período nuevo y en la demostración.'],
    ['02', 'Política de pedido', '1,25 × el stock de seguridad alcanzó el 90 % de servicio en cada producto, con pedidos cada 3 a 5 días.'],
    ['03', 'Aplicación', 'En la nube, con roles, auditorías, respaldo probado y entrenamiento reproducible.'],
    ['04', 'Forma de trabajo', 'Cada regla se fijó antes de ver resultados y cada mejora se confirmó con datos nuevos.']];
  c.forEach(([n, h, b], i) => {
    const x = 0.6 + (i % 2) * 6.165, y = 2.45 + Math.floor(i / 2) * 1.95;
    box(s, x, y, 5.965, 1.8, C.light, 'conclusion');
    s.addText(n, { x: x + 0.25, y: y + 0.2, w: 0.9, h: 0.6, fontSize: 28, bold: true, color: C.teal, margin: 0, isTextBox: true });
    s.addText(h, { x: x + 1.2, y: y + 0.2, w: 4.5, h: 0.45, fontSize: 17, bold: true, color: C.navy, margin: 0, valign: 'middle', isTextBox: true });
    s.addText(b, { x: x + 1.2, y: y + 0.7, w: 4.55, h: 1.0, fontSize: 14, color: C.ink, margin: 0, valign: 'top', isTextBox: true });
  });
}
// 24 · Límites y siguiente paso
{
  const s = content('5 · Conclusiones', 'Lo que no afirmamos y lo que sigue',
    'Ser claros con los límites también es parte del resultado: estos datos permiten demostrar el método, no medir un ahorro.',
    notes(JULIAN, 'Leer los límites con naturalidad, sin disculparse. Agradecer y abrir las preguntas. Para responder, usar el anexo y el glosario.'));
  card(s, 0.6, 2.45, 5.95, 3.0, 'Lo que no afirmamos', ['Que la app ahorre dinero en una empresa real: no está medido.', 'Que los datos sean reales: son sintéticos.', 'Que la seguridad sea de producción: faltan el doble factor y la recuperación de contraseña.'], { hs: 17, bs: 15, hc: C.orange });
  card(s, 6.78, 2.45, 5.95, 3.0, 'Siguiente paso', ['Piloto con ventas reales de una empresa.', 'Acordar los costos de faltante y de mantener inventario.', 'Evaluar con un período nuevo antes de cambiar de método.'], { hs: 17, bs: 15 });
  s.addText('Gracias. ¿Preguntas?', { x: 0.6, y: 5.65, w: 12.13, h: 0.7, fontSize: 28, bold: true, color: C.navy, align: 'center', margin: 0, valign: 'middle', isTextBox: true });
}

// =====================================================================
startSection('Anexo para preguntas');
// 25 · Anexo A
{
  const s = content('Anexo A · Apoyo para preguntas', 'Configuración de los modelos',
    'Los hiperparámetros se fijaron antes de entrenar y no hubo búsqueda de hiperparámetros. El árbol y el bosque son implementaciones propias en NumPy.',
    notes(JOHN, 'Ridge: las variables se escalan con los datos de entrenamiento. Árbol: busca umbrales en cada variable que reduzcan el error cuadrático. Bosque: muestreo bootstrap por filas de entrenamiento; semilla 42 y 42 + k para el árbol k. No se usa el error OOB como sustituto de la validación temporal.', 'models/*.json y training/entrenar_experimento_03.py.'));
  table(s, [['Modelo', 'Configuración', 'Detalle'], ['Ridge', 'α = 10 (penalización L2)', 'Escala con el entrenamiento; salidas negativas a cero'], ['Árbol de regresión', 'CART, profundidad 5, 10 ejemplos por hoja', 'Predice el promedio de la hoja alcanzada'], ['Bosque aleatorio', '80 árboles, profundidad 7, 8 por hoja', '4 variables al azar por división; semilla 42']],
    0.6, 2.5, 12.13, [2.6, 4.6, 4.93], { rowH: 0.8, fs: 16 });
  note(s, 'Los modelos activos son los entrenados hasta el 10/08/2026 (corte 3) y no cambian al usarlos.', C.teal);
}
// 26 · Anexo B
{
  const s = content('Anexo B · Apoyo para preguntas', 'Estabilidad en tres cortes',
    'Repetimos la validación desde tres orígenes (11/07, 26/07 y 10/08/2026) para ver si el orden de los modelos se mantenía. En el agregado, el orden es el mismo que en la validación.',
    notes(JOHN, 'Es una ampliación retrospectiva, no una evaluación independiente nueva. Los cortes comparten fechas, así que no se calculan intervalos de confianza. Se usan predicciones fuera del ajuste en cada corte.', 'training/experimento_03/metricas_por_corte.csv.'));
  bar(s, ['Promedio 28', 'Ridge', 'Árbol', 'Bosque'], [5.035, 4.735, 5.358, 4.695], 0.6, 2.4, 7.4, 3.9, 3, { title: 'Error diario agregado de los tres cortes (MAE, unidades)', fmt: '0.000', max: 6.3 });
  card(s, 8.3, 2.45, 4.43, 3.8, 'Cómo leerlo', ['1.080 predicciones por método.', 'Los cortes se solapan: hay 720 casos únicos.', 'Confirma el error diario, no el del plazo.'], { hs: 17, bs: 15 });
}
// 27 · Anexo C
{
  const s = content('Anexo C · Apoyo para preguntas', 'El test original favoreció al promedio de 28 días',
    'La prueba del 10/09 al 09/10/2026 se usó una sola vez, antes de crear el árbol y el bosque, para comparar el promedio de 28 días con SBA (un método para demanda intermitente).',
    notes(JOHN, 'Este test se consumió antes de diseñar los modelos nuevos. No se afirma que el bosque o el árbol ganen una prueba final. El promedio ganó en 10 de los 12 productos.', 'training/fase_05/metricas_test_principales.csv.'));
  bar(s, ['Promedio 28 días', 'SBA'], [18.99, 21.67], 0.6, 2.4, 6.4, 3.9, 0, { title: 'Error en el plazo en la prueba (MAE, unidades)', max: 25 });
  card(s, 7.3, 2.45, 5.43, 3.8, 'Resultado', ['SBA tuvo 14,13 % más error.', 'El promedio ganó en 10 de los 12 productos.', 'Los modelos nuevos no se evaluaron en esta prueba.'], { hs: 17, bs: 15 });
}
// 28 · Anexo D
{
  const s = content('Anexo D · Apoyo para preguntas', 'Los ocho métodos de la comparación',
    'En la comparación original probamos cinco métodos además de Ridge; después se añadieron el árbol y el bosque.',
    notes(JOHN, 'En la validación original, el error en el plazo fue: promedio de 28 días 11,255; SBA 11,838; Ridge 12,418; Croston 12,703 unidades. Por eso el protocolo original congeló SBA frente al promedio antes de la prueba.', 'fase_05/protocolo_congelado.json.'));
  table(s, [['Método', 'Cómo pronostica'], ['Promedio de 7 días', 'Consumo de la última semana'], ['Promedio de 28 días', 'Consumo de las últimas cuatro semanas'], ['Referencia semanal', 'Repite la semana anterior'],
    ['Ridge', 'Combina las variables con pesos'], ['Croston', 'Estima por separado cuánto se vende y cada cuánto'], ['SBA', 'Corrige el sesgo de Croston'], ['Árbol de regresión', 'Aprende reglas de división'], ['Bosque aleatorio', 'Promedia 80 árboles']],
  0.6, 2.4, 7.6, [2.8, 4.8], { rowH: 0.43, fs: 14 });
  card(s, 8.45, 2.4, 4.28, 3.87, 'Error en el plazo (validación original)', ['Promedio de 28 días: 11,26', 'SBA: 11,84', 'Ridge: 12,42', 'Croston: 12,70'], { hs: 16, bs: 15, hh: 0.75 });
}
// 29 · Anexo E
{
  const s = content('Anexo E · Apoyo para preguntas', 'Escenario de agotamiento',
    'Si no llegara mercancía, ¿qué día se agotaría cada producto? Es un escenario condicional: supone el stock del 9 de septiembre y ninguna entrada.',
    notes(JOHN, 'Los casos sin agotamiento dentro de los 30 días se tratan como censurados. Los modelos nuevos no se evaluaron en este escenario. Es un indicador secundario: no cambia el resultado principal.'));
  table(s, [['Indicador', 'Promedio 28 días', 'SBA'], ['Error medio en la fecha', '1,000 días', '0,875 días'], ['Agotamientos detectados', '8 de 9', '8 de 9']], 0.6, 2.5, 7.6, [3.4, 2.1, 2.1], { rowH: 0.8, fs: 16 });
  card(s, 8.45, 2.5, 4.28, 3.75, 'Cómo leerlo', ['El error de fecha se mide sobre 8 casos comparables.', 'No son agotamientos observados en una operación real.'], { hs: 17, bs: 15 });
}
// 30 · Glosario
{
  const s = content('Anexo F · Apoyo para preguntas', 'Glosario',
    'Los términos técnicos que usamos en la presentación, explicados en una línea.',
    notes(JULIAN, 'Cualquiera de los tres puede usar esta diapositiva para responder una pregunta de vocabulario.'));
  const g = [['SKU', 'Código de cada producto'], ['Plazo (L)', 'Días que tarda el proveedor en entregar'], ['Stock de seguridad', 'Colchón para cubrir la variación de la demanda'], ['Tasa de servicio', 'Unidades vendidas ÷ unidades demandadas'],
    ['MAE', 'Error promedio en unidades'], ['RMSE', 'Error que castiga más los errores grandes'], ['WAPE', 'Error total ÷ total vendido'], ['Fuga de información', 'Usar datos que no se tendrían a tiempo'],
    ['Sobreajuste', 'Resultados que solo funcionan en los datos usados para elegir'], ['Clase ABC', 'Prioridad de conteo según el valor consumido'], ['IRA', 'Exactitud del registro de inventario'], ['Kárdex', 'Registro de entradas y salidas de inventario']];
  const half = 6;
  table(s, [['Término', 'Significado'], ...g.slice(0, half)], 0.6, 2.4, 5.95, [2.1, 3.85], { rowH: 0.5, fs: 13 });
  table(s, [['Término', 'Significado'], ...g.slice(half)], 6.78, 2.4, 5.95, [2.1, 3.85], { rowH: 0.5, fs: 13 });
}

pres.writeFile({ fileName: OUT }).then(f => console.log('creado', f));
