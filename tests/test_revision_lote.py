import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from lotes import run_batch
from revision_lote import next_pages,apply_correction,sha,load_page,CORE_FILES,atomic_json,unit_card
from test_lotes import FakeEngine


class ReviewQueueTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.source=self.root/'raw';self.source.mkdir()
        self.out=self.root/'out';self.engine=FakeEngine(self.root)
        mock=patch('ballons_adapter.detect_page_globes',return_value=[]);mock.start();self.addCleanup(mock.stop)

    def batch(self):return run_batch(self.source,self.out,engine=self.engine)

    def image(self,name):Image.new('RGB',(30,24),'white').save(self.source/name)

    def test_minimal_is_default_and_all_masks_are_native_resolution(self):
        self.image('001.png');result=self.batch();self.assertEqual(result['done'],1)
        page=self.out/'paginas/001.png'
        self.assertEqual({f.name for f in page.iterdir()},set(CORE_FILES)|{'completo.json'})
        for name in ('raw.png','texto.png','geometria.png'):
            with Image.open(page/name) as image:self.assertEqual(image.size,(30,24))
        self.assertFalse((self.out/'plan_photoshop.json').exists())
        self.assertFalse((self.out/'registro.jsonl').exists())
        self.assertEqual(json.loads((self.out/'lote.json').read_text())['status'],'complete')

    def test_claims_are_exclusive_and_staging_pages_are_ignored(self):
        self.image('001.png');self.batch()
        pending=self.out/'.trabajo/incompleta';pending.mkdir(parents=True)
        (pending/'revision.json').write_text('{}')
        first=next_pages(self.out,owner='A');self.assertEqual(len(first['pages']),1)
        self.assertEqual(next_pages(self.out,owner='B')['pages'],[])
        self.assertTrue((Path(first['pages'][0]['page'])/'revision_en_curso.json').exists())

    def test_review_during_production_is_not_overwritten_and_resume_keeps_corrections(self):
        self.image('001.png');self.image('002.png')
        claims=[]
        def progress(event):
            if event['status']=='done' and event['page']=='001.png':
                claims.extend(next_pages(self.out)['pages'])
                claim=claims[0];page=Path(claim['page']);_,project=load_page(page)
                correction=dict(base_sha256=claim['project_sha256'],image_sha256=project['image_sha256'],
                                coverage_reviewed=True,reviewer='test-visual',
                                changes=[dict(action='approve',id=u['id'],source_text='はい',translation='Sí') for u in project['units']])
                apply_correction(page,correction,claim['token'])
        result=run_batch(self.source,self.out,engine=self.engine,progress=progress)
        self.assertEqual(result['done'],2)
        self.assertEqual(self.batch()['skipped'],2)
        next_claim=next_pages(self.out)['pages']
        self.assertEqual(len(next_claim),1);self.assertTrue(next_claim[0]['page'].endswith('002.png'))

    def test_stale_patch_does_not_modify_any_mask(self):
        self.image('001.png');self.batch();claim=next_pages(self.out)['pages'][0]
        page=Path(claim['page']);before=sha(page/'texto.png');_,project=load_page(page)
        wrong=dict(base_sha256='stale',image_sha256=project['image_sha256'],coverage_reviewed=True,changes=[])
        with self.assertRaises(ValueError):apply_correction(page,wrong,claim['token'])
        self.assertEqual(sha(page/'texto.png'),before)

    def test_approval_requires_review_of_visible_residual_ink(self):
        self.image('001.png')
        self.batch()
        claim = next_pages(self.out)['pages'][0]
        page = Path(claim['page'])
        _, project = load_page(page)
        correction = dict(base_sha256=claim['project_sha256'], image_sha256=project['image_sha256'],
                          coverage_reviewed=True,
                          changes=[dict(action='approve', id=u['id'], source_text='はい', translation='Sí')
                                   for u in project['units'] if u['selected']])
        warning = dict(unit=project['units'][0]['id'], bbox=[8, 4, 12, 10], sha256='example')
        with patch('limpieza_ps.avisos_tinta_residual', return_value=[warning]):
            with self.assertRaisesRegex(ValueError, 'Tinta residual'):
                apply_correction(page, correction, claim['token'])
            self.assertEqual(sha(page/'revision.json'), claim['project_sha256'])
            correction['retained_ink'] = {'example': 'Parte confirmada del dibujo.'}
            self.assertTrue(apply_correction(page, correction, claim['token'])['reviewed'])
        _, project = load_page(page)
        self.assertEqual(project['retained_ink'], correction['retained_ink'])

    def test_wait_receives_page_published_later(self):
        self.out.mkdir();atomic_json(self.out/'lote.json',dict(status='running',updated=time.time()))
        self.image('001.png')
        error=[]
        def producer():
            try:time.sleep(.1);self.batch()
            except Exception as e:error.append(e)
        worker=threading.Thread(target=producer);worker.start()
        result=next_pages(self.out,wait_seconds=3)
        worker.join();self.assertEqual(error,[]);self.assertEqual(result['status'],'ready')

    def test_wait_is_bounded_and_returns_waiting(self):
        self.out.mkdir();atomic_json(self.out/'lote.json',dict(status='running',updated=time.time()))
        start=time.monotonic();result=next_pages(self.out,wait_seconds=.05)
        self.assertEqual(result['status'],'waiting');self.assertLess(time.monotonic()-start,.5)

    def test_failed_publication_rolls_back_the_previous_masks(self):
        self.image('001.png');self.batch();claim=next_pages(self.out)['pages'][0]
        page=Path(claim['page']);_,project=load_page(page)
        before={name:sha(page/name) for name in CORE_FILES}
        correction=dict(base_sha256=claim['project_sha256'],image_sha256=project['image_sha256'],
                        coverage_reviewed=False,changes=[dict(action='update',id='texto_0001',
                        mask_edits=[dict(op='remove',polygon=[[0,0],[3,0],[3,3],[0,3]])])])
        original=atomic_json
        def failing(path,value):
            if Path(path).name=='completo.json':raise OSError('Prueba de fallo al publicar')
            return original(path,value)
        with patch('revision_lote.atomic_json',side_effect=failing):
            with self.assertRaises(OSError):apply_correction(page,correction,claim['token'])
        self.assertEqual(before,{name:sha(page/name) for name in CORE_FILES})
        load_page(page)

    def test_card_does_not_return_large_contour_arrays(self):
        self.image('001.png');self.batch();page=self.out/'paginas/001.png'
        card=unit_card(page,'texto_0001')
        self.assertEqual(card['unit']['id'],'texto_0001')
        self.assertNotIn('balloon_polygon',card['unit'])
        self.assertIn('base_sha256',card)

    def test_blocked_page_is_not_claimed_again(self):
        self.image('001.png');self.batch();claim=next_pages(self.out)['pages'][0]
        page=Path(claim['page']);_,project=load_page(page)
        patch_data=dict(base_sha256=claim['project_sha256'],image_sha256=project['image_sha256'],
                        coverage_reviewed=False,needs_human_review=True,changes=[])
        apply_correction(page,patch_data,claim['token'])
        result=next_pages(self.out)
        self.assertEqual(result['status'],'blocked');self.assertEqual(result['blocked'],1)

    def test_split_recomputes_child_text_bbox_and_avoids_typeo_pending(self):
        import cv2
        from preparacion import contour, rect_polygon
        from revision_lote import create_page, atomic_json, manifest
        rgb = np.full((300, 420, 3), 255, np.uint8)
        labels = np.zeros((300, 420), np.int32)
        labels[100:190, 85:130] = 1
        labels[105:195, 290:335] = 1
        rgb[labels == 1] = 0
        left_mask = np.zeros((300, 420), np.uint8)
        right_mask = np.zeros((300, 420), np.uint8)
        cv2.ellipse(left_mask, (110, 150), (70, 95), 0, 0, 360, 255, -1)
        cv2.ellipse(right_mask, (310, 150), (70, 95), 0, 0, 360, 255, -1)
        combined = np.maximum(left_mask, right_mask)
        cv2.rectangle(combined, (160, 135), (260, 165), 255, -1)
        raw_src = self.source / 'split.png'
        Image.fromarray(rgb).save(raw_src)
        page = self.out / 'paginas' / 'split.png'
        parent = dict(
            id='texto_0001', source_ids=[1], kind='bubble_white', selected=True, reviewed=False,
            text_bbox=[85, 100, 335, 195],
            balloon_polygon=contour(combined),
            placement_bbox=[95, 110, 145, 190],
            possible_connected_balloon=True,
            source_text='', translation=None,
        )
        create_page(page, raw_src, rgb, labels, [parent], padding=2)
        atomic_json(page / 'completo.json', dict(files=manifest(page), visually_reviewed=False, needs_review=True))
        claim = next_pages(self.out)['pages'][0]
        _, proj = load_page(page)
        patch_data = dict(
            base_sha256=claim['project_sha256'], image_sha256=proj['image_sha256'],
            coverage_reviewed=False,
            changes=[dict(
                action='split', id='texto_0001',
                children=[
                    dict(id='texto_0001_a', balloon_polygon=contour(left_mask),
                         placement_bbox=[70, 90, 150, 210],
                         mask_edits=[dict(op='keep_inside', polygon=rect_polygon([40, 50, 180, 250]))]),
                    dict(id='texto_0001_b', balloon_polygon=contour(right_mask),
                         placement_bbox=[270, 90, 350, 210],
                         mask_edits=[dict(op='keep_inside', polygon=rect_polygon([240, 50, 380, 250]))]),
                ],
            )],
        )
        apply_correction(page, patch_data, claim['token'])
        _, updated = load_page(page)
        by_id = {u['id']: u for u in updated['units']}
        self.assertEqual(by_id['texto_0001_a']['text_bbox'], [85, 100, 130, 190])
        self.assertEqual(by_id['texto_0001_b']['text_bbox'], [290, 105, 335, 195])
        self.assertFalse(by_id['texto_0001_a'].get('typeo_reconstruction_pending', False))
        self.assertFalse(by_id['texto_0001_b'].get('typeo_reconstruction_pending', False))

    def test_vista_lightweight_raw_overlay_ids_crop_and_limpieza_metadata(self):
        from revision_lote import preview, vista_raw, vista_limpieza
        big = self.source / 'big.png'
        Image.new('RGB', (400, 300), 'white').save(big)
        self.batch()
        page = self.out / 'paginas' / 'big.png'
        raw_sha_before = sha(page / 'raw.png')
        tmp_views = self.root / 'views'
        tmp_views.mkdir()

        raw_out = tmp_views / 'raw.jpg'
        raw_info = vista_raw(page, raw_out, max_side=200, quality=80)
        self.assertEqual((raw_info['width'], raw_info['height']), (200, 150))
        self.assertEqual((raw_info['native_width'], raw_info['native_height']), (400, 300))
        with Image.open(raw_out) as im:
            self.assertEqual(im.size, (200, 150))
        self.assertEqual(sha(page / 'raw.png'), raw_sha_before)
        with self.assertRaises(ValueError):
            vista_raw(page, page / 'raw.png')

        ov_out = tmp_views / 'overlay.jpg'
        preview(page, ov_out, max_side=200, show_ids=True)
        with Image.open(ov_out) as im:
            self.assertEqual(im.size, (200, 150))

        crop_out = tmp_views / 'crop.png'
        preview(page, crop_out, crop=[10, 20, 110, 100], show_ids=True)
        with Image.open(crop_out) as im:
            self.assertEqual(im.size, (100, 80))

        clean_out = tmp_views / 'limpieza.jpg'
        clean_info = vista_limpieza(page, clean_out, max_side=200)
        self.assertTrue(clean_out.is_file())
        with Image.open(clean_out) as im:
            self.assertEqual(im.size, (200, 150))
        for key in ('vista', 'tinta_residual', 'genfill_units', 'genfill_pending', 'solid_colors', 'limpio_sin_alertas'):
            self.assertIn(key, clean_info)
        self.assertIsInstance(clean_info['genfill_units'], list)
        self.assertIsInstance(clean_info['limpio_sin_alertas'], bool)

    def test_reopen_claims_already_reviewed_page_and_requires_prefix(self):
        self.image('001.png')
        self.batch()
        claim = next_pages(self.out)['pages'][0]
        page = Path(claim['page'])
        _, project = load_page(page)
        correction = dict(
            base_sha256=claim['project_sha256'], image_sha256=project['image_sha256'],
            coverage_reviewed=True,
            changes=[dict(action='approve', id=u['id'], source_text='はい', translation='Sí')
                     for u in project['units'] if u['selected']],
        )
        apply_correction(page, correction, claim['token'])
        self.assertEqual(next_pages(self.out)['pages'], [])
        with self.assertRaisesRegex(ValueError, '--reabrir'):
            next_pages(self.out, reopen=True)
        reopened = next_pages(self.out, prefix='001.png', reopen=True)
        self.assertEqual(len(reopened['pages']), 1)
        self.assertEqual(next_pages(self.out, prefix='001.png', reopen=True)['pages'], [])

    def test_clean_residuals_adds_ink_and_approves_in_one_pass(self):
        from preparacion import rect_polygon
        from revision_lote import create_page, manifest
        from limpieza_ps import avisos_tinta_residual, build_cleaning
        rgb = np.full((240, 260, 3), 255, np.uint8)
        labels = np.zeros((240, 260), np.int32)
        labels[80:94, 80:94] = 1
        rgb[80:94, 80:94] = 0
        rgb[112:117, 98:103] = 0  # Isolated mark missed by detector.
        raw_src = self.source / 'res.png'
        Image.fromarray(rgb).save(raw_src)
        page = self.out / 'paginas' / 'res.png'
        unit = dict(
            id='texto_0001', source_ids=[1], kind='bubble_white', selected=True, reviewed=False,
            text_bbox=[60, 76, 140, 120],
            balloon_polygon=rect_polygon([30, 20, 230, 215]),
            placement_bbox=[60, 60, 200, 180],
            source_text='', translation=None,
        )
        create_page(page, raw_src, rgb, labels, [unit], padding=0)
        atomic_json(page / 'completo.json', dict(files=manifest(page), visually_reviewed=False, needs_review=True))
        claim = next_pages(self.out)['pages'][0]
        _, proj = load_page(page)
        solid, gen = build_cleaning(rgb, labels, proj)
        warnings = avisos_tinta_residual(rgb, proj, solid, gen)
        self.assertEqual(len(warnings), 1)
        patch_data = dict(
            base_sha256=claim['project_sha256'], image_sha256=proj['image_sha256'],
            coverage_reviewed=True,
            clean_residuals=[warnings[0]['sha256']],
            changes=[dict(action='approve', id='texto_0001', source_text='はい…', translation='Sí…')],
        )
        result = apply_correction(page, patch_data, claim['token'])
        self.assertTrue(result['reviewed'])
        _, updated = load_page(page)
        solid2, gen2 = build_cleaning(rgb, labels, updated)
        self.assertEqual(avisos_tinta_residual(rgb, updated, solid2, gen2), [])

    def test_validate_composition_rejects_overflow_and_keeps_lease(self):
        self.image('001.png')
        self.batch()
        claim = next_pages(self.out)['pages'][0]
        page = Path(claim['page'])
        _, project = load_page(page)
        before_sha = sha(page / 'revision.json')
        correction = dict(
            base_sha256=claim['project_sha256'], image_sha256=project['image_sha256'],
            coverage_reviewed=True,
            changes=[dict(action='approve', id=u['id'], source_text='はい', translation='Texto largo')
                     for u in project['units'] if u['selected']],
        )
        with patch('typeo_plan.compose_page', side_effect=ValueError('texto_0001: Amplía el cuadro.')):
            with self.assertRaisesRegex(ValueError, 'texto_0001'):
                apply_correction(page, correction, claim['token'], validate_composition=True)
        self.assertEqual(sha(page / 'revision.json'), before_sha)
        self.assertTrue((page / 'revision_en_curso.json').exists())

    def test_claim_bundle_omits_clean_limpieza_and_renders_when_alerted(self):
        from revision_lote import claim_bundle
        clean_src = self.source / '001_clean.png'
        Image.new('RGB', (400, 300), 'white').save(clean_src)
        dirty_src = self.source / '002_dirty.png'
        arr = np.full((300, 400, 3), 255, np.uint8)
        arr[::2, :] = 120  # Screentone triggers GenFill on the unit.
        Image.fromarray(arr).save(dirty_src)
        self.batch()
        tmp_views = self.root / 'bundle'
        res = claim_bundle(self.out, tmp_views, limit=4, wait_seconds=0, max_side=200, quality=80)
        self.assertEqual(len(res['pages']), 2)
        p_clean, p_dirty = res['pages']
        self.assertTrue(Path(p_clean['raw_vista']).is_file())
        self.assertTrue(Path(p_clean['ids_vista']).is_file())
        self.assertTrue(p_clean['limpieza']['limpio_sin_alertas'])
        self.assertIsNone(p_clean['limpieza_vista'])
        self.assertFalse(p_dirty['limpieza']['limpio_sin_alertas'])
        self.assertTrue(Path(p_dirty['limpieza_vista']).is_file())
        self.assertIn('image_sha256', p_clean)
        self.assertTrue(p_clean['units'])
        self.assertIn('fondo_globo', p_clean['units'][0])

    def test_claim_bundle_single_view_and_release_on_failure(self):
        from revision_lote import claim_bundle
        for name in ('001.png', '002.png'):
            Image.new('RGB', (400, 300), 'white').save(self.source / name)
        self.batch()
        views = self.root / 'one-view'
        with patch('revision_lote._vista_anotada', side_effect=OSError('No se pudo guardar')):
            with self.assertRaisesRegex(OSError, 'No se pudo guardar'):
                claim_bundle(self.out, views, wait_seconds=0, single_view=True)
        self.assertEqual(list(self.out.rglob('revision_en_curso.json')), [])

        result = claim_bundle(self.out, views, wait_seconds=0, single_view=True, max_side=200)
        self.assertEqual(len(result['pages']), 2)
        for page in result['pages']:
            self.assertNotIn('raw_vista', page)
            self.assertNotIn('ids_vista', page)
            self.assertEqual(page['ids_sin_etiqueta'], ['texto_0001'])
            with Image.open(page['lectura_vista']) as view:
                self.assertEqual(max(view.size), 200)
            self.assertTrue((Path(page['page']) / 'revision_en_curso.json').is_file())

    def test_apply_keep_lease_and_view_dir_allows_single_token_approval(self):
        self.image('001.png')
        self.batch()
        claim = next_pages(self.out)['pages'][0]
        page = Path(claim['page'])
        _, project = load_page(page)
        views = self.root / 'views'
        # Cannot use keep_lease when coverage_reviewed=True.
        with self.assertRaisesRegex(ValueError, '--mantener-reserva'):
            apply_correction(
                page,
                dict(base_sha256=claim['project_sha256'], image_sha256=project['image_sha256'],
                     coverage_reviewed=True, changes=[]),
                claim['token'],
                keep_lease=True,
            )
        # Intermediate geometry edit keeps the lease and refreshes views.
        step1 = apply_correction(
            page,
            dict(base_sha256=claim['project_sha256'], image_sha256=project['image_sha256'],
                 coverage_reviewed=False,
                 changes=[dict(action='update', id='texto_0001',
                               mask_edits=[dict(op='remove', polygon=[[0, 0], [2, 0], [2, 2], [0, 2]])])]),
            claim['token'],
            keep_lease=True,
            view_dir=views,
            max_side=200,
            view_crop=[0, 0, 23, 18],
        )
        self.assertTrue(step1['token_vigente'])
        self.assertFalse(step1['reviewed'])
        self.assertTrue((page / 'revision_en_curso.json').exists())
        self.assertTrue(Path(step1['ids_vista']).is_file())
        with Image.open(step1['ids_vista']) as view:
            self.assertEqual(view.size, (23, 18))
        self.assertIn('limpieza', step1)
        # Approve immediately with the exact same token (no siguiente --prefijo needed).
        step2 = apply_correction(
            page,
            dict(base_sha256=step1['project_sha256'], image_sha256=project['image_sha256'],
                 coverage_reviewed=True,
                 changes=[dict(action='approve', id=u['id'], source_text='はい', translation='Sí')
                          for u in project['units'] if u['selected']]),
            claim['token'],
        )
        self.assertTrue(step2['reviewed'])
        self.assertFalse((page / 'revision_en_curso.json').exists())

    def test_apply_approval_enforces_frame_integrity(self):
        from preparacion import rect_polygon
        from revision_lote import create_page, manifest
        rgb = np.full((200, 200, 3), 255, np.uint8)
        labels = np.zeros((200, 200), np.int32)
        labels[40:60, 40:60] = 1
        labels[40:60, 120:140] = 2
        rgb[labels > 0] = 0
        src = self.source / 'overlap.png'
        Image.fromarray(rgb).save(src)
        page = self.out / 'paginas' / 'overlap.png'
        u1 = dict(id='texto_0001', source_ids=[1], kind='bubble_white', selected=True, reviewed=False,
                  text_bbox=[40, 40, 60, 60], balloon_polygon=rect_polygon([10, 10, 190, 190]),
                  placement_bbox=[30, 30, 130, 130], source_text='a', translation='a')
        u2 = dict(id='texto_0002', source_ids=[2], kind='bubble_white', selected=True, reviewed=False,
                  text_bbox=[120, 40, 140, 60], balloon_polygon=rect_polygon([10, 10, 190, 190]),
                  placement_bbox=[90, 30, 170, 130], source_text='b', translation='b')
        create_page(page, src, rgb, labels, [u1, u2], padding=0)
        atomic_json(page / 'completo.json', dict(files=manifest(page), visually_reviewed=False, needs_review=True))
        claim = next_pages(self.out)['pages'][0]
        _, proj = load_page(page)
        # Force overlapping typeo_frame without pending flag and verify approval rejects while keeping lease.
        proj['units'][0]['typeo_frame'] = rect_polygon([30, 30, 130, 130])
        proj['units'][0]['typeo_bbox'] = [35, 35, 125, 125]
        proj['units'][0]['typeo_reconstruction_pending'] = False
        proj['units'][1]['typeo_frame'] = rect_polygon([90, 30, 170, 130])
        proj['units'][1]['typeo_bbox'] = [95, 35, 165, 125]
        proj['units'][1]['typeo_reconstruction_pending'] = False
        from revision_lote import verificar_integridad_cuadros
        with self.assertRaisesRegex(ValueError, 'solapados'):
            verificar_integridad_cuadros(proj)
        # Also verify apply_correction blocks approval when verificar_integridad_cuadros reports pending frames.
        with patch('revision_lote.verificar_integridad_cuadros', return_value=['texto_0001']):
            with self.assertRaisesRegex(ValueError, 'cuadros pendientes'):
                apply_correction(
                    page,
                    dict(base_sha256=claim['project_sha256'], image_sha256=proj['image_sha256'],
                         coverage_reviewed=True,
                         changes=[dict(action='approve', id='texto_0001', source_text='a', translation='a'),
                                  dict(action='approve', id='texto_0002', source_text='b', translation='b')]),
                    claim['token'],
                )
        self.assertTrue((page / 'revision_en_curso.json').exists())
