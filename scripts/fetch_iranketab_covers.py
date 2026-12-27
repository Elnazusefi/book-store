"""Match demo books to IranKetab pages and attach their real Persian covers.

IranKetab protects direct HTML requests with a browser challenge. Its public
sitemaps and product pages are therefore read through Jina's text mirror, while
the resulting cover URLs always point to IranKetab's own image CDN.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import re
import sys
import time
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import urlparse

import requests

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "catalog" / "fixtures" / "demo_data.json"
MAPPING_FILE = ROOT / "catalog" / "fixtures" / "iranketab_covers.json"
JINA = "https://r.jina.ai/http://www.iranketab.ir"
BOOK_URL = re.compile(r"https://www\.iranketab\.ir/book/(\d+)-([a-z0-9-]+)", re.I)
COVER_URL = re.compile(r"https://img\.iranketab\.ir/img/[^\s)\]]*ProductImages/[^\s)\]]+", re.I)
STOP_WORDS = {"a", "an", "the", "of", "and", "is", "to", "for"}
MANUAL_OVERRIDES = {
    "little-prince": ("https://www.iranketab.ir/book/433-the-little-prince", "3c00ae21f3164ca3879fcf36a34b9163.jpg"),
    "animal-farm": ("https://www.iranketab.ir/book/175-animal-farm", "609910f28c18415eab153528243d4834.jpg"),
    "midnight-library": ("https://www.iranketab.ir/book/45724-the-midnight-library", "0acd6d55dc3c4175996baaba9aeaabdd.jpg"),
    "atomic-habits": ("https://www.iranketab.ir/book/12672-atomic-habits", "d5741b2955f94484981af55976301b07.jpg"),
    "flow": ("https://www.iranketab.ir/book/17501-flow", "612443d40a8442c08c1300cabe6cc070.jpg"),
    "refactoring": ("https://www.iranketab.ir/book/3322-the-architecture-of-happiness", "5fc4bf554fdb406a8abb422d415a43f1.jpg"),
}


def session() -> requests.Session:
    value = requests.Session()
    value.headers.update({"User-Agent": "Mozilla/5.0 (compatible; ElibookDemo/1.0)"})
    return value


def get_text(url: str, timeout: int = 120) -> str:
    last_error: requests.RequestException | None = None
    for attempt in range(5):
        try:
            response = session().get(url, timeout=timeout)
            if response.status_code == 429:
                time.sleep(10 + attempt * 8)
                continue
            response.raise_for_status()
            return response.text
        except requests.RequestException as exc:
            last_error = exc
            if attempt < 4:
                time.sleep(4 + attempt * 3)
    if last_error:
        raise last_error
    response.raise_for_status()
    return ""


def normalized(value: str) -> str:
    words = re.findall(r"[a-z0-9]+", value.lower())
    return "-".join(word for word in words if word not in STOP_WORDS)


def load_records() -> list[dict]:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def load_sitemap(index: int) -> list[tuple[int, str, str]]:
    text = get_text(f"{JINA}/sitemapbooks{index}.xml")
    unique: dict[str, tuple[int, str, str]] = {}
    for book_id, slug in BOOK_URL.findall(text):
        url = f"https://www.iranketab.ir/book/{book_id}-{slug}"
        unique[url] = (int(book_id), slug.lower(), url)
    print(f"sitemap {index:02}: {len(unique)} books", flush=True)
    return list(unique.values())


def build_page_index(pages: list[tuple[int, str, str]]) -> dict[str, list[tuple[int, str, str]]]:
    index: dict[str, list[tuple[int, str, str]]] = {}
    for page in pages:
        for token in set(normalized(page[1]).split("-")):
            if token:
                index.setdefault(token, []).append(page)
    return index


def best_page(work: dict, page_index: dict[str, list[tuple[int, str, str]]]) -> tuple[float, str]:
    fields = work["fields"]
    targets = {normalized(fields["slug"]), normalized(fields.get("title_en", ""))}
    targets.discard("")
    target_tokens = {token for target in targets for token in target.split("-") if token}
    useful_tokens = sorted(target_tokens, key=lambda token: len(page_index.get(token, ())))
    candidates: dict[str, tuple[int, str, str]] = {}
    for token in useful_tokens[:4]:
        for page in page_index.get(token, ()):
            candidates[page[2]] = page
    best_score, best_url = 0.0, ""
    for _book_id, page_slug, url in candidates.values():
        candidate = normalized(page_slug)
        for target in targets:
            score = SequenceMatcher(None, target, candidate).ratio()
            if target == candidate:
                score = 1.0
            elif target in candidate or candidate in target:
                score = max(score, 0.86)
            target_tokens, candidate_tokens = set(target.split("-")), set(candidate.split("-"))
            if target_tokens and candidate_tokens:
                overlap = len(target_tokens & candidate_tokens) / len(target_tokens | candidate_tokens)
                score = max(score, overlap)
            if score > best_score:
                best_score, best_url = score, url
    return best_score, best_url


def page_covers(url: str) -> tuple[str, list[str]]:
    path = urlparse(url).path
    text = get_text(f"https://r.jina.ai/http://www.iranketab.ir{path}")
    covers = list(dict.fromkeys(COVER_URL.findall(text)))
    return url, covers


def collect(max_workers: int = 6) -> dict[str, dict]:
    records = load_records()
    works = [record for record in records if record["model"] == "catalog.work"]
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        sitemap_parts = list(pool.map(load_sitemap, range(1, 19)))
    pages = [page for part in sitemap_parts for page in part]
    page_index = build_page_index(pages)
    matches: dict[str, dict] = {}
    for work in works:
        score, url = best_page(work, page_index)
        matches[work["fields"]["slug"]] = {
            "work_pk": work["pk"], "title": work["fields"]["title_fa"],
            "page": url, "score": round(score, 3), "covers": [],
        }
    accepted = [item for item in matches.values() if item["score"] >= 0.62]
    print(f"Matched {len(accepted)} of {len(works)} titles; fetching product pages...", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(page_covers, item["page"]): item for item in accepted}
        for future in concurrent.futures.as_completed(futures):
            item = futures[future]
            try:
                _url, covers = future.result()
                item["covers"] = covers
                print(f"{'OK' if covers else 'MISS':4} {item['title']} ({item['score']:.2f})", flush=True)
            except requests.RequestException as exc:
                item["error"] = str(exc)
                print(f"ERR  {item['title']}: {exc}", flush=True)
    MAPPING_FILE.write_text(json.dumps(matches, ensure_ascii=False, indent=2), encoding="utf-8")
    return matches


def retry_missing(max_workers: int = 2) -> dict[str, dict]:
    mapping = json.loads(MAPPING_FILE.read_text(encoding="utf-8"))
    for slug, (page, filename) in MANUAL_OVERRIDES.items():
        item = mapping[slug]
        item["page"] = page
        item["score"] = 1.0
        item["covers"] = [f"https://img.iranketab.ir/img/225x330?pic=www.iranketab.ir/Images/ProductImages/{filename}"]
        item.pop("error", None)
    MAPPING_FILE.write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8")
    missing = [item for item in mapping.values() if item.get("page") and not item.get("covers")]
    print(f"Retrying {len(missing)} missing cover pages...", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(page_covers, item["page"]): item for item in missing}
        for future in concurrent.futures.as_completed(futures):
            item = futures[future]
            try:
                _url, covers = future.result()
                item["covers"] = covers
                item.pop("error", None)
                print(f"{'OK' if covers else 'MISS':4} {item['title']}", flush=True)
            except requests.RequestException as exc:
                item["error"] = str(exc)
                print(f"ERR  {item['title']}: {exc}", flush=True)
    MAPPING_FILE.write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8")
    return mapping


def apply_mapping(mapping: dict[str, dict]) -> tuple[int, int]:
    records = load_records()
    for record in records:
        if record["model"] == "catalog.author" and record["pk"] == 39:
            record["fields"].update({"name": "آلن دوباتن", "slug": "alain-de-botton"})
        if record["model"] == "catalog.work" and record["pk"] == 42:
            record["fields"].update({
                "title_fa": "معماری شادمانی", "title_en": "The Architecture of Happiness",
                "slug": "architecture-of-happiness", "category": 4,
                "description": "«معماری شادمانی» اثر آلن دوباتن، رابطه میان فضاهای پیرامون و احساس رضایت انسان را بررسی می‌کند. این عنوان و تصویر جلد بر اساس نسخه موجود در ایران‌کتاب در داده نمایشی الی‌بوک ثبت شده است.",
            })
    by_work = {item["work_pk"]: item for item in mapping.values() if item.get("covers")}
    edition_index: dict[int, int] = {}
    updated = 0
    for record in records:
        if record["model"] != "catalog.edition":
            continue
        work_pk = record["fields"]["work"]
        item = by_work.get(work_pk)
        if not item:
            continue
        index = edition_index.get(work_pk, 0)
        cover = item["covers"][index % len(item["covers"])]
        record["fields"]["cover_url"] = cover
        record["fields"]["source_url"] = item["page"]
        edition_index[work_pk] = index + 1
        updated += 1
    FIXTURE.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return updated, len([record for record in records if record["model"] == "catalog.edition"])


def main(apply: bool, workers: int, retry: bool) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    mapping = retry_missing(workers) if retry else collect(workers)
    covered = sum(bool(item.get("covers")) for item in mapping.values())
    print(f"Found real IranKetab covers for {covered}/{len(mapping)} works.", flush=True)
    if apply:
        updated, total = apply_mapping(mapping)
        print(f"Updated {updated}/{total} fixture editions.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--retry", action="store_true")
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    main(args.apply, args.workers, args.retry)
