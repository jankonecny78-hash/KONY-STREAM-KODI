import sys
import unittest
from pathlib import Path
from datetime import datetime, timezone, timedelta
LIB = Path(__file__).resolve().parents[1] / 'plugin.video.konystream' / 'resources' / 'lib'
sys.path.insert(0, str(LIB))
from version_policy import compare_versions, version_state

class VersionPolicyTests(unittest.TestCase):
    def manifest(self, at):
        return {'latest_version': '0.4.0', 'released_at': at.isoformat(), 'grace_days': 14, 'release_notes': ['Fix']}
    def test_numeric_version_ordering(self):
        self.assertEqual(compare_versions('0.3.9', '0.3.10'), -1)
        self.assertEqual(compare_versions('0.3.0', '0.3'), 0)
    def test_current(self):
        t = datetime(2026,12,4,tzinfo=timezone.utc)
        self.assertEqual(version_state('0.4.0', self.manifest(t), now=t+timedelta(days=50)), 'current')
    def test_grace(self):
        t = datetime(2026,12,4,tzinfo=timezone.utc)
        self.assertEqual(version_state('0.3.0', self.manifest(t), now=t+timedelta(days=13, hours=23)), 'grace')
    def test_mandatory_after_exactly_14_days(self):
        t = datetime(2026,12,4,tzinfo=timezone.utc)
        self.assertEqual(version_state('0.3.0', self.manifest(t), now=t+timedelta(days=14)), 'required')
    def test_older_than_three_weeks(self):
        t = datetime(2026,12,4,tzinfo=timezone.utc)
        self.assertEqual(version_state('0.3.0', self.manifest(t), now=t+timedelta(days=21)), 'required')
    def test_invalid_version_fail(self):
        with self.assertRaises(ValueError):
            compare_versions('0.x.3','0.4.0')

if __name__ == '__main__':
    unittest.main()
