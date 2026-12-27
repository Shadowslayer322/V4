import json
from pathlib import Path
import sys
import tempfile
import unittest
import cv2
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from preparacion import configure_typeo,polygon_mask,contour,bounding,write_project,sha
from motor import export_result


class ReconstructedTypeTests(unittest.TestCase):
    def test_page_edge_clips_reconstruction_without_moving_it_over_the_face(self):
        h,w=450,500
        mask=np.zeros((h,w),np.uint8)
        cv2.ellipse(mask,(480,145),(90,130),0,0,360,255,-1)
        unit=dict(kind='bubble_white',balloon_polygon=contour(mask),text_bbox=[450,65,498,225],
                  placement_bbox=[440,70,490,220])
        configure_typeo(unit,w,h,force=True)
        self.assertTrue(unit.get('typeo_reconstructed'))
        virtual=polygon_mask(unit['typeo_polygon'],w,h)
        a,b,c,d=bounding(virtual)
        self.assertGreater(a,350)
        self.assertEqual(c,w)
        self.assertGreater(unit['typeo_anchor'][0],450)
        self.assertTrue(np.all(virtual[65:225,450:498]))

    def test_unrelated_text_box_cannot_generate_a_page_sized_reconstruction(self):
        mask=np.zeros((500,500),np.uint8)
        cv2.ellipse(mask,(430,170),(50,110),0,0,360,255,-1)
        unit=dict(kind='bubble_white',balloon_polygon=contour(mask),text_bbox=[50,50,490,400],
                  placement_bbox=[410,100,450,240])
        configure_typeo(unit,500,500,force=True)
        self.assertTrue(unit.get('typeo_reconstruction_pending'))
        self.assertNotIn('typeo_polygon',unit)

    def test_tapered_balloon_gets_regular_virtual_area_and_white_outline(self):
        crop=np.array(Image.open(Path(__file__).parent/'fixtures/globo_grito_estrecho.png'))
        h,w=1100,900
        mask=np.zeros((h,w),np.uint8)
        ch,cw=crop.shape
        mask[100:100+ch,150:150+cw]=crop
        original_points=contour(mask)
        unit=dict(id='texto_0001',source_ids=[1],kind='bubble_white',selected=True,reviewed=False,
                  text_bbox=[351,250,517,728],placement_bbox=[400,300,500,500],
                  balloon_polygon=original_points,source_text='',translation=None)
        configure_typeo(unit,w,h)
        self.assertTrue(unit['typeo_reconstructed'])
        self.assertEqual(unit['balloon_polygon'],original_points)
        self.assertEqual(unit['placement_bbox'],[400,300,500,500])
        virtual=polygon_mask(unit['typeo_polygon'],w,h)
        a,b,c,d=unit['text_bbox']
        self.assertTrue(np.all(virtual[b:d,a:c]))
        self.assertGreater(unit['typeo_over_art_pixels'],0)
        self.assertEqual(unit['typeo_style']['stroke']['color'],'#FFFFFF')
        self.assertEqual(unit['typeo_style']['stroke']['position'],'outside')
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            rgb=np.full((h,w,3),255,np.uint8)
            labels=np.zeros((h,w),np.int32);labels[b:d,a:c]=1;rgb[b:d,a:c]=0
            source=root/'raw.png';Image.fromarray(rgb).save(source)
            page=root/'page'
            export_result(page,source,rgb,labels,[dict(id=1,bbox=[a,b,c,d],selected=True,text='',source='detector')])
            # Save immutable detector references as normal preparation does.
            import shutil
            shutil.copy2(page/'seleccion.npz',page/'deteccion_original.npz')
            project=dict(image=str(source),image_sha256=sha(source),width=w,height=h,padding=3,units=[unit])
            write_project(page,project,rgb,labels)
            before=sha(page/'mascara.png')
            self.assertTrue((page/unit['typeo_mask']).exists())
            write_project(page,project,rgb,labels)
            self.assertEqual(sha(page/'mascara.png'),before)
            stored=json.loads((page/'proyecto_ps.json').read_text())
            self.assertTrue(stored['units'][0]['typeo_style']['stroke']['enabled'])

    def test_normal_ellipse_keeps_its_existing_typesetting_area(self):
        mask=np.zeros((400,400),np.uint8)
        cv2.ellipse(mask,(200,200),(90,150),0,0,360,255,-1)
        unit=dict(kind='bubble_white',balloon_polygon=contour(mask),text_bbox=[180,130,220,270],
                  placement_bbox=[155,100,245,300])
        configure_typeo(unit,400,400)
        self.assertFalse(unit.get('typeo_reconstructed',False))
        self.assertEqual(unit['placement_bbox'],[155,100,245,300])
