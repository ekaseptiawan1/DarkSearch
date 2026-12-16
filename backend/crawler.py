from __future__ import annotations

import argparse
import ipaddress
import os
import socket
import sqlite3
import time
from collections import deque
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("DARKSEARCH_DB", BASE_DIR / "darksearch.db"))
USER_AGENT = "DarkSearchBot/0.1 (+https://github.com/ekaseptiawan1/DarkSearch)"
MAX_BYTES = 1_500_000
TIMEOUT = 12
DELAY_SECONDS = 1.5


def is_public_host(hostname: str) -> bool:
    """Reject localhost and private/reserved IP destinations."""
    try:
        addresses = socket.getaddrinfo(hostname, None, type=socket.SOCK_STREAM)
    except socket.gaierror:
        return False
    if not addresses:
        return False
    for item in addresses:
        address = ipaddress.ip_address(item[4][0])
        if not address.is_global:
            return False
    return True


def normalize_url(url: str) -> str | None:
    url, _fragment = urldefrag(url.strip())
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return None
    if parsed.username or parsed.password:
        return None
    if not is_public_host(parsed.hostname):
        return None
    return url


def get_robots_parser(origin: str) -> RobotFileParser:
    parser = RobotFileParser()
    parser.set_url(urljoin(origin, "/robots.txt"))
    try:
        parser.read()
    except Exception:
        # If robots.txt cannot be read, fail closed rather than crawl that host.
        parser.disallow_all = True
    return parser


def save_page(db: sqlite3.Connection, url: str, title: str, content: str) -> None:
    db.execute("DELETE FROM pages WHERE url = ?", (url,))
    db.execute(
        "INSERT INTO pages(url, title, content) VALUES (?, ?, ?)",
        (url, title[:500], content[:100_000]),
    )
    db.execute(
        "INSERT INTO page_metadata(url) VALUES (?) "
        "ON CONFLICT(url) DO UPDATE SET fetched_at=CURRENT_TIMESTAMP",
        (url,),
    )
    db.commit()


def crawl(seeds: list[str], max_pages: int, allowed_domains: set[str]) -> int:
    queue: deque[str] = deque()
    seen: set[str] = set()
    robots_by_origin: dict[str, RobotFileParser] = {}
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "text/html"})

    for seed in seeds:
        normalized = normalize_url(seed)
        if normalized:
            queue.append(normalized)

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as db:
        db.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS pages USING fts5(
                url UNINDEXED, title, content,
                tokenize='unicode61 remove_diacritics 2'
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS page_metadata (
                url TEXT PRIMARY KEY,
                fetched_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        indexed = 0
        while queue and indexed < max_pages:
            url = queue.popleft()
            if url in seen:
                continue
            seen.add(url)

            parsed = urlparse(url)
            host = parsed.hostname or ""
            if not any(host == domain or host.endswith("." + domain) for domain in allowed_domains):
                continue

            origin = f"{parsed.scheme}://{parsed.netloc}"
            if origin not in robots_by_origin:
                robots_by_origin[origin] = get_robots_parser(origin)
            robots = robots_by_origin[origin]
            if not robots.can_fetch(USER_AGENT, url):
                print(f"SKIP robots.txt: {url}")
                continue

            try:
                response = session.get(
                    url,
                    timeout=TIMEOUT,
                    allow_redirects=False,
                    stream=True,
                )
                if response.status_code != 200:
                    continue
                content_type = response.headers.get("Content-Type", "").lower()
                if "text/html" not in content_type:
                    continue

                chunks: list[bytes] = []
                size = 0
                for chunk in response.iter_content(16_384):
                    size += len(chunk)
                    if size > MAX_BYTES:
                        break
                    chunks.append(chunk)
                raw = b"".join(chunks)
                encoding = response.encoding or "utf-8"
                html = raw.decode(encoding, errors="replace")
            except requests.RequestException as exc:
                print(f"ERROR {url}: {exc}")
                continue

            soup = BeautifulSoup(html, "html.parser")
            for element in soup(["script", "style", "noscript", "svg", "nav", "footer"]):
                element.decompose()
            title = soup.title.get_text(" ", strip=True) if soup.title else url
            text = soup.get_text(" ", strip=True)
            if text:
                save_page(db, url, title, text)
                indexed += 1
                print(f"INDEXED {indexed}/{max_pages}: {url}")

            for anchor in soup.find_all("a", href=True):
                candidate = normalize_url(urljoin(url, anchor["href"]))
                if not candidate:
                    continue
                candidate_host = urlparse(candidate).hostname or ""
                if any(
                    candidate_host == domain or candidate_host.endswith("." + domain)
                    for domain in allowed_domains
                ) and candidate not in seen:
                    queue.append(candidate)

            time.sleep(DELAY_SECONDS)

    return indexed


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Crawl public HTML pages on explicitly allowed domains."
    )
    parser.add_argument("--seed", action="append", required=True, help="Seed URL; repeat for more URLs.")
    parser.add_argument("--domain", action="append", required=True, help="Allowed domain, e.g. example.org.")
    parser.add_argument("--max-pages", type=int, default=100)
    args = parser.parse_args()

    if args.max_pages < 1 or args.max_pages > 5000:
        parser.error("--max-pages must be between 1 and 5000.")
    domains = {domain.lower().strip(".") for domain in args.domain}
    count = crawl(args.seed, args.max_pages, domains)
    print(f"Done. Indexed {count} page(s).")


if __name__ == "__main__":
    main()
