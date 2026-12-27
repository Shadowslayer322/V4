"""Preparar limpieza y rotulado de una revisión completa para Photoshop 2025."""
import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
import shutil

from PIL import Image

from limpieza_ps import prepare_cleaning
from lotes import output_lock
from preparacion import export_plan
from revision_lote import atomic_json, load_page, sha
from typeo_plan import compose_page, page_cache

ROOT = Path(__file__).resolve().parent


def firma_limpieza(plan):
    return (
        plan['action_set'], plan['action'],
        {p['page']: (p['source'], p['width'], p['height'],
                     {color: sha(path) for color, path in p['solid'].items()},
                     [(g['unit'], g['feather'], sha(g['mask'])) for g in p['generative']])
         for p in plan['pages']},
    )


def reutilizar_limpieza(lote, sesion, limpia):
    sesion = Path(sesion).resolve()
    if not sesion.is_relative_to(lote / '.trabajo' / 'Photoshop'):
        raise ValueError('La sesión de limpieza debe pertenecer al mismo lote.')
    anterior = json.loads(sesion.read_bytes())
    if not anterior.get('scale_after_cleaning'):
        raise ValueError('La sesión anterior no tiene una etapa de limpieza independiente.')
    plan_limpio, plan_typeo = Path(anterior['clean']), Path(anterior['type'])
    if firma_limpieza(json.loads(plan_limpio.read_bytes())) != firma_limpieza(limpia):
        raise ValueError('Las máscaras o el plan de limpieza cambiaron.')
    clave = anterior.get('clean_resume_key') or (sha(plan_limpio) + sha(plan_typeo)).upper()
    paginas = {}
    for pagina in json.loads(plan_typeo.read_bytes())['pages']:
        comprobante = Path(pagina['clean_receipt'])
        if not Path(pagina['clean_psd']).is_file() or not comprobante.is_file() or (
                comprobante.read_text(encoding='utf-8-sig').strip().upper() != clave.upper()):
            raise ValueError('Limpieza anterior pendiente: ' + pagina['relative_project'])
        paginas[pagina['relative_project']] = pagina
    return clave, paginas


def preparar_logo(project, profile, assets):
    units = [unit for unit in project['units'] if unit['selected']
             and unit.get('balloon_type_override') == 'logo_portada']
    if not units:
        return None
    if any(unit.get('role') != 'editorial' for unit in units):
        raise ValueError('Marca el título original como editorial para limpiarlo y colocar el logo.')
    source = profile.get('cover_logo')
    if not source:
        raise ValueError('El perfil no tiene un logo de portada configurado.')
    path = (ROOT / source).resolve()
    if not path.is_relative_to(ROOT) or path.suffix.lower() != '.png' or not path.is_file():
        raise ValueError('Falta el PNG del logo en el proyecto: ' + source)
    if path not in assets:
        data = path.read_bytes()
        with Image.open(BytesIO(data)) as image:
            if image.format != 'PNG' or image.convert('RGBA').getchannel('A').getextrema() != (0, 255):
                raise ValueError('El logo requiere un PNG con fondo transparente: ' + source)
        assets[path] = (hashlib.sha256(data).hexdigest(), data)
    boxes = [unit['placement_bbox'] for unit in units]
    return dict(asset=assets[path][0], box=[min(b[0] for b in boxes), min(b[1] for b in boxes),
                                            max(b[2] for b in boxes), max(b[3] for b in boxes)])


def preparar(lote, grupo=None, accion=None, sesion_limpia=None, niveles_pretypeo=None):
    lote = Path(lote).resolve()
    if not (lote / 'lote.json').is_file():
        raise ValueError('Falta el estado del productor.')
    with output_lock(lote):
        estado = json.loads((lote / 'lote.json').read_bytes())
        if estado.get('status') != 'complete' or estado.get('failed'):
            raise ValueError('El productor sigue activo o hay páginas pendientes.')
        plan = export_plan(lote)
        if not plan['ready'] or not plan['translation_complete']:
            raise ValueError('Faltan revisiones, traducciones o cuadros de typeo.')
        configuracion = lote / 'plan_limpieza.json'
        previa = json.loads(configuracion.read_bytes()) if configuracion.is_file() else {}
        grupo = grupo or previa.get('action_set', 'MANGAIA')
        accion = accion or previa.get('action', 'RELLENO')
        fingerprint = hashlib.sha256(json.dumps([str(lote), grupo, accion]).encode())
        for name in ('preparar_final.py', 'typeo_previo.py', 'typeo_plan.py', 'typeo_geometria.py', 'limpieza_ps.py', 'fondo_globo.py', 'preparacion.py',
                     'Ejecutar-Final.ps1', 'photoshop/importar_areas.jsx', 'photoshop/componer_typeo.jsxinc',
                     'photoshop/limpiar_lienzos.jsx', 'photoshop/leer_json.jsxinc',
                     'photoshop/ejecutar_lote.jsx', 'photoshop/medir_typeo.jsxinc'):
            fingerprint.update(sha(ROOT / name).encode())
        split_workflows = set()
        logos = {}
        for page in plan['pages']:
            path = Path(page['project'])
            record, project = load_page(path.parent)
            if record.get('review_blocked') or not record.get('visually_reviewed'):
                raise ValueError('Revisión pendiente: ' + str(path.parent))
            fingerprint.update(page['relative_project'].encode())
            page['project_sha256'] = sha(path)
            fingerprint.update(page['project_sha256'].encode())
            profile = project.get('manga_profile') or {}
            split_workflows.add(profile.get('scale_after_cleaning', False))
            logo = preparar_logo(project, profile, logos)
            if logo:
                page['cover_logo'] = logo
                fingerprint.update(json.dumps(logo).encode())
            try:
                prepared = compose_page(project, path.parent / project.get('raw', 'raw.png'),
                                        page_cache(lote, path),
                                        defer_fixed=profile.get('scale_after_cleaning', False))
            except ValueError as error:
                raise ValueError(f'{page["relative_project"]} / {error}') from error
            page['typeo_previo'] = prepared
            fingerprint.update(json.dumps(prepared, sort_keys=True).encode())
        if len(split_workflows) != 1:
            raise ValueError('El lote combina páginas con flujos de Photoshop distintos.')
        scale_after_cleaning = split_workflows.pop()
        if niveles_pretypeo is not None:
            if not scale_after_cleaning or not .10 <= niveles_pretypeo <= 9.99:
                raise ValueError('Los niveles previos al typeo requieren escalado y gamma entre 0.10 y 9.99.')
            fingerprint.update(str(niveles_pretypeo).encode())
        if sesion_limpia:
            if not scale_after_cleaning:
                raise ValueError('El lote no tiene etapa de limpieza independiente.')
            fingerprint.update(str(Path(sesion_limpia).resolve()).encode())
            fingerprint.update(sha(sesion_limpia).encode())
        version = fingerprint.hexdigest()[:16]
        interno = lote / '.trabajo' / 'Photoshop'
        destino = interno / version
        clean_path, clean = prepare_cleaning(lote, destino, grupo, accion, single_psd=True)
        for digest, data in logos.values():
            (destino / f'logo-{digest}.png').write_bytes(data)
        clave_limpieza, paginas_limpias = reutilizar_limpieza(lote, sesion_limpia, clean) if sesion_limpia else (None, {})
        clean_pages = {Path(p['page']) for p in clean['pages']}
        salida = lote / 'PSD finales'
        reserva = interno / 'salida_principal.json'
        if reserva.is_file():
            version_principal = json.loads(reserva.read_bytes())['version']
        elif salida.is_dir() and any(salida.iterdir()):
            version_principal = None
        else:
            atomic_json(reserva, {'version': version})
            version_principal = version
        finales = salida if version == version_principal else salida / version
        baseline_dir = destino / 'typeo_automatico'
        baseline_dir.mkdir(exist_ok=True)
        for page in plan['pages']:
            signature = hashlib.sha256(page['relative_project'].encode()).hexdigest()
            page['typeo_baseline'] = str(baseline_dir / (signature + '.json'))
            if page.get('cover_logo'):
                logo = page['cover_logo']
                logo['file'] = str(destino / f"logo-{logo.pop('asset')}.png")
            relative = Path(page['project']).parent.relative_to(lote / 'paginas')
            if relative not in clean_pages:
                raise ValueError('Falta la limpieza de ' + str(relative))
            out = finales / relative.parent / (relative.name + '.psd')
            out.parent.mkdir(parents=True, exist_ok=True)
            page['final_psd'] = str(out)
            if scale_after_cleaning:
                if clave_limpieza:
                    anterior = paginas_limpias[page['relative_project']]
                    clean_psd, receipt = anterior['clean_psd'], anterior['clean_receipt']
                else:
                    clean_psd = lote / 'PSD limpios' / version / relative.parent / out.name
                    clean_psd.parent.mkdir(parents=True, exist_ok=True)
                    receipt = destino / 'limpieza_completa' / relative.parent / (relative.name + '.txt')
                    receipt.parent.mkdir(parents=True, exist_ok=True)
                page.update(clean_psd=str(clean_psd), clean_receipt=str(receipt),
                            scaled_stem=(relative.parent / relative.name).as_posix())
        plan['composition_version'] = 1
        type_path = destino / 'plan_typeo.json'
        atomic_json(type_path, plan)
        atomic_json(destino / 'sesion.json', dict(clean=str(clean_path), type=str(type_path),
                    output=str(finales), scripts=str(ROOT / 'photoshop'),
                    scale_after_cleaning=scale_after_cleaning, clean_resume_key=clave_limpieza,
                    pre_typeo_gamma=niveles_pretypeo))
        runner = destino / 'Ejecutar-Final.ps1'
        shutil.copyfile(ROOT / runner.name, runner)
        return runner


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('lote', type=Path)
    parser.add_argument('--grupo')
    parser.add_argument('--accion')
    parser.add_argument('--reutilizar-limpieza', type=Path, metavar='SESION_JSON')
    parser.add_argument('--niveles-pretypeo', type=float, metavar='GAMMA')
    args = parser.parse_args()
    print(preparar(args.lote, args.grupo, args.accion, args.reutilizar_limpieza, args.niveles_pretypeo))
