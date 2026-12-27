"""Adaptive rectangles confined to their own balloon, with symmetric separation."""
import cv2
import numpy as np

FRAME_INSET_RATIO = .12


def _dialogue_frame(unit, frame, allowed, page_width, inset):
    from preparacion import safe_rectangle
    from typeo_previo import prepare_unit

    a,b,c,d = frame
    # Remove thin tails from the safe area used to compare enlarged dialogue frames.
    radius = max(2, round(min(c-a, d-b)*.05))
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*radius+1, 2*radius+1))
    body = cv2.morphologyEx(allowed, cv2.MORPH_OPEN, kernel)
    if body[(b+d)//2, (a+c)//2] and cv2.countNonZero(body) >= .9*cv2.countNonZero(allowed):
        allowed = body
    def size_for(box):
        x0,y0,x1,y1 = box
        if min(x1-x0+1,y1-y0+1) <= 2*inset:
            return 0
        try:
            return prepare_unit(dict(unit, typeo_bbox=[x0+inset,y0+inset,x1-inset+1,y1-inset+1]),
                                page_width, balance_lines=False).get('size_px', 0)
        except ValueError:
            return 0

    best = frame
    best_size = size_for(frame)
    compared = {tuple(frame)}
    def score(candidate):
        key = tuple(candidate)
        if key in compared:
            return 0
        compared.add(key)
        return size_for(candidate)
    cx, cy = (a+c)/2, (b+d)/2
    try:
        x0,y0,x1,y1 = safe_rectangle(allowed,0)
        if (abs((x0+x1-1)/2-cx) <= (c-a)*.15 and abs((y0+y1-1)/2-cy) <= (d-b)*.15):
            candidate = [x0,y0,x1-1,y1-1]
            size = score(candidate)
            if size > best_size + .25:
                best, best_size = candidate, size
    except ValueError:
        pass
    for axis in (0, 1):
        start, end = (b, d) if axis == 0 else (a, c)
        for fraction in (1., .80, .60, .45):
            trim = round((end-start)*(1-fraction)/2)
            lo, hi = start+trim, end-trim+1
            band = allowed[lo:hi] if axis == 0 else allowed[:,lo:hi]
            try:
                x0,y0,x1,y1 = safe_rectangle(band,0)
            except ValueError:
                continue
            if axis == 0:
                y0, y1 = y0+lo, y1+lo
            else:
                x0, x1 = x0+lo, x1+lo
            if not (x0 <= cx < x1 and y0 <= cy < y1):
                continue
            candidate = [x0,y0,x1-1,y1-1]
            size = score(candidate)
            if size > best_size + .25:
                best, best_size = candidate, size
    return best


def configure_page_typeo(units, width, height):
    from preparacion import configure_typeo, polygon_mask, bounding, safe_rectangle, rect_polygon
    selected = [u for u in units if u['selected'] and u.get('role') != 'editorial']
    for unit in units:
        configure_typeo(unit,width,height)
        for key in ('typeo_frame','typeo_frame_scale','typeo_collision_pending','typeo_octagon','typeo_octagon_scale','typeo_octagon_mask'):
            unit.pop(key,None)
    originals = [polygon_mask(u.get('balloon_polygon') or rect_polygon(u['placement_bbox']),width,height)
                 for u in selected]
    # Connected/overlapping instances get their own regular reconstruction.
    paired = set()
    for i in range(len(selected)):
        for j in range(i):
            if (selected[i].get('balloon_polygon') and selected[j].get('balloon_polygon')
                    and np.any((originals[i]>0)&(originals[j]>0))):
                paired.update((i,j))
    for i in paired:
        configure_typeo(selected[i],width,height,force=True)
    states = []
    gap = max(4,round(width*.005))
    for i,unit in enumerate(selected):
        points = unit.get('typeo_polygon') or unit.get('balloon_polygon') or rect_polygon(unit['placement_bbox'])
        allowed = polygon_mask(points,width,height)
        unit['typeo_frame_source'] = 'balloon' if unit.get('balloon_polygon') else 'external_text'
        a,b,c,d = bounding(allowed)
        cx,cy = (a+c-1)/2.,(b+d-1)/2.
        # Reserve breathing room on BOTH axes, even in tall/narrow balloons.
        # The frame spans roughly 70% of the balloon's width and height.
        margin_x = max(3,round((c-a)*FRAME_INSET_RATIO))
        margin_y = max(3,round((d-b)*FRAME_INSET_RATIO))
        rx,ry = (c-a)/2.-margin_x,(d-b)/2.-margin_y
        # Independent axes adapt to each balloon's aspect ratio and dimensions.
        limit = [a+margin_x,b+margin_y,c-margin_x-1,d-margin_y-1]
        states.append(dict(unit=unit,allowed=allowed,original=originals[i],cx=cx,cy=cy,
                           rx=rx,ry=ry,scale=1.,limit=limit))

    def fit(state):
        for _ in range(120):
            scale = state['scale']
            points = np.array([[state['cx']-state['rx']*scale,state['cy']-state['ry']*scale],
                               [state['cx']+state['rx']*scale,state['cy']-state['ry']*scale],
                               [state['cx']+state['rx']*scale,state['cy']+state['ry']*scale],
                               [state['cx']-state['rx']*scale,state['cy']+state['ry']*scale]])
            points = np.rint(points).astype(int)
            if min(state['rx'],state['ry'])*scale < 8 or len(np.unique(points,axis=0))!=4:
                return False
            if (points < 0).any() or (points[:,0]>=width).any() or (points[:,1]>=height).any():
                state['scale'] *= .97
                continue
            mask = polygon_mask(points.tolist(),width,height)
            if not np.any((mask>0)&(state['allowed']==0)):
                state.update(points=points.tolist(),mask=mask)
                return True
            state['scale'] *= .97
        return False

    active = []
    for state in states:
        if fit(state):
            active.append(state)
        else:
            # A concave or cut balloon may have its bounding-box centre outside
            # the interior. Fall back to its largest contained rectangle.
            try:
                a,b,c,d = safe_rectangle(state['allowed'],1)
                state.update(cx=(a+c-1)/2.,cy=(b+d-1)/2.,
                             rx=(c-a)*.38,ry=(d-b)*.38,scale=1.)
                state['unit']['typeo_frame_source'] = 'inscribed_fallback'
                if fit(state):
                    active.append(state)
                    continue
                state.update(points=rect_polygon([a,b,c,d]),
                             mask=polygon_mask(rect_polygon([a,b,c,d]),width,height))
                active.append(state)
            except ValueError:
                pass
            state['unit']['typeo_reconstruction_pending'] = True
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*gap+1,2*gap+1))
    for _ in range(120):
        collisions = set()
        expanded = [cv2.dilate(s['mask'],kernel) for s in active]
        for i in range(len(active)):
            for j in range(i):
                # Only rectangles constrain one another. Other balloon boundaries
                # may cross this one's frame and impose no additional clipping.
                if np.any((expanded[i]>0)&(active[j]['mask']>0)):
                    collisions.update((i,j))
        if not collisions:
            break
        for i in collisions:
            active[i]['scale'] *= .97
            if not fit(active[i]):
                for j in collisions:
                    active[j]['unit']['typeo_collision_pending'] = True
                    active[j]['unit']['typeo_reconstruction_pending'] = True
                break
        else:
            continue
        break
    else:
        for state in active:
            state['unit']['typeo_collision_pending'] = True
            state['unit']['typeo_reconstruction_pending'] = True
    for index, state in enumerate(active):
        unit = state['unit']
        stroke = unit.get('typeo_style',{}).get('stroke',{})
        typography = unit.get('manga_typography', {})
        imported_stroke = max(typography.get('stroke_white_px',0), typography.get('stroke_black_px',0))
        outside_stroke = (typography.get('outside_white_stroke_at_2000', 7)*width/2000
                          if unit['kind'] == 'outside' else 0)
        inset = int(np.ceil(max(stroke.get('width_px',0), imported_stroke, outside_stroke))) + 2
        if not unit.get('typeo_collision_pending') and unit['typeo_frame_source'] != 'inscribed_fallback':
            # A tall rectangle can often get wider without getting taller or moving its centre.
            allowed = state['allowed'].copy()
            for other_index, other in enumerate(active):
                if index != other_index:
                    allowed[cv2.dilate(other['mask'],kernel)>0] = 0
            [a,b], _, [c,d], _ = state['points']
            left, top, right, bottom = state['limit']
            for _ in range(min(a-left,right-c)):
                if not (np.all(allowed[b:d+1,a-1]) and np.all(allowed[b:d+1,c+1])):
                    break
                a,c = a-1,c+1
            for _ in range(min(b-top,bottom-d)):
                if not (np.all(allowed[b-1,a:c+1]) and np.all(allowed[d+1,a:c+1])):
                    break
                b,d = b-1,d+1
            if (unit.get('balloon_polygon') and unit.get('translation') and not unit.get('typeo_rotation')
                    and not unit.get('typeo_layout_override')):
                # Widen inside real artwork boundaries, even if the virtual balloon extends over art.
                interior = cv2.bitwise_and(allowed,state['original'])
                padding = max(2,round(min(c-a,d-b)*.04))
                kernel_edge = cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*padding+1,2*padding+1))
                interior = cv2.erode(interior,kernel_edge,borderType=cv2.BORDER_CONSTANT,borderValue=0)
                a,b,c,d = _dialogue_frame(unit,[a,b,c,d],interior,width,inset)
            state['points'] = [[a,b],[c,b],[c,d],[a,d]]
            state['mask'] = polygon_mask(state['points'],width,height)
        unit.update(typeo_frame=state['points'],typeo_frame_scale=round(state['scale'],6),
                    typeo_min_gap_px=gap,typeo_inset_ratio=FRAME_INSET_RATIO)
        try:
            box = safe_rectangle(state['mask'],inset)
        except ValueError:
            unit['typeo_reconstruction_pending'] = True
            unit['typeo_bbox'] = bounding(state['mask'])
            continue
        unit['typeo_bbox'] = box

    reviewed = [state for state in active if state['unit'].get('typeo_layout_override')]
    for state in reviewed:
        unit = state['unit']
        review = unit['typeo_layout_override']
        box = review['frame']
        a,b,c,d = box
        if not (0 <= a < c <= width and 0 <= b < d <= height and np.all(state['allowed'][b:d,a:c])):
            raise ValueError('El cuadro revisado sale de su zona: ' + unit['id'])
        typography = unit.get('manga_typography', {})
        stroke = unit.get('typeo_style', {}).get('stroke', {})
        outside = typography.get('outside_white_stroke_at_2000', 7)*width/2000 if unit['kind'] == 'outside' else 0
        inset = int(np.ceil(max(stroke.get('width_px', 0), typography.get('stroke_white_px', 0),
                                typography.get('stroke_black_px', 0), outside))) + 2
        if min(c-a,d-b) <= 2*inset:
            raise ValueError('El cuadro revisado no deja espacio para el texto: ' + unit['id'])
        size = review.get('size')
        if size is not None:
            if type(size) not in (int, float) or not np.isfinite(size) or size < 4:
                raise ValueError('Tamaño revisado inválido: ' + unit['id'])
            typography['size'] = size
        state['mask'] = np.zeros_like(state['allowed'])
        state['mask'][b:d,a:c] = 255
        unit['typeo_frame'] = rect_polygon(box)
        unit['typeo_bbox'] = [a+inset,b+inset,c-inset,d-inset]
        unit['typeo_frame_source'] = 'reviewed'
    for state in reviewed:
        if any(other is not state and np.any((state['mask']>0)&(other['mask']>0)) for other in active):
            raise ValueError('El cuadro revisado invade otro texto: ' + state['unit']['id'])
