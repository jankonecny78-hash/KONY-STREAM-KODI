# -*- coding: utf-8 -*-
"""Version notifications, local changelog and 14-day free update policy.

This mechanism is advisory/client-side, not tamper-proof DRM. Network failures
allow the most recent cached data, or fail open if no metadata exists.
"""
import json
import os
import ssl
import time
from urllib.request import Request, urlopen

import xbmc
import xbmcgui
from version_policy import version_state

MANIFEST_URL = 'https://jankonecny78-hash.github.io/KONY-STREAM-KODI/version.json'
CACHE_SECONDS = 3600
MAX_RESPONSE = 32768


def _get_release_info(profile, force=False):
    os.makedirs(profile, exist_ok=True)
    cache = os.path.join(profile, 'update_cache.json')
    obj = {}
    try:
        with open(cache, 'r', encoding='utf-8') as fp:
            obj = json.load(fp)
        if not isinstance(obj, dict):
            obj = {}
    except (OSError, ValueError, TypeError):
        pass
    ts = obj.get('checked_at')
    if not force and type(ts) in (float, int) and time.time() - ts < CACHE_SECONDS:
        return obj.get('manifest')
    try:
        request = Request(MANIFEST_URL, headers={
            'User-Agent': 'KONY-STREAM-Kodi-VersionCheck/1',
            'Accept': 'application/json',
            'Cache-Control': 'no-cache',
        })
        with urlopen(request, timeout=5, context=ssl.create_default_context()) as response:
            if response.status != 200:
                raise ValueError('Unexpected HTTP status')
            data = response.read(MAX_RESPONSE + 1)
        if len(data) > MAX_RESPONSE:
            raise ValueError('Manifest too large')
        manifest = json.loads(data.decode('utf-8'))
        # Validate before saving. Prevent incorrect publish from locking clients.
        version_state('0.0.0', manifest)
        if not isinstance(manifest.get('release_notes', []), list):
            raise ValueError('Invalid release notes')
        with open(cache, 'w', encoding='utf-8') as fp:
            json.dump({'checked_at': time.time(), 'manifest': manifest}, fp)
        return manifest
    except Exception as exc:
        xbmc.log('[KONY STREAM] Update check unavailable: %s' % type(exc).__name__, xbmc.LOGINFO)
        return obj.get('manifest') if isinstance(obj.get('manifest'), dict) else None


def show_changelog_if_new(addon, profile, dialog):
    """Show notes exactly once for each installed version, including first install."""
    version = addon.getAddonInfo('version')
    state_file = os.path.join(profile, 'last_changelog_seen.txt')
    try:
        with open(state_file, 'r', encoding='utf-8') as fp:
            if fp.read().strip() == version:
                return
    except OSError:
        pass
    notes_file = os.path.join(addon.getAddonInfo('path'), 'resources', 'CHANGELOG.txt')
    try:
        with open(notes_file, 'r', encoding='utf-8') as fp:
            contents = fp.read(7000)
    except OSError:
        contents = 'Podrobnosti o nové verzi naleznete na GitHubu.'
    contents += ('\n\nAktualizace KONY STREAM jsou vždy ZDARMA.\n'
                 'Dobrovolně lze podpořit další vývoj přes položku „Podpořit vývoj“.\n'
                 'Příspěvky nejsou podmínkou instalace ani používání doplňku.')
    dialog.textviewer('KONY STREAM – novinky ve verzi %s' % version, contents)
    with open(state_file, 'w', encoding='utf-8') as fp:
        fp.write(version)


def _short_notes(manifest):
    notes = [str(x)[:140] for x in manifest.get('release_notes', [])[:3] if isinstance(x, str)]
    return '\n'.join('• ' + line for line in notes) or 'Nové funkce a opravy.'


def check_version(addon, profile, dialog, force=False):
    """Returns True if browsing/playback is permitted."""
    installed = addon.getAddonInfo('version')
    manifest = _get_release_info(profile, force=force)
    if not manifest:
        return True
    try:
        state = version_state(installed, manifest)
    except (ValueError, KeyError, TypeError):
        return True  # never lock users out on malformed remote data
    latest = manifest['latest_version']
    if state == 'current':
        return True
    if state == 'required':
        dialog.ok('KONY STREAM – povinná aktualizace',
                  'Je dostupná verze %s. Od vydání uplynulo 14 dní.\n\n'
                  'Pro další používání KONY STREAM nainstalujte novou verzi.\n'
                  'Aktualizace je ZDARMA. Dobrovolné příspěvky nejsou vyžadovány.\n\n'
                  'Kodi: Doplňky → Dostupné aktualizace.' % latest)
        xbmc.executebuiltin('UpdateAddonRepos')
        return False
    # Show each remote version prompt at most once per 8 hours, not every click.
    reminder_file = os.path.join(profile, 'update_reminder.json')
    previous = {}
    try:
        with open(reminder_file, 'r', encoding='utf-8') as fp:
            previous = json.load(fp)
    except (OSError, ValueError):
        pass
    if previous.get('latest') == latest and time.time() - previous.get('seen_at', 0) < 8 * 3600:
        return True
    chosen = dialog.yesno('KONY STREAM – nová verze %s' % latest,
                          'Nová verze je k dispozici.\n\n%s\n\n'
                          'Aktualizace je ZDARMA; starší verze bude 14 dní od vydání blokována.'
                          % _short_notes(manifest),
                          nolabel='Později', yeslabel='Zkontrolovat aktualizace')
    with open(reminder_file, 'w', encoding='utf-8') as fp:
        json.dump({'latest': latest, 'seen_at': time.time()}, fp)
    if chosen:
        xbmc.executebuiltin('UpdateAddonRepos')
        dialog.ok('KONY STREAM',
                  'Kodi nyní kontroluje repozitář. Přejděte do nabídky Doplňky → Dostupné aktualizace '
                  'a nainstalujte KONY STREAM %s zdarma.' % latest)
    return True
