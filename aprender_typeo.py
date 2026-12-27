"""Compare completed, saved PSD edits with the measured original compositions."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
from statistics import median
import tempfile

from lotes import output_lock
from perfiles_manga import validate_profile
from revision_lote import atomic_json, sha
from typeo_previo import SYMBOL_FONT, fonts

ROOT = Path(__file__).resolve().parent


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def measurement_script(requests, output):
    token = hashlib.sha256(json.dumps(requests, sort_keys=True).encode()).hexdigest()
    payload = json.dumps(dict(pages=requests, output=str(output), token=token), ensure_ascii=True)
    script = json.dumps((ROOT / 'photoshop' / 'leer_correcciones.jsx').as_posix(), ensure_ascii=True)
    code = (f'$.global.TRADUTOTAL_LEARNING={payload};'
            f'try {{ $.evalFile(File({script})); }} '
            'finally { delete $.global.TRADUTOTAL_LEARNING; }')
    return token, code


def read_measurements(path, token):
    result = read_json(path)
    if result['token'] != token:
        raise ValueError('Las medidas corresponden a otra versión o selección de PSD.')
    return result['pages']


def _photoshop_progid():
    try:
        import winreg
    except ImportError:
        return 'Photoshop.Application'
    pattern = re.compile(r'^Photoshop\.Application(\.\d+)?$', re.IGNORECASE)
    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, '') as root:
            index = 0
            while True:
                try:
                    name = winreg.EnumKey(root, index)
                except OSError:
                    break
                index += 1
                if not pattern.match(name):
                    continue
                try:
                    clsid = winreg.QueryValue(root, f'{name}\\CLSID')
                    server = winreg.QueryValue(root, f'CLSID\\{clsid}\\LocalServer32')
                except OSError:
                    continue
                if 'photoshop 2025' in str(server).lower():
                    return name
    except OSError:
        pass
    return 'Photoshop.Application'


def measure_corrected(requests):
    try:
        import win32com.client
        from pywintypes import com_error
    except ImportError as error:
        raise ValueError('Usa --preparar-script para medir los PSD desde Photoshop.') from error

    with tempfile.TemporaryDirectory(prefix='tradutotal_typeo_') as temporary:
        output = Path(temporary) / 'medidas.json'
        token, code = measurement_script(requests, output)
        progid = _photoshop_progid()
        try:
            app = win32com.client.Dispatch(progid)
        except com_error as error:
            raise ValueError(f'Photoshop no está disponible vía COM ({progid}). Usa --preparar-script.') from error
        try:
            app.DoJavaScript(code)
        except com_error as error:
            raise ValueError(f'Error de Photoshop vía COM ({progid}): {error}. Usa --preparar-script si el problema persiste.') from error
        return read_measurements(output, token)


def consensus(samples):
    if len(samples) < 3 or len({page for page, _ in samples}) < 2:
        return None
    values = [value for _, value in samples]
    if isinstance(values[0], str):
        value, count = Counter(values).most_common(1)[0]
        return value if count == len(values) else None
    center = median(values)
    if all(abs(value-center) <= max(.5, center*.05) for value in values):
        return round(center, 2)
    return None


def compare(pages, originals, corrected):
    differences, observations = [], defaultdict(list)
    keys = ('contents', 'fonts', 'size_pt', 'leading_pt', 'horizontal_scale_pct', 'position',
            'bounds', 'box', 'effects', 'stroke', 'glow', 'vertical_scale_pct',
            'tracking', 'kerning', 'color', 'angle', 'orientation')
    for page, before, after in zip(pages, originals, corrected, strict=True):
        if any(before[attr] != after[attr] for attr in ('width', 'height', 'ppi')):
            differences.append(dict(
                page=page['relative_project'],
                resized=True,
                original_canvas=[before['width'], before['height'], before['ppi']],
                corrected_canvas=[after['width'], after['height'], after['ppi']],
            ))
            continue
        project = read_json(page['project'])
        reference_width = after['width']*project.get('spread', {}).get('page_width', project['width'])/project['width']
        units = {unit['id']: unit for unit in project['units']}
        for ident, original in before['units'].items():
            new = after['units'].get(ident)
            if new is None:
                differences.append(dict(page=page['relative_project'], unit=ident, missing=True))
                continue
            changes = {key: [original[key], new[key]] for key in keys
                       if key in original and key in new and original[key] != new[key]}
            if not changes:
                continue
            unit = units[ident]
            shape = unit.get('balloon_type')
            path = page['relative_project']
            reference = unit.get('typeo_bbox') or unit.get('placement_bbox')
            differences.append(dict(page=path, unit=ident, style=shape, changes=changes,
                                    kind=unit.get('kind'), role=unit.get('role'),
                                    source_text=unit.get('source_text'), planned_box=reference,
                                    planned_hyphenation=page.get('typeo_previo', {}).get(ident, {}).get('hyphenation')))
            if not shape or not new['box']:
                continue
            proposed = {}
            if 'fonts' in changes and len(new['fonts']) == 1:
                font = new['fonts'][0]
                allows_neets = unit['kind'] == 'outside' and unit['manga_typography'].get('allow_neets_text')
                if font.casefold() in fonts() and (font.casefold() != SYMBOL_FONT.casefold() or allows_neets):
                    proposed['font'] = font
            setting = unit['manga_typography'].get('fixed_size_pt')
            if 'size_pt' in changes and (not setting or type(setting) is bool):
                if not (unit.get('typeo_layout_override') or {}).get('size'):
                    proposed['size_at_2000_px'] = new['size_pt']*after['ppi']/72*2000/reference_width
            if new['leading_pt'] and original['leading_pt'] and (
                    abs(new['leading_pt']/new['size_pt']-original['leading_pt']/original['size_pt']) >= .02):
                proposed['leading_pct'] = new['leading_pt']/new['size_pt']*100
            for field in ('horizontal_scale_pct', 'vertical_scale_pct', 'tracking', 'kerning'):
                if field in changes and new[field] is not None:
                    if field != 'kerning' or new[field] in ('metrics', 'optical', 'manual'):
                        proposed[field] = new[field]
            if 'color' in changes and new['color'] and not unit.get('text_color_override'):
                proposed['color_hex'] = '#'+''.join(f'{value:02X}' for value in new['color'])
            stroke = new['stroke'] or {}
            if 'stroke' in changes and stroke.get('enabled') and stroke.get('size'):
                if unit['kind'] == 'outside':
                    proposed['outside_white_stroke_at_2000'] = stroke['size']*2000/after['width']
                elif stroke.get('color') in ([0, 0, 0], [255, 255, 255]):
                    proposed['stroke_tone'] = 'black' if stroke['color'][0] == 0 else 'white'
                    proposed['stroke_at_2000_px'] = stroke['size']*2000/reference_width
            glow = new['glow'] or {}
            if 'glow' in changes and glow.get('enabled') and glow.get('size') and glow.get('color') == [255, 255, 255]:
                proposed['glow_at_2000_px'] = glow['size']*2000/reference_width
            for key, value in proposed.items():
                observations[shape, key].append((path, value))
    proposals = defaultdict(dict)
    for (shape, field), samples in observations.items():
        value = consensus(samples)
        if value is not None:
            proposals[shape][field] = value
    for style in proposals.values():
        if 'stroke_at_2000_px' in style and 'stroke_tone' not in style:
            del style['stroke_at_2000_px']
        if 'stroke_tone' in style and 'stroke_at_2000_px' not in style:
            del style['stroke_tone']
    return differences, {shape: values for shape, values in proposals.items() if values}


def learn(session, *, apply=False, prepare_script=False, measurements=None):
    session = session.resolve()
    spec = read_json(session)
    plan = read_json(spec['type'])
    if not plan.get('composition_version'):
        raise ValueError('El plan es anterior al registro de composiciones automáticas.')
    pages, originals, requests, skipped, profiles = [], [], [], [], []
    for page in plan['pages']:
        if not page['typeo_previo']:
            continue
        baseline = Path(page['typeo_baseline'])
        psd = Path(page['final_psd'])
        if spec.get('output_override'):
            psd = Path(spec['output_override']) / psd.relative_to(spec['output'])
        if not baseline.is_file() or not psd.is_file():
            skipped.append(page['relative_project'])
            continue
        before = read_json(baseline)
        if before['psd'] != str(psd) or set(before['units']) != set(page['typeo_previo']):
            raise ValueError('La composición de referencia no coincide con ' + page['relative_project'])
        if sha(page['project']) != page['project_sha256']:
            raise ValueError('La revisión original del plan cambió: ' + page['relative_project'])
        project = read_json(page['project'])
        stored_profile = project.get('manga_profile') or {}
        profiles.append(stored_profile)
        pages.append(page)
        originals.append(before)
        requests.append(dict(psd=str(psd), baseline=str(baseline),
                             psd_mtime_ns=str(psd.stat().st_mtime_ns), baseline_hash=sha(baseline)))
    if not pages:
        raise ValueError('No se encontraron PSD finales con una referencia automática compatible.')
    if prepare_script:
        jsx_path = session.parent / 'Medir-Correcciones.jsx'
        _, code = measurement_script(requests, session.parent / 'medidas_typeo.json')
        jsx_path.write_text('#target photoshop\n'+code+'\n', encoding='utf-8')
        return jsx_path
    if measurements:
        token, _ = measurement_script(requests, measurements)
        measured = read_measurements(measurements, token)
    else:
        measured = measure_corrected(requests)
    differences, proposals = compare(pages, originals, measured)
    applied, conflicts = {}, []
    names = {profile.get('name') for profile in profiles}
    if apply and proposals:
        if len(names) != 1 or not next(iter(names)):
            raise ValueError('El aprendizaje de estilo necesita un solo perfil identificado.')
        name = next(iter(names))
        catalog_path = ROOT / 'perfiles_manga_local.json'
        with output_lock(ROOT):
            catalog = read_json(catalog_path)
            profile = next((p for p in catalog['profiles'] if p['name'] == name), None)
            if profile is None:
                raise ValueError('El perfil del lote ya no existe en el catálogo.')
            current = profile.setdefault('typeo_editorial', {})
            for shape, proposal in proposals.items():
                style = current.setdefault(shape, {})
                for key, value in proposal.items():
                    if style.get(key) == value:
                        continue
                    observed = [p.get('typeo_editorial', {}).get(shape, {}).get(key) for p in profiles]
                    if any(style.get(key) != old for old in observed):
                        conflicts.append(dict(style=shape, field=key, current=style.get(key), proposed=value))
                        continue
                    style[key] = value
                    applied.setdefault(shape, {})[key] = value
            if applied:
                validate_profile(profile)
                atomic_json(catalog_path, catalog)
    report = session.parent / 'aprendizaje_typeo.json'
    atomic_json(report, dict(profiles=sorted(filter(None, names)), differences=differences,
                            proposals=proposals, applied=applied, conflicts=conflicts, skipped=skipped))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('sesion', type=Path)
    parser.add_argument('--aplicar', action='store_true')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--preparar-script', action='store_true')
    mode.add_argument('--medidas', type=Path)
    args = parser.parse_args()
    try:
        print(learn(args.sesion, apply=args.aplicar, prepare_script=args.preparar_script, measurements=args.medidas))
    except (ValueError, OSError) as error:
        parser.exit(1, f'{error}\n')
