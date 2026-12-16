# DarkSearch backend

FastAPI search API + SQLite FTS5 index + a small, respectful public-web crawler.

## 1. Install

Python 3.10+ is recommended.

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows PowerShell, activate with `.venv\\Scripts\\Activate.ps1`.

## 2. Run the API

```bash
uvicorn app:app --host 127.0.0.1 --port 8000 --reload
```

Health check: `http://127.0.0.1:8000/health`

Search endpoint: `GET http://127.0.0.1:8000/api/search?q=python`

Example response:

```json
{
  "query": "python",
  "count": 1,
  "results": [
    {
      "title": "Example page",
      "url": "https://example.org/",
      "snippet": "A short matching passage …"
    }
  ]
}
```

## 3. Add public pages to the index

Only crawl domains that you own or are allowed to crawl. The crawler stays on the explicitly allowed domains, checks `robots.txt`, uses a descriptive user-agent, waits between requests, limits page size, and does not follow redirects.

```bash
python crawler.py --seed https://example.org/ --domain example.org --max-pages 50
```

Repeat `--seed` and `--domain` to add more approved starting points and domains. The API and crawler must use the same `DARKSEARCH_DB` path if you override the default.

## Important limitations

- This is an initial independent index, not a copy of the whole internet.
- Search results only include pages that the crawler has successfully indexed.
- It does not bypass logins, paywalls, access controls, CAPTCHAs, or robots.txt.
- For production, run behind HTTPS and a reverse proxy, schedule crawling conservatively, monitor disk usage, and add abuse protection before exposing administrative crawling features.
