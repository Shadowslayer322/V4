"""Reusable manga settings, visual balloon hints and Photoshop typography."""
import copy
import json
import math
import re
from pathlib import Path

import cv2
import numpy as np

SPACING_FIELDS = ('tracking', 'kerning', 'vertical_scale_pct', 'min_leading_pct',
                  'min_horizontal_scale_pct', 'composition_weights', 'hyphen_protected')
SHAPES = ('normal', 'cuadro', 'grito', 'nube', 'negro', 'doble', 'exterior')


def validate_profile(data):
    if not isinstance(data, dict):
        raise ValueError('El perfil debe ser un objeto JSON.')
    result = copy.deepcopy(data)
    name = result.get('name')
    if not isinstance(name, str) or not name.strip():
        raise ValueError('Escribe un nombre para el manga.')
    result['name'] = name.strip()
    if len(result['name']) > 100:
        raise ValueError('El nombre admite hasta 100 caracteres.')
    if result.get('language', 'ja') not in ('ja', 'en', 'es'):
        raise ValueError('Idioma OCR inválido.')
    if 'scale_after_cleaning' in result and not isinstance(result['scale_after_cleaning'], bool):
        raise ValueError('scale_after_cleaning debe ser verdadero o falso.')
    types = result.setdefault('balloons', {})
    if not isinstance(types, dict) or set(types) - set(SHAPES):
        raise ValueError('Tipos de globo desconocidos.')
    for shape, style in [('general', result.setdefault('default_style', {})), *types.items()]:
        if not isinstance(style, dict) or any(not isinstance(style.get(key, ''), str) for key in ('font', 'label', 'notes')):
            raise ValueError(f'Estilo inválido para {shape}.')
        size = style.get('size')
        if size is not None and (isinstance(size, bool) or not isinstance(size, (int, float))
                                 or not math.isfinite(size) or not 4 <= size <= 300):
            raise ValueError(f'Tamaño de fuente inválido para {shape} (4–300 px).')
    editorial = result.get('typeo_editorial', {})
    groups = [result.get('default_style', {}), *types.values(),
              *result.get('mangaia2', {}).get('styles', {}).values(), *editorial.values()] if isinstance(editorial, dict) else []
    for style in groups:
        if not isinstance(style, dict):
            raise ValueError('Estilo editorial inválido.')
        for key in ('vertical_scale_pct', 'min_leading_pct', 'min_horizontal_scale_pct'):
            if key in style and (type(style[key]) not in (int,float) or not 0 < style[key] <= 1000):
                raise ValueError(f'{key} debe ser un porcentaje positivo.')
        if 'tracking' in style and (type(style['tracking']) not in (int,float) or not -1000 <= style['tracking'] <= 1000):
            raise ValueError('Tracking inválido.')
        if 'kerning' in style and style['kerning'] not in ('metrics','optical','manual'):
            raise ValueError('Modo de kerning inválido.')
        if 'composition_weights' in style:
            weights = style['composition_weights']
            known = {'size', 'shape', 'reading', 'balance', 'hyphens'}
            if not isinstance(weights, dict) or set(weights)-known or any(
                    type(value) not in (int,float) or not math.isfinite(value) or value < 0
                    for value in weights.values()):
                raise ValueError('Pesos de composición inválidos.')
        if 'hyphen_protected' in style and (not isinstance(style['hyphen_protected'], list) or
                any(not isinstance(word, str) for word in style['hyphen_protected'])):
            raise ValueError('Las palabras protegidas deben guardarse como lista.')
    allowed_shapes = set(SHAPES) | set(result.get('mangaia2', {}).get('styles', {}))
    numeric = {'size_at_2000_px', 'leading_pct', 'horizontal_scale_pct', 'max_size_ratio',
               'outside_white_stroke_at_2000', 'stroke_at_2000_px', 'glow_at_2000_px'}
    if not isinstance(editorial, dict) or set(editorial) - allowed_shapes:
        raise ValueError('El typeo editorial contiene tipos de globo desconocidos.')
    for shape, values in editorial.items():
        if not isinstance(values, dict) or set(values) - numeric - {'font', 'stroke_tone', 'color_hex'} - set(SPACING_FIELDS):
            raise ValueError(f'La calibración de typeo no es válida para {shape}.')
        for key in values.keys() & numeric:
            value = values[key]
            if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
                raise ValueError(f'{shape}: {key} debe ser positivo y finito.')
        if 'max_size_ratio' in values and not 1 <= values['max_size_ratio'] <= 2:
            raise ValueError(f'{shape}: max_size_ratio debe estar entre 1 y 2.')
        if 'font' in values and (not isinstance(values['font'], str) or not values['font'].strip()):
            raise ValueError(f'{shape}: se necesita el nombre PostScript de la fuente.')
        if 'color_hex' in values and (not isinstance(values['color_hex'], str) or
                not re.fullmatch(r'#[0-9a-fA-F]{6}', values['color_hex'])):
            raise ValueError(f'{shape}: se necesita un color RGB hexadecimal.')
        if 'stroke_tone' in values and values['stroke_tone'] not in ('white', 'black'):
            raise ValueError(f'{shape}: el contorno debe ser blanco o negro.')
    glossary = result.setdefault('glossary', {})
    if not isinstance(glossary, dict) or any(not isinstance(k, str) or not k.strip() or
                                           not isinstance(v, str) or not v.strip() for k, v in glossary.items()):
        raise ValueError('Cada término del glosario necesita un original y una traducción.')
    if not isinstance(result.get('notes', ''), str):
        raise ValueError('Las notas del manga deben ser texto.')
    return result


def load_profile(path):
    return validate_profile(json.loads(Path(path).read_text(encoding='utf-8-sig')))


def load_catalog(path):
    path = Path(path)
    if not path.exists():
        return {}, ''
    data = json.loads(path.read_text(encoding='utf-8'))
    profiles = [validate_profile(profile) for profile in data['profiles']]
    catalog = {profile['name']: profile for profile in profiles}
    return catalog, data.get('active', '')


def save_catalog(path, profiles, active):
    from revision_lote import atomic_json
    atomic_json(Path(path), {'profiles': list(profiles.values()), 'active': active})


def visual_shape(unit, enabled, originals):
    if unit.get('shared_balloon') and 'doble' in enabled:
        return 'doble'
    if unit['kind'] == 'outside':
        return 'exterior'
    if unit['kind'] == 'bubble_black' and unit.get('fondo_globo', 'negro') == 'negro' and 'negro' in enabled:
        return 'negro'
    points = unit.get('balloon_polygon')
    if not unit.get('reviewed'):
        points = originals.get(unit.get('balloon_index')) or points
    if not points:
        return 'normal'
    polygon = np.asarray(points, np.int32).reshape(-1, 1, 2)
    area = cv2.contourArea(polygon)
    hull = cv2.convexHull(polygon)
    perimeter = cv2.arcLength(polygon, True)
    hull_perimeter = cv2.arcLength(hull, True)
    rw, rh = cv2.minAreaRect(polygon)[1]
    if 'cuadro' in enabled and rw * rh > 0 and area / (rw * rh) >= .89:
        return 'cuadro'
    roughness = perimeter / max(1, hull_perimeter)
    solidity = area / max(1, cv2.contourArea(hull))
    if 'grito' in enabled and roughness >= 1.25 and solidity <= .86:
        return 'grito'
    if 'nube' in enabled and roughness >= 1.10 and solidity <= .91:
        return 'nube'
    return 'normal'


def sample_text_color(rgb, core, unit):
    """Estimate the fill of original glyphs from high-contrast pixels inside the ink mask."""
    y, x = np.where(core > 0)
    if not len(x):
        return None
    h, w = core.shape
    roi = np.s_[max(0,y.min()-5):min(h,y.max()+6), max(0,x.min()-5):min(w,x.max()+6)]
    area = rgb[roi]
    inside = core[roi] > 0
    # Local contrast reduces the influence of flat backdrops detected as part of a text block.
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    gray = cv2.cvtColor(area, cv2.COLOR_RGB2GRAY)
    bright_ink = (unit['kind'] == 'bubble_black' or unit.get('fondo_globo') == 'negro' or
                  unit.get('manga_typography', {}).get('color') == [255,255,255])
    if not bright_ink and unit['kind'] == 'outside':
        ring = (cv2.dilate(inside.astype(np.uint8), np.ones((3,3),np.uint8)) > 0) & ~inside
        bright_ink = (np.count_nonzero(ring) >= 12 and np.median(gray[ring]) <= 128 and
                      np.count_nonzero(inside & (gray >= 210)) >= max(12, np.count_nonzero(inside)*.30))
    polarity = cv2.MORPH_TOPHAT if bright_ink else cv2.MORPH_BLACKHAT
    contrast = cv2.morphologyEx(gray, polarity, kernel)
    hsv = cv2.cvtColor(area, cv2.COLOR_RGB2HSV)
    chroma = np.ptp(area, axis=2)
    colored = inside & (chroma >= 30) & (hsv[:,:,1] >= 65)
    # Saturation contrast also detects pastel ink over a light field.
    local_chroma = cv2.morphologyEx(chroma, cv2.MORPH_TOPHAT, kernel)
    selected = inside & ((contrast >= 26) | (colored & (local_chroma >= 25)))
    if np.count_nonzero(selected) < 12:
        return None
    inks = area[selected]
    hues = hsv[:,:,0][selected & colored].astype(np.int32)
    if len(hues) >= max(12, len(inks)*.55):
        hist = np.bincount(hues, minlength=180)
        peak = int(np.argmax(sum(np.roll(hist, shift) for shift in range(-7, 8))))
        hue = hsv[:,:,0].astype(np.int32)
        delta = np.abs(hue-peak)
        dominant = selected & colored & (np.minimum(delta,180-delta) <= 9)
        if np.count_nonzero(dominant) >= len(hues)*.70:
            vivid = hsv[:,:,1][dominant]
            return [int(value) for value in np.median(area[dominant & (hsv[:,:,1] >= np.percentile(vivid,60))],axis=0)]
        return None
    neutral = inks[np.ptp(inks,axis=1) <= 18]
    if len(neutral) >= len(inks)*.75:
        if bright_ink and np.percentile(neutral.min(axis=1),75) >= 210:
            return [255,255,255]
        if np.percentile(neutral.max(axis=1),25) <= 55:
            return [0,0,0]
    return None


def annotate_units(units, profile, instances=(), *, reference_scale=1, page_width=None):
    if not profile:
        return
    types = profile['balloons']
    legacy = profile.get('mangaia2', {})
    originals = {item['id']: item['polygon'] for item in instances}
    for unit in units:
        manual = unit.get('balloon_type_override')
        legacy_styles = legacy.get('styles', {})
        if manual and manual not in SHAPES and manual not in legacy_styles:
            raise ValueError(f'Tipo de globo inválido: {manual}')
        shape = manual or visual_shape(unit, types, originals)
        override = types.get(shape, {})
        unit['balloon_type'] = shape
        unit['balloon_type_label'] = override.get('label') or shape
        unit['balloon_type_estimated'] = not bool(unit.get('balloon_type_override'))
        style = dict(profile['default_style'])
        style.update({k: v for k, v in override.items() if v not in ('', None)})
        typography = {key: style[key] for key in ('font', 'size') if style.get(key)}
        original_key = legacy.get('shape_map', {}).get(shape, shape)
        original = legacy_styles.get(original_key, legacy_styles.get('normal', {}))
        if original:
            typography['legacy_style'] = original_key
            fonts = original.get('fonts', [])
            preferred = override.get('font') or (typography.get('font') if original_key == 'normal' else None)
            typography['fonts'] = list(dict.fromkeys(([preferred] if preferred else []) + fonts))
            if not typography.get('size'):
                typography['size_pt'] = original.get('base_size_pt')
                reference = original.get('reference_width', legacy.get('reference_width'))
                typography['reference_width'] = reference * reference_scale if reference else None
            for key in ('leading_pct', 'horizontal_scale_pct', 'color', 'faux_bold', 'faux_italic', 'justification', 'stroke_white_px', 'stroke_black_px', 'allow_neets_text', 'exact_font', 'outer_glow_px', 'outer_glow_range', 'outer_glow_spread', 'sin_borde_forzado', 'size_multiplier', 'uppercase', 'force_horizontal', 'fixed_size_pt', 'min_size_pt'):
                if key in original:
                    typography[key] = original[key]
        fields = ('leading_pct', 'horizontal_scale_pct', 'color', 'faux_bold', 'faux_italic',
                  'justification', 'uppercase', 'force_horizontal', 'fixed_size_pt', 'min_size_pt',
                  'exact_font', 'outer_glow_px', 'outer_glow_range', 'outer_glow_spread',
                  'stroke_white_px', 'stroke_black_px', 'size_multiplier')
        typography.update({key: style[key] for key in fields if key in style})
        if typography.get('force_horizontal'):
            unit['typeo_rotation'] = 0
        if unit['kind'] == 'outside' and profile.get('outside_white_stroke_at_2000'):
            typography['outside_white_stroke_at_2000'] = profile['outside_white_stroke_at_2000']
        editorial = profile.get('typeo_editorial', {}).get(shape, {})
        effect_scale = (page_width or 2000)/reference_scale/2000
        if editorial.get('font'):
            typography['font'] = editorial['font']
            typography['fonts'] = list(dict.fromkeys([editorial['font'], *typography.get('fonts', [])]))
        if 'size_at_2000_px' in editorial:
            typography.pop('size', None)
            typography.update(size_pt=editorial['size_at_2000_px'], reference_width=2000*reference_scale,
                              size_multiplier=1)
        for key in ('leading_pct', 'horizontal_scale_pct', 'max_size_ratio', 'outside_white_stroke_at_2000'):
            if key in editorial:
                typography[key] = editorial[key]
        for key in SPACING_FIELDS:
            for source in (editorial, style, original):
                if key in source:
                    typography[key] = source[key]
                    break
        if unit['kind'] == 'outside' and 'outside_white_stroke_at_2000' in editorial:
            typography['outside_stroke_locked'] = True
            typography.pop('stroke_white_px', None)
            typography.pop('stroke_black_px', None)
        if 'stroke_at_2000_px' in editorial and 'stroke_tone' in editorial:
            typography.pop('stroke_white_px', None)
            typography.pop('stroke_black_px', None)
            typography['stroke_' + editorial['stroke_tone'] + '_px'] = (
                max(1, editorial['stroke_at_2000_px']*effect_scale))
            typography['sin_borde_forzado'] = False
        if 'glow_at_2000_px' in editorial:
            typography['outer_glow_px'] = max(1, editorial['glow_at_2000_px']*effect_scale)
        if editorial.get('color_hex'):
            value = editorial['color_hex']
            typography['color'] = [int(value[i:i+2], 16) for i in (1, 3, 5)]
        tint = unit.get('text_color_override')
        if tint is not None:
            if (not isinstance(tint, list) or len(tint) != 3 or
                    any(type(channel) is not int or not 0 <= channel <= 255 for channel in tint)):
                raise ValueError(f"Color de texto inválido en {unit['id']}: se espera una lista RGB")
        elif profile.get('preserve_original_text_color'):
            tint = unit.get('detected_text_color')
        if tint is not None:
            typography['color'] = tint
        unit['manga_typography'] = typography
        source = unit.get('source_text') or ''
        unit['glossary_matches'] = {key: value for key, value in profile['glossary'].items()
                                    if key.casefold() in source.casefold()}
