import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import radio


class RadioTests(unittest.TestCase):
    def test_find_mpris_prefers_arch_path_then_fedora(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            arch = root / 'usr/lib/mpv-mpris/mpris.so'
            fedora = root / 'usr/lib64/mpv/mpris.so'
            fedora.parent.mkdir(parents=True)
            fedora.write_bytes(b'fedora')
            candidates = (
                str(arch),
                str(root / 'usr/lib64/mpv-mpris/mpris.so'),
                str(fedora),
                str(root / 'usr/lib/mpv/mpris.so'),
                str(root / 'etc/mpv/scripts/mpris.so'),
            )
            self.assertEqual(radio.find_mpris(candidates), str(fedora))
            arch.parent.mkdir(parents=True)
            arch.write_bytes(b'arch')
            self.assertEqual(radio.find_mpris(candidates), str(arch))

    def test_find_mpris_falls_back_to_etc_scripts(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            etc = root / 'etc/mpv/scripts/mpris.so'
            etc.parent.mkdir(parents=True)
            etc.write_bytes(b'etc')
            candidates = (
                str(root / 'usr/lib/mpv-mpris/mpris.so'),
                str(root / 'usr/lib64/mpv/mpris.so'),
                str(etc),
            )
            self.assertEqual(radio.find_mpris(candidates), str(etc))
            self.assertIsNone(radio.find_mpris((str(root / 'missing.so'),)))

    def test_start_without_mpris_reports_clear_error(self):
        with tempfile.TemporaryDirectory() as temp:
            runtime = Path(temp)
            with patch.object(radio, 'runtime', runtime), patch.object(radio, 'socket_path', runtime/'quan-radio.sock'):
                with patch.object(radio, 'find_mpris', return_value=None):
                    with patch.object(radio, 'command', side_effect=OSError('offline')):
                        with patch('radio.subprocess.Popen') as popen:
                            with self.assertRaises(RuntimeError) as err:
                                with patch('sys.argv', ['radio.py', 'groovesalad']):
                                    radio.main()
                            self.assertIn('mpv-mpris', str(err.exception))
                            popen.assert_not_called()


if __name__ == '__main__':
    unittest.main()
