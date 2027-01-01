import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'panel'))
import updater


def put(root, rel, text):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w') as f:
        f.write(text)


def get(root, rel):
    with open(os.path.join(root, rel)) as f:
        return f.read()


class UpdaterTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = os.path.join(self.tmp.name, 'app')
        self.new = os.path.join(self.tmp.name, 'new')
        put(self.app, 'panel/panel.py', 'V = 1\n')
        put(self.app, 'images/de-1.webp', 'mine')
        put(self.new, 'panel/panel.py', 'V = 2\n')
        put(self.new, 'images/de-1.webp', 'stock')

    def tearDown(self):
        self.tmp.cleanup()

    def test_user_photo_survives_two_updates(self):
        updater.apply_update(self.new, self.app)
        updater.apply_update(self.new, self.app)
        self.assertEqual(get(self.app, 'images/de-1.webp'), 'mine')
        self.assertEqual(get(self.app, 'panel/panel.py'), 'V = 2\n')

    def test_failed_verify_rolls_back(self):
        def fail():
            raise RuntimeError('boom')
        with self.assertRaises(RuntimeError):
            updater.apply_update(self.new, self.app, fail)
        self.assertEqual(get(self.app, 'panel/panel.py'), 'V = 1\n')

    def test_syntax_error_changes_nothing(self):
        put(self.new, 'panel/panel.py', 'def (\n')
        with self.assertRaises(Exception):
            updater.apply_update(self.new, self.app)
        self.assertEqual(get(self.app, 'panel/panel.py'), 'V = 1\n')


if __name__ == '__main__':
    unittest.main()
