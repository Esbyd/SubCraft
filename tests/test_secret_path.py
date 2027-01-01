import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'panel'))
import panel
panel.BASE_PATH = 'aB3xY9kLmN2p'

class SecretPath(unittest.TestCase):
    def test_route(self):
        self.assertEqual(panel._route('/aB3xY9kLmN2p'), '/')
        self.assertEqual(panel._route('/aB3xY9kLmN2p/'), '/')
        self.assertEqual(panel._route('/aB3xY9kLmN2p/api/health'), '/api/health')
        self.assertIsNone(panel._route('/'))
        self.assertIsNone(panel._route('/api/health'))
        self.assertIsNone(panel._route('/wrongpath12/api/health'))
    def test_prefix(self):
        b = panel._prefix("fetch('/api/config') <link href=\"/assets/vazirmatn.css\"> `/images/x`")
        self.assertIn('/aB3xY9kLmN2p/api/config', b)
        self.assertIn('/aB3xY9kLmN2p/assets/vazirmatn.css', b)
        self.assertIn('/aB3xY9kLmN2p/images/x', b)
if __name__ == '__main__':
    unittest.main()
