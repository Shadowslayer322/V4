# Contrato de Revisión Nativa y Retroalimentación OCR

Trabajar con el perfil `revision-nativa-v1` generado por `capikoma-ocr-local` (`lotes.py` / `puente_ocr_local.py`).
El lote contiene `lote.json` y `paginas/`. Cada página publicada contiene cinco archivos útiles y un marcador `completo.json`:

| Archivo | Uso |
| --- | --- |
| `raw.png` | RAW decodificada sin redimensionar. Inmutable. |
| `texto.png` | Máscara final de texto: blanco seleccionado, negro fuera. Página completa. |
| `geometria.png` | Página completa RGB: R globos; G reconstrucciones; B cuadros. |
| `deteccion.npz` | Labels originales de Capikoma, matriz completa `(alto, ancho)`. Inmutable. |
| `revision.json` | Unidades, deltas, coordenadas originales, hashes, lectura `source_text`, traducción `translation` y geometrías. |
| `completo.json` | Publicación atomizada, integridad, reanudación y estado de revisión. No editar a mano. |

## Claves de unidad y parche
- Claves principales: `id`, `source_ids`, `selected`, `reviewed`, `kind` (`bubble_white` | `bubble_black` | `outside`), `text_bbox`, `mask_edits`, `balloon_polygon`, `placement_bbox`, `typeo_polygon`, `typeo_frame`, `typeo_bbox`, `typeo_style.stroke`, `typeo_reconstruction_pending`, `source_text`, `translation`, `balloon_type_override`.
- Todos los puntos son `[x, y]` en píxeles originales; `bbox [x0, y0, x1, y1]` tiene extremo derecho/inferior exclusivo.
- El margen por defecto (`padding`) es `3` px; no duplicarlo manualmente.
- Conservar y ampliar los `mask_edits` previos al actualizar una unidad:
  - `remove`: resta tinta/artefacto incorrecto dentro de `polygon`.
  - `add_ink`: agrega tinta oscura (`"polarity": "dark", "threshold": 165`) o clara (`"polarity": "light"`).
  - `add_exact`: trazo delimitado expresamente (nunca una caja entera).
  - `keep_inside`: conserva solo los píxeles originales dentro del polígono.
- Acciones válidas en `revision_lote.py aplicar`: `approve`, `update`, `delete` (con `reason`), `add` (con `text_bbox` y `mask_edits`), `split` (con `children` cada uno con ID único y `mask_edits` propio).

Ejemplo mínimo de parche:
```json
{
  "base_sha256": "SHA256_DE_revision.json",
  "image_sha256": "image_sha256_DEL_PROYECTO",
  "coverage_reviewed": true,
  "reviewer": "assistant-visual",
  "changes": [
    {
      "action": "update",
      "id": "texto_0001",
      "source_text": "テキスト",
      "translation": "Texto corregido",
      "mask_edits": [
        {"op": "remove", "polygon": [[10,20],[20,20],[20,40],[10,40]]}
      ]
    },
    {"action": "approve", "id": "texto_0002"}
  ]
}
```

## Comandos del flujo
Desde `C:\Users\USER\.gemini\antigravity\scratch\manga_auto_ps\capikoma-ocr-local`:
```powershell
python revision_lote.py siguiente <LOTE> --limite 5 --esperar 30
python revision_lote.py vista <PAGINA> <VISTA_TEMP.png>
python revision_lote.py ficha <PAGINA> <ID>
python revision_lote.py aplicar <PAGINA> <PARCHE.json> --token <TOKEN>
python revision_lote.py liberar <PAGINA> --token <TOKEN>
```
Comprobador de integridad tras aplicar parches (desde la raíz de `manga_auto_ps`):
```powershell
python skills\ocr-local-revisor\scripts\comprobar.py --pagina <PAGINA>
```

## Retroalimentación de errores OCR
Cada error real detectado en la salida del OCR local debe quedar registrado con:
```powershell
python skills\ocr-local-revisor\scripts\registrar_error_ocr.py `
  --categoria <CATEGORIA> --serie "<SERIE>" --pagina "<CAP/STEM>" `
  --unidad "<ID>" --bbox "[x0,y0,x1,y1]" `
  --ocr-local "<TEXTO_O_TIPO_DETECTADO>" --correccion-ia "<CORRECCION_REAL>" `
  --causa-probable "<CAUSA>" --regla-correccion "<REGLA>" --mejora-codigo "<MEJORA>" --accion-parche "<ACCION>"
```
Los registros se guardan en `references/errores_ocr.jsonl` y se consolidan en `references/retroalimentacion.md`.

## Puente a MANGAIA2 / Photoshop 2025
Desde `C:\Users\USER\.gemini\antigravity\scratch\manga_auto_ps`:
```powershell
python puente_ocr_local.py ejecutar --entrada "<RAW>" --salida "<LOTE>" --idioma ja
python puente_ocr_local.py exportar-mangaia --lote "<LOTE>" --salida "<SALIDA_SERIE>"
```
Esto genera `<SALIDA_SERIE>\<cap>\trabajo\*_data.json`, `masks/` y `*_preview.png` listos para `Ejecutar-Photoshop.ps1` (incluyendo `-Escalar` cuando el alto sea `< 2000 px`).
