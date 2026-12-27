# TRADUTOTAL

Flujo completo de detección, revisión visual, traducción, limpieza y rotulación (typeo) editable de manga para Adobe Photoshop 2025.

Este repositorio incluye el código del motor, los scripts de Photoshop, el revisor para IA, los **16 perfiles de manga** (`perfiles_manga_local.json`) y todos sus glosarios y referencias visuales (`glosarios/`). Los lotes ya procesados (`trabajos/`) y los pesos binarios ONNX (`models/`, ~230 MB) están excluidos en `.gitignore` y se descargan siguiendo los pasos de abajo.

---

## Requisitos previos

- **Windows 10/11** con PowerShell 5.1 o superior.
- **Python 3.11 o superior** (durante la instalación marca **«Add python.exe to PATH»** y deja incluido **tcl/tk** si vas a usar la interfaz gráfica).
- **Git**.
- **Adobe Photoshop 2025** (necesario para ejecutar la limpieza, relleno generativo y typeo editable).
- *(Opcional pero recomendado)* GPU **NVIDIA** (CUDA) o **AMD/Intel** (DirectML) para acelerar la detección de páginas.

---

## Instalación paso a paso

### 1. Clonar el repositorio

```powershell
git clone https://github.com/Shadowslayer322/V4.git
cd V4
```

### 2. Instalar dependencias de Python

#### Opción A: Modo CPU (estándar)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

*(También se crea automáticamente al ejecutar `.\Iniciar-TRADUTOTAL.ps1` por primera vez.)*

#### Opción B: Modo GPU (recomendado para producción rápida en `.venv-gpu`)

- **GPU NVIDIA (CUDA — recomendado, ~2 s/pág. en RTX 4060):**

```powershell
python -m venv .venv-gpu
.\.venv-gpu\Scripts\python.exe -m pip install numpy Pillow fonttools opencv-python pyphen onnxruntime-gpu nvidia-cuda-runtime nvidia-cublas nvidia-cufft nvidia-cudnn-cu13
```

> **Importante:** no instales `onnxruntime` (CPU) junto con `onnxruntime-gpu` en el mismo entorno `.venv-gpu`.

- **GPU AMD / Intel (DirectML):**

```powershell
python -m venv .venv-gpu
.\.venv-gpu\Scripts\python.exe -m pip install numpy Pillow fonttools opencv-python pyphen onnxruntime-directml
```

*(Si una página se queda sin VRAM en GPU, `koharu_layout.py` hace fallback automático a CPU. También puedes forzar CPU con `TRADUTOTAL_CPU_ONLY=1`.)*

### 3. Descargar los modelos ONNX (obligatorio, ~230 MB en total)

Este único comando descarga los 7 archivos necesarios en `models/` y valida automáticamente su tamaño y SHA-256:

```powershell
python preparar_modelos.py --descargar
```

| Archivo en `models/` | Uso | Tamaño aprox. |
| --- | --- | --- |
| `manga-text-mask-shin3.onnx` | Máscara de texto | 29.4 MB |
| `ocr-ja-manga-v6-small.onnx` | OCR japonés | 20.2 MB |
| `ocr-ja-v6.dict.txt` | Diccionario OCR japonés | 73 KB |
| `ocr-latin-capikoma-1.onnx` | OCR latino | 9.6 MB |
| `ocr-latin-capikoma-1.dict.txt` | Diccionario OCR latino | < 1 KB |
| `ocr-lines-v5-mobile.onnx` | Detector de líneas OCR | 4.6 MB |
| `koharu-layout-highres.onnx` | Detección de globos (Koharu Layout HighRes) | 166.6 MB |

Si prefieres descargarlos manualmente, todas las URLs y hashes SHA-256 exactos están en [`modelos.json`](modelos.json). Como respaldo para Koharu:
- `https://huggingface.co/erdeneetemp/koharu-layout-highres-onnx/resolve/main/model.onnx` → guardar como `models\koharu-layout-highres.onnx`

*(Si ya tienes una instalación local de Capikoma, `preparar_modelos.py` también copia los pesos de OCR desde `%LOCALAPPDATA%\Capikoma\models`.)*

### 4. Configurar Adobe Photoshop 2025

1. **Acción de Relleno Generativo (GenFill):** en el panel **Acciones** de Photoshop, crea o carga el grupo **`MANGAIA`** con la acción **`RELLENO`** (también se acepta el alias `MangaAuto` → `GenFillAuto`). Si tu acción tiene otro nombre, indícalo al preparar el lote:

   ```powershell
   python preparar_final.py LOTE --grupo "MI_GRUPO" --accion "MI_ACCION"
   ```

2. **Fuentes tipográficas en Windows:** instala en Windows las fuentes que use el perfil de la serie que vas a trabajar (por ejemplo: `CCVictorySpeechLower`, `CCWildWordsInt`, `NeetsHandRegular`, `DKSnemand`, `CCTimSaleBrush`, `AstounderRoundBB`, etc.). Para listar exactamente las fuentes de cualquier perfil antes de abrir Photoshop:

   ```powershell
   @'
   import json, sys
   perfil = sys.argv[1]
   d = json.load(open('perfiles_manga_local.json', encoding='utf-8'))
   p = next(x for x in d['profiles'] if x['name'] == perfil)
   fonts = set()
   def walk(x):
       if isinstance(x, dict):
           for k, v in x.items():
               if 'font' in k.lower():
                   if isinstance(v, str) and v.strip():
                       fonts.add(v.strip())
                   elif isinstance(v, list):
                       fonts.update(i.strip() for i in v if isinstance(i, str) and i.strip())
               walk(v)
       elif isinstance(x, list):
           for i in x:
               walk(i)
   walk(p)
   print('\n'.join(sorted(fonts)))
   '@ | python - "MIKADONO"
   ```

### 5. Verificar que todo está listo

```powershell
python preparar_modelos.py
```

Debe mostrar `OK:` para los 7 modelos y terminar con:

```text
Todos los modelos (OCR, máscara de texto y Koharu) están listos.
```

*(Opcional: si instalas `pytest`, puedes comprobar el motor con `pytest -q`.)*

---

## Uso diario

### Abrir el editor visual

Ejecuta `.\Iniciar-TRADUTOTAL.ps1` y selecciona la serie en «Perfil de manga». Los modelos descargados y todos los perfiles de `perfiles_manga_local.json` quedan listos para usarse.

### Procesar un capítulo con la IA de la sesión

Abre TRADUTOTAL como carpeta de trabajo e indica a la IA la ruta RAW o el lote existente. Las guías completas están en:

- [`AGENTS.md`](AGENTS.md) — reglas comunes para Codex / GPT / Antigravity.
- [`GEMINI.md`](GEMINI.md) — arranque y comandos para Gemini / Antigravity.
- [`FLUJO_PROYECTO.md`](FLUJO_PROYECTO.md) — comandos de inicio, GPU, reanudación, revisión y lanzador.
- [`revisor/SKILL.md`](revisor/SKILL.md) — procedimiento de revisión visual por página.

El productor también puede iniciarse directamente desde PowerShell:

```powershell
.\Iniciar-TRADUTOTAL.ps1 -Entrada "D:\Manga\cap01" -Perfil "Silver Mountain"
```

O usando el entorno GPU:

```powershell
.\.venv-gpu\Scripts\python.exe -u procesar.py "D:\Manga\cap01" --perfil "Silver Mountain"
```

Cada página publicada en `trabajos` contiene la RAW, la máscara de texto, la geometría y el JSON con unidades estables. La misma combinación de carpeta y perfil reanuda el trabajo.

### Ejecutar el resultado en Photoshop

Tras completar la revisión visual de todas las páginas, el agente ejecuta:

```powershell
python preparar_final.py LOTE
```

y entrega el comando PowerShell para ejecutar `Ejecutar-Final.ps1` con su ruta absoluta.

- Los PSD terminados se guardan en `PSD finales` dentro del capítulo.
- El lanzador, los planes y las máscaras se guardan en `.trabajo/Photoshop`.
- Las revisiones posteriores usan una subcarpeta propia en `PSD finales` para conservar los PSD anteriores.
- Photoshop 2025 abre todas las RAW del capítulo antes de empezar la limpieza, procesa cada página en orden (limpieza, typeo editable y guardado) y precarga las traducciones y fuentes del lote al iniciar.
- Los corazones, estrellas y notas musicales usan `Neets Hand` solo en esos caracteres.
