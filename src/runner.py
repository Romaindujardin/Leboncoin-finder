import json
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import lbc

from .config_loader import build_search_params, load_config, resolve_locations
from .dedup import deduplicate_ads
from .filters import (
    filter_ads_by_ban_words,
    filter_ads_by_category_name,
    resolve_category_name,
)
from .history import find_new_ads, load_previous_ads, print_new_ads
from .paths import RunResult, recap_paths, search_output_path
from .serializer import build_simple_recap, search_result_to_dict


@dataclass
class _PendingResult:
    out_path: Path
    payload: dict[str, Any]
    new_ads: list[dict[str, Any]]
    search_name: str
    location: str
    query_text: str


def _fetch_all_pages(
    client: lbc.Client,
    *,
    max_pages: int,
    delay_seconds: float,
    **search_kwargs: Any,
) -> tuple[list[lbc.Ad], int, int]:
    all_ads: list[lbc.Ad] = []
    total = 0
    pages_fetched = 0

    for page in range(1, max_pages + 1):
        result = client.search(page=page, **search_kwargs)
        if page == 1:
            total = result.total or 0
        pages_fetched = page
        if not result.ads:
            break
        all_ads.extend(result.ads)
        if page >= (result.max_pages or 1):
            break
        if len(all_ads) >= total:
            break
        if delay_seconds > 0:
            time.sleep(delay_seconds)

    return all_ads, total, pages_fetched


def _build_recap(
    *,
    config_path: Path,
    timestamp: str,
    results: list[dict[str, Any]],
    output_files: list[str],
) -> dict[str, Any]:
    total_fetched = sum(r["meta"]["ads_fetched"] for r in results)
    total_excluded = sum(r["meta"]["ads_excluded_ban_words"] for r in results)
    total_excluded_category = sum(r["meta"].get("ads_excluded_category", 0) for r in results)
    total_returned = sum(r["meta"]["ads_returned"] for r in results)
    ads_unique, duplicates_removed = deduplicate_ads(results)
    total_gold = sum(1 for ad in ads_unique if ad.get("is_gold"))

    return {
        "meta": {
            "generated_at": timestamp,
            "config_path": str(config_path),
            "results_count": len(results),
            "output_files": output_files,
            "total_ads_fetched": total_fetched,
            "total_ads_excluded_ban_words": total_excluded,
            "total_ads_excluded_category": total_excluded_category,
            "total_ads_returned": total_returned,
            "total_ads_duplicates_removed": duplicates_removed,
            "total_ads": len(ads_unique),
            "total_ads_gold": total_gold,
        },
        "ads": ads_unique,
    }


def _write_outputs(
    pending: list[_PendingResult],
    recap_path: Path,
    recap_simple_path: Path,
    recap: dict[str, Any],
    recap_simple: list[dict[str, Any]],
) -> list[Path]:
    written: list[Path] = []
    for item in pending:
        item.out_path.write_text(
            json.dumps(item.payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        written.append(item.out_path)
    recap_path.write_text(json.dumps(recap, ensure_ascii=False, indent=2), encoding="utf-8")
    recap_simple_path.write_text(
        json.dumps(recap_simple, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    written.extend([recap_path, recap_simple_path])
    return written


def _print_new_ads_from_pending(pending: list[_PendingResult]) -> None:
    for item in pending:
        if item.new_ads:
            print_new_ads(
                item.new_ads,
                search_name=item.search_name,
                location=item.location,
                query_text=item.query_text,
            )


def run_searches(
    config_path: Path,
    output_dir: Path,
    *,
    watch: bool = False,
) -> RunResult:
    config = load_config(config_path)
    defaults = config.get("defaults") or {}
    searches = config.get("searches") or []
    if not searches:
        raise ValueError("Aucune recherche définie dans 'searches'.")

    client = lbc.Client()
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    recap_path, recap_simple_path = recap_paths(output_dir)
    is_baseline = not recap_path.is_file()

    pending: list[_PendingResult] = []
    batch: list[dict[str, Any]] = []
    output_file_names: list[str] = []

    for search in searches:
        name = search.get("name") or search["text"].replace(" ", "-")[:40]
        params = build_search_params(search, defaults)
        location_keys = search.get("locations") or []
        if not location_keys:
            raise ValueError(f"Recherche '{name}' : 'locations' est obligatoire.")

        resolved = resolve_locations(config, location_keys, params["radius_km"])
        ban_words = params.pop("ban_words")
        gold_words = params.pop("gold_words")
        category_name = resolve_category_name(search, defaults)
        extra = params.pop("extra_kwargs", {}) or {}
        max_pages = params.pop("max_pages")
        delay_seconds = params.pop("delay_seconds")
        radius_km = params.pop("radius_km")
        api_price = params.pop("price", None)
        api_params = {k: v for k, v in params.items() if k not in ("limit",)}

        for location_label, city in resolved:
            search_kwargs = {
                **api_params,
                "locations": [city],
                "limit": params["limit"],
                **extra,
            }
            if api_price is not None:
                search_kwargs["price"] = api_price

            ads, total, pages = _fetch_all_pages(
                client,
                max_pages=max_pages,
                delay_seconds=delay_seconds,
                **search_kwargs,
            )

            ads_before_filter = len(ads)
            ads, excluded = filter_ads_by_ban_words(ads, ban_words)
            ads, category_excluded = filter_ads_by_category_name(ads, category_name)

            serializable_params = {
                k: (v.name if hasattr(v, "name") else v)
                for k, v in api_params.items()
            }
            payload = search_result_to_dict(
                search_name=name,
                query_text=search["text"],
                location_label=location_label,
                total=total,
                pages_fetched=pages,
                ads=ads,
                ads_before_ban_filter=ads_before_filter,
                ads_excluded_ban_words=excluded,
                ads_excluded_category=category_excluded,
                ban_words=ban_words,
                gold_words=gold_words,
                params={
                    **serializable_params,
                    "location": location_label,
                    "city": city.city,
                    "radius_km": radius_km,
                    "limit_per_page": params["limit"],
                    "max_pages": max_pages,
                    "price": api_price,
                    "ban_words": ban_words,
                    "gold_words": gold_words,
                    "category_name": category_name,
                },
            )

            out_path = search_output_path(output_dir, name, location_label)
            previous = load_previous_ads(output_dir, name, location_label)
            new_ads = find_new_ads(previous, payload["ads"]) if previous else []

            pending.append(
                _PendingResult(
                    out_path=out_path,
                    payload=payload,
                    new_ads=new_ads,
                    search_name=name,
                    location=location_label,
                    query_text=str(search["text"]),
                )
            )
            batch.append(payload)
            output_file_names.append(out_path.name)

            if delay_seconds > 0:
                time.sleep(delay_seconds)

    recap = _build_recap(
        config_path=config_path,
        timestamp=timestamp,
        results=batch,
        output_files=output_file_names,
    )
    recap_simple = build_simple_recap(recap["ads"])
    new_ads_total = sum(len(item.new_ads) for item in pending)
    total_ads = recap["meta"]["total_ads"]
    total_gold = recap["meta"]["total_ads_gold"]

    if watch:
        if is_baseline or new_ads_total > 0:
            if new_ads_total > 0:
                _print_new_ads_from_pending(pending)
            written = _write_outputs(
                pending, recap_path, recap_simple_path, recap, recap_simple
            )
            return RunResult(written, new_ads_total, is_baseline, total_ads, total_gold)
        return RunResult([], new_ads_total, is_baseline, total_ads, total_gold)

    if new_ads_total > 0:
        _print_new_ads_from_pending(pending)

    written = _write_outputs(pending, recap_path, recap_simple_path, recap, recap_simple)

    if is_baseline:
        print(f"Baseline établie — {total_ads} annonce(s) ({total_gold} gold)")
    elif new_ads_total > 0:
        print(f"\n{new_ads_total} nouvelle(s) annonce(s) — fichiers mis à jour")
    else:
        print("Aucune nouvelle annonce — fichiers mis à jour")

    print(f"Récap : {total_ads} annonce(s) uniques ({total_gold} gold)")
    return RunResult(written, new_ads_total, is_baseline, total_ads, total_gold)
