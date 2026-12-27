"""Independent Koharu Layout HighRes inference, shared with Detector_Globos_BT.

The original page is the only input. Capikoma detections cannot crop, seed,
filter or otherwise influence the model's instances.
"""
from functools import lru_cache
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parent
UPSTREAM = ROOT / 'integraciones' / 'BallonsTranslator'
REVISION = '8799852225022f066b6bf0a4b8ec5a4ce49ef7c9'
KOHARU_PATH = ROOT / 'models/koharu-layout-highres.onnx'
KOHARU_SHA256 = 'b2f8807dfd00adc82233f4456e79a32fdc32d658ddb2a7a0182c523c638e52ea'


@lru_cache(maxsize=1)
def layout_model():
    import hashlib
    from koharu_layout import Koharu
    if not KOHARU_PATH.is_file():
        raise RuntimeError('Falta Koharu Layout HighRes en models/koharu-layout-highres.onnx. Ejecuta: python preparar_modelos.py --descargar')
    if hashlib.sha256(KOHARU_PATH.read_bytes()).hexdigest() != KOHARU_SHA256:
        raise RuntimeError('El modelo Koharu no coincide con la version validada.')
    return Koharu(KOHARU_PATH, .50)


def detect_page_globes(rgb):
    """Same independent full-page model and defaults as Detector_Globos_BT.

    Capikoma masks/boxes are deliberately not arguments to this stage.
    """
    return layout_model().detect(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))


