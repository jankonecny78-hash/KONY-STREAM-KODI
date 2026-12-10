import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

LIB = Path(__file__).resolve().parents[1] / 'plugin.video.konystream' / 'resources' / 'lib'
sys.path.insert(0, str(LIB))

called = {"items": [], "resolved": [], "end": []}

class FakeListItem:
    def __init__(self, label="", path="", **kwargs):
        self.label = label
        self.path = path
        self.properties = {}
    def getVideoInfoTag(self):
        return self
    def setTitle(self, value):
        self.title = value
    def setPlot(self, value):
        self.plot = value
    def setMediaType(self, value):
        self.media = value
    def setArt(self, value):
        self.art = value
    def setProperty(self, key, value):
        self.properties[key] = value
    def setMimeType(self, value):
        self.mime = value
    def setContentLookup(self, value):
        self.lookup = value
    def setSubtitles(self, subtitles):
        self.subtitles = subtitles
    def addContextMenuItems(self, items):
        self.context = items

class FakeDialog:
    def ok(self, *args):
        pass
    def notification(self, *args):
        pass

fake_xbmcgui = types.ModuleType('xbmcgui')
fake_xbmcgui.ListItem = FakeListItem
fake_xbmcgui.Dialog = FakeDialog
fake_xbmcgui.INPUT_ALPHANUM = 0
fake_xbmcgui.ALPHANUM_HIDE_INPUT = 2
fake_xbmcplugin = types.ModuleType('xbmcplugin')
fake_xbmcplugin.addDirectoryItem = lambda handle, path, item, isFolder: called['items'].append((path,item,isFolder))
fake_xbmcplugin.setPluginCategory = lambda *a, **k: None
fake_xbmcplugin.setContent = lambda *a, **k: None
fake_xbmcplugin.endOfDirectory = lambda *a, **k: called['end'].append(a)
fake_xbmcplugin.setResolvedUrl = lambda *a, **k: called['resolved'].append(a)
fake_xbmc = types.ModuleType('xbmc')
fake_xbmc.LOGERROR=1
fake_xbmc.LOGINFO=2
fake_xbmc.log=lambda *a,**k:None
fake_xbmc.getCondVisibility=lambda *a:True
fake_xbmc.executebuiltin=lambda *a:None
fake_xbmcaddon=types.ModuleType('xbmcaddon')
class FakeAddon:
    def __init__(self, *a, **k): pass
    def getAddonInfo(self,name): return str(LIB.parent.parent) if name=='path' else '/tmp/kony_mock_profile'
    def getLocalizedString(self,k): return str(k)
    def openSettings(self): pass
fake_xbmcaddon.Addon=FakeAddon
fake_xbmcvfs=types.ModuleType('xbmcvfs')
fake_xbmcvfs.translatePath=lambda x:x
for k,v in [('xbmcgui',fake_xbmcgui),('xbmcplugin',fake_xbmcplugin),('xbmc',fake_xbmc),('xbmcaddon',fake_xbmcaddon),('xbmcvfs',fake_xbmcvfs)]:
    sys.modules[k]=v
import plugin

class KodiStubTests(unittest.TestCase):
    def setUp(self):
        called['items'].clear()
        called['end'].clear()
        called['resolved'].clear()
        self.patch_note = patch.object(plugin.version_ui, 'show_changelog_if_new')
        self.patch_check = patch.object(plugin.version_ui, 'check_version', return_value=True)
        self.patch_note.start()
        self.patch_check.start()
        self.addCleanup(self.patch_note.stop)
        self.addCleanup(self.patch_check.stop)
    def test_root_menu(self):
        plugin.run(['plugin://plugin.video.konystream/','7',''])
        self.assertEqual(len(called['items']),14)
        self.assertTrue(called['end'])
    def test_player_test(self):
        plugin.run(['plugin://plugin.video.konystream/','7','?action=player_test'])
        self.assertEqual(len(called['resolved']), 1)
        self.assertTrue(called['resolved'][0][2].path.endswith('.m3u8'))

    @patch.object(plugin, 'cached_show')
    def test_movie_detail(self, fake_show):
        # Fallback list is only used when TV native UI is explicitly disabled.
        FakeAddon.getSetting = lambda self, key: 'false' if key == 'tv_ui' else ''
        self.addCleanup(lambda: delattr(FakeAddon, 'getSetting'))
        fake_show.return_value = {'id':'123456789012','title':'Example movie', 'isPlayable':True,
                                  'playableIdec':'987654321012', 'images': {}}
        plugin.run(['plugin://plugin.video.konystream/','7','?action=show&id=123456789012'])
        self.assertTrue(any('Přehrát' in item[1].label for item in called['items']))
    @patch.object(plugin.library, 'record_playback')
    @patch.object(plugin.ct, 'stream')
    def test_mpd_playback(self, fake_stream, fake_history):
        fake_stream.return_value = {'url':'https://example.com/a.mpd', 'kind':'dash','subtitles':[]}
        plugin.run(['plugin://plugin.video.konystream/','7','?action=play&id=123456789012&idec=987654321012&title=Film'])
        self.assertEqual(len(called['resolved']),1)
        args = called['resolved'][0]
        self.assertEqual(args[2].properties.get('inputstream'), 'inputstream.adaptive')

if __name__=='__main__':
    unittest.main()
