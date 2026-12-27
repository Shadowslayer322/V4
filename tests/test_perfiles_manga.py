import json
from pathlib import Path
import sys
import tempfile
from unittest import TestCase
from unittest.mock import patch

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lotes import run_batch
from perfiles_manga import annotate_units, load_catalog, save_catalog, validate_profile
from preparacion import export_plan
from revision_lote import apply_correction, load_page, next_pages
from test_lotes import FakeEngine


class MangaProfilesTests(TestCase):
    def test_geometry_and_glossary_select_the_profile_style(self):
        profile = validate_profile(dict(name='Ejemplo', default_style={'font':'General','size':25},
                                       balloons={'cuadro':{'font':'Narracion','size':None}},
                                       glossary={'先輩':'senpai'}))
        unit = dict(kind='bubble_white', balloon_polygon=[[0,0],[80,0],[80,90],[0,90]],
                    source_text='先輩です')
        annotate_units([unit], profile)
        self.assertEqual(unit['balloon_type'], 'cuadro')
        self.assertEqual(unit['manga_typography'], {'font':'Narracion','size':25})
        self.assertEqual(unit['glossary_matches'], {'先輩':'senpai'})

    def test_native_batch_keeps_profile_through_correction_and_ps_export(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root/'raw'
            source.mkdir()
            Image.new('RGB',(120,150),'white').save(source/'001.png')
            profile = validate_profile(dict(name='Prueba', default_style={'font':'MangaFont'}))
            save_catalog(root/'profiles.json', {'Prueba':profile}, 'Prueba')
            catalog, active = load_catalog(root/'profiles.json')
            batch = root/'batch'
            with patch('ballons_adapter.detect_page_globes',return_value=[]):
                result = run_batch(source,batch,engine=FakeEngine(root),manga_profile=catalog[active])
            self.assertEqual(result['done'],1)
            page = batch/'paginas/001.png'
            _, data = load_page(page)
            self.assertEqual(data['manga_profile'],profile)
            claim = next_pages(batch)['pages'][0]
            apply_correction(page, dict(base_sha256=claim['project_sha256'],image_sha256=data['image_sha256'],
                                        coverage_reviewed=True,changes=[dict(action='approve', id=u['id'],source_text='Hola',translation='Hola')
                                        for u in data['units'] if u['selected']]), claim['token'])
            _, data = load_page(page)
            self.assertEqual(data['units'][0]['manga_typography']['font'],'MangaFont')
            plan = export_plan(batch)
            self.assertTrue(plan['ready'])
            self.assertTrue(plan['pages'][0]['relative_project'].endswith('/revision.json'))
