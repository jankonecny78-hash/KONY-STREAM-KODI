# -*- coding: utf-8 -*-
"""Conservative thematic grouping of ČT homepage editorial rows.

This is NOT a complete ČT category or genre catalogue. The CT homepage API
provides themed rows but does not expose a global browse cursor here. We only
label rows when their original Czech title explicitly contains a topic term.
"""
import unicodedata

CATEGORY_ORDER = (
    ("filmy", "Filmy", ("film", "celovecerni", "kinematografi")),
    ("serialy", "Seriály", ("serial", "serie", "miniserie")),
    ("dokumenty", "Dokumenty", ("dokument", "priroda", "veda", "popularne nauc")),
    ("pohadky", "Pohádky a pro děti", ("pohad", "deti", "decko", "vecernic")),
    ("zabava", "Zábava a komedie", ("zabav", "komedi", "humor", "show")),
    ("krimi", "Krimi a napětí", ("krimi", "detektiv", "napeti", "thriller")),
    ("historie", "Historie", ("histor", "dejiny")),
    ("sport", "Sport", ("sport", "olymp", "fotbal", "hokej")),
    ("zpravy", "Zprávy a publicistika", ("zpravy", "zpravodaj", "publicist", "aktualit")),
    ("kultura", "Kultura a umění", ("kultur", "hudb", "umeni", "koncert", "divadl")),
)
OTHER = ("ostatni", "Ostatní výběry ČT")


def normal(text):
    text = unicodedata.normalize("NFKD", str(text or ""))
    return "".join(c for c in text if not unicodedata.combining(c)).casefold()


def classify(title):
    title = normal(title)
    for key, _label, words in CATEGORY_ORDER:
        if any(word in title for word in words):
            return key
    return OTHER[0]


def group(rows):
    """Return ordered nonempty groups of existing ČT editorial sections.

    Input: iterable of {'title': str, 'items': cards}. No network calls.
    """
    collected = {key: [] for key, _name, _words in CATEGORY_ORDER}
    collected[OTHER[0]] = []
    for row in rows:
        if not isinstance(row, dict) or not row.get("items"):
            continue
        collected[classify(row.get("title"))].append(row)
    names = [(k, n) for k, n, _ in CATEGORY_ORDER] + [OTHER]
    return [(key, label, collected[key]) for key, label in names if collected[key]]
