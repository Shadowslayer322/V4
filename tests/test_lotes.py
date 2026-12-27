from pathlib import Path
import json
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lotes import run_batch, output_lock


class FakeEngine:
    def __init__(self, folder):
        self.models = folder
        (folder / 'manga-text-mask-shin3.onnx').write_bytes(b'test model')
        self.calls = 0

    def detect(self, rgb, threshold, giant, progress):
        self.calls += 1
        labels = np.zeros(rgb.shape[:2], np.int32)
        labels[0:5, 0:8] = 1
        labels[12:16, 15:22] = 2
        return np.zeros_like(labels, np.float32), labels, [
            dict(id=1, bbox=[0, 0, 8, 5], selected=True, source='detector', text=''),
            dict(id=2, bbox=[15, 12, 22, 16], selected=False, source='detector', text='')]


class BatchTests(unittest.TestCase):
    def test_joint_geometry_does_not_depend_on_individual_crop_option(self):
        self.image('001.png')
        result = self.run_batch(individual=False)
        self.assertEqual(result['done'], 1)
        page = self.output / 'paginas/001.png'
        for name in ('proyecto_ps.json', 'globos.json', 'mascara.png'):
            self.assertTrue((page / name).is_file(), name)

    def setUp(self):
        mock = patch('ballons_adapter.detect_page_globes', return_value=[])
        mock.start()
        self.addCleanup(mock.stop)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / 'input'
        self.source.mkdir()
        self.output = self.root / 'out'
        self.engine = FakeEngine(self.root)

    def image(self, name):
        path = self.source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.new('RGB', (30, 24), 'white').save(path)
        return path

    def run_batch(self, **kwargs):
        kwargs.setdefault('minimal',False)
        return run_batch(self.source, self.output, engine=self.engine, **kwargs)

    def test_resume_failure_and_same_stem_extensions(self):
        self.image('cap01/001.png')
        self.image('cap01/001.jpg')
        bad = self.source / 'roto.jpg'
        bad.write_bytes(b'not an image')
        first = self.run_batch()
        self.assertEqual((first['done'], first['failed']), (2, 1))
        self.image('roto.jpg')
        second = self.run_batch()
        self.assertEqual((second['done'], second['skipped'], second['failed']), (1, 2, 0))
        self.assertEqual(self.engine.calls, 3)
        self.assertTrue((self.output / 'paginas/cap01/001.png/completo.json').is_file())
        self.assertTrue((self.output / 'paginas/cap01/001.jpg/completo.json').is_file())

    def test_changed_source_settings_or_damaged_output_reprocess(self):
        source = self.image('001.png')
        self.run_batch()
        mask = self.output / 'paginas/001.png/mascara.png'
        mask.write_bytes(b'corrupt')
        self.assertEqual(self.run_batch()['done'], 1)
        self.assertEqual(self.run_batch(padding=4)['done'], 1)
        Image.new('RGB', (31, 24), 'black').save(source)
        self.assertEqual(self.run_batch(padding=4)['done'], 1)

    def test_cropped_canvas_matches_page_mask_and_excludes_other_text(self):
        self.image('001.png')
        self.run_batch()
        page = self.output / 'paginas/001.png'
        payload = json.loads((page / 'lienzos.json').read_text(encoding='utf-8'))
        self.assertEqual(len(payload['canvases']), 1)
        entry = payload['canvases'][0]
        self.assertEqual(entry['offset'], [0, 0])
        a, b, c, d = entry['bbox']
        with Image.open(page / 'mascara.png') as image:
            full = np.array(image)
        with Image.open(page / entry['mask']) as image:
            small = np.array(image)
        np.testing.assert_array_equal(small, full[b:d, a:c])
        self.assertEqual(full[13, 17], 0)

    def test_joined_spread_is_one_rtl_page_and_hashes_both_halves(self):
        pattern = np.tile(np.repeat([255, 70, 147, 249, 13, 210, 51, 79], 24)[:, None], (1, 90))
        whole = np.repeat(pattern[:, :, None], 3, axis=2).astype(np.uint8)
        whole[30:45, 8:19] = 5
        whole[70:85, 72:83] = 20
        Image.fromarray(whole[:, 45:]).save(self.source / '001.png')
        second = self.source / '002.png'
        Image.fromarray(whole[:, :45]).save(second)
        self.image('003.png')
        result = self.run_batch(minimal=True)
        self.assertEqual((result['source_pages'], result['done']), (3, 2))
        self.assertEqual(result['spreads'], {'001.png': '002.png'})
        page = self.output / 'paginas/001.png'
        project = json.loads((page / 'revision.json').read_bytes())
        self.assertEqual(project['spread']['page_width'], 45)
        np.testing.assert_array_equal(np.asarray(Image.open(page / 'raw.png')), whole)
        self.assertEqual(self.run_batch(minimal=True)['skipped'], 2)
        whole[30:45, 8:19] = 42
        Image.fromarray(whole[:, :45]).save(second)
        self.assertEqual(self.run_batch(minimal=True)['done'], 1)

    def test_bright_spread_joins_when_seam_continues_and_rejects_unrelated_pages(self):
        from lotes import plan_pages
        whole = np.full((410, 120, 3), 255, np.uint8)
        # Mostly white background with ~12% dark strokes and ~28% soft tone crossing seam (x=60).
        whole[200:250, 40:80] = 20
        whole[250:320, 40:80] = 220
        p1 = self.source / '001.png'
        p2 = self.source / '002.png'
        Image.fromarray(whole[:, 60:]).save(p1)
        Image.fromarray(whole[:, :60]).save(p2)
        self.assertEqual(plan_pages([p1, p2], right_to_left=True), [(p1, p2)])

        # Unrelated bright page with dark block at a different height must NOT join.
        other = np.full((410, 60, 3), 255, np.uint8)
        other[30:80, 40:60] = 20
        other[80:150, 40:60] = 220
        p3 = self.source / '003.png'
        Image.fromarray(other).save(p3)
        self.assertEqual(plan_pages([p1, p3], right_to_left=True), [(p1, None), (p3, None)])

    def test_cancel_does_not_mark_pending_page_complete(self):
        self.image('001.png')
        cancel = threading.Event()
        def progress(event):
            cancel.set()
        result = self.run_batch(cancel=cancel, progress=progress)
        self.assertTrue(result['cancelled'])
        self.assertFalse((self.output / 'paginas/001.png/completo.json').exists())
        self.assertEqual(self.run_batch()['done'], 1)

    def test_output_within_source_is_not_reingested_and_exclusive_lock(self):
        self.image('001.png')
        self.output = self.source / 'resultados'
        self.assertEqual(self.run_batch()['total'], 1)
        self.assertEqual(self.run_batch()['total'], 1)
        with output_lock(self.output):
            with self.assertRaises(RuntimeError):
                self.run_batch()

    def test_reviewed_page_is_preserved_and_protected_when_damaged(self):
        from preparacion import apply_review, sha
        self.image('001.png');self.run_batch()
        page=self.output/'paginas/001.png'
        project=json.loads((page/'proyecto_ps.json').read_text(encoding='utf-8'))
        patch=dict(base_sha256=sha(page/'proyecto_ps.json'),image_sha256=project['image_sha256'],
                   coverage_reviewed=True,changes=[dict(action='approve',id=u['id']) for u in project['units']])
        correction=self.root/'correction.json';correction.write_text(json.dumps(patch))
        apply_review(page,correction)
        self.assertEqual(self.run_batch(padding=4)['skipped'],1)
        (page/'mascara.png').write_bytes(b'broken')
        self.assertEqual(self.run_batch(padding=4)['failed'],1)
        self.assertEqual(self.engine.calls,1)


if __name__ == '__main__':
    unittest.main()
