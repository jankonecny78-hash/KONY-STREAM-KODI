# -*- coding: utf-8 -*-
"""Index-backed search through the ČT film, series and documentary catalogues.

Uses the existing alphabetical showFindByGenre catalogue. No unverified
GraphQL search endpoint, whole-archive scraping or background bulk downloads.
Prefix matches are found using binary lookup of paginated ordered titles;
all already-loaded titles can additionally contribute substring matches.
This is not a provider full-text index of episode descriptions.
"""
import unicodedata

KINDS = ("films", "series", "docs")
PAGE_SIZE = 40


def fold(value):
    value = unicodedata.normalize("NFKD", str(value or ""))
    return "".join(c for c in value if not unicodedata.combining(c)).casefold().strip()


def find_titles(term, get_page, locally_loaded=(), max_results=80, on_progress=None):
    """Return (cards, errors): bounded, on-demand prefix catalogue search.

    get_page(kind, offset) has the same result shape as ct_client.category().
    Network failures are returned separately, never disguised as 'no matches'.
    """
    needle = fold(term)
    if len(needle) < 2 or len(needle) > 120:
        return [], []
    results = []
    seen = set()
    errors = []
    def add(card):
        if not isinstance(card, dict):
            return
        code = str(card.get("id") or "")
        if not (10 <= len(code) <= 20 and code.isdecimal()) or code in seen:
            return
        if needle not in fold(card.get("title")):
            return
        seen.add(code)
        results.append(dict(card, source="ct"))

    # Already browsed or editorial data can match a word anywhere in a title.
    for item in locally_loaded:
        add(item)
        if len(results) >= max_results:
            return results, errors

    for kind in KINDS:
        if on_progress:
            on_progress(kind)
        pages = {}
        def page(number):
            if number not in pages:
                value = get_page(kind, number * PAGE_SIZE)
                if not isinstance(value, dict) or not isinstance(value.get("items"), list):
                    raise ValueError("Neplatná stránka katalogu")
                pages[number] = value
            return pages[number]
        try:
            first = page(0)
            count = max(0, int(first.get("total") or 0))
            total_pages = max(1, (count + PAGE_SIZE - 1) // PAGE_SIZE)
            # Find first page whose last title sorts >= searched prefix.
            left, right = 0, total_pages - 1
            while left < right:
                mid = (left + right) // 2
                cards = page(mid).get("items") or []
                last = fold(cards[-1].get("title")) if cards else ""
                if last and last < needle:
                    left = mid + 1
                else:
                    right = mid
            # Inspect the immediately preceding page as a guard for titles
            # at page boundaries and slight differences in collation.
            start = max(0, left - 1)
            for i in range(start, min(total_pages, left + 6)):
                cards = page(i).get("items") or []
                for item in cards:
                    if fold(item.get("title")).startswith(needle):
                        add(item)
                if len(results) >= max_results:
                    return results, errors
                if cards and i >= left:
                    # Prefixes in a sorted catalogue occupy a consecutive span.
                    if fold(cards[0].get("title")) > needle + "\uffff":
                        break
                    if fold(cards[-1].get("title")) > needle + "\uffff":
                        break
        except Exception as exc:
            errors.append((kind, type(exc).__name__))
    return results, errors
