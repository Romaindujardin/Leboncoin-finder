from dataclasses import asdict
from typing import Any

from lbc.model.ad import Ad, Location

from .filters import match_gold_words


def _location_to_dict(loc: Location | None) -> dict[str, Any] | None:
    if loc is None:
        return None
    return asdict(loc)


def ad_to_dict(ad: Ad, *, gold_words: list[str] | None = None) -> dict[str, Any]:
    matched = match_gold_words(ad, gold_words or [])
    return {
        "id": ad.id,
        "url": ad.url,
        "subject": ad.subject,
        "body": ad.body,
        "price": ad.price,
        "category_id": ad.category_id,
        "category_name": ad.category_name,
        "ad_type": ad.ad_type,
        "status": ad.status,
        "first_publication_date": ad.first_publication_date,
        "index_date": ad.index_date,
        "images": ad.images or [],
        "has_phone": ad.has_phone,
        "location": _location_to_dict(ad.location),
        "is_gold": bool(matched),
        "gold_words_matched": matched,
    }


def sort_ads_gold_first(ads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(ads, key=lambda ad: not ad.get("is_gold", False))


def ad_to_simple_dict(ad: dict[str, Any]) -> dict[str, Any]:
    return {
        "url": ad.get("url"),
        "titre": ad.get("subject"),
        "description": ad.get("body"),
        "prix": ad.get("price"),
        "status": ad.get("status"),
    }


def build_simple_recap(ads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [ad_to_simple_dict(ad) for ad in ads]


def search_result_to_dict(
    *,
    search_name: str,
    query_text: str,
    location_label: str,
    total: int,
    pages_fetched: int,
    ads: list[Ad],
    params: dict[str, Any],
    ads_before_ban_filter: int,
    ads_excluded_ban_words: int,
    ads_excluded_category: int,
    ban_words: list[str],
    gold_words: list[str],
) -> dict[str, Any]:
    ad_dicts = sort_ads_gold_first([ad_to_dict(ad, gold_words=gold_words) for ad in ads])
    gold_count = sum(1 for ad in ad_dicts if ad.get("is_gold"))

    return {
        "meta": {
            "search_name": search_name,
            "query_text": query_text,
            "location": location_label,
            "total_reported": total,
            "pages_fetched": pages_fetched,
            "ads_fetched": ads_before_ban_filter,
            "ads_excluded_ban_words": ads_excluded_ban_words,
            "ads_excluded_category": ads_excluded_category,
            "ads_returned": len(ad_dicts),
            "ads_gold": gold_count,
            "ban_words": ban_words,
            "gold_words": gold_words,
            "params": params,
        },
        "ads": ad_dicts,
    }
