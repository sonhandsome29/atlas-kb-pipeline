"""Scrape and synchronize changed articles with a Gemini File Search store."""
import hashlib
import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai

from scrape import scrape

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
STATE_PATH = Path(os.getenv("STATE_PATH", ROOT / ".sync_state.json"))
STORE_PATH = ROOT / ".file_search_store"


def save_state(state):
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp = STATE_PATH.with_suffix(".tmp")
    temp.write_text(json.dumps(state, indent=2), encoding="utf-8")
    temp.replace(STATE_PATH)


def main():
    key = os.getenv("GEMINI_API_KEY") or os.getenv("API_KEY")
    store = os.getenv("GEMINI_STORE_NAME")
    if not store and STORE_PATH.exists():
        store = STORE_PATH.read_text(encoding="utf-8").strip()
    if not key or not store:
        raise RuntimeError("Set GEMINI_API_KEY and GEMINI_STORE_NAME (or .file_search_store).")
    state = json.loads(STATE_PATH.read_text(encoding="utf-8")) if STATE_PATH.exists() else {}
    if state.get("store") not in (None, store):
        raise RuntimeError("State belongs to a different File Search store.")
    state.setdefault("store", store)
    entries = state.setdefault("articles", {})
    client = genai.Client(api_key=key)
    counts = {"added": 0, "updated": 0, "skipped": 0}
    paths = scrape(35)
    docs = list(client.file_search_stores.documents.list(parent=store))
    for path in paths:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        previous = entries.get(path.name)
        # Versioned names permit recovering an interrupted run without re-uploading.
        display_name = f"{path.name}--{digest[:16]}"
        matching = [doc for doc in docs if doc.display_name == display_name and str(doc.state).endswith("ACTIVE")]
        # Remote version names let ephemeral CI runners recover state safely.
        unchanged = bool(matching)
        if not matching:
            op = client.file_search_stores.upload_to_file_search_store(
                file=str(path), file_search_store_name=store,
                config={"display_name": display_name, "mime_type": "text/markdown"},
            )
            deadline = time.monotonic() + 180
            while not op.done:
                if time.monotonic() > deadline:
                    raise TimeoutError("Indexing timed out")
                time.sleep(2)
                op = client.operations.get(op)
            if op.error:
                raise RuntimeError("Indexing failed")
            docs = list(client.file_search_stores.documents.list(parent=store))
            matching = [doc for doc in docs if doc.display_name == display_name and str(doc.state).endswith("ACTIVE")]
            if not matching:
                raise RuntimeError("Uploaded document was not confirmed active")
        # Remove old versions only after the new version is confirmed active.
        obsolete = [doc for doc in docs if doc.display_name == path.name or
                    (doc.display_name or "").startswith(path.name + "--") and doc.display_name != display_name]
        for doc in obsolete:
            client.file_search_stores.documents.delete(name=doc.name, config={"force": True})
            docs.remove(doc)
        entries[path.name] = {"sha256": digest, "display_name": display_name}
        save_state(state)
        counts["skipped" if unchanged else "updated" if previous or obsolete else "added"] += 1
        if not unchanged:
            print(f"Indexed: {path.name}", flush=True)
    print(" ".join(f"{name}={value}" for name, value in counts.items()))
    print("Chunk count: unavailable from this API; Gemini handles chunking.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Job failed ({type(exc).__name__}, HTTP {getattr(exc, 'code', 'unknown')}).")
        raise SystemExit(1)
