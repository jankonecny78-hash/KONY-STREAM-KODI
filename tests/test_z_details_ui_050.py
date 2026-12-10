"""Kodi XML navigation tests using the established local Kodi stubs."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
MODS = str(ROOT / 'plugin.video.konystream/resources/lib')
if MODS not in sys.path:
    sys.path.insert(0, MODS)

import tmdb_client as tmdb


def _ctrl():
    class Control:
        def __init__(self):
            self.items = []
            self.pos = 0
        def reset(self): self.items.clear()
        def addItems(self, items): self.items.extend(items)
        def selectItem(self, i): self.pos = i
        def getSelectedPosition(self): return self.pos
    return Control()


class TestMetadata(unittest.TestCase):
    def test_key_and_artwork(self):
        self.assertEqual(tmdb.clean_key('not secret'), '')
        self.assertEqual(tmdb.clean_key('a'*32), 'a'*32)
        self.assertEqual(tmdb.image('/foo.jpg'), 'https://image.tmdb.org/t/p/w500/foo.jpg')
        self.assertEqual(tmdb.image('https://bad.example/x'), '')
        self.assertEqual(tmdb.image('/../../foo'), '')

    def test_exact_match_avoids_wrong_credits(self):
        client = tmdb.Client('f'*32, fetch=lambda path, p: {'results': [
            {'id': 5, 'title': 'A completely different movie'},
            {'id': 11, 'title': 'Kriminálka', 'original_title': 'Kriminálka', 'release_date': '2020-03-04'}
        ]})
        self.assertEqual(client.match('Kriminálka', year=2020)['id'], 11)
        self.assertIsNone(client.match('Kriminálka', year=2000))
        self.assertIsNone(client.match('Unrelated'))

    def test_person_filmography_deduplicated(self):
        def fetch(path, p):
            if 'combined_credits' in path:
                return {'cast': [{'id':10,'media_type':'movie','title':'Film A','poster_path':'/a.jpg'},
                                 {'id':10,'media_type':'movie','title':'Film A'},
                                 {'id':20,'media_type':'tv','name':'Seriál B'}]}
            return {'name':'Herec XY','profile_path':'/xy.png'}
        person, titles = tmdb.Client('e'*32, fetch=fetch).person(123)
        self.assertEqual(person['name'], 'Herec XY')
        self.assertEqual(len(titles), 2)

    def test_actual_credit_fields(self):
        entries = tmdb.credits({'credits': {'cast': [{'id':1,'name':'Actor','character':'Karel',
                                                       'profile_path':'/actor.jpg'}],
                                           'crew':[{'id':2,'name':'Director','job':'Director',
                                                    'profile_path':'/director.jpg'}]}})
        self.assertEqual(len(entries),2)
        self.assertEqual(entries[1]['role'],'Režie')


class TestUI(unittest.TestCase):
    def setUp(self):
        import details_ui
        self.ui_module = details_ui
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        class Addon:
            def getAddonInfo(_, name):
                return str(ROOT/'plugin.video.konystream') if name=='path' else self.temp.name
        self.dlg = details_ui.KonyDetailWindow('KonyStreamDetail.xml','/tmp','Default','1080i')
        self.dlg.props = {}
        self.dlg.controls = {520:_ctrl(),530:_ctrl(),550:_ctrl()}
        self.dlg.focus = -1
        self.dlg.closed = False
        self.dlg.getControl = lambda id: self.dlg.controls[id]
        self.dlg.setProperty = lambda k,v: self.dlg.props.__setitem__(k,v)
        self.dlg.setFocusId = lambda id: setattr(self.dlg, 'focus', id)
        self.dlg.close = lambda: setattr(self.dlg, 'closed', True)
        self.dlg.addon = Addon()
        self.dlg.show_card = {'id':'1234567890123', 'title':'Zkušební seriál', 'image':'https://example.org/t.jpg'}
        self.dlg.get_show = lambda sid: {
            'id':sid, 'title':'Zkušební seriál', 'idec':'1234567890123',
            'showType':'series','seasons':[{'id':'22','title':'Série 1'}, {'id':'23','title':'Série 2'}],
            'images':{'card':'https://example.org/card.jpg'}, 'shortDescription':'Popis seriálu',
        }
        self.dlg.episodes_loader = lambda obj,season,offset: {'items':[
            {'id':'9876543210123','title':'Díl 1','description':'Popis prvního dílu','playable':True,
             'images':{'card':'https://example.org/ep1.jpg'},'duration':3600},
            {'id':'9876543210124','title':'Díl 2','description':'Díl je nedostupný','playable':False,
             'images':{'card':'https://example.org/ep2.jpg'}}], 'total':2}
        self.dlg.favorites_file = self.temp.name + '/favorites.json'
        self.dlg.cache_dir = ''
        self.dlg.client = tmdb.Client('')
        self.dlg.home_cards = []
        self.dlg.onInit()

    def test_series_to_season_to_episode_to_play(self):
        d = self.dlg
        self.assertEqual(d.current['type'],'detail')
        self.assertEqual(d.focus,520)
        self.assertEqual(len(d.primary),2)
        d.onClick(401)
        self.assertEqual(d.current['type'],'seasons')
        d.controls[520].selectItem(1)
        d.onClick(520)
        self.assertEqual(d.current['type'],'episodes')
        self.assertEqual(d.current['season']['id'],'23')
        self.assertEqual(d.focus,550)
        self.assertEqual(d.episodes[0]['title'],'Díl 1')
        self.assertEqual(d.episodes[0]['meta'],'60 min')
        d.controls[550].selectItem(1)
        d.onClick(550)
        self.assertIsNone(d.playback)
        d.controls[550].selectItem(0)
        d.onClick(550)
        self.assertTrue(d.closed)
        self.assertEqual(d.playback['idec'],'9876543210123')
        self.assertEqual(d.playback['id'],'1234567890123')

    def test_back_navigation_keeps_native_gui(self):
        d=self.dlg
        d.onClick(401); d.onClick(520)
        self.assertEqual(d.current['type'],'episodes')
        d.back(); self.assertEqual(d.current['type'],'seasons')
        d.back(); self.assertEqual(d.current['type'],'detail')
        d.back(); self.assertTrue(d.closed)

    def test_film_is_directly_playable(self):
        d=self.dlg
        d.get_show = lambda sid: {'title':'Film', 'isPlayable':True,
                                   'playableIdec':'9876543210123','images':{}}
        d.open_ct(d.show_card, push=False)
        self.assertEqual(d.current['kind'], 'movie')
        self.assertEqual(d.props['kony.primary'],'▶ Přehrát film')
        d.onClick(401)
        self.assertEqual(d.playback['idec'],'9876543210123')

    def test_favorites_from_detail(self):
        import library
        self.dlg.onClick(402)
        self.assertEqual(library.load(self.dlg.favorites_file)[0]['id'],'1234567890123')
        self.dlg.onClick(402)
        self.assertEqual(library.load(self.dlg.favorites_file),[])

    def test_actor_director_profiles_and_filmography(self):
        d = self.dlg
        class StubTMDB:
            enabled = True
            def match(self, title, series, year):
                return {'id': 42}
            def details(self, media_type, identifier):
                if identifier == 45:
                    return {'title':'Film mimo ČT','overview':'Metadata filmu mimo ČT',
                            'poster_path':'/film.jpg', 'credits':{'cast':[]}}
                return {'poster_path':'/poster.jpg','backdrop_path':'/backdrop.jpg',
                        'credits':{'cast':[{'id':7, 'name':'Jan Herec', 'character':'Policista',
                                            'profile_path':'/herec.jpg'}],
                                   'crew':[{'id':8,'name':'Petr Režisér','job':'Director',
                                            'profile_path':'/reziser.jpg'}]}}
            def person(self, identifier):
                return ({'name':'Jan Herec','biography':'Životopis na TMDB',
                         'profile_path':'/herec.jpg'},
                        [{'kind':'movie', 'id':45, 'title':'Film mimo ČT', 'image':'https://example.org/card.jpg'}])
        d.client = StubTMDB()
        d.open_ct(d.show_card, push=False)
        self.assertEqual(len(d.people), 2)
        self.assertEqual(d.people[1]['role'], 'Režie')
        d.controls[530].selectItem(0)
        d.onClick(530)
        self.assertEqual(d.current['type'],'person')
        self.assertEqual(len(d.primary),1)
        d.onClick(520)
        self.assertEqual(d.current['source'],'tmdb')
        self.assertEqual(d.current['title'],'Film mimo ČT')
        self.assertFalse(d.current['id'])  # No invented playback for external TMDB title.
        d.onClick(401)
        self.assertEqual(d.current['type'],'person')
        self.assertIsNone(d.playback)

    def test_unavailable_episode_cannot_be_played(self):
        d = self.dlg
        d.onClick(401)
        d.onClick(520)
        d.controls[550].selectItem(1)
        d.onClick(550)
        self.assertIsNone(d.playback)
        self.assertFalse(d.closed)

    def test_kodi_xml_has_real_native_stages(self):
        x=ET.parse(ROOT/'plugin.video.konystream/resources/skins/Default/1080i/KonyStreamDetail.xml').getroot()
        ids={int(c.get('id')) for c in x.findall('.//control') if c.get('id')}
        self.assertTrue({401,402,403,520,530,550}.issubset(ids))
        labels=[e.text for e in x.findall('.//label') if e.text]
        self.assertIn('$INFO[ListItem.Property(plot)]',labels)
        self.assertIn('String.IsEqual(Window.Property(kony.stage),episodes)',
                      [e.text for e in x.findall('.//visible') if e.text])

if __name__ == '__main__':
    unittest.main()
