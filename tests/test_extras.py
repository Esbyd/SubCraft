import copy
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'panel'))
os.environ.setdefault('APP_DIR', ROOT)
os.environ.setdefault('THEME_DIR', tempfile.mkdtemp())
import panel


class ExtrasTest(unittest.TestCase):
    def page(self, extras):
        cfg = copy.deepcopy(panel.DEFAULT)
        cfg['extras'] = extras
        return panel.render(cfg, write=False)

    def test_empty_changes_nothing(self):
        self.assertEqual(self.page({}), panel.render(copy.deepcopy(panel.DEFAULT), write=False))

    def test_user_text_cannot_inject_template_or_script(self):
        p = self.page({'ann_text': '{{ .x }}</script>', 'tab_title': '{{ .y }}'})
        self.assertNotIn('{{ .x }}', p)
        self.assertNotIn('{{ .y }}', p)
        self.assertNotIn('.x }}</script>', p)

    def test_invalid_values_dropped(self):
        p = self.page({'renew_tg': 'a b', 'qr_color': 'red;}', 'font_url': "x') body{}"})
        self.assertNotIn('ScFont', p)
        self.assertNotIn('var X=', p)


if __name__ == '__main__':
    unittest.main()
