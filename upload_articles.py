"""Upload articles missing from the existing Gemini File Search store."""
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
store_file = ROOT / ".file_search_store"
key = os.getenv("GEMINI_API_KEY")
if not key or not store_file.exists():
    raise SystemExit("Missing API key or store. Run upload_sample.py first.")
client = genai.Client(api_key=key)
store = store_file.read_text(encoding="utf-8").strip()

try:
    existing = {doc.display_name for doc in client.file_search_stores.documents.list(parent=store)}
    paths = sorted((ROOT / "articles").glob("*.md"))
    if len(paths) < 30:
        raise RuntimeError("At least 30 Markdown articles are required")
    added = skipped = 0
    for path in paths:
        if path.name in existing:
            skipped += 1
            continue
        print(f"Uploading {added + skipped + 1}/{len(paths)}: {path.name}", flush=True)
        operation = client.file_search_stores.upload_to_file_search_store(
            file=str(path), file_search_store_name=store,
            config={"display_name": path.name, "mime_type": "text/markdown"},
        )
        deadline = time.monotonic() + 180
        while not operation.done:
            if time.monotonic() > deadline:
                raise TimeoutError("Indexing timed out")
            time.sleep(2)
            operation = client.operations.get(operation)
        if operation.error:
            raise RuntimeError("Indexing operation failed")
        existing.add(path.name)
        added += 1
    print(f"Done: added={added}, skipped={skipped}, files={len(paths)}")
except Exception as exc:
    print(f"Upload stopped ({type(exc).__name__}, HTTP {getattr(exc, 'code', 'unknown')}).")
    print("You can rerun this command; existing document names will be skipped.")
    raise SystemExit(1)
