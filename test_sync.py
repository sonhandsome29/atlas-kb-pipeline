import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import main


class Documents:
    def __init__(self):
        self.items = []

    def list(self, **kwargs):
        return list(self.items)

    def delete(self, *, name, config):
        self.items = [item for item in self.items if item.name != name]


class Stores:
    def __init__(self):
        self.documents = Documents()
        self.uploads = 0

    def upload_to_file_search_store(self, *, file, file_search_store_name, config):
        self.uploads += 1
        self.documents.items.append(SimpleNamespace(name=str(self.uploads), display_name=config["display_name"], state="STATE_ACTIVE"))
        return SimpleNamespace(done=True, error=None)


class SyncTest(unittest.TestCase):
    def test_repeat_and_update(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            article = root / "one.md"
            article.write_text("original", encoding="utf-8")
            stores = Stores()
            stores.documents.items.append(SimpleNamespace(name="legacy", display_name="one.md", state="STATE_ACTIVE"))
            client = SimpleNamespace(file_search_stores=stores)
            with patch.object(main, "STATE_PATH", root / "state.json"), \
                 patch.object(main, "scrape", return_value=[article]), \
                 patch.object(main.genai, "Client", return_value=client), \
                 patch.dict(os.environ, {"GEMINI_API_KEY": "dummy", "GEMINI_STORE_NAME": "store"}):
                main.main()
                self.assertEqual(stores.uploads, 1)
                self.assertEqual(len(stores.documents.items), 1)
                main.main()
                self.assertEqual(stores.uploads, 1)
                article.write_text("changed", encoding="utf-8")
                main.main()
                self.assertEqual(stores.uploads, 2)
                self.assertEqual(len(stores.documents.items), 1)


if __name__ == "__main__":
    unittest.main()
