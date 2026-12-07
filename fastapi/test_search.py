import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

with patch.dict("os.environ", {"APP_MODE": "preview"}):
    import main


class HeaderSearchTests(unittest.TestCase):
    def test_search_only_returns_public_tabs(self):
        client = TestClient(main.app)
        found = client.get("/suche", params={"q": "  PROjekte "})
        self.assertEqual(found.status_code, 200)
        self.assertLess(found.text.index('class="dhw-header-search"'),
                        found.text.index('class="dhw-profile"'))
        self.assertIn('<li><a href="/projekte">Projekte</a></li>', found.text)
        missing = client.get("/suche", params={"q": "Geschützter Bereich"})
        self.assertIn("Keine Beispielseite gefunden.", missing.text)
        self.assertNotIn('href="/geschuetzt"', missing.text)
