import unittest
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADDON = ROOT / 'plugin.video.konystream'

class PackagingTests(unittest.TestCase):
    def test_addon_xml(self):
        root = ET.parse(ADDON/'addon.xml').getroot()
        self.assertEqual(root.attrib['id'], 'plugin.video.konystream')
        self.assertIsNotNone(root.find("extension[@point='xbmc.python.pluginsource']"))
        self.assertTrue((ADDON/'default.py').is_file())

    def test_settings_xml(self):
        root = ET.parse(ADDON/'resources/settings.xml').getroot()
        self.assertEqual(root.attrib['version'], '1')
        ids = [e.get('id') for e in root.findall('.//setting')]
        for name in ('oneplay_user','oneplay_password','prima_user','prima_password'):
            self.assertIn(name,ids)

if __name__ == '__main__':
    unittest.main()
