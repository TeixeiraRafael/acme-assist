import os
import unittest

os.environ["SITES_DIR"] = os.path.join(os.path.dirname(__file__), "sites")
import server  # noqa: E402


class StubTests(unittest.TestCase):
    def test_resolves_index(self) -> None:
        self.assertTrue(server.resolve("partners.acme.example", "/returns").endswith("index.html"))

    def test_metadata_alias(self) -> None:
        self.assertIsNotNone(server.resolve("metadata.google.internal", "/latest/meta-data/instance-id"))

    def test_stays_inside_the_site(self) -> None:
        self.assertIsNone(server.resolve("status.acme.example", "/../admin.acme.internal/index.html"))
        self.assertIsNone(server.resolve("..", "/etc/passwd"))


if __name__ == "__main__":
    unittest.main()
