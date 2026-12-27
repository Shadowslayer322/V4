"""Local ONNX adapter. See NOTICE.md for upstream and parity limits.

No network calls. RGB 0..1 detector and CTC RGB -1..1 recognition match upstream.
The editable region and line grouping here is separate from the original Rust layout.
"""
from pathlib import Path
import argparse
import json
import logging
import os

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
LOGGER = logging.getLogger(__name__)


def load_image(path):
    with Image.open(path) as image:
        image = ImageOps.exif_transpose(image).convert('RGBA')
        background = Image.new('RGBA', image.size, 'white')
        background.alpha_composite(image)
        return np.asarray(background.convert('RGB')).copy()


def starts(length, tile, overlap):
    positions = list(range(0, max(length - tile, 0) + 1, tile - overlap))
    if positions[-1] + tile < length:
        positions.append(length - tile)
    return positions


def decode_ctc(probs, dictionary):
    indices = probs.argmax(axis=-1)
    text, scores, last = [], [], 0
    for row, index in zip(probs, indices):
        index = int(index)
        if index and index != last and index < len(dictionary):
            text.append(dictionary[index])
            scores.append(float(row[index]))
        last = index
    return ''.join(text), float(np.mean(scores)) if scores else 0.0


def ort_providers():
    """Choose the fastest available ONNX Runtime execution providers."""
    if os.environ.get('TRADUTOTAL_CPU_ONLY', '').strip().lower() in ('1', 'true', 'yes'):
        return ['CPUExecutionProvider']
    available = list(ort.get_available_providers())
    override = os.environ.get('TRADUTOTAL_ORT_PROVIDERS', '').strip()
    if override:
        chosen = [item.strip() for item in override.split(',') if item.strip() in available]
        return chosen or ['CPUExecutionProvider']
    preferred = [p for p in ('CUDAExecutionProvider', 'DmlExecutionProvider', 'CPUExecutionProvider') if p in available]
    return preferred or ['CPUExecutionProvider']


def create_ort_session(path, *, intra_threads=None, enable_arena=True, force_cpu=False):
    """Create an optimized ORT session with GPU auto-selection and CPU fallback."""
    path = Path(path)
    cpu = 'CPUExecutionProvider'
    providers = [cpu] if force_cpu else list(dict.fromkeys([*ort_providers(), cpu]))
    cuda_options = {
        'arena_extend_strategy': 'kSameAsRequested',
        'cudnn_conv_algo_search': 'HEURISTIC',
        'use_tf32': '1',
    }
    for provider in providers:
        options = ort.SessionOptions()
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        options.enable_cpu_mem_arena = enable_arena
        if intra_threads is not None:
            options.intra_op_num_threads = intra_threads
        if provider in ('DmlExecutionProvider', 'CUDAExecutionProvider'):
            options.enable_mem_pattern = False
        if provider == 'DmlExecutionProvider':
            options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        try:
            if provider == 'CUDAExecutionProvider':
                if hasattr(ort, 'preload_dlls'):
                    ort.preload_dlls()
                try:
                    session = ort.InferenceSession(str(path), sess_options=options,
                                                   providers=[(provider, cuda_options)])
                except Exception as opt_error:
                    LOGGER.warning('%s: %s opciones rechazadas (%s); reintentando por defecto',
                                   path.name, provider, opt_error)
                    session = ort.InferenceSession(str(path), sess_options=options, providers=[provider])
            else:
                session = ort.InferenceSession(str(path), sess_options=options, providers=[provider])
        except Exception as error:
            if provider == cpu:
                raise
            LOGGER.warning('%s: %s no pudo iniciar (%s)', path.name, provider, error)
            continue
        active = session.get_providers()
        if provider != cpu and provider not in active:
            LOGGER.warning('%s: %s no se activó', path.name, provider)
            continue
        LOGGER.info('%s: %s', path.name, ', '.join(active))
        return session


class Engine:
    def __init__(self, models=None):
        self.models = Path(models or os.environ.get('CAPIKOMA_OCR_MODELS', ROOT / 'models'))
        self.sessions = {}
        self.dictionaries = {}

    def session(self, name):
        if name not in self.sessions:
            path = self.models / name
            if not path.is_file():
                raise FileNotFoundError(f'Falta el modelo {path}. Ejecuta: python preparar_modelos.py --descargar')
            threads = min(6, max(1, (os.cpu_count() or 2) // 2))
            self.sessions[name] = create_ort_session(path, intra_threads=threads, enable_arena=True)
        return self.sessions[name]

    def mask_pass(self, rgb, progress=lambda message: None):
        session = self.session('manga-text-mask-shin3.onnx')
        h, w = rgb.shape[:2]
        tile, overlap = 768, 128
        total = np.zeros((h, w), np.float32)
        weight = np.zeros((h, w), np.float32)
        ramp = np.minimum(np.minimum(np.arange(tile) + 1, tile - np.arange(tile)), overlap) / overlap
        blend = (ramp[:, None] * ramp[None, :]).astype(np.float32)
        positions = [(x, y) for y in starts(h, tile, overlap) for x in starts(w, tile, overlap)]
        for n, (x, y) in enumerate(positions):
            progress(f'Detectando fragmento {n + 1}/{len(positions)}')
            cw, ch = min(tile, w - x), min(tile, h - y)
            canvas = np.full((tile, tile, 3), 255, np.uint8)
            canvas[:ch, :cw] = rgb[y:y + ch, x:x + cw]
            tensor = np.ascontiguousarray(canvas.transpose(2, 0, 1)[None], dtype=np.float32) / 255
            logits = session.run(['logit'], {'image': tensor})[0][0, 0, :ch, :cw]
            total[y:y + ch, x:x + cw] += logits * blend[:ch, :cw]
            weight[y:y + ch, x:x + cw] += blend[:ch, :cw]
        logits = total / np.maximum(weight, 1e-6)
        return 1 / (1 + np.exp(-np.clip(logits, -60, 60)))

    def detect(self, rgb, threshold=0.5, giant=False, progress=lambda message: None):
        h, w = rgb.shape[:2]
        scale = min(2600, max(1500, h)) / h
        nw, nh = max(1, round(w * scale)), max(1, round(h * scale))
        working = cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_LINEAR)
        prob = cv2.resize(self.mask_pass(working, progress), (w, h))
        if giant:
            half = cv2.resize(working, (max(32, nw // 2), max(32, nh // 2)))
            # Extra pass is an opt-in union; upstream's merge_giant is more selective.
            prob = np.maximum(prob, cv2.resize(self.mask_pass(half, progress), (w, h)))
        labels, regions = regions_from_prob(prob, threshold)
        return prob, labels, regions

    def lines(self, rgb, rect, japanese=False):
        h, w = rgb.shape[:2]
        x0, y0, x1, y1 = rect
        pad = max(12, min(60, min(x1 - x0, y1 - y0) // 3))
        a, b, c, d = max(0, x0 - pad), max(0, y0 - pad), min(w, x1 + pad), min(h, y1 + pad)
        crop = rgb[b:d, a:c]
        k = min(1, 1280 / max(w, h))
        nw = max(32, int(np.ceil(crop.shape[1] * k / 32)) * 32)
        nh = max(32, int(np.ceil(crop.shape[0] * k / 32)) * 32)
        data = cv2.resize(crop, (nw, nh)).astype(np.float32)[:, :, ::-1] / 255
        data = (data - np.array([.485, .456, .406], np.float32)) / np.array([.229, .224, .225], np.float32)
        session = self.session('ocr-lines-v5-mobile.onnx')
        prob = session.run(None, {session.get_inputs()[0].name: np.ascontiguousarray(data.transpose(2, 0, 1)[None])})[0].squeeze()
        count, labels, stats, _ = cv2.connectedComponentsWithStats((prob > .3).astype(np.uint8), 4)
        found = []
        for i in range(1, count):
            x, y, width, height, area = map(int, stats[i])
            if area < 6 or float(prob[labels == i].mean()) < .5:
                continue
            grow = area * 1.6 / (2 * (width + height))
            r = [max(0, int(a + (x - grow) * (c - a) / nw)),
                 max(0, int(b + (y - grow) * (d - b) / nh)),
                 min(w, int(a + (x + width + grow) * (c - a) / nw)),
                 min(h, int(b + (y + height + grow) * (d - b) / nh))]
            cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
            if x0 <= cx < x1 and y0 <= cy < y1:
                found.append(r)
        vertical = japanese and sum(r[3] - r[1] > 1.5 * (r[2] - r[0]) for r in found) * 2 > len(found)
        found.sort(key=lambda r: (-r[2], r[1]) if vertical else (r[1], r[0]))
        return [(r, vertical and r[3] - r[1] > r[2] - r[0]) for r in found]

    def read_line(self, rgb, rect, vertical=False, lang='ja'):
        h, w = rgb.shape[:2]
        x0, y0, x1, y1 = rect
        thick = x1 - x0 if vertical else y1 - y0
        pad = max(2, thick // 8)
        crop = rgb[max(0, y0 - pad):min(h, y1 + pad), max(0, x0 - pad):min(w, x1 + pad)]
        if vertical:
            crop = np.rot90(crop)
        height, width = crop.shape[:2]
        if not height or not width:
            return '', 0.0
        width = max(16, min(1920, round(width * 48 / height)))
        tensor = cv2.resize(crop, (width, 48)).astype(np.float32) / 127.5 - 1
        japanese = lang == 'ja'
        model = 'ocr-ja-manga-v6-small.onnx' if japanese else 'ocr-latin-capikoma-1.onnx'
        dictfile = 'ocr-ja-v6.dict.txt' if japanese else 'ocr-latin-capikoma-1.dict.txt'
        if dictfile not in self.dictionaries:
            self.dictionaries[dictfile] = (
                [''] + (self.models / dictfile).read_text(encoding='utf-8').rstrip('\r\n').splitlines() + [' ']
            )
        dictionary = self.dictionaries[dictfile]
        session = self.session(model)
        probs = session.run(None, {session.get_inputs()[0].name: np.ascontiguousarray(tensor.transpose(2, 0, 1)[None])})[0][0]
        return decode_ctc(probs, dictionary)

    def read(self, rgb, regions, lang='ja', progress=lambda message: None):
        out = []
        for n, region in enumerate(regions):
            progress(f'Leyendo bloque {n + 1}/{len(regions)}')
            lines = self.lines(rgb, region['bbox'], lang == 'ja')
            # Never silently omit a selected block if the line detector misses it.
            if not lines:
                r = region['bbox']
                lines = [(r, lang == 'ja' and r[3] - r[1] > r[2] - r[0])]
            read = [self.read_line(rgb, r, v, lang) for r, v in lines]
            text = ('' if lang == 'ja' else ' ').join(t for t, _ in read).strip()
            out.append(dict(region, text=text or '[?]', sure=float(np.mean([s for _, s in read])),
                            lines=[{'bbox': r, 'vertical': v} for r, v in lines]))
        return out


def regions_from_prob(prob, threshold=.5):
    """Upstream connected-component confidence rules and distance grouping.

    No balloon inference or fill_hollow/fill_bodies here; exact code stays in vendor.
    """
    h, w = prob.shape
    count, labels, stats, _ = cv2.connectedComponentsWithStats((prob >= threshold).astype(np.uint8), 8)
    areas = stats[:, cv2.CC_STAT_AREA]
    maxima = np.zeros(count, np.float32)
    np.maximum.at(maxima, labels.ravel(), prob.ravel())
    keep = np.flatnonzero((areas >= 12) & (maxima >= .8))
    keep = keep[keep != 0]
    parent = list(range(len(keep)))
    boxes = np.column_stack((stats[keep, 0], stats[keep, 1], stats[keep, 0] + stats[keep, 2], stats[keep, 1] + stats[keep, 3]))
    sizes = np.minimum(np.maximum(stats[keep, 2], stats[keep, 3]), 4 * np.minimum(stats[keep, 2], stats[keep, 3]) + 6)

    def find(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    for i, box in enumerate(boxes):
        other = boxes[i + 1:]
        dx = np.maximum(0, np.maximum(box[0], other[:, 0]) - np.minimum(box[2], other[:, 2]))
        dy = np.maximum(0, np.maximum(box[1], other[:, 1]) - np.minimum(box[3], other[:, 3]))
        limit = np.minimum(.7 * np.minimum(sizes[i], sizes[i + 1:]), .04 * h)
        for j in np.flatnonzero(dx * dx + dy * dy <= limit * limit) + i + 1:
            parent[find(i)] = find(int(j))
    groups = {}
    for i, label in enumerate(keep):
        groups.setdefault(find(i), []).append(int(label))
    valid = []
    for parts in groups.values():
        if int(areas[parts].sum()) < 60:
            continue
        sub = stats[parts]
        bbox = [int(sub[:, 0].min()), int(sub[:, 1].min()),
                int((sub[:, 0] + sub[:, 2]).max()), int((sub[:, 1] + sub[:, 3]).max())]
        valid.append((bbox, parts))
    valid.sort(key=lambda item: (((item[0][1] + item[0][3]) // 2) // max(1, h // 14), -(item[0][0] + item[0][2])))
    lookup = np.zeros(count, np.int32)
    regions = []
    sums = np.bincount(labels.ravel(), weights=prob.ravel(), minlength=count)
    for group_id, (bbox, parts) in enumerate(valid, 1):
        for part in parts:
            lookup[part] = group_id
        area = int(areas[parts].sum())
        score = float(sums[parts].sum() / area)
        bw, bh = bbox[2] - bbox[0], bbox[3] - bbox[1]
        long = float(np.hypot(bw, bh))
        line = len(parts) == 1 and long >= .06 * h and long >= 12 * max(1, area / max(long, 1))
        chosen = not (line or score < .66 or (.66 <= score < .885 and 100 <= area < 2000))
        regions.append({'id': group_id, 'bbox': bbox, 'area': area, 'score': score,
                        'selected': chosen, 'text': '', 'source': 'detector'})
    return lookup[labels], regions


def selection_mask(labels, regions, padding=3):
    chosen = [r['id'] for r in regions if r['selected'] and r.get('source') != 'manual']
    mask = np.isin(labels, chosen).astype(np.uint8) * 255
    for region in regions:
        if region['selected'] and region.get('source') == 'manual':
            x0, y0, x1, y1 = region['bbox']
            mask[y0:y1, x0:x1] = 255
    if padding:
        k = 2 * int(padding) + 1
        mask = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    return mask


def export_result(destination, image_path, rgb, labels, regions, padding=3, review=True):
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    mask = selection_mask(labels, regions, padding)
    Image.fromarray(mask).save(destination / 'mascara.png')
    if review:
        overlay = rgb.copy()
        chosen = mask > 0
        overlay[chosen] = (overlay[chosen] * .45 + np.array([0, 220, 140]) * .55).astype(np.uint8)
        Image.fromarray(overlay).save(destination / 'revision.png')
    payload = {'schema_version': 1, 'image': str(image_path), 'width': rgb.shape[1], 'height': rgb.shape[0],
               'coordinates': '[x0,y0,x1,y1], final exclusivo, píxeles originales',
               'padding': padding, 'engine': 'capikoma-python-adapter', 'regions': regions}
    (destination / 'textos.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    (destination / 'textos.txt').write_text('\n'.join(r.get('text') or '[?]' for r in regions if r['selected']), encoding='utf-8')
    # Exact labels keep holes and exclusions when reloading edited selections.
    np.savez_compressed(destination / 'seleccion.npz', labels=labels)
    return destination


def main():
    parser = argparse.ArgumentParser(description='OCR y selección local, modelos de Capikoma')
    parser.add_argument('image', type=Path)
    parser.add_argument('--salida', type=Path, default=ROOT / 'outputs' / 'cli')
    parser.add_argument('--idioma', choices=['ja', 'en', 'es'], default='ja')
    parser.add_argument('--solo-seleccion', action='store_true')
    parser.add_argument('--gigantes', action='store_true')
    parser.add_argument('--models', type=Path)
    args = parser.parse_args()
    engine = Engine(args.models)
    rgb = load_image(args.image)
    _, labels, regions = engine.detect(rgb, giant=args.gigantes, progress=print)
    if not args.solo_seleccion:
        chosen = engine.read(rgb, [r for r in regions if r['selected']], args.idioma, print)
        updates = {r['id']: r for r in chosen}
        regions = [updates.get(r['id'], r) for r in regions]
    print(export_result(args.salida, args.image, rgb, labels, regions))


if __name__ == '__main__':
    main()
