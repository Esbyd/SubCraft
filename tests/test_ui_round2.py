import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'panel'))
os.environ.setdefault('APP_DIR', ROOT)
os.environ.setdefault('THEME_DIR', tempfile.mkdtemp())
import panel

with open(os.path.join(ROOT, 'panel', 'ui.html'), encoding='utf-8') as f:
    UI = f.read()


class PageOptionsTest(unittest.TestCase):
    def test_flags_and_country_codes_reach_the_page(self):
        cfg = copy.deepcopy(panel.DEFAULT)
        cfg['extras'] = {'status_colors': True, 'group_countries': True}
        page = panel.render(cfg, write=False)
        self.assertIn('"status_colors": true', page)
        self.assertIn('"de": "آلمان"', page)


class PanelLayoutTest(unittest.TestCase):
    def test_extras_card_is_split(self):
        self.assertNotIn('id="cExtras"', UI)
        for body in ('renewBody', 'subPageBody', 'identBody', 'seasonBody'):
            self.assertEqual(UI.count('id="%s"' % body), 1)

    @unittest.skipUnless(shutil.which('node'), 'node not installed')
    def test_contrast_rules(self):
        js = UI.split('/* contrast:start */')[1].split('/* contrast:end */')[0]
        js += ("console.log(JSON.stringify([contrastIssues({}).length,"
               "contrastIssues({text_color:'#0a3648'}).length, contrastRatio('#000','#fff')]))")
        out = subprocess.run(['node', '-e', js], capture_output=True, text=True, check=True).stdout
        default_issues, bad_issues, ratio = json.loads(out)
        self.assertEqual(default_issues, 0)
        self.assertGreater(bad_issues, 0)
        self.assertAlmostEqual(ratio, 21, places=1)


if __name__ == '__main__':
    unittest.main()
