"""Copy or download and verify all ONNX models (OCR, text mask, and Koharu layout)."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import urllib.request

ROOT = Path(__file__).resolve().parent


def valid(path, model):
    return (path.is_file() and path.stat().st_size == model['bytes']
            and hashlib.sha256(path.read_bytes()).hexdigest() == model['sha256'])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--descargar', action='store_true', help='Descargar modelos faltantes desde el catálogo original')
    parser.add_argument('--origen', type=Path, default=Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'Capikoma' / 'models')
    args = parser.parse_args()
    destination = ROOT / 'models'
    destination.mkdir(exist_ok=True)
    missing = []
    for model in json.loads((ROOT / 'modelos.json').read_text(encoding='utf-8')):
        target = destination / model['file']
        if valid(target, model):
            print(f"OK: {target.name}")
            continue
        source = args.origen / model['file']
        if valid(source, model):
            shutil.copy2(source, target)
        elif args.descargar:
            part = target.with_suffix(target.suffix + '.part')
            print(f"Descargando {target.name}...")
            request = urllib.request.Request(model['url'], headers={'User-Agent': 'TRADUTOTAL/1.0'})
            with urllib.request.urlopen(request, timeout=300) as response, part.open('wb') as out:
                shutil.copyfileobj(response, out)
            if not valid(part, model):
                raise RuntimeError(f'El tamaño o SHA-256 no coincide: {part.name}')
            part.replace(target)
        else:
            missing.append(target.name)
            continue
        print(f'Verificado: {target.name}')
    if missing:
        raise SystemExit('Faltan: ' + ', '.join(missing) + '. Ejecuta: python preparar_modelos.py --descargar')
    print('Todos los modelos (OCR, máscara de texto y Koharu) están listos.')


if __name__ == '__main__':
    main()
