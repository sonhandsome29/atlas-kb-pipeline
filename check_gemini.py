"""Check the Gemini API key without displaying it."""
import os

from dotenv import load_dotenv
from google import genai

load_dotenv()
key = os.getenv("GEMINI_API_KEY")
if not key or key == "your_api_key_here":
    raise SystemExit("GEMINI_API_KEY is missing in .env")

try:
    client = genai.Client(api_key=key)
    next(iter(client.models.list()))
    print("Gemini API connection successful.")
except Exception as exc:
    # Avoid printing provider errors, which could contain sensitive information.
    print(f"Gemini API connection failed ({type(exc).__name__}). Check the key and network.")
    raise SystemExit(1)
