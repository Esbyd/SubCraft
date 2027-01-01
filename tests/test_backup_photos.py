import io
import os
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'panel'))
os.environ.setdefault('APP_DIR', ROOT)
os.environ.setdefault('THEME_DIR', tempfile.mkdtemp())
import panel

PHOTO = b'RIFF0000WEBPdata'


def put(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(data)


def read(path):
    with open(path, 'rb') as f:
        return f.read()


class BackupPhotoTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = os.path.join(self.tmp.name, 'old')
        self.new = os.path.join(self.tmp.name, 'new')
        put(os.path.join(self.old, 'user_images', 'de-1.webp'), PHOTO)
        put(os.path.join(self.old, 'templates', 'shop', 'config.json'), b'{}')

    def tearDown(self):
        self.tmp.cleanup()

    def on(self, app):
        os.makedirs(os.path.join(app, 'templates'), exist_ok=True)
        return mock.patch.multiple(panel, APP=app, tpl_dir=lambda: os.path.join(app, 'templates'))

    def test_photos_move_to_a_new_server(self):
        with self.on(self.old):
            data = panel._build_backup_zip()
        with self.on(self.new):
            panel._restore_backup_zip(data)
        for sub in ('user_images', 'images'):
            self.assertEqual(read(os.path.join(self.new, sub, 'de-1.webp')), PHOTO)
        self.assertTrue(os.path.isfile(os.path.join(self.new, 'templates', 'shop', 'config.json')))
        self.assertFalse(os.path.exists(os.path.join(self.new, 'templates', panel.PHOTO_DIR)))

    def test_bad_photo_changes_nothing(self):
        for name, data in (('user.photos/de-1.webp', b'not an image'), ('user.photos/evil.sh', PHOTO)):
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, 'w') as zf:
                zf.writestr('shop/config.json', '{}')
                zf.writestr(name, data)
            with self.on(self.new), self.assertRaises(ValueError):
                panel._restore_backup_zip(buf.getvalue())
            self.assertEqual(os.listdir(os.path.join(self.new, 'templates')), [])
            self.assertFalse(os.path.exists(os.path.join(self.new, 'images')))

    def test_oversized_backup_is_refused(self):
        with self.on(self.old), mock.patch.object(panel, 'MAX_RESTORE', 10), self.assertRaises(ValueError):
            panel._build_backup_zip()


if __name__ == '__main__':
    unittest.main()
