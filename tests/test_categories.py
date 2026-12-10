import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT / "plugin.video.konystream" / "resources" / "lib"))
import ct_categories as cat

class CategoryTests(unittest.TestCase):
    def test_row_title_classification(self):
        self.assertEqual(cat.classify("Nejlepší dokumenty"),"dokumenty")
        self.assertEqual(cat.classify("Filmy pro víkend"),"filmy")
        self.assertEqual(cat.classify("TOP TITULY POSLEDNÍCH 7 DNÍ"),"ostatni")
        self.assertEqual(cat.classify("Pohádky pro nejmenší"),"pohadky")

    def test_only_real_provider_rows(self):
        rows=[{"title":"Filmy na víkend","items":[{"id":"123"}]},
              {"title":"Nejlepší seriály","items":[{"id":"456"}]},
              {"title":"Novinky","items":[{"id":"789"}]},
              {"title":"Prázdné filmy","items":[]}]
        got=cat.group(rows)
        self.assertEqual([x[0] for x in got],["filmy","serialy","ostatni"])
        self.assertEqual(len(got[0][2]),1)
        self.assertEqual(got[-1][2][0]["title"],"Novinky")

if __name__ == "__main__": unittest.main()
