# -*- coding: utf-8 -*-
"""Short-lived disk cache for public catalogue. No personal data cached."""
import hashlib
import json
import os
import time


def cached(folder, key, ttl, function, *args):
    os.makedirs(folder, exist_ok=True)
    name = hashlib.sha256(key.encode("utf-8")).hexdigest() + ".json"
    path = os.path.join(folder, name)
    if os.path.isfile(path) and time.time() - os.path.getmtime(path) < ttl:
        try:
            with open(path, "r", encoding="utf-8") as file:
                return json.load(file)
        except (ValueError, OSError):
            pass
    result = function(*args)
    try:
        temp = path + ".tmp"
        with open(temp, "w", encoding="utf-8") as file:
            json.dump(result, file, ensure_ascii=False)
        os.replace(temp, path)
    except OSError:
        pass
    return result
