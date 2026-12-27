import json
from pathlib import Path
import sys,tempfile,unittest
from unittest.mock import patch
import numpy as np
import cv2
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from motor import export_result
from preparacion import prepare_page,apply_review,sha,polygon_mask,safe_rectangle,rect_polygon,corrected_mask,write_project


class GeometryTests(unittest.TestCase):
    def setUp(self):
        mock = patch('ballons_adapter.detect_page_globes', return_value=[])
        mock.start()
        self.addCleanup(mock.stop)

    def test_irregular_globe_uses_smooth_contained_interior(self):
        from preparacion import contour,irregular_globe,interior_globe
        mask=np.zeros((240,240),np.uint8)
        cv2.ellipse(mask,(120,120),(65,80),0,0,360,255,-1)
        for angle in range(0,360,30):
            radians=np.deg2rad(angle)
            cv2.circle(mask,(round(120+65*np.cos(radians)),round(120+80*np.sin(radians))),18,255,-1)
        inner=polygon_mask(interior_globe(mask),240,240)
        self.assertFalse(np.any((inner>0)&(mask==0)))
        self.assertLess(np.count_nonzero(inner),np.count_nonzero(mask))
        self.assertLess(cv2.arcLength(np.asarray(contour(inner),np.int32),True),
                        cv2.arcLength(np.asarray(contour(mask),np.int32),True))

    def test_tapered_shout_keeps_all_text_without_becoming_a_small_oval(self):
        from preparacion import interior_globe
        mask = np.array(Image.open(Path(__file__).parent/'fixtures/globo_grito_estrecho.png'))
        required = np.zeros(mask.shape,bool)
        required[150:628,201:367] = True
        required &= mask > 0
        h,w = mask.shape
        body = polygon_mask(interior_globe(mask,required),w,h)
        self.assertTrue(np.all(body[required]))
        self.assertFalse(np.any((body>0)&(mask==0)))
        self.assertGreater(np.count_nonzero(body),np.count_nonzero(mask)*.7)

    def test_two_text_blocks_in_one_shout_protect_each_other(self):
        from koharu_layout import Region
        from preparacion import build_units,bounding
        mask = np.array(Image.open(Path(__file__).parent/'fixtures/globo_grito_estrecho.png'))
        h,w = mask.shape
        labels = np.zeros((h,w),np.int32)
        labels[150:350,230:300] = 1
        labels[400:628,220:285] = 2
        labels[mask==0] = 0
        regions = [dict(id=i,bbox=bounding(labels==i),selected=True,text='') for i in (1,2)]
        rgb = np.full((h,w,3),255,np.uint8)
        with patch('ballons_adapter.detect_page_globes',return_value=[Region('globo',.95,(0,0,w,h),(mask>0).astype(np.uint8))]):
            units = build_units(rgb,labels,regions)
        self.assertEqual(len(units),1)
        self.assertEqual(units[0]['source_ids'],[1,2])
        body = polygon_mask(units[0]['balloon_polygon'],w,h)
        self.assertTrue(np.all(body[labels>0]))

    def test_type_rectangle_is_completely_inside_ellipse(self):
        mask=np.zeros((180,200),np.uint8)
        cv2.ellipse(mask,(100,90),(70,80),0,0,360,255,-1)
        a,b,c,d=safe_rectangle(mask,6)
        self.assertTrue(np.all(mask[b:d,a:c]))
        self.assertGreater((c-a)*(d-b),5000)

    def test_invalid_polygon_is_rejected(self):
        with self.assertRaises(ValueError):
            polygon_mask([[0,0],[100,0],[10,10]],100,100)

    def test_balloon_masks_are_exported_separately_from_text(self):
        with tempfile.TemporaryDirectory() as folder:
            page=self.make_page(folder)
            project=json.loads((page/'proyecto_ps.json').read_text())
            mask=np.zeros((120,150),np.uint8)
            cv2.ellipse(mask,(75,60),(43,46),0,0,360,255,-1)
            from preparacion import contour
            project['units'][0].update(kind='bubble_white',balloon_polygon=contour(mask),placement_bbox=[55,45,95,75])
            write_project(page,project)
            data=json.loads((page/'globos.json').read_text())
            self.assertEqual(len(data['globes']),1)
            globe=data['globes'][0]
            self.assertTrue((page/globe['mask']).is_file())
            with Image.open(page/globe['mask']) as image:
                self.assertGreater(int(np.count_nonzero(np.array(image))),1000)
            self.assertTrue((page/'revision_lienzos.png').is_file())

    def make_page(self,folder):
        page=Path(folder)/'paginas/01.jpg';page.mkdir(parents=True)
        rgb=np.full((120,150,3),255,np.uint8)
        cv2.ellipse(rgb,(75,60),(45,48),0,0,360,(0,0,0),2)
        labels=np.zeros((120,150),np.int32);labels[50:70,65:85]=1
        rgb[50:70,65:85]=0
        source=Path(folder)/'original.png';Image.fromarray(rgb).save(source)
        export_result(page,source,rgb,labels,[dict(id=1,bbox=[65,50,85,70],selected=True,source='detector',text='')])
        prepare_page(page)
        return page

    def test_review_rejects_stale_source_and_outside_type_box(self):
        with tempfile.TemporaryDirectory() as folder:
            page=self.make_page(folder)
            before=(page/'proyecto_ps.json').read_bytes()
            p=json.loads(before)
            file=page/'patch.json'
            patch=dict(base_sha256='bad',image_sha256=p['image_sha256'],changes=[])
            file.write_text(json.dumps(patch))
            with self.assertRaises(ValueError):apply_review(page,file)
            self.assertEqual(before,(page/'proyecto_ps.json').read_bytes())
            patch.update(base_sha256=sha(page/'proyecto_ps.json'),changes=[dict(action='update',id='texto_0001',
                          kind='bubble_white',balloon_polygon=rect_polygon([40,20,110,100]),placement_bbox=[0,0,30,30])])
            file.write_text(json.dumps(patch))
            with self.assertRaises(ValueError):apply_review(page,file)
            self.assertEqual(before,(page/'proyecto_ps.json').read_bytes())

    def test_explicit_local_correction_and_removal_of_stale_mask(self):
        with tempfile.TemporaryDirectory() as folder:
            page=self.make_page(folder);p=json.loads((page/'proyecto_ps.json').read_text())
            stale=page/'ps_mascaras/old_sfx.png';Image.new('L',(2,2)).save(stale)
            patch=dict(base_sha256=sha(page/'proyecto_ps.json'),image_sha256=p['image_sha256'],coverage_reviewed=True,
                       changes=[dict(action='update',id='texto_0001',kind='bubble_white',selected=True,
                       text_polygon=rect_polygon([25,40,115,80]),balloon_polygon=rect_polygon([40,20,110,100]),
                       placement_bbox=[45,25,105,95],mask_edits=[dict(op='keep_inside',polygon=rect_polygon([40,20,110,100]))])])
            file=page/'patch.json';file.write_text(json.dumps(patch))
            result=apply_review(page,file)
            self.assertTrue(result['units'][0]['reviewed'])
            mask=np.asarray(Image.open(page/'mascara_ps.png'))
            self.assertFalse(mask[:,:40].any());self.assertFalse(mask[:,110:].any())
            self.assertFalse(stale.exists())
            self.assertTrue((page/'deteccion_original.json').exists())

    def test_geometry_and_text_envelope_do_not_change_letter_shape(self):
        with tempfile.TemporaryDirectory() as folder:
            page=self.make_page(folder)
            before=np.array(Image.open(page/'mascara.png'))
            project=json.loads((page/'proyecto_ps.json').read_text())
            unit=project['units'][0]
            unit['text_polygon']=rect_polygon([20,20,130,100])
            unit['placement_bbox']=[55,45,95,75]
            write_project(page,project)
            np.testing.assert_array_equal(np.array(Image.open(page/'mascara.png')),before)

    def test_only_explicit_local_deltas_change_pixels_and_holes_stay_open(self):
        rgb=np.full((80,100,3),255,np.uint8)
        labels=np.zeros((80,100),np.int32)
        cv2.circle(labels,(25,25),10,1,3)
        rgb[labels==1]=0;rgb[20:35,65:68]=0
        unit=dict(source_ids=[1],mask_edits=[])
        original,_=corrected_mask(rgb,labels,unit,0)
        self.assertEqual(original[25,25],0)
        unit['mask_edits']=[dict(op='add_ink',polygon=rect_polygon([60,15,75,40]),polarity='dark',threshold=165),
                            dict(op='remove',polygon=rect_polygon([10,20,20,30]))]
        changed,stats=corrected_mask(rgb,labels,unit,0)
        allowed=np.zeros(labels.shape,bool);allowed[15:40,60:75]=True;allowed[20:30,10:20]=True
        np.testing.assert_array_equal(changed[~allowed],original[~allowed])
        self.assertEqual(changed[25,25],0)
        self.assertEqual(changed[25,62],0)
        self.assertEqual(changed[25,66],255)
        self.assertGreater(stats['added_pixels'],0);self.assertGreater(stats['removed_pixels'],0)


if __name__=='__main__':unittest.main()
