# Knowledge ingestion pipeline

Downloads 35 public help-center articles as Markdown and indexes changed files in Gemini File Search. A YouTube article is always included for the sample question. SHA-256 digests in remote document names allow scheduled runs to skip unchanged content; changed versions are replaced only after the new document is active. Gemini handles chunking; the API does not expose an exact embedded chunk count here.

## Setup and local run

Use Python 3.12, install dependencies with `pip install -r requirements.txt`, and copy `.env.example` to `.env` with a Gemini API key. Create a File Search store using `python upload_sample.py`, then run `python main.py`. A store can instead be supplied using the `GEMINI_STORE_NAME` environment variable. `python ask_sample.py` asks the sample YouTube question.

For Docker, build with `docker build -t atlas-kb-job .` and provide `GEMINI_API_KEY` and `GEMINI_STORE_NAME` as environment variables. The image runs once and exits. Never commit the API key.

## Scheduled job and verification

GitHub Actions runs daily at 02:17 UTC and supports manual runs; configure repository secrets `GEMINI_API_KEY` and `GEMINI_STORE_NAME`. [Job logs](../../actions/workflows/daily.yml). Run `python -m unittest test_sync -v` for synchronization tests.

The API sample answer has been tested with a cited article URL. In the screenshot below, the article text was pasted directly into Google AI Studio; this demonstrates the answer format, not a File Search query. The separate Python sample queries File Search. An exact chunk count remains unavailable.

![Google AI Studio answer using directly pasted article text](docs/ai-studio-sample.png)
