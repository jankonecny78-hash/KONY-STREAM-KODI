# -*- coding: utf-8 -*-
"""Pure update policy calculations for Kodi and unit tests."""
from datetime import datetime, timezone
import re

VERSION = re.compile(r"^[0-9]+(?:\.[0-9]+){1,3}$")

def version_parts(value):
    if not isinstance(value, str) or not VERSION.fullmatch(value):
        raise ValueError("Invalid semantic-like numeric version")
    return tuple(int(chunk) for chunk in value.split("."))

def compare_versions(left, right):
    a, b = list(version_parts(left)), list(version_parts(right))
    length = max(len(a), len(b))
    a += [0] * (length - len(a))
    b += [0] * (length - len(b))
    return (a > b) - (a < b)

def parse_release_date(value):
    if not isinstance(value, str):
        raise ValueError("Invalid release date")
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("Release date needs a timezone")
    return result.astimezone(timezone.utc)

def version_state(installed, manifest, now=None):
    """Returns current / grace / required. 14 days = 14 * 24 hours."""
    if not isinstance(manifest, dict):
        raise ValueError("Invalid manifest")
    latest = manifest["latest_version"]
    if compare_versions(installed, latest) >= 0:
        return "current"
    released = parse_release_date(manifest["released_at"])
    grace = manifest.get("grace_days", 14)
    if type(grace) is not int or grace != 14:
        raise ValueError("Grace period must remain 14 days")
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("now must be timezone aware")
    return "required" if (now - released).total_seconds() >= grace * 86400 else "grace"
