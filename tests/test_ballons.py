import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import cv2
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from preparacion import build_units
from koharu_layout import Region
from flujo import export_all


class IndependentBalloonTests(unittest.TestCase):
    def test_missing_or_bad_text_does_not_change_model_instances(self):
        rgb = np.full((200,300,3),255,np.uint8)
        mask = np.zeros((200,300),np.uint8)
        cv2.ellipse(mask,(220,90),(60,75),0,0,360,1,-1)
        prediction = [Region('globo',.91,(0,0,300,200),mask),
                      Region('texto',.99,(0,0,300,200),np.ones_like(mask))]
        labels = np.zeros((200,300),np.int32)
        labels[70:110,210:230] = 1
        region = dict(id=1,bbox=[210,70,230,110],selected=True,text='')
        with patch('ballons_adapter.detect_page_globes', return_value=prediction) as detect:
            good = build_units(rgb,labels,[region])
            empty = build_units(rgb,np.zeros_like(labels),[])
            wrong = build_units(rgb,np.ones_like(labels),[dict(region,bbox=[0,0,300,200])])
        self.assertEqual(detect.call_count,3)
        for call in detect.call_args_list:
            self.assertEqual(len(call.args),1)
            np.testing.assert_array_equal(call.args[0],rgb)
        for units in (empty,wrong):
            self.assertEqual(good.balloon_instances[0]['polygon'],units.balloon_instances[0]['polygon'])
        self.assertTrue(good[0]['balloon_polygon'])
        self.assertIsNone(wrong[0]['balloon_polygon'])
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder)/'raw.png'
            Image.fromarray(rgb).save(source)
            with patch('ballons_adapter.detect_page_globes', return_value=prediction):
                project = export_all(Path(folder)/'page',source,rgb,np.zeros_like(labels),[])
            self.assertEqual(len(project['balloon_instances']),1)
            self.assertTrue(project['balloon_instances'][0]['needs_text_review'])
            self.assertTrue((Path(folder)/'page/globos_detectados/globo_000.png').exists())
            a,b,c,d = project['balloon_instances'][0]['bbox']
            saved = np.array(Image.open(Path(folder)/'page/globos_detectados/globo_000.png'))
            np.testing.assert_array_equal(saved,mask[b:d,a:c]*255)

    def test_page_edge_balloon_is_retained(self):
        rgb = np.full((200,300,3),255,np.uint8)
        mask = np.zeros((200,300),np.uint8)
        cv2.ellipse(mask,(290,90),(50,70),0,0,360,1,-1)
        labels = np.zeros((200,300),np.int32)
        labels[70:100,275:285] = 1
        with patch('ballons_adapter.detect_page_globes',return_value=[Region('globo',.9,(0,0,300,200),mask)]):
            units = build_units(rgb,labels,[dict(id=1,bbox=[275,70,285,100],selected=True,text='')])
        self.assertTrue(units[0]['balloon_polygon'])
        self.assertEqual(units.balloon_instances[0]['bbox'][2],300)
