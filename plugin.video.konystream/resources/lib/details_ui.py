# -*- coding: utf-8 -*-
"""KONY STREAM 0.5.0 TV-first, native detail -> seasons -> episodes -> playback.

This modal intentionally does not touch the proven CT playback implementation.
Optional TMDB cast/directors/filmography uses a user-supplied v3 key.
"""
import os
import unicodedata

import xbmc
import xbmcgui

import ct_client as ct
import library
from cache import cached
import tmdb_client as tmdb

BACK = (9, 10, 92, 216)
PRIMARY = 401
FAVORITE = 402
GO_BACK = 403
SEASON_CARDS = 520
CAST_CARDS = 530
EPISODE_CARDS = 550


def clean_text(value, limit=500):
    return ' '.join(str(value or '').split())[:limit]


def safe_url(value):
    return value if ct.valid_https(value) else ''


def card_image(obj):
    img = obj.get('images') or {}
    return safe_url((img.get('hero') or {}).get('desktop') or img.get('card') or obj.get('image') or '')


def show_image(obj):
    img = obj.get('images') or {}
    return safe_url(img.get('card') or obj.get('image') or '')


def normalized(value):
    value = unicodedata.normalize('NFKD', str(value or ''))
    return ''.join(c for c in value if not unicodedata.combining(c)).casefold().strip()


def sections(obj):
    """Only real CT season IDs; handle missing season lists like the old menu."""
    return [{'id': str(s.get('id') or 'all'), 'title': clean_text(s.get('title') or 'Všechny epizody', 100)}
            for s in ct.seasons(obj) if isinstance(s, dict)]


def episode_cards(page):
    """Build presentable cards without inventing provider episode metadata."""
    result = []
    for number, ep in enumerate(page.get('items') or [], 1):
        if not isinstance(ep, dict):
            continue
        idec = ct.playable_episode(ep)
        duration = ep.get('duration')
        mins = ''
        if isinstance(duration, (float, int)) and duration > 0:
            mins = '%d min' % round(duration / 60)
        img = (ep.get('images') or {}).get('card') or ''
        result.append({'kind': 'episode', 'idec': idec, 'title': clean_text(ep.get('title') or 'Epizoda', 130),
                       'image': safe_url(img), 'plot': clean_text(ep.get('description'), 450),
                       'badge': '▶ PŘEHRÁT' if idec else 'NEDOSTUPNÉ',
                       'meta': mins or ('Epizoda %d' % number)})
    return result


class KonyDetailWindow(xbmcgui.WindowXMLDialog):
    """One fixed TV XML template; navigation changes content, never opens Kodi lists."""
    def __init__(self, *args, **kwargs):
        # Kodi's native WindowXMLDialog constructor is owned by xbmcgui;
        # match the already-working KonyWindow initialization pattern.
        self.addon = kwargs.get('addon')
        self.show_card = kwargs.get('card') or {}
        self.get_show = kwargs.get('get_show') or ct.show
        self.favorites_file = kwargs.get('favorites_file', '')
        self.cache_dir = kwargs.get('cache_dir', '')
        self.episodes_loader = kwargs.get('episodes_loader') or ct.episodes
        self.client = kwargs.get('tmdb_client')
        self.home_cards = kwargs.get('home_cards') or []
        self.current = None
        self.stack = []
        self.primary = []
        self.people = []
        self.episodes = []
        self.playback = None

    def _media(self, name):
        return os.path.join(self.addon.getAddonInfo('path'), 'resources', 'media', name)

    def _background(self):
        self.setProperty('kony.backdrop', self._media('detail_default.jpg'))
        self.setProperty('kony.overlay', self._media('detail_overlay.png'))
        self.setProperty('kony.placeholder', self._media('placeholder.jpg'))
        self.setProperty('kony.focus', self._media('poster_focus.png'))
        self.setProperty('kony.button', self._media('nav_focus.png'))

    def onInit(self):
        self._background()
        try:
            self.open_ct(self.show_card, push=False)
        except Exception as exc:
            xbmc.log('[KONY DETAIL] show: ' + type(exc).__name__, xbmc.LOGWARNING)
            xbmcgui.Dialog().notification('KONY STREAM', 'Detail pořadu momentálně není dostupný')
            self.close()

    def _cache(self, key, ttl, function, *args):
        if not self.cache_dir:
            return function(*args)
        return cached(self.cache_dir, key, ttl, function, *args)

    def _enrich(self, obj, media_type, title):
        if not self.client or not self.client.enabled:
            return {}, []
        try:
            hit = self._cache('tmdb-match-' + media_type + '-' + normalized(title), 86400,
                              self.client.match, title, media_type == 'tv', obj.get('year'))
            if not hit:
                return {}, []
            data = self._cache('tmdb-%s-%s' % (media_type, hit['id']), 86400,
                               self.client.details, media_type, hit['id'])
            return data, tmdb.credits(data)
        except Exception as exc:
            xbmc.log('[KONY TMDB] metadata: ' + type(exc).__name__, xbmc.LOGWARNING)
            return {}, []

    def _enter(self, state, push=True):
        if push and self.current:
            self.stack.append(self.current)
        self.current = state
        self._render()

    def open_ct(self, card, push=True):
        show_id = str(card.get('id') or '')
        if not ct.valid_id(show_id):
            raise ct.CTError('Neplatné ID pořadu')
        obj = self._cache('ct-details-' + show_id, 600, self.get_show, show_id)
        title = clean_text(obj.get('title') or card.get('title') or 'Pořad', 200)
        kind = 'tv' if ct.is_series(obj) else 'movie'
        extra, people = self._enrich(obj, kind, title)
        poster = tmdb.image(extra.get('poster_path'), 'w500') or show_image(obj) or safe_url(card.get('image'))
        backdrop = tmdb.image(extra.get('backdrop_path'), 'original') or card_image(obj) or safe_url(card.get('image'))
        details = {'type': 'detail', 'source': 'ct', 'id': show_id, 'obj': obj, 'kind': kind,
                   'title': title, 'poster': poster, 'backdrop': backdrop, 'people': people,
                   'overview': clean_text(obj.get('shortDescription') or extra.get('overview'), 1000),
                   'year': str(obj.get('year') or ''), 'tmdb': extra}
        self._enter(details, push=push)

    def open_tmdb(self, credit):
        kind, media_id = credit.get('kind'), credit.get('id')
        if kind not in ('movie', 'tv') or not str(media_id).isdigit():
            return
        # When this title is present in ČT, open its real playable detail.
        for card in self.home_cards:
            if normalized(card.get('title')) == normalized(credit.get('title')):
                self.open_ct(card)
                return
        try:
            extra = self._cache('tmdb-%s-%s' % (kind, media_id), 86400,
                                self.client.details, kind, media_id)
        except Exception as exc:
            xbmc.log('[KONY TMDB] detail: ' + type(exc).__name__, xbmc.LOGWARNING)
            xbmcgui.Dialog().notification('KONY STREAM', 'Detail TMDB není dostupný')
            return
        name = extra.get('title') or extra.get('name') or credit.get('title') or 'Pořad'
        state = {'type': 'detail', 'source': 'tmdb', 'id': '', 'obj': {}, 'kind': kind,
                 'title': clean_text(name, 180), 'poster': tmdb.image(extra.get('poster_path'), 'w500'),
                 'backdrop': tmdb.image(extra.get('backdrop_path'), 'original'),
                 'overview': clean_text(extra.get('overview'), 1000),
                 'year': str(extra.get('release_date') or extra.get('first_air_date') or '')[:4],
                 'people': tmdb.credits(extra), 'tmdb': extra}
        self._enter(state)

    def open_seasons(self):
        details = self._details()
        if not details:
            return
        self._enter({'type': 'seasons', 'details': details})

    def open_episodes(self, season, offset=0, push=True):
        details = self._details()
        if not details:
            return
        try:
            page = self._cache('ct-episodes-%s-%s-%d' % (details['id'], season['id'], offset), 300,
                               self.episodes_loader, details['obj'], season['id'], offset)
        except Exception as exc:
            xbmc.log('[KONY DETAIL] epizody: ' + type(exc).__name__, xbmc.LOGWARNING)
            xbmcgui.Dialog().ok('KONY STREAM', 'Epizody se nepodařilo načíst. ' + str(exc)[:150])
            return
        items = episode_cards(page)
        total = page.get('total') or len(items)
        if offset + 20 < total:
            items.append({'kind': 'next', 'title': 'Dalších 20 epizod', 'plot': 'Pokračovat na další stránku',
                          'meta': '%d / %d' % (min(offset + 20, total), total), 'badge': 'DALŠÍ →'})
        self._enter({'type': 'episodes', 'details': details, 'season': season, 'offset': offset,
                     'total': total, 'items': items}, push=push)

    def open_person(self, card):
        if not self.client or not self.client.enabled:
            return
        try:
            profile, filmography = self._cache('tmdb-person-' + str(card['id']), 86400,
                                               self.client.person, card['id'])
        except Exception as exc:
            xbmc.log('[KONY TMDB] osoba: ' + type(exc).__name__, xbmc.LOGWARNING)
            xbmcgui.Dialog().notification('KONY STREAM', 'Filmografie není dostupná')
            return
        self._enter({'type': 'person', 'person': profile, 'items': filmography,
                     'name': profile.get('name') or card.get('title') or '',
                     'photo': tmdb.image(profile.get('profile_path'), 'w500') or card.get('image')})

    def _details(self):
        if not self.current:
            return None
        if self.current['type'] == 'detail':
            return self.current
        return self.current.get('details')

    def _set(self, **props):
        for key, value in props.items():
            self.setProperty('kony.' + key.replace('_', '.'), clean_text(value, 1200))

    def _fill(self, control_id, cards, kind):
        control = self.getControl(control_id)
        control.reset()
        objs = []
        for card in cards:
            li = xbmcgui.ListItem(label=clean_text(card.get('title') or 'Bez názvu', 160), offscreen=True)
            img = safe_url(card.get('image')) or self._media('placeholder.jpg')
            li.setArt({'thumb': img, 'poster': img, 'icon': img})
            li.setProperty('meta', clean_text(card.get('meta') or card.get('role'), 140))
            li.setProperty('plot', clean_text(card.get('plot'), 360))
            li.setProperty('badge', clean_text(card.get('badge'), 60))
            objs.append(li)
        if objs:
            control.addItems(objs)
            control.selectItem(0)

    def _render(self):
        state = self.current or {}
        stage = state.get('type') or 'detail'
        details = self._details() if stage in ('detail','seasons','episodes') else None
        self.primary, self.people, self.episodes = [], [], []
        if stage == 'person':
            person = state.get('person') or {}
            title = state.get('name', '')
            poster = state.get('photo') or ''
            backdrop = ''
            meta = 'OSOBA  •  FILMOGRAFIE'
            plot = person.get('biography') or 'Životopis není na TMDB dostupný.'
            primary = '←  Zpět na pořad'
            secondary = ''
            section = 'FILMOGRAFIE  •  FILMY A SERIÁLY'
            people_title = ''
            self.primary = list(state.get('items') or [])
        else:
            d = details or {}
            title, poster, backdrop = d.get('title',''), d.get('poster',''), d.get('backdrop','')
            meta = ('SERIÁL' if d.get('kind') == 'tv' else 'FILM / POŘAD')
            meta += ('  •  %s' % d['year']) if d.get('year') else ''
            if d.get('source') == 'tmdb':
                meta += '  •  TMDB'
            plot = d.get('overview') or 'Popis zatím není k dispozici.'
            people_title = 'OBSAZENÍ A TVŮRCI  •  TMDB'
            self.people = list(d.get('people') or [])
            secondary = '★  Oblíbené' if d.get('source') == 'ct' else ''
            if stage == 'detail':
                if d.get('source') == 'tmdb':
                    primary = '←  Zpět na filmografii'
                    section = 'FILMOGRAFIE / DALŠÍ INFORMACE'
                elif d.get('kind') == 'tv':
                    primary = '▶  Vybrat sérii'
                    section = 'VYBERTE SÉRII'
                    self.primary = [{'kind': 'season', 'id': s['id'], 'title': s['title'],
                                     'image': poster, 'meta': 'Otevřít epizody'} for s in sections(d['obj'])]
                else:
                    primary = '▶  Přehrát film'
                    section = 'O POŘADU'
            elif stage == 'seasons':
                primary = '▶  První série'
                section = 'SÉRIE A ŘADY'
                self.primary = [{'kind': 'season', 'id': s['id'], 'title': s['title'],
                                 'image': poster, 'meta': 'Otevřít epizody'} for s in sections(d['obj'])]
            else:  # episodes
                season = state['season']
                title = '%s  •  %s' % (d.get('title',''), season['title'])
                primary = '▶  Vybrat epizodu'
                meta = '%s  •  %d epizod' % (meta, state.get('total', 0))
                section = 'EPIZODY  •  %s' % season['title']
                people_title = ''
                self.people = []
                self.episodes = list(state.get('items') or [])
        self._set(stage=stage, title=title, meta=meta, plot=plot,
                  poster=safe_url(poster) or self._media('placeholder.jpg'),
                  backdrop=safe_url(backdrop) or self._media('detail_default.jpg'),
                  primary=primary, secondary=secondary,
                  section=section, people_title=people_title,
                  show_primary='true' if self.primary else 'false',
                  show_people='true' if self.people else 'false',
                  show_favorite='true' if secondary else 'false',
                  tip=('Vyberte epizodu šipkami a potvrďte OK; nedostupné díly nelze spustit.' if stage == 'episodes' else
                       'Fotografie osob: TMDB • neoficiální integrace' if self.people else
                       'Obsazení: zadejte vlastní TMDB API klíč v nastavení Kodi' if not (self.client and self.client.enabled) else
                       'Obsazení není k tomuto titulu potvrzeno.'))
        self._fill(SEASON_CARDS, self.primary, 'main')
        self._fill(CAST_CARDS, self.people, 'people')
        self._fill(EPISODE_CARDS, self.episodes, 'episodes')
        focus = EPISODE_CARDS if stage == 'episodes' and self.episodes else (
            SEASON_CARDS if self.primary else CAST_CARDS if self.people else PRIMARY)
        try:
            self.setFocusId(focus)
        except Exception:
            pass

    def _play(self, idec, title, image=''):
        if not ct.valid_id(str(idec)):
            xbmcgui.Dialog().notification('KONY STREAM', 'Video není pro přehrání dostupné')
            return
        details = self._details()
        if not details or details.get('source') != 'ct':
            return
        self.playback = {'idec': str(idec), 'id': details['id'],
                         'title': clean_text(title, 220), 'poster': safe_url(image or details['poster'])}
        self.close()

    def onClick(self, controlId):
        stage = (self.current or {}).get('type')
        if controlId == GO_BACK:
            self.back()
        elif controlId == FAVORITE:
            details = self._details()
            if not details or details.get('source') != 'ct':
                return
            item = {'id': details['id'], 'title': details['title'], 'image': safe_url(details['poster'])}
            added = library.toggle_favorite(self.favorites_file, item)
            xbmcgui.Dialog().notification('KONY STREAM', 'Přidáno do oblíbených' if added else 'Odebráno z oblíbených')
        elif controlId in (PRIMARY, 404):
            if stage == 'detail':
                details = self._details()
                if details.get('source') != 'ct':
                    self.back()
                    return
                if details.get('kind') == 'tv':
                    self.open_seasons()
                else:
                    self._play(ct.playable_movie(details['obj']), details['title'])
            elif stage == 'seasons' and self.primary:
                self._select_season(self.primary[0])
            elif stage == 'episodes':
                try: self.setFocusId(EPISODE_CARDS)
                except Exception: pass
            else:
                self.back()
        elif controlId == SEASON_CARDS:
            sel = self.getControl(SEASON_CARDS).getSelectedPosition()
            if sel < 0 or sel >= len(self.primary):
                return
            item = self.primary[sel]
            if stage in ('detail','seasons') and item.get('kind') == 'season':
                self._select_season(item)
            elif stage == 'person':
                self.open_tmdb(item)
        elif controlId == CAST_CARDS:
            sel = self.getControl(CAST_CARDS).getSelectedPosition()
            if 0 <= sel < len(self.people):
                self.open_person(self.people[sel])
        elif controlId == EPISODE_CARDS and stage == 'episodes':
            sel = self.getControl(EPISODE_CARDS).getSelectedPosition()
            if sel < 0 or sel >= len(self.episodes):
                return
            item = self.episodes[sel]
            if item.get('kind') == 'next':
                self.open_episodes(self.current['season'], self.current['offset'] + 20)
            elif item.get('kind') == 'episode':
                details = self._details()
                self._play(item.get('idec'), details['title'] + ' – ' + item['title'], item.get('image'))

    def _select_season(self, item):
        self.open_episodes({'id': item['id'], 'title': item['title']})

    def back(self):
        if self.stack:
            self.current = self.stack.pop()
            self._render()
        else:
            self.close()

    def onAction(self, action):
        if action.getId() in BACK:
            self.back()


def open_detail(addon, card, get_show=None, favorites_file='', cache_dir='', home_cards=None,
                episodes_loader=None, tmdb_client=None):
    """Return a playback action for the original KONY CT handler, or None."""
    base = addon.getAddonInfo('path')
    dlg = KonyDetailWindow('KonyStreamDetail.xml', base, 'Default', '1080i')
    dlg.addon = addon
    dlg.show_card = dict(card)
    dlg.get_show = get_show or ct.show
    dlg.favorites_file = favorites_file
    dlg.cache_dir = cache_dir
    dlg.home_cards = home_cards or []
    dlg.episodes_loader = episodes_loader or ct.episodes
    if tmdb_client is not None:
        dlg.client = tmdb_client
    else:
        dlg.client = tmdb.Client(addon.getSetting('tmdb_api_key'))
    dlg.doModal()
    result = dlg.playback
    del dlg
    return result
