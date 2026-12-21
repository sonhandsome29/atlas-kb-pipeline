"""Ask Gemini a sample question using the uploaded File Search store."""
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
key = os.getenv("GEMINI_API_KEY")
store_file = ROOT / ".file_search_store"
if not key or not store_file.exists():
    raise SystemExit("Missing API key or File Search store; run upload_sample.py first.")

prompt = """You are OptiBot, the customer-support bot for OptiSigns.com.

• Tone: helpful, factual, concise.
• Only answer using the uploaded docs.
• Max 5 bullet points; else link to the doc.
• Cite up to 3 "Article URL:" lines per reply."""

try:
    client = genai.Client(api_key=key)
    response = client.models.generate_content(
        model="gemini-3.1-flash-lite",
        contents="How do I add a YouTube video?",
        config=types.GenerateContentConfig(
            system_instruction=prompt,
            tools=[types.Tool(file_search=types.FileSearch(
                file_search_store_names=[store_file.read_text(encoding="utf-8").strip()]
            ))],
        ),
    )
    print(response.text or "No text returned.")
except Exception as exc:
    print(f"Question failed ({type(exc).__name__}, HTTP {getattr(exc, 'code', 'unknown')}).")
    print("Check quota and model availability; no API key is shown.")
    raise SystemExit(1)
