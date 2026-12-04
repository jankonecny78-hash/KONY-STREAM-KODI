import sys
import unittest
from pathlib import Path
from unittest.mock import patch

LIB = Path(__file__).resolve().parents[1] / 'plugin.video.konystream' / 'resources' / 'lib'
sys.path.insert(0, str(LIB))
import ct_client as ct
import library

class CTClientTests(unittest.TestCase):
    def test_ct_ids(self):
        self.assertTrue(ct.valid_id('123456789012345'))
        self.assertFalse(ct.valid_id('123'))
        self.assertFalse(ct.valid_id('123456789012345&other=1'))

    def test_https_security(self):
        self.assertTrue(ct.valid_https('https://example.com/manifest.mpd'))
        self.assertFalse(ct.valid_https('http://example.com/a'))
        self.assertFalse(ct.valid_https('https://user:pass@example.com/'))
        self.assertFalse(ct.valid_https('file:///etc/passwd'))

    @patch.object(ct, 'gql')
    def test_catalogue(self, fake_gql):
        fake_gql.return_value = {'homepageConfig': {'rows': [
            {'title': 'ČT Filmy', 'hidden': False, 'disabled': False, 'assets': {'items': [
                {'__typename': 'ShowCard', 'id': '123456789012', 'sidp': '123456789012', 'title': 'Test film', 'previewImage': 'https://example.com/a.jpg', 'playable': True},
                {'__typename': 'ShowCard', 'id': 'testinvalid', 'title': 'Bad'},
            ]}}]}}
        rows = ct.home(0)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['items'][0]['title'], 'Test film')
        self.assertEqual(len(rows[0]['items']), 1)

    @patch.object(ct, 'request_json')
    def test_stream(self, fake_request):
        fake_request.return_value = {'streams': [{'url': 'https://example.com/a.mpd', 'subtitles': [
            {'language': 'cs', 'files': [{'format':'vtt', 'url':'https://example.com/a.vtt'}]}
        ]}]}
        obj = ct.stream('123456789012')
        self.assertEqual(obj['kind'], 'dash')
        self.assertEqual(obj['subtitles'][0]['lang'], 'cs')

    @patch.object(ct, 'request_json')
    def test_hls_preferred(self, fake_request):
        fake_request.return_value = {'streams': [{'url':'https://example.com/a.m3u8'}]}
        result = ct.stream('123456789012')
        self.assertEqual(result['kind'], 'hls')
        self.assertEqual(fake_request.call_count, 1)

    @patch.object(ct, 'request_json')
    def test_fallback_to_dash(self, fake_request):
        fake_request.side_effect = [
            {'streams': []}, {'streams': [{'url':'https://example.com/a.mpd'}]},
        ]
        result = ct.stream('123456789012')
        self.assertEqual(result['kind'], 'dash')
        self.assertEqual(fake_request.call_count, 2)

    @patch.object(ct, 'request_json')
    def test_drm_refused(self, fake_request):
        fake_request.return_value = {'streams': [{'url':'https://example.com/a.mpd','drm':True}]}
        with self.assertRaises(ct.CTError):
            ct.stream('123456789012')

    @patch.object(ct, 'request_json')
    def test_reject_empty_stream(self, fake_request):
        fake_request.return_value = {'streams': [{'url': 'javascript:alert(1)'}]}
        with self.assertRaises(ct.CTError):
            ct.stream('123456789012')

    def test_library(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / 'fav.json')
            item = {'id': '123456789012', 'title': 'Film'}
            self.assertTrue(library.toggle_favorite(path, item))
            self.assertEqual(len(library.load(path)), 1)
            self.assertFalse(library.toggle_favorite(path, item))
            self.assertEqual(library.load(path), [])

if __name__ == '__main__':
    unittest.main()
