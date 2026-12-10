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
    def __init__(self, *args, **kwargs):
        self.addon = kwargs.get("addon")
        self.root = kwargs.get("root", "")
        self.get_home = kwargs.get("get_home")
        self.get_show = kwargs.get("get_show")
        self.favorites_file = kwargs.get("favorites_file", "")
        self.history_file = kwargs.get("history_file", "")
        self.rows = []
        self.items = []
        self.row_items = {500: [], 501: []}
        self.section = "Úvodní nabídka"
        self.stage = "home"
        self.hero = None
        self.detail = None
        self.detail_parent = None
        self.navigate_to = None
        self.queue_play = None

    def _media(self, name):
        return os.path.join(self.addon.getAddonInfo("path"), "resources", "media", name)

    def onInit(self):
        self.setProperty("kony.background", self._media("home_bg_051.jpg"))
        self.setProperty("kony.hero.shadow", self._media("hero_shadow_051.png"))
        self.setProperty("kony.card.focus", self._media("tile_focus_051.png"))
        self.setProperty("kony.logo", self._media("logo_kony.png"))
        self.setProperty("kony.focus", self._media("nav_focus.png"))
        self.setProperty("kony.poster.focus", self._media("poster_focus.png"))
        self.setProperty("kony.hero.fade", self._media("hero_fade.png"))
        self.setProperty("kony.hero.image", self._media("placeholder.jpg"))
        self.setProperty("kony.hero.kicker", "KONY STREAM  •  TELEVIZNÍ KATALOG")
        self.setProperty("kony.hero.title", "Vítejte v KONY STREAM")
        self.setProperty("kony.hero.meta", "ČT iVysílání • Kodi")
        self.setProperty("kony.hero.description", "Načítám aktuální nabídku ČT…")
        self.setProperty("kony.hero.action", "▶  Otevřít detail")
        self.setProperty("kony.status", "ŠIPKY: pohyb   •   OK: výběr   •   ZPĚT: návrat")
        self.setProperty("kony.section", "NOVINKY A DOPORUČENÉ")
        self.setProperty("kony.section2", "DALŠÍ Z ČT")
        self.setProperty("kony.counter", "")
        try:
            self.rows = list(self.get_home(0))
        except Exception as exc:
            xbmc.log("[KONY STREAM TV] ČT katalog: " + type(exc).__name__, xbmc.LOGWARNING)
            self.rows = []
        self.show_home()
        try:
            self.setFocusId(500 if self.items else 101)
        except Exception:
            pass

    def _fill_panel(self, control_id, cards):
        """One on-screen Kodi row. Preserve source IDs for native detail routing."""
        cards = list(cards)
        self.row_items[control_id] = cards
        panel = self.getControl(control_id)
        panel.reset()
        entries = []
        fallback = self._media("placeholder.jpg")
        for card in cards:
            item = xbmcgui.ListItem(label=str(card.get("title") or "Bez názvu"), offscreen=True)
            thumb = str(card.get("image") or "")
            if not ct.valid_https(thumb):
                thumb = fallback
            item.setArt({"thumb": thumb, "poster": thumb, "icon": thumb})
            entries.append(item)
        if entries:
            panel.addItems(entries)
            panel.selectItem(0)

    def _draw(self, cards, section, kicker=None, secondary=None, secondary_title="DALŠÍ Z ČT"):
        primary = list(cards)
        others = list(secondary or [])
        self.items = primary + others
        self.section = section
        self.setProperty("kony.section", section)
        self.setProperty("kony.section2", secondary_title if others else "")
        self.setProperty("kony.counter", "%d TITULŮ" % len(self.items))
        self._fill_panel(500, primary)
        self._fill_panel(501, others)
        self.hero = primary[0] if primary else (others[0] if others else None)
        self._hero(self.hero, kicker)

    def _hero(self, card, kicker=None):
        title = card.get("title", "Bez dostupných pořadů") if card else "KONY STREAM"
        image = str(card.get("image") or "") if card else ""
        self.setProperty("kony.hero.title", str(title)[:78])
        self.setProperty("kony.hero.image", image if ct.valid_https(image) else self._media("placeholder.jpg"))
        self.setProperty("kony.hero.kicker", kicker or "ČT iVysílání  •  AKTUÁLNĚ V NABÍDCE")
        self.setProperty("kony.hero.meta", "Katalog ČT   •   Více informací stisknutím OK")
        self.setProperty("kony.hero.description", (
            "Vyberte titul ze spodní nabídky. Jeho detail otevřete tlačítkem OK."
            if card else "Katalog se nepodařilo načíst. Přehrávání a původní nabídka jsou stále dostupné."
        ))
        self.setProperty("kony.hero.action", "▶  Otevřít detail")

    def show_home(self):
        self.stage = "home"
        # Separate genuinely different ČT catalogue selections, never duplicate
        # a tile between the two Netflix-style rows.
        first = unique_cards(self.rows[:1])[:36]
        other = unique_cards(self.rows[1:])[:64]
        first_ids = {str(c.get("id")) for c in first}
        other = [c for c in other if str(c.get("id")) not in first_ids]
        if not first:
            first, other = other[:36], other[36:]
        primary_title = str(self.rows[0].get("title") or "VÝBĚR ČT").upper() if self.rows else "DOPORUČENÉ Z ČT"
        self._draw(first, primary_title,
                   "KONY STREAM  •  ČT iVYSÍLÁNÍ", other,
                   "DALŠÍ POŘADY Z ČT")

    def show_topic(self, topic):
        self.stage = "home"
        groups = filter_rows(self.rows, topic)
        title = {"films": "FILMY", "series": "SERIÁLY", "docs": "DOKUMENTY"}[topic]
        if not groups:
            xbmcgui.Dialog().notification("KONY STREAM", "V aktuální nabídce ČT nejsou výběry: " + title)
        self._draw(unique_cards(groups), title + " • VÝBĚR ČT", "ČT iVysílání  •  TEMATICKÝ VÝBĚR")

    def show_categories(self):
        self.stage = "categories"
        cards = [{"kind": "row", "row_index": i, "title": str(row.get("title") or "Kategorie"),
                  "image": (row.get("items") or [{}])[0].get("image", "")}
                 for i, row in enumerate(self.rows)]
        self._draw(cards, "KATEGORIE ČT", "VÝBĚRY Z AKTUÁLNÍ NABÍDKY ČT")

    def show_favorites(self):
        self.stage = "home"
        cards = [i for i in library.load(self.favorites_file) if ct.valid_id(i.get("id", ""))]
        self._draw(cards, "MŮJ SEZNAM", "VAŠE ULOŽENÉ POŘADY")

    def show_history(self):
        self.stage = "home"
        cards = [i for i in library.load(self.history_file) if ct.valid_id(i.get("id", ""))]
        self._draw(cards, "HISTORIE PŘEHRÁVÁNÍ", "NEDÁVNO OTEVŘENÉ POŘADY")

    def show_search(self):
        text = xbmcgui.Dialog().input("Hledat v aktuální nabídce ČT", type=xbmcgui.INPUT_ALPHANUM).strip()
        if not text:
            return
        self.stage = "home"
        keyword = normalized(text)
        cards = [c for c in unique_cards(self.rows) if keyword in normalized(c.get("title"))]
        self._draw(cards, "VYHLEDÁVÁNÍ: " + text, "VÝSLEDKY V AKTUÁLNÍ NABÍDCE ČT")
        # Full service-wide name, actor, director search is planned for TMDB milestone.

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
        if self.stage == "detail" and self.detail_parent:
            stage, items, section = self.detail_parent
            self.detail = None
            self.stage = stage
            self._draw(items, section)
            self.setFocusId(500)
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

    def onClick(self, controlId):
        if controlId in NAV:
            action = NAV[controlId]
            if action == "home": self.show_home()
            elif action in ("films", "series", "docs"): self.show_topic(action)
            elif action == "categories": self.show_categories()
            elif action == "favorites": self.show_favorites()
            elif action == "history": self.show_history()
            elif action == "search": self.show_search()
            elif action == "settings": self.addon.openSettings()
            try: self.setFocusId(500 if self.items else 101)
            except Exception: pass
        elif controlId == 250:
            if self.stage == "detail": self._start_detail()
            elif self.hero and self.stage != "categories": self.show_detail(self.hero)
        elif controlId in (500, 501):
            sel = self.getControl(controlId).getSelectedPosition()
            choices = self.row_items.get(controlId) or []
            if sel < 0 or sel >= len(choices):
                return
            item = choices[sel]
            if self.stage != "detail":
                self._hero(item)
            if self.stage == "detail": self._detail_action(item)
            elif self.stage == "categories":
                idx = item.get("row_index", -1)
                if idx in range(len(self.rows)):
                    self.stage = "home"
                    self._draw(unique_cards([self.rows[idx]]), str(self.rows[idx].get("title") or "Výběr ČT"))
            elif ct.valid_id(str(item.get("id") or "")):
                self.show_detail(item)

    def onAction(self, action):
        if action.getId() in BACK_ACTIONS:
            self.back()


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
