import copy
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'panel'))
os.environ.setdefault('APP_DIR', ROOT)
os.environ.setdefault('THEME_DIR', tempfile.mkdtemp())
import panel

TPL = '{{ .remained }}|{{ .downloadByte }}|{{ .uploadByte }}|{{ .totalByte }}|{{ .expire }}'


def sample(state):
    remained, dl, ul, total, expire = panel.fill_sample(TPL, state).split('|')
    return int(total) - int(dl) - int(ul), int(expire) - time.time()


class PreviewStateTest(unittest.TestCase):
    def test_normal(self):
        left, secs = sample('')
        self.assertGreater(left, 10 * 2**30)
        self.assertGreater(secs, 10 * 86400)

    def test_ending(self):
        left, secs = sample('ending')
        self.assertTrue(0 < left < 3 * 2**30)
        self.assertTrue(0 < secs < 3 * 86400)

    def test_expired(self):
        left, secs = sample('expired')
        self.assertLessEqual(left, 0)
        self.assertLess(secs, 0)


class OptionsTest(unittest.TestCase):
    def test_flags_reach_the_page(self):
        cfg = copy.deepcopy(panel.DEFAULT)
        cfg['extras'] = {'quick_summary': True, 'smart_connect': True}
        page = panel.render(cfg, write=False)
        self.assertIn('"quick_summary": true', page)
        self.assertIn('"smart_connect": true', page)


if __name__ == '__main__':
    unittest.main()
