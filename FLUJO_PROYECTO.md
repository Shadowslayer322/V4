# Ejecutar el flujo de TRADUTOTAL desde una IA

Usa una terminal PowerShell en la raíz de TRADUTOTAL y un visor de imágenes con acceso local. La entrada es una carpeta RAW o un lote existente. El resultado es un comando PowerShell que apunta al `Ejecutar-Final.ps1` generado para ese lote.

## 1. Identificar la entrada y el perfil

Resuelve la ruta que dio el usuario. Si contiene `lote.json`, úsala como `$lote` y toma `$raw` de su campo `input`. Si es una carpeta RAW, úsala como `$raw`. Para localizar un lote existente, compara la ruta RAW con el campo `input` de los `lote.json` directamente bajo `trabajos`. Si el usuario señaló un lote, conserva esa salida.

Lista los nombres e idiomas del catálogo y asigna a `$perfil` el `name` exacto de la serie. En un lote existente puedes confirmar el perfil con `manga_profile.name` del `revision.json` de una página publicada. Lee una vez el glosario de esa serie si existe. Pide aclaración solo cuando la ruta sea inaccesible, la serie siga siendo ambigua o falte un perfil aplicable.

```powershell
$catalogo = Get-Content -LiteralPath 'perfiles_manga_local.json' -Raw -Encoding UTF8 | ConvertFrom-Json
$catalogo.profiles | Select-Object name, language
```

## 2. Iniciar o reanudar el productor

Para un lote nuevo, inicia el productor en una sesión de terminal que pueda seguir corriendo en paralelo con la revisión. Conserva esa sesión, su salida y su código de retorno. Asigna a `$lote` la ruta absoluta que el proceso imprime como «Cola de revisión».

```powershell
python -u procesar.py "$raw" --perfil "$perfil"
```

El productor lista el orden de preferencia de ONNX al arrancar. Al cargar cada modelo de texto, globos u OCR, imprime los proveedores efectivos de esa sesión. Prueba CUDA, DirectML y CPU en ese orden según la instalación. Puedes forzar CPU con `TRADUTOTAL_CPU_ONLY=1` o indicar un orden con `TRADUTOTAL_ORT_PROVIDERS`.

Para habilitar GPU en Windows con las dependencias de TRADUTOTAL ya instaladas en el Python base, prepara `.venv-gpu` y úsalo para iniciar el productor:

- **En GPUs NVIDIA (ej. RTX 4060):** usa `onnxruntime-gpu` (`CUDAExecutionProvider`) junto con los paquetes CUDA/cuDNN correspondientes (para `onnxruntime-gpu 1.32.x`: `nvidia-cuda-runtime`, `nvidia-cublas`, `nvidia-cufft`, `nvidia-cudnn-cu13`). Es mucho más rápido y estable que DirectML (`~2 s/pág.` en RTX 4060).
- **En otras GPUs (AMD/Intel):** usa `onnxruntime-directml` (`DmlExecutionProvider`).

```powershell
python -m venv --system-site-packages .venv-gpu
# NVIDIA (recomendado):
.\.venv-gpu\Scripts\python.exe -m pip install onnxruntime-gpu nvidia-cuda-runtime nvidia-cublas nvidia-cufft nvidia-cudnn-cu13
# AMD/Intel:
# .\.venv-gpu\Scripts\python.exe -m pip install onnxruntime-directml
.\.venv-gpu\Scripts\python.exe -u procesar.py "$raw" --perfil "$perfil"
```

Comprueba que las líneas de los modelos cargados incluyan `CUDAExecutionProvider` (o `DmlExecutionProvider`). `motor.py` configura `enable_mem_pattern=False`, `arena_extend_strategy='kSameAsRequested'`, `cudnn_conv_algo_search='HEURISTIC'` y `use_tf32='1'` para GPUs de 8 GB, y `koharu_layout.py` hace **fallback automático a CPU** si una página falla en GPU por falta de VRAM. La configuración de ONNX afecta a la preparación de páginas; Photoshop ejecuta su propio flujo de limpieza y typeo.

Para un lote existente, lee su estado. Si el productor está activo, consume la cola. Si terminó con `status=complete` y `failed=0`, pasa a revisar las páginas pendientes. Si se interrumpió o falló, consulta `errors`, corrige la causa si corresponde y vuelve a ejecutar el productor con la misma salida.

```powershell
$estado = Get-Content -LiteralPath (Join-Path $lote 'lote.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$estado | Select-Object status, page, total, done, skipped, failed, errors
$raw = $estado.input
# Ejecuta esta línea solo al reanudar un productor detenido.
python -u procesar.py "$raw" --perfil "$perfil" --salida "$lote"
```

Si `running` quedó guardado después de una desconexión y desconoces si el proceso vive, comprueba el bloqueo real del lote. `activo` indica que debes seguir consumiendo la cola. `libre` permite reanudar si el registro sigue incompleto.

```powershell
@'
import sys
from pathlib import Path
from lotes import output_lock

try:
    with output_lock(Path(sys.argv[1])):
        print('libre')
except RuntimeError:
    print('activo')
'@ | python - "$lote"
```

## 3. Consumir la cola y revisar (modo paquete / ahorro de tokens)

```powershell
$paquete = python revision_lote.py paquete "$lote" --carpeta $revision.FullName --limite 4 --esperar 30 --vista-unica | ConvertFrom-Json
```

1. Conserva `$paquete.pages` en PowerShell y consulta solo los campos que necesitas. Si la cola está vacía y el productor sigue activo, vuelve a esperar. Si el productor falló, consulta `$paquete.producer.errors`.
2. Sigue la [revisión por página](revisor/SKILL.md). Abre `lectura_vista` una vez y `limpieza_vista` cuando exista. Localiza `ids_sin_etiqueta` por su caja o con `vista --ids --recorte`. Para cambios intermedios, usa `--mantener-reserva --vista-dir $revision.FullName` y agrega `--recorte` si el cambio es local. `aplicar --validar-composicion` valida integridad y composición en una llamada.
3. Usa el mismo revisor para las tandas del capítulo. Si el usuario pide paralelizar, asigna páginas exclusivas y contexto breve por revisor. Para reabrir una aprobada usa `revision_lote.py siguiente "$lote" --limite 1 --prefijo "$paginaRelativa" --reabrir`. En una interrupción, libera solo tus reservas vigentes.

## 4. Verificar y generar el lanzador

**Apenas termine la revisión total**, realiza este control una vez para entregar el lanzador cuanto antes y dejar que Photoshop trabaje en paralelo. Si hay pendientes, imprime sus carpetas y vuelve a la fase correspondiente. La salida del productor y el estado del lote permiten distinguir una detección incompleta de una revisión pendiente.

```powershell
$estado = Get-Content -LiteralPath (Join-Path $lote 'lote.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$paginas = Join-Path $lote 'paginas'
$registros = @(Get-ChildItem -LiteralPath $paginas -Recurse -File -Filter 'completo.json')
$reservas = @(Get-ChildItem -LiteralPath $paginas -Recurse -File -Filter 'revision_en_curso.json')
$pendientes = @($registros | Where-Object {
    $registro = Get-Content -LiteralPath $_.FullName -Raw -Encoding UTF8 | ConvertFrom-Json
    $registro.visually_reviewed -ne $true -or $registro.review_blocked -eq $true
})
if ($estado.status -ne 'complete' -or $estado.failed -ne 0 -or $estado.total -lt 1 -or
    $registros.Count -ne $estado.total -or $pendientes.Count -or $reservas.Count) {
    $estado | Select-Object status, total, done, skipped, failed, errors
    $pendientes.DirectoryName
    $reservas.DirectoryName
    throw 'El lote tiene producción, revisiones o reservas pendientes.'
}
$lanzador = python preparar_final.py "$lote"
if ($LASTEXITCODE -ne 0 -or !(Test-Path -LiteralPath "$lanzador" -PathType Leaf)) {
    throw 'La preparación no generó un lanzador válido. Revisa la salida anterior.'
}
$rutaFinal = (Resolve-Path -LiteralPath $lanzador).Path
"& '" + $rutaFinal.Replace("'", "''") + "'"
```

Entrega el comando que imprime el bloque **de inmediato** al usuario para que Photoshop empiece a trabajar. Enseguida, **en paralelo mientras corre Photoshop**, aplica el [cierre de glosario por serie](AGENTS.md#glosario-por-serie) y termina cualquier otra tarea de documentación pendiente. Si `preparar_final.py` falla, resuelve el error que indica y repite la preparación. El lanzador y sus planes quedan en `.trabajo/Photoshop`; los PSD terminados quedan en `PSD finales` del lote con sus subcarpetas por capítulo. El usuario decide cuándo ejecutar Photoshop.

### Mejoras del motor y reglas por manga

Incorpora las mejoras al motor compartido por defecto. Las ayudas para identificar los tipos de globo propios de una serie, sus tipografías, su glosario y las reglas que guían su traducción se guardan en el perfil de ese manga.

### Perfiles con escalado entre limpieza y typeo

Configura `scale_after_cleaning: true` en el perfil de la serie. Durante la revisión, confirma la clase visual de los globos en `balloon_type_override` y ajusta el mapa de fuentes del perfil según las clases observadas en la RAW. Termina la revisión y prepara el lanzador con `preparar_final.py` como en los demás lotes.

```powershell
& $rutaFinal -Etapa Limpieza
```

Photoshop guarda los PSD de limpieza en `PSD limpios` bajo la versión del plan. Escala copias de esos PSD conservando la proporción, los nombres base y las subcarpetas. Si el nombre generado es `001.png.psd`, una copia escalada en PNG debe llamarse `001.png.png`. Usa un archivo por página en formato PSD, PNG, JPEG o TIFF.

```powershell
& $rutaFinal -Etapa Typeo -Escaladas 'C:\ruta\a\las\paginas_escaladas'
```

El lanzador comprueba que la limpieza se haya completado. Python compone a las dimensiones y resolución escaladas antes de abrir Photoshop. El PSD final conserva cuadros de texto editables.

### Composición y comprobaciones del typeo

Python prepara la fuente, los renglones, el tamaño, el interlineado, la escala horizontal, los límites de tinta y el contorno en `plan_typeo.json`. Reutiliza la composición de cada unidad mientras su traducción, geometría y parámetros tipográficos sigan vigentes. Detecta el texto que desborda antes del lanzamiento y señala la página y la unidad que necesitan cambios. Cada lóbulo revisado de un globo conectado usa su propio cuadro.

El compositor compara renglones enteros y cortes silábicos válidos al tamaño del perfil. Conserva enteras las palabras de hasta tres sílabas y las protegidas por el glosario o por `hyphen_protected`. El JSON conserva la traducción y registra aparte los cortes y los límites de tinta. Las reducciones de interlineado y escala horizontal requieren `min_leading_pct` o `min_horizontal_scale_pct` aprobados para ese estilo. El perfil también puede fijar `tracking`, `kerning`, `vertical_scale_pct` y los pesos de composición.

Photoshop precarga las fuentes, crea los cuadros con la composición preparada y contrasta el posicionamiento con sus límites de tinta. Una discrepancia puede usar renglones alternativos preparados al mismo tamaño y, si el estilo lo permite, una reducción puntual. Si el texto sigue sin caber, ajusta su cuadro en TRADUTOTAL.

- Crear las capas con la **Herramienta Texto** arrastrando un rectángulo, o con `TextType.PARAGRAPHTEXT` en el script. Comprobar que el cuadro tenga tiradores y que los renglones se recompongan al cambiar su ancho. Hacer esta comprobación en las capas generadas a partir de renglones preparados y también en las de una sola línea.
- Revisar las páginas al tamaño final. Usar como referencia el tamaño e interlineado del perfil y comparar globos del mismo estilo. Si la letra queda demasiado pequeña para el globo, revisar el área disponible y los saltos de línea y volver a componer el texto. Comprobar centrado visual, lectura cómoda y ausencia de texto desbordado o recortado.
- Revisar todas las capas clasificadas como texto exterior. El motor aplica trazo blanco a la tinta oscura y negro a la tinta clara. Comprobar el contraste y el grosor sobre la página al tamaño final.
- Confirmar solo los candidatos a GenFill que crucen dibujo, trama o cambios de color. Verificar los avisos de globos conectados y separar las intervenciones de cada lóbulo en sus propios cuadros.
## Aprender de los PSD corregidos

Guarda las correcciones manuales y ejecuta desde la raíz de TRADUTOTAL, pasando el `sesion.json` del lanzador que generó esos PSD.

```powershell
python aprender_typeo.py "$sesion"
python aprender_typeo.py "$sesion" --aplicar
```

La primera llamada genera `aprendizaje_typeo.json` con diferencias de fuente, tamaño, interlineado, escalas, tracking, kerning, renglones, posición, orientación, color, cuadro y efectos. La segunda incorpora al perfil los ajustes de estilo que coinciden en al menos tres capas de dos páginas. Si el perfil cambió después de generar esos PSD, el informe muestra los valores en conflicto para decidir. Las correcciones de renglones y posición quedan como ejemplos de composición en el informe.

Cuando Photoshop no esté disponible vía COM, usa `python aprender_typeo.py "$sesion" --preparar-script`. Abre el JSX generado con **Archivo → Secuencias de comandos → Examinar** y después ejecuta `python aprender_typeo.py "$sesion" --medidas "$medidas"` con el `medidas_typeo.json` generado junto al plan. Añade `--aplicar` para incorporar los ajustes coincidentes.
