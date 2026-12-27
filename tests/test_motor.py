import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from motor import decode_ctc, export_result, regions_from_prob, selection_mask, starts


class MotorTests(unittest.TestCase):
    def test_tiles_cover_small_and_large_pages(self):
        for length in (1, 32, 768, 769, 1500, 2600):
            covered = np.zeros(length, bool)
            for p in starts(length, 768, 128):
                covered[p:p + 768] = True
            self.assertTrue(covered.all())

    def test_ctc_keeps_duplicate_characters_separated_by_blank(self):
        p = np.array([[0, .9, .1, 0], [0, .8, .2, 0], [1, 0, 0, 0],
                      [0, .9, .1, 0], [0, 0, .1, .9]])
        text, confidence = decode_ctc(p, ['', 'A', 'B', ' '])
        self.assertEqual(text, 'AA ')
        self.assertAlmostEqual(confidence, .9)

    def test_excluded_block_does_not_enter_mask_and_padding_stays_clipped(self):
        labels = np.zeros((30, 40), np.int32)
        labels[:4, :4], labels[15:20, 25:30] = 1, 2
        regions = [dict(id=1, selected=True), dict(id=2, selected=False)]
        mask = selection_mask(labels, regions, 3)
        self.assertEqual(mask.shape, labels.shape)
        self.assertEqual(mask[0, 0], 255)
        self.assertEqual(mask[17, 27], 0)
        self.assertEqual(mask[7, 7], 0)

    def test_components_keep_confident_text_and_drop_noise(self):
        prob = np.zeros((200, 300), np.float32)
        prob[20:30, 30:50] = .99
        prob[120:130, 200:220] = .99
        prob[80:82, 100:102] = .99
        labels, regions = regions_from_prob(prob)
        self.assertEqual(len(regions), 2)
        self.assertEqual(labels[80, 100], 0)
        self.assertEqual(regions[0]['bbox'], [30, 20, 50, 30])

    def test_manual_region_export_roundtrip(self):
        rgb = np.full((20, 30, 3), 255, np.uint8)
        labels = np.zeros((20, 30), np.int32)
        regions = [dict(id=1, bbox=[5, 4, 12, 9], selected=True, source='manual', text='こんにちは')]
        with tempfile.TemporaryDirectory() as folder:
            export_result(folder, '001.png', rgb, labels, regions, 0)
            path = Path(folder)
            payload = json.loads((path / 'textos.json').read_text(encoding='utf-8'))
            self.assertEqual(payload['regions'][0]['text'], 'こんにちは')
            mask = np.asarray(Image.open(path / 'mascara.png'))
            self.assertEqual(int((mask > 0).sum()), 35)
            with np.load(path / 'seleccion.npz', allow_pickle=False) as data:
                np.testing.assert_array_equal(data['labels'], labels)

    def test_ort_providers_prefers_gpu_and_respects_cpu_only_override(self):
        import os
        from unittest.mock import patch
        from motor import ort_providers
        available = ['CPUExecutionProvider', 'DmlExecutionProvider', 'CUDAExecutionProvider']
        with patch('motor.ort.get_available_providers', return_value=available):
            with patch.dict(os.environ, {}, clear=True):
                self.assertEqual(
                    ort_providers(),
                    ['CUDAExecutionProvider', 'DmlExecutionProvider', 'CPUExecutionProvider'],
                )
            with patch.dict(os.environ, {'TRADUTOTAL_CPU_ONLY': '1'}, clear=True):
                self.assertEqual(ort_providers(), ['CPUExecutionProvider'])
            with patch.dict(os.environ, {'TRADUTOTAL_ORT_PROVIDERS': 'DmlExecutionProvider, MissingEP, CPUExecutionProvider'}, clear=True):
                self.assertEqual(ort_providers(), ['DmlExecutionProvider', 'CPUExecutionProvider'])

    def test_ort_reports_effective_provider_and_tries_directml_after_cuda_fallback(self):
        from unittest.mock import Mock, patch
        from motor import create_ort_session, ort

        cpu_session = Mock()
        cpu_session.get_providers.return_value = ['CPUExecutionProvider']
        dml_session = Mock()
        dml_session.get_providers.return_value = ['DmlExecutionProvider', 'CPUExecutionProvider']
        with patch('motor.ort_providers', return_value=[
            'CUDAExecutionProvider', 'DmlExecutionProvider', 'CPUExecutionProvider'
        ]), patch.object(ort, 'preload_dlls', create=True), patch.object(
            ort, 'InferenceSession', side_effect=[cpu_session, dml_session]
        ) as create, self.assertLogs('motor', level='INFO') as messages:
            self.assertIs(create_ort_session('layout.onnx'), dml_session)

        cuda_call, dml_call = create.call_args_list
        self.assertEqual(
            cuda_call.kwargs['providers'],
            [('CUDAExecutionProvider', {
                'arena_extend_strategy': 'kSameAsRequested',
                'cudnn_conv_algo_search': 'HEURISTIC',
                'use_tf32': '1',
            })],
        )
        self.assertFalse(cuda_call.kwargs['sess_options'].enable_mem_pattern)
        self.assertEqual(dml_call.kwargs['providers'], ['DmlExecutionProvider'])
        dml_options = dml_call.kwargs['sess_options']
        self.assertFalse(dml_options.enable_mem_pattern)
        self.assertEqual(dml_options.execution_mode, ort.ExecutionMode.ORT_SEQUENTIAL)
        self.assertIn('layout.onnx: DmlExecutionProvider, CPUExecutionProvider', messages.output[-1])

    def test_ort_uses_cpu_when_gpu_session_fails(self):
        from unittest.mock import Mock, patch
        from motor import create_ort_session, ort

        cpu_session = Mock()
        cpu_session.get_providers.return_value = ['CPUExecutionProvider']
        with patch('motor.ort_providers', return_value=['DmlExecutionProvider']), patch.object(
            ort, 'InferenceSession', side_effect=[RuntimeError('GPU unavailable'), cpu_session]
        ) as create, self.assertLogs('motor', level='INFO'):
            self.assertIs(create_ort_session('layout.onnx'), cpu_session)
        self.assertEqual(create.call_args.kwargs['providers'], ['CPUExecutionProvider'])

    def test_ort_force_cpu_skips_gpu_providers(self):
        from unittest.mock import Mock, patch
        from motor import create_ort_session, ort

        cpu_session = Mock()
        cpu_session.get_providers.return_value = ['CPUExecutionProvider']
        with patch('motor.ort_providers', return_value=['CUDAExecutionProvider', 'DmlExecutionProvider']), patch.object(
            ort, 'InferenceSession', return_value=cpu_session
        ) as create, self.assertLogs('motor', level='INFO'):
            self.assertIs(create_ort_session('layout.onnx', force_cpu=True), cpu_session)
        self.assertEqual(create.call_count, 1)
        self.assertEqual(create.call_args.kwargs['providers'], ['CPUExecutionProvider'])

    def test_koharu_falls_back_to_cpu_on_gpu_oom_or_decode_error(self):
        from unittest.mock import Mock, patch
        from koharu_layout import Koharu

        fake_labels = np.full((1, 4, 4), -10.0, dtype=np.float32)
        fake_masks = np.zeros((1, 4, 16, 16), dtype=np.float32)
        image = np.full((64, 48, 3), 255, dtype=np.uint8)

        for error in (
            RuntimeError('8007000E out of memory'),
            UnicodeDecodeError('utf-8', b'\xf3', 0, 1, 'invalid continuation byte'),
        ):
            with self.subTest(error=type(error).__name__):
                gpu_session = Mock()
                gpu_session.get_providers.return_value = ['CUDAExecutionProvider', 'CPUExecutionProvider']
                gpu_session.run.side_effect = error
                cpu_session = Mock()
                cpu_session.get_providers.return_value = ['CPUExecutionProvider']
                cpu_session.run.return_value = (fake_labels, fake_masks)
                with patch('motor.create_ort_session', side_effect=[gpu_session, cpu_session]) as factory:
                    detector = Koharu(Path('koharu.onnx'), 0.5)
                    self.assertEqual(detector.detect(image), [])
                self.assertEqual(factory.call_count, 2)
                self.assertTrue(factory.call_args_list[1].kwargs.get('force_cpu'))


if __name__ == '__main__':
    unittest.main()
