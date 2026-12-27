import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from limpieza_ps import build_cleaning
from fondo_globo import clasificar_fondo


class FondoGloboTests(unittest.TestCase):
    def setUp(self):
        self.rgb = np.full((160, 180, 3), 255, np.uint8)
        self.labels = np.zeros(self.rgb.shape[:2], np.int32)
        self.labels[57:85, 80:87] = 1
        self.u = dict(id='dialogo', kind='bubble_white', selected=True, source_ids=[1],
                      balloon_polygon=[[15,15],[160,15],[160,145],[15,145]],
                      balloon_type='grito')
        self.rgb[self.labels == 1] = 0

    def test_legacy_textured_balloon_only_reconstructs_text(self):
        self.rgb[35:120:5, 26:133] = 84
        solid, steps = build_cleaning(self.rgb, self.labels, dict(units=[self.u], padding=0))
        self.assertEqual(self.u['fondo_globo'], 'transparente_o_tramado')
        self.assertEqual(self.u['balloon_type'], 'grito')
        self.assertFalse(any(m.any() for m in solid.values()))
        np.testing.assert_array_equal(steps[0][1], self.labels == 1)
        self.assertEqual(steps[0][2], 0)

    def test_flat_paper_and_small_drawing(self):
        self.assertEqual(clasificar_fondo(self.rgb,self.labels,self.u),'blanco')
        self.rgb[42:65,40] = 30
        self.assertEqual(clasificar_fondo(self.rgb,self.labels,self.u),'transparente_o_tramado')

    def test_color_and_dark_trama(self):
        for color in ((255,210,244),(99,99,99)):
            self.rgb[:]=color
            self.assertEqual(clasificar_fondo(self.rgb,self.labels,self.u),'transparente_o_tramado')
        self.rgb[:]=0
        self.rgb[30:120:3,35:145]=70
        self.assertEqual(clasificar_fondo(self.rgb,self.labels,self.u),'transparente_o_tramado')

    def test_low_evidence_keeps_contour_and_requires_genfill(self):
        self.labels[:]=1
        self.assertEqual(clasificar_fondo(self.rgb,self.labels,self.u),'indeterminado')
        self.u['fondo_manual']='negro'
        self.assertEqual(clasificar_fondo(self.rgb,self.labels,self.u),'indeterminado')

    def test_uniform_background_can_be_filled_with_its_tone(self):
        for tone in (0, 1, 8, 128, 248, 254, 255):
            for override in (None, 'blanco' if tone > 127 else 'negro'):
                with self.subTest(tone=tone, override=override):
                    self.rgb[:] = tone
                    self.u['fondo_manual'] = override
                    solid, steps = build_cleaning(self.rgb, self.labels, dict(units=[self.u], padding=0))
                    expected = {0:'black', 128:'gray_80', 248:'white', 254:'white', 255:'white'}.get(tone)
                    if override == 'negro' and tone in (1, 8):
                        expected = 'black'
                    self.assertEqual(bool(steps), expected is None)
                    self.assertEqual([key for key, mask in solid.items() if mask.any()],
                                     [expected] if expected else [])

    def test_light_texture_is_not_flat_white(self):
        self.rgb[24:130:3, 34:140:3] = 252
        self.assertEqual(clasificar_fondo(self.rgb,self.labels,self.u),'transparente_o_tramado')

    def test_reviewed_black_accepts_small_jpeg_deviations(self):
        self.rgb[:] = 2
        self.rgb[self.labels == 1] = 255
        self.u.update(kind='bubble_black', fondo_manual='negro')

        solid, steps = build_cleaning(self.rgb, self.labels, dict(units=[self.u], padding=0))
        self.assertEqual(steps, [])
        np.testing.assert_array_equal(solid['black'], self.labels == 1)

    def test_reviewed_white_behind_text_with_art_near_balloon_edge(self):
        self.rgb[42:65, 40] = 30
        self.u['fondo_manual'] = 'blanco'
        solid, steps = build_cleaning(self.rgb, self.labels, dict(units=[self.u], padding=0))
        self.assertEqual(steps, [])
        np.testing.assert_array_equal(solid['white'], self.labels == 1)
        self.rgb[55:87, 74:78] = 70
        solid, steps = build_cleaning(self.rgb, self.labels, dict(units=[self.u], padding=0))
        self.assertEqual(steps, [])
        self.assertFalse(solid['white'][55:87, 74:78].any())
        self.rgb[55:87, 79:82] = 70
        solid, steps = build_cleaning(self.rgb, self.labels, dict(units=[self.u], padding=0))
        self.assertFalse(solid['white'].any())
        self.assertEqual(steps[0][0], 'dialogo')

    def test_editorial_white_margin_near_panel_border_uses_solid_white(self):
        rgb = np.full((120, 120, 3), 255, np.uint8)
        labels = np.zeros((120, 120), np.int32)
        rgb[:, 60:63] = 0  # Panel border 5 px away from margin folio.
        labels[40:80, 46:55] = 1
        rgb[labels == 1] = 0
        folio = dict(id='folio', kind='outside', role='editorial', selected=True,
                     source_ids=[1], fondo_manual='blanco')
        solid, steps = build_cleaning(rgb, labels, dict(units=[folio], padding=0))
        self.assertEqual(steps, [])
        np.testing.assert_array_equal(solid['white'], labels == 1)

        # Editorial block over screentone must still require GenFill.
        rgb[35:90:2, 70:115] = 80
        labels2 = np.zeros((120, 120), np.int32)
        labels2[45:75, 80:105] = 2
        rgb[labels2 == 2] = 0
        summary = dict(id='resumen', kind='outside', role='editorial', selected=True,
                       source_ids=[2], fondo_manual='blanco')
        solid2, steps2 = build_cleaning(rgb, labels2, dict(units=[summary], padding=0))
        self.assertFalse(solid2['white'].any())
        self.assertEqual([ident for ident, _, _ in steps2], ['resumen'])

    def test_spiky_radial_white_balloon_uses_solid_white_while_touching_art_stays_genfill(self):
        rgb = np.full((180, 200, 3), 255, np.uint8)
        labels = np.zeros(rgb.shape[:2], np.int32)
        # Letters inside a flat white core.
        labels[55:125, 75:92] = 1
        labels[55:125, 108:125] = 1
        rgb[labels == 1] = 0
        # Radial lines sitting 5-7 px outside the letters (inside polygon, caught by old 15x15 ring).
        for y in range(45, 136, 12):
            rgb[y:y+3, 45:68] = 0
            rgb[y:y+3, 132:155] = 0
        for x in range(60, 141, 12):
            rgb[25:48, x:x+3] = 0
            rgb[132:155, x:x+3] = 0
        unit = dict(id='radial', kind='bubble_white', selected=True, source_ids=[1],
                    balloon_polygon=[[35, 20], [165, 20], [165, 160], [35, 160]])
        solid, steps = build_cleaning(rgb, labels, dict(units=[unit], padding=3))
        self.assertEqual(unit['fondo_globo'], 'blanco')
        self.assertEqual(steps, [])
        self.assertTrue(solid['white'][labels == 1].all())

        # Continuous dark stroke directly touching the masked glyph must stay GenFill.
        rgb[60:95, 70:74] = 40
        unit2 = dict(id='touching', kind='bubble_white', selected=True, source_ids=[1],
                     balloon_polygon=[[35, 20], [165, 20], [165, 160], [35, 160]])
        solid2, steps2 = build_cleaning(rgb, labels, dict(units=[unit2], padding=3))
        self.assertEqual([ident for ident, _, _ in steps2], ['touching'])

    def test_spiky_white_balloon_tolerates_minimal_webp_halo_not_light_texture(self):
        rng = np.random.default_rng(7)
        rgb = np.full((180, 200, 3), 255, np.uint8)
        labels = np.zeros(rgb.shape[:2], np.int32)
        labels[55:125, 75:92] = 1
        labels[55:125, 108:125] = 1
        rgb[labels == 1] = 0
        for y in range(45, 136, 12):
            rgb[y:y+3, 45:68] = 0
            rgb[y:y+3, 132:155] = 0
        # Inject ~12% minimal WebP/JPEG halo (values 253-254, distance <= 2) on white interior.
        noise_mask = (labels == 0) & (rng.random(labels.shape) < 0.12)
        white_only = (rgb.min(axis=2) == 255) & noise_mask
        rgb[white_only] = 253
        unit = dict(id='webp_radial', kind='bubble_white', selected=True, source_ids=[1],
                    balloon_polygon=[[35, 20], [165, 20], [165, 160], [35, 160]])
        solid, steps = build_cleaning(rgb, labels, dict(units=[unit], padding=3))
        self.assertEqual(unit['fondo_globo'], 'blanco')
        self.assertEqual(steps, [])
        self.assertTrue(solid['white'][labels == 1].all())

        # A real light screentone (230, distance=25 every 3x3 px) must stay GenFill.
        tex = np.full((180, 200, 3), 255, np.uint8)
        tex[24:155:3, 38:162:3] = 230
        tex[labels == 1] = 0
        unit_tex = dict(id='tex', kind='bubble_white', selected=True, source_ids=[1],
                        balloon_polygon=[[35, 20], [165, 20], [165, 160], [35, 160]])
        from fondo_globo import verificar_fondo_local
        self.assertEqual(clasificar_fondo(tex, labels, unit_tex), 'transparente_o_tramado')
        self.assertFalse(verificar_fondo_local(tex, (labels == 1).astype(np.uint8), unit_tex['balloon_polygon'], 'blanco'))
        _, steps_tex = build_cleaning(tex, labels, dict(units=[unit_tex], padding=3))
        self.assertEqual([ident for ident, _, _ in steps_tex], ['tex'])
