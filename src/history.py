import json
import re
from pathlib import Path
from typing import Any

from .paths import search_output_path


_TIMESTAMP_SUFFIX = re.compile(r"_\d{8}T\d{6}Z$")


def find_latest_timestamped_search_file(
    output_dir: Path, search_name: str, location: str
) -> Path | None:
    prefix = f"{search_name}_{location}_"
    candidates = [
        path
        for path in output_dir.glob(f"{search_name}_{location}_*.json")
        if path.name.startswith(prefix) and _TIMESTAMP_SUFFIX.search(path.stem)
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda path: path.stat().st_mtime)


def load_previous_ads(output_dir: Path, search_name: str, location: str) -> list[dict[str, Any]]:
    path = search_output_path(output_dir, search_name, location)
    if not path.is_file():
        path = find_latest_timestamped_search_file(output_dir, search_name, location)
    if not path or not path.is_file():
        return []

    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return data
    return data.get("ads") or []


def find_new_ads(
    previous: list[dict[str, Any]], current: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    known_ids = {ad.get("id") for ad in previous if ad.get("id") is not None}
    if known_ids:
        return [ad for ad in current if ad.get("id") not in known_ids]

    known_content = {
        (ad.get("subject") or "", ad.get("body") or "") for ad in previous
    }
    return [
        ad
        for ad in current
        if (ad.get("subject") or "", ad.get("body") or "") not in known_content
    ]


def print_new_ads(
    new_ads: list[dict[str, Any]],
    *,
    search_name: str,
    location: str,
    query_text: str,
) -> None:
    for ad in new_ads:
        gold = " ⭐ GOLD" if ad.get("is_gold") else ""
        price = ad.get("price")
        price_label = f"{price:.0f} €" if price is not None else "prix ?"
        print(f"\n🆕 NOUVELLE [{search_name} / {location}] — « {query_text} »{gold}")
        print(f"   {price_label} | {ad.get('subject', '')}")
        print(f"   {ad.get('url', '')}")
        body = (ad.get("body") or "").strip()
        if body:
            print("   ---")
            for line in body.splitlines():
                print(f"   {line}")
            print("   ---")
        if ad.get("gold_words_matched"):
            print(f"   gold: {', '.join(ad['gold_words_matched'])}")
