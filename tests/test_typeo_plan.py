import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from aprender_typeo import _photoshop_progid, compare, consensus
from typeo_plan import compose_page, scaled_ppi
from typeo_previo import prepare_unit, resolve_font


class TypeoPlanTests(unittest.TestCase):
    def test_cache_only_recomposes_units_with_modified_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            units = [dict(id=f'texto_{i}', kind='bubble_white', selected=True, translation='Hola',
                          typeo_bbox=[0, 0, 100, 80]) for i in (1, 2)]
            project = dict(width=100, height=80, units=units)
            with patch('typeo_plan.font_signature', return_value='installed'), \
                    patch('typeo_plan.prepare_unit', return_value={'lines': 'Hola'}) as prepare:
                args = project, root / 'raw.png', root / 'cache.json'
                self.assertEqual(len(compose_page(*args)), 2)
                self.assertEqual(prepare.call_count, 2)
                units[1]['source_text'] = 'unused by the compositor'
                compose_page(*args)
                self.assertEqual(prepare.call_count, 2)
                units[0]['translation'] = 'Adiós'
                compose_page(*args)
                self.assertEqual(prepare.call_count, 3)

    def test_compose_page_reports_all_failing_units_together(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            units = [dict(id=f'texto_{i}', kind='bubble_white', selected=True, translation='Largo',
                          typeo_bbox=[0, 0, 100, 80]) for i in (1, 2)]
            project = dict(width=100, height=80, units=units)
            with patch('typeo_plan.font_signature', return_value='installed'), \
                    patch('typeo_plan.prepare_unit', side_effect=ValueError('desborde')):
                with self.assertRaisesRegex(ValueError, 'texto_1: desborde; texto_2: desborde'):
                    compose_page(project, root / 'raw.png', root / 'cache.json')

    def test_fixed_point_size_is_checked_at_the_delivery_ppi(self):
        unit = dict(kind='bubble_white', translation='Texto completo', typeo_bbox=[0, 0, 220, 120],
                    manga_typography=dict(font='Prueba', fixed_size_pt=22, leading_pct=103,
                                          horizontal_scale_pct=83))
        class Typeface:
            def getbbox(self, text, anchor):
                return 0, -90, self.getlength(text), 10

            def getlength(self, text):
                return len(text)*64

        font = Typeface()
        with patch('typeo_previo.resolve_font', return_value=(('Prueba', None, 0), font, unit['translation'])), \
                patch('typeo_previo.metrics', return_value=(font, {45})):
            spec = prepare_unit(unit, 300, ppi=144)
            self.assertEqual(spec['size_px'], 44)
            self.assertEqual(spec['minimum_size_px'], 44)
            self.assertEqual(spec['leading_pct'], 103)
            self.assertEqual(spec['horizontal_scale_pct'], 83)
            self.assertEqual(len(spec['ink_px']), 4)
            with self.assertRaises(ValueError):
                prepare_unit(dict(unit, typeo_bbox=[0, 0, 40, 15]), 300, ppi=144)

    def test_editorial_hyphen_keeps_profile_size_and_translation(self):
        class Typeface:
            def getbbox(self, text, anchor):
                return 0, -90, self.getlength(text), 10

            def getlength(self, text):
                return len(text)*64

        font = Typeface()
        text = 'Responsabilidad'
        unit = dict(kind='bubble_white', translation=text, typeo_bbox=[0, 0, 125, 100],
                    manga_typography=dict(font='Prueba', size=24, tracking=15, vertical_scale_pct=90))
        with patch('typeo_previo.resolve_font', return_value=(('Prueba', None, 0), font, text)), \
                patch('typeo_previo.metrics', return_value=(font, {45})):
            spec = prepare_unit(unit, 300)
            self.assertEqual(spec['size_px'], 24)
            self.assertEqual(spec['translation'], text)
            self.assertEqual(spec['vertical_scale_pct'], 90)
            self.assertEqual(spec['tracking'], 15)
            self.assertEqual(spec['lines'].replace('-\r', ''), text)
            self.assertEqual(len(spec['hyphenation']), 1)
            with self.assertRaises(ValueError):
                prepare_unit(dict(unit, glossary_matches={'original': text}), 300)

    def test_png_resolution_is_available_without_rendering(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'scaled.png'
            Image.new('RGB', (50, 80)).save(path, dpi=(25, 25))
            with Image.open(path) as image:
                self.assertAlmostEqual(scaled_ppi(image), 25, delta=.02)

    def test_learning_requires_distinct_pages_and_retains_layout_differences(self):
        self.assertIsNone(consensus([('a', 20), ('a', 20), ('a', 20)]))
        self.assertEqual(consensus([('a', 20), ('b', 20.2), ('b', 19.9)]), 20)
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / 'revision.json'
            project.write_text(json.dumps(dict(width=100, units=[dict(id='texto_1', kind='bubble_white',
                                                                     balloon_type='normal', manga_typography={})])))
            automatic = dict(contents='Texto', fonts=['Sample'], size_pt=20, leading_pt=23,
                             horizontal_scale_pct=100, position=[10, 20], bounds=[10, 20, 50, 40],
                             box=[90, 60], effects=[], stroke=None, glow=None)
            updated = dict(automatic, contents='Tex-\rto', horizontal_scale_pct=90, position=[12, 20])
            originals = dict(width=100, height=100, ppi=72, units={'texto_1': automatic})
            corrected = dict(originals, units={'texto_1': updated})
            pages = [dict(project=str(project), relative_project='page')]
            differences, proposals = compare(pages, [originals], [corrected])
            self.assertEqual(set(differences[0]['changes']), {'contents', 'horizontal_scale_pct', 'position'})
            self.assertEqual(proposals, {})

    def test_photoshop_progid_prefers_2025_and_falls_back(self):
        class FakeKey:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        def make_fake_winreg(servers):
            keys = list(servers.keys())

            class FakeWinreg:
                HKEY_CLASSES_ROOT = object()

                @staticmethod
                def OpenKey(root, path):
                    return FakeKey()

                @staticmethod
                def EnumKey(key, index):
                    if index >= len(keys):
                        raise OSError()
                    return keys[index]

                @staticmethod
                def QueryValue(key, subkey):
                    for name, server in servers.items():
                        if subkey == f'{name}\\CLSID':
                            return f'id-{name}'
                        if subkey == f'CLSID\\id-{name}\\LocalServer32':
                            return server
                    raise OSError()

            return FakeWinreg

        fake = make_fake_winreg({
            'Photoshop.Application': r'C:\Program Files\Adobe\Adobe Photoshop 2027\Photoshop.exe /Automation',
            'Photoshop.Application.190': r'C:\Program Files\Adobe\Adobe Photoshop 2025\Photoshop.exe /Automation',
            'Photoshop.Application.200': r'C:\Program Files\Adobe\Adobe Photoshop 2026\Photoshop.exe /Automation',
        })
        with patch.dict('sys.modules', {'winreg': fake}):
            self.assertEqual(_photoshop_progid(), 'Photoshop.Application.190')

        fake_no_2025 = make_fake_winreg({
            'Photoshop.Application': r'C:\Program Files\Adobe\Adobe Photoshop 2027\Photoshop.exe /Automation',
        })
        with patch.dict('sys.modules', {'winreg': fake_no_2025}):
            self.assertEqual(_photoshop_progid(), 'Photoshop.Application')

    def test_compare_records_resized_page_and_continues(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / 'revision.json'
            project.write_text(json.dumps(dict(width=100, units=[dict(id='texto_1', kind='bubble_white',
                                                                     balloon_type='normal', manga_typography={})])))
            automatic = dict(contents='Texto', fonts=['Sample'], size_pt=20, leading_pt=23,
                             horizontal_scale_pct=100, position=[10, 20], bounds=[10, 20, 50, 40],
                             box=[90, 60], effects=[], stroke=None, glow=None)
            updated = dict(automatic, contents='Otro')
            orig_a = dict(width=100, height=100, ppi=72, units={'texto_1': automatic})
            corr_a = dict(width=90, height=90, ppi=72, units={'texto_1': updated})
            orig_b = dict(width=100, height=100, ppi=72, units={'texto_1': automatic})
            corr_b = dict(width=100, height=100, ppi=72, units={'texto_1': updated})
            pages = [dict(project=str(project), relative_project='page_a'),
                     dict(project=str(project), relative_project='page_b')]
            differences, _ = compare(pages, [orig_a, orig_b], [corr_a, corr_b])
            self.assertEqual(differences[0]['page'], 'page_a')
            self.assertTrue(differences[0]['resized'])
            self.assertEqual(differences[0]['original_canvas'], [100, 100, 72])
            self.assertEqual(differences[0]['corrected_canvas'], [90, 90, 72])
            self.assertEqual(differences[1]['page'], 'page_b')
            self.assertIn('contents', differences[1]['changes'])

    def test_resolve_font_substitutes_missing_ascii_hyphen(self):
        fake_record = ('PruebaSinGuion', None, 0)
        base_glyphs = {ord(ch) for ch in 'Noasenpai'}
        for dash in ('\u2212', '\u2013'):
            with self.subTest(dash=hex(ord(dash))):
                glyphs = frozenset(base_glyphs | {ord(dash)})
                with patch('typeo_previo.fonts', return_value={'pruebasinguion': fake_record}), \
                        patch('typeo_previo.metrics', return_value=(object(), glyphs)):
                    rec, _, printable = resolve_font(['PruebaSinGuion'], 'Noa-senpai')
                self.assertEqual(rec, fake_record)
                self.assertEqual(printable, f'Noa{dash}senpai')
