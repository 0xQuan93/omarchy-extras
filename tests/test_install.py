import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('installer', ROOT/'install.py')
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class InstallTests(unittest.TestCase):
    def test_merge_preserves_settings_and_is_idempotent(self):
        original = {'idle': {'lock': 600}, 'bar': {'layout': {'left': [{'id':'omarchy.menu'}], 'right': []}}}
        result = installer.configure(original, ['toonami', 'notifications', 'wavewarz'], Path('/tmp/config'))
        first = json.dumps(result, sort_keys=True)
        self.assertEqual(result['idle'], {'lock':600})
        self.assertEqual(result['bar']['layout']['left'][0], {'id':'omarchy.menu'})
        installer.configure(result, ['toonami', 'notifications', 'wavewarz'], Path('/tmp/config'))
        self.assertEqual(json.dumps(result, sort_keys=True), first)
        self.assertIn('omarchy.notifications', result['disabledPlugins'])

    def test_preview_install_backup_and_preserved_readings(self):
        with tempfile.TemporaryDirectory(prefix='extras test ') as temp:
            home = Path(temp)
            config = home/'config/omarchy'
            config.mkdir(parents=True)
            shell = config/'shell.json'
            original = json.dumps({'idle': {'lock': 601}, 'bar': {'layout': {'left': [], 'right': []}}})
            shell.write_text(original)
            env = dict(os.environ, HOME=temp, XDG_CONFIG_HOME=str(home/'config'),
                       XDG_DATA_HOME=str(home/'data'), XDG_STATE_HOME=str(home/'state'))
            command = [sys.executable, str(ROOT/'install.py'), 'dashboard', 'theme', '--no-start']
            subprocess.run(command, env=env, check=True, capture_output=True)
            self.assertFalse((home/'data').exists())
            self.assertEqual(shell.read_text(), original)
            subprocess.run(command+['--apply'], env=env, check=True, capture_output=True)
            installed = home/'data/omarchy-extras'
            readings = installed/'dashboard/wanderer/readings.json'
            readings.write_text('[{"title":"My private reading"}]')
            subprocess.run(command+['--apply'], env=env, check=True, capture_output=True)
            self.assertIn('My private reading', readings.read_text())
            self.assertEqual(json.loads(shell.read_text())['idle']['lock'],601)
            self.assertEqual(len(json.loads(shell.read_text())['bar']['layout']['left']),1)
            manifests = list((home/'state/omarchy-extras/backups').glob('*/manifest.json'))
            saved = [row for f in manifests for row in json.loads(f.read_text()) if row['path']==str(shell) and row['backup']]
            self.assertTrue(any(Path(r['backup']).read_text()==original for r in saved))
            unit=(home/'config/systemd/user/quan-dashboard.service').read_text()
            self.assertIn('"'+str(installed/'dashboard/server.py')+'"',unit)
            self.assertFalse((home/'config/hypr').exists())

    def test_dependencies(self):
        self.assertEqual(installer.selection(['weather']), ['dashboard', 'weather'])
        self.assertIn('dashboard',installer.selection(['wanderer']))
        self.assertEqual(installer.removal_selection(['weather']), ['weather'])
        self.assertEqual(installer.removal_selection(['dashboard']), ['dashboard', 'wanderer', 'weather'])
        self.assertEqual(installer.removal_selection(['all']), list(installer.COMPONENTS))

    def test_deconfigure_restores_stock_notifications_and_preserves_others(self):
        data = {
            'idle': {'lock': 600},
            'bar': {'layout': {
                'left': [{'id': 'omarchy.menu'}, {'id': 'oxquan.toonami', 'type': 'qml', 'source': '/x'}],
                'right': [{'id': 'oxquan.wavewarz'}],
            }},
            'plugins': [{'id': 'oxquan.notifications'}, {'id': 'oxquan.wavewarz'}, {'id': 'oxquan.wanderer'}],
            'disabledPlugins': ['omarchy.notifications', 'someone.else'],
        }
        result = installer.deconfigure(data, ['toonami', 'notifications', 'wavewarz'])
        self.assertEqual(result['idle'], {'lock': 600})
        self.assertEqual(result['bar']['layout']['left'], [{'id': 'omarchy.menu'}])
        self.assertEqual(result['bar']['layout']['right'], [])
        self.assertEqual(result['plugins'], [{'id': 'oxquan.wanderer'}])
        self.assertEqual(result['disabledPlugins'], ['someone.else'])
        again = json.dumps(result, sort_keys=True)
        installer.deconfigure(result, ['toonami', 'notifications', 'wavewarz'])
        self.assertEqual(json.dumps(result, sort_keys=True), again)

    def test_remove_preview_and_apply_preserves_user_files(self):
        with tempfile.TemporaryDirectory(prefix='extras remove ') as temp:
            home = Path(temp)
            config = home/'config/omarchy'
            config.mkdir(parents=True)
            shell = config/'shell.json'
            shell.write_text(json.dumps({'idle': {'lock': 602}, 'bar': {'layout': {'left': [{'id': 'omarchy.menu'}], 'right': []}}}))
            env = dict(os.environ, HOME=temp, XDG_CONFIG_HOME=str(home/'config'),
                       XDG_DATA_HOME=str(home/'data'), XDG_STATE_HOME=str(home/'state'))
            install = [sys.executable, str(ROOT/'install.py'), 'dashboard', 'notifications', 'theme', '--no-start', '--apply']
            subprocess.run(install, env=env, check=True, capture_output=True)
            installed = home/'data/omarchy-extras'
            readings = installed/'dashboard/wanderer/readings.json'
            readings.write_text('[{"title":"Keep me"}]')
            settings = installed/'dashboard/settings.json'
            settings.write_text('{"city":"KeepCity","units":"metric","news":[]}')
            history = home/'state/omarchy/notifications/history/note.json'
            history.parent.mkdir(parents=True)
            history.write_text('{"title":"saved toast"}')
            preview = subprocess.run(
                [sys.executable, str(ROOT/'install.py'), 'dashboard', 'notifications', 'theme', '--remove', '--no-start'],
                env=env, check=True, capture_output=True, text=True)
            self.assertIn('Preview only', preview.stdout)
            self.assertTrue((config/'plugins/oxquan.home').is_dir())
            self.assertTrue((config/'themes/regalia-89').exists())
            subprocess.run(
                [sys.executable, str(ROOT/'install.py'), 'dashboard', 'notifications', 'theme', '--remove', '--no-start', '--apply'],
                env=env, check=True, capture_output=True)
            data = json.loads(shell.read_text())
            self.assertEqual(data['idle']['lock'], 602)
            self.assertEqual(data['bar']['layout']['left'], [{'id': 'omarchy.menu'}])
            self.assertNotIn('oxquan.home', [e.get('id') for e in data['bar']['layout']['left']])
            self.assertEqual(data.get('plugins', []), [])
            self.assertNotIn('omarchy.notifications', data.get('disabledPlugins', []))
            self.assertFalse((config/'plugins/oxquan.home').exists())
            self.assertFalse((config/'plugins/oxquan.wanderer').exists())
            self.assertFalse((config/'plugins/oxquan.weather').exists())
            self.assertFalse((config/'plugins/oxquan.notifications').exists())
            self.assertFalse((config/'themes/regalia-89').exists())
            self.assertFalse((home/'config/systemd/user/quan-dashboard.service').exists())
            self.assertEqual(readings.read_text(), '[{"title":"Keep me"}]')
            self.assertEqual(settings.read_text(), '{"city":"KeepCity","units":"metric","news":[]}')
            self.assertFalse((installed/'dashboard/server.py').exists())
            self.assertEqual(history.read_text(), '{"title":"saved toast"}')
            # Idempotent second remove and reinstall can reuse preserved settings.
            subprocess.run(
                [sys.executable, str(ROOT/'install.py'), 'all', '--remove', '--no-start', '--apply'],
                env=env, check=True, capture_output=True)
            subprocess.run(install, env=env, check=True, capture_output=True)
            self.assertIn('KeepCity', (installed/'dashboard/settings.json').read_text())
            self.assertIn('Keep me', readings.read_text())

    def test_clear_tree_survives_nested_empty_dirs(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)/'dashboard'
            cache = root/'__pycache__'
            nested = cache/'nested'
            nested.mkdir(parents=True)
            (nested/'mod.pyc').write_bytes(b'\0')
            (root/'settings.json').write_text('{"city":"X"}')
            (root/'server.py').write_text('print(1)')
            installer.clear_tree(root, frozenset({'settings.json'}))
            self.assertTrue((root/'settings.json').is_file())
            self.assertFalse((root/'server.py').exists())
            self.assertFalse(cache.exists())

    def test_remove_wanderer_keeps_shared_web_assets(self):
        with tempfile.TemporaryDirectory(prefix='extras wanderer ') as temp:
            home = Path(temp)
            config = home/'config/omarchy'
            config.mkdir(parents=True)
            shell = config/'shell.json'
            shell.write_text(json.dumps({'idle': {'lock': 603}, 'bar': {'layout': {'left': [], 'right': []}}}))
            env = dict(os.environ, HOME=temp, XDG_CONFIG_HOME=str(home/'config'),
                       XDG_DATA_HOME=str(home/'data'), XDG_STATE_HOME=str(home/'state'))
            # Dashboard alone already installs shared /wanderer/ web assets; seed the
            # desktop plugin entry without needing chromium/hyprctl for this case.
            subprocess.run(
                [sys.executable, str(ROOT/'install.py'), 'dashboard', '--no-start', '--apply'],
                env=env, check=True, capture_output=True)
            plugin = config/'plugins/oxquan.wanderer'
            plugin.mkdir(parents=True)
            (plugin/'Desktop.qml').write_text('// seeded')
            data = json.loads(shell.read_text())
            data.setdefault('plugins', []).append({'id': 'oxquan.wanderer'})
            shell.write_text(json.dumps(data, indent=2)+'\n')
            installed = home/'data/omarchy-extras'
            index = installed/'dashboard/wanderer/index.html'
            app = installed/'dashboard/wanderer/app.js'
            style = installed/'dashboard/wanderer/style.css'
            marker = index.read_text()
            self.assertTrue(plugin.is_dir())
            subprocess.run(
                [sys.executable, str(ROOT/'install.py'), 'wanderer', '--remove', '--no-start', '--apply'],
                env=env, check=True, capture_output=True)
            data = json.loads(shell.read_text())
            self.assertFalse(plugin.exists())
            self.assertNotIn('oxquan.wanderer', [p.get('id') for p in data.get('plugins', [])])
            self.assertTrue((config/'plugins/oxquan.home').is_dir())
            self.assertIn('oxquan.home', [e.get('id') for e in data['bar']['layout']['left']])
            self.assertEqual(index.read_text(), marker)
            self.assertTrue(app.is_file())
            self.assertTrue(style.is_file())
            self.assertTrue((installed/'dashboard/server.py').is_file())

    def test_bar_helpers_use_python3(self):
        import re
        pattern = re.compile(r'/usr/bin/python(?!3)')
        for path in (ROOT/'dashboard/plugin/BarWidget.qml', ROOT/'weather/plugin/BarWidget.qml'):
            text = path.read_text()
            self.assertIn('/usr/bin/python3', text)
            self.assertIsNone(pattern.search(text), f'{path.name} still invokes bare /usr/bin/python')
        weather_plugin = ROOT/'weather/plugin'
        self.assertTrue((weather_plugin/'BarWidget.qml').is_file())
        self.assertFalse((weather_plugin/'Panel.qml').exists())
        self.assertFalse((weather_plugin/'Model.js').exists())
        manifest = json.loads((weather_plugin/'manifest.json').read_text())
        self.assertNotIn('settingsForm', manifest.get('barWidget', {}))

    def test_plugin_module_names_match_oxquan_ids(self):
        weather = (ROOT/'weather/plugin/BarWidget.qml').read_text()
        radio = (ROOT/'radio/plugin/BarWidget.qml').read_text()
        self.assertIn('moduleName: "oxquan.weather"', weather)
        self.assertNotIn('moduleName: "omarchy.weather"', weather)
        self.assertIn('moduleName: "oxquan.media"', radio)
        self.assertNotIn('moduleName: "omarchy.media"', radio)
        self.assertIn('firstPartyServiceFor("omarchy.media")', radio)
        self.assertEqual(json.loads((ROOT/'weather/plugin/manifest.json').read_text())['id'], 'oxquan.weather')
        self.assertEqual(json.loads((ROOT/'radio/plugin/manifest.json').read_text())['id'], 'oxquan.media')

    def test_installer_accepts_fedora_style_mpris_path(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            mpris = root/'usr/lib64/mpv/mpris.so'
            mpris.parent.mkdir(parents=True)
            mpris.write_text('fake')
            candidates = tuple(str(root/path.lstrip('/')) for path in (
                'usr/lib/mpv-mpris/mpris.so',
                'usr/lib64/mpv-mpris/mpris.so',
                'usr/lib64/mpv/mpris.so',
                'usr/lib/mpv/mpris.so',
                'etc/mpv/scripts/mpris.so',
            ))
            self.assertTrue(any(Path(path).is_file() for path in candidates))
            self.assertEqual(
                next(path for path in candidates if Path(path).is_file()),
                str(mpris))

if __name__ == '__main__':
    unittest.main()
