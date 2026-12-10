# -*- coding: utf-8 -*-
"""KONY STREAM Cinema: a native Kodi 20+ left-rail TV discovery screen.

Only ČT iVysílání is an active source at this stage. Prima+ / Oneplay
slots are intentionally disabled until their authorised connectors work.
No protected stream is guessed or bypassed. All playing remains in plugin.py.
"""
import hashlib
import json
import os
import time
import textwrap
import unicodedata
from urllib.parse import urlencode

import xbmc
import xbmcgui

import ct_client as ct
import ct_categories
import catalog_search
import library

NAV = {101: "home", 102: "films", 103: "series", 104: "docs",
       105: "genres", 106: "favorites", 107: "history", 108: "search", 109: "settings"}
NAV_LABELS = {101: "Domů", 102: "Filmy", 103: "Seriály", 104: "Dokumenty",
              105: "Žánry", 106: "Můj seznam", 107: "Historie", 108: "Hledat", 109: "Nastavení"}
GENRES = (
    ("drama", "Drama", ("drama", "dramat")),
    ("krimi", "Krimi", ("krimi", "detektiv", "zlocin", "kriminal", "thriller", "napeti")),
    ("komedie", "Komedie", ("komedi", "humor", "zabava")),
    ("romantika", "Romantika", ("romant", "laska")),
    ("historicke", "Historické", ("histor", "dejiny", "dobov")),
    ("scifi", "Sci-Fi", ("sci-fi", "fantasy", "vedeckofantast")),
    ("dobrodruzne", "Dobrodružné", ("dobrodruz", "cestop")),
    ("dokumenty", "Dokumenty", ("dokument", "priroda", "popularne nauc")),
    ("rodinne", "Rodinné", ("rodin", "pohad", "deti", "decko")),
)
BACK_ACTIONS = (9, 10, 92, 216)
VISIBLE_RAILS = (500, 501, 502)


def fold(text):
    s = unicodedata.normalize("NFKD", str(text or ""))
    return "".join(c for c in s if not unicodedata.combining(c)).casefold()


def deduplicate(rows, with_context=False):
    """Deduplicate by actual provider + identifier; never fake other providers."""
    found = set()
    result = []
    for row in rows:
        for entry in row.get("items", []):
            if not isinstance(entry, dict):
                continue
            code = str(entry.get("id", ""))
            src = str(entry.get("source") or "ct")
            if src != "ct" or not ct.valid_id(code) or (src, code) in found:
                continue
            found.add((src, code))
            c = dict(entry, source=src)
            if with_context:
                c["_editorial"] = row.get("title", "")
            result.append(c)
    return result


def genre_matches(text, genre):
    content = fold(text)
    words = next((keys for key, name, keys in GENRES if key == genre), ())
    return bool(words) and any(word in content for word in words)


def split_rails(cards, label, size=34):
    return [{"title": label, "cards": cards[i:i + size]}
            for i in range(0, len(cards), size)]


class CinemaWindow(xbmcgui.WindowXMLDialog):
    """The approved Netflix-inspired home screen; actual details remain separate."""

    PAGE_STEP = 6
    MAX_OFFSET = 600
    ROW_SIZE = 8

    def __init__(self, *args, **kwargs):
        # Kodi creates this object with WindowXMLDialog's four positional args.
        self.addon = None
        self.root = ""
        self.get_home = None
        self.get_category = None
        self.get_show = None
        self.favorites_file = ""
        self.history_file = ""
        self.rows = []
        self.offset = 0
        self.end = False
        self.catalog = {"films": [], "series": [], "docs": []}
        self.catalog_offsets = {"films": 0, "series": 0, "docs": 0}
        self.catalog_totals = {"films": None, "series": None, "docs": None}
        self.catalog_end = {"films": False, "series": False, "docs": False}
        self.catalog_error = set()
        self.signatures = set()
        self.mode = "home"
        self.active_section = 101
        self.rails = []
        self.rail_start = 0
        self.panels = {500: [], 501: [], 502: []}
        self.genres = []
        self.hero = None
        self.cached_data = {}
        self.page_cards = []
        self.play_url = None
        self.route_url = None
        self.is_ready = False
        self.last_focus = 101
        self._nav_busy = False
        self._autoload_busy = False

    def _media(self, filename):
        return os.path.join(self.addon.getAddonInfo("path"), "resources", "media", filename)

    def _notice(self, text):
        xbmcgui.Dialog().notification("KONY STREAM", text)

    @staticmethod
    def _two_lines(value, width=19):
        """Kodi [CR] break; never paint a third title line on the next poster."""
        plain = " ".join(str(value or "Pořad").split())
        if len(plain) <= width:
            return plain
        chunks = textwrap.wrap(plain, width=width, break_long_words=True,
                                break_on_hyphens=False)
        if len(chunks) <= 2:
            return "[CR]".join(chunks)
        second = " ".join(chunks[1:])
        if len(second) > width:
            second = second[:max(1, width - 1)].rstrip() + "…"
        return chunks[0] + "[CR]" + second

    def _active(self, target):
        self.active_section = target
        self.setProperty("kony.nav.active", str(target))
        self.setProperty("kony.nav.title", NAV_LABELS.get(target, "Katalog"))

    def _set_mode(self, mode, section=None):
        self.mode = mode
        self._active(section or self.active_section)
        self.setProperty("kony.section.title", ("KONY STREAM" if mode == "home"
            else NAV_LABELS.get(self.active_section, "ČT iVysílání").upper()))
        self._set_genres()

    def _get_more(self, batch=3):
        added = 0
        for _ in range(batch):
            if self.end or self.offset > self.MAX_OFFSET:
                self.end = True
                break
            here = self.offset
            self.offset += self.PAGE_STEP
            try:
                group = list(self.get_home(here) or [])
            except Exception as exc:
                xbmc.log("[KONY CINEMA] katalog: " + type(exc).__name__, xbmc.LOGWARNING)
                self.offset = here
                break
            if not group:
                self.end = True
                break
            fresh = 0
            for row in group:
                if not isinstance(row, dict) or not row.get("items"):
                    continue
                sig = (str(row.get("title")), tuple(str(c.get("id")) for c in row.get("items", []) if isinstance(c, dict)))
                if sig not in self.signatures:
                    self.rows.append(row)
                    self.signatures.add(sig)
                    fresh += 1
            added += fresh
            if not fresh:
                # ČT homepage sometimes repeats editorial sections between pages.
                # A duplicate page is not evidence that the full catalog ended.
                continue
        self.setProperty("kony.counter", "%d TITULŮ ČT" % len(deduplicate(self.rows)))
        return added

    def _catalog_more(self, kind, batch=1):
        """Fetch complete ČT category pages on demand as user browses down."""
        if kind not in self.catalog or self.catalog_end[kind] or not self.get_category:
            return 0
        added = 0
        for _ in range(batch):
            offset = self.catalog_offsets[kind]
            try:
                result = self.get_category(kind, offset)
            except Exception as exc:
                xbmc.log("[KONY CINEMA] category %s: %s" % (kind, type(exc).__name__), xbmc.LOGWARNING)
                self.catalog_error.add(kind)
                break
            if not isinstance(result, dict):
                self.catalog_error.add(kind)
                break
            total = max(0, int(result.get("total") or 0))
            self.catalog_totals[kind] = total
            existing = {str(c.get("id")) for c in self.catalog[kind]}
            new = [c for c in result.get("items", [])
                   if isinstance(c, dict) and ct.valid_id(str(c.get("id") or ""))
                   and str(c.get("id")) not in existing]
            self.catalog[kind].extend(new)
            added += len(new)
            self.catalog_offsets[kind] += ct.CATEGORY_PAGE_SIZE
            if not result.get("items") or (total and self.catalog_offsets[kind] >= total):
                self.catalog_end[kind] = True
                break
        self.setProperty("kony.counter", "%d TITULŮ ČT" % len(self.catalog[kind]))
        return added

    def _cached_file(self, key):
        """Use metadata already verified by the detail screen; no blocking bulk TMDB requests."""
        if not self.favorites_file:
            return {}
        location = os.path.join(os.path.dirname(self.favorites_file), "cache", "tmdb")
        path = os.path.join(location, hashlib.sha256(key.encode("utf-8")).hexdigest() + ".json")
        try:
            if time.time() - os.path.getmtime(path) > 86400:
                return {}
            with open(path, "r", encoding="utf-8") as source:
                data = json.load(source)
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError, UnicodeError):
            return {}

    def _art(self, card):
        art = str(card.get("image") or "")
        portrait = ""
        backdrop = ""
        identifier = str(card.get("id") or "")
        meta = self.cached_data.get(identifier) or self._cached_file("ct-details-" + identifier)
        if meta:
            self.cached_data[identifier] = meta
            imgs = meta.get("images") or {}
            portrait = str(imgs.get("card") or "")
            hero = imgs.get("hero") or {}
            if isinstance(hero, dict):
                backdrop = str(hero.get("desktop") or hero.get("tablet") or "")
            typ = "tv" if ct.is_series(meta) else "movie"
            hit = self._cached_file("tmdb-match-" + typ + "-" + fold(meta.get("title") or card.get("title")))
            tmdbid = hit.get("id") if isinstance(hit, dict) else None
            if isinstance(tmdbid, int):
                detail = self._cached_file("tmdb-%s-%s" % (typ, tmdbid))
                try:
                    import tmdb_client as tmdb
                    portrait = tmdb.image(detail.get("poster_path"), "w300") or portrait
                    backdrop = tmdb.image(detail.get("backdrop_path"), "w780") or backdrop
                except Exception:
                    pass
        portrait = portrait if ct.valid_https(portrait) else art
        backdrop = backdrop if ct.valid_https(backdrop) else art
        return (portrait if ct.valid_https(portrait) else self._media("poster_empty_060.png"),
                backdrop if ct.valid_https(backdrop) else self._media("hero_empty_060.jpg"))

    def _list(self, control_id, cards, genre=False):
        self.panels[control_id] = list(cards)
        control = self.getControl(control_id)
        control.reset()
        contents = []
        for card in cards:
            label = str(card.get("title") or "Pořad")
            item = xbmcgui.ListItem(label=label, offscreen=True)
            item.setProperty("card_title", self._two_lines(label, width=16))
            if genre:
                picture = self._media("genre_%s_062.png" % card.get("genre", "drama"))
                item.setArt({"thumb": picture, "poster": picture})
                item.setProperty("genre", str(card.get("genre", "")))
            else:
                poster, backdrop = self._art(card)
                item.setArt({"thumb": poster, "poster": poster, "fanart": backdrop})
                item.setProperty("source", "ČT")
                detail = self._card_information(card, fetch=False)
                title = str(detail.get("title") or card.get("title") or "Pořad")
                item.setProperty("hero_title", self._two_lines(title, width=39))
                item.setProperty("hero_kicker", "ČT iVYSÍLÁNÍ  •  " + ("SERIÁL" if detail and ct.is_series(detail) else "POŘAD"))
                genres = ", ".join(str(x.get("title") or "") for x in (detail.get("flatGenres") or [])[:2] if isinstance(x,dict))
                year = str(detail.get("year") or "")[:4]
                item.setProperty("hero_meta", "   •   ".join(x for x in ("HD", year, genres) if x))
                description = str(detail.get("shortDescription") or "")
                item.setProperty("hero_description", description[:94].rsplit(" ", 1)[0] + "…" if len(description)>94 else (description or "Otevřete podrobný profil pořadu."))
            contents.append(item)
        if contents:
            control.addItems(contents)
            control.selectItem(0)

    def _set_genres(self):
        # The same genre bar is shown on the homepage AND inside Films/Series.
        genre_cards = [{"kind": "genre", "genre": key, "title": label} for key, label, _ in GENRES]
        self.genres = genre_cards
        self._list(400, genre_cards, genre=True)
        self.setProperty("kony.genres.heading", "ŽÁNRY" if self.active_section == 101
                         else "ŽÁNRY  /  " + NAV_LABELS.get(self.active_section, "Katalog").upper())

    def _card_information(self, card, fetch=False):
        identifier = str(card.get("id") or "")
        if identifier in self.cached_data:
            return self.cached_data[identifier]
        cached = self._cached_file("ct-details-" + identifier)
        if cached:
            self.cached_data[identifier] = cached
            return cached
        if fetch and ct.valid_id(identifier):
            try:
                data = self.get_show(identifier)
                self.cached_data[identifier] = data
                return data
            except Exception as exc:
                xbmc.log("[KONY CINEMA] metadata: " + type(exc).__name__, xbmc.LOGWARNING)
        return {}

    def _hero(self, card, fetch=False):
        self.hero = card
        if not card:
            self.setProperty("kony.hero.title", "KONY STREAM")
            self.setProperty("kony.hero.description", "Procházejte nabídku ČT iVysílání.")
            self.setProperty("kony.hero.meta", "KATALOG ČT")
            self.setProperty("kony.hero.image", self._media("hero_empty_060.jpg"))
            return
        detail = self._card_information(card, fetch=fetch)
        self.setProperty("kony.hero.title", self._two_lines(detail.get("title") or card.get("title") or "Pořad", width=39))
        self.setProperty("kony.hero.kicker", "ČT iVYSÍLÁNÍ   •   " + ("SERIÁL" if detail and ct.is_series(detail) else "POŘAD"))
        genre = ", ".join(str(x.get("title")) for x in (detail.get("flatGenres") or [])[:2] if isinstance(x, dict))
        year = str(detail.get("year") or "")[:4]
        self.setProperty("kony.hero.meta", "    •    ".join(s for s in ("HD", year, genre) if s))
        description = str(detail.get("shortDescription") or "")
        self.setProperty("kony.hero.description", (description[:94].rsplit(" ", 1)[0] + "…") if len(description) > 94
                         else (description or "Otevřete podrobný profil pořadu a dostupné epizody."))
        _poster, backdrop = self._art(card)
        self.setProperty("kony.hero.image", backdrop)
        self.setProperty("kony.hero.primary", "SÉRIE A EPIZODY" if detail and ct.is_series(detail) else "DETAIL POŘADU")
        self.setProperty("kony.hero.favorite", "＋  MŮJ SEZNAM")

    def _set_rails(self, rails, mode="home", section=101):
        self._set_mode(mode, section)
        self.rails = [x for x in rails if x.get("cards")]
        self.rail_start = 0
        self.page_cards = [c for rail in self.rails for c in rail["cards"]]
        self._render()

    def _render(self):
        # Fetch verified hero metadata once BEFORE list arts are generated.
        first = next((r["cards"][0] for r in self.rails[self.rail_start:self.rail_start+3] if r.get("cards")), None)
        if first:
            self._card_information(first, fetch=not self.is_ready)
        for idx, control_id in enumerate(VISIBLE_RAILS):
            n = self.rail_start + idx
            current = self.rails[n] if n < len(self.rails) else None
            self._list(control_id, current["cards"] if current else [])
            self.setProperty("kony.rail.%d.title" % (idx + 1), current["title"] if current else "")
        count = len(self.rails)
        if self.mode in self.catalog and self.catalog_totals[self.mode] is not None:
            self.setProperty("kony.counter", "%s / %s POŘADŮ" % (len(self.catalog[self.mode]), self.catalog_totals[self.mode]))
        self.setProperty("kony.rail.more", ("ŘADY %s–%s / %s" % (
            self.rail_start + 1, min(self.rail_start + len(VISIBLE_RAILS), count), count)) if count else "")
        has_more = (not self.catalog_end[self.mode] and self.mode not in self.catalog_error) if self.mode in self.catalog else not self.end
        self.setProperty("kony.load.status", "DALŠÍ POŘADY AUTOMATICKY ↓" if has_more else "KONEC DOSTUPNÝCH POŘADŮ")
        self._hero(first, fetch=False)

    def show_home(self):
        groups = ct_categories.group(self.rows)
        mixed = deduplicate(self.rows[:3], with_context=True)
        rails = split_rails(mixed, "DOPORUČUJEME Z ČT", self.ROW_SIZE)
        titles = {"filmy": "FILMY", "serialy": "SERIÁLY", "dokumenty": "DOKUMENTY",
                  "krimi": "KRIMI A NAPĚTÍ", "zabava": "KOMEDIE A ZÁBAVA",
                  "pohadky": "RODINNÉ A POHÁDKY", "historie": "HISTORIE"}
        for key, _label, original in groups:
            if key not in titles:
                continue
            subset = deduplicate(original, with_context=True)
            rails.extend(split_rails(subset, titles[key] + "  •  ČT", self.ROW_SIZE))
        rest = deduplicate([r for r in self.rows if ct_categories.classify(r.get("title")) == "ostatni"], with_context=True)
        rails.extend(split_rails(rest, "DALŠÍ VÝBĚRY ČT", self.ROW_SIZE))
        self._set_rails(rails, "home", 101)

    def show_topic(self, kind):
        section = {"films": 102, "series": 103, "docs": 104}[kind]
        if self.get_category and not self.catalog[kind] and not self.catalog_end[kind]:
            self._catalog_more(kind, batch=1)
        selected = self.catalog[kind]
        if not selected and (kind in self.catalog_error or not self.get_category):
            # Preserve a usable UI if ČT changes its public GraphQL schema.
            catkey = {"films": "filmy", "series": "serialy", "docs": "dokumenty"}[kind]
            matching = next((items for key, _name, items in ct_categories.group(self.rows) if key == catkey), [])
            selected = deduplicate(matching, with_context=True)
        rails = split_rails(selected, NAV_LABELS[section].upper() + "  •  ČT", self.ROW_SIZE)
        for n, rail in enumerate(rails):
            if n:
                rail["title"] = "DALŠÍ " + NAV_LABELS[section].upper() + "  •  ČT"
        self._set_rails(rails, kind, section)
        if not selected:
            self._notice("Katalog ČT není momentálně dostupný pro tuto kategorii.")

    def show_genres(self):
        # No fictional collection: the genre bar filters available CT editorial titles / metadata.
        self._set_rails(split_rails(deduplicate(self.rows, True), "VÝBĚRY A ŽÁNRY ČT", self.ROW_SIZE), "genres", 105)

    def show_genre(self, genre):
        current = self.active_section
        all_cards = deduplicate(self.rows, True)
        if current == 102:
            candidates = [c for c in all_cards if ct_categories.classify(c.get("_editorial")) == "filmy"]
        elif current == 103:
            candidates = [c for c in all_cards if ct_categories.classify(c.get("_editorial")) == "serialy"]
        elif current == 104:
            candidates = [c for c in all_cards if ct_categories.classify(c.get("_editorial")) == "dokumenty"]
        else:
            candidates = all_cards
        matches = []
        for c in candidates:
            detail = self._card_information(c, fetch=False)
            labels = " ".join(str(x.get("title") or "") for x in (detail.get("flatGenres") or []) if isinstance(x, dict))
            if (genre_matches(labels, genre) or genre_matches(c.get("_editorial"), genre)
                    or genre_matches(c.get("title"), genre)):
                matches.append(c)
        label = next((name for key, name, words in GENRES if key == genre), "Žánr")
        self._set_rails(split_rails(matches, label.upper() + "  •  ČT", self.ROW_SIZE), "genre:" + genre, current)
        if not matches:
            self._notice("V dosud načtených výběrech nebyl nalezen tento žánr.")

    def show_library(self, favorite=True):
        cards = [dict(x, source="ct") for x in library.load(self.favorites_file if favorite else self.history_file)
                 if ct.valid_id(str(x.get("id") or ""))]
        section = 106 if favorite else 107
        self._set_rails(split_rails(cards, NAV_LABELS[section].upper(), self.ROW_SIZE), "favorites" if favorite else "history", section)

    def show_search(self):
        term = xbmcgui.Dialog().input("Vyhledat v katalogu ČT", type=xbmcgui.INPUT_ALPHANUM).strip()
        if not term:
            return
        local = deduplicate(self.rows, True)
        local.extend(c for group in self.catalog.values() for c in group)
        if not self.get_category:
            self._notice("Katalogové vyhledávání není dostupné.")
            return
        self._notice("Hledám v katalogu ČT…")
        result, problems = catalog_search.find_titles(term, self.get_category, local)
        self._set_rails(split_rails(result, "VÝSLEDKY  •  " + term[:28].upper(), self.ROW_SIZE), "search", 108)
        if problems:
            self._notice("Část katalogu ČT nebyla dostupná." if result else
                         "Vyhledávání se nepodařilo dokončit. Zkus to znovu.")
        elif not result:
            self._notice("Nenalezeno. Zkus začátek názvu pořadu.")

    def _reload(self):
        if self.mode == "home": self.show_home()
        elif self.mode in ("films", "series", "docs"): self.show_topic(self.mode)
        elif self.mode.startswith("genre:"): self.show_genre(self.mode.split(":", 1)[1])
        elif self.mode == "genres": self.show_genres()
        elif self.mode == "favorites": self.show_library(True)
        elif self.mode == "history": self.show_library(False)
        else: self.show_home()

    def _auto_more(self, minimum_rails=1):
        """Fetch on DOWN near the end. No button or manual paging.

        Requests are bounded to avoid an uncontrolled number of network calls.
        Preserve window/selection when the additional rows are installed.
        The editorial homepage endpoint is NOT the complete ČT archive.
        """
        if self._autoload_busy or self.mode in ("favorites", "history", "search"):
            return False
        if self.mode in self.catalog:
            if self.catalog_end[self.mode] or self.mode in self.catalog_error:
                return False
        elif self.end:
            return False
        self._autoload_busy = True
        before = len(self.rails)
        old_start = self.rail_start
        try:
            self.setProperty("kony.load.status", "NAČÍTÁM DALŠÍ POŘADY ČT…")
            for _ in range(3):
                if self.mode in self.catalog:
                    if self.catalog_end[self.mode]:
                        break
                    fresh = self._catalog_more(self.mode, batch=1)
                else:
                    if self.end:
                        break
                    fresh = self._get_more(batch=1)
                if fresh:
                    self._reload()
                    self.rail_start = min(old_start, max(0, len(self.rails) - 1))
                    self._render()
                    if len(self.rails) >= before + minimum_rails:
                        break
                if self.mode in self.catalog and self.mode in self.catalog_error:
                    break
            return len(self.rails) > before
        finally:
            has_more = (not self.catalog_end[self.mode] and self.mode not in self.catalog_error) if self.mode in self.catalog else not self.end
            self.setProperty("kony.load.status", "DALŠÍ POŘADY PŘI POSUNU DOLŮ" if has_more else "KONEC DOSTUPNÝCH POŘADŮ")
            self._autoload_busy = False

    def _details(self, card):
        if not card or not ct.valid_id(str(card.get("id") or "")):
            return
        try:
            from details_ui import open_detail
            play = open_detail(self.addon, card, self.get_show, self.favorites_file,
                               os.path.join(os.path.dirname(self.favorites_file), "cache", "tmdb"),
                               home_cards=deduplicate(self.rows))
            if play:
                self.play_url = self.root + "?" + urlencode(dict(play, action="play"))
                self.close()
        except Exception as exc:
            xbmc.log("[KONY CINEMA] detail: " + type(exc).__name__, xbmc.LOGWARNING)
            self._notice("Detail se nepodařilo zobrazit; lze použít klasické menu.")

    def _toggle_favorite(self):
        if not self.hero:
            return
        try:
            active = library.toggle_favorite(self.favorites_file, {k: self.hero.get(k, "") for k in ("id", "title", "image")})
            self._notice("Přidáno do seznamu" if active else "Odebráno ze seznamu")
        except Exception:
            self._notice("Oblíbené nelze nyní uložit")

    def _play_hero(self):
        """Films play directly; series always open the visual seasons detail."""
        card = self.hero
        if not card:
            return
        detail = self._card_information(card, fetch=True)
        if detail and not ct.is_series(detail):
            idec = ct.playable_movie(detail)
            if idec:
                args = {"action": "play", "id": str(card.get("id") or ""),
                        "idec": idec, "title": str(detail.get("title") or card.get("title") or "Film"),
                        "poster": str(card.get("image") or "")}
                self.play_url = self.root + "?" + urlencode(args)
                self.close()
                return
        self._details(card)

    def _provider(self, provider):
        if provider == "ct":
            self.setProperty("kony.provider.info", "ČT iVYSÍLÁNÍ  •  AKTIVNÍ")
            self._notice("ČT iVysílání je aktivní zdroj")
        else:
            # Important: do not claim that a login field makes these APIs operational.
            self._notice(("Prima+" if provider == "prima" else "Oneplay") + ": propojení katalogu a přehrávání připravujeme")

    def onInit(self):
        assets = {"kony.logo": "logo_kony.png", "kony.nav.focus": "sidebar_focus_060.png",
                  "kony.hero.fade": "cinema_hero_fade_067.png", "kony.bg": "cinema_bg_060.png",
                  "kony.card.focus": "poster_focus_067.png", "kony.genre.focus": "genre_focus_060.png",
                  "kony.button.focus": "cta_focus_060.png"}
        for key, file in assets.items():
            self.setProperty(key, self._media(file))
        for name in ("sidebar_bg_060.png", "sidebar_active_060.png", "sidebar_marker_061.png"):
            self.setProperty("kony.static." + name[:-4], self._media(name))
        for key in ("home","films","series","docs","genres","fav","history","search","settings"):
            self.setProperty("kony.static.nav_"+key+"_061", self._media("nav_"+key+"_061.png"))
        self.setProperty("kony.provider.info", "ČT iVYSÍLÁNÍ  •  AKTIVNÍ")
        self.setProperty("kony.hero.image", self._media("hero_empty_060.jpg"))
        self._active(101)
        self._get_more(3)
        self.show_home()
        self.is_ready = True
        try:
            self.setFocusId(101) # Immediately show purple focus in the left navigation.
        except Exception:
            pass

    def _sync_hero_selection(self, control_id):
        cards = self.panels.get(control_id) or []
        if not cards:
            return
        try:
            index = self.getControl(control_id).getSelectedPosition()
        except Exception:
            return
        if 0 <= index < len(cards):
            self._hero(cards[index])

    def _navigate_focused(self, control_id):
        """Move content when focus changes, without pressing OK.

        Search and Settings never open a modal just by crossing their menu item.
        """
        if self._nav_busy or not self.is_ready:
            return
        self._nav_busy = True
        try:
            if control_id == 101:
                if self.mode != "home": self.show_home()
            elif control_id in (102, 103, 104):
                kind = NAV[control_id]
                if self.mode != kind: self.show_topic(kind)
            elif control_id == 105:
                if self.mode != "genres": self.show_genres()
            elif control_id == 106:
                if self.mode != "favorites": self.show_library(True)
            elif control_id == 107:
                if self.mode != "history": self.show_library(False)
            elif control_id in (108, 109):
                # Explicit search/settings action only after OK, not on hover.
                if self.active_section != control_id:
                    self._set_rails([], NAV[control_id], control_id)
            # Always switch active marker on the FOCUSED menu button.
            self._active(control_id)
        finally:
            self._nav_busy = False

    def onFocus(self, controlId):
        # Kodi calls this when a control gains focus. The purple marker and
        # section content must switch immediately on remote UP/DOWN.
        if self.last_focus in VISIBLE_RAILS and self.last_focus != controlId:
            self._sync_hero_selection(self.last_focus)
        self.last_focus = controlId
        self.setProperty("kony.focus.id", str(controlId))
        actions = {250: "VÝBĚR: DETAIL", 251: "VÝBĚR: PŘEHRÁT", 252: "VÝBĚR: MŮJ SEZNAM"}
        self.setProperty("kony.focus.action", actions.get(controlId, ""))
        if controlId in NAV:
            self._navigate_focused(controlId)

    def onClick(self, controlId):
        if controlId in NAV:
            if controlId == 108:
                self.show_search()
                if self.panels[500]: self.setFocusId(500)
            elif controlId == 109:
                self.addon.openSettings()
            else:
                self._navigate_focused(controlId)
                self.setFocusId(400 if controlId == 105 else (500 if self.panels[500] else 400))
            return
        if controlId in (270, 271, 272, 273, 210, 211, 212):
            which = {270: "ct", 271: "ct", 272: "prima", 273: "oneplay",
                     210: "ct", 211: "prima", 212: "oneplay"}[controlId]
            self._provider(which)
            return
        if controlId == 250:
            self._details(self.hero)
            return
        if controlId == 251:
            self._play_hero()
            return
        if controlId == 252:
            self._toggle_favorite()
            return
        if controlId == 400:
            pos = self.getControl(400).getSelectedPosition()
            if 0 <= pos < len(self.genres):
                self.show_genre(self.genres[pos]["genre"])
                self.setFocusId(500 if self.panels[500] else 400)
            return
        if controlId in VISIBLE_RAILS:
            pos = self.getControl(controlId).getSelectedPosition()
            cards = self.panels.get(controlId) or []
            if 0 <= pos < len(cards):
                self._hero(cards[pos])
                self._details(cards[pos])

    def onAction(self, action):
        key = action.getId()
        if key in BACK_ACTIONS:
            if self.mode != "home":
                self.show_home()
                self.setFocusId(101)
            else:
                self.close()
            return
        try:
            focus = self.getFocusId()
        except Exception:
            focus = 0
        if focus in VISIBLE_RAILS:
            pos = self.getControl(focus).getSelectedPosition()
            cards = self.panels.get(focus) or []
            if key == 1 and pos <= 0:
                self.setFocusId(self.active_section)
                return
            if key in (4, 104):
                index = VISIBLE_RAILS.index(focus)
                current_rail = self.rail_start + index
                # When the next rail is not yet available, transparently fetch.
                # This also handles a single-row catalogue (focus 500 only).
                more_available = (not self.catalog_end[self.mode] and self.mode not in self.catalog_error) if self.mode in self.catalog else not self.end
                if current_rail >= len(self.rails) - 2 and more_available:
                    self._auto_more(minimum_rails=1)
                if focus == 502:
                    if self.rail_start + len(VISIBLE_RAILS) < len(self.rails):
                        self.rail_start += 1
                        self._render()
                        self.setFocusId(502)
                    return
                next_focus = VISIBLE_RAILS[index + 1]
                if not self.panels.get(next_focus):
                    return
            if key in (3, 103) and focus == 500 and self.rail_start > 0:
                self.rail_start -= 1
                self._render()
                self.setFocusId(500)
                return
        elif focus in NAV and key == 2:
            self.setFocusId(250 if self.hero else 400)
            return


def open_tv_home(addon, root, get_home, get_show, favorites_file, history_file, get_category=None):
    base = addon.getAddonInfo("path")
    dialog = CinemaWindow("KonyStreamCinema.xml", base, "Default", "1080i")
    dialog.addon = addon
    dialog.root = root
    dialog.get_home = get_home
    dialog.get_category = get_category
    dialog.get_show = get_show
    dialog.favorites_file = favorites_file
    dialog.history_file = history_file
    dialog.doModal()
    video, route = dialog.play_url, dialog.route_url
    del dialog
    if video:
        xbmc.executebuiltin("PlayMedia(%s)" % video)
    elif route:
        xbmc.executebuiltin("ActivateWindow(Videos,%s,return)" % route)
    return True
