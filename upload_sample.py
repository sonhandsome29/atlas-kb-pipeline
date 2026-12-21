"""Upload the YouTube article to a Gemini File Search store."""
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai

ROOT = Path(__file__).resolve().parent
STORE_FILE = ROOT / ".file_search_store"
load_dotenv(ROOT / ".env")
key = os.getenv("GEMINI_API_KEY")
if not key:
    raise SystemExit("Missing GEMINI_API_KEY in .env")

matches = list((ROOT / "articles").glob("360051014713-*.md"))
if len(matches) != 1:
    raise SystemExit("YouTube article not found; run python scrape.py --limit 100")

try:
    client = genai.Client(api_key=key)
    if STORE_FILE.exists():
        store_name = STORE_FILE.read_text(encoding="utf-8").strip()
    else:
        store = client.file_search_stores.create(config={"display_name": "home-test-knowledge"})
        store_name = store.name
        STORE_FILE.write_text(store_name, encoding="utf-8")
        print("Created File Search store.")
    print("Uploading YouTube article; please wait...")
    operation = client.file_search_stores.upload_to_file_search_store(
        file=str(matches[0]), file_search_store_name=store_name,
        config={"display_name": matches[0].name, "mime_type": "text/markdown"},
    )
    deadline = time.monotonic() + 180
    while not operation.done:
        if time.monotonic() > deadline:
            raise TimeoutError("Indexing did not finish within 3 minutes")
        time.sleep(3)
        operation = client.operations.get(operation)
    if operation.error:
        raise RuntimeError("The upload operation failed")
    print("YouTube article uploaded and indexed successfully.")
except Exception as exc:
    print(f"Upload failed ({type(exc).__name__}). Check quota, key, and network.")
    raise SystemExit(1)
