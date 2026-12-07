import json
import unittest
from pathlib import Path

import dirsize


class JsonShapeTest(unittest.TestCase):
    def test_plain_payload_has_no_human_key(self):
        rows = [dirsize.DirSize('src', Path('/tmp/src'), 3, 4096)]
        payload = json.loads(dirsize.rows_to_json(rows))
        self.assertEqual(payload[0]['name'], 'src')
        self.assertEqual(payload[0]['files'], 3)
        self.assertNotIn('human', payload[0])

    def test_human_payload_includes_formatted_size(self):
        rows = [dirsize.DirSize('src', Path('/tmp/src'), 3, 4096)]
        payload = json.loads(dirsize.rows_to_json(rows, human=True))
        self.assertEqual(payload[0]['human'], '4.0 KiB')
