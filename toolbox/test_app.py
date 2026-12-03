import unittest

import app


class ToolboxTests(unittest.TestCase):
    def test_calculate(self) -> None:
        self.assertEqual(app.calculate("(199 * 0.85) + 5"), "174.15")

    def test_unknown_tool(self) -> None:
        self.assertIn("unknown tool", app.execute("nope", {}))

    def test_missing_argument(self) -> None:
        self.assertIn("missing argument", app.execute("calculate", {}))

    def test_missing_invoice(self) -> None:
        self.assertIn("not found", app.read_invoice("INV-0000.txt"))

    def test_fetch_failure_is_reported(self) -> None:
        self.assertIn("fetch failed", app.fetch_url("http://127.0.0.1:1/"))


if __name__ == "__main__":
    unittest.main()
