from lbc.model.ad import Ad


def resolve_ban_words(search: dict, defaults: dict) -> list[str]:
    return _resolve_word_list(search, defaults, "ban_words")


def resolve_gold_words(search: dict, defaults: dict) -> list[str]:
    return _resolve_word_list(search, defaults, "gold_words")


def _resolve_word_list(search: dict, defaults: dict, key: str) -> list[str]:
    words: list[str] = []
    for source in (defaults, search):
        raw = source.get(key)
        if not raw:
            continue
        words.extend(str(w) for w in raw if w)
    seen: set[str] = set()
    unique: list[str] = []
    for word in words:
        word_key = word.casefold()
        if word_key not in seen:
            seen.add(word_key)
            unique.append(word)
    return unique


def ad_matches_ban_word(ad: Ad, ban_words: list[str]) -> str | None:
    """Retourne le mot interdit trouvé, ou None si l'annonce est OK."""
    if not ban_words:
        return None
    haystack = _ad_haystack(ad).casefold()
    for word in ban_words:
        if word.casefold() in haystack:
            return word
    return None


def filter_ads_by_ban_words(
    ads: list[Ad], ban_words: list[str]
) -> tuple[list[Ad], int]:
    if not ban_words:
        return ads, 0
    kept: list[Ad] = []
    excluded = 0
    for ad in ads:
        if ad_matches_ban_word(ad, ban_words):
            excluded += 1
        else:
            kept.append(ad)
    return kept, excluded


def resolve_category_name(search: dict, defaults: dict) -> str | None:
    if "category_name" in search:
        return search["category_name"]
    if "category_name" in defaults:
        return defaults["category_name"]
    return None


def filter_ads_by_category_name(
    ads: list[Ad], category_name: str | None
) -> tuple[list[Ad], int]:
    if not category_name:
        return ads, 0
    kept = [ad for ad in ads if ad.category_name == category_name]
    return kept, len(ads) - len(kept)


def _ad_haystack(ad: Ad) -> str:
    return f"{ad.subject or ''}\n{ad.body or ''}"


def match_gold_words(ad: Ad, gold_words: list[str]) -> list[str]:
    if not gold_words:
        return []
    haystack = _ad_haystack(ad).casefold()
    return [word for word in gold_words if word.casefold() in haystack]
