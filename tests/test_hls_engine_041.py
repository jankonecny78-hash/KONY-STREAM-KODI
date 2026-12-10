import unittest
from unittest.mock import patch
import test_kodi_plugin_stub as stubs

plugin = stubs.plugin
called = stubs.called

class HlsEngineTests(unittest.TestCase):
    def setUp(self):
        called["resolved"].clear()
        plugin.HANDLE = 7

    def _run(self, engine="true", dash="false", available=True, kind="hls"):
        def setting(name):
            return {"ct_hls_adaptive": engine, "ct_prefer_dash": dash}.get(name, "false")
        video = {"url": "https://example.com/video.m3u8" if kind == "hls" else "https://example.com/video.mpd",
                 "kind": kind, "subtitles": []}
        with patch.object(plugin.ct,"stream",return_value=video) as stream, \
             patch.object(plugin.library,"record_playback"), \
             patch.object(plugin.ADDON,"getSetting",side_effect=setting,create=True), \
             patch.object(plugin.xbmc,"getCondVisibility",return_value=available):
            plugin.playback("987654321012","123456789012","Film","",mode="hls")
        return called["resolved"][-1][2],stream.call_args

    def test_hls_isa_default(self):
        item,call=self._run(engine="true")
        self.assertEqual(item.properties["inputstream"],"inputstream.adaptive")
        self.assertEqual(item.mime,"application/vnd.apple.mpegurl")
        self.assertEqual(call.kwargs["preferred"],"hls")

    def test_hls_native_switch(self):
        item,call=self._run(engine="false")
        self.assertNotIn("inputstream",item.properties)

    def test_hls_isa_unavailable_falls_back_to_native(self):
        item,call=self._run(engine="true",available=False)
        self.assertNotIn("inputstream",item.properties)

    def test_prefer_dash(self):
        item,call=self._run(engine="true",dash="true",kind="dash")
        self.assertEqual(call.kwargs["preferred"],"dash")
        self.assertEqual(item.properties["inputstream"],"inputstream.adaptive")

if __name__ == "__main__": unittest.main()
