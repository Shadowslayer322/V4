import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import cv2
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from flujo import detect_all, export_all


class Engine:
    def detect(self, rgb, threshold, giant, progress):
        labels = np.zeros(rgb.shape[:2], np.int32)
        labels[50:70, 65:85] = 1
        return np.zeros_like(labels, np.float32), labels, [
            dict(id=1, bbox=[65,50,85,70], selected=True, text='', source='detector')]


class UnifiedTests(unittest.TestCase):
    def setUp(self):
        from koharu_layout import Region
        mask = np.zeros((120,150),np.uint8)
        cv2.ellipse(mask,(75,60),(30,34),0,0,360,1,-1)
        mock = patch('ballons_adapter.detect_page_globes', return_value=[Region('globo',.95,(0,0,150,120),mask)])
        mock.start()
        self.addCleanup(mock.stop)

    def test_single_detection_and_export_include_text_and_balloon(self):
        rgb = np.full((120,150,3),255,np.uint8)
        cv2.ellipse(rgb,(75,60),(30,34),0,0,360,(0,0,0),2)
        rgb[50:70,65:85] = 0
        before = rgb.copy()
        _, labels, regions, units, signature = detect_all(Engine(), rgb)
        self.assertTrue(units[0]['balloon_polygon'])
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder)/'source.png'
            Image.fromarray(rgb).save(source)
            output = Path(folder)/'page'
            regions[0]['text'] = 'Lectura nueva'
            with patch('flujo.build_units', side_effect=AssertionError('No repetir deteccion')):
                project = export_all(output, source, rgb, labels, regions, units=units, signature=signature)
            self.assertEqual(project['units'][0]['source_text'], 'Lectura nueva')
            self.assertEqual(len(json.loads((output/'globos.json').read_text())['globes']), 1)
            for name in ('mascara.png', 'revision_lienzos.png', 'lienzos.json', 'proyecto_ps.json'):
                self.assertTrue((output/name).exists(), name)
            np.testing.assert_array_equal(rgb, before)

    def test_manual_label_changes_invalidate_cached_geometry(self):
        rgb = np.full((120,150,3),255,np.uint8)
        _, labels, regions, units, signature = detect_all(Engine(), rgb)
        labels[51,66] = 0
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder)/'source.png'
            Image.fromarray(rgb).save(source)
            from preparacion import build_units
            with patch('flujo.build_units', wraps=build_units) as rebuild:
                export_all(Path(folder)/'page', source, rgb, labels, regions, units=units, signature=signature)
                rebuild.assert_called_once()
