# Database Design and Live Schema Refactoring

Standards for designing a schema before the first migration, and a playbook for
redesigning an old schema while users keep using the app. Builds on the short
"Database schema & queries" rules in [quality-rules.md](quality-rules.md), the
database-invariant rules in guided-coding, and the expand-contract rung in
[evolution-ladders.md](../../guided-infra/references/evolution-ladders.md).
Framework docs win when they differ.

Detect smells in an existing project with the harness:

    python ~/.guided/scripts/guided_run.py db-audit --repo <dir>

It reads Laravel migrations, .sql schema/dump files, and Prisma schemas, and
reports *possible* findings with a suggested refactor that links back here.
With GUIDED_DB_AUDIT_DSN set (sqlite:/// or mysql://) it also reads the live
schema read-only. It never writes, and a live check that did not run is SKIP.
On Codex, file-only audits need shell under `workspace-write`; a live DSN
check also needs network (`sandbox_workspace_write.network_access = true` or
equivalent). On DeepSeek Harness (dsh), file-only audits need shell under
`workspace-write` (+ approval `ask`); the sandbox does not gate network, so a
live DSN check needs only approval and a reachable DSN. Blocked network,
refused approval, or missing DSN is SKIP, never PASS.

## Design step before migrations

Sketch the schema before writing migrations:

1. **Entities**: one table per thing the app stores (users, orders, products).
2. **Relationships and cardinality**: one-to-one, one-to-many (FK on the many side), many-to-many (pivot table).
3. **Must-always-hold rules**: unique email, exactly one owner, non-negative balance. Enforce them in the database (unique, FK, CHECK, NOT NULL), not only in app code.
4. **Main queries**: index the columns they filter and join on.

A small Mermaid ERD is enough:

~~~mermaid
erDiagram
    DEPARTMENTS ||--o{ USERS : has
    USERS ||--o{ ORDERS : places
    ORDERS ||--|{ ORDER_ITEMS : contains
    PRODUCTS ||--o{ ORDER_ITEMS : appears_in
~~~

## Naming

Follow Laravel conventions on Laravel, and match them elsewhere unless the project already has a consistent style.

- snake_case for tables and columns. Tables plural (orders), models singular (Order).
- Foreign keys {singular}_id (user_id), same type as the referenced key (unsigned big integer on Laravel).
- Pivot tables: the two singular model names in alphabetical order (role_user, not user_role).
- Name indexes and constraints (orders_user_id_foreign, users_email_unique). Laravel names them this way by default.
- Booleans read as a question: is_active, has_paid.

## Types

| Need | Use | Avoid |
|------|-----|-------|
| Money | DECIMAL(12,2) (or integer minor units) | FLOAT/DOUBLE: rounding errors in sums |
| Timestamps | UTC in the database, convert on display; Laravel timestamps are UTC by default when app timezone is UTC | local time mixed with UTC |
| Text | utf8mb4 (utf8mb4_unicode_ci or a 0900 collation) | utf8/utf8mb3 (3-byte, breaks on emoji), latin1 |
| Small fixed set | lookup table when values grow, are referenced, or carry attributes; ENUM only for truly fixed sets | ENUM for statuses that change often (each change is a migration) |
| Booleans | BOOLEAN / TINYINT(1) (Laravel boolean()) | 'Y'/'N' strings |
| Flexible data | JSON columns only for truly unstructured data (settings blobs, raw API payloads) | JSON for data you filter, join, or constrain |

## Keys and indexes

- Every table has an explicit primary key. Pivot tables get a composite primary key or their own id plus a unique pair.
- Unique constraints for natural keys (email, SKU, invoice number).
- Index every FK and every column used in WHERE, JOIN, or ORDER BY.
- Composite index column order: equality columns first, then the range/sort column, ordered by selectivity. An index on (department_id, created_at) serves department_id alone, not created_at alone.
- ON DELETE choices: CASCADE for owned children (order_items of an order), RESTRICT/NO ACTION when deleting the parent must fail while children exist, SET NULL only for optional relations.
- Confirm index choices with EXPLAIN (see the data growth ladder in evolution-ladders.md).

## Standard columns

- created_at and updated_at on every business table (Laravel timestamps()).
- created_by / updated_by when "who changed this" matters (approvals, payroll, inventory).
- Soft delete (deleted_at) only when rows must be recoverable or referenced by history. They make unique constraints and queries harder (every query must exclude deleted rows), so prefer an audit/history table when that is the real need.

## Multi-tenant and department scoping

For department domains or tenants in one database:

- Add department_id (or tenant_id) NOT NULL with an FK to departments on every table that holds department data, and index it, usually as the first column of composite indexes.
- Scope every query by it (Laravel global scope or a policy), and make uniqueness per scope: unique (department_id, invoice_number), not invoice_number alone.
- Company-wide roles read across departments explicitly, never by dropping the scope.
- Add the column to an existing table with the "Add tenant scoping" refactor below.

## Production migration safety

Checklist before any schema change on a database users are using:

- [ ] Take a snapshot/backup first, and confirm a restore works.
- [ ] Prefer online DDL: MySQL 8 ALGORITHM=INSTANT where supported, otherwise ALGORITHM=INPLACE, LOCK=NONE. Fail loudly if the server cannot do it online.
- [ ] Backfill large tables in batches (for example by id ranges, 1,000 to 10,000 rows), committing each batch.
- [ ] Avoid long locks: no full-table rewrite during peak hours; set a lock wait timeout.
- [ ] For big tables or unsupported online changes, use gh-ost or pt-online-schema-change.
- [ ] Write a rollback path: the down migration, and for data changes the old column kept until the contract step.
- [ ] Deploy schema and code in separate, compatible steps (see the playbook).

## Live refactor playbook

Expand-contract for a zero-downtime redesign. This is the detailed form of the expand-contract pattern in guided-infra rung 9 (Zero-downtime migrations) of [evolution-ladders.md](../../guided-infra/references/evolution-ladders.md). Run db-audit first to list candidates.

1. **Add the new shape**: nullable column or new table, no behavior change.
2. **Dual-write**: new code writes old and new shapes.
3. **Backfill in batches**: copy existing rows into the new shape, batched and idempotent.
4. **Switch reads**, behind a flag if needed, so the switch can be reverted.
5. **Verify**: compare row counts and checksums (or aggregates such as SUM) between old and new.
6. **Stop the old writes**: code writes only the new shape.
7. **Drop the old shape in a later deploy**, after a quiet period.

Each numbered step is its own deploy. Roll back by returning to the previous step while the old shape still exists.

### Laravel example: float total to decimal

~~~php
// 1. add the new shape
Schema::table('orders', function (Blueprint $table) {
    $table->decimal('total_amount_new', 12, 2)->nullable()->after('total_amount');
});

// 2. dual-write in the model or service
$order->total_amount = $total;
$order->total_amount_new = $total;

// 3. backfill in batches
DB::table('orders')->whereNull('total_amount_new')->orderBy('id')
    ->chunkById(5000, function ($rows) {
        foreach ($rows as $row) {
            DB::table('orders')->where('id', $row->id)
                ->update(['total_amount_new' => $row->total_amount]);
        }
    });

// 5. verify
DB::table('orders')->whereRaw('ROUND(total_amount, 2) <> total_amount_new')->count();

// 7. later deploy: drop total_amount, then rename total_amount_new
~~~

### vanilla PHP/MySQL example: same change

~~~sql
-- 1. add the new shape
ALTER TABLE orders ADD COLUMN total_amount_new DECIMAL(12,2) NULL, ALGORITHM=INSTANT;

-- 3. backfill in batches (repeat until 0 rows affected)
UPDATE orders SET total_amount_new = total_amount
 WHERE total_amount_new IS NULL AND id BETWEEN 1 AND 5000;

-- 5. verify
SELECT COUNT(*) FROM orders WHERE total_amount_new IS NULL;
SELECT COUNT(*) FROM orders WHERE ROUND(total_amount, 2) <> total_amount_new;
~~~

Steps 2, 4, and 6 are code changes: every INSERT/UPDATE writes both columns, reads move to total_amount_new, then writes to total_amount stop.

### Common refactors

| Refactor | How |
|----------|-----|
| Split a table | Create the new table, dual-write, backfill, switch reads, drop moved columns later. |
| Rename a column | Add the new name, dual-write, backfill, switch reads, drop the old name later. Never RENAME COLUMN on a live table the old code still reads. |
| Change a type (float to decimal, text date to DATE) | Add a new column of the target type, backfill with conversion, verify, switch, drop old later. Check for values that do not convert first. |
| Add an FK to dirty data | Count orphans (LEFT JOIN ... WHERE parent.id IS NULL), fix or null them, then add the FK. |
| Add NOT NULL | Count NULLs, backfill a default or real value, then MODIFY ... NOT NULL. |
| Normalize a repeated column | Create a lookup table, backfill distinct values, add the FK column, switch reads, drop the repeated column later. |
| Add tenant scoping | Add department_id nullable, backfill from the owning user or record, verify no NULLs, add NOT NULL, FK, and index, then scope queries. |

## Official documentation

Keep these links current; the weekly docs freshness check refreshes official doc links.

| Topic | Official docs |
|-------|---------------|
| Laravel migrations | https://laravel.com/docs/migrations |
| Laravel Eloquent relationships | https://laravel.com/docs/eloquent-relationships |
| MySQL 8.4 data types | https://dev.mysql.com/doc/refman/8.4/en/data-types.html |
| MySQL 8.4 online DDL | https://dev.mysql.com/doc/refman/8.4/en/innodb-online-ddl-operations.html |
| MySQL 8.4 foreign keys | https://dev.mysql.com/doc/refman/8.4/en/create-table-foreign-keys.html |
| PostgreSQL DDL | https://www.postgresql.org/docs/current/ddl.html |
| PostgreSQL ALTER TABLE | https://www.postgresql.org/docs/current/sql-altertable.html |
| PostgreSQL indexes (incl. CONCURRENTLY) | https://www.postgresql.org/docs/current/sql-createindex.html |
| gh-ost | https://github.com/github/gh-ost |
| Percona pt-online-schema-change | https://docs.percona.com/percona-toolkit/pt-online-schema-change.html |
| Prisma Migrate | https://www.prisma.io/docs/orm/prisma-migrate |
