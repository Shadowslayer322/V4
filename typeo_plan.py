"""Build and cache validated page compositions for both Photoshop stages."""
import argparse
from functools import lru_cache
from importlib.metadata import PackageNotFoundError, version
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from revision_lote import atomic_json, sha
from typeo_previo import SYMBOLS, SYMBOL_FONT, fonts, prepare_unit

COMPOSITION_FIELDS = ('id', 'kind', 'balloon_type', 'translation', 'typeo_bbox', 'placement_bbox', 'text_bbox',
                      'typeo_layout_override', 'typeo_rotation', 'typeo_style', 'typeo_frame',
                      'balloon_polygon', 'manga_typography', 'glossary_matches')


@lru_cache(maxsize=1)
def engine_signature():
    try:
        dictionary = version('pyphen')
    except PackageNotFoundError:
        dictionary = None
    return [sha(Path(__file__)), sha(Path(__file__).with_name('typeo_previo.py')), dictionary]


@lru_cache(maxsize=512)
def font_signature(name):
    face = fonts().get(name.casefold())
    if face is None:
        return None
    postscript, path, index = face
    stat = path.stat()
    return [postscript, str(path), index, stat.st_size, stat.st_mtime_ns]


def outline(unit, page_width, background, scale):
    style = unit.get('manga_typography', {})
    stroke = unit.get('typeo_style', {}).get('stroke') or {}
    width, color = stroke.get('width_px', 0), stroke.get('color', '#FFFFFF')
    if style.get('stroke_white_px', 0) > width:
        width, color = style['stroke_white_px'], '#FFFFFF'
    if style.get('stroke_black_px', 0) > 0:
        width, color = style['stroke_black_px'], '#000000'
    if unit['kind'] == 'outside':
        ink = style.get('color') or [0, 0, 0]
        luminance = sum(value*weight for value, weight in zip(ink, (.2126, .7152, .0722)))
        color = '#000000' if luminance >= 150 else '#FFFFFF'
        if not width:
            base = style.get('outside_white_stroke_at_2000', 7)*page_width/2000
            # Raise the outline on busy art within the margin already reserved for it.
            difficult = background is not None and (
                background[1] >= 64 or abs(background[0]-luminance) <= 55)
            width = base if difficult else base*.78
        if style.get('outside_stroke_locked'):
            width = max(1, style['outside_white_stroke_at_2000']*page_width/2000)
    elif style.get('sin_borde_forzado'):
        width = 0
    return {'enabled': bool(width), 'color': color, 'position': 'outside',
            'width_px': round(max(1, width*scale), 2) if width else 0}


def exterior_background(gray, unit):
    if gray is None or unit['kind'] != 'outside':
        return None
    a, b, c, d = unit.get('typeo_bbox') or unit['placement_bbox']
    h, w = gray.shape
    a, b, c, d = max(0, a), max(0, b), min(w, c), min(h, d)
    crop = gray[b:d, a:c]
    if crop.size == 0:
        return None
    keep = np.ones(crop.shape, dtype=bool)
    x, y, right, bottom = unit.get('text_bbox') or [0, 0, 0, 0]
    if min(c, right) > max(a, x) and min(d, bottom) > max(b, y):
        keep[max(0, y-b):min(d, bottom)-b, max(0, x-a):min(c, right)-a] = False
    samples = crop[keep]
    if samples.size < 16:
        return None
    low, median, high = np.percentile(samples, [10, 50, 90])
    return float(median), float(high-low)


def page_cache(batch, project_path):
    relative = project_path.relative_to(batch).as_posix()
    key = hashlib.sha256(relative.encode()).hexdigest()
    return batch / '.trabajo' / 'typeo_cache' / (key + '.json')


def compose_page(project, raw, cache, *, dimensions=None, ppi=72, defer_fixed=False):
    width, height = project['width'], project['height']
    out_width, out_height = dimensions or (width, height)
    x, y = out_width/width, out_height/height
    if dimensions and abs(out_height-height*x) > 1 and abs(out_width-width*y) > 1:
        raise ValueError('La página escalada debe conservar la proporción de la RAW.')
    ratio = min(x, y)
    profile = project.get('manga_profile') or {}
    default_font = profile.get('default_style', {}).get('font')
    units = [u for u in project['units'] if u['selected'] and u.get('role') != 'editorial']
    try:
        previous = json.loads(cache.read_bytes())
    except (OSError, ValueError):
        previous = {}
    gray = None
    read_background = False
    raw_signature = project.get('raw_sha256') or project.get('image_sha256') or (sha(raw) if raw.is_file() else None)
    records, result, errors = {}, {}, []
    for unit in units:
        ident = unit['id']
        style = unit.get('manga_typography', {})
        names = style.get('fonts') or [style.get('font')]
        names = [name for name in [*names, default_font or 'ArialMT'] if name]
        if SYMBOLS.intersection(unit['translation']):
            names.append(SYMBOL_FONT)
        payload = [engine_signature(), dimensions, width, height, ppi, defer_fixed, default_font,
                   {k: unit.get(k) for k in COMPOSITION_FIELDS}, [font_signature(n) for n in names],
                   raw_signature if unit['kind'] == 'outside' else None]
        key = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
        saved = previous.get(ident) or {}
        if saved.get('key') == key:
            records[ident] = saved
            result[ident] = saved['composition']
            continue
        if unit['kind'] == 'outside' and not read_background:
            read_background = True
            if raw.is_file():
                with Image.open(raw) as image:
                    gray = np.asarray(image.convert('L'))
        scaled = unit
        if dimensions:
            a, b, c, d = unit.get('typeo_bbox') or unit['placement_bbox']
            scaled = dict(unit, typeo_bbox=[a*x, b*y, (c-1)*x+1, (d-1)*y+1])
            if unit.get('balloon_polygon'):
                scaled['balloon_polygon'] = [[px*x, py*y] for px, py in unit['balloon_polygon']]
            # Preserve sizes learned at the RAW geometry before converting pixels.
            adjusted = dict(style)
            if adjusted.get('size'):
                adjusted['size'] *= ratio
            elif adjusted.get('reference_width'):
                adjusted['reference_width'] *= x/ratio
            else:
                adjusted['size'] = (adjusted.get('size_pt') or 20)*ratio
            if adjusted.get('min_size_pt') and not adjusted.get('reference_width'):
                adjusted['min_size_pt'] *= ratio
            scaled['manga_typography'] = adjusted
        try:
            composition = prepare_unit(scaled, out_width, default_font, ppi=ppi, defer_fixed=defer_fixed)
        except ValueError as error:
            errors.append(f'{ident}: {error}')
            continue
        if dimensions and composition.get('effects', {}).get('outer_glow_px'):
            composition['effects']['outer_glow_px'] = max(1, composition['effects']['outer_glow_px']*ratio)
        composition['stroke'] = outline(unit, width, exterior_background(gray, unit), ratio)
        if composition['stroke']['width_px'] > (250 if dimensions else 32):
            errors.append(f'{ident}: el grosor del contorno supera el límite de Photoshop.')
            continue
        records[ident] = dict(key=key, composition=composition)
        result[ident] = composition
    if errors:
        raise ValueError('; '.join(errors))
    if records != previous:
        cache.parent.mkdir(parents=True, exist_ok=True)
        atomic_json(cache, records)
    return result


def scaled_ppi(image):
    if image.format == 'PSD':
        # Photoshop Image Resource 1005 stores horizontal resolution as a 16.16 fixed value.
        for ident, _, data in image.resources:
            if ident == 1005 and len(data) >= 4:
                return int.from_bytes(data[:4], 'big')/65536 or 72
    return (image.info.get('dpi') or (72, 72))[0] or 72


def prepare_scaled(plan_path, cache, forced_ppi=None):
    plan = json.loads(plan_path.read_text(encoding='utf-8-sig'))
    result = []
    for page in plan['pages']:
        project_path = Path(page['project'])
        project = json.loads(project_path.read_bytes())
        with Image.open(page['scaled_source']) as image:
            dimensions, ppi = image.size, forced_ppi or scaled_ppi(image)
        try:
            result.append(compose_page(project, project_path.parent / project.get('raw', 'raw.png'),
                                       cache/f'{page["project_sha256"]}.json',
                                       dimensions=dimensions, ppi=ppi))
        except ValueError as error:
            raise ValueError(f'{page["relative_project"]}: {error}') from error
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('plan', type=Path)
    parser.add_argument('cache', type=Path)
    parser.add_argument('--ppi', type=float)
    args = parser.parse_args()
    print(json.dumps({'pages': prepare_scaled(args.plan, args.cache, args.ppi)}))
