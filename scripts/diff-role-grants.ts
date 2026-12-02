/**
 * Read-only: how the role grants stored in the database differ from the ones the code defines (lib/auth/rbac-seed.ts), per role, before `npm run db:sync-permissions` is run.
 *
 *     npx tsx scripts/diff-role-grants.ts
 *
 * "missing" = defined in code but not granted in the database (the sync would add it); "extra" = granted in the database but not defined in code (the sync would remove it,
 * for example a grant someone made by hand on the Roles page). Nothing is changed.
 */
import mysql from 'mysql2/promise';
import { loadEnv } from '../lib/utils/env';
import { ROLE_DEFINITIONS, grantsForRole } from '../lib/auth/rbac-seed';

async function main() {
  loadEnv();
  const conn = await mysql.createConnection({
    host: process.env.DB_HOST, port: Number(process.env.DB_PORT ?? 3306), user: process.env.DB_USER, password: process.env.DB_PASSWORD, database: process.env.DB_NAME,
  });
  const [rows] = await conn.query<any[]>(
    'SELECT r.slug, p.name FROM role_permissions rp JOIN roles r ON r.id = rp.role_id JOIN permissions p ON p.id = rp.permission_id'
  );
  const inDb = new Map<string, Set<string>>();
  for (const row of rows) {
    if (!inDb.has(row.slug)) inDb.set(row.slug, new Set());
    inDb.get(row.slug)!.add(row.name);
  }
  for (const role of ROLE_DEFINITIONS) {
    const code = new Set(grantsForRole(role.slug));
    const db = inDb.get(role.slug) ?? new Set<string>();
    const missing = [...code].filter((name) => !db.has(name)).sort();
    const extra = [...db].filter((name) => !code.has(name)).sort();
    console.log(`${role.slug.padEnd(10)} code ${String(code.size).padStart(4)}  db ${String(db.size).padStart(4)}  missing ${String(missing.length).padStart(3)}  extra ${String(extra.length).padStart(3)}`);
    if (missing.length) console.log(`   missing: ${missing.slice(0, 14).join(', ')}${missing.length > 14 ? ` ... (+${missing.length - 14})` : ''}`);
    if (extra.length) console.log(`   extra:   ${extra.slice(0, 14).join(', ')}${extra.length > 14 ? ` ... (+${extra.length - 14})` : ''}`);
  }
  await conn.end();
}

main().catch((error) => { console.error(error); process.exit(1); });
