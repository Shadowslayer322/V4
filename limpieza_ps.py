"""Prepare native-size masks for the Photoshop 2025 cleaning worker."""
import argparse
import hashlib
import json
from pathlib import Path

from fondo_globo import actualizar_fondo

import numpy as np
import cv2
from PIL import Image

from motor import load_image
from preparacion import corrected_mask, polygon_mask
from revision_lote import atomic_json, load_page, sha


def split_ink(mask, balloon, padding):
    """Separate the text mask at the reviewed interior polygon, in RAW pixels."""
    ink = mask > 0
    if balloon is None:
        return np.zeros_like(ink), ink
    inside = balloon > 0
    return ink & inside, ink & ~inside


def split_local_solid(rgb, ink, edge, tone):
    """Recover flat patches without treating a nearby drawn edge as blank paper."""
    blank = np.zeros_like(edge)
    if not edge.any():
        return blank, edge
    ys, xs = np.where(ink)
    h, w = edge.shape
    roi = np.s_[max(0, ys.min()-7):min(h, ys.max()+8), max(0, xs.min()-7):min(w, xs.max()+8)]
    inside = ink[roi]
    pending = edge[roi]
    pixels = rgb[roi]
    distance = 255-pixels.min(axis=2) if tone == 'white' else pixels.max(axis=2)
    _, components, stats, _ = cv2.connectedComponentsWithStats(inside.astype(np.uint8), 8)
    close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    far = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
    for component, (x, y, width, height, _) in enumerate(stats[1:], 1):
        area = np.s_[max(0,y-6):min(inside.shape[0],y+height+6), max(0,x-6):min(inside.shape[1],x+width+6)]
        blob = (components[area] == component).astype(np.uint8)
        target = pending[area] & (blob > 0)
        if not target.any():
            continue
        ring = (cv2.dilate(blob,far)>0) & (cv2.dilate(blob,close)==0) & ~inside[area]
        sample = distance[area][ring]
        near_mask = (cv2.dilate(blob, close) > 0) & ~inside[area]
        near = distance[area][near_mask]
        flat_surround = (sample.size >= 24 and np.mean(sample <= 8) >= .95
                         and np.mean(sample > 16) <= .02)
        isolated_ink = (near.size >= 18 and np.mean(near <= 8) >= .99
                        and np.median(near) <= 4)
        strict_solid = near.size >= 8 and not np.any(near > 24) and (flat_surround or isolated_ink)
        tiny_graze_solid = False
        if (not strict_solid and near.size >= 48 and sample.size >= 48
                and np.mean(near <= 8) >= .97 and np.mean(near > 24) <= .015 and np.median(near) <= 2
                and np.mean(sample <= 8) >= .94 and np.mean(sample > 24) <= .025):
            dark_near = (near_mask & (distance[area] > 24)).astype(np.uint8)
            _, _, dark_stats, _ = cv2.connectedComponentsWithStats(dark_near, 8)
            tiny_graze_solid = not any(count > 6 for _, _, _, _, count in dark_stats[1:])
        if strict_solid or tiny_graze_solid:
            blank[roi][area] |= target
    return blank, edge & ~blank


def sampled_flat_color(rgb, ink):
    """Return one swatch only for a continuous, nearly uniform background."""
    ys, xs = np.where(ink)
    h, w = ink.shape
    roi = np.s_[max(0, ys.min()-5):min(h, ys.max()+6), max(0, xs.min()-5):min(w, xs.max()+6)]
    mask = ink[roi].astype(np.uint8)
    sample = rgb[roi][(cv2.dilate(mask,np.ones((7,7),np.uint8))>0) & (mask==0)]
    if len(sample) < 48:
        return None
    median = np.median(sample, axis=0).astype(np.int16)
    deltas = np.abs(sample.astype(np.int16) - median).max(axis=1)
    if np.mean(deltas <= 6) < .97 or np.any(deltas > 15):
        return None
    if np.max(np.ptp(sample, axis=1)) <= 4:
        value = int(np.median(median))
        if 16 <= value <= 239:
            return f'gray_{value:02X}'
        return None
    # Color needs stronger agreement to avoid sampling a pale screentone or a gradient.
    if np.mean(deltas <= 2) >= .98 and not np.any(deltas > 5):
        return 'rgb_' + ''.join(f'{channel:02X}' for channel in median)
    return None


def _drop_balloon_border_graze(edge, core, balloon, height):
    """Drop padding overflow and 1-2 px polygon-approximation graze on verified flat balloons."""
    core_bool = core > 0
    core_total = max(1, int(np.count_nonzero(core_bool)))
    near_balloon = cv2.dilate(balloon, np.ones((5, 5), np.uint8)) > 0
    max_graze_px = max(8, round(16 * (height / 2048)))
    _, cc, stats, _ = cv2.connectedComponentsWithStats(edge.astype(np.uint8), 8)
    kept = np.zeros_like(edge)
    for i, (x, y, w, h, _) in enumerate(stats[1:].tolist(), 1):
        piece = np.s_[y:y + h, x:x + w]
        comp = cc[piece] == i
        comp_core = comp & core_bool[piece]
        core_count = int(np.count_nonzero(comp_core))
        if core_count == 0:
            continue
        if (core_count <= max_graze_px and (core_count / core_total) < 0.02
                and np.all(near_balloon[piece][comp_core])):
            continue
        kept[piece] |= comp
    return kept


def _absorb_flat_balloon_residual(rgb, project, solid, generative):
    """Absorb uncovered tips of glyphs already in the solid cleaning plan."""
    height, width = rgb.shape[:2]
    covered = np.zeros((height, width), bool)
    for mask in solid.values():
        covered |= mask
    for _, mask, _ in generative:
        covered |= mask
    retained = project.get('retained_ink') or {}
    padding = int(project.get('padding', 0) or 0)
    pad_kernel = (cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * padding + 1, 2 * padding + 1))
                  if padding > 0 else None)
    scale = height / 2048
    border = max(2, round(5 * scale))
    margin = max(8, round(32 * scale)) + border
    min_ink = max(3, round(5 * scale ** 2))
    max_connected_side = max(18, round(115 * scale))
    guard = np.ones((2 * border + 1, 2 * border + 1), np.uint8)
    for unit in project['units']:
        points = unit.get('balloon_polygon')
        tone = unit.get('fondo_globo')
        if (not unit['selected'] or unit['kind'] == 'outside'
                or unit.get('cleaning_override') == 'genfill'
                or tone not in ('blanco', 'negro')
                or unit.get('fondo_manual') not in (None, 'blanco', 'negro')
                or not points or not unit.get('text_bbox')):
            continue
        a, b, c, d = unit['text_bbox']
        x0, y0 = max(0, a - margin), max(0, b - margin)
        x1, y1 = min(width, c + margin), min(height, d + margin)
        if x1 <= x0 or y1 <= y0:
            continue
        area = np.s_[y0:y1, x0:x1]
        exterior = np.zeros((y1 - y0, x1 - x0), np.uint8)
        cv2.fillPoly(exterior, [np.asarray(points, np.int32) - (x0, y0)], 1)
        interior = cv2.erode(exterior, guard, borderType=cv2.BORDER_CONSTANT, borderValue=0) > 0
        allowed = interior.copy()
        for edit in unit.get('mask_edits', ()):
            op = edit.get('op')
            if op == 'remove':
                roi = polygon_mask(edit['polygon'], width, height)
                for hole in edit.get('holes', ()):
                    roi[polygon_mask(hole, width, height) > 0] = 0
                allowed[roi[area] > 0] = False
            elif op == 'keep_inside':
                allowed &= (polygon_mask(edit['polygon'], width, height)[area] > 0)
        if not allowed.any():
            continue
        pixels = rgb[area]
        color = 'black' if tone == 'negro' else 'white'
        contrast = 255 - pixels.min(axis=2) if tone == 'blanco' else pixels.max(axis=2)
        _, cc, stats, _ = cv2.connectedComponentsWithStats((contrast >= 55).astype(np.uint8))
        add_local = np.zeros((y1 - y0, x1 - x0), bool)
        for i, (x, y, w, h, count) in enumerate(stats[1:].tolist(), 1):
            if count < min_ink or max(w, h) > max_connected_side:
                continue
            piece = np.s_[y:y + h, x:x + w]
            comp = cc[piece] == i
            if not np.all(allowed[piece][comp]) or not np.any(comp & solid[color][area][piece]):
                continue
            missing = comp & ~covered[area][piece]
            amount = int(missing.sum())
            if amount < min_ink:
                continue
            box = [x0 + x, y0 + y, x0 + x + w, y0 + y + h]
            fingerprint = hashlib.sha256(
                json.dumps(box).encode('ascii') + np.packbits(missing).tobytes()
            ).hexdigest()
            if fingerprint in retained:
                continue
            add_local[piece] |= missing
        if add_local.any():
            addition = add_local
            if pad_kernel is not None:
                halo = cv2.dilate(add_local.astype(np.uint8), pad_kernel) > 0
                addition = add_local | (halo & allowed & (contrast < 55))
            solid[color][area] |= addition
            covered[area] |= addition


def build_cleaning(rgb, labels, project):
    height, width = labels.shape
    solid = {key: np.zeros((height, width), bool) for key in ('white', 'black')}
    generative = []
    forced = []
    for unit in project['units']:
        if not unit['selected']:
            continue
        ink, _ = corrected_mask(rgb, labels, unit, project['padding'])
        kind = unit['kind']
        if kind not in ('outside', 'bubble_white', 'bubble_black'):
            raise ValueError(f"Tipo desconocido en {unit['id']}: {kind}")
        if unit.get('cleaning_override') == 'genfill':
            if ink.any():
                feather = 2 if kind == 'outside' and unit.get('role') != 'editorial' else 0
                forced.append((unit['id'], ink > 0, feather))
            continue
        balloon = None
        fondo = actualizar_fondo(rgb, labels, unit, ink)
        if fondo in ('blanco', 'negro') and unit.get('balloon_polygon'):
            balloon = polygon_mask(unit['balloon_polygon'], width, height)
        if fondo in ('blanco', 'negro'):
            safe, edge = split_ink(ink, balloon, project['padding'])
            if balloon is None:
                safe, edge = edge, safe
            solid['black' if fondo == 'negro' else 'white'] |= safe
        else:
            edge = ink > 0
        if unit.get('fondo_manual') != 'transparente_o_tramado':
            tone = 'black' if fondo == 'negro' or unit.get('fondo_manual') == 'negro' else 'white'
            rescued, edge = split_local_solid(rgb, ink > 0, edge, tone)
            solid[tone] |= rescued
            if balloon is not None and edge.any():
                # Padding and tiny polygon-approximation graze can cross the contour.
                core, _ = corrected_mask(rgb, labels, unit, 0)
                edge = _drop_balloon_border_graze(edge, core, balloon, height)
            if fondo not in ('blanco', 'negro') and edge.any() and np.array_equal(edge, ink > 0):
                shade = sampled_flat_color(rgb, edge)
                if shade:
                    if shade not in solid:
                        solid[shade] = np.zeros((height, width), bool)
                    solid[shade] |= edge
                    edge = np.zeros_like(edge)
        if edge.any():
            generative.append((unit['id'], edge, 2 if fondo == 'exterior' else 0))
    _absorb_flat_balloon_residual(rgb, project, solid, forced + generative)
    # When masks with different colors overlap, prioritize edge reconstruction.
    occupied = np.zeros((height, width), bool)
    conflict = np.zeros_like(occupied)
    for mask in solid.values():
        conflict |= occupied & mask
        occupied |= mask
    if conflict.any():
        generative.append(('cruce_rellenos_solidos', conflict, 0))
    # Keep explicitly traced regions together when neighboring masks overlap them.
    generative = forced + sorted(generative, key=lambda item: item[2])
    if generative:
        priority = np.logical_or.reduce([mask for _, mask, _ in generative])
        for mask in solid.values():
            mask &= ~priority
    # Avoid requesting the same pixels twice.
    remaining = []
    seen = np.zeros((height, width), bool)
    for ident, mask, feather in generative:
        new = mask & ~seen
        if new.any():
            remaining.append((ident, new, feather))
        seen |= mask
    reviews = {unit['id']: unit['solid_residual_review'] for unit in project['units']
               if isinstance(unit.get('solid_residual_review'), dict)
               and unit.get('cleaning_override') != 'genfill'}
    unresolved = []
    for ident, mask, feather in remaining:
        review = reviews.get(ident)
        if review and review.get('color') in ('white', 'black') and review.get('mask_sha256') == mask_digest(mask):
            solid[review['color']] |= mask
        else:
            unresolved.append((ident, mask, feather))
    return solid, unresolved


def mask_digest(mask):
    digest = hashlib.sha256(f'{mask.shape[0]}x{mask.shape[1]}:'.encode('ascii'))
    digest.update(np.packbits(mask))
    return digest.hexdigest()


def avisos_tinta_residual(rgb, project, solid, generative):
    """Find visible RAW ink absent from the actual plan inside reviewed flat balloons."""
    height, width = rgb.shape[:2]
    covered = np.zeros((height, width), bool)
    for mask in solid.values():
        covered |= mask
    for _, mask, _ in generative:
        covered |= mask
    scale = height / 2048
    border = max(2, round(5 * scale))
    margin = max(8, round(32 * scale)) + border
    min_ink = max(3, round(5 * scale**2))
    guard = np.ones((2 * border + 1, 2 * border + 1), np.uint8)
    warnings = {}
    for unit in project['units']:
        points = unit.get('balloon_polygon')
        tone = unit.get('fondo_globo')
        if (not unit['selected'] or not points or unit['kind'] == 'outside'
                or unit.get('cleaning_override') == 'genfill'):
            continue
        a, b, c, d = unit['text_bbox']
        mixed = tone not in ('blanco', 'negro')
        if mixed:
            color = 'white' if unit['kind'] == 'bubble_white' else 'black'
            if color not in solid or not solid[color][b:d, a:c].any():
                continue
            tone = 'blanco' if color == 'white' else 'negro'
        x0, y0 = max(0, a - margin), max(0, b - margin)
        x1, y1 = min(width, c + margin), min(height, d + margin)
        area = np.s_[y0:y1, x0:x1]
        exterior = np.zeros((y1 - y0, x1 - x0), np.uint8)
        cv2.fillPoly(exterior, [np.asarray(points, np.int32) - (x0, y0)], 1)
        interior = cv2.erode(exterior, guard, borderType=cv2.BORDER_CONSTANT, borderValue=0) > 0
        pixels = rgb[area]
        contrast = 255 - pixels.min(axis=2) if tone == 'blanco' else pixels.max(axis=2)
        _, labels, stats, _ = cv2.connectedComponentsWithStats((contrast >= 55).astype(np.uint8))
        for i, (x, y, w, h, count) in enumerate(stats[1:].tolist(), 1):
            if count < min_ink or max(w, h) > max(18, round(115 * scale)):
                continue
            piece = np.s_[y:y+h, x:x+w]
            ink = labels[piece] == i
            if not np.all(interior[piece][ink]):
                continue
            missing = ink & ~covered[area][piece]
            amount = int(missing.sum())
            if amount < min_ink:
                continue
            if mixed:
                local = np.s_[max(0, y-3):y+h+3, max(0, x-3):x+w+3]
                glyph = (labels[local] == i).astype(np.uint8)
                ring = (cv2.dilate(glyph, np.ones((7, 7), np.uint8)) > 0) & ~glyph.astype(bool)
                sample = contrast[local][ring & interior[local] & ~covered[area][local]]
                if sample.size < 12 or np.median(sample) > 4 or np.mean(sample <= 12) < .92:
                    continue
            box = [x0+x, y0+y, x0+x+w, y0+y+h]
            fingerprint = hashlib.sha256(
                json.dumps(box).encode('ascii') + np.packbits(missing).tobytes()
            ).hexdigest()
            warnings.setdefault(fingerprint, dict(unit=unit['id'], bbox=box,
                                                 pixeles=amount, sha256=fingerprint))
    return sorted(warnings.values(), key=lambda item: (item['bbox'][1], item['bbox'][0]))


def check_genfill_review(project, candidates):
    confirmed = {unit['id'] for unit in project['units'] if unit.get('genfill_confirmed') is True}
    pending = [ident for ident, _, _ in candidates if ident not in confirmed]
    if pending:
        raise ValueError('Confirma textura o dibujo en las máscaras GenFill, o corrige la máscara: '+', '.join(pending))


def read_page(file):
    if file.name == 'revision.json':
        _, project = load_page(file.parent)
        source = file.parent / 'raw.png'
        detection = file.parent / 'deteccion.npz'
    else:
        project = json.loads(file.read_text(encoding='utf-8'))
        source = Path(project['image'])
        if sha(source) != project['image_sha256']:
            raise ValueError(f'La RAW cambió: {file.parent.name}')
        detection = file.parent / 'deteccion_original.npz'
    return project, source, detection


def prepare_cleaning(batch, output, action_set='MANGAIA', action='RELLENO', *, single_psd=False):
    batch, output = Path(batch).resolve(), Path(output).resolve()
    work = batch / '.trabajo'
    launch_artifacts = single_psd and output.is_relative_to(work / 'Photoshop')
    if output.is_relative_to(batch / 'paginas') or (output.is_relative_to(work) and not launch_artifacts):
        raise ValueError('La salida de limpieza no puede ocupar las carpetas internas de revisión.')
    files = sorted((batch / 'paginas').rglob('revision.json'))
    files += sorted(file for file in (batch / 'paginas').rglob('proyecto_ps.json')
                    if not (file.parent / 'revision.json').exists())
    if not files:
        raise ValueError('La carpeta no contiene páginas de un lote de lienzos.')
    plan = {'photoshop_major': 26, 'action_set': action_set, 'action': action, 'pages': [], 'pending': []}
    output.mkdir(parents=True, exist_ok=True)
    for file in files:
        relative = file.parent.relative_to(batch / 'paginas')
        project, source, detection = read_page(file)
        if not project['coverage_reviewed'] or any(not u.get('reviewed') for u in project['units'] if u['selected']):
            plan['pending'].append(str(relative))
            continue
        rgb = load_image(source)
        with np.load(detection, allow_pickle=False) as data:
            labels = data['labels']
        if rgb.shape[:2] != labels.shape or labels.shape != (project['height'], project['width']):
            raise ValueError(f'Dimensiones incompatibles: {relative}')
        solid, generative = build_cleaning(rgb, labels, project)
        try:
            check_genfill_review(project, generative)
        except ValueError as error:
            raise ValueError(f'{relative}: {error}') from error
        folder = output / 'mascaras' / relative
        folder.mkdir(parents=True, exist_ok=True)
        entry = dict(page=str(relative), source=str(source),
                     width=project['width'], height=project['height'], solid={}, generative=[])
        if not single_psd:
            destination = output / 'psd' / relative.parent / (relative.name + '_limpio.psd')
            destination.parent.mkdir(parents=True, exist_ok=True)
            entry['output'] = str(destination)

        def save(name, mask):
            path = folder / (name + '.png')
            Image.fromarray(mask.astype(np.uint8) * 255).save(path)
            return str(path)

        for color, mask in solid.items():
            if mask.any():
                entry['solid'][color] = save(color, mask)
        for index, (ident, mask, feather) in enumerate(generative, 1):
            entry['generative'].append(dict(unit=ident, mask=save(f'generativo_{index:03}', mask), feather=feather))
        plan['pages'].append(entry)
    path = output / 'plan_limpieza.json'
    atomic_json(path, plan)
    return path, plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('lote', type=Path)
    parser.add_argument('salida', type=Path)
    parser.add_argument('--grupo', default='MANGAIA')
    parser.add_argument('--accion', default='RELLENO')
    args = parser.parse_args()
    path, plan = prepare_cleaning(args.lote, args.salida, args.grupo, args.accion)
    print(json.dumps(dict(plan=str(path), listas=len(plan['pages']), pendientes=len(plan['pending'])), ensure_ascii=True))


if __name__ == '__main__':
    main()
