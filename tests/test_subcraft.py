"""Automated test suite for SubCraft (stdlib unittest only)."""
import io, json, os, py_compile, shutil, subprocess, sys, tempfile, time, unittest, urllib.error, urllib.request, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'panel'))


class TestStaticAndBuild(unittest.TestCase):
    def test_py_compile(self):
        py_compile.compile(os.path.join(ROOT, 'panel', 'panel.py'), doraise=True)
        py_compile.compile(os.path.join(ROOT, 'build.py'), doraise=True)

    def test_go_template_tags_intact(self):
        raw = open(os.path.join(ROOT, 'src', 'sub.src.html'), encoding='utf-8').read()
        for tag in (
            '{{ .totalByte }}', '{{ .downloadByte }}', '{{ .uploadByte }}',
            '{{ .expire }}', '{{ .lastOnline }}', '{{ range .links }}',
            '{{ .remained }}', '{{ .subUrl }}', '/*__SC_OPTS__*/{}',
            'data-i18n="tab_sub"', 'data-i18n="copy_sub"', 'SC_OPTS.country_texts',
        ):
            self.assertIn(tag, raw, f'Missing template marker: {tag}')

    def test_lite_mode_and_features_render(self):
        tmp = tempfile.mkdtemp()
        try:
            os.environ['APP_DIR'] = ROOT
            os.environ['THEME_DIR'] = tmp
            import panel
            base_cfg = panel.load_cfg()
            full_html = panel.render(base_cfg, write=False)
            self.assertGreater(len(full_html), 5_000_000)

            lite_cfg = dict(base_cfg, lite_mode=True)
            lite_html = panel.render(lite_cfg, write=False)
            self.assertLess(len(lite_html), 500_000)

            custom_cfg = dict(
                base_cfg,
                lite_mode=True,
                social={'support': 'https://t.me/sup', 'telegram': 'javascript:alert(1)', 'website': 'https://example.com'},
                tutorials=[{'title': 'تست آموزش', 'steps': ['گام ۱', 'گام ۲']}],
                country_texts={'آلمان': {'sub': 'برلین تست', 'fact': 'متن تست'}},
            )
            out = panel.render(custom_cfg, write=False)
            self.assertIn('https://t.me/sup', out)
            self.assertIn('https://example.com', out)
            self.assertNotIn('javascript:alert(1)', out)
            self.assertIn('تست آموزش', out)
            self.assertIn('برلین تست', out)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestLiveServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        for d in ('src', 'images', 'templates', 'panel', 'presets'):
            shutil.copytree(os.path.join(ROOT, d), os.path.join(cls.tmp, d))
        shutil.copy(os.path.join(ROOT, 'sub.html'), cls.tmp)
        cls.port = 8955
        cls.token = 'ci-test-token'
        env = dict(
            os.environ,
            APP_DIR=cls.tmp,
            THEME_DIR=os.path.join(cls.tmp, 'theme'),
            PANEL_TOKEN=cls.token,
            PANEL_PORT=str(cls.port),
            PYTHONUTF8='1',
        )
        cls.proc = subprocess.Popen(
            [sys.executable, os.path.join(cls.tmp, 'panel', 'panel.py')],
            env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        )
        cls.base = f'http://127.0.0.1:{cls.port}'
        for _ in range(50):
            try:
                urllib.request.urlopen(f'{cls.base}/api/health?token={cls.token}', timeout=5)
                return
            except Exception:
                time.sleep(0.2)
        raise RuntimeError('Panel server did not start')

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()
        cls.proc.communicate(timeout=5)
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def _get(self, path, headers=None):
        req = urllib.request.Request(self.base + path, headers=headers or {})
        return urllib.request.urlopen(req, timeout=20)

    def _post(self, path, data, headers=None):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        req = urllib.request.Request(self.base + path, data=body, headers=headers or {}, method='POST')
        return urllib.request.urlopen(req, timeout=20)

    def test_security_headers_and_bearer_auth(self):
        r = self._get('/api/health', headers={'Authorization': f'Bearer {self.token}'})
        self.assertEqual(r.headers.get('Server'), 'SubCraft')
        self.assertEqual(r.headers.get('Cache-Control'), 'no-store')
        self.assertEqual(r.headers.get('X-Content-Type-Options'), 'nosniff')
        self.assertTrue(json.loads(r.read().decode())['ok'])

    def test_backup_and_restore_zip_blocks_traversal(self):
        zbytes = self._get(f'/api/backup-zip?token={self.token}').read()
        with zipfile.ZipFile(io.BytesIO(zbytes), 'r') as zf:
            self.assertTrue(any(n.endswith('config.json') for n in zf.namelist()))

        # Valid restore succeeds
        res = json.loads(self._post(f'/api/restore-zip?token={self.token}', zbytes).read().decode())
        self.assertTrue(res['ok'])

        # Traversal ZIP must be rejected
        evil = io.BytesIO()
        with zipfile.ZipFile(evil, 'w') as zf:
            zf.writestr('../evil.txt', 'nope')
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self._post(f'/api/restore-zip?token={self.token}', evil.getvalue())
        self.assertEqual(ctx.exception.code, 400)

    def test_history_snapshots_and_restore(self):
        cfg = json.loads(self._get(f'/api/config?token={self.token}').read().decode())
        cfg['brand_name'] = 'Before Hist'
        self._post(f'/api/config?token={self.token}', cfg)
        cfg['brand_name'] = 'After Hist'
        self._post(f'/api/config?token={self.token}', cfg)

        hist = json.loads(self._get(f'/api/history?token={self.token}&name=default').read().decode())
        self.assertTrue(hist['ok'])
        self.assertGreaterEqual(len(hist['items']), 1)

        sid = hist['items'][0]['id']
        res = json.loads(self._post(f'/api/history-restore?token={self.token}', {'name': 'default', 'id': sid}).read().decode())
        self.assertTrue(res['ok'])
        restored = json.loads(self._get(f'/api/config?token={self.token}').read().decode())
        self.assertEqual(restored['brand_name'], 'Before Hist')


if __name__ == '__main__':
    unittest.main()
