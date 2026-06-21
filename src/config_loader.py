from pathlib import Path
from typing import Any

import yaml

import lbc

from .filters import resolve_ban_words, resolve_gold_words


def _enum(name: str, value: str, enum_cls: type) -> Any:
    key = value.strip().upper()
    if not hasattr(enum_cls, key):
        valid = ", ".join(sorted(x for x in dir(enum_cls) if x.isupper() and not x.startswith("_")))
        raise ValueError(f"Valeur invalide '{value}' pour {name}. Valeurs possibles : {valid}")
    return getattr(enum_cls, key)


def _resolve_price(search: dict[str, Any], defaults: dict[str, Any]) -> list[int | float] | None:
    if "price" in search:
        return search["price"]
    if "price" in defaults:
        return defaults["price"]
    return None


def _resolve_shippable(search: dict[str, Any], defaults: dict[str, Any]) -> bool | None:
    for key in ("shippable", "livraison"):
        if key in search:
            return bool(search[key])
        if key in defaults:
            return bool(defaults[key])
    return None


def load_config(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not data:
        raise ValueError(f"Fichier de configuration vide : {path}")
    return data


def resolve_locations(
    config: dict[str, Any],
    location_keys: list[str],
    radius_km: float,
) -> list[tuple[str, lbc.City]]:
    catalog = config.get("locations") or {}
    resolved: list[tuple[str, lbc.City]] = []
    for key in location_keys:
        if isinstance(key, dict):
            city_name = key["city"]
            lat, lng = float(key["lat"]), float(key["lng"])
            radius = float(key.get("radius_km", radius_km))
            label = key.get("name", city_name)
        else:
            if key not in catalog:
                raise KeyError(f"Localisation inconnue '{key}'. Définissez-la dans 'locations'.")
            entry = catalog[key]
            city_name = entry["city"]
            lat, lng = float(entry["lat"]), float(entry["lng"])
            radius = float(entry.get("radius_km", radius_km))
            label = key
        resolved.append(
            (
                label,
                lbc.City(
                    lat=lat,
                    lng=lng,
                    radius=int(radius * 1000),
                    city=city_name,
                ),
            )
        )
    return resolved


def build_search_params(search: dict[str, Any], defaults: dict[str, Any]) -> dict[str, Any]:
    sort_name = search.get("sort", defaults.get("sort", "NEWEST"))
    ad_type_name = search.get("ad_type", defaults.get("ad_type", "OFFER"))

    params: dict[str, Any] = {
        "text": str(search["text"]),
        "sort": _enum("sort", sort_name, lbc.Sort),
        "ad_type": _enum("ad_type", ad_type_name, lbc.AdType),
        "search_in_title_only": search.get(
            "search_in_title_only",
            defaults.get("search_in_title_only", True),
        ),
        "limit": int(search.get("limit_per_page", defaults.get("limit_per_page", 35))),
        "max_pages": int(search.get("max_pages", defaults.get("max_pages", 10))),
        "radius_km": float(search.get("radius_km", defaults.get("radius_km", 30))),
        "delay_seconds": float(search.get("delay_seconds", defaults.get("delay_seconds", 1.0))),
        "ban_words": resolve_ban_words(search, defaults),
        "gold_words": resolve_gold_words(search, defaults),
    }

    category_name = search.get("category", defaults.get("category"))
    if category_name is not None:
        params["category"] = _enum("category", category_name, lbc.Category)

    price = _resolve_price(search, defaults)
    if price is not None:
        if not isinstance(price, (list, tuple)) or len(price) != 2:
            raise ValueError(
                f"price doit être une liste [min, max] (recherche '{search.get('name', search['text'])}')"
            )
        params["price"] = list(price)

    if "owner_type" in search:
        params["owner_type"] = _enum("owner_type", search["owner_type"], lbc.OwnerType)
    elif "owner_type" in defaults:
        params["owner_type"] = _enum("owner_type", defaults["owner_type"], lbc.OwnerType)

    shippable = _resolve_shippable(search, defaults)
    if shippable is not None:
        params["shippable"] = shippable

    if search.get("kwargs"):
        params["extra_kwargs"] = search["kwargs"]

    return params
