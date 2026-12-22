import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '.agents/skills/yt-2d-explainer/scripts'))
import render_2d

class Baseline(unittest.TestCase):
    def test_legacy_sync(self):
        import json
        with TemporaryDirectory() as tmp:
            p = Path(tmp)
            render_2d.sync_script_json(p, {'beats': [{'text': 'Example narration', 'gap': 0.5}]})
            self.assertEqual(json.loads((p/'script.json').read_text())['lines'], [{'text':'Example narration','gap':0.5}])
    def test_srt_rollover(self):
        self.assertEqual(render_2d.fmt_srt_time(59.9999), '00:01:00,000')
