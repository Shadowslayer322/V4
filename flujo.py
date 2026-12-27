"""One local pipeline: text detection, balloon geometry and joint export."""
import copy
import hashlib
import json
from pathlib import Path
import shutil

from motor import export_result
from preparacion import build_units, prepare_page


def geometry_signature(labels, regions):
    digest = hashlib.sha256(labels.tobytes())
    digest.update(json.dumps([(r['id'], r['bbox']) for r in regions]).encode())
    return digest.hexdigest()


def detect_all(engine, rgb, threshold=.5, giant=False, progress=lambda msg: None, manga_profile=None):
    prob, labels, regions = engine.detect(rgb, threshold, giant, progress)
    units = build_units(rgb, labels, regions, progress, manga_profile=manga_profile)
    return prob, labels, regions, units, geometry_signature(labels, regions)


def export_all(target, image, rgb, labels, regions, padding=3, units=None, signature=None, manga_profile=None):
    if (units is None or signature != geometry_signature(labels, regions)
            or getattr(units,'manga_profile',None) != manga_profile):
        units = build_units(rgb, labels, regions, manga_profile=manga_profile)
    else:
        units = copy.deepcopy(units)
    current = {r['id']: r for r in regions}
    for unit in units:
        sources = [current[i] for i in unit['source_ids']]
        unit['selected'] = any(r['selected'] for r in sources)
        unit['source_text'] = sources[0].get('text', '') if len(sources) == 1 else ''
    target = Path(target)
    export_result(target, image, rgb, labels, regions, padding)
    # This export is explicitly replacing the page's current detection.
    shutil.copy2(target / 'textos.json', target / 'deteccion_original.json')
    shutil.copy2(target / 'seleccion.npz', target / 'deteccion_original.npz')
    return prepare_page(target, units=units)
