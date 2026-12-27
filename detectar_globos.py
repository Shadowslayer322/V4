"""Detect balloon proposals for existing masks without overwriting review work."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from ballons_adapter import detect_page_globes, layout_model, KOHARU_SHA256
from motor import load_image
from preparacion import corrected_mask, contour, bounding, sha


def detect_page(page):
    page = Path(page)
    file = page / 'proyecto_ps.json'
    project = json.loads(file.read_text(encoding='utf-8'))
    if sha(project['image']) != project['image_sha256']:
        raise ValueError('La imagen original ha cambiado: ' + str(page))
    rgb = load_image(project['image'])
    proposals = []
    masks = page / 'ballons_globos'
    masks.mkdir(exist_ok=True)
    preview = Image.fromarray(rgb)
    draw = ImageDraw.Draw(preview)
    for i, region in enumerate(detect_page_globes(rgb)):
        if region.label != 'globo':
            continue
        x0,y0,x1,y1 = region.box
        mask = np.zeros(rgb.shape[:2],np.uint8)
        mask[y0:y1,x0:x1] = region.mask * 255
        points = contour(mask)
        name = f'globo_{i:03}.png'
        # Project IDs are filenames elsewhere too, but validate before writing.
        if Path(name).name != name or '/' in name or '\\' in name:
            raise ValueError('Identificador de bloque no valido.')
        Image.fromarray(mask[y0:y1,x0:x1]).save(masks / name)
        proposals.append({'id': i, 'detected': True, 'confidence': region.score,
                          'balloon_polygon': points,
                          'mask': 'ballons_globos/' + name, 'offset': [x0,y0]})
        draw.line([tuple(p) for p in points + points[:1]], fill=(175, 0, 240), width=4)
    result = {'engine': 'Koharu Layout HighRes', 'model_sha256': KOHARU_SHA256,
              'project_sha256': sha(file), 'image_sha256': project['image_sha256'],
              'proposals': proposals, 'detected': sum(p['detected'] for p in proposals)}
    (page / 'ballons_propuestas.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    preview.save(page / 'ballons_revision.jpg', quality=85)
    return result


def detect_batch(folder, progress=None):
    layout_model()
    folder = Path(folder)
    pages = ([folder / 'proyecto_ps.json'] if (folder / 'proyecto_ps.json').exists()
             else sorted(folder.rglob('proyecto_ps.json')))
    if not pages:
        raise ValueError('No hay proyectos de lienzos en esta carpeta.')
    total = 0
    previews = []
    for i, file in enumerate(pages, 1):
        result = detect_page(file.parent)
        total += result['detected']
        from html import escape
        relative = file.parent.relative_to(folder).as_posix()
        previews.append('<article><h2>' + escape(file.parent.name) +
                        f' ({result["detected"]} globos)</h2><img loading="lazy" src="' +
                        escape(relative + '/ballons_revision.jpg') + '"></article>')
        if progress:
            progress(f'BallonsTranslator {i}/{len(pages)}: {result["detected"]} globos')
    (folder / 'revision_ballons.html').write_text(
        '<!doctype html><meta charset="utf-8"><title>Globos BallonsTranslator</title>'
        '<style>body{font:16px sans-serif;background:#eee}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(360px,1fr));gap:16px}img{width:100%}article{background:white;padding:12px}</style>'
        '<h1>Globos detectados por BallonsTranslator</h1><p>Contornos morados: propuestas; las correcciones existentes se conservan.</p><main>' +
        ''.join(previews) + '</main>', encoding='utf-8')
    return {'pages': len(pages), 'detected': total}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Detectar globos sobre lienzos existentes con BallonsTranslator')
    parser.add_argument('carpeta', type=Path)
    args = parser.parse_args()
    print(json.dumps(detect_batch(args.carpeta, print)))
