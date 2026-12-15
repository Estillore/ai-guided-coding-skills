"""Database design standards + legacy schema audit (guided_run.py db-audit).

db-audit reads Laravel migrations, .sql dumps/schema files, and Prisma schemas,
builds a table/column model, and reports *possible* design smells with a
suggested refactor. It is advisory: findings never fail the exit code, and a
live check that did not run reports SKIP, never PASS.
"""
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "guided_run.py"
FIXTURES = ROOT / "tests" / "fixtures"
DESIGN = "skills/guided-coding/references/database-design.md"


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def run_audit(repo, *args, env=None, receipts=None):
    full_env = {k: v for k, v in os.environ.items() if k != "GUIDED_DB_AUDIT_DSN"}
    full_env.update(env or {})
    cmd = [sys.executable, str(SCRIPT), "db-audit", "--repo", str(repo)]
    if receipts is not None:
        cmd += ["--receipts", str(receipts)]
    cmd += list(args)
    return subprocess.run(cmd, capture_output=True, encoding="utf-8",
                          errors="replace", timeout=120, env=full_env)


def receipt_of(repo):
    files = sorted((Path(repo) / "guided-receipts").glob("*/db-audit.json"))
    return json.loads(files[-1].read_text(encoding="utf-8"))


def findings(receipt, code=None, table=None, column=None):
    out = receipt["findings"]
    if code:
        out = [f for f in out if f["code"] == code]
    if table:
        out = [f for f in out if f["table"] == table]
    if column:
        out = [f for f in out if f.get("column") == column]
    return out


class LaravelLegacyAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = FIXTURES / "db-audit-legacy-laravel"
        cls.result = run_audit(cls.repo)
        cls.receipt = receipt_of(cls.repo)

    def test_runs_and_is_advisory(self):
        self.assertEqual(self.result.returncode, 0, self.result.stdout + self.result.stderr)
        self.assertIn("DB-AUDIT:", self.result.stdout)
        self.assertEqual(self.receipt["tool"], "guided-run db-audit")

    def test_table_without_primary_key(self):
        self.assertTrue(findings(self.receipt, "no-primary-key", "audit_logs"))
        self.assertFalse(findings(self.receipt, "no-primary-key", "users"))
        self.assertTrue(findings(self.receipt, "no-primary-key", "order_items"),
                        "pivot declares no id and no composite primary")

    def test_id_columns_without_foreign_key_or_index(self):
        self.assertTrue(findings(self.receipt, "id-without-fk", "orders", "customerId"))
        self.assertTrue(findings(self.receipt, "id-without-index", "orders", "customerId"))
        self.assertFalse(findings(self.receipt, "id-without-fk", "orders", "user_id"),
                         "a later Schema::table migration adds the FK")
        self.assertFalse(findings(self.receipt, "id-without-fk", "order_items", "order_id"))
        self.assertTrue(findings(self.receipt, "id-without-fk", "order_items", "product_id"))
        self.assertFalse(findings(self.receipt, "id-without-index", "order_items", "product_id"))

    def test_float_money(self):
        self.assertTrue(findings(self.receipt, "float-money", "orders", "total_amount"))
        self.assertTrue(findings(self.receipt, "float-money", "orders", "shipping_cost"))
        self.assertFalse(findings(self.receipt, "float-money", "order_items", "price"))

    def test_dates_stored_as_text(self):
        self.assertTrue(findings(self.receipt, "date-as-text", "orders", "order_date"))

    def test_missing_timestamps(self):
        self.assertTrue(findings(self.receipt, "missing-timestamps", "order_items"))
        self.assertTrue(findings(self.receipt, "missing-timestamps", "audit_logs"))
        self.assertFalse(findings(self.receipt, "missing-timestamps", "users"))

    def test_email_without_unique(self):
        self.assertTrue(findings(self.receipt, "no-unique-identity", "users", "email"))
        self.assertFalse(findings(self.receipt, "no-unique-identity", "users", "username"))

    def test_mixed_naming(self):
        self.assertTrue(findings(self.receipt, "mixed-naming", "orders", "customerId"))
        self.assertFalse(findings(self.receipt, "mixed-naming", "orders", "user_id"))

    def test_utf8_not_utf8mb4(self):
        self.assertTrue(findings(self.receipt, "charset-not-utf8mb4", "settings"))

    def test_nullable_id_that_looks_required(self):
        self.assertTrue(findings(self.receipt, "nullable-id", "users", "department_id"))

    def test_findings_are_labelled_possible_and_point_to_the_playbook(self):
        self.assertTrue(self.receipt["findings"])
        for f in self.receipt["findings"]:
            self.assertIn(f["severity"], ("high", "medium", "low"))
            self.assertIn("possible", f["message"].lower())
            self.assertTrue(f["suggestion"])
            self.assertIn("database-design.md", f["playbook"])
        self.assertIn("possible", self.result.stdout.lower())


class SqlDumpAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = FIXTURES / "db-audit-legacy-sql"
        cls.result = run_audit(cls.repo)
        cls.receipt = receipt_of(cls.repo)

    def test_dump_smells(self):
        r = self.receipt
        self.assertEqual(self.result.returncode, 0, self.result.stdout + self.result.stderr)
        self.assertTrue(findings(r, "no-primary-key", "stock_log"))
        self.assertFalse(findings(r, "no-primary-key", "sale_items"), "composite PK")
        self.assertFalse(findings(r, "no-primary-key", "products"), "inline PRIMARY KEY")
        self.assertTrue(findings(r, "float-money", "sales", "total"))
        self.assertFalse(findings(r, "float-money", "sale_items", "unit_price"))
        self.assertTrue(findings(r, "date-as-text", "sales", "sale_date"))
        self.assertTrue(findings(r, "no-unique-identity", "customers", "email"))
        self.assertTrue(findings(r, "mixed-naming", "sales", "cashierId"))
        self.assertTrue(findings(r, "charset-not-utf8mb4", "customers"))
        self.assertTrue(findings(r, "charset-not-utf8mb4", "sales"))
        self.assertFalse(findings(r, "charset-not-utf8mb4", "sale_items"))
        self.assertTrue(findings(r, "nullable-id", "sales", "customer_id"))
        self.assertTrue(findings(r, "id-without-fk", "sales", "customer_id"))
        self.assertFalse(findings(r, "id-without-index", "sales", "customer_id"))
        self.assertTrue(findings(r, "id-without-fk", "sales", "cashierId"))
        self.assertFalse(findings(r, "id-without-fk", "sale_items", "product_id"))
        self.assertTrue(findings(r, "id-without-index", "stock_log", "product_id"))
        self.assertTrue(findings(r, "missing-timestamps", "customers"))
        self.assertFalse(findings(r, "missing-timestamps", "products"))


class PrismaAuditTest(unittest.TestCase):
    def test_prisma_schema_smells(self):
        repo = FIXTURES / "db-audit-prisma"
        r = run_audit(repo)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        receipt = receipt_of(repo)
        self.assertTrue(findings(receipt, "float-money", "Order", "total"))
        self.assertTrue(findings(receipt, "no-unique-identity", "User", "email"))
        self.assertFalse(findings(receipt, "id-without-fk", "Order", "userId"))
        self.assertTrue(findings(receipt, "missing-timestamps", "Order"))
        self.assertFalse(findings(receipt, "missing-timestamps", "User"))


class CleanAndSkipTest(unittest.TestCase):
    def test_clean_schema_has_no_findings(self):
        repo = FIXTURES / "db-audit-clean"
        r = run_audit(repo)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        receipt = receipt_of(repo)
        self.assertEqual(receipt["findings"], [])
        self.assertEqual(receipt["status"], "PASS")

    def test_no_schema_sources_is_skip_not_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "index.php").write_text("<?php echo 1;", encoding="utf-8")
            r = run_audit(tmp)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("DB-AUDIT: SKIP", r.stdout)
            self.assertEqual(receipt_of(tmp)["status"], "SKIP")

    def test_wide_table_threshold(self):
        with tempfile.TemporaryDirectory() as tmp:
            cols = ",\n".join("  c%d INT NULL" % i for i in range(45))
            (Path(tmp) / "wide.sql").write_text(
                "CREATE TABLE wide (id INT PRIMARY KEY,\n%s,\n created_at DATETIME, updated_at DATETIME\n);" % cols,
                encoding="utf-8")
            run_audit(tmp)
            self.assertTrue(findings(receipt_of(tmp), "wide-table", "wide"))


class LiveModeTest(unittest.TestCase):
    def test_no_dsn_reports_live_skip(self):
        repo = FIXTURES / "db-audit-clean"
        r = run_audit(repo)
        self.assertIn("[SKIP] live", r.stdout)
        self.assertEqual(receipt_of(repo)["live"]["status"], "SKIP")

    def test_unsupported_dsn_scheme_is_skip(self):
        repo = FIXTURES / "db-audit-clean"
        r = run_audit(repo, env={"GUIDED_DB_AUDIT_DSN": "oracle://u:secret@h/db"})
        self.assertEqual(receipt_of(repo)["live"]["status"], "SKIP")
        self.assertNotIn("secret", r.stdout)

    def test_sqlite_live_confirms_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "app.sqlite"
            con = sqlite3.connect(db)
            con.executescript(
                "CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT);"
                "CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER,"
                " total REAL, created_at TEXT);"
                "INSERT INTO orders VALUES (1, 99, 1.5, 'x');")
            con.commit()
            con.close()
            before = db.read_bytes()
            repo = FIXTURES / "db-audit-legacy-sql"
            r = run_audit(repo, env={"GUIDED_DB_AUDIT_DSN": "sqlite:///" + str(db)})
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            live = receipt_of(repo)["live"]
            self.assertEqual(live["status"], "DONE")
            self.assertTrue(findings(live, "no-unique-identity", "users", "email"))
            self.assertTrue(findings(live, "float-money", "orders", "total"))
            self.assertTrue(findings(live, "id-without-fk", "orders", "user_id"))
            self.assertEqual(live["orphans"].get("orders.user_id"), 1)
            self.assertEqual(db.read_bytes(), before, "live mode must not write")

    def test_missing_sqlite_file_is_skip(self):
        repo = FIXTURES / "db-audit-clean"
        run_audit(repo, env={"GUIDED_DB_AUDIT_DSN": "sqlite:////nonexistent/x.sqlite"})
        self.assertEqual(receipt_of(repo)["live"]["status"], "SKIP")


class CliTest(unittest.TestCase):
    def test_unknown_command_help_lists_db_audit(self):
        r = subprocess.run([sys.executable, str(SCRIPT), "frobnicate"],
                           capture_output=True, encoding="utf-8")
        self.assertIn("db-audit", r.stdout)

    def test_help_documents_db_audit(self):
        r = subprocess.run([sys.executable, str(SCRIPT), "--help"],
                           capture_output=True, encoding="utf-8")
        self.assertIn("db-audit [--repo DIR]", r.stdout)

    def test_bad_repo_is_skip_not_crash(self):
        r = run_audit("/nonexistent/guided-db-audit")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("DB-AUDIT: SKIP", r.stdout)


class ReferenceContentTest(unittest.TestCase):
    def test_design_reference_covers_the_standards(self):
        text = read(DESIGN)
        for phrase in (
            "## Design step before migrations",
            "cardinality",
            "## Naming",
            "snake_case",
            "alphabetical",
            "DECIMAL",
            "FLOAT",
            "UTC",
            "utf8mb4",
            "lookup table",
            "JSON",
            "ON DELETE",
            "composite",
            "Soft delete",
            "created_by",
            "department_id",
            "tenant_id",
            "## Production migration safety",
            "snapshot",
            "ALGORITHM=INSTANT",
            "LOCK=NONE",
            "batches",
            "gh-ost",
            "pt-online-schema-change",
            "rollback",
        ):
            self.assertIn(phrase, text, phrase)

    def test_live_refactor_playbook_has_expand_contract_steps(self):
        text = read(DESIGN)
        self.assertIn("## Live refactor playbook", text)
        playbook = text.split("## Live refactor playbook", 1)[1]
        steps = ["Add the new shape", "Dual-write", "Backfill in batches",
                 "Switch reads", "Verify", "Stop the old writes", "later deploy"]
        pos = [playbook.find(s) for s in steps]
        self.assertNotIn(-1, pos, dict(zip(steps, pos)))
        self.assertEqual(pos, sorted(pos), "steps out of order")
        for phrase in ("Laravel", "vanilla PHP", "Split a table", "Rename a column",
                       "float to decimal", "orphan", "NOT NULL", "Normalize",
                       "tenant scoping", "rung 9", "evolution-ladders.md"):
            self.assertIn(phrase, playbook, phrase)

    def test_official_docs_table(self):
        text = read(DESIGN)
        self.assertIn("## Official documentation", text)
        for url in (
            "https://laravel.com/docs/migrations",
            "https://laravel.com/docs/eloquent-relationships",
            "https://dev.mysql.com/doc/refman/8.4/en/data-types.html",
            "https://dev.mysql.com/doc/refman/8.4/en/innodb-online-ddl-operations.html",
            "https://dev.mysql.com/doc/refman/8.4/en/create-table-foreign-keys.html",
            "https://www.postgresql.org/docs/current/ddl.html",
            "https://www.postgresql.org/docs/current/sql-altertable.html",
            "https://www.postgresql.org/docs/current/sql-createindex.html",
            "https://github.com/github/gh-ost",
            "https://docs.percona.com/percona-toolkit/pt-online-schema-change.html",
        ):
            self.assertIn(url, text, url)
        if "Prisma" in text:
            self.assertIn("https://www.prisma.io/docs/orm/prisma-migrate", text)

    def test_quality_rules_gets_at_most_one_pointer(self):
        text = read("skills/guided-coding/references/quality-rules.md")
        self.assertLessEqual(text.count("database-design.md"), 1)
        self.assertNotIn("## Official documentation\n\n| Database", text)


POINTERS = {
    "skills/guided-coding/SKILL.md": "references/database-design.md",
    "skills/guided-plan/SKILL.md": "database-design.md",
    "skills/guided-review/SKILL.md": "db-audit",
    "skills/guided-docs/SKILL.md": "db-audit",
    "skills/guided-infra/references/evolution-ladders.md": "database-design.md",
    "skills/guided-verify/SKILL.md": "db-audit",
}


class PointersTest(unittest.TestCase):
    def test_each_skill_points_to_the_design_reference_or_audit(self):
        for rel, needle in POINTERS.items():
            with self.subTest(file=rel):
                self.assertIn(needle, read(rel))

    def test_infra_pointer_sits_on_the_zero_downtime_rung(self):
        text = read("skills/guided-infra/references/evolution-ladders.md")
        rung = text.split("Zero-downtime migrations", 1)[1].split("###", 1)[0]
        self.assertIn("database-design.md", rung)

    def test_house_constraints_hold(self):
        for rel in list(POINTERS) + [DESIGN]:
            text = read(rel)
            self.assertNotIn("Quality Layer", text, rel)
        for skill in ("guided-coding", "guided-plan", "guided-review",
                      "guided-docs", "guided-verify"):
            text = read("skills/%s/SKILL.md" % skill)
            self.assertIn("EVIDENCE: <command or artifact> -> <PASS|FAIL|SKIP>", text, skill)
        base = subprocess.run(["git", "show", "origin/main:skills/guided-coding/SKILL.md"],
                              cwd=ROOT, capture_output=True, encoding="utf-8").stdout
        pat = r"(?i)(type the code yourself|your turn to type)"
        self.assertEqual(len(re.findall(pat, read("skills/guided-coding/SKILL.md"))),
                         len(re.findall(pat, base)))

    def test_skill_files_stay_lean(self):
        for skill in ("guided-coding", "guided-plan", "guided-review",
                      "guided-docs", "guided-verify"):
            lines = read("skills/%s/SKILL.md" % skill).splitlines()
            added = [ln for ln in lines if "database-design.md" in ln or "db-audit" in ln]
            self.assertLessEqual(len(added), 2, skill)

    def test_changelogs_and_scenarios_exist(self):
        self.assertIn("database-design", read("skills/guided-coding/CHANGELOG.md"))
        for skill in ("guided-coding", "guided-plan", "guided-review"):
            self.assertRegex(read("skills/%s/evals/scenarios.md" % skill),
                             r"(?i)db-audit|database-design|schema audit", skill)


if __name__ == "__main__":
    unittest.main()
