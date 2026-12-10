# -*- coding: utf-8 -*-
"""Kodi user interface and playback actions for KONY STREAM."""
import os
import datetime
import re
import sys
import unicodedata
from urllib.parse import parse_qs, urlencode

import xbmc
import xbmcaddon
import xbmcgui
import xbmcplugin
import xbmcvfs

import ct_client as ct
import ct_categories
import catalog_search
import library
import version_ui
from cache import cached

ADDON_ID = "plugin.video.konystream"
ADDON = xbmcaddon.Addon(id=ADDON_ID)
DIALOG = xbmcgui.Dialog()


def tr(key):
    return ADDON.getLocalizedString(key)


def folder_path():
    path = xbmcvfs.translatePath(ADDON.getAddonInfo("profile"))
    os.makedirs(path, exist_ok=True)
    return path


def fav_path():
    return os.path.join(folder_path(), "favorites.json")


def history_path():
    return os.path.join(folder_path(), "history.json")


def cached_home(offset):
    return cached(os.path.join(folder_path(), "cache"), "ct-home-%d" % offset, 600, ct.home, offset)


def cached_category(kind, offset):
    return cached(os.path.join(folder_path(), "cache"),
                  "ct-category-%s-%d" % (kind, offset), 1200,
                  ct.category, kind, offset)

def cached_show(show_id):
    return cached(os.path.join(folder_path(), "cache"), "ct-show-%s" % show_id, 600, ct.show, show_id)


def art_path(name):
    return os.path.join(ADDON.getAddonInfo("path"), "resources", name)


def href(action, **kwargs):
    args = {"action": action}
    for key, value in kwargs.items():
        if value is not None:
            args[key] = str(value)
    return ROOT + "?" + urlencode(args)


def title_normalized(value):
    lowered = unicodedata.normalize("NFKD", str(value or ""))
    return "".join(c for c in lowered if not unicodedata.combining(c)).casefold()


def video_item(label, plot="", poster="", fanart="", path="", playable=False, mediatype="tvshow"):
    li = xbmcgui.ListItem(label=label, path=path, offscreen=True)
    try:
        tag = li.getVideoInfoTag()
        tag.setTitle(label)
        tag.setPlot(plot or "")
        tag.setMediaType(mediatype)
    except (AttributeError, TypeError):
        li.setInfo("video", {"title": label, "plot": plot or ""})
    li.setArt({
        "thumb": poster or art_path("icon.png"),
        "poster": poster or art_path("icon.png"),
        "fanart": fanart or art_path("fanart.jpg"),
        "icon": poster or art_path("icon.png"),
    })
    if playable:
        li.setProperty("IsPlayable", "true")
    return li


def add(label, action, isfolder=True, plot="", poster="", fanart="", playable=False, context=None, **kwargs):
    if action == "play" and poster:
        kwargs["poster"] = poster
    path = href(action, **kwargs)
    li = video_item(label, plot=plot, poster=poster, fanart=fanart, path=path,
                    playable=playable, mediatype="episode" if playable else "tvshow")
    if context:
        li.addContextMenuItems(context)
    xbmcplugin.addDirectoryItem(HANDLE, path, li, isFolder=isfolder)


def finish(content="videos"):
    xbmcplugin.setPluginCategory(HANDLE, "KONY STREAM")
    xbmcplugin.setContent(HANDLE, content)
    xbmcplugin.endOfDirectory(HANDLE, succeeded=True, cacheToDisc=False)


def info(message):
    DIALOG.ok("KONY STREAM", message)


def diagnostic_path():
    return os.path.join(folder_path(), "last_ct_diagnostic.txt")


def log_event(stage, message):
    """Write sanitized diagnostics without full URLs, session IDs or credentials."""
    clean = re.sub(r"https?://\S+", "[URL]", str(message))
    clean = re.sub(r"(?i)(token|password|cookie|secret|authorization)\s*[:=]\s*\S+", r"\1=[SKRYTO]", clean)
    line = "%s | %s | %s" % (datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), stage, clean[:360])
    xbmc.log("[KONY STREAM] " + line, xbmc.LOGINFO)
    try:
        with open(diagnostic_path(), "a", encoding="utf-8") as file:
            file.write(line + "\n")
    except OSError:
        pass


def error(exc):
    msg = str(exc) or "Neznámá chyba"
    log_event("CHYBA " + type(exc).__name__, msg)
    DIALOG.ok("KONY STREAM – problém", msg)


def root():
    """TV-first Kodi window, with complete original list as safe fallback."""
    enabled = True
    try:
        enabled = ADDON.getSetting("tv_ui").lower() != "false"
    except (AttributeError, TypeError):
        pass
    if enabled:
        try:
            from tv_cinema import open_tv_home
            open_tv_home(ADDON, ROOT, cached_home, cached_show, fav_path(), history_path(), get_category=cached_category)
        except Exception as exc:
            log_event("TV GUI", "TV rozhraní selhalo: " + type(exc).__name__)
            DIALOG.notification("KONY STREAM", "Televizní zobrazení selhalo – otevřeno klasické menu.")
    legacy_root()


def legacy_root():
    add("[B]ČT iVysílání – aktuální nabídka[/B]", "ct_home", plot="Nativní katalog ČT")
    add("[B]ČT – tematické kategorie (aktuální nabídka)[/B]", "ct_categories",
        plot="Výběry ČT rozdělené podle tématu jejich původních řádků; nejde o celý archiv.")
    add("Hledat v katalogu ČT", "search", plot="Hledá v katalogu filmů, seriálů a dokumentů ČT")
    add("[B]TEST: Přehrávač Kodi (nezávislé video)[/B]", "player_test", isfolder=False, playable=True, plot="Veřejný testovací HLS stream od Mux; nevyžaduje ČT")
    add("[B]Diagnostika ČT / přehrávání[/B]", "diagnostics", plot="Ověření dostupnosti katalogu ČT a Kodi InputStream Adaptive")
    add("Moje oblíbené", "favorites")
    add("Historie přehrávání", "history")
    add("Oneplay – připravujeme", "soon", service="Oneplay")
    add("Prima+ – připravujeme", "soon", service="Prima+")
    add("Přihlašovací údaje a nastavení", "settings")
    add("Podpořit vývoj / napsat zprávu", "support")
    add("Zkontrolovat aktualizace", "check_updates")
    add("Novinky této verze", "changelog")
    add("O doplňku", "about")
    finish()


def ct_home(offset=0):
    rows = cached_home(offset)
    if not rows:
        info("ČT momentálně nenabízí žádné položky.")
    for pos, row in enumerate(rows):
        add("[B]%s[/B]" % row["title"], "ct_row", offset=offset, index=pos,
            plot="Kategorie nabídky ČT")
    if len(rows) >= 1 and offset < 36:
        add("Další kategorie ČT ›", "ct_home", offset=offset + 6)
    finish()


def ct_category_groups():
    """Short cached snapshot; avoid N per-show API calls and slow TV navigation."""
    rows = []
    for offset in (0, 6, 12, 18):
        rows.extend(cached_home(offset))
    return ct_categories.group(rows)


def ct_categories_menu():
    categories = ct_category_groups()
    if not categories:
        info("ČT právě nenabízí tematické výběry.")
    for key, label, groups in categories:
        count = sum(len(row.get("items", [])) for row in groups)
        add("%s  (%d pořadů)" % (label, count), "ct_category", category=key,
            plot="Tematické výběry z aktuální nabídky České televize")
    add("[I]Poznámka: nejde o kompletní žánrový archiv ČT[/I]", "ct_category_info")
    finish("tvshows")


def ct_category(key):
    categories = ct_category_groups()
    matched = next((groups for group_id, _, groups in categories if group_id == key), None)
    if matched is None:
        raise ct.CTError("Kategorie nebyla nalezena.")
    for row in matched:
        # Preserve provider row structure and artworks; duplicate programme IDs
        # are hidden only within this category.
        add("[B]%s[/B]" % row.get("title", "Výběr ČT"), "ct_row_title", title=row.get("title", ""))
    finish("tvshows")


def ct_row_title(title):
    if not title or len(title) > 250:
        raise ct.CTError("Neplatný výběr ČT.")
    groups = ct_category_groups()
    matching = [r for _, _, section in groups for r in section if r.get("title") == title]
    seen = set()
    for row in matching:
        for card in row["items"]:
            if card["id"] not in seen:
                add_show(card)
                seen.add(card["id"])
    finish("tvshows")


def add_show(card):
    show_id = card["id"]
    title = card["title"]
    poster = card.get("image", "")
    context = [("Přidat / odebrat oblíbené", "RunPlugin(%s)" % href(
        "favorite_toggle", id=show_id, title=title, image=poster))]
    add(title, "show", id=show_id, poster=poster, context=context)


def ct_row(offset, index):
    rows = cached_home(offset)
    if index < 0 or index >= len(rows):
        raise ct.CTError("Kategorie nebyla nalezena.")
    for card in rows[index]["items"]:
        add_show(card)
    finish("tvshows")


def show(show_id):
    # Native detail is also available when navigating from a classic Kodi list.
    if ADDON.getSetting("tv_ui").lower() != "false":
        try:
            from details_ui import open_detail
            obj = cached_show(show_id)
            img = obj.get("images") or {}
            card = {"id": show_id, "title": obj.get("title") or "Pořad", "image": img.get("card") or ""}
            play = open_detail(ADDON, card, cached_show, fav_path(),
                               os.path.join(folder_path(), "cache", "tmdb"))
            if play:
                xbmc.executebuiltin("PlayMedia(%s)" % href("play", **play))
            finish()
            return
        except Exception as exc:
            log_event("TV DETAIL", "Náhradní seznam: " + type(exc).__name__)
    obj = cached_show(show_id)
    title = str(obj.get("title") or "Bez názvu")
    img = obj.get("images") or {}
    poster = img.get("card") or ""
    hero = (img.get("hero") or {}).get("desktop") or poster
    desc = str(obj.get("shortDescription") or "")
    if ct.is_series(obj):
        add("[B]Řady a epizody[/B]", "seasons", id=show_id, poster=poster, fanart=hero, plot=desc)
        for group in ct.seasons(obj):
            add(str(group.get("title") or "Epizody"), "episodes", id=show_id,
                season=str(group.get("id", "")), poster=poster, fanart=hero, plot=desc)
    else:
        idec = ct.playable_movie(obj)
        if idec:
            add("[B]▶ Přehrát: %s[/B]" % title, "play", isfolder=False, playable=True,
                id=show_id, idec=idec, title=title, poster=poster,
                plot=desc, fanart=hero)
            add("▶ Přehrát (vyzkoušet nejprve DASH)", "play", isfolder=False, playable=True,
                id=show_id, idec=idec, title=title, poster=poster,
                mode="dash", plot=desc, fanart=hero)
        else:
            add("Momentálně nedostupné", "unavailable", plot="Poskytovatel nenabízí přehrání.")
    add("Přidat / odebrat oblíbené", "favorite_toggle", id=show_id, title=title, image=poster)
    finish("tvshows" if ct.is_series(obj) else "movies")


def seasons(show_id):
    obj = cached_show(show_id)
    for group in ct.seasons(obj):
        add(str(group.get("title") or "Epizody"), "episodes", id=show_id,
            season=str(group.get("id") or ""))
    finish("seasons")


def episodes(show_id, season_id="", offset=0):
    obj = cached_show(show_id)
    page = ct.episodes(obj, season_id, offset)
    img = obj.get("images") or {}
    hero = (img.get("hero") or {}).get("desktop") or ""
    for ep in page["items"]:
        idec = ct.playable_episode(ep)
        ep_title = str(ep.get("title") or "Epizoda")
        plot = str(ep.get("description") or "")
        ep_img = (ep.get("images") or {}).get("card") or ""
        if idec:
            add("▶ " + ep_title, "play", isfolder=False, playable=True,
                id=show_id, idec=idec, title="%s – %s" % (obj.get("title") or "", ep_title),
                poster=ep_img, fanart=hero, plot=plot)
        else:
            add("[COLOR grey]%s (nedostupné)[/COLOR]" % ep_title, "unavailable", plot=plot, poster=ep_img)
    if offset + 20 < page["total"]:
        add("Další epizody ›", "episodes", id=show_id, season=season_id, offset=offset + 20)
    finish("episodes")


def search():
    word = DIALOG.input("Hledat v katalogu ČT", type=xbmcgui.INPUT_ALPHANUM).strip()
    if not word:
        return finish()
    # The backend uses the same cached and paginated category pages as TV mode.
    local = []
    try:
        for row in cached_home(0):
            local.extend(row.get("items", []))
    except Exception:
        pass
    hits, problems = catalog_search.find_titles(word, cached_category, local)
    if not hits:
        info("Vyhledávání nebylo dokončeno pro všechny kategorie ČT." if problems else
             "Nenalezeno. Vyhledávání pokrývá začátky názvů filmů, seriálů a dokumentů ČT.")
    elif problems:
        info("Část katalogu ČT nebyla dostupná; zobrazuji nalezené výsledky.")
    for card in hits:
        add_show(card)
    finish("tvshows")


def favorites():
    for item in library.load(fav_path()):
        if ct.valid_id(item.get("id")):
            add_show(item)
    finish("tvshows")


def history():
    for item in library.load(history_path()):
        if ct.valid_id(item.get("id")) and ct.valid_id(item.get("idec")):
            add("▶ " + item.get("title", "Video"), "play", isfolder=False, playable=True,
                id=item["id"], idec=item["idec"], title=item.get("title", ""),
                poster=item.get("image", ""))
    finish("videos")


def favorite_toggle(show_id, title, image):
    if not ct.valid_id(show_id):
        raise ct.CTError("Neplatné ID pořadu.")
    changed = library.toggle_favorite(fav_path(), {"id": show_id, "title": title[:200],
                                                      "image": image if ct.valid_https(image) else ""})
    DIALOG.notification("KONY STREAM", "Přidáno do oblíbených" if changed else "Odebráno z oblíbených")
    xbmc.executebuiltin("Container.Refresh")


def _kodi_major():
    """Kodi 20 needs a manifest_type property; Kodi 22 removed it."""
    try:
        raw = str(xbmc.getInfoLabel("System.BuildVersion"))
        match = re.match(r"^\s*(\d+)", raw)
        return int(match.group(1)) if match else 20
    except (AttributeError, TypeError, ValueError):
        # Conservative fallback for old Kodi installations.
        return 20


def _configure_adaptive(li, kind):
    """Apply InputStream Adaptive properties compatible with Kodi 20-22."""
    major = _kodi_major()
    li.setProperty("inputstream", "inputstream.adaptive")
    # Critical compatibility fix: Kodi 20 (Nexus) requires this property,
    # even with a correctly set MIME type. Kodi 21 deprecates it; Kodi 22
    # removes it and automatically detects the manifest type.
    if major <= 20:
        li.setProperty("inputstream.adaptive.manifest_type", "mpd" if kind == "dash" else "hls")
    headers = urlencode({
        "User-Agent": ct.USER_AGENT,
        "Referer": "https://www.ceskatelevize.cz/ivysilani/",
    })
    # Kodi 20 / 21 understand both dedicated header settings. Kodi 22+
    # additionally supports the unified common_headers setting.
    li.setProperty("inputstream.adaptive.manifest_headers", headers)
    li.setProperty("inputstream.adaptive.stream_headers", headers)
    if major >= 22:
        li.setProperty("inputstream.adaptive.common_headers", headers)
    log_event("ČT ADAPTIVE", "Kodi %s, manifest %s; URL a tokeny se nezapisují" % (major, kind))


def playback(idec, show_id, title, image, mode="hls"):
    if not ct.valid_id(idec) or not ct.valid_id(show_id):
        raise ct.CTError("Neplatné ID pro přehrávání.")
    # HLS or DASH can be selected in Kodi settings. A route with mode=dash
    # remains an explicit override for controlled A/B playback tests.
    if mode == "hls":
        try:
            if ADDON.getSetting("ct_prefer_dash").lower() == "true":
                mode = "dash"
        except (AttributeError, TypeError):
            pass
    log_event("ČT PLAY", "Přehrávání: preferovaný protokol " + mode)
    video = ct.stream(idec, preferred=mode)
    url = video["url"]
    kind = video["kind"]
    log_event("ČT STREAM", "ČT poskytla " + kind.upper() + " na " + (url.split("/")[2] if "/" in url else "neznámém hostu"))
    li = xbmcgui.ListItem(label=title, path=url)
    li.setProperty("IsPlayable", "true")
    li.setContentLookup(False)
    if kind == "dash":
        li.setMimeType("application/dash+xml")
        _configure_adaptive(li, "dash")
        try:
            if not xbmc.getCondVisibility("System.HasAddon(inputstream.adaptive)"):
                log_event("DASH CHYBA", "Chybí InputStream Adaptive")
                info("Pro MPEG-DASH povolte InputStream Adaptive v Kodi: Doplňky > Moje doplňky > VideoPlayer InputStream.")
                xbmcplugin.setResolvedUrl(HANDLE, False, xbmcgui.ListItem())
                return
        except AttributeError:
            pass
    elif kind == "hls":
        li.setMimeType("application/vnd.apple.mpegurl")
        # Kodi's default path uses FFmpeg for HLS. Alternative route through
        # InputStream Adaptive can improve segment handling for certain
        # providers/platforms; the Kodi setting makes this an A/B test.
        use_adaptive = False
        try:
            use_adaptive = ADDON.getSetting("ct_hls_adaptive").lower() != "false"
        except (AttributeError, TypeError):
            use_adaptive = True
        available = False
        try:
            available = bool(xbmc.getCondVisibility("System.HasAddon(inputstream.adaptive)"))
        except (AttributeError, TypeError):
            pass
        if use_adaptive and available:
            _configure_adaptive(li, "hls")
            log_event("ČT HLS", "Přehrávač InputStream Adaptive")
        else:
            log_event("ČT HLS", "Přehrávač vestavěný FFmpeg" +
                      (" – InputStream Adaptive není dostupný" if use_adaptive else " – vybráno v nastavení"))
    if video.get("subtitles"):
        li.setSubtitles([t["url"] for t in video["subtitles"]])
    try:
        li.getVideoInfoTag().setTitle(title)
    except (AttributeError, TypeError):
        li.setInfo("video", {"title": title})
    xbmcplugin.setResolvedUrl(HANDLE, True, li)
    # Record only that a playback URL was handed to Kodi, not a confirmed watch.
    # This is not a guarantee of success (Kodi player may reject the manifest).
    library.record_playback(history_path(), {
        "id": show_id, "idec": idec, "title": title[:250],
        "image": image if ct.valid_https(image) else "",
    })


def show_support():
    choice = DIALOG.select("KONY STREAM – Podpořit vývoj", [
        "Dobrovolný příspěvek PaysafeCard (16místný PIN)",
        "Napsat zprávu vývojáři",
        "Kontakt na vývojáře",
    ])
    if choice == -1:
        return
    if choice == 2:
        info("Kontakt pro příspěvky a zprávy: akv7v@seznam.cz")
        return
    import support_client
    if choice == 0:
        info("Příspěvek je vždy dobrovolný. Aktualizace a používání doplňku jsou zdarma. "
             "PIN PaysafeCard má hodnotu hotovosti. Po odeslání bude předán autorovi e-mailem a odeslání nelze vzít zpět.")
        raw = DIALOG.input("Sem vlozte PIN", type=xbmcgui.INPUT_ALPHANUM,
                           option=xbmcgui.ALPHANUM_HIDE_INPUT)
        if not raw:
            return
        try:
            pin = support_client.clean_pin(raw)
        except support_client.SupportError as exc:
            info(str(exc))
            return
        if not DIALOG.yesno(
                "Potvrdit dobrovolný příspěvek?",
                "Zadaný PIN má peněžní hodnotu. Bude odeslán na akv7v@seznam.cz. "
                "Odeslání nelze vrátit. Přispění není vyžadováno k používání doplňku.",
                nolabel="Zrušit", yeslabel="Odeslat dobrovolně"):
            return
        try:
            support_client.submit("pin", pin)
            info("PIN byl předán serveru k e-mailovému doručení. Děkujeme za dobrovolnou podporu!")
        except support_client.SupportError as exc:
            info(str(exc))
        return
    message = DIALOG.input("Vaše zpráva (nepovinná podpora)",
                           type=xbmcgui.INPUT_ALPHANUM).strip()
    if not message:
        return
    if not DIALOG.yesno("Odeslat zprávu?", "Odeslat vaši zprávu na akv7v@seznam.cz?",
                        nolabel="Zrušit", yeslabel="Odeslat"):
        return
    try:
        support_client.submit("message", message)
        info("Zpráva byla předána k doručení. Děkujeme!")
    except support_client.SupportError as exc:
        info(str(exc))


def player_test():
    """Public, non-CT HLS fixture, used to isolate Kodi playback from CT API."""
    url = "https://test-streams.mux.dev/x36xhzz/x36xhzz.m3u8"
    log_event("TEST", "Spouštím veřejný HLS test přehrávače")
    li = xbmcgui.ListItem(label="KONY – test přehrávače (Big Buck Bunny)", path=url)
    li.setMimeType("application/vnd.apple.mpegurl")
    li.setProperty("IsPlayable", "true")
    li.setContentLookup(False)
    xbmcplugin.setResolvedUrl(HANDLE, True, li)


def diagnostics():
    kodi_ver = xbmc.getInfoLabel("System.BuildVersion") if hasattr(xbmc, "getInfoLabel") else "nezjištěno"
    adaptive = bool(xbmc.getCondVisibility("System.HasAddon(inputstream.adaptive)"))
    messages = [
        "KONY STREAM 0.5.1",
        "Kodi: %s" % kodi_ver,
        "InputStream Adaptive: %s" % ("Nainstalován" if adaptive else "Chybí / je zakázán"),
        "Test veřejného HLS videa najdete v hlavním menu.",
        "Zkouším načíst 1. stránku katalogu ČT…",
    ]
    try:
        rows = ct.home(0)
        messages.append("ČT GraphQL: OK, kategorií: %d" % len(rows))
        log_event("DIAG API", "ČT katalog dostupný, řádků %d" % len(rows))
    except Exception as exc:
        messages.append("ČT GraphQL: CHYBA – " + str(exc))
        log_event("DIAG API", str(exc))
    messages.append("Diagnostika: " + diagnostic_path())
    DIALOG.textviewer("KONY STREAM – diagnostika", "\n".join(messages))
    finish()


def about():
    DIALOG.textviewer("KONY STREAM 0.6.5", (
        "KONY STREAM – testovací video doplněk pro Kodi 19+.\n\n"
        "Funkční části: ČT katalog, detail pořadů, sezóny, epizody, oblíbené, "
        "historie a pokus o přehrání podporovaných nechráněných manifestů.\n\n"
        "Nové: televizní detail filmu/seriálu, grafické sezóny/epizody a volitelné TMDB obsazení s filmografií.\n"
        "Vyhledávání: katalog ČT podle začátku názvu, doplněný o již načtené tituly.\n"
        "Oneplay/Prima+: připravené přihlašovací položky, nikoliv funkční integrace.\n"
        "ČT může měnit API, přístup či regionální podmínky.\n\n"
        "Aktualizace: vždy zdarma, stará verze je podporována 14 dní od vydání nové.\n"
        "Fotografie a obsazení: TMDB po vložení vlastního API klíče.\n"
        "This product uses the TMDB API but is not endorsed or certified by TMDB.\n"
        "Zdroj: https://www.themoviedb.org\n"
    ))


def run(argv):
    global ROOT, HANDLE
    ROOT = argv[0]
    HANDLE = int(argv[1])
    params = {k: v[0] for k, v in parse_qs(argv[2].lstrip("?"), keep_blank_values=True).items()}
    action = params.get("action", "root")
    try:
        # Every app entry checks update policy. Only our own menu needs a check.
        profile = folder_path()
        version_ui.show_changelog_if_new(ADDON, profile, DIALOG)
        if not version_ui.check_version(ADDON, profile, DIALOG):
            if action in ("play", "player_test"):
                xbmcplugin.setResolvedUrl(HANDLE, False, xbmcgui.ListItem())
            else:
                xbmcplugin.endOfDirectory(HANDLE, succeeded=False, cacheToDisc=False)
            return
        if action == "root":
            root()
        elif action == "ct_categories":
            ct_categories_menu()
        elif action == "ct_category":
            ct_category(params.get("category", ""))
        elif action == "ct_row_title":
            ct_row_title(params.get("title", ""))
        elif action == "ct_category_info":
            info("Tematické skupiny jsou sestavené z aktuálních výběrů ČT, nikoli z úplného archivu. Plný žánrový katalog doplníme později.")
            finish()
        elif action == "ct_home":
            ct_home(int(params.get("offset", "0")))
        elif action == "ct_row":
            ct_row(int(params.get("offset", "0")), int(params.get("index", "0")))
        elif action == "show":
            show(params.get("id", ""))
        elif action == "seasons":
            seasons(params.get("id", ""))
        elif action == "episodes":
            episodes(params.get("id", ""), params.get("season", ""), int(params.get("offset", "0")))
        elif action == "search":
            search()
        elif action == "player_test":
            player_test()
        elif action == "diagnostics":
            diagnostics()
        elif action == "favorites":
            favorites()
        elif action == "history":
            history()
        elif action == "favorite_toggle":
            favorite_toggle(params.get("id", ""), params.get("title", ""), params.get("image", ""))
        elif action == "play":
            playback(params.get("idec", ""), params.get("id", ""),
                     params.get("title", "Video"), params.get("poster", ""), params.get("mode", "hls"))
        elif action == "settings":
            ADDON.openSettings()
            finish()
        elif action == "support":
            show_support()
            finish()
        elif action == "check_updates":
            version_ui.check_version(ADDON, profile, DIALOG, force=True)
            DIALOG.notification("KONY STREAM", "Kontrola aktualizací dokončena")
            finish()
        elif action == "changelog":
            with open(os.path.join(ADDON.getAddonInfo("path"), "resources", "CHANGELOG.txt"), encoding="utf-8") as fp:
                DIALOG.textviewer("KONY STREAM – novinky", fp.read(7000))
            finish()
        elif action == "about":
            about()
            finish()
        elif action == "soon":
            info("Služba %s se připravuje. Přihlašovací údaje lze zadat v nastavení, zatím se nepoužívají." % params.get("service", ""))
            finish()
        else:
            info("Tato funkce ještě není dostupná.")
            finish()
    except (ct.CTError, ValueError) as exc:
        error(exc)
        xbmcplugin.endOfDirectory(HANDLE, succeeded=False, cacheToDisc=False)
    except Exception as exc:
        error(exc)
        xbmcplugin.endOfDirectory(HANDLE, succeeded=False, cacheToDisc=False)
