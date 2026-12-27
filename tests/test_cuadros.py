import sys
from pathlib import Path
import unittest
from unittest.mock import patch
import cv2
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from preparacion import polygon_mask,contour,build_units
from typeo_geometria import configure_page_typeo
from typeo_previo import balance_centered_lines,prepare_unit,syllable_cuts,wrap_paragraph
from koharu_layout import Region


def unit(name,mask,textbox):
    return dict(id=name,source_ids=[int(name[-1])],selected=True,reviewed=False,kind='bubble_white',
                balloon_polygon=contour(mask),text_bbox=textbox,placement_bbox=textbox,
                source_text='',translation=None)


class FrameTests(unittest.TestCase):
    def test_hyphenation_keeps_words_with_fewer_than_four_syllables_whole(self):
        for word in ('Hola', 'muestra', 'muéstrame', 'riendo', 'cuéntame', 'esquina', 'ahí'):
            with self.subTest(word=word):
                self.assertEqual(syllable_cuts(word), [])
        self.assertIsNone(wrap_paragraph('muéstrame', 6, len, True, True))
        self.assertEqual(wrap_paragraph('claramente', 6, len, True, True), ['clara-', 'mente'])
        self.assertEqual(syllable_cuts('¿policía?'), [3, 5])
        self.assertTrue(syllable_cuts('averiguáis'))

    def test_professional_hyphenation_preserves_names_and_breaks_once(self):
        examples = {'Acompañante': 'Acom', 'Comportamiento': 'Compor',
                    'Definitivamente': 'Definiti', 'Responsabilidad': 'Respon',
                    'Completamente': 'Completa', 'Independientemente': 'Indepen'}
        for word, prefix in examples.items():
            with self.subTest(word=word):
                self.assertIn(len(prefix), syllable_cuts(word))
        self.assertNotIn(len('Comport'), syllable_cuts('Comportamiento'))
        self.assertNotIn(len('Definitiv'), syllable_cuts('Definitivamente'))
        self.assertIsNone(wrap_paragraph('Responsabilidad', 5, len, True, True))
        self.assertIsNone(wrap_paragraph('Saluda a Bonaventura', 7, len, True, True))
        self.assertIsNone(wrap_paragraph('Claramente', 6, len, True, True,
                                        protected=frozenset({'claramente'})))

    def test_balanced_dialogue_uses_shorter_ends_in_a_rounded_balloon(self):
        text = 'Ya van dos veces en lo que va del año'
        lines = balance_centered_lines(text, 3, 18, len, tapered=True)
        self.assertEqual(' '.join(lines), text)
        self.assertLessEqual(max(map(len, lines)), 18)
        self.assertGreater(len(lines[1]), max(len(lines[0]), len(lines[-1])))

    def test_translated_balloon_uses_room_above_reference_size(self):
        class Typeface:
            def getbbox(self, text, anchor):
                return (0, -90, self.getlength(text), 10)

            def getlength(self, text):
                return len(text) * 64

        h, w = 350, 300
        mask = np.zeros((h, w), np.uint8)
        cv2.ellipse(mask, (150, 170), (48, 115), 0, 0, 360, 255, -1)
        u = unit('texto_1', mask, [137, 115, 163, 220])
        u.update(translation='Dime algo', manga_typography={'fonts': ['Prueba'], 'size': 24})
        font = Typeface()
        with patch('typeo_previo.resolve_font', return_value=(('Prueba', None, 0), font, u['translation'])), \
                patch('typeo_previo.metrics', return_value=(font, {45})):
            configure_page_typeo([u], w, h)
            prepared = prepare_unit(u, w)
            self.assertGreater(prepared['size_px'], 30)
            self.assertNotIn('-', prepared['lines'])
            self.assertGreater(u['typeo_bbox'][2] - u['typeo_bbox'][0], 65)
            self.check_containment(u, w, h)
            u['typeo_layout_override'] = {'size': 24}
            self.assertEqual(prepare_unit(u, w)['size_px'], 24)

            del u['typeo_layout_override']
            u['manga_typography']['fixed_size_pt'] = True
            prepared = prepare_unit(u, w)
            self.assertEqual(prepared['size_px'], 24)
            self.assertEqual(prepared['minimum_size_px'], 16.8)

    def test_frame_scale_does_not_reduce_text_that_already_fits(self):
        class Typeface:
            def getbbox(self, text, anchor):
                return (0, -90, len(text)*64, 10)

            def getlength(self, text):
                return len(text)*64

        font = Typeface()
        u = dict(kind='bubble_white', translation='Hola', typeo_bbox=[0,0,100,100],
                 typeo_frame_scale=.5, manga_typography={'fonts':['Prueba'], 'size_pt':24})
        with patch('typeo_previo.resolve_font', return_value=(('Prueba', None, 0),font,'Hola')), \
                patch('typeo_previo.metrics', return_value=(font,{45})):
            self.assertEqual(prepare_unit(u,100)['size_px'],24)

    def test_alternate_lines_keep_the_text_and_its_prepared_size(self):
        class Typeface:
            def getbbox(self, text, anchor):
                return (0, -90, self.getlength(text), 10)

            def getlength(self, text):
                return len(text) * 64

        font = Typeface()
        text = 'Hola gente'
        u = dict(kind='bubble_white', translation=text, typeo_bbox=[0,0,132,90],
                 manga_typography={'fonts':['Prueba'], 'size_pt':24})
        with patch('typeo_previo.resolve_font', return_value=(('Prueba', None, 0),font,text)), \
                patch('typeo_previo.metrics', return_value=(font,{45})):
            prepared = prepare_unit(u,100)
        self.assertEqual(prepared['lines'], text)
        self.assertEqual(prepared['alternate_lines'], 'Hola\rgente')
        self.assertEqual(prepared['size_px'], 24)

    def test_detected_text_without_balloon_still_gets_a_frame(self):
        u=dict(id='texto_1',source_ids=[1],selected=True,kind='outside',balloon_polygon=None,
               text_bbox=[320,50,370,220],placement_bbox=[300,30,390,240])
        configure_page_typeo([u],400,300)
        self.assertEqual(len(u['typeo_frame']),4)
        self.assertEqual(u['typeo_frame_source'],'external_text')
        a,b,c,d=u['typeo_bbox']
        self.assertTrue(300<=a<c<=390 and 30<=b<d<=240)

    def test_reviewed_frame_stays_in_its_own_area(self):
        u = dict(id='texto_1', selected=True, kind='outside', placement_bbox=[20, 30, 160, 130],
                 manga_typography={'size': 19}, typeo_layout_override={'frame': [25, 40, 150, 120], 'size': 18})
        configure_page_typeo([u], 200, 180)
        self.assertEqual(u['typeo_frame'], [[25, 40], [149, 40], [149, 119], [25, 119]])
        self.assertEqual(u['manga_typography']['size'], 18)
        self.assertEqual(u['typeo_frame_source'], 'reviewed')

        u['typeo_layout_override']['frame'][0] = 19
        with self.assertRaisesRegex(ValueError, 'sale de su zona'):
            configure_page_typeo([u], 200, 180)

    def test_holes_over_letters_do_not_break_balloon_association(self):
        h,w=300,300
        mask=np.zeros((h,w),np.uint8)
        cv2.ellipse(mask,(150,150),(100,130),0,0,360,1,-1)
        mask[80:220,130:170]=0
        labels=np.zeros((h,w),np.int32);labels[80:220,130:170]=1
        regions=[dict(id=1,bbox=[130,80,170,220],selected=True,text='')]
        native=mask.copy()
        with patch('ballons_adapter.detect_page_globes',return_value=[Region('globo',.95,(0,0,w,h),mask)]):
            units=build_units(np.full((h,w,3),255,np.uint8),labels,regions)
        self.assertEqual(units[0]['kind'],'bubble_white')
        self.assertEqual(len(units[0]['typeo_frame']),4)
        np.testing.assert_array_equal(mask,native)
        self.assertEqual(units.balloon_instances[0]['matched_text_ids'],[1])

    def test_off_centre_concave_balloon_has_a_contained_fallback(self):
        h,w=400,400
        mask=np.zeros((h,w),np.uint8)
        mask[50:350,40:110]=255
        mask[280:350,40:330]=255
        u=unit('texto_1',mask,[50,110,95,240])
        # A black balloon uses the original concave interior rather than an oval.
        u['kind']='bubble_black'
        configure_page_typeo([u],w,h)
        self.assertEqual(u['typeo_frame_source'],'inscribed_fallback')
        self.check_containment(u,w,h)

    def test_impossible_separation_is_marked_pending(self):
        h,w=350,350
        mask=np.zeros((h,w),np.uint8)
        cv2.ellipse(mask,(175,175),(90,140),0,0,360,255,-1)
        units=[unit('texto_1',mask,[150,120,200,230]),unit('texto_2',mask,[150,120,200,230])]
        configure_page_typeo(units,w,h)
        self.assertTrue(all(u.get('typeo_collision_pending') for u in units))
        self.assertTrue(all(u.get('typeo_reconstruction_pending') for u in units))

    def check_containment(self,u,w,h):
        self.assertEqual(len(u['typeo_frame']),4)
        points=np.asarray(u['typeo_frame'])
        self.assertEqual(len(np.unique(points[:,0])),2)
        self.assertEqual(len(np.unique(points[:,1])),2)
        self.assertNotIn('typeo_octagon',u)
        frame=polygon_mask(u['typeo_frame'],w,h)
        allowed=polygon_mask(u.get('typeo_polygon',u['balloon_polygon']),w,h)
        self.assertFalse(np.any((frame>0)&(allowed==0)))
        a,b,c,d=u['typeo_bbox']
        self.assertTrue(np.all(frame[b:d,a:c]))
        return frame

    def test_size_and_aspect_ratio_follow_each_balloon(self):
        h,w=600,800
        a=np.zeros((h,w),np.uint8);b=a.copy()
        cv2.ellipse(a,(150,230),(75,180),0,0,360,255,-1)
        cv2.ellipse(b,(560,250),(165,85),0,0,360,255,-1)
        units=[unit('texto_1',a,[130,160,170,300]),unit('texto_2',b,[490,220,630,280])]
        configure_page_typeo(units,w,h)
        for u in units:self.check_containment(u,w,h)
        p=np.asarray(units[0]['typeo_frame']);q=np.asarray(units[1]['typeo_frame'])
        self.assertGreater(np.ptp(p[:,1]),np.ptp(p[:,0]))
        self.assertGreater(np.ptp(q[:,0]),np.ptp(q[:,1]))
        for u,balloon in zip(units,[a,b]):
            points=np.asarray(u['typeo_frame'])
            x,y,bw,bh=cv2.boundingRect(balloon)
            self.assertLess(np.ptp(points[:,0]),bw*.76)
            self.assertLess(np.ptp(points[:,1]),bh*.76)

    def test_overlapping_reconstructions_shrink_both_rectangles_symmetrically(self):
        h,w=450,650
        a=np.zeros((h,w),np.uint8);b=a.copy()
        cv2.ellipse(a,(250,230),(125,170),0,0,360,255,-1)
        cv2.ellipse(b,(370,210),(125,170),0,0,360,255,-1)
        units=[unit('texto_1',a,[220,170,280,290]),unit('texto_2',b,[340,150,400,270])]
        original=[u['balloon_polygon'] for u in units]
        configure_page_typeo(units,w,h)
        masks=[self.check_containment(u,w,h) for u in units]
        for i,u in enumerate(units):
            self.assertLess(u['typeo_frame_scale'],1)
            self.assertEqual(u['balloon_polygon'],original[i])
            self.assertFalse(u.get('typeo_collision_pending',False))
        self.assertAlmostEqual(units[0]['typeo_frame_scale'],units[1]['typeo_frame_scale'],places=5)
        gap=units[0]['typeo_min_gap_px']
        expanded=cv2.dilate(masks[0],cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*gap+1,2*gap+1)))
        self.assertFalse(np.any((expanded>0)&(masks[1]>0)))
        # Crossing the other reconstruction is permitted; it is not a clip mask.
        others=polygon_mask(units[1]['typeo_polygon'],w,h)
        self.assertTrue(np.any((masks[0]>0)&(others>0)))

    def test_connected_bubble_with_two_dialogues_keeps_two_text_containers(self):
        h,w=400,650
        mask=np.zeros((h,w),np.uint8)
        cv2.ellipse(mask,(240,200),(140,170),0,0,360,1,-1)
        cv2.ellipse(mask,(420,180),(140,160),0,0,360,1,-1)
        labels=np.zeros((h,w),np.int32)
        labels[130:270,210:250]=1;labels[110:250,400:440]=2
        regions=[dict(id=1,bbox=[210,130,250,270],selected=True,text='uno'),
                 dict(id=2,bbox=[400,110,440,250],selected=True,text='dos')]
        layout=[Region('globo',.95,(0,0,w,h),mask),
                Region('texto',.95,(200,120,260,280),np.ones((160,60),np.uint8)),
                Region('texto',.95,(390,100,450,260),np.ones((160,60),np.uint8))]
        with patch('ballons_adapter.detect_page_globes',return_value=layout):
            units=build_units(np.full((h,w,3),255,np.uint8),labels,regions)
        self.assertEqual(len(units),2)
        self.assertEqual([u['source_ids'] for u in units],[[1],[2]])
        for u in units:
            self.assertTrue(u['shared_balloon'])
            self.check_containment(u,w,h)
