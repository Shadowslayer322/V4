"""Page geometry and a hash-bound visual-review protocol for Photoshop.

Heuristic candidates remain pending until a visual reviewer explicitly approves
them. ChatGPT does not run unattended inside this app; it reads the local review
images and writes a correction file, which this module validates and applies.
"""
from pathlib import Path
import argparse
import copy
import hashlib
import json
import shutil
import base64
import zlib

from fondo_globo import actualizar_fondo

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from motor import load_image, selection_mask


class PageUnits(list):
    """Text units plus the independent full-page balloon detections."""
    balloon_instances = ()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rect_polygon(box):
    a, b, c, d = map(int, box)
    return [[a, b], [c - 1, b], [c - 1, d - 1], [a, d - 1]]


def polygon_mask(points, width, height):
    array = np.asarray(points, dtype=np.float64)
    if array.ndim != 2 or array.shape[1] != 2 or len(array) < 3 or len(array) > 4096:
        raise ValueError('Un contorno debe contener entre 3 y 4096 puntos [x,y].')
    if not np.isfinite(array).all() or (array < 0).any() or (array[:, 0] >= width).any() or (array[:, 1] >= height).any():
        raise ValueError('Contorno fuera de la página.')
    points = np.rint(array).astype(np.int32)
    if abs(cv2.contourArea(points)) < 1:
        raise ValueError('Contorno vacío.')
    mask = np.zeros((height, width), np.uint8)
    cv2.fillPoly(mask, [points], 255)
    return mask


def bounding(mask):
    ys, xs = np.nonzero(mask)
    if not len(xs):
        raise ValueError('Máscara vacía.')
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]


def largest_inscribed_rect(mask):
    """Largest axis-aligned rectangle strictly inside `mask > 0`."""
    bool_m = mask > 0
    if not bool_m.any():
        return None
    bx0, by0, bx1, by1 = bounding(bool_m)
    sub = bool_m[by0:by1, bx0:bx1]
    h, w = sub.shape
    heights = np.zeros(w, dtype=np.int32)
    best_area = 0
    best_rect = None
    for y in range(h):
        heights = np.where(sub[y], heights + 1, 0)
        stack = []
        for x in range(w + 1):
            cur = int(heights[x]) if x < w else 0
            start = x
            while stack and stack[-1][1] > cur:
                sx, sh = stack.pop()
                area = sh * (x - sx)
                if area > best_area:
                    best_area = area
                    best_rect = [bx0 + sx, by0 + y - sh + 1, bx0 + x, by0 + y + 1]
                start = sx
            if cur > 0:
                stack.append((start, cur))
    if best_rect and (best_rect[2] - best_rect[0]) > 10 and (best_rect[3] - best_rect[1]) > 10:
        cand = [best_rect[0] + 2, best_rect[1] + 2, best_rect[2] - 2, best_rect[3] - 2]
        if np.all(bool_m[cand[1]:cand[3], cand[0]:cand[2]]):
            return cand
    return best_rect


def connected_balloon_lobes(mask):
    """Find distinct interior cores separated by a narrow neck."""
    distance = cv2.distanceTransform((mask > 0).astype(np.uint8), cv2.DIST_L2, 5)
    if distance.max() < 10:
        return None
    total = np.count_nonzero(mask)
    for fraction in (.30, .40, .50, .60):
        _, labels, stats, _ = cv2.connectedComponentsWithStats((distance > distance.max()*fraction).astype(np.uint8))
        cores = [i for i in range(1, len(stats)) if stats[i, cv2.CC_STAT_AREA] >= total*.06]
        if len(cores) >= 2:
            return np.where(np.isin(labels, cores), labels, 0)
    return None


def separated_balloon_sources(boxes):
    """Flag text blocks separated by a gutter large enough to merit visual review."""
    for axis in (0, 1):
        ordered = sorted(boxes, key=lambda box: box[axis])
        for first, second in zip(ordered, ordered[1:]):
            gutter = second[axis] - first[axis + 2]
            extent = min(first[axis + 2] - first[axis], second[axis + 2] - second[axis])
            if gutter >= max(8, extent*.5):
                return True
    return False


def partition_shared_balloon(parts, w, h):
    """Split a shared `balloon_polygon` among >=2 separated lobes by nearest `text_bbox`."""
    if len(parts) < 2 or not parts[0].get('balloon_polygon'):
        return False
    try:
        parent = polygon_mask(parts[0]['balloon_polygon'], w, h) > 0
    except ValueError:
        return False
    if not parent.any():
        return False
    bx0, by0, bx1, by1 = bounding(parent)
    sub_parent = parent[by0:by1, bx0:bx1]
    ys, xs = np.mgrid[by0:by1, bx0:bx1]
    dists = []
    for part in parts:
        a, b, c, d = part['text_bbox']
        dx = np.maximum(np.maximum(a - xs, 0), xs - c)
        dy = np.maximum(np.maximum(b - ys, 0), ys - d)
        dists.append(dx * dx + dy * dy)
    nearest = np.argmin(np.stack(dists, axis=0), axis=0)
    results = []
    for idx, part in enumerate(parts):
        sub_mask = ((nearest == idx) & sub_parent).astype(np.uint8)
        n_comp, labels_cc, stats, _ = cv2.connectedComponentsWithStats(sub_mask)
        if n_comp <= 1:
            return False
        ta, tb, tc, td = part['text_bbox']
        la, lb = max(0, ta - bx0), max(0, tb - by0)
        lc, ld = min(bx1 - bx0, tc - bx0), min(by1 - by0, td - by0)
        best_cc = None
        best_score = -1
        for cc_id in range(1, n_comp):
            area = int(stats[cc_id, cv2.CC_STAT_AREA])
            overlap = int(np.count_nonzero(labels_cc[lb:ld, la:lc] == cc_id)) if lc > la and ld > lb else 0
            score = overlap * 1_000_000 + area
            if score > best_score:
                best_score = score
                best_cc = cc_id
        full = np.zeros((h, w), np.uint8)
        full[by0:by1, bx0:bx1] = (labels_cc == best_cc).astype(np.uint8) * 255
        cnts, _ = cv2.findContours(full, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not cnts:
            return False
        cnt = max(cnts, key=cv2.contourArea)
        poly = [[int(p[0]), int(p[1])] for p in cnt.reshape(-1, 2).tolist()]
        if len(poly) < 3 or len(poly) > 4096:
            return False
        try:
            pm = polygon_mask(poly, w, h)
        except ValueError:
            return False
        rect = largest_inscribed_rect(pm)
        if not rect or (rect[2] - rect[0]) < 12 or (rect[3] - rect[1]) < 12:
            return False
        results.append((poly, rect))
    for part, (poly, rect) in zip(parts, results):
        part['balloon_polygon'] = poly
        part['placement_bbox'] = rect
    return True


def contour(mask):
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        raise ValueError('No hay contorno.')
    found = max(contours, key=cv2.contourArea)
    return cv2.approxPolyDP(found, 1.2, True).reshape(-1, 2).astype(int).tolist()


def irregular_globe(points):
    outline = np.asarray(points, np.int32).reshape(-1, 1, 2)
    hull_length = cv2.arcLength(cv2.convexHull(outline), True)
    return len(points) > 12 and cv2.arcLength(outline, True) > hull_length * 1.14


def interior_globe(mask, text_mask=None):
    """Smooth the contained body without forcing a tapered balloon into an oval.

    Shrinking an ellipse to fit the narrow end can discard most of a shout
    balloon. Morphological opening preserves its varying width. When text is
    supplied, every text pixel already inside the detected balloon must survive.
    """
    a, b, c, d = bounding(mask)
    radius = max(2, round(min(c-a, d-b) * .08))
    required = ((np.asarray(text_mask) > 0) & (mask > 0)) if text_mask is not None else np.zeros(mask.shape,bool)
    while radius >= 2:
        opened = cv2.morphologyEx(mask, cv2.MORPH_OPEN,
            cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*radius+1,2*radius+1)))
        if opened.any():
            for inset in (0,1,2,4,max(6,radius//2)):
                body = (cv2.erode(opened,np.ones((2*inset+1,2*inset+1),np.uint8))
                        if inset else opened)
                found, _ = cv2.findContours(body,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
                if not found:
                    continue
                points = max(found,key=cv2.contourArea).reshape(-1,2).astype(int).tolist()
                candidate = polygon_mask(points,mask.shape[1],mask.shape[0])
                if (not np.any((candidate > 0) & (mask == 0))
                        and not np.any(required & (candidate == 0))):
                    return points
        radius //= 2
    # A narrow shape must keep its detector boundary rather than lose letters.
    found, _ = cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    points = max(found,key=cv2.contourArea).reshape(-1,2).astype(int).tolist()
    candidate = polygon_mask(points,mask.shape[1],mask.shape[0])
    if np.any((candidate > 0) & (mask == 0)) or np.any(required & (candidate == 0)):
        raise ValueError('El cuerpo requiere revision: no se puede suavizar sin perder texto.')
    return points


def generous_box(box, w, h):
    a, b, c, d = box
    px, py = max(18, round((c - a) * .22)), max(18, round((d - b) * .18))
    return [max(0, a - px), max(0, b - py), min(w, c + px), min(h, d + py)]


def configure_typeo(unit, width, height, force=False):
    """Reconstruct only the virtual typesetting area; cleaning stays immutable."""
    for key in ('typeo_polygon','typeo_bbox','typeo_style','typeo_reconstructed','typeo_over_art_pixels','typeo_reconstruction_pending','typeo_anchor'):
        unit.pop(key,None)
    if (unit['kind'] != 'bubble_white' or not unit.get('balloon_polygon')
            or (unit.get('typeo_layout_override') or {}).get('frame')):
        return
    original = polygon_mask(unit['balloon_polygon'],width,height)
    a,b,c,d = bounding(original)
    spans = np.count_nonzero(original[b:d,a:c],axis=1)
    central = spans[max(0,len(spans)//5):max(1,4*len(spans)//5)]
    if not len(central) or np.percentile(central,10) <= 0:
        return
    # An ordinary ellipse keeps almost constant width through its middle.
    if not force and not unit.get('shared_balloon') and np.percentile(central,90) / np.percentile(central,10) < 1.65:
        return
    x0,y0,x1,y1 = unit['text_bbox']
    cx,cy = ((a+c+x0+x1)/4.,(b+d)/2.)
    rx = max(float(np.percentile(spans,85))*.52,(x1-x0)*.65)
    ry = max((d-b)*.50,(y1-y0)*.68)
    if unit.get('shared_balloon'):
        cx,cy = (x0+x1)/2.,(y0+y1)/2.
        rx = max((x1-x0)*.75,(c-a)*.23)
        ry = max((y1-y0)*.75,(d-b)*.23)
    # Anchor the centre to this balloon. A page edge clips the visible shape;
    # it must never push the centre inward and trigger runaway growth.
    max_rx,max_ry = (c-a)*.85,(d-b)*.85
    anchor = [float(cx),float(cy)]
    result = None
    for _ in range(80):
        if rx > max_rx or ry > max_ry:
            break
        corners = [(x0,y0),(x1-1,y0),(x1-1,y1-1),(x0,y1-1)]
        if max(((x-cx)/rx)**2+((y-cy)/ry)**2 for x,y in corners) <= .88:
            result = np.zeros((height,width),np.uint8)
            cv2.ellipse(result,((cx,cy),(2*rx,2*ry),0),255,-1)
            break
        rx *= 1.025; ry *= 1.025
    if result is None:
        unit['typeo_reconstruction_pending'] = True
        return
    unit.pop('typeo_reconstruction_pending',None)
    unit.update(typeo_reconstructed=True,typeo_polygon=contour(result),
                typeo_bbox=safe_rectangle(result,max(3,round(width*.004))),
                typeo_anchor=anchor,
                typeo_over_art_pixels=int(np.count_nonzero((result>0)&(original==0))),
                typeo_style={'fill':'#000000','stroke':{'enabled':True,'color':'#FFFFFF',
                             'width_px':max(2,min(8,round(width*.003))), 'position':'outside'}})


def safe_rectangle(mask, margin=8):
    """Largest rectangle within the eroded interior, then verify at full resolution."""
    a, b, c, d = bounding(mask)
    cropped = cv2.erode(mask[b:d, a:c], np.ones((2 * margin + 1, 2 * margin + 1), np.uint8),
                        borderType=cv2.BORDER_CONSTANT, borderValue=0)
    scale = min(1., 220 / max(c - a, d - b))
    # INTER_AREA + ==255 discards cells intersecting the boundary.
    small = cv2.resize(cropped, (max(1, round((c - a) * scale)), max(1, round((d - b) * scale))), interpolation=cv2.INTER_AREA) == 255
    heights = np.zeros(small.shape[1], np.int32)
    best_area, best = 0, None
    for y, row in enumerate(small):
        heights = np.where(row, heights + 1, 0)
        stack = []
        for x in range(len(heights) + 1):
            value = int(heights[x]) if x < len(heights) else 0
            start = x
            while stack and stack[-1][1] > value:
                left, top = stack.pop()
                area = top * (x - left)
                if area > best_area:
                    best_area, best = area, [left, y - top + 1, x, y + 1]
                start = left
            if not stack or stack[-1][1] < value:
                stack.append((start, value))
    if best is None:
        raise ValueError('El globo no tiene un área interior suficiente.')
    sx, sy = (c - a) / small.shape[1], (d - b) / small.shape[0]
    result = [a + int(np.ceil(best[0] * sx)), b + int(np.ceil(best[1] * sy)),
              a + int(np.floor(best[2] * sx)), b + int(np.floor(best[3] * sy))]
    x0, y0, x1, y1 = result
    if x1 <= x0 or y1 <= y0 or not np.all(mask[y0:y1, x0:x1]):
        raise ValueError('El área de typeo invade el borde del globo.')
    return result


def bubble_candidates(rgb, labels):
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    candidates = []
    for kind, base in [('bubble_white', gray > 205), ('bubble_black', gray < 60)]:
        base[labels > 0] = True
        count, components, stats, _ = cv2.connectedComponentsWithStats(base.astype(np.uint8), 4)
        candidates.append((kind, components, stats))
    return candidates


def find_bubble(region, labels, candidates):
    h, w = labels.shape
    a, b, c, d = region['bbox']
    own = labels[b:d, a:c] == region['id']
    if not own.any():
        own = np.ones((d - b, c - a), bool)
    found = []
    for kind, components, stats in candidates:
        counts = np.bincount(components[b:d, a:c][own])
        for index in np.argsort(counts)[-3:]:
            if not index or counts[index] < own.sum() * .8:
                continue
            x, y, width, height, area = map(int, stats[index])
            if (x <= 0 or y <= 0 or x + width >= w or y + height >= h or area > w * h * .25
                    or width > w * .7 or height > h * .6 or area < own.sum() * 1.2):
                continue
            mask = (components == index).astype(np.uint8) * 255
            try:
                # Ink holes are not obstacles for typesetting: the original text will be removed.
                mask = polygon_mask(contour(mask), w, h)
                if irregular_globe(contour(mask)):
                    mask = polygon_mask(interior_globe(mask), w, h)
                safe = safe_rectangle(mask, max(5, min(width, height) // 25))
                found.append((area, kind, mask, safe, int(index)))
            except ValueError:
                continue
    return min(found, key=lambda item: item[0]) if found else None


def prepare_page(page, units=None, *, spread=None):
    page = Path(page)
    if not (page / 'deteccion_original.json').exists():
        shutil.copy2(page / 'textos.json', page / 'deteccion_original.json')
        shutil.copy2(page / 'seleccion.npz', page / 'deteccion_original.npz')
    payload = json.loads((page / 'deteccion_original.json').read_text(encoding='utf-8'))
    image = page / payload['image']
    rgb = load_image(image)
    h, w = rgb.shape[:2]
    with np.load(page / 'deteccion_original.npz', allow_pickle=False) as data:
        labels = data['labels']
    if labels.shape != (h, w):
        raise ValueError('La detección no corresponde con el tamaño de la imagen.')
    units = build_units(rgb, labels, payload['regions']) if units is None else copy.deepcopy(units)
    project = {'schema_version': 1, 'image': str(image.resolve()), 'image_sha256': sha(image),
               'detection_sha256': sha(page / 'deteccion_original.json'), 'width': w, 'height': h,
               'padding': payload['padding'], 'coverage_reviewed': False,
               'reviewer': None, 'units': units, 'excluded': [],
               'balloon_instances': list(getattr(units, 'balloon_instances', [])),
               'balloon_engine': 'Capikoma (cuerpos claros) + Koharu Layout HighRes'}
    if spread:
        project['spread'] = spread
    write_project(page, project, rgb, labels)
    return project


def build_units(rgb, labels, regions, progress=lambda message: None, manga_profile=None):
    """Shared text-to-balloon stage for the desktop and batch pipeline."""
    h, w = rgb.shape[:2]
    from globos_capikoma import detectar
    progress('Detectando globos con Koharu sobre la pagina original')
    layout = detectar(rgb, labels)
    bubbles = []
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    for found in layout:
        if found.label != 'globo':
            continue
        a,b,c,d = found.box
        mask = np.zeros((h,w), np.uint8)
        mask[b:d,a:c] = found.mask * 255
        points = contour(mask)
        median = float(np.median(gray[mask > 0]))
        kind = 'bubble_black' if median < 65 else 'bubble_white'
        # The layout instance is independent of any text grouping.
        bubbles.append((kind, mask, found.score))
    units, grouped = PageUnits(), {}
    # The model can leave holes over the printed letters. Association uses
    # the enclosed balloon interior; the original instance mask is kept intact.
    interiors = [polygon_mask(contour(mask),w,h) for _,mask,_ in bubbles]
    units.balloon_instances = [dict(id=i, kind=kind, polygon=contour(mask),
                                   bbox=bounding(mask), confidence=float(score),
                                   matched_text_ids=[]) for i,(kind,mask,score) in enumerate(bubbles)]
    for instance, (_,mask,_) in zip(units.balloon_instances,bubbles):
        a,b,c,d = instance['bbox']
        instance['mask_bits_zlib'] = base64.b64encode(zlib.compress(
            np.packbits(mask[b:d,a:c] > 0).tobytes())).decode('ascii')
    sfx_support = np.zeros((h,w),np.uint8)
    text_support = np.zeros((h,w),np.uint8)
    balloon_support = np.zeros((h,w),np.uint8)
    for detected in layout:
        if detected.label not in ('onomatopeya','texto','globo'):
            continue
        a,b,c,d = detected.box
        support = (sfx_support if detected.label == 'onomatopeya' else
                   text_support if detected.label == 'texto' else balloon_support)
        if detected.label == 'globo':
            native = np.zeros((h,w),np.uint8)
            native[b:d,a:c] = detected.mask.astype(np.uint8)
            support |= (polygon_mask(contour(native),w,h)>0).astype(np.uint8)
        else:
            support[b:d,a:c] |= detected.mask.astype(np.uint8)
    external = ((sfx_support > 0) & (text_support == 0) & (balloon_support == 0)).astype(np.uint8)*255
    sfx_margin = max(6,round(max(h,w)*.006))
    expanded_external = cv2.dilate(external,np.ones((2*sfx_margin+1,2*sfx_margin+1),np.uint8))
    expanded_external[(text_support > 0) | (balloon_support > 0)] = 0
    exclusions, hierarchy = cv2.findContours(expanded_external, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    exclusion_edits = []
    if hierarchy is not None:
        for index, (_, _, child, parent) in enumerate(hierarchy[0]):
            shape = exclusions[index]
            if parent != -1 or cv2.contourArea(shape) < 2:
                continue
            edit = dict(op='remove', polygon=shape.reshape(-1, 2).tolist())
            holes = []
            while child != -1:
                hole = exclusions[child]
                if cv2.contourArea(hole) >= 1:
                    holes.append(hole.reshape(-1, 2).tolist())
                child = hierarchy[0][child][0]
            if holes:
                edit['holes'] = holes
            exclusion_edits.append(edit)
    # Match the canonical text margin, so outlines around discarded SFX vanish too.
    units.excluded_sfx_mask = expanded_external > 0
    for n, region in enumerate(regions, 1):
        own = labels == region['id']
        visible_own = own & (expanded_external == 0)
        overlaps = [np.count_nonzero(visible_own & (mask > 0)) for mask in interiors]
        removed = np.count_nonzero(own & (expanded_external > 0))
        external_sfx = bool(own.any() and removed >= own.sum() * .9)
        if external_sfx:
            region['selected'] = False
            region['auto_excluded_reason'] = 'external_sfx'
        ranked = sorted(range(len(bubbles)), key=lambda i: overlaps[i], reverse=True)
        bubble = None
        if ranked and visible_own.any():
            best = ranked[0]
            ambiguous = len(ranked) > 1 and overlaps[ranked[1]] >= overlaps[best] * .75
            if overlaps[best] >= visible_own.sum() * .6 and not ambiguous:
                kind, mask, confidence = bubbles[best]
                mask = interiors[best]
                try:
                    points = contour(mask)
                    if irregular_globe(points):
                        protected_text = (labels > 0) & (expanded_external == 0)
                        mask = polygon_mask(interior_globe(mask, protected_text), w, h)
                    safe = safe_rectangle(mask)
                    bubble = (np.count_nonzero(mask), kind, mask, safe, best)
                except ValueError:
                    pass
        balloon_detector = 'BallonsTranslator/Koharu Layout HighRes'
        unit = {'id': f"texto_{region['id']:04}", 'source_ids': [region['id']],
                'text_bbox': region['bbox'], 'text_polygon': None,
                'kind': 'outside', 'selected': region['selected'], 'reviewed': False,
                'source_text': region.get('text', ''), 'translation': None,
                'placement_bbox': generous_box(region['bbox'], w, h), 'balloon_polygon': None}
        if external_sfx:
            unit.update(role='sfx', auto_excluded_reason='external_sfx')
        elif removed:
            unit['mask_edits'] = exclusion_edits
            unit['sfx_removed_pixels'] = int(removed)
            if visible_own.any():
                unit['text_bbox'] = bounding(visible_own)
                unit['placement_bbox'] = generous_box(unit['text_bbox'],w,h)
                region['display_bbox'] = unit['text_bbox']
        if bubble:
            _, kind, mask, safe, index = bubble
            outlines,_ = cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
            body_points = max(outlines,key=cv2.contourArea).reshape(-1,2).astype(int).tolist()
            unit.update(kind=kind, balloon_polygon=body_points, placement_bbox=safe,
                        balloon_detector=balloon_detector, balloon_index=index)
            units.balloon_instances[index]['matched_text_ids'].append(region['id'])
            key = balloon_detector, kind, index
            # Same connected interior means one balloon; a reviewer can split connected doubles.
            if key in grouped:
                existing = grouped[key]
                old, new = existing['text_bbox'], region['bbox']
                existing['text_bbox'] = [min(old[0], new[0]), min(old[1], new[1]), max(old[2], new[2]), max(old[3], new[3])]
                existing['source_ids'].append(region['id'])
                existing['selected'] |= region['selected']
                existing['source_text'] = ''  # Never concatenate separate dialogue OCR in arbitrary order.
                continue
            grouped[key] = unit
        units.append(unit)
    # A connected detector instance can contain separate dialogue blocks.
    # Keep each logical dialogue's Capikoma IDs separate for independent typeo.
    expanded_units = []
    semantic_texts = [r for r in layout if r.label == 'texto']
    by_id = {r['id']:r for r in regions}
    for unit in units:
        groups = {}
        if unit.get('balloon_polygon') and len(unit['source_ids']) > 1:
            for source_id in unit['source_ids']:
                own = labels == source_id
                matches = []
                for k,text in enumerate(semantic_texts):
                    a,b,c,d = text.box
                    matches.append(np.count_nonzero(own[b:d,a:c] & (text.mask > 0)))
                best = int(np.argmax(matches)) if matches else -1
                if best >= 0 and matches[best] >= np.count_nonzero(own)*.6:
                    groups.setdefault(best,[]).append(source_id)
                else:
                    groups = {}
                    break
        if unit.get('balloon_polygon'):
            mask = polygon_mask(units.balloon_instances[unit['balloon_index']]['polygon'], w, h)
            cores = connected_balloon_lobes(mask)
            if cores is not None and len(groups) <= 1:
                by_core = {}
                for source_id in unit['source_ids']:
                    own = labels == source_id
                    support = cores[own]
                    assigned = np.bincount(support[support > 0])
                    if len(assigned) < 2 or assigned[1:].max() < np.count_nonzero(own)*.45:
                        by_core = {}
                        break
                    by_core.setdefault(int(assigned.argmax()), []).append(source_id)
                if len(by_core) > 1:
                    groups = by_core
                else:
                    unit['possible_connected_balloon'] = True
            if len(groups) <= 1 and separated_balloon_sources([by_id[i]['bbox'] for i in unit['source_ids']]):
                unit['possible_connected_balloon'] = True
        if len(groups) > 1:
            new_parts = []
            for ids in groups.values():
                part = copy.deepcopy(unit)
                part.update(id=f'texto_{min(ids):04}',source_ids=ids,shared_balloon=True,
                            text_bbox=bounding(np.isin(labels,ids)),
                            selected=any(by_id[i]['selected'] for i in ids),
                            source_text=by_id[ids[0]].get('text','') if len(ids)==1 else '')
                new_parts.append(part)
            if partition_shared_balloon(new_parts, w, h):
                expanded_units.extend(new_parts)
            else:
                unit['possible_connected_balloon'] = True
                expanded_units.append(unit)
        else:
            expanded_units.append(unit)
    units[:] = expanded_units
    for unit in units:
        actualizar_fondo(rgb, labels, unit)
    if manga_profile:
        from perfiles_manga import annotate_units, sample_text_color
        units.manga_profile = copy.deepcopy(manga_profile)
        if manga_profile.get('preserve_original_text_color'):
            for unit in units:
                unit['detected_text_color'] = sample_text_color(rgb, np.isin(labels, unit['source_ids']), unit)
        annotate_units(units, manga_profile, units.balloon_instances, page_width=rgb.shape[1])
    from typeo_geometria import configure_page_typeo
    configure_page_typeo(units,w,h)
    return units


def corrected_mask(rgb, labels, unit, padding):
    """Detector shape + explicit local additions/removals. Geometry never reshapes it."""
    h, w = labels.shape
    base = np.isin(labels, unit['source_ids']).astype(np.uint8) * 255
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * padding + 1, 2 * padding + 1))
    # This is the detector's original export margin, not a new review margin.
    original = cv2.dilate(base, kernel) if padding else base.copy()
    mask = original.copy()
    gray = None
    for edit in unit.get('mask_edits', []):
        roi = polygon_mask(edit['polygon'], w, h)
        op = edit['op']
        if op == 'remove':
            for hole in edit.get('holes', ()):
                roi[polygon_mask(hole, w, h) > 0] = 0
            mask[roi > 0] = 0
        elif op == 'keep_inside':
            # For an original detection joining letters and unwanted art/SFX.
            support = cv2.dilate(roi, kernel) if padding else roi
            mask[support == 0] = 0
        elif op == 'add_ink':
            if gray is None:
                gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
            threshold = int(edit.get('threshold', 165))
            if not 0 <= threshold <= 255 or edit.get('polarity', 'dark') not in ('dark', 'light'):
                raise ValueError('Umbral o polaridad inválidos para la corrección local.')
            ink = gray > threshold if edit.get('polarity') == 'light' else gray < threshold
            addition = (ink & (roi > 0)).astype(np.uint8) * 255
            if padding:
                addition = cv2.dilate(addition, kernel)
            if edit.get('clip_polygon'):
                clip = polygon_mask(edit['clip_polygon'], w, h)
                clip = cv2.erode(clip, np.ones((3, 3), np.uint8))
                addition[clip == 0] = 0
            mask = np.maximum(mask, addition)
        elif op == 'add_exact':
            # A deliberately traced missing stroke; never inferred from a text bounding box.
            mask = np.maximum(mask, roi)
        else:
            raise ValueError('Operación de máscara desconocida: ' + str(op))
    stats = {'added_pixels': int(np.count_nonzero((mask > 0) & (original == 0))),
             'removed_pixels': int(np.count_nonzero((mask == 0) & (original > 0)))}
    return mask, stats


def write_project(page, project, rgb=None, labels=None):
    page = Path(page)
    rgb = load_image(project['image']) if rgb is None else rgb
    h, w = rgb.shape[:2]
    profile = project.get('manga_profile') or getattr(project['units'], 'manga_profile', None)
    if profile:
        from perfiles_manga import annotate_units
        project['manga_profile'] = profile
        annotate_units(project['units'], profile, project.get('balloon_instances', ()),
                       reference_scale=w / project.get('spread', {}).get('page_width', w), page_width=w)
    from typeo_geometria import configure_page_typeo
    configure_page_typeo(project['units'],w,h)
    if labels is None:
        raw = page / 'deteccion_original.npz'
        with np.load(raw if raw.exists() else page / 'seleccion.npz', allow_pickle=False) as data:
            labels = data['labels']
    clean_all = np.zeros((h, w), np.uint8)
    image = Image.fromarray(rgb)
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 20) if Path('C:/Windows/Fonts/arialbd.ttf').exists() else ImageFont.load_default()
    mask_dir = page / 'ps_mascaras'
    mask_dir.mkdir(exist_ok=True)
    final_labels = np.zeros((h, w), np.int32)
    compact = page / 'lienzos'
    compact.mkdir(exist_ok=True)
    globe_dir = page / 'globos'
    globe_dir.mkdir(exist_ok=True)
    globes = []
    globe_edges = np.zeros((h, w), np.uint8)
    # Retain every model instance before text association or inner-body policy.
    # Missing Capikoma text must never make a detected balloon disappear.
    instance_dir = page / 'globos_detectados'
    instance_dir.mkdir(exist_ok=True)
    for instance in project.get('balloon_instances', []):
        a,b,c,d = instance['bbox']
        if instance.get('mask_bits_zlib'):
            bits = np.frombuffer(zlib.decompress(base64.b64decode(instance['mask_bits_zlib'])),np.uint8)
            crop = np.unpackbits(bits,count=(d-b)*(c-a)).reshape(d-b,c-a).astype(np.uint8)*255
        else:
            crop = polygon_mask(instance['polygon'], w, h)[b:d,a:c]
        name = f"globo_{int(instance['id']):03}.png"
        Image.fromarray(crop).save(instance_dir / name)
        instance['mask'] = 'globos_detectados/' + name
        instance['needs_text_review'] = not instance['matched_text_ids']
        if instance['needs_text_review']:
            pending_mask = np.zeros((h,w),np.uint8)
            pending_mask[b:d,a:c] = crop
            globe_edges = np.maximum(globe_edges, cv2.morphologyEx(
                pending_mask, cv2.MORPH_GRADIENT, np.ones((5,5),np.uint8)))
    (page / 'globos_detectados.json').write_text(json.dumps({
        'engine': project.get('balloon_engine'), 'instances': project.get('balloon_instances', [])
    }, ensure_ascii=False, indent=2), encoding='utf-8')
    entries, final_regions, expected_masks, expected_crops = [], [], set(), set()
    for unit in project['units']:
        if not unit['selected']:
            continue
        padding = project['padding']
        if unit.get('typeo_polygon'):
            unit['typeo_mask'] = f"ps_mascaras/{unit['id']}_typeo.png"
            Image.fromarray(polygon_mask(unit['typeo_polygon'],w,h)).save(page/unit['typeo_mask'])
            expected_masks.add(Path(unit['typeo_mask']).name)
            draw.line([tuple(p) for p in unit['typeo_polygon']+unit['typeo_polygon'][:1]],fill='#00a6f5',width=3)
        else:
            unit.pop('typeo_mask',None)
        if unit.get('typeo_frame'):
            unit['typeo_frame_mask'] = f"ps_mascaras/{unit['id']}_cuadro.png"
            Image.fromarray(polygon_mask(unit['typeo_frame'],w,h)).save(page/unit['typeo_frame_mask'])
            expected_masks.add(Path(unit['typeo_frame_mask']).name)
        else:
            unit.pop('typeo_frame_mask',None)
        text_mask, unit['mask_changes'] = corrected_mask(rgb, labels, unit, padding)
        balloon = None
        if unit['kind'].startswith('bubble_'):
            if not unit['balloon_polygon']:
                raise ValueError(f"{unit['id']}: falta el contorno del globo.")
            balloon = polygon_mask(unit['balloon_polygon'], w, h)
            safe = unit['placement_bbox']
            a, b, c, d = safe
            if not (0 <= a < c <= w and 0 <= b < d <= h) or not np.all(balloon[b:d, a:c]):
                raise ValueError(f"{unit['id']}: caja de typeo fuera del globo.")
            # Balloon/type geometry is independent. Flag a mismatch without reshaping letters.
            unit['mask_outside_balloon_pixels'] = int(np.count_nonzero((text_mask > 0) & (balloon == 0)))
            actualizar_fondo(rgb, labels, unit, text_mask)
            unit['text_color'] = '#FFFFFF' if unit['kind'] == 'bubble_black' else '#000000'
            draw.line([tuple(p) for p in unit['balloon_polygon']] + [tuple(unit['balloon_polygon'][0])], fill='#3098ff', width=2)
        else:
            unit.pop('balloon_mask', None)
            unit['cleaning'] = 'generative_fill_required'
            unit['text_color'] = '#000000'
            # Any generous rectangle/feathering belongs to the future fill operation,
            # never to this canonical detector mask.
        if not text_mask.any():
            raise ValueError(f"{unit['id']}: lienzo de limpieza vacío.")
        unit['clean_bbox'] = bounding(text_mask)
        unit['mask'] = f"ps_mascaras/{unit['id']}.png"
        Image.fromarray(text_mask).save(page / unit['mask'])
        expected_masks.add(Path(unit['mask']).name)
        if balloon is not None:
            unit['balloon_mask'] = f"ps_mascaras/{unit['id']}_globo.png"
            Image.fromarray(balloon).save(page / unit['balloon_mask'])
            expected_masks.add(Path(unit['balloon_mask']).name)
            gx0, gy0, gx1, gy1 = bounding(balloon)
            globe_name = 'globo_' + unit['id'] + '.png'
            Image.fromarray(balloon[gy0:gy1, gx0:gx1]).save(globe_dir / globe_name)
            globes.append({'text_id': unit['id'], 'mask': 'globos/' + globe_name,
                           'bbox': [gx0, gy0, gx1, gy1], 'offset': [gx0, gy0],
                           'placement_bbox': unit['placement_bbox'], 'kind': unit['kind'],
                           'shape_policy': unit.get('balloon_shape_policy', 'follow_closed_boundary'),
                           'reviewed': unit['reviewed'], 'approximate_interior': 'inner_area' in unit.get('note', '')})
            edge = cv2.morphologyEx(balloon, cv2.MORPH_GRADIENT, np.ones((9, 9), np.uint8))
            globe_edges = np.maximum(globe_edges, edge)
        a, b, c, d = unit['clean_bbox']
        crop_name = unit['id'] + '.png'
        Image.fromarray(text_mask[b:d, a:c]).save(compact / crop_name)
        expected_crops.add(crop_name)
        entries.append({'id': unit['id'], 'mask': 'lienzos/' + crop_name, 'bbox': unit['clean_bbox'],
                        'offset': [a, b], 'text_bbox': unit['text_bbox'], 'placement_bbox': unit['placement_bbox'],
                        'balloon_mask': unit.get('balloon_mask'), 'kind': unit['kind'],
                        'needs_review': not unit['reviewed'],
                        'typeo_bbox':unit.get('typeo_bbox',unit['placement_bbox']),
                        'typeo_style':unit.get('typeo_style'),
                        'typeo_frame':unit.get('typeo_frame'),
                        'typeo_reconstructed':unit.get('typeo_reconstructed',False)})
        final_labels[text_mask > 0] = len(entries)
        final_regions.append({'id': len(entries), 'unit_id': unit['id'], 'bbox': unit['text_bbox'],
                              'selected': True, 'source': 'detector', 'score': 1., 'text': unit.get('source_text', '')})
        clean_all = np.maximum(clean_all, text_mask)
        a, b, c, d = unit['placement_bbox']
        draw.rectangle((a, b, c - 1, d - 1), outline='#13bd69', width=3)
        draw.rectangle(tuple(unit['text_bbox']), outline='#ed4545', width=2)
        draw.text((a, max(0, b - 22)), unit['id'], fill='#e60000', font=font, stroke_width=1, stroke_fill='white')
    Image.fromarray(clean_all).save(page / 'mascara_ps.png')
    Image.fromarray(clean_all).save(page / 'mascara.png')
    np.savez_compressed(page / 'seleccion.npz', labels=final_labels)
    (page / 'textos.json').write_text(json.dumps({'schema_version': 1, 'image': project['image'],
        'width': w, 'height': h, 'padding': 0, 'padding_baked_into_mask': project['padding'],
        'mask_policy': 'preserve_detector_with_local_deltas',
        'regions': final_regions}, ensure_ascii=False, indent=2), encoding='utf-8')
    (page / 'textos.txt').write_text('\n'.join(r['text'] or '[?]' for r in final_regions), encoding='utf-8')
    (page / 'lienzos.json').write_text(json.dumps({'width': w, 'height': h, 'padding': project['padding'],
        'mask_policy': 'preserve_detector_with_local_deltas',
        'canvases': entries}, ensure_ascii=False, indent=2), encoding='utf-8')
    overlay = rgb.copy(); chosen = clean_all > 0
    overlay[chosen] = (overlay[chosen] * .45 + np.array([0, 220, 140]) * .55).astype(np.uint8)
    Image.fromarray(overlay).save(page / 'revision.png', compress_level=1)
    overlay[globe_edges > 0] = [135, 0, 215]
    review_image = Image.fromarray(overlay)
    review_draw = ImageDraw.Draw(review_image)
    for unit in project['units']:
        if unit['selected'] and unit.get('typeo_polygon'):
            points = unit['typeo_polygon']
            review_draw.line([tuple(p) for p in points+points[:1]],fill='#00a6f5',width=3)
        if unit['selected'] and unit.get('typeo_frame'):
            points = unit['typeo_frame']
            review_draw.line([tuple(p) for p in points+points[:1]],fill='#00b8bc',width=3)
    review_image.save(page / 'revision_lienzos.png', compress_level=1)
    (page / 'globos.json').write_text(json.dumps({'width': w, 'height': h, 'globes': globes},
                                               ensure_ascii=False, indent=2), encoding='utf-8')
    expected_globes = {Path(g['mask']).name for g in globes}
    for old in globe_dir.glob('*.png'):
        if old.name not in expected_globes and old.resolve().parent == globe_dir.resolve():
            old.unlink()
    # Remove only our generated mask files; excluded SFX cannot survive as stale final PNGs.
    for directory, expected in [(mask_dir, expected_masks), (compact, expected_crops)]:
        for old in directory.glob('*.png'):
            if old.name not in expected and old.resolve().parent == directory.resolve():
                old.unlink()
    image.save(page / 'revision_ps.jpg', quality=92)
    project['mask_policy'] = 'preserve_detector_with_local_deltas'
    (page / 'proyecto_ps.json').write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding='utf-8')
    request = {'image_sha256': project['image_sha256'], 'base_sha256': sha(page / 'proyecto_ps.json'),
               'reviewer': 'assistant', 'coverage_reviewed': False, 'changes': []}
    (page / 'solicitud_revision.json').write_text(json.dumps(request, indent=2), encoding='utf-8')


def apply_review(page, correction_file):
    page = Path(page)
    project_file = page / 'proyecto_ps.json'
    current = json.loads(project_file.read_text(encoding='utf-8'))
    correction = json.loads(Path(correction_file).read_text(encoding='utf-8'))
    if correction.get('base_sha256') != sha(project_file) or correction.get('image_sha256') != sha(current['image']):
        raise ValueError('La revisión pertenece a otra imagen o a otra versión del proyecto.')
    project = copy.deepcopy(current)
    rgb = None
    labels = None
    for change in correction['changes']:
        action = change['action']
        matches = [u for u in project['units'] if u['id'] == change['id']]
        if action != 'add' and len(matches) != 1:
            raise ValueError('ID de texto ausente o repetido: ' + change['id'])
        if action == 'add':
            if matches:
                raise ValueError('ID de texto nuevo ya existente.')
            unit = dict(id=change['id'], source_ids=[], text_polygon=None, balloon_polygon=None,
                        source_text='', translation=None, selected=True, reviewed=False)
            project['units'].append(unit)
        else:
            unit = matches[0]
        if action == 'delete':
            project['excluded'].append({'id': unit['id'], 'source_ids': unit['source_ids'], 'reason': change['reason']})
            project['units'].remove(unit)
            continue
        if action == 'split':
            project['units'].remove(unit)
            for child in change['children']:
                new = dict(unit, **child, reviewed=True)
                if not new.get('mask_edits'):
                    raise ValueError('Cada parte separada requiere sus propios ajustes locales de máscara.')
                new['source_text'], new['translation'] = '', None
                if 'text_bbox' not in child:
                    if rgb is None or labels is None:
                        rgb = load_image(current['image'])
                        raw_det = page / 'deteccion_original.npz'
                        with np.load(raw_det if raw_det.exists() else page / 'seleccion.npz', allow_pickle=False) as data:
                            labels = data['labels']
                    core_mask, _ = corrected_mask(rgb, labels, new, 0)
                    if core_mask.any():
                        new['text_bbox'] = bounding(core_mask)
                    else:
                        padded_mask, _ = corrected_mask(rgb, labels, new, project['padding'])
                        new['text_bbox'] = bounding(padded_mask) if padded_mask.any() else list(new['placement_bbox'])
                project['units'].append(new)
            continue
        if action not in ('add', 'update', 'approve'):
            raise ValueError('Acción de revisión desconocida.')
        permitted = {'kind', 'selected', 'reviewed', 'text_bbox', 'text_polygon', 'balloon_polygon',
                     'placement_bbox', 'source_text', 'translation', 'note', 'mask_edits', 'role', 'balloon_type_override'}
        unit.update({k: v for k, v in change.items() if k in permitted})
        unit['reviewed'] = True
    ids = [u['id'] for u in project['units']]
    if len(ids) != len(set(ids)) or any(not i.replace('_', '').isalnum() for i in ids):
        raise ValueError('Los identificadores deben ser únicos y seguros para nombres de archivo.')
    w, h = project['width'], project['height']
    for unit in project['units']:
        if unit['kind'] not in ('bubble_white', 'bubble_black', 'outside'):
            raise ValueError('Tipo de zona desconocido.')
        for key in ('text_bbox', 'placement_bbox'):
            a, b, c, d = unit[key]
            if not (0 <= a < c <= w and 0 <= b < d <= h):
                raise ValueError('Caja fuera de la imagen.')
        if unit.get('text_polygon'):
            polygon_mask(unit['text_polygon'], w, h)
    project['coverage_reviewed'] = bool(correction.get('coverage_reviewed'))
    project['reviewer'] = correction.get('reviewer', 'unspecified')
    # Validate masks and type rectangles before touching any previous output.
    for unit in project['units']:
        if unit['selected'] and unit['kind'].startswith('bubble_'):
            mask = polygon_mask(unit['balloon_polygon'], w, h)
            a, b, c, d = unit['placement_bbox']
            if not np.all(mask[b:d, a:c]):
                raise ValueError(f"{unit['id']}: el cuadro invade el borde del globo.")
    write_project(page, project)
    (page / 'correccion_aplicada.json').write_text(json.dumps(correction, ensure_ascii=False, indent=2), encoding='utf-8')
    checkpoint = page / 'completo.json'
    if checkpoint.exists():
        record = json.loads(checkpoint.read_text(encoding='utf-8'))
        record['files'] = [{'path': p.relative_to(page).as_posix(), 'sha256': sha(p)}
                           for p in page.rglob('*') if p.is_file() and p != checkpoint]
        record['visually_reviewed'] = project['coverage_reviewed']
        checkpoint.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    return project


def export_plan(batch):
    batch = Path(batch)
    pages = []
    pending = []
    translated = True
    root = batch / 'paginas'
    native = set(root.rglob('revision.json'))
    legacy = {file for file in root.rglob('proyecto_ps.json') if file.with_name('revision.json') not in native}
    for file in sorted(native | legacy):
        try:
            if file in native:
                from revision_lote import load_page
                _, project = load_page(file.parent)
                source = str(file.with_name('raw.png').resolve())
                source_matches = True
            else:
                project = json.loads(file.read_text(encoding='utf-8'))
                source = project['image']
                source_matches = sha(source) == project['image_sha256']
        except (OSError, ValueError, KeyError):
            pending.append(str(file.parent.relative_to(batch)))
            continue
        dialogos = [u for u in project['units'] if u['selected'] and u.get('role') != 'editorial']
        completa = all(isinstance(u.get('translation'), str) and u['translation'].strip() for u in dialogos)
        ready = (completa and not any(u.get('typeo_collision_pending') for u in dialogos) and project['coverage_reviewed'] and source_matches
                 and all(u['reviewed'] and not u.get('typeo_reconstruction_pending')
                         for u in project['units'] if u['selected']))
        translated = translated and completa
        if not ready:
            pending.append(str(file.parent.relative_to(batch)))
        pages.append({'project': str(file.resolve()), 'relative_project': file.relative_to(batch).as_posix(),
                      'ready': ready, 'image': source})
    plan = {'schema_version': 1, 'photoshop': '2025', 'pages': pages, 'pending': pending,
            'ready': bool(pages) and not pending, 'translation_complete': bool(pages) and translated}
    if (batch / 'lote.json').exists():
        estado = json.loads((batch / 'lote.json').read_text(encoding='utf8'))
        plan['ready'] &= estado.get('status') == 'complete' and len(pages) == estado.get('total')
    from revision_lote import atomic_json
    atomic_json(batch / 'plan_photoshop.json', plan)
    from html import escape
    rows = []
    for item in pages:
        relative = Path(item['relative_project']).parent.as_posix()
        if Path(item['relative_project']).name == 'revision.json':
            rows.append('<article><h2>' + escape(Path(relative).name) + '</h2><a href="' +
                        escape(item['relative_project']) + '">Datos de Photoshop</a>' +
                        '<img loading="lazy" src="' + escape(relative + '/raw.png') + '"></article>')
            continue
        rows.append('<article><h2>' + escape(Path(item['image']).name) +
                    (' · revisada' if item['ready'] else ' · pendiente de revisión') +
                    '</h2><a href="' + escape(relative + '/proyecto_ps.json') + '">Datos de Photoshop</a>' +
                    ' · <a href="' + escape(relative + '/revision_ps.jpg') + '">Áreas de typeo (separadas)</a>' +
                    '<img loading="lazy" src="' + escape(relative + '/revision_lienzos.png') + '"></article>')
    html = '<!doctype html><meta charset="utf-8"><title>Revisión de lienzos</title><style>' + \
           'body{background:#eee;font:16px sans-serif;margin:24px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(400px,1fr));gap:20px}' + \
           'article{background:white;padding:14px}img{width:100%;height:auto}h2{font-size:18px}</style>' + \
           '<h1>Revisión de texto y globos</h1><p>Verde: máscara de texto original con correcciones locales. Morado: contorno del globo.' + \
           ' Las máscaras de globos se guardan aparte en globos/. Las cajas de traducción están en el enlace separado de cada página.' + \
           ' Esta vista no es la página limpiada.</p><main>' + ''.join(rows) + '</main>'
    (batch / 'revision_capitulo.html').write_text(html, encoding='utf-8')
    return plan


def main():
    parser = argparse.ArgumentParser(description='Preparar globos y correcciones visuales para Photoshop')
    parser.add_argument('lote', type=Path)
    parser.add_argument('--correcciones', type=Path)
    parser.add_argument('--preparar', action='store_true', help='Crea candidatos; no sustituye revisiones existentes')
    args = parser.parse_args()
    for page in sorted((args.lote / 'paginas').rglob('textos.json')):
        directory = page.parent
        if args.preparar and not (directory / 'proyecto_ps.json').exists():
            prepare_page(directory)
        if args.correcciones:
            correction = args.correcciones / page.parent.relative_to(args.lote / 'paginas') / 'correccion.json'
            if correction.exists():
                apply_review(directory, correction)
    plan = export_plan(args.lote)
    print(json.dumps({'pages': len(plan['pages']), 'pending': len(plan['pending']), 'ready': plan['ready']}))


if __name__ == '__main__':
    main()
