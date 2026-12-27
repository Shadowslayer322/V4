from pathlib import Path
import argparse
import hashlib
import logging

from lotes import run_batch
from motor import ort_providers
from perfiles_manga import load_catalog

ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description="Procesar RAW en TRADUTOTAL")
parser.add_argument("entrada", type=Path)
parser.add_argument("--perfil", required=True)
parser.add_argument("--salida", type=Path)
parser.add_argument("--ocr", action="store_true", help="Leer las propuestas de texto para la revisión.")
args = parser.parse_args()
catalogo, _ = load_catalog(ROOT / "perfiles_manga_local.json")
if args.perfil not in catalogo:
    parser.error("Perfiles disponibles: " + ", ".join(catalogo))
perfil = catalogo[args.perfil]
raw = args.entrada.resolve()
clave = hashlib.sha256((str(raw).casefold() + "|" + args.perfil).encode()).hexdigest()[:10]
salida = args.salida or ROOT / "trabajos" / (raw.name + "_" + clave)
print("Cola de revisión:", salida.resolve(), flush=True)
logging.basicConfig(level=logging.INFO, format="ONNX %(message)s")
print("Orden de proveedores ONNX:", ", ".join(ort_providers()), flush=True)
resumen = run_batch(raw, salida, manga_profile=perfil, lang=perfil["language"], ocr=args.ocr,
                    progress=lambda e: print(e["status"], e["page"], e.get("error",""), flush=True))
raise SystemExit(2 if resumen["failed"] or resumen["cancelled"] else 0)
