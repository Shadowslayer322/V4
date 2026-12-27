"""Resumable, bounded-memory batches of text masks. No network or background services."""
from pathlib import Path
from contextlib import contextmanager, nullcontext
import argparse
import hashlib
import json
import os
import shutil
import sys
import threading
import time
import uuid

import numpy as np
from PIL import Image, ImageOps

from motor import Engine, ROOT, export_result, load_image, selection_mask

EXTENSIONS = {'.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tif', '.tiff'}
BATCH_VERSION = 1


def page_edges(path):
    try:
        with Image.open(path) as image:
            image = ImageOps.exif_transpose(image)
            width, height = image.size
            if width >= height:
                return None
            depth = max(1, round(width * .0085))
            edges = [
                np.asarray(image.crop((x, 0, x + depth, height)).convert('L')
                           .resize((1, 410), Image.Resampling.BOX), dtype=float).ravel() / 255
                for x in (0, width - depth)
            ]
            return width, height, edges
    except (OSError, ValueError):
        # An unreadable input is reported by the ordinary per-page processing step.
        return None


def plan_pages(files, right_to_left):
    """Join neighboring portrait halves only when artwork continues across the binding."""
    edges = {file: page_edges(file) for file in files}
    candidates = {}
    for index, (first, second) in enumerate(zip(files, files[1:])):
        a, b = edges[first], edges[second]
        if first.parent != second.parent or a is None or b is None or a[:2] != b[:2]:
            continue
        inside_a = a[2][0 if right_to_left else 1]
        inside_b = b[2][1 if right_to_left else 0]
        if min(inside_a.std(), inside_b.std()) < .10:
            continue
        overlap = np.mean((inside_a < .8) & (inside_b < .8))
        soft_overlap = np.mean((inside_a < .92) & (inside_b < .92))
        agreement = np.corrcoef(inside_a, inside_b)[0, 1]
        mae = float(np.mean(abs(inside_a - inside_b)))
        standard_spread = overlap >= .26 and agreement >= .57 and mae <= .24
        bright_spread = overlap >= .09 and soft_overlap >= .25 and agreement >= .57 and mae <= .09
        if standard_spread or bright_spread:
            candidates[index] = agreement - .5 * mae
    joined = set()
    for index in sorted(candidates, key=candidates.get, reverse=True):
        if index - 1 not in joined and index + 1 not in joined:
            joined.add(index)
    return [(file, files[i + 1] if i in joined else None)
            for i, file in enumerate(files) if i - 1 not in joined]


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def inside(path, parent):
    return Path(path).resolve().is_relative_to(Path(parent).resolve())


def remove_temporary(path, output):
    resolved = Path(path).resolve()
    if resolved == Path(output).resolve() or not inside(resolved, Path(output) / '.trabajo'):
        raise ValueError('Ruta temporal fuera del destino permitido')
    if resolved.exists():
        shutil.rmtree(resolved)


@contextmanager
def output_lock(output):
    """OS lock releases after crashes. Never unlink a lock another process may use."""
    path = Path(output) / '.lote.lock'
    with path.open('a+b') as stream:
        stream.seek(0, 2)
        if not stream.tell():
            stream.write(b'0')
            stream.flush()
        stream.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise RuntimeError('Ya hay un lote trabajando en esa carpeta de salida.') from error
        try:
            yield
        finally:
            stream.seek(0)
            if os.name == 'nt':
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream, fcntl.LOCK_UN)


def page_signature(source, relative, config, partner=None):
    signature = {'version': BATCH_VERSION, 'source': str(source.resolve()), 'relative': relative.as_posix(),
                 'sha256': digest(source), 'config': config}
    if partner is not None:
        signature['spread'] = [str(source), str(partner)]
        signature['sha256'] = hashlib.sha256((signature['sha256'] + digest(partner)).encode()).hexdigest()
    return signature


def completed(target, signature):
    try:
        record = json.loads((target / 'completo.json').read_text(encoding='utf-8'))
        previous = record['signature']
        # Human/AI visual corrections on this exact source outrank later detector/code changes.
        reviewed_same_source = (record.get('visually_reviewed') and previous['source'] == signature['source']
                                and previous['sha256'] == signature['sha256'])
        if (previous != signature and not reviewed_same_source) or not record['files']:
            return False
        for file in record['files']:
            path = target / file['path']
            if not inside(path, target) or not path.is_file() or digest(path) != file['sha256']:
                return False
        return True
    except (OSError, ValueError, KeyError, TypeError):
        return False


def export_canvases(target, rgb, labels, regions, padding):
    """Compact masks with exact page offsets, rather than a full-page PNG per text."""
    folder = target / 'lienzos'
    folder.mkdir()
    h, w = labels.shape
    entries = []
    for region in regions:
        if not region['selected']:
            continue
        x0, y0, x1, y1 = region['bbox']
        box = [max(0, x0 - padding), max(0, y0 - padding), min(w, x1 + padding), min(h, y1 + padding)]
        a, b, c, d = box
        # Work only inside this crop; no page-sized allocation per text.
        local_labels = labels[b:d, a:c]
        local_region = dict(region, bbox=[x0 - a, y0 - b, x1 - a, y1 - b])
        mask = selection_mask(local_labels, [local_region], padding)
        filename = f"texto_{region['id']:04}.png"
        Image.fromarray(mask).save(folder / filename)
        entries.append({'id': region['id'], 'mask': f'lienzos/{filename}', 'bbox': box,
                        'text_bbox': region['bbox'], 'offset': [a, b], 'text': region.get('text', ''),
                        'needs_review': True})
    (target / 'lienzos.json').write_text(json.dumps({'width': w, 'height': h, 'padding': padding,
          'mask_white': 'texto seleccionado', 'canvases': entries}, ensure_ascii=False, indent=2), encoding='utf-8')
    return len(entries)


def commit_page(stage, target, output):
    target.parent.mkdir(parents=True, exist_ok=True)
    backup = Path(output) / '.trabajo' / ('anterior_' + uuid.uuid4().hex)
    had_previous = target.exists()
    if had_previous:
        target.rename(backup)
    try:
        stage.rename(target)
    except BaseException:
        if had_previous:
            backup.rename(target)
        raise
    if had_previous:
        remove_temporary(backup, output)


def run_batch(source, output, *, recursive=True, ocr=False, lang='ja', padding=3,
              threshold=.5, giant=False, individual=True, review=True, force=False,
              cancel=None, progress=lambda event: None, engine=None, prepare_ps=True, minimal=True, manga_profile=None):
    source, output = Path(source).resolve(), Path(output).resolve()
    if not source.is_dir():
        raise ValueError('La carpeta de entrada no existe.')
    if output == source or inside(source, output):
        raise ValueError('La salida no puede ser la entrada ni una carpeta que la contenga.')
    if not 0 <= padding <= 32 or not .1 <= threshold <= .9:
        raise ValueError('Margen: 0 a 32 px. Umbral: 0.1 a 0.9.')
    output.mkdir(parents=True, exist_ok=True)
    (output / '.trabajo').mkdir(exist_ok=True)
    cancel = cancel or threading.Event()
    engine = engine or Engine()
    # Cache configuration includes code and model bytes: changed models cannot silently reuse old output.
    model_names = ['manga-text-mask-shin3.onnx']
    if ocr:
        model_names += ['ocr-lines-v5-mobile.onnx'] + (['ocr-ja-manga-v6-small.onnx', 'ocr-ja-v6.dict.txt'] if lang == 'ja'
                        else ['ocr-latin-capikoma-1.onnx', 'ocr-latin-capikoma-1.dict.txt'])
    config = {'ocr': ocr, 'language': lang, 'padding': padding, 'threshold': threshold,
              'giant': giant, 'individual': individual, 'review': review,
              'motor': digest(ROOT / 'motor.py'), 'batch': digest(Path(__file__)),
              'minimal': minimal, 'review_export': digest(ROOT / 'revision_lote.py'),
              'prepare_ps': prepare_ps, 'geometry': digest(ROOT / 'preparacion.py'),
              'fondo_globo': digest(ROOT / 'fondo_globo.py'),
              'capikoma_cuerpos': digest(ROOT / 'globos_capikoma.py'),
              'ballons': digest(ROOT / 'ballons_adapter.py'),
              'koharu': digest(ROOT / 'koharu_layout.py'),
              'typeo_geometry': digest(ROOT / 'typeo_geometria.py'),
              'koharu_model': digest(ROOT / 'models/koharu-layout-highres.onnx') if prepare_ps else None,
              'models': {name: digest(engine.models / name) for name in model_names}}
    if manga_profile:
        from perfiles_manga import validate_profile
        manga_profile = validate_profile(manga_profile)
        config['manga_profile'] = hashlib.sha256(json.dumps(manga_profile, sort_keys=True).encode()).hexdigest()
        config['profile_logic'] = digest(ROOT / 'perfiles_manga.py')
    iterator = source.rglob('*') if recursive else source.iterdir()
    files = sorted((p for p in iterator if p.is_file() and p.suffix.lower() in EXTENSIONS
                    and not inside(p, output)), key=lambda p: p.relative_to(source).as_posix().casefold())
    planned = plan_pages(files, right_to_left=lang == 'ja')
    spreads = {first.relative_to(source).as_posix(): second.relative_to(source).as_posix()
               for first, second in planned if second is not None}
    summary = {'input': str(source), 'output': str(output), 'total': len(planned), 'done': 0,
               'source_pages': len(files), 'spreads': spreads,
               'skipped': 0, 'failed': 0, 'canvases': 0, 'cancelled': False, 'errors': []}
    started = time.monotonic()
    from revision_lote import atomic_json
    log_context = lambda: nullcontext(None) if minimal else (output / 'registro.jsonl').open('a', encoding='utf-8')
    with output_lock(output), log_context() as log:
        old_state = output / ('lote.json' if minimal else 'resumen.json')
        if old_state.exists() and json.loads(old_state.read_bytes()).get('spreads', {}) != spreads:
            raise ValueError('Cambió la unión de páginas dobles. Usa una salida nueva para conservar la revisión anterior.')
        if minimal: atomic_json(output / 'lote.json', dict(summary,status='running',updated=time.time()))
        for index, (file, partner) in enumerate(planned, 1):
            if cancel.is_set():
                summary['cancelled'] = True
                break
            relative = file.relative_to(source)
            # Keep the extension in the directory name: 001.jpg and 001.png never collide.
            target = output / 'paginas' / relative
            if not inside(target, output):
                raise ValueError('Una ruta de salida escapa de la carpeta elegida.')
            stage = output / '.trabajo' / uuid.uuid4().hex
            event = {'index': index, 'total': len(planned), 'page': relative.as_posix()}
            progress(dict(event, status='processing', message='Preparando página'))
            if minimal: atomic_json(output / 'lote.json',dict(summary,status='running',page=relative.as_posix(),updated=time.time()))
            try:
                signature = page_signature(file, relative, config, partner)
                if minimal and (target / 'revision_en_curso.json').exists():
                    summary['skipped'] += 1
                    event.update(status='reviewing')
                elif not force and completed(target, signature):
                    summary['skipped'] += 1
                    event.update(status='skipped')
                else:
                    checkpoint = target / 'completo.json'
                    if not force and checkpoint.exists():
                        old = json.loads(checkpoint.read_text(encoding='utf-8'))
                        if (old.get('visually_reviewed') and old['signature']['sha256'] == signature['sha256']):
                            raise RuntimeError('Salida revisada modificada o incompleta. Reconstruye desde proyecto_ps.json; '
                                               'no se reemplazan sus correcciones automáticamente.')
                    stage.mkdir()
                    rgb = load_image(file)
                    spread = None
                    if partner is not None:
                        spread = {'sources': [str(file), str(partner)], 'page_width': rgb.shape[1]}
                        other = load_image(partner)
                        rgb = np.concatenate((other, rgb) if lang == 'ja' else (rgb, other), axis=1)
                        del other
                    _, labels, regions = engine.detect(rgb, threshold, giant,
                        lambda message: progress(dict(event, status='processing', message=message)))
                    if cancel.is_set():
                        summary['cancelled'] = True
                        break
                    from preparacion import build_units
                    units = build_units(rgb, labels, regions,
                        lambda message: progress(dict(event, status='processing', message=message)),
                        manga_profile=manga_profile)
                    if ocr:
                        reads = engine.read(rgb, [r for r in regions if r['selected']], lang,
                            lambda message: progress(dict(event, status='processing', message=message)))
                        updates = {r['id']: r for r in reads}
                        regions = [updates.get(r['id'], r) for r in regions]
                    by_id = {r['id']: r for r in regions}
                    for unit in units:
                        sids = [sid for sid in unit['source_ids'] if sid in by_id]
                        if len(sids) == 1:
                            unit['source_text'] = by_id[sids[0]].get('text', '')
                        elif len(sids) > 1:
                            ordered = sorted(
                                sids,
                                key=(lambda sid: (-by_id[sid]['bbox'][0], by_id[sid]['bbox'][1]))
                                if lang == 'ja'
                                else (lambda sid: (by_id[sid]['bbox'][1], by_id[sid]['bbox'][0])),
                            )
                            unit['source_text'] = ' '.join(
                                str(by_id[sid].get('text', '')).strip()
                                for sid in ordered
                                if str(by_id[sid].get('text', '')).strip()
                            )
                        else:
                            unit['source_text'] = ''
                    if minimal:
                        from revision_lote import create_page
                        project = create_page(stage,file,rgb,labels,units,padding,spread=spread)
                        amount = sum(u['selected'] for u in project['units'])
                    else:
                        raw_input = file
                        if spread:
                            raw_input = stage / 'raw_doble.png'
                            Image.fromarray(rgb).save(raw_input)
                        export_result(stage, raw_input.name if spread else raw_input,
                                      rgb, labels, regions, padding, review=review)
                        amount = export_canvases(stage, rgb, labels, regions, padding) if individual else 0
                        if prepare_ps:
                            from preparacion import prepare_page
                            project = prepare_page(stage, units=units, spread=spread)
                            amount = sum(u['selected'] for u in project['units'])
                        if spread:
                            for name in ('textos.json', 'proyecto_ps.json'):
                                record_path = stage / name
                                if record_path.exists():
                                    payload = json.loads(record_path.read_bytes())
                                    payload['image'] = str(target / raw_input.name)
                                    atomic_json(record_path, payload)
                    record = {'signature': signature, 'canvases': amount,
                              'needs_review': True if minimal else not any(r['selected'] for r in regions),
                              'files': [{'path': p.relative_to(stage).as_posix(), 'sha256': digest(p)}
                                        for p in stage.rglob('*') if p.is_file()]}
                    (stage / 'completo.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
                    if minimal and (target / 'revision_en_curso.json').exists():
                        raise RuntimeError('Pagina en revision: se conserva la version que esta revisando la IA.')
                    commit_page(stage, target, output)
                    summary['done'] += 1
                    summary['canvases'] += amount
                    event.update(status='done', canvases=amount, empty=not any(r['selected'] for r in regions))
                    del rgb, labels, regions, _
            except Exception as error:
                summary['failed'] += 1
                event.update(status='failed', error=str(error))
                summary['errors'].append(dict(page=relative.as_posix(),error=str(error)))
            finally:
                rgb = labels = regions = _ = None
                if stage.exists():
                    remove_temporary(stage, output)
            if log:
                log.write(json.dumps(dict(event, timestamp=time.time()), ensure_ascii=False) + '\n')
                log.flush()
            if minimal: atomic_json(output / 'lote.json',dict(summary,status='running',updated=time.time()))
            elapsed = time.monotonic() - started
            event.update(elapsed_seconds=round(elapsed, 1), remaining_pages=len(planned) - index)
            progress(event)
        summary['elapsed_seconds'] = round(time.monotonic() - started, 2)
        if minimal:
            status = 'cancelled' if summary['cancelled'] else 'failed' if summary['failed'] else 'complete'
            atomic_json(output / 'lote.json',dict(summary,status=status,updated=time.time()))
        else:
            temporary = output / 'resumen.json.tmp'
            temporary.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
            temporary.replace(output / 'resumen.json')
    if prepare_ps and not minimal:
        from preparacion import export_plan
        export_plan(output)
    return summary


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    parser = argparse.ArgumentParser(description='Lienzos masivos de texto con reanudación automática')
    parser.add_argument('entrada', type=Path)
    parser.add_argument('--salida', type=Path, required=True)
    parser.add_argument('--ocr', action='store_true', help='Leer texto además de crear máscaras (más lento)')
    parser.add_argument('--idioma', choices=['ja', 'en', 'es'])
    parser.add_argument('--margen', type=int, default=3)
    parser.add_argument('--umbral', type=float, default=.5)
    parser.add_argument('--gigantes', action='store_true')
    parser.add_argument('--sin-subcarpetas', action='store_true')
    parser.add_argument('--sin-individuales', action='store_true')
    parser.add_argument('--sin-revision', action='store_true')
    parser.add_argument('--rehacer', action='store_true')
    parser.add_argument('--completo', action='store_true',help='Exportacion anterior para Photoshop; por defecto solo revision nativa')
    parser.add_argument('--perfil-manga', type=Path)
    args = parser.parse_args()
    cancel = threading.Event()
    import signal
    signal.signal(signal.SIGINT, lambda *_: cancel.set())
    def progress(event):
        if event['status'] != 'processing':
            print(f"[{event['index']}/{event['total']}] {event['status']}: {event['page']} "
                  + event.get('error', ''), flush=True)
    from perfiles_manga import load_profile
    profile = load_profile(args.perfil_manga) if args.perfil_manga else None
    language = args.idioma or (profile or {}).get('language', 'ja')
    result = run_batch(args.entrada, args.salida, recursive=not args.sin_subcarpetas,
          ocr=args.ocr, lang=language, padding=args.margen, threshold=args.umbral,
          giant=args.gigantes, individual=not args.sin_individuales, review=not args.sin_revision,
          force=args.rehacer, cancel=cancel, progress=progress, minimal=not args.completo, manga_profile=profile)
    print(json.dumps(result, ensure_ascii=True, indent=2))
    raise SystemExit(130 if result['cancelled'] else 2 if result['failed'] else 0)


if __name__ == '__main__':
    main()
