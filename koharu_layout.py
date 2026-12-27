"""Inferencia local con la conversión ONNX de Koharu Layout HighRes."""

import logging
from dataclasses import dataclass
from pathlib import Path
import cv2
import numpy as np

LOGGER = logging.getLogger(__name__)


INPUT_SIZE = 1920
CLASSES = ("texto", "onomatopeya", "globo", "vineta")
IMAGE_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
IMAGE_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


@dataclass
class Region:
    label: str
    score: float
    box: tuple[int, int, int, int]
    mask: np.ndarray


def prepare(image):
    height, width = image.shape[:2]
    scale = INPUT_SIZE / max(height, width)
    scaled_width = max(1, round(width * scale))
    scaled_height = max(1, round(height * scale))
    resized = cv2.resize(image, (scaled_width, scaled_height),
                         interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
    rgb = np.full((INPUT_SIZE, INPUT_SIZE, 3), 255, dtype=np.uint8)
    rgb[:scaled_height, :scaled_width] = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
    normalized = (rgb.astype(np.float32) / 255 - IMAGE_MEAN) / IMAGE_STD
    return np.ascontiguousarray(normalized.transpose(2, 0, 1)[None]), scaled_width, scaled_height


def intersection(a, b):
    x1, y1 = max(a.box[0], b.box[0]), max(a.box[1], b.box[1])
    x2, y2 = min(a.box[2], b.box[2]), min(a.box[3], b.box[3])
    if x2 <= x1 or y2 <= y1:
        return 0
    a_mask = a.mask[y1-a.box[1]:y2-a.box[1], x1-a.box[0]:x2-a.box[0]]
    b_mask = b.mask[y1-b.box[1]:y2-b.box[1], x1-b.box[0]:x2-b.box[0]]
    return int(np.count_nonzero(a_mask & b_mask))


def duplicate(a, b):
    overlap = intersection(a, b)
    if not overlap:
        return False
    return overlap / (np.count_nonzero(a.mask) + np.count_nonzero(b.mask) - overlap) >= 0.65


def decode(labels, masks, page_size, scaled_size, bubble_threshold):
    width, height = page_size
    scaled_width, scaled_height = scaled_size
    logits = labels[0, :, :len(CLASSES)]
    scores = 1 / (1 + np.exp(-np.clip(logits, -70, 70)))
    thresholds = (0.25, 0.30, bubble_threshold, 0.40)
    regions = []
    for pair in np.argsort(-scores, axis=None, kind="stable")[:160]:
        query, class_id = np.unravel_index(pair, scores.shape)
        score = float(scores[query, class_id])
        if score < thresholds[class_id] or class_id == 3:
            continue
        grid = masks[0, query]
        projected = cv2.resize(grid, (INPUT_SIZE, INPUT_SIZE), interpolation=cv2.INTER_LINEAR)
        cropped = projected[:scaled_height, :scaled_width]
        binary = (cv2.resize(cropped, (width, height), interpolation=cv2.INTER_LINEAR) > 0).astype(np.uint8)
        x, y, w, h = cv2.boundingRect(binary)
        if not w or not h:
            continue
        region = Region(CLASSES[class_id], score, (x, y, x+w, y+h),
                        binary[y:y+h, x:x+w].copy())
        if not any(duplicate(region, earlier) for earlier in regions
                   if (earlier.label == "globo") == (region.label == "globo")):
            regions.append(region)
    return regions


class Koharu:
    def __init__(self, model: Path, threshold: float):
        from motor import create_ort_session

        self.model = model
        try:
            self.session = create_ort_session(model, enable_arena=True)
        except Exception as error:
            raise RuntimeError(f"ONNX Runtime no pudo abrir {model}: {error}") from error
        self.threshold = threshold

    def _run(self, tensor):
        return self.session.run(["labels", "masks"], {"input": tensor})

    def detect(self, image):
        tensor, scaled_width, scaled_height = prepare(image)
        try:
            labels, masks = self._run(tensor)
        except Exception as error:
            active = list(self.session.get_providers()) if hasattr(self.session, "get_providers") else []
            using_gpu = any(p in ("CUDAExecutionProvider", "DmlExecutionProvider") for p in active)
            if not using_gpu:
                raise RuntimeError(f"Falló la inferencia de Koharu: {error}") from error
            LOGGER.warning("Koharu GPU falló (%s); reintentando en CPU automáticamente.", error)
            from motor import create_ort_session
            self.session = create_ort_session(self.model, enable_arena=True, force_cpu=True)
            try:
                labels, masks = self._run(tensor)
            except Exception as cpu_error:
                raise RuntimeError(f"Falló la inferencia de Koharu en CPU: {cpu_error}") from cpu_error
        return decode(labels, masks, image.shape[1::-1], (scaled_width, scaled_height),
                      self.threshold)
