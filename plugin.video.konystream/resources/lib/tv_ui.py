# -*- coding: utf-8 -*-
"""KONY STREAM TV home screen: a Kodi-native WindowXML dialog.

Uses the existing Kodi plugin for media routes, without a WebView.
Its artwork comes from the user's web design and public ČT catalogue.
"""
import os
import unicodedata
from urllib.parse import urlencode

import xbmc
import xbmcgui
import xbmcvfs

import ct_client as ct
import library

NAV = {101: "home", 102: "films", 103: "series", 104: "docs",
       105: "categories", 106: "favorites", 107: "history", 108: "search", 109: "settings"}
BACK_ACTIONS = (9, 10, 92, 216)
GENRE_KEYWORDS = {
    "films": ("film", "kino", "komedie", "thriller", "drama"),
    "series": ("seriál", "serial", "série", "saga", "epizod"),
    "docs": ("dokument", "reportáž", "cestop", "histor", "přírod", "ved"),
}


def normalized(text):
    v = unicodedata.normalize("NFKD", str(text or ""))
    return "".join(c for c in v if not unicodedata.combining(c)).casefold()


def unique_cards(rows):
    seen, out = set(), []
    for row in rows:
        for item in row.get("items", []):
            value = str(item.get("id", ""))
            if ct.valid_id(value) and value not in seen:
                seen.add(value)
                out.append(dict(item))
    return out


def filter_rows(rows, topic):
    keys = GENRE_KEYWORDS.get(topic, ())
    return [row for row in rows if any(k in normalized(row.get("title")) for k in keys)]


def movie_mode(obj):
    return not ct.is_series(obj)


class KonyWindow(xbmcgui.WindowXMLDialog):
    """Native TV-first discovery, with two vertically pageable cinematic rails.

    HomepageRows is an editorial selection, not the complete CT archive.
    Further 6-row batches can be requested without leaving this window.
    """

    PAGE_STEP = 6
    MAX_OFFSET = 120
    CHUNK = 28
    NAV_LABELS = {101: "DOMŮ", 102: "FILMY", 103: "SERIÁLY", 104: "DOKUMENTY",
                  105: "ŽÁNRY", 106: "MŮJ SEZNAM", 107: "HISTORIE", 108: "HLEDAT",
                  109: "NASTAVENÍ"}
    THEME_NAMES = {"filmy": "FILMY", "serialy": "SERIÁLY", "dokumenty": "DOKUMENTY",
                   "pohadky": "POHÁDKY A DĚTI", "zabava": "KOMEDIE A ZÁBAVA",
                   "krimi": "KRIMI A NAPĚTÍ", "historie": "HISTORIE",
                   "sport": "SPORT", "zpravy": "ZPRÁVY A PUBLICISTIKA",
                   "kultura": "KULTURA A UMĚNÍ", "ostatni": "DALŠÍ VÝBĚRY ČT"}

    def __init__(self, *args, **kwargs):
        self.addon = kwargs.get("addon")
        self.root = kwargs.get("root", "")
        self.get_home = kwargs.get("get_home")
        self.get_show = kwargs.get("get_show")
        self.favorites_file = kwargs.get("favorites_file", "")
        self.history_file = kwargs.get("history_file", "")
        self.rows = []
        self.loaded_signatures = set()
        self.next_offset = 0
        self.catalogue_end = False
        self.rails = []
        self.rail_start = 0
        self.items = []
        self.row_items = {500: [], 501: []}
        self.section = "KATALOG ČT"
        self.stage = "home"
        self.mode = "home"
        self.current_genre = None
        self.nav_current = 101
        self.hero = None
        self.hero_cached = {}
        self.detail = None
        self.detail_parent = None
        self.navigate_to = None
        self.queue_play = None

    def _media(self, name):
        return os.path.join(self.addon.getAddonInfo("path"), "resources", "media", name)

    def _set_nav(self, control_id):
        self.nav_current = control_id
        for key, label in self.NAV_LABELS.items():
            self.setProperty("kony.nav.%d" % key, ("●  " if key == control_id else "") + label)
        self.setProperty("kony.nav.context", self.NAV_LABELS.get(control_id, "KATALOG"))

    def onInit(self):
        for key, asset in (
            ("kony.background", "home_bg_051.jpg"),
            ("kony.hero.shadow", "hero_shadow_052.png"),
            ("kony.card.focus", "tile_focus_052.png"),
            ("kony.logo", "logo_kony.png"),
            ("kony.focus", "nav_focus_052.png"),
            ("kony.poster.focus", "poster_focus.png"),
            ("kony.hero.fade", "hero_fade.png"),
        ):
            self.setProperty(key, self._media(asset))
        self.setProperty("kony.hero.image", self._media("placeholder.jpg"))
        self.setProperty("kony.hero.kicker", "KONY STREAM • ČT iVYSÍLÁNÍ")
        self.setProperty("kony.hero.title", "Výběr pořadů")
        self.setProperty("kony.hero.meta", "FILMY   •   SERIÁLY   •   DOKUMENTY")
        self.setProperty("kony.hero.description", "Procházejte pořady pomocí šipek a tlačítka OK.")
        self.setProperty("kony.hero.action", "OTEVŘÍT DETAIL")
        self.setProperty("kony.row.1", "PRÁVĚ V NABÍDCE")
        self.setProperty("kony.row.2", "DALŠÍ Z ČT")
        self.setProperty("kony.section", "PRÁVĚ V NABÍDCE")
        self.setProperty("kony.section2", "DALŠÍ Z ČT")
        self.setProperty("kony.status", "ŠIPKY  •  OK: DETAIL  •  ↓ DALŠÍ ŘADY")
        self._set_nav(101)
        self._load_more_pages(3)
        self.show_home()
        try:
            self.setFocusId(500 if self.row_items[500] else 101)
        except Exception:
            pass

    def _load_more_pages(self, pages=3):
        """Load genuine successive editorial CT pages, with duplicate detection."""
        loaded = 0
        for _ in range(pages):
            if self.catalogue_end or self.next_offset > self.MAX_OFFSET:
                self.catalogue_end = True
                break
            offset = self.next_offset
            self.next_offset += self.PAGE_STEP
            try:
                batch = list(self.get_home(offset) or [])
            except Exception as exc:
                xbmc.log("[KONY STREAM TV] stránka %s: %s" %
                         (offset, type(exc).__name__), xbmc.LOGWARNING)
                self.next_offset = offset  # enable retry with next click
                break
            if not batch:
                self.catalogue_end = True
                break
            fresh = 0
            for row in batch:
                if not isinstance(row, dict) or not row.get("items"):
                    continue
                signature = (str(row.get("title") or ""),
                             tuple(str(x.get("id")) for x in row.get("items", []) if isinstance(x, dict)))
                if signature not in self.loaded_signatures:
                    self.rows.append(row)
                    self.loaded_signatures.add(signature)
                    fresh += 1
            if fresh == 0:
                self.catalogue_end = True
                break
            loaded += fresh
        return loaded

    def _fill_panel(self, control_id, cards):
        cards = list(cards)
        self.row_items[control_id] = cards
        panel = self.getControl(control_id)
        panel.reset()
        entries = []
        fallback = self._media("placeholder.jpg")
        for card in cards:
            label = str(card.get("title") or "Bez názvu")
            item = xbmcgui.ListItem(label=label, offscreen=True)
            thumb = str(card.get("image") or "")
            if not ct.valid_https(thumb):
                thumb = fallback
            item.setArt({"thumb": thumb, "poster": thumb, "icon": thumb})
            item.setProperty("kind", card.get("kind", "show"))
            entries.append(item)
        if entries:
            panel.addItems(entries)
            panel.selectItem(0)

    @staticmethod
    def _chunks(cards, title, size=28):
        cards = list(cards)
        return [{"title": title if len(cards) <= size else "%s  •  %d–%d" %
                 (title, offset + 1, min(offset + size, len(cards))),
                 "cards": cards[offset:offset + size]} for offset in range(0, len(cards), size)]

    def _set_rails(self, rails, stage="home", mode="home"):
        self.stage, self.mode = stage, mode
        self.rails = [r for r in rails if r.get("cards")]
        self.rail_start = 0
        self.items = [c for r in self.rails for c in r["cards"]]
        self._render_rails()

    def _render_rails(self):
        for index, control_id in enumerate((500, 501)):
            rail_index = self.rail_start + index
            rail = self.rails[rail_index] if rail_index < len(self.rails) else None
            cards = rail["cards"] if rail else []
            self._fill_panel(control_id, cards)
            self.setProperty("kony.row.%d" % (index + 1), rail["title"] if rail else "")
            # Keep original keys for old detail fallback.
            self.setProperty("kony.section" if index == 0 else "kony.section2",
                             rail["title"] if rail else "")
        self.section = self.rails[self.rail_start]["title"] if self.rails else "KATALOG ČT"
        total = len(self.rails)
        upper = min(self.rail_start + 2, total)
        self.setProperty("kony.rail.position", "ŘADY %d–%d / %d" %
                         (self.rail_start + 1, upper, total) if total else "ŽÁDNÉ ŘADY")
        all_cards = unique_cards(self.rows)
        self.setProperty("kony.counter", "%d TITULŮ V NABÍDCE" % len(all_cards))
        self.setProperty("kony.status", "DALŠÍ ŘADY ↓" if upper < total else "NAČÍST DALŠÍ VÝBĚRY →")
        hero = self.row_items[500][0] if self.row_items[500] else (
            self.row_items[501][0] if self.row_items[501] else None)
        self._hero(hero)

    def _hero(self, card, kicker=None, load_details=True):
        self.hero = card
        if card is None:
            self.setProperty("kony.hero.title", "Katalog ČT není dostupný")
            self.setProperty("kony.hero.description", "Zkontrolujte připojení nebo načtěte další výběry.")
            self.setProperty("kony.hero.image", self._media("placeholder.jpg"))
            return
        self.setProperty("kony.hero.title", str(card.get("title") or "Bez názvu")[:49])
        self.setProperty("kony.hero.kicker", kicker or "KONY STREAM   /   ČT iVYSÍLÁNÍ")
        self.setProperty("kony.hero.action", "OTEVŘÍT ŽÁNR" if card.get("kind") == "genre" else "OTEVŘÍT DETAIL")
        self.setProperty("kony.hero.meta", "VÝBĚRY ČT   •   HD PŘEHRÁVÁNÍ")
        desc = "Prohlédněte si tematické výběry ČT." if card.get("kind") == "genre" else "Kliknutím na kartu otevřete podrobný profil pořadu."
        image = str(card.get("image") or "")
        ident = str(card.get("id") or "")
        if ct.valid_id(ident) and (load_details or ident in self.hero_cached):
            if ident not in self.hero_cached:
                try:
                    self.hero_cached[ident] = self.get_show(ident)
                except Exception:
                    self.hero_cached[ident] = {}
            data = self.hero_cached.get(ident) or {}
            d = str(data.get("shortDescription") or "").strip()
            if d:
                desc = d[:140].rsplit(" ", 1)[0] + ("…" if len(d) > 140 else "")
            art = data.get("images") or {}
            hero = art.get("hero") or {}
            if isinstance(hero, dict):
                backdrop = hero.get("desktop") or hero.get("tablet")
                if ct.valid_https(backdrop):
                    image = backdrop
            year = str(data.get("year") or "").strip()
            self.setProperty("kony.hero.meta", ("ČT iVYSÍLÁNÍ" + ("   •   " + year if year else "")))
        self.setProperty("kony.hero.description", desc)
        self.setProperty("kony.hero.image", image if ct.valid_https(image) else self._media("placeholder.jpg"))

    def _topic_groups(self):
        import ct_categories
        return ct_categories.group(self.rows)

    def show_home(self):
        from ct_categories import group
        # First row is an editorial mix; remaining rows are browsable genres.
        first = unique_cards(self.rows[:2])
        rails = [{"title": "PRO TEBE   •   VÝBĚR ČT", "cards": first}] if first else []
        for key, label, rows in group(self.rows):
            if key == "ostatni":
                continue
            cards = unique_cards(rows)
            rails.extend(self._chunks(cards, label.upper() + "   •   VÝBĚR ČT"))
        others = unique_cards([r for r in self.rows if group([r])[0][0] == "ostatni"])
        if others:
            rails.extend(self._chunks(others, "OBJEVUJ DALŠÍ TITULY ČT"))
        self._set_rails(rails, mode="home")

    def _show_genre(self, genre):
        choices = self._topic_groups()
        match = next(((label, rows) for key, label, rows in choices if key == genre), None)
        if not match:
            xbmcgui.Dialog().notification("KONY STREAM", "Výběr není v katalogu ČT k dispozici")
            return
        label, rows = match
        self.current_genre = genre
        self._set_rails(self._chunks(unique_cards(rows), label.upper() + "   •   ČT"),
                        stage="home", mode="genre:" + genre)

    def show_topic(self, topic):
        genre = {"films": "filmy", "series": "serialy", "docs": "dokumenty"}.get(topic, "filmy")
        # Unlike 0.5.1, search multiple real editorial pages, not only offset 0.
        if self.next_offset < 30 and not self.catalogue_end:
            self._load_more_pages(3)
        self._show_genre(genre)

    def show_categories(self):
        if self.next_offset < 30 and not self.catalogue_end:
            self._load_more_pages(3)
        cards = []
        for key, label, rows in self._topic_groups():
            examples = unique_cards(rows)
            if not examples:
                continue
            cards.append({"kind": "genre", "genre": key, "title": label,
                          "image": examples[0].get("image", "")})
        self._set_rails(self._chunks(cards, "ŽÁNRY   •   VYBERTE KATEGORII"),
                        stage="categories", mode="categories")

    def show_favorites(self):
        cards = [i for i in library.load(self.favorites_file) if ct.valid_id(str(i.get("id", "")))]
        self._set_rails(self._chunks(cards, "MŮJ SEZNAM"), mode="favorites")

    def show_history(self):
        cards = [i for i in library.load(self.history_file) if ct.valid_id(str(i.get("id", "")))]
        self._set_rails(self._chunks(cards, "HISTORIE PŘEHRÁVÁNÍ"), mode="history")

    def show_search(self):
        query = xbmcgui.Dialog().input("Hledat v načtených pořadech ČT", type=xbmcgui.INPUT_ALPHANUM).strip()
        if not query:
            return
        keyword = normalized(query)
        cards = [c for c in unique_cards(self.rows) if keyword in normalized(c.get("title"))]
        self._set_rails(self._chunks(cards, "VÝSLEDKY   •   " + query.upper()), mode="search")
        if not cards:
            xbmcgui.Dialog().notification("KONY STREAM", "V načteném výběru nebyl pořad nalezen")

    def _redraw_mode(self):
        mode = self.mode
        if mode == "categories": self.show_categories()
        elif mode.startswith("genre:"): self._show_genre(mode.split(":", 1)[1])
        elif mode == "favorites": self.show_favorites()
        elif mode == "history": self.show_history()
        else: self.show_home()

    def _more(self):
        result = self._load_more_pages(3)
        if not result:
            xbmcgui.Dialog().notification("KONY STREAM", "Další výběry ČT nejsou dostupné")
            return
        self._redraw_mode()
        self.setFocusId(500 if self.row_items[500] else 101)

    def show_detail(self, card):
        """New full-screen detail, cast, seasons and episode cards.

        Keep the proven list-style detail as an emergency fallback if a
        particular Kodi skin/device cannot open the WindowXMLDialog.
        """
        try:
            from details_ui import open_detail
            play = open_detail(self.addon, card, self.get_show, self.favorites_file,
                               os.path.join(os.path.dirname(self.favorites_file), "cache", "tmdb"),
                               home_cards=unique_cards(self.rows))
            if play:
                self.queue_play = self.root + "?" + urlencode(dict(play, action="play"))
                self.close()
            return
        except Exception as exc:
            xbmc.log("[KONY STREAM TV] nové detaily: " + type(exc).__name__, xbmc.LOGWARNING)
            xbmcgui.Dialog().notification("KONY STREAM", "Náhradní zobrazení detailu")
            self._legacy_show_detail(card)

    def _legacy_show_detail(self, card):
        show_id = str(card.get("id") or "")
        if not ct.valid_id(show_id):
            return
        try:
            data = self.get_show(show_id)
        except Exception as exc:
            xbmcgui.Dialog().ok("KONY STREAM", "Detail ČT není dostupný. " + str(exc)[:220])
            return
        self.detail_parent = (self.stage, list(self.items), self.section)
        self.detail = (show_id, data, card)
        self.stage = "detail"
        title = str(data.get("title") or card.get("title") or "Bez názvu")
        imgs = data.get("images") or {}
        hero = ((imgs.get("hero") or {}).get("desktop") or imgs.get("card") or card.get("image") or "")
        self.setProperty("kony.hero.image", hero if ct.valid_https(hero) else self._media("placeholder.jpg"))
        self.setProperty("kony.hero.title", title[:78])
        year = str(data.get("year") or "")
        typ = "Seriál" if ct.is_series(data) else "Film / pořad"
        genres = ", ".join(str(a.get("title") or "") for a in (data.get("flatGenres") or []) if isinstance(a, dict))
        self.setProperty("kony.hero.kicker", "ČT iVysílání  •  DETAIL POŘADU")
        self.setProperty("kony.hero.meta", "  •  ".join(p for p in (typ, year, genres[:64]) if p))
        self.setProperty("kony.hero.description", str(data.get("shortDescription") or "Bez popisu.")[:440])
        self.setProperty("kony.hero.action", "▶  Řady a epizody" if ct.is_series(data) else "▶  Přehrát pořad")
        self.setProperty("kony.section", "ŘADY / SOUVISEJÍCÍ AKCE")
        seasons = ct.seasons(data) if ct.is_series(data) else []
        options = ([{"kind": "season", "title": str(g.get("title") or "Epizody"),
                     "season": str(g.get("id") or ""), "image": hero} for g in seasons]
                   if seasons else [{"kind": "play", "title": "▶ Přehrát pořad", "image": hero}])
        options.append({"kind": "favorite", "title": "★ Přidat / odebrat oblíbené", "image": hero})
        options.append({"kind": "back", "title": "← Zpět do katalogu", "image": self._media("placeholder.jpg")})
        self.items = options
        panel = self.getControl(500)
        panel.reset()
        self.row_items[501] = []
        self.getControl(501).reset()
        self.setProperty("kony.section2", "")
        objects = []
        for item in options:
            li = xbmcgui.ListItem(label=item["title"], offscreen=True)
            thumb = item.get("image") or ""
            li.setArt({"thumb": thumb if ct.valid_https(thumb) else self._media("placeholder.jpg")})
            objects.append(li)
        panel.addItems(objects)
        panel.selectItem(0)
        self.row_items[500] = list(options)
        self.setProperty("kony.counter", "%d akcí" % len(options))
        self.setFocusId(250)

    def back(self):
        if self.stage == "detail":
            self.detail = None
            self._redraw_mode()
            self.setFocusId(500 if self.row_items[500] else 101)
        elif self.mode.startswith("genre:") and self.nav_current == 105:
            self.show_categories()
            self.setFocusId(500 if self.row_items[500] else 105)
        elif self.mode != "home":
            self._set_nav(101)
            self.show_home()
            self.setFocusId(500 if self.row_items[500] else 101)
        else:
            self.close()

    def _go_route(self, action, **kwargs):
        params = dict(kwargs, action=action)
        url = self.root + "?" + urlencode(params)
        self.navigate_to = url
        self.close()

    def _play_route(self, idec, title, image="", show_id=""):
        if not ct.valid_id(idec):
            xbmcgui.Dialog().ok("KONY STREAM", "Tento pořad momentálně nemá dostupný přehrávací identifikátor.")
            return
        self.queue_play = self.root + "?" + urlencode({"action": "play", "id": show_id,
                                                        "idec": idec, "title": title, "poster": image})
        self.close()

    def _detail_action(self, card):
        if not self.detail:
            return
        show_id, data, basic = self.detail
        kind = card.get("kind")
        if kind == "back":
            self.back()
        elif kind == "favorite":
            import xbmcplugin
            self._go_route("favorite_toggle", id=show_id, title=data.get("title") or "", image=basic.get("image") or "")
        elif kind == "season":
            self._go_route("episodes", id=show_id, season=card.get("season", ""))
        elif kind == "play":
            self._start_detail()

    def _start_detail(self):
        if not self.detail:
            if self.hero:
                self.show_detail(self.hero)
            return
        show_id, data, basic = self.detail
        if ct.is_series(data):
            self._go_route("seasons", id=show_id)
            return
        idec = ct.playable_movie(data)
        if idec:
            self._play_route(idec, str(data.get("title") or "Pořad"), basic.get("image", ""), show_id)
        else:
            xbmcgui.Dialog().notification("KONY STREAM", "Pořad nyní nemá dostupné video")

    def _scroll_rails(self, amount, target):
        newer = self.rail_start + amount
        if newer < 0 or newer >= len(self.rails):
            return False
        self.rail_start = newer
        self._render_rails()
        self.setFocusId(target)
        return True

    def onClick(self, controlId):
        if controlId in NAV:
            self._set_nav(controlId)
            action = NAV[controlId]
            if action == "home": self.show_home()
            elif action in ("films", "series", "docs"): self.show_topic(action)
            elif action == "categories": self.show_categories()
            elif action == "favorites": self.show_favorites()
            elif action == "history": self.show_history()
            elif action == "search": self.show_search()
            elif action == "settings": self.addon.openSettings()
            # Keep the menu clearly marked even after switching sections.
            if action != "settings":
                try: self.setFocusId(500 if self.row_items[500] else controlId)
                except Exception: pass
            return
        if controlId == 260:
            self._more()
            return
        if controlId == 250:
            if self.stage == "detail": self._start_detail()
            elif self.hero and self.hero.get("kind") == "genre": self._show_genre(self.hero.get("genre"))
            elif self.hero: self.show_detail(self.hero)
            return
        if controlId in (500, 501):
            pos = self.getControl(controlId).getSelectedPosition()
            cards = self.row_items.get(controlId) or []
            if pos < 0 or pos >= len(cards):
                return
            item = cards[pos]
            if self.stage == "detail":
                self._detail_action(item)
            elif self.stage == "categories" or item.get("kind") == "genre":
                self._show_genre(item.get("genre"))
                self.setFocusId(500)
            elif ct.valid_id(str(item.get("id") or "")):
                self.show_detail(item)

    def onAction(self, action):
        key = action.getId()
        if key in BACK_ACTIONS:
            self.back()
            return
        try:
            focus = self.getFocusId()
        except Exception:
            focus = 0
        # Kodi remote control: travel up/down through ALL thematic rails,
        # while two are drawn at any given instant to avoid clipping.
        if key in (4, 104) and focus == 501:
            if self._scroll_rails(+1, 501):
                return
        if key in (3, 103) and focus == 500 and self.rail_start:
            if self._scroll_rails(-1, 500):
                return
        if key in (1, 2) and focus in (500, 501):
            cards = self.row_items.get(focus) or []
            pos = self.getControl(focus).getSelectedPosition()
            next_pos = pos + (1 if key == 2 else -1)
            if 0 <= next_pos < len(cards):
                self._hero(cards[next_pos], load_details=False)


def open_tv_home(addon, root, get_home, get_show, favorites_file, history_file):
    """Show native Kodi window and return after it closes.

    Fallback to the old list is managed by plugin.py.  No local passwords or
    user data are changed; action URLs use the original playback handlers.
    """
    base = addon.getAddonInfo("path")
    # Pass only the four documented WindowXMLDialog constructor arguments.
    # Custom attributes are assigned separately for broad Kodi compatibility.
    dialog = KonyWindow("KonyStreamHome.xml", base, "Default", "1080i")
    dialog.addon = addon
    dialog.root = root
    dialog.get_home = get_home
    dialog.get_show = get_show
    dialog.favorites_file = favorites_file
    dialog.history_file = history_file
    dialog.doModal()
    route, play = dialog.navigate_to, dialog.queue_play
    del dialog
    if play:
        xbmc.executebuiltin("PlayMedia(%s)" % play)
    elif route:
        xbmc.executebuiltin("ActivateWindow(Videos,%s,return)" % route)
    return True
