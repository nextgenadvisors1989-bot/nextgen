/**
 * PUT    /api/admin/compliance/acts/[actId]/source-pdf?offset=N&total=T — one piece (raw bytes, application/pdf) of the Act's original PDF; the last piece completes the file
 * DELETE /api/admin/compliance/acts/[actId]/source-pdf                  — removes the stored PDF
 * GET    /api/admin/compliance/acts/[actId]/source-pdf                  — whether there is one and how big it is
 *
 * The pieces keep every request small (a proxy in front of the site may refuse a 40 MB body); scripts/import-act-library.py --pdf-dir sends them.
 */
import { requireAdminApi } from '@/lib/auth/api-guards';
import { actPdfSize, removeActPdf, writeActPdfPiece } from '@/lib/files/act-pdf';
import { fail, handleRouteError, notFound, ok } from '@/lib/utils/api-response';
import { queryOne, type RowDataPacket } from '@/lib/db/mysql';

export const runtime = 'nodejs';
export const dynamic = 'force-dynamic';

const PIECE_LIMIT = 8 * 1024 * 1024;

async function actKey(params: Promise<{ actId: string }>) {
  const id = Number((await params).actId);
  if (!Number.isInteger(id) || id <= 0) return null;
  const row = await queryOne<RowDataPacket>('SELECT id FROM compliance_acts WHERE id = ? AND deleted_at IS NULL', [id]);
  return row ? id : null;
}

export async function GET(_request: Request, { params }: { params: Promise<{ actId: string }> }) {
  try {
    await requireAdminApi(['compliance_act.read']);
    const id = await actKey(params);
    if (!id) return notFound('Act');
    const size = await actPdfSize(id);
    return ok({ stored: size !== null, size_bytes: size });
  } catch (error) {
    return handleRouteError(error, { route: '/api/admin/compliance/acts/[actId]/source-pdf', method: 'GET' });
  }
}

export async function PUT(request: Request, { params }: { params: Promise<{ actId: string }> }) {
  try {
    await requireAdminApi(['compliance_act.update']);
    const id = await actKey(params);
    if (!id) return notFound('Act');
    const url = new URL(request.url);
    const offset = Number(url.searchParams.get('offset'));
    const total = Number(url.searchParams.get('total'));
    const bytes = Buffer.from(await request.arrayBuffer());
    if (!bytes.length || bytes.length > PIECE_LIMIT) return fail('A piece is between 1 byte and 8 MB', 422, { code: 'VALIDATION' });
    const result = await writeActPdfPiece(id, offset, total, bytes);
    return ok(result, { message: result.done ? 'The original PDF is stored' : 'Piece stored' });
  } catch (error) {
    if (error && typeof error === 'object' && (error as { code?: string }).code === 'VALIDATION') return fail((error as Error).message, 422, { code: 'VALIDATION' });
    return handleRouteError(error, { route: '/api/admin/compliance/acts/[actId]/source-pdf', method: 'PUT' });
  }
}

export async function DELETE(_request: Request, { params }: { params: Promise<{ actId: string }> }) {
  try {
    await requireAdminApi(['compliance_act.update']);
    const id = await actKey(params);
    if (!id) return notFound('Act');
    return ok({ removed: await removeActPdf(id) }, { message: 'The original PDF is removed' });
  } catch (error) {
    return handleRouteError(error, { route: '/api/admin/compliance/acts/[actId]/source-pdf', method: 'DELETE' });
  }
}
