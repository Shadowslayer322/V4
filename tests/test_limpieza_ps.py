import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from limpieza_ps import avisos_tinta_residual, build_cleaning, check_genfill_review, mask_digest, prepare_cleaning, split_ink


class CleaningRoutingTests(unittest.TestCase):
    def test_audit_checks_unmasked_ink_without_erasing_art_or_genfill(self):
        rgb = np.full((105, 126, 3), 255, np.uint8)
        rgb[32:42, 20:24] = 0  # Letter partially covered at its bottom.
        rgb[45:50, 32:36] = 0  # Furigana omitted entirely.
        rgb[31:40, 45:49] = 0  # Covered by GenFill.
        rgb[30:60, 14:17] = 0  # Balloon boundary.
        solid = np.zeros(rgb.shape[:2], bool)
        solid[32:39, 20:24] = True
        generative = np.zeros_like(solid)
        generative[31:40, 45:49] = True
        unit = dict(id='texto_1', selected=True, kind='bubble_white', fondo_globo='blanco', text_bbox=[19, 30, 50, 42],
                    balloon_polygon=[[14, 20], [60, 20], [60, 62], [14, 62]])
        project = dict(units=[unit])
        warnings = avisos_tinta_residual(rgb, project, {'white': solid}, [('gen', generative, 0)])
        self.assertEqual([w['bbox'] for w in warnings], [[20, 32, 24, 42], [32, 45, 36, 50]])
        unit['fondo_globo'] = 'transparente_o_tramado'
        self.assertEqual(avisos_tinta_residual(rgb, project, {'white': solid}, [('gen', generative, 0)]), warnings)
        solid[39:42, 20:24] = True
        solid[45:50, 32:36] = True
        self.assertFalse(avisos_tinta_residual(rgb, project, {'white': solid}, [('gen', generative, 0)]))

    def test_only_final_launcher_can_write_into_internal_photoshop_folder(self):
        with TemporaryDirectory() as tmp:
            lote = Path(tmp)
            artifacts = lote / '.trabajo' / 'Photoshop' / 'version'
            with self.assertRaisesRegex(ValueError, 'carpetas internas'):
                prepare_cleaning(lote, artifacts)
            with self.assertRaisesRegex(ValueError, 'carpetas internas'):
                prepare_cleaning(lote, lote / '.trabajo' / 'otra', single_psd=True)
            with self.assertRaisesRegex(ValueError, 'no contiene páginas'):
                prepare_cleaning(lote, artifacts, single_psd=True)

    def test_crossing_ink_is_split_at_reviewed_interior(self):
        mask = np.zeros((240, 600), np.uint8)
        balloon = np.zeros_like(mask)
        balloon[20:220, 40:300] = 255
        mask[60:64, 287:302] = 255
        mask[100:115, 230:310] = 255
        mask[150:165, 100:110] = 255
        solid, edge = split_ink(mask, balloon, 3)
        self.assertTrue(solid[60:64, 287:300].all())
        self.assertTrue(edge[60:64, 300:302].all())
        self.assertTrue(solid[100:115, 230:280].all())
        self.assertTrue(edge[100:115, 300:310].all())
        self.assertTrue(solid[150:165, 100:110].all())
        self.assertFalse((solid & edge).any())
        np.testing.assert_array_equal(solid | edge, mask > 0)

    def test_white_black_and_external_routes_ignore_virtual_geometry(self):
        rgb = np.full((120, 180, 3), 255, np.uint8)
        labels = np.zeros(rgb.shape[:2], np.int32)
        for ident, start in enumerate((20, 75, 145), 1):
            labels[45:50, start:start+5] = ident
        units = [
            dict(id='blanco', selected=True, kind='bubble_white', source_ids=[1],
                 balloon_polygon=[[5,10],[50,10],[50,90],[5,90]]),
            dict(id='negro', selected=True, kind='bubble_black', source_ids=[2],
                 balloon_polygon=[[60,10],[110,10],[110,90],[60,90]]),
            dict(id='fuera', selected=True, kind='outside', source_ids=[3]),
        ]
        rgb[10:91,60:111] = 0
        units[0]['typeo_polygon'] = [[0,0],[179,0],[179,119],[0,119]]
        solid, generative = build_cleaning(rgb, labels, dict(units=units, padding=0))
        np.testing.assert_array_equal(solid['white'], np.isin(labels, [1, 3]))
        np.testing.assert_array_equal(solid['black'], labels == 2)
        self.assertEqual(generative, [])

    def test_local_fill_distinguishes_flat_backgrounds_from_art(self):
        labels = np.zeros((54, 150), np.int32)
        rgb = np.full((*labels.shape, 3), 255, np.uint8)
        rgb[:, 50:100] = 218
        rgb[::2, 100:] = 100
        units = []
        for ident, x in enumerate((20, 70, 120), 1):
            labels[21:31, x:x+5] = ident
            rgb[21:31, x:x+5] = 0
            units.append(dict(id=str(ident), selected=True, kind='outside', source_ids=[ident]))
        solid, gen = build_cleaning(rgb, labels, dict(units=units, padding=0))
        np.testing.assert_array_equal(solid['white'], labels == 1)
        np.testing.assert_array_equal(solid['gray_DA'], labels == 2)
        self.assertEqual([unit for unit, _, _ in gen], ['3'])
        project = dict(units=units)
        with self.assertRaisesRegex(ValueError, 'GenFill.*3'):
            check_genfill_review(project, gen)
        units[2]['genfill_confirmed'] = True
        check_genfill_review(project, gen)

    def test_balloon_contour_padding_does_not_trigger_generative_fill(self):
        labels = np.zeros((60, 90), np.int32)
        rgb = np.full((*labels.shape, 3), 255, np.uint8)
        rgb[:, 50:52] = 0
        labels[23:33, 45:49] = 1
        rgb[labels == 1] = 0
        unit = dict(id='1', selected=True, kind='bubble_white', source_ids=[1],
                    balloon_polygon=[[10, 5], [49, 5], [49, 52], [10, 52]])
        solid, gen = build_cleaning(rgb, labels, dict(units=[unit], padding=3))
        self.assertFalse(gen)
        self.assertTrue(solid['white'][labels == 1].all())
        self.assertFalse(solid['white'][:, 50:52].any())

    def test_reviewed_residual_fill_applies_only_to_reviewed_pixels(self):
        labels = np.zeros((50, 70), np.int32)
        labels[12:35, 25:30] = 1
        rgb = np.full((*labels.shape, 3), 255, np.uint8)
        rgb[::2] = 120
        unit = dict(id='text', selected=True, kind='outside', source_ids=[1])
        project = dict(units=[unit], padding=0)
        _, candidates = build_cleaning(rgb, labels, project)
        unit['solid_residual_review'] = dict(color='white', mask_sha256=mask_digest(candidates[0][1]))

        solid, candidates = build_cleaning(rgb, labels, project)
        self.assertFalse(candidates)
        np.testing.assert_array_equal(solid['white'], labels == 1)

        labels[35, 25] = 1
        solid, candidates = build_cleaning(rgb, labels, project)
        self.assertFalse(solid['white'].any())
        self.assertEqual([ident for ident, _, _ in candidates], ['text'])

    def test_uniform_rgb_uses_solid_but_two_colors_require_reconstruction(self):
        labels = np.zeros((55, 100), np.int32)
        labels[20:35, 17:24] = 1
        labels[20:35, 70:77] = 2
        rgb = np.full((*labels.shape, 3), (230, 193, 174), np.uint8)
        rgb[:, 74:] = (172, 213, 234)
        rgb[labels > 0] = 0
        units = [dict(id=str(i), selected=True, kind='outside', source_ids=[i]) for i in (1, 2)]
        solid, gen = build_cleaning(rgb, labels, dict(units=units, padding=0))
        np.testing.assert_array_equal(solid['rgb_E6C1AE'], labels == 1)
        self.assertEqual([unit for unit, _, _ in gen], ['2'])

    def test_explicit_editorial_region_keeps_its_entire_mask(self):
        labels = np.zeros((50, 70), np.int32)
        rgb = np.full((*labels.shape, 3), 255, np.uint8)
        rgb[::2, :] = 160
        small = dict(id='dialogue', selected=True, kind='bubble_white', source_ids=[],
                     balloon_polygon=[[13, 10], [50, 10], [50, 44], [13, 44]],
                     mask_edits=[dict(op='add_exact', polygon=[[20, 20], [38, 20], [38, 32], [20, 32]])])
        title = dict(id='title', selected=True, kind='outside', role='editorial', source_ids=[],
                     cleaning_override='genfill',
                     mask_edits=[dict(op='add_exact', polygon=[[5, 5], [26, 5], [26, 26], [5, 26]])])
        _, gen = build_cleaning(rgb, labels, dict(units=[small, title], padding=0))
        self.assertEqual([(unit, feather) for unit, _, feather in gen], [('title', 0), ('dialogue', 0)])
        self.assertTrue(gen[0][1][5:27, 5:27].all())
        self.assertFalse((gen[0][1] & gen[1][1]).any())

    def test_flat_balloon_absorbs_connected_tips_and_reports_isolated_ink(self):
        import hashlib, json
        rgb = np.full((240, 260, 3), 255, np.uint8)
        labels = np.zeros(rgb.shape[:2], np.int32)
        labels[80:94, 80:94] = 1
        rgb[80:96, 80:94] = 0        # 14x16 glyph with 2 px uncovered bottom tip (<= max_connected_side=18).
        rgb[112:117, 98:103] = 0     # Small isolated punctuation mark inside balloon.
        rgb[82:86, 132:136] = 0      # Small isolated mark explicitly retained.
        rgb[110:136, 132:137] = 0    # Oversized omitted stroke (> max_isolated_side=18 at h=240).
        rgb[112:116, 62:66] = 0      # Small isolated mark explicitly removed by mask_edit.
        unit = dict(
            id='texto_0001', selected=True, kind='bubble_white', source_ids=[1],
            text_bbox=[60, 76, 140, 120],
            balloon_polygon=[[30, 20], [230, 20], [230, 215], [30, 215]],
            mask_edits=[dict(op='remove', polygon=[[60, 110], [68, 110], [68, 118], [60, 118]])],
        )
        retained_box = [132, 82, 136, 86]
        retained_mask = np.ones((4, 4), bool)
        retained_sha = hashlib.sha256(
            json.dumps(retained_box).encode('ascii') + np.packbits(retained_mask).tobytes()
        ).hexdigest()
        project = dict(units=[unit], padding=0, retained_ink={retained_sha: 'Detalle conservado'})
        solid, gen = build_cleaning(rgb, labels, project)
        self.assertEqual(unit['fondo_globo'], 'blanco')
        self.assertEqual(gen, [])
        self.assertTrue(solid['white'][94:96, 80:94].all())      # Connected tip absorbed.
        self.assertFalse(solid['white'][112:117, 98:103].any())  # Isolated marks need review.
        self.assertFalse(solid['white'][82:86, 132:136].any())   # retained_ink NOT absorbed.
        self.assertFalse(solid['white'][112:116, 62:66].any())   # remove edit NOT absorbed.
        self.assertFalse(solid['white'][110:136, 132:137].any()) # Oversized mark NOT absorbed.
        warnings = avisos_tinta_residual(rgb, project, solid, gen)
        self.assertEqual([w['bbox'] for w in warnings], [
            [132, 82, 136, 86], [62, 112, 66, 116], [98, 112, 103, 117],
        ])

    def test_flat_balloon_drops_border_graze_without_hiding_real_crossing_text(self):
        # Graze case: 1-2 px polygon boundary overlap on a flat white balloon with dark edge.
        rgb = np.full((240, 240, 3), 255, np.uint8)
        labels = np.zeros(rgb.shape[:2], np.int32)
        labels[60:140, 80:115] = 1
        labels[60:63, 120:122] = 1  # 6 px graze right outside polygon (x=119), <2% of core.
        rgb[labels == 1] = 0
        rgb[20:180, 120:122] = 0    # Nearby dark stroke so split_local_solid leaves it as edge.
        unit = dict(
            id='graze', selected=True, kind='bubble_white', source_ids=[1],
            text_bbox=[80, 60, 122, 140],
            balloon_polygon=[[50, 30], [119, 30], [119, 170], [50, 170]],
        )
        solid, gen = build_cleaning(rgb, labels, dict(units=[unit], padding=0))
        self.assertEqual(gen, [])
        self.assertTrue(solid['white'][60:140, 80:115].all())

        # Real crossing case: substantial ink extending far outside the balloon stays GenFill.
        labels[80:105, 118:145] = 1
        rgb[labels == 1] = 0
        unit['text_bbox'] = [80, 60, 145, 140]
        solid, gen = build_cleaning(rgb, labels, dict(units=[unit], padding=0))
        self.assertEqual([ident for ident, _, _ in gen], ['graze'])
        with self.assertRaisesRegex(ValueError, 'GenFill.*graze'):
            check_genfill_review(dict(units=[unit]), gen)
        unit['genfill_confirmed'] = True
        check_genfill_review(dict(units=[unit]), gen)

    def test_flat_balloon_with_manual_white_still_absorbs_connected_tips(self):
        rgb = np.full((240, 260, 3), 255, np.uint8)
        labels = np.zeros(rgb.shape[:2], np.int32)
        labels[80:94, 80:94] = 1
        rgb[80:96, 80:94] = 0      # 2 px uncovered tip connected to glyph.
        rgb[112:117, 98:103] = 0   # Isolated punctuation mark remains flagged.
        unit = dict(
            id='texto_manual', selected=True, kind='bubble_white', source_ids=[1],
            fondo_manual='blanco', text_bbox=[60, 76, 140, 120],
            balloon_polygon=[[30, 20], [230, 20], [230, 215], [30, 215]],
        )
        project = dict(units=[unit], padding=0)
        solid, gen = build_cleaning(rgb, labels, project)
        self.assertEqual(gen, [])
        self.assertTrue(solid['white'][94:96, 80:94].all())
        warnings = avisos_tinta_residual(rgb, project, solid, gen)
        self.assertEqual([w['bbox'] for w in warnings], [[98, 112, 103, 117]])

    def test_split_local_solid_tolerates_tiny_isolated_graze_not_real_stroke(self):
        from limpieza_ps import split_local_solid
        rgb = np.full((120, 120, 3), 255, np.uint8)
        ink = np.zeros((120, 120), bool)
        ink[40:80, 40:80] = True
        rgb[ink] = 0
        # 2 isolated dark pixels right next to the padded mask (tiny graze / JPEG speck).
        rgb[39, 55:57] = 20
        blank, rem = split_local_solid(rgb, ink, ink.copy(), 'white')
        self.assertTrue(blank[ink].all())
        self.assertFalse(rem.any())

        # Real continuous dark stroke touching the mask (>6 px) must remain pending for GenFill.
        rgb[38:40, 60:72] = 20
        blank2, rem2 = split_local_solid(rgb, ink, ink.copy(), 'white')
        self.assertFalse(blank2.any())
        self.assertTrue(rem2[ink].all())


if __name__ == '__main__':
    unittest.main()
