import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from preparar_final import preparar


class FinalizacionChatTests(unittest.TestCase):
    def test_no_prepara_photoshop_mientras_hay_productor(self):
        with tempfile.TemporaryDirectory() as tmp:
            lote = Path(tmp)
            (lote / 'lote.json').write_text(json.dumps({'status':'running'}))
            with self.assertRaisesRegex(ValueError,'productor'):
                preparar(lote)
            self.assertFalse((lote / 'plan_photoshop.json').exists())

    def test_lote_vacio_no_entrega_lanzador(self):
        with tempfile.TemporaryDirectory() as tmp:
            lote = Path(tmp)
            (lote / 'lote.json').write_text(json.dumps({'status':'complete','total':1}))
            with self.assertRaisesRegex(ValueError,'Faltan'):
                preparar(lote)
