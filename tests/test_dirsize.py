import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import dirsize


class HumanSizeTest(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(dirsize.human_size(0), '0 B')

    def test_binary_units(self):
        self.assertEqual(dirsize.human_size(1023), '1023 B')
        self.assertEqual(dirsize.human_size(1024), '1.0 KiB')
        self.assertEqual(dirsize.human_size(1536), '1.5 KiB')
        self.assertEqual(dirsize.human_size(1048576), '1.0 MiB')

    def test_negative_rejected(self):
        with self.assertRaises(ValueError):
            dirsize.human_size(-1)


class ScanTest(unittest.TestCase):
    def test_immediate_children_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            alpha = root / 'alpha'
            alpha.mkdir()
            (alpha / 'one.bin').write_bytes(b'a' * 10)
            nested = alpha / 'nested'
            nested.mkdir()
            (nested / 'two.bin').write_bytes(b'b' * 20)
            beta = root / 'beta'
            beta.mkdir()
            (beta / 'three.bin').write_bytes(b'c' * 5)
            (root / 'loose.txt').write_bytes(b'd' * 100)
            rows = dirsize.scan(root)
            by_name = {row.name: row for row in rows}
            self.assertEqual(set(by_name), {'alpha', 'beta'})
            self.assertEqual(by_name['alpha'].files, 2)
            self.assertEqual(by_name['alpha'].bytes, 30)
            self.assertEqual(by_name['beta'].bytes, 5)

    def test_symlinked_child_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            real = root / 'real'
            real.mkdir()
            (real / 'a.bin').write_bytes(b'x' * 4)
            link = root / 'linked'
            try:
                link.symlink_to(real, target_is_directory=True)
            except OSError:
                self.skipTest('symlinks unavailable')
            names = [row.name for row in dirsize.scan(root)]
            self.assertEqual(names, ['real'])


class FormatTest(unittest.TestCase):
    def test_empty_table(self):
        self.assertEqual(dirsize.format_rows([]), 'No child directories found.')

    def test_table_contains_names(self):
        rows = [dirsize.DirSize('src', Path('/tmp/src'), 2, 1536)]
        text = dirsize.format_rows(rows, human=True)
        self.assertIn('src', text)
        self.assertIn('1.5 KiB', text)


class JsonTest(unittest.TestCase):
    def test_plain_payload(self):
        rows = [dirsize.DirSize('src', Path('/tmp/src'), 1, 2048)]
        payload = json.loads(dirsize.rows_to_json(rows))
        self.assertEqual(payload[0]['bytes'], 2048)
        self.assertNotIn('human', payload[0])

    def test_human_payload(self):
        rows = [dirsize.DirSize('src', Path('/tmp/src'), 1, 2048)]
        payload = json.loads(dirsize.rows_to_json(rows, human=True))
        self.assertEqual(payload[0]['human'], '2.0 KiB')


class MainTest(unittest.TestCase):
    def test_missing_path_returns_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / 'absent'
            code = dirsize.main([str(missing)])
            self.assertEqual(code, 1)

    def test_min_bytes_filters(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            small = root / 'small'
            small.mkdir()
            (small / 'a').write_bytes(b'a')
            large = root / 'large'
            large.mkdir()
            (large / 'b').write_bytes(b'b' * 10)
            out = io.StringIO()
            with redirect_stdout(out):
                code = dirsize.main([str(root), '--min-bytes', '5'])
            self.assertEqual(code, 0)
            self.assertIn('large', out.getvalue())
            self.assertNotIn('small', out.getvalue())
