"""Offline regressions. Each test uses a disposable synthetic SQLite file."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import sql_generator as module
from sql_generator import SQLGenerator


class FakeModel:
    def __init__(self):
        self.prompts = []

    def generate_content(self, prompt):
        self.prompts.append(prompt)
        return SimpleNamespace(text="SELECT count(*) FROM people")


class SafetyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "synthetic ? database.db"
        with sqlite3.connect(self.path) as conn:
            conn.execute("CREATE TABLE people (id INTEGER PRIMARY KEY, name TEXT)")
            conn.executemany("INSERT INTO people VALUES (?, ?)",
                             [(i, "synthetic-private-value") for i in range(600)])
            conn.execute('CREATE TABLE "odd table" ("odd column" TEXT)')
        self.model = FakeModel()
        # Do not initialize or call the real provider.
        self.generator = SQLGenerator.__new__(SQLGenerator)
        self.generator.db_path = str(self.path)
        self.generator.schema_cache = None
        self.generator.model = self.model

    def test_select_and_cte(self):
        for sql in ["SELECT COUNT(*) AS n FROM people",
                    "/* query */ WITH p AS (SELECT id FROM people) SELECT COUNT(*) AS n FROM p"]:
            with self.subTest(sql=sql):
                result = self.generator.execute_query(sql)
                self.assertTrue(result["success"], result)
                self.assertEqual(result["data"], [{"n": 600}])

    def test_quoted_identifier(self):
        self.assertTrue(self.generator.execute_query('SELECT "odd column" FROM "odd table"')["success"])

    def test_denials_and_unchanged_database(self):
        before = self.path.read_bytes()
        for sql in ["DELETE FROM people", "UPDATE people SET name='x'",
                    "INSERT INTO people VALUES (700, 'x')", "DROP TABLE people",
                    "CREATE TABLE bad (id INT)", "ATTACH DATABASE ':memory:' AS other",
                    "PRAGMA query_only=OFF", "SELECT * FROM pragma_table_info('people')",
                    "SELECT load_extension('not-a-real-extension')", "SELECT * FROM sqlite_schema",
                    "SELECT 1; SELECT 2", "SELECT 1; DELETE FROM people",
                    "WITH sample AS (SELECT 1) DELETE FROM people",
                    "WITH sample AS (SELECT 1) INSERT INTO people VALUES (700,'x')"]:
            with self.subTest(sql=sql):
                self.assertFalse(self.generator.execute_query(sql)["success"])
        self.assertEqual(self.path.read_bytes(), before)

    def test_row_limit(self):
        self.assertFalse(self.generator.execute_query("SELECT * FROM people")["success"])
        self.assertEqual(self.generator.execute_query("SELECT * FROM people LIMIT 500")["row_count"], 500)

    def test_time_limit(self):
        with patch.object(module, "MAX_QUERY_SECONDS", 0.001):
            result = self.generator.execute_query(
                "WITH RECURSIVE n(x) AS (VALUES(1) UNION ALL SELECT x+1 FROM n) SELECT sum(x) FROM n")
        self.assertFalse(result["success"])
        self.assertIn("timed out", result["error"])

    def test_size_limit(self):
        with patch.object(module, "MAX_RESULT_BYTES", 100):
            result = self.generator.execute_query("SELECT * FROM people LIMIT 10")
        self.assertFalse(result["success"])
        self.assertIn("size limit", result["error"])

    def test_schema_and_prompt_privacy(self):
        schema = self.generator.get_database_schema()
        self.assertIn("odd table", schema)
        self.assertNotIn("synthetic-private-value", schema)
        self.generator.generate_sql("Count people")
        self.generator.suggest_queries()
        self.assertEqual(len(self.model.prompts), 2)
        self.assertTrue(all("synthetic-private-value" not in prompt for prompt in self.model.prompts))

    def test_result_sharing_requires_opt_in(self):
        data = [{"name": "synthetic-private-value"}]
        summary = self.generator.generate_answer("Who?", "SELECT name FROM people", data)
        self.assertIn("1 row", summary)
        self.assertEqual(self.model.prompts, [])
        self.generator.generate_answer("Who?", "SELECT name FROM people", data, allow_result_sharing=True)
        self.assertIn("synthetic-private-value", self.model.prompts[0])

    def test_missing_database_is_not_created(self):
        self.generator.db_path = str(Path(self.tmp.name) / "missing.db")
        self.assertFalse(self.generator.execute_query("SELECT 1")["success"])
        self.assertFalse(Path(self.generator.db_path).exists())

    def test_invalid_or_unavailable_provider_is_not_query_success(self):
        for output in ("", "ERROR: Cannot answer with current schema"):
            with self.subTest(output=output), patch.object(self.model,"generate_content",return_value=SimpleNamespace(text=output)):
                result=self.generator.generate_sql("Synthetic question")
                self.assertFalse(result["success"])
                self.assertEqual(result["sql"],"")
        with patch.object(self.model,"generate_content",side_effect=RuntimeError("secret-provider-diagnostic")):
            result=self.generator.generate_sql("Synthetic question")
            self.assertNotIn("secret-provider-diagnostic",result["error"])
            self.assertEqual(self.generator.generate_answer("q","SELECT name FROM people",[{"name":"synthetic-private-value"}],allow_result_sharing=True),"Returned 1 row(s). See the results table for details.")
            self.assertNotIn("students"," ".join(self.generator.suggest_queries()).lower())

    def test_full_answer_pipeline_executes_safe_query_only_and_no_result_sharing(self):
        self.model.prompts.clear()
        result=self.generator.answer_question("Count people")
        self.assertTrue(result["success"])
        self.assertEqual(result["row_count"],1)
        self.assertEqual(len(self.model.prompts),1)
        before=self.path.read_bytes()
        with patch.object(self.model,"generate_content",return_value=SimpleNamespace(text="DELETE FROM people")):
            denied=self.generator.answer_question("Synthetic invalid question")
        self.assertFalse(denied["success"])
        self.assertEqual(self.path.read_bytes(),before)

if __name__ == "__main__":
    unittest.main()
