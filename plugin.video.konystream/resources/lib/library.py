# -*- coding: utf-8 -*-
"""Per-user local favourites/history. No credentials or payment data stored."""
import json
import os
import tempfile
from datetime import datetime, timezone

MAX_FAVORITES = 300
MAX_HISTORY = 100


def load(path):
    try:
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)
            if isinstance(data, list):
                return data
    except (OSError, ValueError, UnicodeError):
        pass
    return []


def save(path, entries):
    folder = os.path.dirname(path)
    os.makedirs(folder, exist_ok=True)
    tmp_name = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=folder, delete=False) as file:
            tmp_name = file.name
            json.dump(entries, file, ensure_ascii=False, indent=2)
        os.replace(tmp_name, path)
    finally:
        if tmp_name and os.path.exists(tmp_name):
            os.unlink(tmp_name)


def toggle_favorite(path, item):
    entries = load(path)
    existing = any(e.get("id") == item["id"] for e in entries)
    entries = [e for e in entries if e.get("id") != item["id"]]
    if not existing:
        entries.insert(0, item)
    save(path, entries[:MAX_FAVORITES])
    return not existing


def record_playback(path, item):
    entries = [e for e in load(path) if e.get("idec") != item["idec"]]
    item = dict(item)
    item["played_at"] = datetime.now(timezone.utc).isoformat()
    entries.insert(0, item)
    save(path, entries[:MAX_HISTORY])
