"""Download pinned Central Act text records from the official India Code API."""

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = PROJECT_ROOT / "database" / "data" / "india_code_acts.json"
OUTPUT_DIR = PROJECT_ROOT / "database" / "data" / "docs" / "india_code"
API_BASE = "https://indiacode.gov.in/server/api"


def fetch_json(url: str):
    request = Request(url, headers={"User-Agent": "NyayaSetu-local-law-index/1.0"})
    with urlopen(request, timeout=45) as response:
        return json.load(response)


def fetch_bytes(url: str) -> bytes:
    request = Request(url, headers={"User-Agent": "NyayaSetu-local-law-index/1.0"})
    with urlopen(request, timeout=90) as response:
        return response.read()


def metadata_value(metadata, key: str) -> str:
    values = metadata.get(key, [])
    return values[0].get("value", "").strip() if values else ""


def normalize_title(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.lower())


def select_english_text_bundle(item_uuid: str):
    payload = fetch_json(f"{API_BASE}/core/items/{item_uuid}/bundles")
    bundles = payload.get("_embedded", {}).get("bundles", [])
    text_bundle = next((bundle for bundle in bundles if bundle.get("name") == "TEXT"), None)
    if not text_bundle:
        raise ValueError("no machine-readable TEXT bundle")

    bitstreams_payload = fetch_json(text_bundle["_links"]["bitstreams"]["href"])
    bitstreams = bitstreams_payload.get("_embedded", {}).get("bitstreams", [])
    text_files = [
        stream for stream in bitstreams
        if stream.get("name", "").lower().endswith(".txt")
        and not stream.get("name", "").lower().startswith(("hh", "hi_", "hindi", "kan", "mar", "tam", "tel", "urd"))
    ]
    if not text_files:
        raise ValueError("TEXT bundle has no English text file")
    return max(text_files, key=lambda stream: stream.get("sizeBytes", 0))


def build_document(record: dict, retrieved_at: str) -> tuple[Path, int]:
    item = fetch_json(f"{API_BASE}/core/items/{record['uuid']}")
    metadata = item.get("metadata", {})
    title = item.get("name", "").strip()
    if normalize_title(title) != normalize_title(record["title"]):
        raise ValueError(f"record title changed: expected {record['title']!r}, got {title!r}")

    act_id = metadata_value(metadata, "dc.identifier.act_id")
    if not act_id.startswith("AC_CEN"):
        raise ValueError(f"record is not tagged as a Central Act: {act_id!r}")
    if metadata_value(metadata, "dc.identifier.act_repealed").lower() == "true":
        raise ValueError("India Code marks this Act as repealed")

    stream = select_english_text_bundle(record["uuid"])
    raw_text = fetch_bytes(stream["_links"]["content"]["href"])
    act_text = raw_text.decode("utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
    act_text = re.sub(r"[ \t]+\n", "\n", act_text)
    act_text = re.sub(r"\n[ \t]+\n", "\n\n", act_text)
    act_text = re.sub(r"\n{3,}", "\n\n", act_text).strip()
    if len(act_text) < 3000:
        raise ValueError(f"text stream is unexpectedly short ({len(act_text)} characters)")

    as_on = re.search(r"\[\s*As on the\s+([^\]]+)\]", act_text, re.IGNORECASE)
    year = metadata_value(metadata, "dc.date.act_year")
    number = metadata_value(metadata, "dc.identifier.act_number")
    record_url = f"https://indiacode.gov.in/items/{record['uuid']}"
    source = f"India Code (official), Central Act No. {number} of {year}; record: {record_url}"
    header = [
        f"TITLE: {title}",
        f"SOURCE: {source}",
        f"CATEGORY: {record['category']}",
        f"ACT ID: {act_id}",
        f"ACT YEAR: {year or 'not stated in catalog metadata'}",
        f"ACT NUMBER: {number or 'not stated in catalog metadata'}",
        f"ENACTMENT DATE: {metadata_value(metadata, 'dc.date.enact_date') or 'check official record'}",
        f"COMMENCEMENT DATE: {metadata_value(metadata, 'dc.date.enforcement_date') or 'check official notifications'}",
        f"TEXT EDITION: {as_on.group(1).strip() if as_on else 'No as-on date identified in text; verify current version'}",
        f"RETRIEVED UTC: {retrieved_at}",
        f"TEXT FILE: {stream.get('name', 'official India Code TEXT bundle')}",
        "NOTICE: Official primary text snapshot. Check the linked record and Gazette for amendments, commencement, rules, and current applicability.",
        "",
        act_text,
    ]
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:72]
    output_path = OUTPUT_DIR / f"{slug}-{record['uuid'][:8]}.txt"
    output_path.write_text("\n".join(header) + "\n", encoding="utf-8")
    return output_path, len(act_text)


def main() -> int:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    retrieved_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    failures = []

    print(f"Source: {manifest['catalog']}")
    print(f"Retrieving {len(manifest['records'])} pinned Central Acts...")
    for index, record in enumerate(manifest["records"], start=1):
        try:
            path, character_count = build_document(record, retrieved_at)
            print(f"[{index}/{len(manifest['records'])}] {record['title']} ({character_count:,} chars) -> {path.name}")
        except Exception as error:
            failures.append((record["title"], str(error)))
            print(f"[{index}/{len(manifest['records'])}] SKIPPED {record['title']}: {error}")

    print(f"Downloaded {len(manifest['records']) - len(failures)} of {len(manifest['records'])} acts to {OUTPUT_DIR}.")
    if failures:
        print("Failures:")
        for title, error in failures:
            print(f"- {title}: {error}")
        return 1
    print("Restart the API to refresh its SQLite search index from these text files.")
    return 0


if __name__ == "__main__":
    sys.exit(main())