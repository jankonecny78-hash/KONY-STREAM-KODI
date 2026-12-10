# -*- coding: utf-8 -*-
"""Optional TMDB metadata for KONY STREAM. User supplies own TMDB v3 API key or API Read Access Token.

No keys/tokens are written to logs or source control. No unofficial APIs.
The catalogue and playback continue to work when TMDB is unconfigured.
"""
import json
import re
import ssl
import unicodedata
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = 'https://api.themoviedb.org/3'
IMAGE_BASE = 'https://image.tmdb.org/t/p/'
LIMIT = 2 * 1024 * 1024


class TMDBError(RuntimeError):
    pass


def clean_key(value):
    value = str(value or '').strip()
    return value if (re.fullmatch(r'[0-9a-fA-F]{32}', value) or re.fullmatch(r'eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+', value)) else ''


def fold(value):
    s = unicodedata.normalize('NFKD', str(value or ''))
    return ''.join(x for x in s if not unicodedata.combining(x)).casefold().strip()


def image(path, size='w500'):
    if not isinstance(path, str) or not re.fullmatch(r'/[A-Za-z0-9_-]{1,180}\.(?:jpg|jpeg|png|webp)', path):
        return ''
    if size not in ('w185', 'w300', 'w500', 'w780', 'original'):
        size = 'w500'
    return IMAGE_BASE + size + path


class Client:
    def __init__(self, key='', fetch=None):
        self.key = clean_key(key)
        self.fetch = fetch or self._fetch

    @property
    def enabled(self):
        return bool(self.key)

    def _fetch(self, resource, params):
        if not self.enabled:
            return {}
        params = dict(params)
        if len(self.key) == 32:
            params['api_key'] = self.key
        # Bearer token stays in HTTPS Authorization header; never in URL.
        url = BASE + resource + '?' + urlencode(params)
        try:
            headers = {'User-Agent': 'KONY-STREAM-Kodi/0.5.1', 'Accept': 'application/json'}
            if len(self.key) != 32:
                headers['Authorization'] = 'Bearer ' + self.key
            req = Request(url, headers=headers)
            with urlopen(req, timeout=9, context=ssl.create_default_context()) as f:
                if f.status != 200:
                    raise TMDBError('TMDB HTTP %s' % f.status)
                data = f.read(LIMIT + 1)
            if len(data) > LIMIT:
                raise TMDBError('TMDB odpověď je příliš velká')
            result = json.loads(data.decode('utf-8'))
            return result if isinstance(result, dict) else {}
        except Exception as exc:
            # Never include URL/query/credentials in exceptions.
            raise TMDBError('TMDB není dostupné (%s)' % type(exc).__name__) from None

    def request(self, resource, **params):
        if not self.enabled:
            return {}
        if not re.fullmatch(r'/(search/(movie|tv)|movie/\d+|tv/\d+|person/\d+(/combined_credits)?)', resource):
            raise TMDBError('Neplatný požadavek na TMDB')
        return self.fetch(resource, params)

    def match(self, title, series=False, year=None):
        """Only accept a very strong title match; avoid displaying the wrong cast."""
        if not self.enabled or len(str(title or '').strip()) < 2:
            return None
        kind = 'tv' if series else 'movie'
        result = self.request('/search/' + kind, query=str(title)[:180], language='cs-CZ', page=1)
        requested = fold(title)
        candidates = []
        for hit in result.get('results', [])[:15]:
            if not isinstance(hit, dict) or not isinstance(hit.get('id'), int):
                continue
            candidates_names = [hit.get('name'), hit.get('original_name')] if series else [hit.get('title'), hit.get('original_title')]
            names = [fold(x) for x in candidates_names if x]
            if requested not in names:
                continue
            stamp = str(hit.get('first_air_date') if series else hit.get('release_date') or '')
            yr = int(stamp[:4]) if stamp[:4].isdigit() else 0
            # A year is considered only when present on both sources.
            if str(year or '').isdigit() and yr and abs(int(year) - yr) > 2:
                continue
            candidates.append(hit)
        return candidates[0] if candidates else None

    def details(self, media_type, media_id):
        if media_type not in ('movie', 'tv') or not str(media_id).isdigit():
            return {}
        return self.request('/%s/%d' % (media_type, int(media_id)), language='cs-CZ', append_to_response='credits')

    def person(self, person_id):
        if not str(person_id).isdigit():
            return {}, []
        person_id = int(person_id)
        profile = self.request('/person/%d' % person_id, language='cs-CZ')
        credits = self.request('/person/%d/combined_credits' % person_id, language='cs-CZ')
        chosen = {}
        for credit in (credits.get('cast') or []) + (credits.get('crew') or []):
            if not isinstance(credit, dict):
                continue
            kind, identifier = credit.get('media_type'), credit.get('id')
            if kind not in ('movie', 'tv') or not isinstance(identifier, int):
                continue
            name = credit.get('title') if kind == 'movie' else credit.get('name')
            if not name:
                continue
            key = '%s:%d' % (kind, identifier)
            if key not in chosen:
                chosen[key] = {
                    'kind': kind, 'id': identifier, 'title': name,
                    'image': image(credit.get('poster_path'), 'w300'),
                    'year': str(credit.get('release_date') if kind == 'movie' else credit.get('first_air_date') or '')[:4],
                }
        return profile, list(chosen.values())[:60]


def credits(detail):
    """Cast and directors with genuine TMDB profile IDs/photos."""
    data = detail.get('credits') or {}
    result, known = [], set()
    for person in (data.get('cast') or [])[:25]:
        if not isinstance(person, dict) or not isinstance(person.get('id'), int):
            continue
        pid = person['id']
        if pid in known:
            continue
        known.add(pid)
        result.append({'id': pid, 'title': str(person.get('name') or ''),
                       'role': str(person.get('character') or 'Herec'),
                       'image': image(person.get('profile_path'), 'w300'),
                       'job': 'herec'})
    for person in (data.get('crew') or []):
        if not isinstance(person, dict) or person.get('job') not in ('Director', 'Series Director'):
            continue
        pid = person.get('id')
        if not isinstance(pid, int) or pid in known:
            continue
        known.add(pid)
        result.append({'id': pid, 'title': str(person.get('name') or ''),
                       'role': 'Režie', 'image': image(person.get('profile_path'), 'w300'),
                       'job': 'režisér'})
    return result
