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
import library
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
    add("[B]ČT iVysílání – aktuální nabídka[/B]", "ct_home", plot="Nativní katalog ČT")
    add("Hledat v načtené nabídce", "search", plot="Hledá v úvodních řádcích katalogu ČT")
    add("[B]TEST: Přehrávač Kodi (nezávislé video)[/B]", "player_test", isfolder=False, playable=True, plot="Veřejný testovací HLS stream od Mux; nevyžaduje ČT")
    add("[B]Diagnostika ČT / přehrávání[/B]", "diagnostics", plot="Ověření dostupnosti katalogu ČT a Kodi InputStream Adaptive")
    add("Moje oblíbené", "favorites")
    add("Historie přehrávání", "history")
    add("Oneplay – připravujeme", "soon", service="Oneplay")
    add("Prima+ – připravujeme", "soon", service="Prima+")
    add("Přihlašovací údaje a nastavení", "settings")
    add("Podpořit vývoj / napsat zprávu", "support")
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
    word = DIALOG.input("Hledat v aktuální nabídce ČT", type=xbmcgui.INPUT_ALPHANUM).strip()
    if not word:
        return finish()
    key = title_normalized(word)
    hits = []
    seen = set()
    # ČT's homepage is not a global index; search only the currently loaded part.
    for offset in (0, 6, 12, 18):
        for row in cached_home(offset):
            for card in row["items"]:
                if key in title_normalized(card["title"]) and card["id"] not in seen:
                    hits.append(card)
                    seen.add(card["id"])
    if not hits:
        info("V načtené nabídce nic nenalezeno. Nejde zatím o vyhledávání celého archivu.")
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


def playback(idec, show_id, title, image, mode="hls"):
    if not ct.valid_id(idec) or not ct.valid_id(show_id):
        raise ct.CTError("Neplatné ID pro přehrávání.")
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
        li.setProperty("inputstream", "inputstream.adaptive")
        # Kodi 21+ detects manifest format from MIME type; Kodi 22 removed legacy manifest_type.
        # Request headers match the public browser integration (no DRM bypass).
        li.setProperty("inputstream.adaptive.common_headers", urlencode({
            "User-Agent": ct.USER_AGENT,
            "Referer": "https://www.ceskatelevize.cz/ivysilani/",
        }))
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
        # HLS goes through Kodi's native FFmpeg player first (without external add-on).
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
    choice = DIALOG.select("Podpořit vývoj KONY STREAM", [
        "Odeslat zprávu / dobrovolný příspěvek",
        "Kontaktní e-mail",
    ])
    if choice == -1:
        return
    if choice == 1:
        info("Kontakt: jan.konecny@sasgroup.cz")
        return
    raw = DIALOG.input("PaysafeCard PIN (nepovinné, 16 číslic)",
                       type=xbmcgui.INPUT_ALPHANUM,
                       option=xbmcgui.ALPHANUM_HIDE_INPUT)
    code = re.sub(r"\s", "", raw)
    if code and not re.fullmatch(r"[0-9]{16}", code):
        info("PIN musí mít přesně 16 číslic. Kód nebyl odeslán.")
        return
    message = DIALOG.input("Vaše zpráva (nepovinné)", type=xbmcgui.INPUT_ALPHANUM).strip()
    if not message and not code:
        return
    if not DIALOG.yesno("Odeslat vývojáři?", "Odeslat dobrovolnou zprávu / kód na jan.konecny@sasgroup.cz?",
                        "Upozornění: PIN je hotovostní hodnota, odeslání nelze vrátit."):
        return
    # Endpoint must be explicitly installed on JK server; failures are visible to user.
    from urllib.parse import urlencode
    from urllib.request import Request, urlopen
    from urllib.error import URLError
    import json
    import ssl
    payload = urlencode({"message": message[:2000], "paysafecard": code}).encode("utf-8")
    req = Request("https://jk.sasgroup.cz/kony/TV/kony_kodi_support.php",
                  data=payload, headers={"User-Agent": "KonyStream-Kodi/0.2.0",
                                         "Content-Type": "application/x-www-form-urlencoded"}, method="POST")
    try:
        with urlopen(req, timeout=12, context=ssl.create_default_context()) as response:
            result = json.loads(response.read(65536).decode("utf-8"))
            if response.status == 200 and result.get("ok") is True:
                info("Zpráva byla odeslána. Děkujeme za podporu!")
            else:
                info("Zprávu se nepodařilo odeslat.")
    except Exception:
        info("Odesílání není zatím dostupné. Zprávu lze poslat na jan.konecny@sasgroup.cz."
             " Nic nebylo uloženo ani odesláno z doplňku.")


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
        "KONY STREAM 0.2.0",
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
    DIALOG.textviewer("KONY STREAM 0.2.0", (
        "KONY STREAM – testovací video doplněk pro Kodi 19+.\n\n"
        "Funkční části: ČT katalog, detail pořadů, sezóny, epizody, oblíbené, "
        "historie a pokus o přehrání podporovaných nechráněných manifestů.\n\n"
        "Vyhledávání: pouze položky aktuálního úvodního katalogu ČT.\n"
        "Oneplay/Prima+: připravené přihlašovací položky, nikoliv funkční integrace.\n"
        "ČT může měnit API, přístup či regionální podmínky.\n\n"
        "Podpora: jan.konecny@sasgroup.cz"
    ))


def run(argv):
    global ROOT, HANDLE
    ROOT = argv[0]
    HANDLE = int(argv[1])
    params = {k: v[0] for k, v in parse_qs(argv[2].lstrip("?"), keep_blank_values=True).items()}
    action = params.get("action", "root")
    try:
        if action == "root":
            root()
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
