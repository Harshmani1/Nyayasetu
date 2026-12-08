"""On-demand retrieval of official provisions from India Code's public API."""

import re
from html.parser import HTMLParser
from typing import Dict, List, Optional
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API_BASE = "https://indiacode.gov.in/server/api"
SITE_BASE = "https://indiacode.gov.in"
SEARCH_TIMEOUT_SECONDS = 18


class _HTMLTextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts: List[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in {"br", "hr", "p", "div", "li", "tr"}:
            self.parts.append("\n")

    def handle_data(self, data):
        self.parts.append(data)

    def get_text(self) -> str:
        text = "".join(self.parts)
        text = re.sub(r"[ \t\xa0]+", " ", text)
        text = re.sub(r"\n[ \t]+", "\n", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()


def _metadata_value(metadata: Dict, key: str) -> str:
    values = metadata.get(key, [])
    return str(values[0].get("value", "")).strip() if values else ""


def _extract_provision(metadata: Dict) -> str:
    for key in (
        "dc.identifier.section_page_note",
        "dc.identifier.rule_page_note",
        "dc.identifier.regulation_page_note",
        "dc.identifier.notification_page_note",
        "dc.identifier.order_page_note",
        "dc.identifier.schedule_page_note",
        "dc.identifier.subordinate_page_note",
    ):
        raw = _metadata_value(metadata, key)
        if raw:
            parser = _HTMLTextExtractor()
            parser.feed(raw)
            text = parser.get_text()
            if len(text) >= 40:
                return text
    return ""


def search_india_code(query: str, top_k: int = 6) -> List[Dict]:
    """Return exact provision text from live India Code search results."""
    params = urlencode({
        "query": query,
        "page": 0,
        "size": min(max(top_k * 4, 16), 40),
        "dsoType": "ITEM",
    })
    request = Request(
        f"{API_BASE}/discover/search/objects?{params}",
        headers={"User-Agent": "NyayaSetu-legal-information/1.0"},
    )
    with urlopen(request, timeout=SEARCH_TIMEOUT_SECONDS) as response:
        payload = response.read().decode("utf-8")

    import json

    data = json.loads(payload)
    rows = (
        data.get("_embedded", {})
        .get("searchResult", {})
        .get("_embedded", {})
        .get("objects", [])
    )
    results = []
    seen = set()
    allowed_collections = {
        "SECTION", "RULE", "REGULATION", "NOTIFICATION", "ORDER",
        "SCHEDULE", "CENTRAL_ORDINANCE", "STATE_ORDINANCE", "ACT_AMENDMENT",
    }

    for row in rows:
        item = row.get("_embedded", {}).get("indexableObject", {})
        metadata = item.get("metadata", {})
        collection = _metadata_value(metadata, "dc.identifier.collection").upper()
        if collection not in allowed_collections:
            continue
        if _metadata_value(metadata, "dc.identifier.repealed").lower() == "true":
            continue
        if _metadata_value(metadata, "dc.identifier.act_repealed").lower() == "true":
            continue

        text = _extract_provision(metadata)
        if not text:
            continue

        item_id = item.get("uuid", "")
        title = _metadata_value(metadata, "dc.identifier.act_name") or item.get("name", "India Code provision")
        section = (
            _metadata_value(metadata, "dc.identifier.section_number")
            or _metadata_value(metadata, "dc.identifier.rule_number")
            or _metadata_value(metadata, "dc.identifier.order_number")
        )
        provision_title = _metadata_value(metadata, "dc.title") or item.get("name", "")
        state = _metadata_value(metadata, "dc.identifier.state_name")
        year = _metadata_value(metadata, "dc.date.act_year")
        act_number = _metadata_value(metadata, "dc.identifier.act_number")
        category = collection.replace("_", " ").title()
        if state and state.upper() != "CENTRAL":
            category = f"{state} · {category}"

        dedupe_key = (item_id or title, section, provision_title)
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)

        details = [f"India Code live official record: {SITE_BASE}/items/{item_id}"]
        if state:
            details.append(f"Jurisdiction: {state}")
        if act_number and year:
            details.append(f"Act {act_number} of {year}")

        results.append({
            "title": title,
            "category": category,
            "section": f"Section/Rule {section}: {provision_title}" if section else provision_title,
            "source": " · ".join(details),
            "score": None,
            "text": text,
            "record_url": f"{SITE_BASE}/items/{item_id}" if item_id else SITE_BASE,
        })
        if len(results) >= top_k:
            break

    return results