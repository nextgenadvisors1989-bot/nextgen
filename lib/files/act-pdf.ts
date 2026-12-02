/**
 * The original PDF of an Act (the printed pages the Act builder's text was read from), kept beside the Act so the reader can show the exact pages, letters and alignment.
 *
 * One file per Act in ACT_PDF_PATH (default ./storage/act-pdfs): act-<id>.pdf. It is written in pieces (a proxy in front of the site may refuse one big request) into
 * act-<id>.part and moved into place when the last piece has arrived and the file starts like a PDF. No filename from a client reaches the disk.
 */
import { existsSync, statSync } from 'node:fs';
import { mkdir, open, rename, stat, unlink } from 'node:fs/promises';
import path from 'node:path';

const ROOT = path.resolve(process.cwd(), process.env.ACT_PDF_PATH ?? './storage/act-pdfs');
export const MAX_ACT_PDF_BYTES = Number(process.env.ACT_PDF_MAX_MB ?? 150) * 1024 * 1024;

export function actPdfFile(actId: number): string {
  if (!Number.isInteger(actId) || actId <= 0) throw new Error('Invalid Act');
  return path.join(ROOT, `act-${actId}.pdf`);
}

/** Size of the stored PDF, or null when the Act has none (cheap: used by the reader to show the button). */
export function actPdfSizeSync(actId: number): number | null {
  try {
    const file = actPdfFile(actId);
    return existsSync(file) ? statSync(file).size : null;
  } catch {
    return null;
  }
}

export async function actPdfSize(actId: number): Promise<number | null> {
  try {
    const s = await stat(actPdfFile(actId));
    return s.isFile() ? s.size : null;
  } catch {
    return null;
  }
}

export interface PieceResult { done: boolean; received: number; total: number }

/** Writes one piece at `offset`; offset 0 starts the file again. Completes (and checks the %PDF header) when offset + piece reaches `total`. */
export async function writeActPdfPiece(actId: number, offset: number, total: number, bytes: Buffer): Promise<PieceResult> {
  if (!Number.isInteger(offset) || offset < 0 || !Number.isInteger(total) || total <= 0) throw Object.assign(new Error('Invalid piece'), { code: 'VALIDATION' });
  if (total > MAX_ACT_PDF_BYTES) throw Object.assign(new Error(`The PDF is longer than ${Math.round(MAX_ACT_PDF_BYTES / 1048576)} MB`), { code: 'VALIDATION' });
  if (offset + bytes.length > total) throw Object.assign(new Error('The piece runs past the end of the file'), { code: 'VALIDATION' });
  const final = actPdfFile(actId);
  const part = `${final.slice(0, -4)}.part`;
  await mkdir(ROOT, { recursive: true });
  if (offset === 0) {
    if (bytes.subarray(0, 5).toString('latin1') !== '%PDF-') throw Object.assign(new Error('That is not a PDF file'), { code: 'VALIDATION' });
    await unlink(part).catch(() => undefined);
  }
  const handle = await open(part, offset === 0 ? 'w' : 'r+');
  try {
    await handle.write(bytes, 0, bytes.length, offset);
  } finally {
    await handle.close();
  }
  const received = offset + bytes.length;
  if (received < total) return { done: false, received, total };
  if ((await stat(part)).size !== total) throw Object.assign(new Error('The pieces do not add up to the size announced'), { code: 'VALIDATION' });
  await rename(part, final);
  return { done: true, received, total };
}

export async function removeActPdf(actId: number): Promise<boolean> {
  try {
    await unlink(actPdfFile(actId));
    return true;
  } catch {
    return false;
  }
}

/** A byte range of the stored PDF (the browser asks for the page it needs, so a 40 MB scan opens at once). */
export async function readActPdfRange(actId: number, start: number, end: number): Promise<Buffer> {
  const handle = await open(actPdfFile(actId), 'r');
  try {
    const length = end - start + 1;
    const buffer = Buffer.alloc(length);
    const { bytesRead } = await handle.read(buffer, 0, length, start);
    return buffer.subarray(0, bytesRead);
  } finally {
    await handle.close();
  }
}
