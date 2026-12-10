# -*- coding: utf-8 -*-
"""Public Czech Television catalogue API adapter.

Queries are based on the user's existing JK PHP implementation.
The provider can change these APIs at any time. No DRM circumvention.
"""
import json
import re
import ssl
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

GQL_URL = (
    "https://api.ceskatelevize.cz/graphql/"
    "?client=iVysilaniWeb&version=1.131.1&use-new-playability=true"
)
PLAY_URL = (
    "https://api.ceskatelevize.cz/video/v1/playlist-vod/v1/"
    "stream-data/media/external/"
)
USER_AGENT = "KonyStream-Kodi/0.2.0"
MAX_JSON = 3 * 1024 * 1024
CT_ID = re.compile(r"^[0-9]{10,20}$")


class CTError(RuntimeError):
    pass


def valid_id(value):
    return isinstance(value, str) and CT_ID.fullmatch(value) is not None


def valid_https(value):
    if not isinstance(value, str):
        return False
    try:
        u = urlsplit(value)
        return u.scheme == "https" and bool(u.hostname) and not u.username and not u.password
    except ValueError:
        return False


def request_json(url, payload=None, headers=None, timeout=16):
    if not valid_https(url):
        raise CTError("Neplatná HTTPS adresa služby.")
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    hdr = {"User-Agent": USER_AGENT, "Accept": "application/json", "Accept-Language": "cs-CZ,cs;q=0.9"}
    if data is not None:
        hdr["Content-Type"] = "application/json"
    if headers:
        hdr.update(headers)
    req = Request(url, data=data, headers=hdr, method="POST" if data is not None else "GET")
    try:
        with urlopen(req, timeout=timeout, context=ssl.create_default_context()) as response:
            if response.status != 200:
                raise CTError("Služba vrátila HTTP %s." % response.status)
            raw = response.read(MAX_JSON + 1)
    except CTError:
        raise
    except HTTPError as exc:
        # Never log or display signed URLs, cookies, or response bodies.
        raise CTError("ČT API vrátilo HTTP %d. Podrobnost: připojení ke streamu odmítnuto." % exc.code) from exc
    except URLError as exc:
        raise CTError("Síťová chyba při spojení s ČT (%s)." % type(exc.reason).__name__) from exc
    except Exception as exc:
        raise CTError("Službu se nepodařilo kontaktovat (%s)." % type(exc).__name__) from exc
    if len(raw) > MAX_JSON:
        raise CTError("Odpověď služby je příliš velká.")
    try:
        result = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise CTError("Služba vrátila neplatná data.") from exc
    if not isinstance(result, dict):
        raise CTError("Odpověď služby nemá očekávaný tvar.")
    return result


def gql(operation, query, variables):
    result = request_json(GQL_URL, {
        "operationName": operation,
        "query": query,
        "variables": variables,
    })
    if result.get("errors") or not isinstance(result.get("data"), dict):
        raise CTError("Katalog ČT momentálně nevrací platná data (%s)." % operation)
    return result["data"]


HOME_QUERY = """query HomepageRows($deviceType: String!, $limit: PaginationAmount!, $offset: Int!) {
  homepageConfig(deviceType: $deviceType) {
    rows(limit: $limit, offset: $offset) {
      id title hidden disabled
      assets {
        totalCount
        items {
          __typename
          ... on ShowCard { id sidp title previewImage playable }
          ... on EpisodeCard { id sidp idec title showTitle previewImage playable }
        }
      }
    }
  }
}"""

SHOW_QUERY = """query Show($id: String!) {
  show(id: $id) {
    id idec playableIdec title showType shortDescription year isPlayable
    seasons { id title }
    actionButton { action idec type }
    images { card logo hero { desktop mobile tablet } }
    flatGenres { title }
  }
}"""

EPISODES_QUERY = """query GetEpisodes(
  $idec: String!, $seasonId: String, $limit: PaginationAmount!,
  $offset: Int!, $orderBy: EpisodeOrderByType!, $onlyPlayable: Boolean
) {
  episodesPreviewFind(
    idec: $idec, seasonId: $seasonId, limit: $limit,
    offset: $offset, orderBy: $orderBy, onlyPlayable: $onlyPlayable
  ) {
    totalCount
    items {
      id title description duration playable
      season { id title }
      images { card }
      lastBroadcast { datetime }
    }
  }
}"""


def home(offset=0):
    if not isinstance(offset, int) or offset < 0 or offset > 600 or offset % 6:
        raise CTError("Neplatné stránkování katalogu.")
    data = gql("HomepageRows", HOME_QUERY, {"deviceType": "website", "limit": 6, "offset": offset})
    rows = (data.get("homepageConfig") or {}).get("rows")
    if not isinstance(rows, list):
        raise CTError("Nepodařilo se načíst katalog ČT.")
    cleaned = []
    for row in rows:
        if not isinstance(row, dict) or row.get("hidden") or row.get("disabled"):
            continue
        cards = []
        for card in ((row.get("assets") or {}).get("items") or []):
            if not isinstance(card, dict) or card.get("__typename") not in ("ShowCard", "EpisodeCard"):
                continue
            sidp = str(card.get("sidp") or card.get("id") or "")
            if not valid_id(sidp):
                continue
            image = card.get("previewImage") or ""
            cards.append({
                "id": sidp,
                "title": str(card.get("showTitle") or card.get("title") or "Bez názvu"),
                "image": image if valid_https(image) else "",
                "episode": card.get("__typename") == "EpisodeCard",
            })
        if cards:
            cleaned.append({"title": str(row.get("title") or "Pořady"), "items": cards})
    return cleaned



# Full-category browsing. Unlike homepageConfig.rows, showFindByGenre
# returns the actual programme catalogue. IDs are the public ČT categories.
CATEGORY_IDS = {"films": "3947", "series": "3976", "docs": "4003"}
CATEGORY_PAGE_SIZE = 40

CATEGORY_QUERY = """query GetCategoryById(
  $limit: PaginationAmount!, $offset: Int!, $categoryId: String!,
  $order: OrderByDirection, $orderBy: CategoryOrderByType
) {
  showFindByGenre(
    limit: $limit, offset: $offset, categoryId: $categoryId,
    order: $order, orderBy: $orderBy
  ) {
    totalCount
    items { id slug title images { card } showType }
  }
}"""

# If ČT removes an optional presentation field, keep the catalogue readable.
CATEGORY_QUERY_MINIMAL = """query GetCategoryById(
  $limit: PaginationAmount!, $offset: Int!, $categoryId: String!,
  $order: OrderByDirection, $orderBy: CategoryOrderByType
) {
  showFindByGenre(
    limit: $limit, offset: $offset, categoryId: $categoryId,
    order: $order, orderBy: $orderBy
  ) {
    totalCount
    items { id slug title }
  }
}"""


def category(kind, offset=0):
    """One public category page, non-DRM metadata only; no bulk background crawl."""
    if kind not in CATEGORY_IDS:
        raise CTError("Neplatná kategorie ČT.")
    if not isinstance(offset, int) or offset < 0 or offset > 100000 or offset % CATEGORY_PAGE_SIZE:
        raise CTError("Neplatné stránkování kategorie.")
    variables = {"categoryId": CATEGORY_IDS[kind], "limit": CATEGORY_PAGE_SIZE,
                 "offset": offset, "order": "asc", "orderBy": "alphabet"}
    try:
        data = gql("GetCategoryById", CATEGORY_QUERY, variables)
    except CTError:
        # A schema change to the artwork fields should not kill browsing.
        data = gql("GetCategoryById", CATEGORY_QUERY_MINIMAL, variables)
    payload = data.get("showFindByGenre")
    if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
        raise CTError("Katalog ČT nevrátil platnou kategorii.")
    cleaned = []
    seen = set()
    for entry in payload["items"]:
        if not isinstance(entry, dict):
            continue
        sidp = str(entry.get("id") or "")
        if not valid_id(sidp) or sidp in seen:
            continue
        seen.add(sidp)
        images = entry.get("images") or {}
        picture = images.get("card") if isinstance(images, dict) else ""
        cleaned.append({"id": sidp, "title": str(entry.get("title") or "Pořad"),
                        "image": picture if valid_https(picture) else "",
                        "source": "ct", "_catalog_type": kind})
    total = max(0, int(payload.get("totalCount") or 0))
    return {"items": cleaned, "total": total, "offset": offset,
            "category": kind}


def show(show_id):
    if not valid_id(show_id):
        raise CTError("Neplatné ID pořadu.")
    data = gql("Show", SHOW_QUERY, {"id": show_id})
    obj = data.get("show")
    if not isinstance(obj, dict):
        raise CTError("Pořad nebyl nalezen.")
    return obj


def is_series(obj):
    return (bool(obj.get("seasons")) or obj.get("showType") in ("series", "magazine")
            or (obj.get("actionButton") or {}).get("action") == "GoToEpisode")


def seasons(obj):
    return obj.get("seasons") or [{"id": "all", "title": "Všechny epizody"}]


def episodes(obj, season_id="", offset=0):
    idec = str(obj.get("idec") or "")
    if not valid_id(idec):
        raise CTError("Chybí IDEC seriálu.")
    groups = seasons(obj)
    group = next((g for g in groups if str(g.get("id")) == season_id), None) if season_id else groups[0]
    if group is None:
        raise CTError("Řada pořadu neexistuje.")
    if offset < 0 or offset > 2000 or offset % 20:
        raise CTError("Neplatná stránka epizod.")
    data = gql("GetEpisodes", EPISODES_QUERY, {
        "idec": idec,
        "seasonId": None if str(group.get("id")) == "all" else str(group.get("id")),
        "limit": 20,
        "offset": offset,
        "orderBy": "oldest",
        "onlyPlayable": False,
    })
    result = data.get("episodesPreviewFind")
    if not isinstance(result, dict) or not isinstance(result.get("items"), list):
        raise CTError("Nepodařilo se načíst epizody.")
    return {"group": group, "items": result["items"], "total": int(result.get("totalCount", 0))}


def playable_movie(obj):
    idec = str(obj.get("playableIdec") or (obj.get("actionButton") or {}).get("idec") or "")
    return idec if obj.get("isPlayable") is True and valid_id(idec) else ""


def playable_episode(item):
    idec = str(item.get("id") or "")
    return idec if item.get("playable") is True and valid_id(idec) else ""


def _subtitle_tracks(candidate):
    tracks = []
    for group in candidate.get("subtitles") or []:
        if not isinstance(group, dict):
            continue
        lang = str(group.get("language") or "und")[:12]
        for sub in group.get("files") or []:
            if not isinstance(sub, dict):
                continue
            url = sub.get("url") or sub.get("src") or sub.get("uri") or ""
            if valid_https(url):
                tracks.append({"url": url, "lang": lang})
    return tracks[:15]


def _parse_streams(response, requested):
    """Resolve public non-DRM HLS/DASH candidates; never guess a license URL."""
    if response.get("error"):
        raise CTError("ČT zamítla přehrávání vybraného pořadu.")
    candidates = response.get("streams") or []
    if not isinstance(candidates, list):
        raise CTError("Neplatný seznam streamů od ČT.")
    for candidate in candidates:
        if not isinstance(candidate, dict) or not valid_https(candidate.get("url")):
            continue
        if candidate.get("drm") or candidate.get("drmProtected"):
            continue
        url = candidate["url"]
        path = urlsplit(url).path.lower()
        declared = str(candidate.get("streamType") or candidate.get("type") or "").lower()
        if ".m3u8" in path or "hls" in declared:
            kind = "hls"
        elif ".mpd" in path or "dash" in declared:
            kind = "dash"
        else:
            kind = requested
        if kind != requested:
            continue
        return {"url": url, "kind": kind, "subtitles": _subtitle_tracks(candidate)}
    raise CTError("ČT neposkytla dostupný nechráněný %s stream." % requested.upper())


def stream(idec, preferred="hls"):
    """Prefer HLS for native Kodi playback, fall back to DASH when needed.

    This is not a DRM workaround. Request flags mirror the older JK PHP
    player; server behavior may change and needs live Kodi verification.
    """
    if not valid_id(idec):
        raise CTError("Neplatné ID videa.")
    if preferred not in ("hls", "dash"):
        preferred = "hls"
    modes = [preferred, "dash" if preferred == "hls" else "hls"]
    errors = []
    for kind in modes:
        query = urlencode({
            "canPlayDrm": "false",
            "quality": "web",
            "streamType": kind,
            "origin": "ivysilani",
            "usePlayability": "true",
        })
        try:
            data = request_json(
                PLAY_URL + idec + "?" + query,
                headers={"Origin": "https://jk.sasgroup.cz"},
            )
            return _parse_streams(data, kind)
        except CTError as exc:
            errors.append("%s: %s" % (kind.upper(), exc))
    raise CTError("Získání streamu selhalo. " + " | ".join(errors))
