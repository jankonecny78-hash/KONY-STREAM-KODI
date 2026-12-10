"""Offline Kodi UI behavior tests (no Kodi installation required)."""
import importlib
import os
import sys
import types
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
MODS = str(ROOT / 'plugin.video.konystream' / 'resources' / 'lib')
if MODS not in sys.path:
    sys.path.insert(0, MODS)


class Control:
    def __init__(self):
        self.items = []
        self.current = 0

    def reset(self):
        self.items.clear()

    def addItems(self, items):
        self.items.extend(items)

    def selectItem(self, i):
        self.current = i

    def getSelectedPosition(self):
        return self.current


class FakeWindow:
    def __init__(self, *args, **kwargs):
        self.props = {}
        self.controls = {500: Control(), 501: Control()}
        self.focus = None
        self.closed = False

    def getControl(self, id):
        return self.controls[id]

    def setProperty(self, key, value):
        self.props[key] = value

    def setFocusId(self, id):
        self.focus = id

    def close(self):
        self.closed = True

    def doModal(self):
        self.onInit()


class FakeListItem:
    def __init__(self, label='', offscreen=True, **kwargs):
        self.label = label
        self.art = {}

    def setArt(self, art):
        self.art = art

    def setProperty(self, key, value):
        if not hasattr(self, 'props'):
            self.props = {}
        self.props[key] = value


class Dialog:
    def notification(self, *args, **kwargs):
        pass

    def ok(self, *args, **kwargs):
        pass

    def input(self, *args, **kwargs):
        return ''


class FakeAddon:
    def getAddonInfo(self, name):
        if name == 'path':
            return str(ROOT / 'plugin.video.konystream')
        return ''

    def openSettings(self):
        pass


class Action:
    def __init__(self, id):
        self.id = id

    def getId(self):
        return self.id


sys.modules['xbmc'] = types.SimpleNamespace(LOGWARNING=2, log=lambda *a, **k: None,
                                             executebuiltin=lambda *a: None)
sys.modules['xbmcgui'] = types.SimpleNamespace(WindowXMLDialog=FakeWindow, ListItem=FakeListItem,
                                                Dialog=Dialog, INPUT_ALPHANUM=0)
sys.modules['xbmcvfs'] = types.SimpleNamespace()
import tv_ui

ID = '1234567890123'


class TestTVUI(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {'title': 'České filmy', 'items': [{'id': ID, 'title': 'Pokusný pořad', 'image': 'https://example.org/a.jpg'}]},
            {'title': 'Populární dokumenty', 'items': [{'id': '1234567890124', 'title': 'Příroda', 'image': ''}]},
        ]
        self.ui = tv_ui.KonyWindow('KonyStreamHome.xml', '/test', 'Default', '1080i')
        FakeWindow.__init__(self.ui) # emulate native Kodi initialisation
        self.ui.addon = FakeAddon()
        self.ui.root = 'plugin://plugin.video.konystream/'
        self.ui.get_home = lambda _: self.rows
        self.ui.get_show = lambda _: {'title': 'Pokusný pořad', 'isPlayable': True,
                                      'playableIdec': '1234567890125', 'shortDescription': 'Popis filmu.',
                                      'images': {}, 'seasons': []}
        self.ui.favorites_file = '/invalid/favs.json'
        self.ui.history_file = '/invalid/history.json'
        self.ui.onInit()

    def test_graphical_home(self):
        self.assertEqual(len(self.ui.items), 2)
        self.assertEqual(self.ui.props['kony.hero.title'], 'Pokusný pořad')
        self.assertEqual(self.ui.focus, 500)
        self.assertEqual(len(self.ui.row_items[500]),1)
        self.assertEqual(len(self.ui.row_items[501]),1)

    def test_filter_and_categories(self):
        self.ui.onClick(102)
        self.assertEqual(len(self.ui.items), 1)
        self.assertIn('FILMY', self.ui.props['kony.section'])
        self.ui.onClick(105)
        self.assertEqual(self.ui.stage, 'categories')
        self.assertEqual(len(self.ui.items), 2)
        self.ui.getControl(500).selectItem(1)
        self.ui.onClick(500)
        self.assertEqual(self.ui.items[0]['title'], 'Příroda')

    def test_native_detail_and_play_route(self):
        self.ui.onClick(500)
        self.assertEqual(self.ui.stage, 'detail')
        self.assertIn('Popis filmu', self.ui.props['kony.hero.description'])
        self.ui.onClick(250)
        self.assertTrue(self.ui.queue_play.startswith('plugin://'))
        self.assertIn('action=play', self.ui.queue_play)
        self.assertTrue(self.ui.closed)

    def test_back_returns_home(self):
        self.ui.onClick(500)
        self.ui.onAction(Action(10))
        self.assertEqual(self.ui.stage, 'home')
        self.assertFalse(self.ui.closed)

    def test_window_controls_and_fallback(self):
        window = ET.parse(ROOT / 'plugin.video.konystream/resources/skins/Default/1080i/KonyStreamHome.xml').getroot()
        ids = {int(x.get('id')) for x in window.findall('.//control') if x.get('id')}
        self.assertTrue({101,102,103,104,105,106,107,108,109,250,500,501}.issubset(ids))
        addon = ET.parse(ROOT / 'plugin.video.konystream/addon.xml').getroot()
        self.assertEqual(addon.get('version'), '0.5.1')
        self.assertIn('tv_ui', (ROOT/'plugin.video.konystream/resources/settings.xml').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
