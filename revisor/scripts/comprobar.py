"""Comprueba integridad del paquete nativo tras revisión visual IA, sin otorgar aprobación."""
import argparse
import json
from pathlib import Path
import sys

DEFAULT_PROYECTO = Path(__file__).resolve().parents[2]

parser = argparse.ArgumentParser()
parser.add_argument("--proyecto", type=Path, default=DEFAULT_PROYECTO)
parser.add_argument("--pagina", type=Path, required=True)
parser.add_argument("--composicion", action="store_true",
                    help="Comprueba fuente, renglones y medidas con la traducción ya guardada.")
args = parser.parse_args()

sys.path.insert(0, str(args.proyecto.resolve()))
from revision_lote import load_page, verificar_integridad_cuadros

record, project = load_page(args.pagina)
w, h = project["width"], project["height"]
pending = verificar_integridad_cuadros(project)

if args.composicion:
    from typeo_plan import compose_page, page_cache

    page = args.pagina.resolve()
    batch = next((parent.parent for parent in page.parents
                  if parent.name == 'paginas' and (parent.parent / 'lote.json').is_file()), None)
    if batch is None:
        raise ValueError('No se encontró el lote de la página.')
    if pending:
        raise ValueError('Corrige los cuadros pendientes antes de componer.')
    if any(not unit.get('translation') for unit in project['units']
           if unit['selected'] and unit.get('role') != 'editorial'):
        raise ValueError('Guarda todas las traducciones antes de calcular la composición.')
    compose_page(project, page / project.get('raw', 'raw.png'), page_cache(batch, page / 'revision.json'),
                 defer_fixed=(project.get('manga_profile') or {}).get('scale_after_cleaning', False))


print(
    json.dumps(
        dict(
            integrity=True,
            width=w,
            height=h,
            units=len(project["units"]),
            visually_reviewed=record.get("visually_reviewed", False),
            typeo_pending=pending,
            visual_approval_not_automatic=True,
        ),
        ensure_ascii=False,
    )
)
