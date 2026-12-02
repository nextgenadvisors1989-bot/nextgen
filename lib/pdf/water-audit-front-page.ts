/**
 * Front page of the Water Audit Report: the one-page dashboard the client designed (header with the audit period, the ten numbered sections of the report as tiles, the
 * key figures, the trend chart, the water balance, the opportunities and the implementation plan), filled from what the audit team entered in the form.
 *
 * Nothing on the page is made up: every number is worked out from the tables of the form (water sources, trends, water balance, treatment and reuse, recommendations,
 * implementation plan), a tile with nothing entered says so, and the figures are in KLD (kilolitres per day) as the form's annual figures are in KL.
 * The page is A4 landscape; the report goes on in portrait after it.
 */
import { richTextToPlain, type AttachedFile } from '@/lib/forms/form-document-model';
import { setFont, type Doc } from '@/lib/pdf/base';
import { drawIcon } from '@/lib/pdf/icons';
import type { FormStructure, TableRowMap, ValueMap } from '@/services/dynamic-form-rules';

export const WATER_AUDIT_FORM_NAME = 'Water Audit Report';

const C = {
  navy: '#0b3a73', blue: '#1469c7', sky: '#2f8fe0', teal: '#0e9aa7', green: '#12a37f', purple: '#6f4bc8', orange: '#ef8a17', red: '#d6453d',
  ink: '#10243f', text: '#27415f', muted: '#62788f', tile: '#f6fbff', tileLine: '#cfe3f6', white: '#ffffff', row: '#eaf4fd',
};
const SLICES = ['#1f7bd8', '#12a37f', '#f29a1a', '#d6453d', '#7a5ad6', '#2fb6c9', '#8a99ab', '#c9a227'];

export interface FrontPageData {
  title: string; company: string; location: string; period: string; preparedBy: string; logo?: AttachedFile;
  kpis: { total: string; reused: string; saving: string; annual: string };
  summary: string; intro: string; steps: string[]; scope: string[]; instruments: string[];
  sources: { name: string; kld: number; share: number }[]; sourcesTotal: number;
  trend: { label: string; value: number }[];
  treatment: { unit: string; kld: number }[]; treatedTotal: number;
  reuse: { use: string; kld: number }[]; reuseTotal: number; reusePct: number | null;
  photo?: AttachedFile;
  balance: { label: string; kld: number }[]; balanceTotal: number; evaporation: number; consumptive: number; unaccounted: number; unaccountedPct: number;
  opportunities: { name: string; kld: number; lakhs: number; payback: number | null }[]; oppTotal: { kld: number; lakhs: number };
  plan: { action: string; date: string; owner: string; status: string }[];
  annexures: { code: string; title: string; detail: string }[];
  footer: { label: string; value: string }[];
}

/* ───────────────────────────── the figures ───────────────────────────── */

const num = (v: unknown): number => { const n = Number(String(v ?? '').replace(/,/g, '').trim()); return Number.isFinite(n) ? n : 0; };
const str = (v: unknown): string => (v === null || v === undefined ? '' : String(v).trim());
const fmt = (n: number, digits = 0): string => (Number.isFinite(n) ? n.toLocaleString('en-IN', { maximumFractionDigits: digits, minimumFractionDigits: 0 }) : '-');
const clip = (s: string, n: number): string => (s.length > n ? `${s.slice(0, n - 1).trimEnd()}…` : s);
const DAYS = 365;

export function buildFrontPage(input: { structure: FormStructure; values: ValueMap; tableRows: TableRowMap; files?: Map<number, AttachedFile>; fallbackCompany?: string }): FrontPageData {
  const { values, tableRows } = input;
  const field = (key: string) => input.structure.fields.find((f) => String(f.field_key) === key);
  const text = (...keys: string[]) => {
    for (const key of keys) {
      const raw = values[key];
      if (raw === null || raw === undefined || raw === '') continue;
      const out = field(key) && String(field(key)!.field_type) === 'rich_text' ? richTextToPlain(raw) : str(raw);
      if (out) return out;
    }
    return '';
  };
  const rows = (key: string) => tableRows[key] ?? [];
  const fileIds = (key: string): number[] => {
    const raw = values[key];
    return (Array.isArray(raw) ? raw : raw ? [raw] : []).map(Number).filter((id) => Number.isInteger(id) && id > 0);
  };
  const firstImage = (key: string) => fileIds(key).map((id) => input.files?.get(id)).find((f) => f?.image);
  const logoId = Number(values.logo);

  // water sources
  const sources = rows('sources').map((r) => ({ name: str(r.source), kld: num(r.used) || num(r.capacity) })).filter((r) => r.name && r.kld > 0);
  const sourcesTotal = sources.reduce((a, r) => a + r.kld, 0);

  // balance
  const balanceRows = rows('balance').map((r) => ({ item: str(r.item), kld: num(r.quantity) })).filter((r) => r.item && r.kld > 0);
  const inflow = balanceRows.filter((r) => /^inflow/i.test(r.item)).reduce((a, r) => a + r.kld, 0);
  const outflows = balanceRows.filter((r) => /^outflow/i.test(r.item));
  const outLabel = (item: string) => item.replace(/^outflow\s*-\s*/i, '').replace(/^./, (c) => c.toUpperCase());
  const byLabel = new Map<string, number>();
  for (const r of outflows) byLabel.set(outLabel(r.item), (byLabel.get(outLabel(r.item)) ?? 0) + r.kld);
  let balance = [...byLabel.entries()].map(([label, kld]) => ({ label, kld }));
  if (balance.length === 0) balance = rows('area_wise').map((r) => ({ label: str(r.area), kld: num(r.consumption) })).filter((r) => r.label && r.kld > 0);
  const outTotal = balance.reduce((a, r) => a + r.kld, 0);
  const unaccounted = inflow > outTotal ? inflow - outTotal : 0;
  const balanceTotal = inflow || outTotal;
  const find = (re: RegExp) => balance.filter((r) => re.test(r.label)).reduce((a, r) => a + r.kld, 0);
  const evaporation = find(/evaporation/i) || rows('evaporation').reduce((a, r) => a + num(r.loss), 0) / DAYS;
  const consumptive = find(/domestic|dust|plantation/i);

  // trend by financial year (the monthly rows of a year are averaged per day)
  const years = new Map<string, { kl: number; months: number }>();
  for (const r of rows('trends')) {
    const year = str(r.year);
    if (!year) continue;
    const kl = num(r.consumption) || num(r.domestic) + num(r.industrial) + num(r.dust);
    const entry = years.get(year) ?? { kl: 0, months: 0 };
    entry.kl += kl;
    if (str(r.month)) entry.months += 1;
    years.set(year, entry);
  }
  const trend = [...years.entries()].map(([label, v]) => ({ label, value: v.kl / (v.months ? v.months * 30.4167 : DAYS) })).filter((t) => t.value > 0).slice(-4);

  // treatment and reuse
  const treatment = rows('treatment_units').map((r) => ({ unit: str(r.unit), kld: num(r.treated) || num(r.capacity) })).filter((r) => r.unit);
  const reuse = rows('reuse').map((r) => ({ use: str(r.use), kld: num(r.quantity) })).filter((r) => r.use);
  const treatedTotal = treatment.reduce((a, r) => a + r.kld, 0);
  const reuseTotal = reuse.reduce((a, r) => a + r.kld, 0) || num(values.recycled) / DAYS;

  // opportunities
  const tariff = num(values.water_cost);
  const recs = rows('water_recommendations').map((r) => {
    const klYear = num(r.saving);
    const value = num(r.saving_value) || klYear * tariff;
    const cost = num(r.cost);
    return { name: str(r.recommendation), kld: klYear / DAYS, lakhs: value / 100000, payback: value > 0 && cost > 0 ? (cost / value) * 12 : null, klYear };
  }).filter((r) => r.name);
  const oppTotal = { kld: recs.reduce((a, r) => a + r.kld, 0), lakhs: recs.reduce((a, r) => a + r.lakhs, 0) };

  const latestSpecific = rows('specific').map((r) => ({ year: str(r.year), v: num(r.specific) || (num(r.production) ? num(r.water) / num(r.production) : 0) })).filter((r) => r.v > 0).pop();
  const totalKld = inflow || sourcesTotal || num(values.total_consumption) / DAYS || (trend.length ? trend[trend.length - 1].value : 0);
  const savingKld = oppTotal.kld || num(values.saving_potential) / DAYS;
  const reusePct = totalKld > 0 && reuseTotal > 0 ? (reuseTotal / totalKld) * 100 : null;
  const period = text('audit_period') || text('period');

  const annexCount = (key: string) => fileIds(key).length;
  const annexures = [
    { code: 'A1', title: 'Measured Data', detail: 'Flow, power and level readings', n: annexCount('annex_measured') },
    { code: 'A2', title: 'Data Provided by the Client', detail: 'Meter readings / bills / drawings', n: annexCount('annex_client') },
    { code: 'A3', title: 'Other Attachments', detail: 'Supporting documents', n: annexCount('annex_other') },
    { code: 'A4', title: 'Instruments Used', detail: 'Calibration details', n: rows('instruments').filter((r) => str(r.instrument)).length },
    { code: 'A5', title: 'Rain Water Harvesting', detail: 'Photographs of structures', n: annexCount('rwh_photos') },
  ].filter((a) => a.n > 0).map((a) => ({ code: a.code, title: a.title, detail: `${a.detail} (${a.n})` }));

  return {
    title: text('report_title') || WATER_AUDIT_FORM_NAME,
    company: text('project_name', 'facility_unit_name', 'organisation') || input.fallbackCompany || '',
    location: text('district_state', 'location'),
    period,
    preparedBy: text('prepared_by', 'audit_team'),
    logo: Number.isInteger(logoId) && logoId > 0 ? input.files?.get(logoId) : undefined,
    kpis: {
      total: totalKld > 0 ? fmt(totalKld) : '-', reused: reuseTotal > 0 ? fmt(reuseTotal) : '-', saving: savingKld > 0 ? fmt(savingKld) : '-',
      annual: oppTotal.lakhs > 0 ? fmt(oppTotal.lakhs, 1) : '-',
    },
    summary: clip(text('summary'), 300), intro: clip(text('industry_profile'), 330),
    steps: rows('process_steps').map((r) => str(r.step)).filter(Boolean).slice(0, 6),
    scope: (Array.isArray(values.scope) ? (values.scope as unknown[]) : str(values.scope) ? str(values.scope).split(/\s*[,;]\s*/) : []).map(str).filter(Boolean).slice(0, 9),
    instruments: rows('instruments').map((r) => str(r.instrument)).filter(Boolean).slice(0, 3),
    sources: sources.slice(0, 5).map((s) => ({ ...s, share: sourcesTotal > 0 ? (s.kld / sourcesTotal) * 100 : 0 })), sourcesTotal,
    trend,
    treatment: treatment.slice(0, 4), treatedTotal, reuse: reuse.slice(0, 4), reuseTotal, reusePct,
    photo: firstImage('fig_etp') ?? firstImage('fig_location') ?? firstImage('rwh_photos'),
    balance: balance.sort((a, b) => b.kld - a.kld).slice(0, 6), balanceTotal, evaporation, consumptive, unaccounted, unaccountedPct: balanceTotal > 0 ? (unaccounted / balanceTotal) * 100 : 0,
    opportunities: recs.slice(0, 5), oppTotal,
    plan: rows('implementation').map((r) => ({ action: str(r.action), date: str(r.timeline), owner: str(r.owner), status: str(r.status) })).filter((r) => r.action).slice(0, 5),
    annexures: annexures.slice(0, 5),
    footer: [
      latestSpecific ? { label: 'Specific water consumption', value: `${fmt(latestSpecific.v, 2)} KL per tonne${latestSpecific.year ? ` (${latestSpecific.year})` : ''}` } : { label: 'Water use', value: totalKld > 0 ? `${fmt(totalKld)} KLD` : 'Not entered' },
      { label: 'Treated water reuse', value: reusePct !== null ? `${fmt(reusePct)}% of total water use` : 'Not entered' },
      { label: 'Water saving potential', value: savingKld > 0 ? `${fmt(savingKld)} KLD${oppTotal.lakhs > 0 ? ` - Rs ${fmt(oppTotal.lakhs, 1)} lakhs a year` : ''}` : 'Not entered' },
      { label: 'Audit period', value: period || 'Not entered' },
    ],
  };
}

/* ───────────────────────────── drawing ───────────────────────────── */

const DESIGN_W = 1536;
const DESIGN_H = 1024;

export function drawFrontPage(doc: Doc, d: FrontPageData): void {
  const W = doc.page.width;
  const H = doc.page.height;
  const sx = W / DESIGN_W;
  const sy = H / DESIGN_H;
  const X = (v: number) => v * sx;
  const Y = (v: number) => v * sy;
  const saved = doc.page.margins.bottom;
  doc.page.margins.bottom = 0;

  const text = (s: string, x: number, y: number, o: { size?: number; bold?: boolean; color?: string; width?: number; align?: 'left' | 'center' | 'right'; height?: number } = {}) => {
    setFont(doc, o.size ?? 6, { bold: o.bold });
    doc.fillColor(o.color ?? C.text).text(s, x, y, { width: o.width ?? 200, align: o.align ?? 'left', height: o.height ?? (o.size ?? 6) * 1.25, ellipsis: true, lineBreak: false });
  };
  const wrap = (s: string, x: number, y: number, w: number, h: number, o: { size?: number; color?: string; bold?: boolean } = {}) => {
    setFont(doc, o.size ?? 6, { bold: o.bold });
    doc.fillColor(o.color ?? C.text).text(s, x, y, { width: w, height: h, ellipsis: true, lineGap: 0.6 });
  };

  // background and header
  doc.rect(0, 0, W, H).fill('#eef5fb');
  const grad = doc.linearGradient(0, 0, W, Y(88));
  grad.stop(0, '#0a3f86').stop(1, '#1388d6');
  doc.rect(0, 0, W, Y(88)).fill(grad);
  const logoSize = Y(70);
  if (d.logo?.image) {
    const img = d.logo.image;
    const s = Math.min(logoSize / img.width, logoSize / img.height);
    doc.save().roundedRect(X(24), Y(9), logoSize + 6, logoSize, 5).fill('#ffffff').restore();
    try { doc.image(img.data, X(24) + 3 + (logoSize - img.width * s) / 2, Y(9) + (logoSize - img.height * s) / 2, { width: img.width * s, height: img.height * s }); } catch { /* an unreadable logo is left out */ }
  } else {
    doc.save().fillColor('#ffffff').circle(X(24) + logoSize / 2, Y(44), logoSize / 2).fill().restore();
    drawIcon(doc, 'drop', X(24) + logoSize / 2, Y(44), logoSize * 0.55, C.blue, 2.2);
  }
  const titleX = X(24) + logoSize + 14;
  // three lines inside the 88-unit band (about 51 pt): title, company, prepared by - each line starts after the one above it has ended
  text(d.title, titleX, Y(9), { size: 17, bold: true, color: '#ffffff', width: X(700) });
  text(d.company ? `M/s. ${d.company.replace(/^M\/s\.?\s*/i, '')}` : 'Name of the industry / project', titleX, Y(46), { size: 9.5, color: '#d8ecff', width: X(700) });
  if (d.preparedBy) text(`Prepared by: ${d.preparedBy}`, titleX, Y(72), { size: 6.5, color: '#bcdcff', width: X(640) });
  let hx = X(700);
  if (d.location) {
    drawIcon(doc, 'pin', hx, Y(44), 14, '#ffffff', 1.5);
    text(d.location, hx + 12, Y(38), { size: 8, bold: true, color: '#ffffff', width: X(200), height: 22 });
    hx += X(250);
  }
  if (d.period) {
    drawIcon(doc, 'calendar', hx, Y(44), 14, '#ffffff', 1.5);
    text('Audit Period', hx + 12, Y(30), { size: 6.5, color: '#bcdcff', width: X(220) });
    text(d.period, hx + 12, Y(44), { size: 8, bold: true, color: '#ffffff', width: X(230) });
  }
  const pillX = X(1230);
  doc.save().roundedRect(pillX, Y(16), X(280), Y(56), 8).fill('#17a870').restore();
  drawIcon(doc, 'leaf', pillX + 16, Y(44), 16, '#ffffff', 1.6);
  text('Water Use Efficiency', pillX + 30, Y(28), { size: 8, bold: true, color: '#ffffff', width: X(240) });
  text('Save Water  Green Future', pillX + 30, Y(44), { size: 6.5, color: '#eafff5', width: X(240) });

  // sidebar: the ten sections
  doc.rect(0, Y(88), X(222), Y(890)).fill('#0b3a73');
  const names = ['Executive Summary', 'Introduction', 'Scope of Work', 'Methodology', 'Present Water Usage', 'Treatment & Recycling', 'Data Analysis & Results', 'Conservation Opportunities', 'Implementation Plan', 'Annexures'];
  const icons = ['home', 'file', 'target', 'cog', 'drop', 'leaf', 'chart', 'search', 'clipboard', 'layers'];
  names.forEach((n, i) => {
    const y = Y(92 + i * 47);
    if (i > 0) doc.save().strokeColor('#1b568f').lineWidth(0.4).moveTo(X(10), y).lineTo(X(212), y).stroke().restore();
    drawIcon(doc, icons[i], X(34), y + Y(23), 11, '#bfe0ff', 1.5);
    wrap(`${i + 1}. ${n}`, X(54), y + Y(13), X(160), 22, { size: 6.3, bold: true, color: '#ffffff' });
  });
  const photoTop = Y(575);
  const water = doc.linearGradient(0, photoTop, 0, Y(975));
  water.stop(0, '#0f6fb8').stop(1, '#0a3f86');
  doc.rect(0, photoTop, X(222), Y(975) - photoTop).fill(water);
  for (let k = 0; k < 6; k += 1) {
    const y = photoTop + Y(40 + k * 62);
    doc.save().strokeColor('#5db4ee').opacity(0.35).lineWidth(0.8).moveTo(0, y).bezierCurveTo(X(60), y - 10, X(120), y + 12, X(222), y - 6).stroke().restore();
  }
  drawIcon(doc, 'drop', X(111), photoTop + Y(120), 34, '#bfe6ff', 1.6);
  wrap('Every Drop Counts for a Sustainable Tomorrow', X(14), photoTop + Y(250), X(194), 60, { size: 10, color: '#ffffff', bold: true });

  // tiles
  const tile = (n: number, title: string, x: number, y: number, w: number, h: number, color: string) => {
    const px = X(x), py = Y(y), pw = X(w), ph = Y(h), hh = Y(34);
    doc.save().roundedRect(px, py, pw, ph, 5).fillAndStroke(C.tile, C.tileLine).restore();
    doc.save().roundedRect(px, py, pw, hh, 5).fill(color).restore();
    doc.save().rect(px, py + hh - 6, pw, 6).fill(color).restore();
    text(`${n}.  ${title}`, px + 8, py + hh / 2 - 4.5, { size: 7.5, bold: true, color: '#ffffff', width: pw - 12 });
    return { x: px + 7, y: py + hh + 5, w: pw - 14, h: ph - hh - 9 };
  };
  const empty = (b: { x: number; y: number; w: number; h: number }, s = 'Not entered in the form') => text(s, b.x, b.y + b.h / 2 - 4, { size: 6.5, color: C.muted, width: b.w, align: 'center' });
  type Box = { x: number; y: number; w: number; h: number };
  const miniTable = (b: Box, head: string[], body: string[][], widths: number[], o: { fill?: string; total?: string[]; size?: number; right?: number[] } = {}) => {
    const size = o.size ?? 5.8;
    const rowH = size + 5.2;
    const total = widths.reduce((a, v) => a + v, 0);
    const colX = widths.map((_, i) => b.x + (widths.slice(0, i).reduce((a, v) => a + v, 0) / total) * b.w);
    const colW = widths.map((v) => (v / total) * b.w);
    let y = b.y;
    doc.save().rect(b.x, y, b.w, rowH).fill(o.fill ?? C.blue).restore();
    head.forEach((h, i) => text(h, colX[i] + 2, y + 2.6, { size, bold: true, color: '#ffffff', width: colW[i] - 3, align: (o.right ?? []).includes(i) ? 'right' : 'left' }));
    y += rowH;
    body.forEach((r, k) => {
      if (k % 2 === 0) doc.save().rect(b.x, y, b.w, rowH).fill('#ffffff').restore(); else doc.save().rect(b.x, y, b.w, rowH).fill(C.row).restore();
      r.forEach((c, i) => text(c, colX[i] + 2, y + 2.6, { size, color: C.ink, width: colW[i] - 3, align: (o.right ?? []).includes(i) ? 'right' : 'left' }));
      y += rowH;
    });
    if (o.total) {
      doc.save().rect(b.x, y, b.w, rowH).fill('#cfe6f9').restore();
      o.total.forEach((c, i) => text(c, colX[i] + 2, y + 2.6, { size, bold: true, color: C.ink, width: colW[i] - 3, align: (o.right ?? []).includes(i) ? 'right' : 'left' }));
      y += rowH;
    }
    return y;
  };

  /* 1 */
  let b = tile(1, 'Executive Summary', 232, 102, 663, 203, C.blue);
  text(d.company || 'Name of the industry / project', b.x, b.y, { size: 7.5, bold: true, color: C.ink, width: X(290) });
  if (d.location) text(d.location, b.x, b.y + 10, { size: 6.2, color: C.muted, width: X(290) });
  if (d.summary) wrap(d.summary, b.x, b.y + 24, X(300), b.h - 26, { size: 6.2 }); else text('The summary of the audit is not entered yet.', b.x, b.y + 24, { size: 6.2, color: C.muted, width: X(300) });
  const kpis: [string, string, string, string][] = [
    ['Total Water Use (KLD)', d.kpis.total, '#1f7bd8', 'drop'], ['Treated & Reused (KLD)', d.kpis.reused, '#3aa85a', 'leaf'],
    ['Water Savings Potential (KLD)', d.kpis.saving, '#6d55c9', 'target'], ['Annual Saving (Rs Lakhs)', d.kpis.annual, '#f29a1a', 'rupee'],
  ];
  kpis.forEach(([label, value, color, icon], i) => {
    const kx = b.x + b.w - X(340) + (i % 2) * (X(168) + 3);
    const ky = b.y + Math.floor(i / 2) * (Y(78) + 3);
    doc.save().roundedRect(kx, ky, X(168), Y(78), 5).fill(color).restore();
    drawIcon(doc, icon, kx + 15, ky + Y(39), 15, '#ffffff', 1.5);
    wrap(label, kx + 28, ky + 5, X(168) - 32, 16, { size: 5.6, color: '#ffffff' });
    text(value, kx + 28, ky + Y(40), { size: 15, bold: true, color: '#ffffff', width: X(168) - 32 });
  });

  /* 2 */
  b = tile(2, 'Introduction', 908, 102, 614, 203, C.teal);
  if (d.intro) wrap(d.intro, b.x, b.y, X(300), b.h, { size: 6.2 }); else text('About the industry is not entered yet.', b.x, b.y, { size: 6.2, color: C.muted, width: X(300) });
  const px0 = b.x + X(318);
  text('Process Flow', px0, b.y, { size: 7, bold: true, color: C.ink, width: X(270) });
  if (d.steps.length === 0) text('Steps of the process are not entered.', px0, b.y + 16, { size: 6, color: C.muted, width: X(270) });
  d.steps.forEach((s, i) => {
    const gap = X(280) / Math.max(d.steps.length, 1);
    const cx = px0 + gap * i + gap / 2;
    doc.save().fillColor('#ffffff').strokeColor(C.sky).lineWidth(1.1).circle(cx, b.y + 38, 13).fillAndStroke().restore();
    text(String(i + 1), cx - 6, b.y + 33, { size: 8.5, bold: true, color: C.blue, width: 12, align: 'center' });
    wrap(s, cx - gap / 2 + 1, b.y + 56, gap - 2, 22, { size: 5.8, color: C.ink, bold: true });
    if (i < d.steps.length - 1) drawIcon(doc, 'arrow', cx + gap / 2, b.y + 38, 7, C.sky, 1.5);
  });

  /* 3 */
  b = tile(3, 'Scope of Work', 232, 322, 293, 238, C.blue);
  if (d.scope.length === 0) empty(b);
  d.scope.forEach((s, i) => {
    const y = b.y + 1 + i * Y(23);
    drawIcon(doc, 'check', b.x + 5, y + 4, 7, C.blue, 2);
    text(s, b.x + 14, y, { size: 5.9, color: C.ink, width: b.w - 16 });
  });

  /* 4 */
  b = tile(4, 'Methodology', 538, 322, 459, 238, C.purple);
  const steps = [['Data Collection', 'clipboard'], ['Field Study', 'search'], ['Monitoring & Measurement', 'gauge'], ['Analysis', 'chart'], ['Report & Recommendations', 'file']];
  steps.forEach(([label, icon], i) => {
    const gap = b.w / 5;
    const cx = b.x + gap * i + gap / 2;
    doc.save().fillColor('#7a5ad6').roundedRect(cx - 11, b.y, 22, 22, 5).fill().restore();
    drawIcon(doc, icon, cx, b.y + 11, 13, '#ffffff', 1.6);
    wrap(label, cx - gap / 2 + 1, b.y + 25, gap - 2, 16, { size: 5.3, color: C.ink, bold: true });
    if (i < 4) drawIcon(doc, 'arrow', cx + gap / 2, b.y + 11, 6, C.purple, 1.4);
  });
  text('Instruments used', b.x, b.y + 50, { size: 6.5, bold: true, color: C.ink, width: b.w });
  if (d.instruments.length === 0) text('Instruments are not entered in the form.', b.x, b.y + 64, { size: 6, color: C.muted, width: b.w });
  d.instruments.forEach((s, i) => {
    const w = b.w / 3;
    const x = b.x + w * i;
    doc.save().roundedRect(x + 2, b.y + 62, w - 6, 46, 5).fillAndStroke('#ffffff', '#d9cff5').restore();
    drawIcon(doc, 'gauge', x + w / 2 - 1, b.y + 79, 18, C.purple, 1.6);
    wrap(s, x + 5, b.y + 94, w - 12, 12, { size: 5.5, color: C.ink, bold: true });
  });

  /* 5 */
  b = tile(5, 'Present Water Usage', 1008, 322, 514, 238, C.blue);
  if (d.sources.length === 0) {
    empty({ ...b, w: b.w * 0.5 }, 'Water sources are not entered');
  } else {
    miniTable({ ...b, w: b.w * 0.52 }, ['Water Sources', 'KLD', '% Share'], d.sources.map((s) => [clip(s.name, 24), fmt(s.kld, 1), `${fmt(s.share, 1)}%`]), [1.7, 1, 0.8],
      { total: ['Total', fmt(d.sourcesTotal, 1), '100%'], right: [1, 2] });
  }
  const cx0 = b.x + b.w * 0.55;
  const cw = b.w * 0.45;
  text('Water Consumption Trend (KLD)', cx0, b.y, { size: 6.4, bold: true, color: C.ink, width: cw });
  if (d.trend.length === 0) {
    text('Add the monthly figures of the last years (4.1) to see the trend.', cx0, b.y + 34, { size: 5.8, color: C.muted, width: cw });
  } else {
    const max = Math.max(...d.trend.map((t) => t.value)) * 1.15 || 1;
    const baseY = b.y + b.h - 14;
    const top = b.y + 16;
    doc.save().strokeColor('#b8cde0').lineWidth(0.5).moveTo(cx0, baseY).lineTo(cx0 + cw, baseY).stroke().restore();
    const slot = cw / d.trend.length;
    const barColors = ['#2b7be4', '#2fb6c9', '#48b868', '#f28c28'];
    d.trend.forEach((t, i) => {
      const h = ((baseY - top) * t.value) / max;
      const x = cx0 + slot * i + slot * 0.2;
      doc.save().rect(x, baseY - h, slot * 0.6, h).fill(barColors[i % 4]).restore();
      text(fmt(t.value), x - 6, baseY - h - 8, { size: 5.6, bold: true, color: C.ink, width: slot * 0.6 + 12, align: 'center' });
      text(clip(t.label, 10), cx0 + slot * i, baseY + 2.5, { size: 5.2, color: C.muted, width: slot, align: 'center' });
    });
  }

  /* 6 */
  b = tile(6, 'Water & Wastewater Treatment & Recycling Practices', 232, 575, 634, 193, C.green);
  const half = b.w * 0.36;
  text('Treatment Systems', b.x, b.y, { size: 6.4, bold: true, color: C.ink, width: half });
  if (d.treatment.length === 0) text('Not entered', b.x, b.y + 14, { size: 6, color: C.muted, width: half });
  else miniTable({ ...b, y: b.y + 10, w: half }, ['Unit', 'Capacity (KLD)'], d.treatment.map((t) => [clip(t.unit, 18), fmt(t.kld, 1)]), [1.5, 1], { fill: C.green, total: ['Total Treated', fmt(d.treatedTotal, 1)], right: [1] });
  const rx = b.x + half + 8;
  text('Reuse & Recycling', rx, b.y, { size: 6.4, bold: true, color: C.ink, width: half });
  if (d.reuse.length === 0) text('Not entered', rx, b.y + 14, { size: 6, color: C.muted, width: half });
  else miniTable({ ...b, x: rx, y: b.y + 10, w: half }, ['Use', 'KLD'], d.reuse.map((t) => [clip(t.use, 20), fmt(t.kld, 1)]), [1.7, 0.8], { fill: C.green, total: ['Total Reuse', fmt(d.reuseTotal, 1)], right: [1] });
  const photoX = rx + half + 8;
  const photoW = b.x + b.w - photoX;
  if (d.photo?.image) {
    const img = d.photo.image;
    const ph = Math.min(b.h - 38, 82);
    try {
      doc.save().roundedRect(photoX, b.y, photoW, ph, 4).clip();
      const s = Math.max(photoW / img.width, ph / img.height);
      doc.image(img.data, photoX + (photoW - img.width * s) / 2, b.y + (ph - img.height * s) / 2, { width: img.width * s, height: img.height * s });
      doc.restore();
    } catch { doc.restore(); }
  } else {
    doc.save().roundedRect(photoX, b.y, photoW, 82, 4).fill('#dff2ea').restore();
    drawIcon(doc, 'drop', photoX + photoW / 2, b.y + 41, 26, C.green, 1.6);
  }
  doc.save().roundedRect(photoX, b.y + b.h - 34, photoW, 30, 4).fillAndStroke('#ffffff', '#bfe3d6').restore();
  text('Treated Water Reuse', photoX + 4, b.y + b.h - 31, { size: 6.4, bold: true, color: C.green, width: photoW - 8, align: 'center' });
  text(d.reusePct !== null ? `${fmt(d.reusePct)}% of total water use` : 'Not worked out yet', photoX + 4, b.y + b.h - 20, { size: 6.4, color: C.ink, width: photoW - 8, align: 'center' });

  /* 7 */
  b = tile(7, 'Data Analysis & Results', 878, 575, 644, 193, C.purple);
  text('Water Balance (KLD)', b.x, b.y, { size: 6.4, bold: true, color: C.ink, width: b.w * 0.5 });
  if (d.balance.length === 0) {
    text('Fill the water balance table (4.4) to see the chart.', b.x, b.y + 20, { size: 6, color: C.muted, width: b.w * 0.5 });
  } else {
    const slices = [...d.balance];
    if (d.unaccounted > 0) slices.push({ label: 'Unaccounted', kld: d.unaccounted });
    const sum = slices.reduce((a, s) => a + s.kld, 0) || 1;
    const cxd = b.x + 36;
    const cyd = b.y + 52;
    const R = 31, r = 19;
    let a0 = -Math.PI / 2;
    slices.forEach((s, i) => {
      const a1 = a0 + (s.kld / sum) * Math.PI * 2;
      if (s.kld / sum > 0.9999) {
        doc.save().fillColor(SLICES[i % SLICES.length]).circle(cxd, cyd, R).fill().restore();
      } else {
        const large = a1 - a0 > Math.PI ? 1 : 0;
        const p = (rad: number, ang: number) => `${(cxd + rad * Math.cos(ang)).toFixed(2)} ${(cyd + rad * Math.sin(ang)).toFixed(2)}`;
        doc.path(`M ${p(R, a0)} A ${R} ${R} 0 ${large} 1 ${p(R, a1)} L ${p(r, a1)} A ${r} ${r} 0 ${large} 0 ${p(r, a0)} Z`).fill(SLICES[i % SLICES.length]);
      }
      a0 = a1;
    });
    doc.save().fillColor(C.tile).circle(cxd, cyd, r).fill().restore();
    text(fmt(d.balanceTotal), cxd - 16, cyd - 7, { size: 8.5, bold: true, color: C.ink, width: 32, align: 'center' });
    text('KLD', cxd - 16, cyd + 2.5, { size: 5.2, color: C.muted, width: 32, align: 'center' });
    slices.forEach((s, i) => {
      const y = b.y + 11 + i * 10.6;
      doc.save().rect(b.x + 76, y + 1.4, 5.5, 5.5).fill(SLICES[i % SLICES.length]).restore();
      text(clip(s.label, 14), b.x + 85, y, { size: 5.6, color: C.ink, width: 50 });
      text(fmt(s.kld, 1), b.x + 128, y, { size: 5.6, bold: true, color: C.ink, width: 22, align: 'right' });
      text(`${fmt((s.kld / sum) * 100, 1)}%`, b.x + 152, y, { size: 5.4, color: C.muted, width: 26, align: 'right' });
    });
  }
  const lx = b.x + b.w * 0.55;
  const lw = b.w * 0.45;
  text('Evaporation & Consumptive Losses', lx, b.y, { size: 6.4, bold: true, color: C.ink, width: lw });
  const lossTotal = d.evaporation + d.consumptive;
  miniTable({ ...b, x: lx, y: b.y + 10, w: lw }, ['Parameter', 'KLD', '%'], [
    ['Evaporation', d.evaporation > 0 ? fmt(d.evaporation, 1) : '-', d.balanceTotal > 0 && d.evaporation > 0 ? `${fmt((d.evaporation / d.balanceTotal) * 100, 1)}%` : '-'],
    ['Consumptive Use', d.consumptive > 0 ? fmt(d.consumptive, 1) : '-', d.balanceTotal > 0 && d.consumptive > 0 ? `${fmt((d.consumptive / d.balanceTotal) * 100, 1)}%` : '-'],
  ], [1.6, 0.9, 0.9], { fill: C.purple, total: ['Total', lossTotal > 0 ? fmt(lossTotal, 1) : '-', d.balanceTotal > 0 && lossTotal > 0 ? `${fmt((lossTotal / d.balanceTotal) * 100, 1)}%` : '-'], right: [1, 2] });
  doc.save().roundedRect(lx, b.y + b.h - 36, lw, 32, 4).fillAndStroke('#fff4e0', '#f2c276').restore();
  drawIcon(doc, 'flame', lx + 12, b.y + b.h - 20, 12, C.orange, 1.5);
  text('Unaccounted Difference', lx + 24, b.y + b.h - 31, { size: 6.2, bold: true, color: '#b3680a', width: lw - 28 });
  text(d.balanceTotal > 0 ? `${fmt(d.unaccounted, 1)} KLD (${fmt(d.unaccountedPct, 1)}%)` : 'Not worked out yet', lx + 24, b.y + b.h - 20, { size: 7, bold: true, color: C.ink, width: lw - 28 });

  /* 8 */
  b = tile(8, 'Water Conservation Opportunities', 232, 782, 482, 186, C.teal);
  if (d.opportunities.length === 0) empty(b, 'Recommendations (4.6) are not entered');
  else miniTable(b, ['No.', 'Opportunity', 'KLD saved', 'Rs lakhs/yr', 'Payback (mo)'], d.opportunities.map((o, i) => [String(i + 1), clip(o.name, 34), fmt(o.kld, 1), o.lakhs > 0 ? fmt(o.lakhs, 1) : '-', o.payback ? fmt(o.payback) : '-']),
    [0.4, 3.0, 1, 1.15, 1.25], { fill: C.teal, total: ['', 'Total Potential Savings', fmt(d.oppTotal.kld, 1), d.oppTotal.lakhs > 0 ? fmt(d.oppTotal.lakhs, 1) : '-', '-'], right: [2, 3, 4], size: 5.6 });

  /* 9 */
  b = tile(9, 'Implementation Plan', 724, 782, 464, 186, C.orange);
  if (d.plan.length === 0) empty(b, 'The implementation plan (9) is not entered');
  else miniTable(b, ['Action', 'Target Date', 'Responsibility', 'Status'], d.plan.map((p) => [clip(p.action, 32), clip(p.date, 14), clip(p.owner, 16), clip(p.status, 12)]), [2.6, 1.1, 1.3, 1], { fill: C.orange, size: 5.6 });

  /* 10 */
  b = tile(10, 'Annexures', 1198, 782, 324, 186, C.navy);
  if (d.annexures.length === 0) empty(b, 'No annexure is attached');
  d.annexures.forEach((a, i) => {
    const y = b.y + i * Y(32);
    doc.save().roundedRect(b.x, y, 15, 15, 4).fill('#dbe9f8').restore();
    text(a.code, b.x, y + 4.3, { size: 5.6, bold: true, color: C.navy, width: 15, align: 'center' });
    text(a.title, b.x + 20, y - 0.5, { size: 6.2, bold: true, color: C.ink, width: b.w - 22 });
    text(a.detail, b.x + 20, y + 7.5, { size: 5.3, color: C.muted, width: b.w - 22 });
  });

  // footer band
  doc.rect(0, Y(975), W, H - Y(975)).fill('#0b3a73');
  const fIcons = ['drop', 'leaf', 'target', 'calendar'];
  d.footer.forEach((f, i) => {
    const w = W / 4;
    const x = w * i;
    drawIcon(doc, fIcons[i], x + 28, Y(1000), 16, '#9fd0ff', 1.5);
    text(f.label, x + 44, Y(986), { size: 6.4, bold: true, color: '#ffffff', width: w - 52 });
    text(f.value, x + 44, Y(1002), { size: 5.8, color: '#bcdcff', width: w - 52 });
  });
  doc.page.margins.bottom = saved;
}
