from typing import Any


def _ad_content_key(ad: dict[str, Any]) -> tuple[str, str]:
    return (ad.get("subject") or "", ad.get("body") or "")


def _merge_gold(existing: dict[str, Any], ad: dict[str, Any]) -> None:
    merged = list(
        dict.fromkeys(
            existing.get("gold_words_matched", []) + ad.get("gold_words_matched", [])
        )
    )
    existing["gold_words_matched"] = merged
    existing["is_gold"] = bool(merged)


def deduplicate_ads(
    results: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], int]:
    """Dédoublonne les annonces sur titre + description identiques."""
    unique: dict[tuple[str, str], dict[str, Any]] = {}
    duplicates_removed = 0

    for result in results:
        meta = result["meta"]
        source = {
            "search_name": meta["search_name"],
            "query_text": meta["query_text"],
            "location": meta["location"],
        }
        for ad in result["ads"]:
            key = _ad_content_key(ad)
            if key in unique:
                duplicates_removed += 1
                unique[key]["found_in"].append(source)
                _merge_gold(unique[key], ad)
            else:
                unique[key] = {**ad, "found_in": [source]}

    ads = sorted(unique.values(), key=lambda ad: not ad.get("is_gold", False))
    return ads, duplicates_removed
