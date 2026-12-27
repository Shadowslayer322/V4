"""Minimal native-resolution review packages and a concurrent review queue."""
import argparse
import copy
import hashlib
import json
from math import cos, radians, sin
import os
from pathlib import Path
import time
import tempfile
import uuid

from fondo_globo import actualizar_fondo

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

CORE_FILES = ('raw.png','texto.png','geometria.png','deteccion.npz','revision.json')


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def atomic_json(path, value):
    path=Path(path)
    temp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        temp.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
        temp.replace(path)
    finally:
        if temp.exists():temp.unlink()


def atomic_image(path, array):
    path=Path(path);temp=path.with_name(path.stem+'.'+uuid.uuid4().hex+'.tmp.png')
    try:
        Image.fromarray(array).save(temp,compress_level=1)
        temp.replace(path)
    finally:
        if temp.exists():temp.unlink()



def avisos_mascara(texto):
    # Analizar solo tinta. La geometría de globos y typeo tiene rellenos sólidos válidos.
    alto, ancho = texto.shape
    escala = min(alto, ancho) / 1200
    lado_pequeno = max(3, round(10 * escala))
    tinta = (texto > 0).astype(np.uint8)
    _, _, componentes, _ = cv2.connectedComponentsWithStats(tinta, connectivity=8)
    avisos = []
    for x, y, w, h, area in componentes[1:].tolist():
        motivo = None
        if max(w, h) <= lado_pequeno:
            motivo = 'marca_minuscula'
        elif min(w, h) >= max(8, round(14 * escala)) and area / (w * h) >= 0.94:
            motivo = 'mancha_compacta'
        if motivo:
            avisos.append(dict(motivo=motivo, bbox=[x, y, x+w, y+h], pixeles=area))
    return avisos


def render_masks(page,project,rgb,labels):
    from preparacion import corrected_mask,polygon_mask,bounding
    from perfiles_manga import annotate_units, sample_text_color
    from typeo_geometria import configure_page_typeo
    h,w=rgb.shape[:2]
    if labels.shape!=(h,w):raise ValueError('La RAW y la deteccion no tienen las mismas dimensiones.')
    text=np.zeros((h,w),np.uint8)
    geometry=np.zeros((h,w,3),np.uint8)
    known=set(np.unique(labels).tolist())-{0}
    for unit in project['units']:
        if not unit['selected']:continue
        angle = unit.get('typeo_rotation', 0)
        if isinstance(angle, bool) or not isinstance(angle, (int, float)) or not -90 <= angle <= 90:
            raise ValueError('Angulo de typeo invalido: ' + unit['id'])
        if angle and unit['kind'] != 'outside':
            raise ValueError('El angulo de typeo se aplica al texto exterior: ' + unit['id'])
        if any(not isinstance(i,int) or isinstance(i,bool) or i not in known for i in unit['source_ids']):
            raise ValueError('source_ids invalidos: '+unit['id'])
        if unit['kind'] not in ('bubble_white','bubble_black','outside'):raise ValueError('Tipo de unidad invalido.')
        for key in ('text_bbox','placement_bbox'):
            a,b,c,d=unit[key]
            if not (0<=a<c<=w and 0<=b<d<=h):raise ValueError('Caja fuera de la pagina: '+unit['id'])
        if unit['kind'].startswith('bubble_'):
            if not unit.get('balloon_polygon'):raise ValueError('Globo sin contorno.')
            balloon=polygon_mask(unit['balloon_polygon'],w,h)
            a,b,c,d=unit['placement_bbox']
            if not np.all(balloon[b:d,a:c]):raise ValueError('Colocacion original fuera del globo.')
        mask,stats=corrected_mask(rgb,labels,unit,project['padding'])
        if not mask.any():raise ValueError('Lienzo vacio: '+unit['id'])
        unit['mask_changes']=stats;unit['clean_bbox']=bounding(mask)
        text=np.maximum(text,mask)
        actualizar_fondo(rgb, labels, unit, mask)
        if (project.get('manga_profile') or {}).get('preserve_original_text_color'):
            core, _ = corrected_mask(rgb, labels, unit, 0)
            unit['detected_text_color'] = sample_text_color(rgb, core, unit)
    if project.get('manga_profile'):
        annotate_units(project['units'], project['manga_profile'], project.get('balloon_instances', ()),
                       reference_scale=w / project.get('spread', {}).get('page_width', w), page_width=w)
    configure_page_typeo(project['units'],w,h)
    for unit in project['units']:
        if not unit['selected']:
            continue
        for channel,key in enumerate(('balloon_polygon','typeo_polygon','typeo_frame')):
            if unit.get(key):geometry[:,:,channel]=np.maximum(geometry[:,:,channel],polygon_mask(unit[key],w,h))
    # Unmatched detected balloons are essential for finding missed text.
    for instance in project.get('balloon_instances',[]):
        geometry[:,:,0]=np.maximum(geometry[:,:,0],polygon_mask(instance['polygon'],w,h))
    project['avisos_mascara'] = avisos_mascara(text)
    atomic_image(Path(page)/'texto.png',text)
    atomic_image(Path(page)/'geometria.png',geometry)


def create_page(page,image,rgb,labels,units,padding=3,*,spread=None):
    page=Path(page);page.mkdir(parents=True,exist_ok=True)
    from preparacion import PageUnits
    atomic_image(page/'raw.png',rgb)
    np.savez_compressed(page/'deteccion.npz',labels=labels)
    h,w=rgb.shape[:2]
    # Strip only derived file references, never local mask edits or geometry.
    clean_units=copy.deepcopy(units)
    for unit in clean_units:
        for key in ('mask','balloon_mask','typeo_mask','typeo_frame_mask','typeo_octagon_mask'):
            unit.pop(key,None)
    project=dict(schema_version=1,profile='revision-nativa-v1',image=str(Path(image).resolve()),
                 image_sha256=sha(image),raw='raw.png',raw_sha256=sha(page/'raw.png'),
                 detection_sha256=sha(page/'deteccion.npz'),width=w,height=h,padding=padding,
                 coordinates='pixeles originales; bbox extremo derecho/inferior exclusivo',
                 units=clean_units,excluded=[],coverage_reviewed=False,reviewer=None,
                 balloon_instances=copy.deepcopy(list(getattr(units,'balloon_instances',[]))),
                 geometry_channels={'R':'globos originales/interiores','G':'reconstruccion de typeo','B':'cuadros de texto'},
                 mask_policy='preserve_detector_with_local_deltas')
    if getattr(units,'manga_profile',None):
        project['manga_profile'] = copy.deepcopy(units.manga_profile)
    if spread:
        project['spread'] = spread
    render_masks(page,project,rgb,labels)
    atomic_json(page/'revision.json',project)
    return project


def manifest(page):
    page=Path(page)
    return [dict(path=name,sha256=sha(page/name)) for name in CORE_FILES]


def load_page(page,verify=True):
    page=Path(page).resolve()
    record=json.loads((page/'completo.json').read_text(encoding='utf-8'))
    project=json.loads((page/'revision.json').read_text(encoding='utf-8'))
    if verify:
        for item in record['files']:
            path=(page/item['path']).resolve()
            if not path.is_relative_to(page) or sha(path)!=item['sha256']:
                raise ValueError('Pagina cambiada o incompleta: '+str(page))
        if sha(page/'raw.png')!=project['raw_sha256'] or sha(page/'deteccion.npz')!=project['detection_sha256']:
            raise ValueError('Cambio la RAW o la deteccion original.')
        for name in ('raw.png','texto.png','geometria.png'):
            with Image.open(page/name) as image:
                if image.size!=(project['width'],project['height']):raise ValueError('Imagen redimensionada: '+name)
    return record,project


def next_pages(batch,limit=5,owner=None,wait_seconds=0,prefix=None,reopen=False):
    """Claim committed pages only. A producer may be running in another process."""
    batch=Path(batch).resolve();owner=owner or str(uuid.uuid4());deadline=time.monotonic()+wait_seconds
    norm=prefix.strip('/').replace('\\','/') if prefix else None
    if reopen and not norm:
        raise ValueError('--reabrir requiere --prefijo.')
    while True:
        found=[];errors=[];reserved=0;blocked=0
        for file in sorted((batch/'paginas').rglob('completo.json')):
            page=file.parent;lease=page/'revision_en_curso.json'
            if norm:
                rel=page.relative_to(batch/'paginas').as_posix()
                if not (rel==norm or rel.startswith(norm+'/')):
                    continue
            try:
                record=json.loads(file.read_text(encoding='utf-8'))
                if not (page/'revision.json').exists():continue
                if not reopen and record.get('visually_reviewed'):continue
                if not reopen and record.get('review_blocked'):
                    blocked+=1;continue
                if lease.exists():
                    reserved+=1;continue
                record,project=load_page(page)
                token=str(uuid.uuid4())
                try:
                    with lease.open('x',encoding='utf-8') as stream:
                        json.dump(dict(owner=owner,token=token,created=time.time()),stream)
                except FileExistsError:continue
                try:
                    # Re-check after acquiring the lease; no partial snapshot.
                    _, project = load_page(page)
                    avisos = project.get('avisos_mascara')
                    if avisos is None:
                        with Image.open(page/'texto.png') as mascara:
                            avisos = avisos_mascara(np.asarray(mascara.convert('L')))
                    found.append(dict(page=str(page),token=token,avisos_mascara=avisos,project_sha256=sha(page/'revision.json'),
                                      raw=str(page/'raw.png'),text=str(page/'texto.png'),geometry=str(page/'geometria.png'),
                                      width=project['width'],height=project['height'],
                                      units=[dict(id=u['id'],kind=u['kind'],bbox=u['text_bbox'],selected=u['selected'],
                                                  possible_connected_balloon=bool(u.get('possible_connected_balloon')))
                                             for u in project['units']]))
                except Exception:
                    lease.unlink();raise
                if len(found)>=limit:break
            except (OSError,ValueError,KeyError) as error:
                errors.append(dict(page=str(page),error=str(error)))
        state={}
        try:state=json.loads((batch/'lote.json').read_text(encoding='utf-8'))
        except (OSError,ValueError):pass
        if state.get('status')=='running' and time.time()-state.get('updated',time.time())>900:
            return dict(status='producer_stale',pages=found,errors=errors,producer=state)
        if found:return dict(status='ready',pages=found,errors=errors,producer=state,reserved=reserved,blocked=blocked)
        if state.get('status') in ('complete','cancelled','failed','interrupted') or time.monotonic()>=deadline:
            status=('waiting_for_producer' if not state else 'waiting' if state.get('status')=='running'
                    else 'reviewing_elsewhere' if reserved else 'blocked' if blocked else 'idle')
            return dict(status=status,pages=[],errors=errors,producer=state,reserved=reserved,blocked=blocked)
        time.sleep(min(1.,max(0.,deadline-time.monotonic())))


def lease_check(page,token):
    lease=Path(page)/'revision_en_curso.json'
    state=json.loads(lease.read_text(encoding='utf-8'))
    if state['token']!=token:raise ValueError('La pagina pertenece a otra revision activa.')
    return lease


def verificar_integridad_cuadros(project):
    """Validate frame geometry and overlap rules before approval (shared with comprobar.py)."""
    from preparacion import polygon_mask
    w, h = project['width'], project['height']
    pending = []
    frames = []
    for unit in project['units']:
        if not unit['selected']:
            continue
        if unit.get('typeo_reconstruction_pending'):
            pending.append(unit['id'])
        points = unit.get('typeo_frame')
        if not points:
            continue
        if len(points) != 4:
            raise ValueError('El cuadro no es rectangular: ' + unit['id'])
        frame = polygon_mask(points, w, h)
        a, b, c, d = unit['typeo_bbox']
        if not np.all(frame[b:d, a:c]):
            raise ValueError('Parrafo fuera de su cuadro: ' + unit['id'])
        boundary = unit.get('typeo_polygon') or unit.get('balloon_polygon')
        if boundary and np.any((frame > 0) & (polygon_mask(boundary, w, h) == 0)):
            raise ValueError('Cuadro fuera de su propio globo: ' + unit['id'])
        frames.append((unit['id'], frame))
    for i, (name, frame) in enumerate(frames):
        for other, mask in frames[:i]:
            if np.any((frame > 0) & (mask > 0)) and name not in pending and other not in pending:
                raise ValueError(f'Cuadros solapados sin marca de revision: {other}, {name}')
    return pending


def _safe_stem(page, batch=None):
    page = Path(page).resolve()
    if batch is not None:
        rel = page.relative_to(Path(batch).resolve() / 'paginas').as_posix()
    else:
        rel = page.name
    return ''.join(ch if ch.isalnum() or ch in '-_.' else '_' for ch in rel)


def _limpieza_summary(rgb, labels, project):
    from limpieza_ps import avisos_tinta_residual, build_cleaning
    solid, generative = build_cleaning(rgb, labels, project)
    warnings = avisos_tinta_residual(rgb, project, solid, generative)
    confirmed = {u['id'] for u in project['units'] if u.get('genfill_confirmed') is True}
    genfill_units = [ident for ident, _, _ in generative]
    genfill_pending = [ident for ident in genfill_units if ident not in confirmed]
    solid_colors = [color for color, mask in solid.items() if mask.any()]
    info = {
        'tinta_residual': warnings,
        'genfill_units': genfill_units,
        'genfill_pending': genfill_pending,
        'solid_colors': solid_colors,
        'limpio_sin_alertas': not warnings and not genfill_pending,
    }
    return solid, generative, warnings, info


def _render_limpieza_image(rgb, solid, generative, warnings, output, *, max_width=None, max_side=None, crop=None, quality=85):
    canvas = rgb.copy()
    for color, mask in solid.items():
        if color in ('white', 'black'):
            canvas[mask] = 255 if color == 'white' else 0
        elif color.startswith('gray_'):
            canvas[mask] = int(color[5:], 16)
        else:
            canvas[mask] = [int(color[i:i+2], 16) for i in (4, 6, 8)]
    for _, mask, _ in generative:
        canvas[mask] = canvas[mask] * .45 + np.array([185, 100, 225]) * .55
    image = Image.fromarray(canvas)
    draw = ImageDraw.Draw(image)
    for warning in warnings:
        x, y, r, b = warning['bbox']
        draw.rectangle((x-2, y-2, r+2, b+2), outline='#ef6300', width=2)
    saved, _ = _save_view_image(image, output, max_width=max_width, max_side=max_side, crop=crop, quality=quality)
    return saved


def _compact_units(project):
    compact = []
    for u in project['units']:
        item = {
            'id': u['id'],
            'kind': u['kind'],
            'selected': u['selected'],
            'bbox': u['text_bbox'],
        }
        if u.get('balloon_type'):
            item['balloon_type'] = u['balloon_type']
        if u.get('fondo_globo'):
            item['fondo_globo'] = u['fondo_globo']
        if u.get('possible_connected_balloon'):
            item['possible_connected_balloon'] = True
        if u.get('source_text'):
            item['source_text'] = u['source_text']
        if u.get('auto_excluded_reason'):
            item['auto_excluded_reason'] = u['auto_excluded_reason']
        if u.get('role'):
            item['role'] = u['role']
        compact.append(item)
    return compact


def apply_correction(page,patch,token,*,validate_composition=False,keep_lease=False,view_dir=None,
                     max_side=1024,quality=82,view_crop=None):
    from preparacion import generous_box, corrected_mask, bounding
    page=Path(page);lease=lease_check(page,token)
    if keep_lease and patch.get('coverage_reviewed'):
        raise ValueError('--mantener-reserva solo se usa cuando coverage_reviewed es false.')
    record,project=load_page(page)
    if view_crop is not None:
        if view_dir is None or patch.get('coverage_reviewed'):
            raise ValueError('--recorte requiere --vista-dir y una corrección intermedia.')
        x0, y0, x1, y1 = view_crop
        if not (0 <= x0 < x1 <= project['width'] and 0 <= y0 < y1 <= project['height']):
            raise ValueError('Recorte fuera de la página.')
    if patch['base_sha256']!=sha(page/'revision.json') or patch['image_sha256']!=project['image_sha256']:
        raise ValueError('Correccion basada en una version diferente.')
    rgb=None;labels=None
    def _ensure_arrays():
        nonlocal rgb, labels
        if rgb is None or labels is None:
            rgb=np.asarray(Image.open(page/'raw.png').convert('RGB'))
            with np.load(page/'deteccion.npz',allow_pickle=False) as data:
                labels=data['labels']
    allowed={'kind','selected','text_bbox','text_polygon','balloon_polygon','placement_bbox',
             'source_text','translation','note','mask_edits','role','source_ids','balloon_type_override','fondo_manual',
             'typeo_rotation','connected_balloon_reviewed','genfill_confirmed','cleaning_override','text_color_override',
             'solid_residual_review','typeo_layout_override'}
    for change in patch['changes']:
        action=change['action'];ident=change.get('id')
        matches=[u for u in project['units'] if u['id']==ident]
        if action=='add':
            if matches:raise ValueError('Identificador duplicado.')
            unit=dict(id=ident,source_ids=[],kind='outside',selected=True,reviewed=False,
                      text_bbox=change['text_bbox'],text_polygon=None,balloon_polygon=None,
                      placement_bbox=generous_box(change['text_bbox'],project['width'],project['height']),
                      source_text='',translation=None)
            project['units'].append(unit)
        else:
            if len(matches)!=1:raise ValueError('Unidad inexistente o duplicada: '+str(ident))
            unit=matches[0]
        if action=='delete':
            project['excluded'].append(dict(id=unit['id'],reason=change['reason']))
            project['units'].remove(unit);continue
        if action=='split':
            children=change['children']
            if not children or any(not c.get('mask_edits') for c in children):
                raise ValueError('Cada separacion necesita sus deltas locales.')
            project['units'].remove(unit)
            for child in children:
                part=copy.deepcopy(unit);part.update({k:v for k,v in child.items() if k in allowed or k=='id'})
                part.update(source_text='',translation=None,reviewed=True)
                if 'genfill_confirmed' not in child:
                    part.pop('genfill_confirmed', None)
                part.pop('solid_residual_review', None)
                part.pop('typeo_layout_override', None)
                if unit.get('possible_connected_balloon'):
                    if not child.get('balloon_polygon') or not child.get('placement_bbox'):
                        raise ValueError('Cada intervención conectada necesita su contorno y su cuadro: '+part['id'])
                    part.update(shared_balloon=True,connected_balloon_reviewed=True)
                if 'text_bbox' not in child:
                    _ensure_arrays()
                    core_mask, _ = corrected_mask(rgb, labels, part, 0)
                    if core_mask.any():
                        part['text_bbox'] = bounding(core_mask)
                    else:
                        padded_mask, _ = corrected_mask(rgb, labels, part, project['padding'])
                        part['text_bbox'] = bounding(padded_mask) if padded_mask.any() else list(part['placement_bbox'])
                project['units'].append(part)
            continue
        if action not in ('add','update','approve'):raise ValueError('Accion de correccion desconocida.')
        if {'kind','mask_edits','source_ids','balloon_polygon','fondo_manual','cleaning_override'} & change.keys():
            unit.pop('genfill_confirmed', None)
            unit.pop('solid_residual_review', None)
        if {'kind','balloon_polygon','placement_bbox','balloon_type_override','typeo_rotation'} & change.keys():
            unit.pop('typeo_layout_override', None)
        if 'cleaning_override' in change and change['cleaning_override'] not in (None, 'genfill'):
            raise ValueError('La corrección de limpieza debe ser genfill o null.')
        unit.update({k:v for k,v in change.items() if k in allowed});unit['reviewed']=True
    ids=[u['id'] for u in project['units']]
    if len(ids)!=len(set(ids)) or any(not i.replace('_','').isalnum() for i in ids):raise ValueError('IDs invalidos.')
    project['coverage_reviewed']=bool(patch.get('coverage_reviewed'))
    project['reviewer']=patch.get('reviewer','assistant')
    if project['coverage_reviewed'] and any(not u.get('reviewed') for u in project['units'] if u['selected']):
        raise ValueError('No se puede cerrar la revision con unidades sin aprobar.')
    if project['coverage_reviewed']:
        for u in project['units']:
            if u['selected'] and u.get('possible_connected_balloon') and u.get('connected_balloon_reviewed') is not True:
                raise ValueError('Revisa los lóbulos y la lectura del globo conectado: '+u['id'])
            if u['selected'] and u.get('role') != 'editorial':
                if not all(isinstance(u.get(k), str) and u[k].strip() for k in ('source_text', 'translation')):
                    raise ValueError('Lectura RAW o traducción pendiente: ' + u['id'])
    _ensure_arrays()
    if project['coverage_reviewed']:
        from limpieza_ps import avisos_tinta_residual, build_cleaning, check_genfill_review
        solid, candidates = build_cleaning(rgb, labels, project)
        check_genfill_review(project, candidates)
        residuals = avisos_tinta_residual(rgb, project, solid, candidates)
        retained = patch.get('retained_ink', project.get('retained_ink', {}))
        if not isinstance(retained, dict) or any(
                not isinstance(reason, str) or not reason.strip() for reason in retained.values()):
            raise ValueError('retained_ink necesita el SHA de cada aviso y el motivo visible para conservarlo.')
        clean_residuals = patch.get('clean_residuals', [])
        if not isinstance(clean_residuals, list) or any(
                not isinstance(item, str) or not item.strip() for item in clean_residuals):
            raise ValueError('clean_residuals debe ser una lista de hashes sha256 no vacíos.')
        clean_set = set(clean_residuals)
        overlap = clean_set & set(retained.keys())
        if overlap:
            raise ValueError('Un aviso no puede estar en clean_residuals y retained_ink a la vez: ' + ', '.join(sorted(overlap)))
        if clean_set and residuals:
            by_id = {u['id']: u for u in project['units']}
            w, h = project['width'], project['height']
            matched = False
            for warning in residuals:
                if warning['sha256'] not in clean_set:
                    continue
                target = by_id.get(warning['unit'])
                if target is None:
                    continue
                x0, y0, x1, y1 = warning['bbox']
                xa, ya = max(0, x0 - 2), max(0, y0 - 2)
                xb, yb = min(w, x1 + 2), min(h, y1 + 2)
                tone = target.get('fondo_globo')
                if tone not in ('blanco', 'negro'):
                    tone = 'negro' if target.get('kind') == 'bubble_black' else 'blanco'
                edits = list(target.get('mask_edits') or [])
                edits.append({
                    'op': 'add_ink',
                    'polygon': [[xa, ya], [xb, ya], [xb, yb], [xa, yb]],
                    'polarity': 'dark' if tone == 'blanco' else 'light',
                    'threshold': 205,
                })
                target['mask_edits'] = edits
                target['reviewed'] = True
                matched = True
            if matched:
                solid, candidates = build_cleaning(rgb, labels, project)
                check_genfill_review(project, candidates)
                residuals = avisos_tinta_residual(rgb, project, solid, candidates)
        pending = [warning for warning in residuals if warning['sha256'] not in retained]
        if pending:
            boxes = ', '.join(f"{warning['unit']} {warning['bbox']}" for warning in pending[:6])
            raise ValueError(f'Tinta residual fuera del plan ({len(pending)}): {boxes}. Revisa la vista de limpieza.')
        project['retained_ink'] = {warning['sha256']: retained[warning['sha256']] for warning in residuals}
    with tempfile.TemporaryDirectory(prefix='.cambio_',dir=page) as folder:
        stage=Path(folder)
        render_masks(stage,project,rgb,labels)
        if project['coverage_reviewed']:
            pending_frames = verificar_integridad_cuadros(project)
            if pending_frames:
                raise ValueError('Corrige los cuadros pendientes antes de aprobar: ' + ', '.join(pending_frames))
        if project['coverage_reviewed'] and (validate_composition or patch.get('validate_composition')):
            from typeo_plan import compose_page, page_cache
            resolved_page = page.resolve()
            batch = next((parent.parent for parent in resolved_page.parents
                          if parent.name == 'paginas' and (parent.parent / 'lote.json').is_file()), None)
            cache_path = (page_cache(batch, resolved_page / 'revision.json')
                          if batch is not None else stage / 'composicion_cache.json')
            compose_page(project, resolved_page / project.get('raw', 'raw.png'), cache_path,
                         defer_fixed=(project.get('manga_profile') or {}).get('scale_after_cleaning', False))
        atomic_json(stage/'revision.json',project)
        changed=[]
        try:
            for name in ('texto.png','geometria.png','revision.json'):
                (page/name).replace(stage/(name+'.bak'));changed.append(name)
                (stage/name).replace(page/name)
            record.update(files=manifest(page),visually_reviewed=project['coverage_reviewed'],
                          needs_review=not project['coverage_reviewed'],
                          review_blocked=bool(patch.get('needs_human_review')),
                          review_version=record.get('review_version',0)+1)
            atomic_json(page/'completo.json',record)
        except BaseException:
            for name in reversed(changed):
                backup=stage/(name+'.bak')
                if backup.exists():backup.replace(page/name)
            raise
    if not keep_lease:
        lease.unlink()
    result = dict(reviewed=project['coverage_reviewed'],units=len(project['units']),
                  project_sha256=sha(page/'revision.json'))
    if keep_lease:
        result['token_vigente'] = True
    if view_dir is not None and not project['coverage_reviewed']:
        out_dir = Path(view_dir).resolve()
        if out_dir.is_relative_to(page.resolve()):
            raise ValueError('Guarda las vistas fuera de la carpeta de la página.')
        out_dir.mkdir(parents=True, exist_ok=True)
        resolved_page = page.resolve()
        batch = next((parent.parent for parent in resolved_page.parents
                      if parent.name == 'paginas' and (parent.parent / 'lote.json').is_file()), None)
        stem = _safe_stem(resolved_page, batch)
        ids_path = out_dir / f'{stem}_ids.jpg'
        result['ids_vista'] = preview(page, ids_path, max_side=max_side, quality=quality,
                                      show_ids=True, crop=view_crop)
        solid, generative, warnings, info = _limpieza_summary(rgb, labels, project)
        if not info['limpio_sin_alertas'] or info['genfill_units']:
            limp_path = out_dir / f'{stem}_limp.jpg'
            result['limpieza_vista'] = _render_limpieza_image(rgb, solid, generative, warnings, limp_path,
                                                              max_side=max_side, quality=quality, crop=view_crop)
        else:
            result['limpieza_vista'] = None
        result['limpieza'] = info
    return result


def _parse_crop(value):
    parts = [item.strip() for item in str(value).split(',')]
    if len(parts) != 4:
        raise ValueError('El recorte debe tener el formato x0,y0,x1,y1.')
    try:
        x0, y0, x1, y1 = (int(item) for item in parts)
    except ValueError as error:
        raise ValueError('Las coordenadas del recorte deben ser enteros.') from error
    if x0 >= x1 or y0 >= y1:
        raise ValueError('Recorte inválido: se requiere x0 < x1 y y0 < y1.')
    return [x0, y0, x1, y1]


def _save_view_image(image, output, *, max_width=None, max_side=None, crop=None, quality=85):
    if crop is not None:
        x0, y0, x1, y1 = crop
        if not (0 <= x0 < x1 <= image.width and 0 <= y0 < y1 <= image.height):
            raise ValueError(f'Recorte fuera de la imagen ({image.width}x{image.height}): {crop}')
        image = image.crop((x0, y0, x1, y1))
    scale = 1.0
    if max_width is not None:
        if max_width < 64:
            raise ValueError('--max-ancho debe ser al menos 64.')
        scale = min(scale, max_width / image.width)
    if max_side is not None:
        if max_side < 64:
            raise ValueError('--max-lado debe ser al menos 64.')
        scale = min(scale, max_side / max(image.width, image.height))
    if scale < 1.0:
        new_size = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
        image = image.resize(new_size, Image.Resampling.LANCZOS)
    out = Path(output)
    suffix = out.suffix.lower()
    if suffix in ('.jpg', '.jpeg'):
        if not 1 <= quality <= 100:
            raise ValueError('--calidad debe estar entre 1 y 100.')
        image.convert('RGB').save(out, format='JPEG', quality=quality, optimize=True)
    elif suffix == '.png':
        image.save(out, compress_level=1)
    else:
        image.save(out)
    return str(out.resolve()), image.size


def preview(page,output,*,max_width=None,max_side=None,crop=None,quality=85,show_ids=False):
    """Generate a disposable overlay on demand, never in the batch."""
    _,p=load_page(page);page=Path(page)
    rgb=np.asarray(Image.open(page/'raw.png').convert('RGB')).copy()
    mask=np.asarray(Image.open(page/'texto.png'))>0
    rgb[mask]=(rgb[mask]*.5+np.array([0,230,150])*.5).astype(np.uint8)
    image=Image.fromarray(rgb);draw=ImageDraw.Draw(image)
    font=None;font_size=0
    if show_ids:
        font_size=max(16,min(32,round(p['width']*.018)))
        arial=Path('C:/Windows/Fonts/arialbd.ttf')
        font=ImageFont.truetype(str(arial),font_size) if arial.exists() else ImageFont.load_default()
    for u in p['units']:
        if not u['selected']:continue
        for key,color in [('balloon_polygon','#8700d7'),('typeo_polygon','#00a6f5'),('typeo_frame','#00b8bc')]:
            points=u.get(key)
            if points:draw.line([tuple(v) for v in points+points[:1]],fill=color,width=3)
        if u.get('typeo_rotation'):
            a,b,c,d = u.get('typeo_bbox') or u['placement_bbox']
            x,y = (a+c)/2, (b+d)/2
            angle = radians(u['typeo_rotation'])
            radius = min(c-a,d-b)/2
            dx,dy = radius*cos(angle), radius*sin(angle)
            draw.line([(x-dx,y-dy),(x+dx,y+dy)],fill='#d65300',width=4)
        if show_ids:
            a,b,_,_ = u.get('typeo_bbox') or u['placement_bbox']
            label = u['id'].replace('texto_','#') if u['id'].startswith('texto_') else u['id']
            draw.text((a,max(0,b-font_size-2)),label,fill='#e60000',font=font,stroke_width=2,stroke_fill='white')
    saved,_=_save_view_image(image,output,max_width=max_width,max_side=max_side,crop=crop,quality=quality)
    return saved


def vista_raw(page, output, *, max_width=None, max_side=None, crop=None, quality=85):
    """Save a disposable lightweight copy of raw.png for visual inspection."""
    _, project = load_page(page)
    page = Path(page).resolve()
    out = Path(output).resolve()
    if out.is_relative_to(page) or out == Path(project['image']).resolve():
        raise ValueError('Guarda la vista RAW fuera de la página y sin sobrescribir el original.')
    with Image.open(page / 'raw.png') as src:
        image = src.convert('RGB')
    saved, size = _save_view_image(image, out, max_width=max_width, max_side=max_side, crop=crop, quality=quality)
    return {'vista': saved, 'width': size[0], 'height': size[1],
            'native_width': project['width'], 'native_height': project['height']}


def vista_limpieza(page, output, *, max_width=None, max_side=None, crop=None, quality=85):
    _, project = load_page(page)
    page = Path(page)
    rgb = np.asarray(Image.open(page / 'raw.png').convert('RGB'))
    with np.load(page / 'deteccion.npz', allow_pickle=False) as data:
        solid, generative, warnings, info = _limpieza_summary(rgb, data['labels'], project)
    saved = _render_limpieza_image(rgb, solid, generative, warnings, output,
                                   max_width=max_width, max_side=max_side, crop=crop, quality=quality)
    return dict(vista=saved, **info)


def _vista_anotada(rgb, project, output, *, max_side, quality):
    """Label the RAW in free space without tinting the letters or drawing over them."""
    image = Image.fromarray(rgb)
    draw = ImageDraw.Draw(image)
    width, height = image.size
    font_size = max(16, round(min(max(width, height), max_side) * .019))
    font_size = round(font_size * max(1, max(width, height) / max_side))
    arial = Path('C:/Windows/Fonts/arialbd.ttf')
    try:
        font = ImageFont.truetype(str(arial) if arial.exists() else 'DejaVuSans.ttf', font_size)
    except OSError:
        font = ImageFont.load_default()
    occupied = np.zeros((height, width), dtype=bool)
    for unit in project['units']:
        x0, y0, x1, y1 = unit['text_bbox']
        occupied[y0:y1, x0:x1] = True

    missing = []
    margin = max(2, font_size // 6)
    for unit in project['units']:
        if not unit['selected']:
            continue
        ident = unit['id'].removeprefix('texto_')
        tag = '#' + ident
        left, top, right, bottom = draw.textbbox((0, 0), tag, font=font)
        tag_width, tag_height = right - left + 2 * margin, bottom - top + 2 * margin
        x0, y0, x1, y1 = unit['text_bbox']
        candidates = (
            (x0, y0 - tag_height - margin), (x1 - tag_width, y0 - tag_height - margin),
            (x1 + margin, y0), (x0 - tag_width - margin, y0),
            (x0, y1 + margin), (x1 - tag_width, y1 + margin),
            (x1 + margin, y1 - tag_height), (x0 - tag_width - margin, y1 - tag_height),
        )
        available = []
        for x, y in dict.fromkeys(candidates):
            if 0 <= x <= width - tag_width and 0 <= y <= height - tag_height:
                region = np.s_[y:y + tag_height, x:x + tag_width]
                if not occupied[region].any():
                    available.append((np.mean(rgb[region] < 225), x, y))
        if not available:
            missing.append(unit['id'])
            continue
        _, x, y = min(available, key=lambda candidate: candidate[0])
        occupied[y:y + tag_height, x:x + tag_width] = True
        draw.rectangle((x, y, x + tag_width - 1, y + tag_height - 1),
                       fill='white', outline='#d13544')
        draw.text((x + margin - left, y + margin - top), tag, font=font, fill='#b31326')
    saved, _ = _save_view_image(image, output, max_side=max_side, quality=quality)
    return saved, missing


def _bundle_page(batch, entry, out_dir, idx, max_side, quality, single_view):
    page = Path(entry['page']).resolve()
    _, project = load_page(page)
    stem = f'{idx:02d}_' + _safe_stem(page, batch)
    with Image.open(page / 'raw.png') as src:
        rgb = np.asarray(src.convert('RGB'))
    with np.load(page / 'deteccion.npz', allow_pickle=False) as data:
        solid, generative, warnings, info = _limpieza_summary(rgb, data['labels'], project)
    limp_saved = None
    if warnings or generative:
        limp_saved = _render_limpieza_image(rgb, solid, generative, warnings,
                                            out_dir / f'{stem}_limp.jpg',
                                            max_side=max_side, quality=quality)
    item = {
        'page': str(page),
        'relative': page.relative_to((batch / 'paginas').resolve()).as_posix(),
        'token': entry['token'],
        'project_sha256': entry['project_sha256'],
        'image_sha256': project['image_sha256'],
        'width': project['width'],
        'height': project['height'],
        'limpieza_vista': limp_saved,
        'limpieza': info,
        'avisos_mascara': entry['avisos_mascara'],
        'units': _compact_units(project),
    }
    if single_view:
        item['lectura_vista'], item['ids_sin_etiqueta'] = _vista_anotada(
            rgb, project, out_dir / f'{stem}_lectura.jpg', max_side=max_side, quality=quality)
    else:
        item['raw_vista'], _ = _save_view_image(
            Image.fromarray(rgb), out_dir / f'{stem}_raw.jpg', max_side=max_side, quality=quality)
        item['ids_vista'] = preview(page, out_dir / f'{stem}_ids.jpg',
                                    max_side=max_side, quality=quality, show_ids=True)
    return item


def claim_bundle(batch, folder, *, limit=4, owner=None, wait_seconds=30, prefix=None, reopen=False,
                 max_side=1024, quality=82, single_view=False):
    """Claim a batch and render the requested views without leaving leases on failure."""
    if max_side < 64:
        raise ValueError('--max-lado debe ser al menos 64.')
    if not 1 <= quality <= 100:
        raise ValueError('--calidad debe estar entre 1 y 100.')
    batch = Path(batch).resolve()
    out_dir = Path(folder).resolve()
    paginas_dir = (batch / 'paginas').resolve()
    if out_dir.is_relative_to(paginas_dir):
        raise ValueError('La carpeta de vistas del paquete debe estar fuera de paginas/.')
    out_dir.mkdir(parents=True, exist_ok=True)
    result = next_pages(batch, limit=limit, owner=owner, wait_seconds=wait_seconds, prefix=prefix, reopen=reopen)
    entries = result['pages']
    try:
        bundled = [_bundle_page(batch, entry, out_dir, idx, max_side, quality, single_view)
                   for idx, entry in enumerate(entries, 1)]
    except BaseException:
        for entry in entries:
            try:
                lease_check(entry['page'], entry['token']).unlink()
            except (OSError, ValueError):
                continue
        raise
    result['pages'] = bundled
    if single_view:
        state = result['producer']
        result['producer'] = {key: state[key] for key in ('status', 'total', 'done', 'failed', 'errors')
                              if key in state}
    return result


def vista_solo_texto(page, output, unit_ids):
    """Write an independent reference for locating and translating selected text."""
    from preparacion import corrected_mask, polygon_mask

    page = Path(page)
    _, project = load_page(page)
    width, height = project['width'], project['height']
    units = {unit['id']: unit for unit in project['units']}
    unknown = set(unit_ids) - units.keys()
    if unknown:
        raise ValueError('Unidades inexistentes: ' + ', '.join(sorted(unknown)))
    rgb = np.asarray(Image.open(page / 'raw.png').convert('RGB'))
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    canvas = np.full((height, width), 255, dtype=np.uint8)
    canvases = []
    omitted = []
    with np.load(page / 'deteccion.npz', allow_pickle=False) as data:
        labels = data['labels']
        for ident in dict.fromkeys(unit_ids):
            unit = units[ident]
            contour = unit.get('balloon_polygon')
            tone = unit.get('fondo_globo')
            if not contour or tone not in ('blanco', 'negro'):
                omitted.append(ident)
                continue
            ink, _ = corrected_mask(rgb, labels, unit, 0)
            x, y, right, bottom = unit['text_bbox']
            box = np.s_[y:bottom, x:right]
            interior = cv2.erode(polygon_mask(contour, width, height), np.ones((5, 5), np.uint8))
            glyphs = (ink[box] > 0) & (interior[box] > 0)
            glyphs &= gray[box] < 175 if tone == 'blanco' else gray[box] > 180
            if not glyphs.any():
                omitted.append(ident)
                continue
            canvas[box][glyphs] = 0
            canvases.append({'id': ident, 'texto_bbox': unit['text_bbox'],
                             'lienzo_bbox': unit.get('typeo_bbox') or unit['placement_bbox']})
    output = Path(output).resolve()
    if output.suffix.lower() != '.png':
        raise ValueError('La vista de solo texto se guarda en un PNG auxiliar.')
    source = Path(project['image']).resolve()
    if output.parent in (source.parent, page.resolve()):
        raise ValueError('Guarda la vista de solo texto fuera de las carpetas de las imágenes originales.')
    try:
        with output.open('xb') as stream:
            Image.fromarray(canvas).save(stream, format='PNG')
    except FileExistsError as error:
        raise ValueError('La vista de solo texto requiere un archivo de salida nuevo.') from error
    return {'vista': str(output), 'lienzos': canvases, 'unidades_sin_aislar': omitted}


def unit_card(page,ident):
    """Bounded review context: no page-long contour arrays or detector sources."""
    from preparacion import polygon_mask,bounding
    _,p=load_page(page)
    matches=[u for u in p['units'] if u['id']==ident]
    if len(matches)!=1:raise ValueError('Unidad inexistente: '+ident)
    unit=matches[0]
    keys=('id','source_ids','selected','reviewed','kind','text_bbox','placement_bbox','typeo_bbox',
          'mask_edits','mask_changes','typeo_style','typeo_rotation','typeo_reconstruction_pending','typeo_collision_pending',
          'source_text','translation','role','note','auto_excluded_reason','balloon_type','balloon_type_label',
          'balloon_type_estimated','possible_connected_balloon','fondo_globo','fondo_manual','cleaning','cleaning_override','genfill_confirmed',
          'manga_typography','detected_text_color','text_color_override','glossary_matches')
    geometry={}
    for key in ('balloon_polygon','typeo_polygon','typeo_frame'):
        points=unit.get(key)
        if points:
            geometry[key]=dict(points=len(points),bbox=bounding(polygon_mask(points,p['width'],p['height'])))
    return dict(base_sha256=sha(Path(page)/'revision.json'),image_sha256=p['image_sha256'],
                width=p['width'],height=p['height'],unit={k:unit[k] for k in keys if k in unit},geometry=geometry)


def main():
    parser=argparse.ArgumentParser(description='Cola de revision visual nativa para la IA')
    sub=parser.add_subparsers(dest='command',required=True)
    nxt=sub.add_parser('siguiente');nxt.add_argument('lote',type=Path)
    nxt.add_argument('--limite',type=int,default=5);nxt.add_argument('--esperar',type=float,default=0)
    nxt.add_argument('--prefijo',default=None)
    nxt.add_argument('--reabrir',action='store_true')
    pkg=sub.add_parser('paquete');pkg.add_argument('lote',type=Path)
    pkg.add_argument('--carpeta',type=Path,required=True)
    pkg.add_argument('--limite',type=int,default=4);pkg.add_argument('--esperar',type=float,default=30)
    pkg.add_argument('--prefijo',default=None);pkg.add_argument('--reabrir',action='store_true')
    pkg.add_argument('--max-lado',type=int,default=1024);pkg.add_argument('--calidad',type=int,default=82)
    pkg.add_argument('--vista-unica',action='store_true',
                     help='Une lectura RAW e IDs en una vista anotada.')
    for command in ('aplicar','liberar'):
        p=sub.add_parser(command);p.add_argument('pagina',type=Path);p.add_argument('--token',required=True)
        if command=='aplicar':
            p.add_argument('correccion',type=Path)
            p.add_argument('--validar-composicion',action='store_true')
            p.add_argument('--mantener-reserva',action='store_true')
            p.add_argument('--vista-dir',type=Path,default=None)
            p.add_argument('--recorte',default=None,help='Recorta las vistas de una corrección intermedia.')
            p.add_argument('--max-lado',type=int,default=1024)
            p.add_argument('--calidad',type=int,default=82)
    p=sub.add_parser('vista');p.add_argument('pagina',type=Path);p.add_argument('salida',type=Path)
    modes=p.add_mutually_exclusive_group()
    modes.add_argument('--limpieza',action='store_true')
    modes.add_argument('--solo-texto',action='store_true')
    modes.add_argument('--raw',action='store_true')
    p.add_argument('--unidad',action='append',default=[])
    p.add_argument('--max-ancho',type=int,default=None)
    p.add_argument('--max-lado',type=int,default=None)
    p.add_argument('--calidad',type=int,default=85)
    p.add_argument('--recorte',default=None)
    p.add_argument('--ids',action='store_true')
    p=sub.add_parser('ficha');p.add_argument('pagina',type=Path);p.add_argument('id')
    p=sub.add_parser('perfil');p.add_argument('pagina',type=Path)
    args=parser.parse_args()
    if args.command=='vista':
        if args.unidad and not args.solo_texto:
            parser.error('--unidad se usa con --solo-texto.')
        if args.ids and (args.limpieza or args.raw or args.solo_texto):
            parser.error('--ids se usa solo en la vista superpuesta.')
        if args.solo_texto and (args.max_ancho is not None or args.max_lado is not None or args.recorte is not None):
            parser.error('--max-ancho, --max-lado y --recorte no se usan con --solo-texto.')
    if args.command=='siguiente':
        if not 1<=args.limite<=7 or not 0<=args.esperar<=30:parser.error('Limite 1-7; espera 0-30 segundos.')
        result=next_pages(args.lote,args.limite,wait_seconds=args.esperar,prefix=args.prefijo,reopen=args.reabrir)
    elif args.command=='paquete':
        if not 1<=args.limite<=7 or not 0<=args.esperar<=30:parser.error('Limite 1-7; espera 0-30 segundos.')
        try:
            result=claim_bundle(args.lote,args.carpeta,limit=args.limite,wait_seconds=args.esperar,
                                prefix=args.prefijo,reopen=args.reabrir,max_side=args.max_lado,
                                quality=args.calidad,single_view=args.vista_unica)
        except (ValueError, OSError) as error:
            parser.exit(1, f'Error: {error}\n')
    elif args.command=='aplicar':
        try:
            crop = _parse_crop(args.recorte) if args.recorte else None
            result=apply_correction(args.pagina,json.loads(args.correccion.read_text(encoding='utf-8-sig')),args.token,
                                    validate_composition=args.validar_composicion,keep_lease=args.mantener_reserva,
                                    view_dir=args.vista_dir,max_side=args.max_lado,quality=args.calidad,
                                    view_crop=crop)
        except (ValueError, OSError) as error:
            parser.exit(1, f'Error: {error}\n')
    elif args.command=='liberar':lease_check(args.pagina,args.token).unlink();result={'released':True}
    elif args.command=='ficha':result=unit_card(args.pagina,args.id)
    elif args.command=='perfil':result={'manga_profile':load_page(args.pagina)[1].get('manga_profile')}
    elif args.solo_texto:
        if not args.unidad:parser.error('--solo-texto requiere al menos una --unidad.')
        result=vista_solo_texto(args.pagina,args.salida,args.unidad)
    elif args.raw:
        crop=_parse_crop(args.recorte) if args.recorte else None
        result=vista_raw(args.pagina,args.salida,max_width=args.max_ancho,max_side=args.max_lado,crop=crop,quality=args.calidad)
    elif args.limpieza:
        crop=_parse_crop(args.recorte) if args.recorte else None
        result=vista_limpieza(args.pagina,args.salida,max_width=args.max_ancho,max_side=args.max_lado,crop=crop,quality=args.calidad)
    else:
        crop=_parse_crop(args.recorte) if args.recorte else None
        result={'preview':preview(args.pagina,args.salida,max_width=args.max_ancho,max_side=args.max_lado,crop=crop,quality=args.calidad,show_ids=args.ids)}
    print(json.dumps(result,ensure_ascii=True))


if __name__=='__main__':main()
