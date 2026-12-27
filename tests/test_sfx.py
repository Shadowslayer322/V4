import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import cv2
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from preparacion import build_units, corrected_mask
from flujo import export_all, geometry_signature
from koharu_layout import Region


class SfxTests(unittest.TestCase):
    def test_sfx_joined_to_narration_removes_only_sfx_pixels(self):
        rgb = np.full((150,250,3),255,np.uint8)
        labels = np.zeros((150,250),np.int32)
        labels[50:80,20:60] = 1
        labels[50:100,150:190] = 1
        rgb[labels > 0] = 0
        regions = [dict(id=1,bbox=[20,50,190,100],selected=True,text='',source='detector')]
        layout = [Region('onomatopeya',.9,(15,45,65,85),np.ones((40,50),np.uint8)),
                  Region('texto',.9,(145,45,195,105),np.ones((60,50),np.uint8))]
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder)/'raw.png'
            Image.fromarray(rgb).save(source)
            before = labels.copy()
            with patch('ballons_adapter.detect_page_globes',return_value=layout):
                project = export_all(Path(folder)/'out',source,rgb,labels,regions)
            mask = np.array(Image.open(Path(folder)/'out/mascara.png'))
            self.assertFalse(mask[47:83,17:63].any())
            self.assertTrue(mask[50:100,150:190].all())
            self.assertTrue(project['units'][0]['selected'])
            self.assertEqual(project['units'][0]['text_bbox'],[150,50,190,100])
            np.testing.assert_array_equal(labels,before)

    def test_japanese_and_english_external_sfx_excluded_but_dialogue_and_inner_sfx_kept(self):
        rgb = np.full((300,600,3),255,np.uint8)
        labels = np.zeros((300,600),np.int32)
        boxes = [(20,100,80,150),(120,100,180,150),(240,100,300,150),(480,100,520,150)]
        regions, layout = [], []
        for i,(box,text,kind) in enumerate(zip(boxes,['ドン','BANG','Narration','BOOM'],
                                                ['onomatopeya','onomatopeya','texto','onomatopeya']),1):
            a,b,c,d = box
            labels[b:d,a:c] = i
            rgb[b:d,a:c] = 0
            regions.append(dict(id=i,bbox=list(box),selected=True,text=text,source='detector'))
            layout.append(Region(kind,.95,box,np.ones((d-b,c-a),np.uint8)))
        balloon = np.zeros(labels.shape,np.uint8)
        cv2.ellipse(balloon,(500,130),(65,90),0,0,360,1,-1)
        layout.append(Region('globo',.99,(0,0,600,300),balloon))
        before = labels.copy()
        with patch('ballons_adapter.detect_page_globes',return_value=layout):
            units = build_units(rgb,labels,regions)
        self.assertEqual([r['selected'] for r in regions],[False,False,True,True])
        self.assertEqual([u['selected'] for u in units],[False,False,True,True])
        np.testing.assert_array_equal(labels,before)
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder)/'raw.png'
            Image.fromarray(rgb).save(source)
            out = Path(folder)/'page'
            with patch('flujo.build_units',side_effect=AssertionError('No repetir modelo')):
                export_all(out,source,rgb,labels,regions,units=units,signature=geometry_signature(labels,regions))
            mask = np.array(Image.open(out/'mascara.png'))
            self.assertFalse(mask[100:150,20:80].any())
            self.assertFalse(mask[100:150,120:180].any())
            self.assertTrue(mask[100:150,240:300].any())
            self.assertTrue(mask[100:150,480:520].any())
            self.assertFalse((out/'lienzos/texto_0001.png').exists())
            self.assertFalse((out/'lienzos/texto_0002.png').exists())

    def test_competing_dialogue_classification_is_not_excluded(self):
        rgb = np.full((100,100,3),255,np.uint8)
        labels = np.zeros((100,100),np.int32)
        labels[20:60,20:60] = 1
        regions = [dict(id=1,bbox=[20,20,60,60],selected=True,text='')]
        layout = [Region(kind,.9,(20,20,60,60),np.ones((40,40),np.uint8))
                  for kind in ('onomatopeya','texto')]
        with patch('ballons_adapter.detect_page_globes',return_value=layout):
            build_units(rgb,labels,regions)
        self.assertTrue(regions[0]['selected'])

    def test_external_sfx_around_text_preserves_the_protected_interior(self):
        rgb = np.full((120, 120, 3), 255, np.uint8)
        labels = np.zeros((120, 120), np.int32)
        labels[20:100, 20:100] = 1
        rgb[labels == 1] = 0
        regions = [dict(id=1, bbox=[20, 20, 100, 100], selected=True, text='')]
        layout = [
            Region('onomatopeya', .9, (15, 15, 105, 105), np.ones((90, 90), np.uint8)),
            Region('texto', .9, (43, 43, 77, 77), np.ones((34, 34), np.uint8)),
        ]
        with patch('ballons_adapter.detect_page_globes', return_value=layout):
            unit, = build_units(rgb, labels, regions)
        mask, _ = corrected_mask(rgb, labels, unit, 3)
        self.assertTrue(unit['selected'])
        self.assertTrue(mask[43:77, 43:77].all())
        self.assertFalse(mask[25:39, 25:39].any())
