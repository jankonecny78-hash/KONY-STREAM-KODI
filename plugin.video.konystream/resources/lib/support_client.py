# -*- coding: utf-8 -*-
"""Voluntary donation entry - cash-value codes are never persisted or logged."""
import json
import re
import ssl
from urllib.request import Request, build_opener, HTTPSHandler, HTTPRedirectHandler

ENDPOINT = "https://jk.sasgroup.cz/kony/TV/kony_kodi_support.php"

class SupportError(Exception):
    """User-safe submission error without any sensitive payload."""

class _DenyRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise SupportError("Server vrátil přesměrování. Kód nebyl odeslán.")


def clean_pin(raw):
    pin = re.sub(r"[ -]", "", str(raw or ""))
    if not re.fullmatch(r"[0-9]{16}", pin):
        raise SupportError("PIN musí obsahovat přesně 16 číslic.")
    return pin


def submit(kind, text, timeout=12):
    if kind == "pin":
        body = {"kind": "pin", "pin": clean_pin(text)}
    elif kind == "message":
        text = str(text or "").strip()
        if not text or len(text) > 2000:
            raise SupportError("Zpráva musí obsahovat 1 až 2000 znaků.")
        body = {"kind": "message", "message": text}
    else:
        raise SupportError("Neplatný typ zprávy.")
    req = Request(ENDPOINT, data=json.dumps(body).encode("utf-8"), method="POST",
                  headers={"Content-Type":"application/json; charset=utf-8",
                           "Accept":"application/json", "User-Agent":"KONY-STREAM-Kodi/0.3.1"})
    opener = build_opener(HTTPSHandler(context=ssl.create_default_context()), _DenyRedirect())
    try:
        with opener.open(req, timeout=timeout) as response:
            if response.status != 200:
                raise SupportError("Server nepřijal zprávu.")
            answer = json.loads(response.read(4096).decode("utf-8"))
            if answer.get("ok") is not True:
                raise SupportError("Server nepotvrdil odeslání.")
    except SupportError:
        raise
    except Exception:
        # Never include URL, POST body, PIN or response text in exceptions/logs.
        raise SupportError("Nepodařilo se spojit se serverem. Zpráva nebyla potvrzena.") from None
    return True
