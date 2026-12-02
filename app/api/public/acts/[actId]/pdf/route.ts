/**
 * GET /api/public/acts/[actId]/pdf
 *
 * The original PDF of an Act that is shown on the public site (the pages the Act's text was read from). Byte ranges are served, so a browser opens a long PDF at the page it is
 * asked for (…/pdf#page=12) without loading all of it. An Act that is hidden, draft or removed is a 404.
 */
import { actPdfSize, readActPdfRange } from '@/lib/files/act-pdf';
import { queryOne, type RowDataPacket } from '@/lib/db/mysql';
import { handleRouteError, notFound } from '@/lib/utils/api-response';

export const runtime = 'nodejs';
export const dynamic = 'force-dynamic';

export async function GET(request: Request, { params }: { params: Promise<{ actId: string }> }) {
  try {
    const id = Number((await params).actId);
    if (!Number.isInteger(id) || id <= 0) return notFound('Act');
    const act = await queryOne<RowDataPacket>(
      `SELECT act_name FROM compliance_acts WHERE id = ? AND deleted_at IS NULL AND status IN ('active', 'amended') AND show_on_public = 1`, [id]);
    const size = act ? await actPdfSize(id) : null;
    if (!act || size === null) return notFound('Original PDF');
    const name = `${String(act.act_name).replace(/[^A-Za-z0-9 ,.()-]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 120) || 'act'}.pdf`;
    const base = {
      'Content-Type': 'application/pdf', 'Accept-Ranges': 'bytes', 'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'public, max-age=300',
      'Content-Disposition': `inline; filename="${name.replace(/"/g, '')}"; filename*=UTF-8''${encodeURIComponent(name)}`,
    };
    const range = /^bytes=(\d*)-(\d*)$/.exec(request.headers.get('range') ?? '');
    if (range && (range[1] || range[2])) {
      let start = range[1] ? Number(range[1]) : Math.max(0, size - Number(range[2]));
      let end = range[1] && range[2] ? Number(range[2]) : size - 1;
      end = Math.min(end, size - 1);
      if (start > end || start >= size) return new Response(null, { status: 416, headers: { ...base, 'Content-Range': `bytes */${size}` } });
      start = Math.max(0, start);
      const bytes = await readActPdfRange(id, start, end);
      return new Response(new Uint8Array(bytes), { status: 206, headers: { ...base, 'Content-Length': String(bytes.length), 'Content-Range': `bytes ${start}-${start + bytes.length - 1}/${size}` } });
    }
    const bytes = await readActPdfRange(id, 0, size - 1);
    return new Response(new Uint8Array(bytes), { status: 200, headers: { ...base, 'Content-Length': String(bytes.length) } });
  } catch (error) {
    return handleRouteError(error, { route: '/api/public/acts/[actId]/pdf', method: 'GET' });
  }
}
