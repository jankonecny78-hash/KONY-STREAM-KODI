import unittest
from unittest.mock import patch
import test_kodi_plugin_stub as stubs

p=stubs.plugin
called=stubs.called

class AdaptiveKodi20Compat(unittest.TestCase):
    def setUp(self):
        called["resolved"].clear()
        p.HANDLE=7

    def _render(self, kind, major, adaptive=True):
        props={"ct_hls_adaptive":"true" if adaptive else "false","ct_prefer_dash":"false"}
        with patch.object(p.xbmc,"getInfoLabel", return_value=str(major)+".2 (build)", create=True), \
             patch.object(p.xbmc,"getCondVisibility",return_value=True), \
             patch.object(p.ADDON,"getSetting",side_effect=lambda key:props.get(key,"false"),create=True), \
             patch.object(p.ct,"stream",return_value={"kind":kind,"url":"https://example.com/a.mpd" if kind=="dash" else "https://example.com/a.m3u8","subtitles":[]}), \
             patch.object(p.library,"record_playback"):
            p.playback("987654321012","123456789012","Test", "",mode=kind)
        return called["resolved"][-1][2]

    def test_kodi20_dash(self):
        i=self._render("dash",20)
        self.assertEqual(i.properties["inputstream.adaptive.manifest_type"],"mpd")
        self.assertEqual(i.properties["inputstream"],"inputstream.adaptive")
        self.assertIn("Referer=",i.properties["inputstream.adaptive.manifest_headers"])
        self.assertEqual(i.mime,"application/dash+xml")

    def test_kodi20_hls(self):
        i=self._render("hls",20)
        self.assertEqual(i.properties["inputstream.adaptive.manifest_type"],"hls")
        self.assertEqual(i.mime,"application/vnd.apple.mpegurl")

    def test_kodi21_no_deprecated(self):
        i=self._render("hls",21)
        self.assertNotIn("inputstream.adaptive.manifest_type",i.properties)

    def test_kodi22_no_removed(self):
        i=self._render("dash",22)
        self.assertNotIn("inputstream.adaptive.manifest_type",i.properties)
        self.assertIn("inputstream.adaptive.common_headers",i.properties)

    def test_ffmpeg_unmodified(self):
        i=self._render("hls",20,adaptive=False)
        self.assertNotIn("inputstream",i.properties)

if __name__=="__main__": unittest.main()
