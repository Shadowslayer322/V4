# TRADUTOTAL

Para preparar o reanudar un capítulo o tomo en Gemini o Antigravity, trabaja desde la raíz de TRADUTOTAL. Sigue [AGENTS.md](AGENTS.md), la etapa que corresponda de [FLUJO_PROYECTO.md](FLUJO_PROYECTO.md) y el procedimiento vigente de [revisión por página](revisor/SKILL.md). Usa el perfil exacto de la serie en [perfiles_manga_local.json](perfiles_manga_local.json), con su idioma, glosario, referencias visuales y fuentes. La entrada puede ser una carpeta RAW o un lote ya iniciado.

## Fijar el proyecto antes de ejecutar

La RAW puede estar en cualquier carpeta accesible. Pasa su ruta absoluta como dato de entrada y mantén la terminal en TRADUTOTAL. Para preparar o reanudar trabajos de TRADUTOTAL, usa exclusivamente sus scripts, su revisor y el lanzador generado por su `preparar_final.py`. Esta regla también aplica si la RAW está en `manga_auto_ps` o si Gemini cargó un skill antiguo. Si un script requerido no está disponible, indica qué archivo falta en TRADUTOTAL.

Ejecuta este bloque en cada terminal que uses para el productor, la revisión o el cierre. Los bloques enlazados con comandos relativos se ejecutan desde esa misma raíz.

```powershell
$tradutotal = 'C:\Users\USER\Documents\Codex\2026-12-15\new-chat\TRADUTOTAL'
Set-Location -LiteralPath $tradutotal -ErrorAction Stop
$pythonProductor = if (Test-Path (Join-Path $tradutotal '.venv-gpu\Scripts\python.exe')) { Join-Path $tradutotal '.venv-gpu\Scripts\python.exe' } else { 'python' }
$productorTradutotal = Join-Path $tradutotal 'procesar.py'
$revisorTradutotal = Join-Path $tradutotal 'revision_lote.py'
$verificadorTradutotal = Join-Path $tradutotal 'revisor\scripts\comprobar.py'
$cierreTradutotal = Join-Path $tradutotal 'preparar_final.py'
```

## 1. Identificar e iniciar el lote

Resuelve la ruta, identifica el `name` exacto del perfil y consulta una vez su glosario y sus referencias aplicables. Si la entrada tiene `lote.json`, usa su `input` como RAW y conserva esa salida. Para una carpeta RAW, busca primero una salida correspondiente según [el flujo del proyecto](FLUJO_PROYECTO.md#1-identificar-la-entrada-y-el-perfil).

```powershell
# Lote nuevo. Ejecutar en una terminal que pueda seguir trabajando durante la revisión.
& $pythonProductor -u "$productorTradutotal" "$raw" --perfil "$perfil"

# Lote existente. Ejecutar esta línea solo si el productor se detuvo con trabajo pendiente.
& $pythonProductor -u "$productorTradutotal" "$raw" --perfil "$perfil" --salida "$lote"
```

Toma `$lote` de «Cola de revisión» o de la salida existente. Si el productor sigue activo o ya acabó con `status=complete` y `failed=0`, pasa a la cola. Si quedó en `running` tras una interrupción, usa la comprobación de bloqueo de [la etapa del productor](FLUJO_PROYECTO.md#2-iniciar-o-reanudar-el-productor).

Cuando uses el entorno GPU de TRADUTOTAL (`.venv-gpu`), usa su Python en los comandos del productor. Comprueba el proveedor efectivo en la línea `ONNX` de cada modelo (`CUDAExecutionProvider` en NVIDIA / `DmlExecutionProvider` en otras GPUs). `Koharu` incluye fallback automático a CPU si alguna página se queda sin VRAM. La [etapa del productor](FLUJO_PROYECTO.md#2-iniciar-o-reanudar-el-productor) contiene la configuración.

En `mayonaka`, usa la [revisión de los PSD del capítulo 142](glosarios/mayonaka/typeo_capitulo_142.md) (junto con el [capítulo 141](glosarios/mayonaka/typeo_capitulo_141.md)) para fuentes expresivas por voz/tono, `titulo_capitulo` con `Capítulo` completo, globos de solo puntuación y decisiones de limpieza. Consulta el capítulo 140 para chat, rótulos y SFX.

En `monstruo`, usa la [revisión de los PSD del capítulo 2](glosarios/monstruo/typeo_capitulo_02.md) para fuentes, tamaños calibrados, `exterior` en `NeetsHandRegular`, `revelacion_grave` en `DKDisplayPatrol-Regular` y limpieza editorial `REX`. Consulta el [capítulo 1](glosarios/monstruo/typeo_capitulo_01.md) para los estilos que solo aparecen allí (`pensamiento` gris, `cuadro`, `cierre_capitulo`, `rotulo_panel`, `manuscrito`, `titulo_capitulo`).

En `EROGE` (perfil con `scale_after_cleaning: true`, flujo en dos etapas `-Etapa Limpieza` y `-Etapa Typeo -Escaladas`), usa la [revisión y guía del capítulo 1](glosarios/eroge/typeo_capitulo_01.md) para fuentes importadas de `Boku no Kanojo wa Dekkawaii`, tipos de globo, francés conservado de Noel (`Oui`, `Non`, `L'âme soeur`), decisiones de limpieza editorial y glosario vigente.

En `Salamander`, consulta la [revisión de los PSD del capítulo 15](glosarios/salamander/typeo_capitulo_15.md) para gritos, diálogo escolar, cartelas, rótulos de diagramas y limpieza de periódicos.

En `Yua-san`, consulta la [revisión de los PSD del capítulo 2](glosarios/yua-san/typeo_capitulo_02.md) (junto con el [capítulo 1](glosarios/yua-san/typeo_capitulo_01.md) y el [extra 0.5](glosarios/yua-san/typeo_extra_05.md)) para las reglas vigentes: **todos los cuadros de texto/narrativos (`cuadro`, `cuadro_amplio`) usan obligatoriamente `DKSnemand`** (no `CCVictorySpeechLower-Italic`); **`voz_yua` (`DulceChico`, `31 pt @960`, `84 %`) no es la voz por defecto de Yua** (en diálogo o grito normal usa `normal` / `grito`, reservando `DulceChico` solo para genialidad, coqueteo, romance o poses donde encaje); **`comentario_marginal` (`NeetsHandRegular`, `26 pt @960`, formato oración)** cubre comentarios extra, susurros y textos cortos fuera de globo; además `pensamiento_reaccion` (`CCSlaphappy`, `28 pt`), `exterior_knewave` (`Knewave`, `52 pt`), tuteo mutuo (`Yua-san` / `Suguru-kun`), composición sin guiones innecesarios y verificación de páginas dobles claras (ej. `20+21` del cap. 2).

En `MIKADONO`, consulta la [guía de fuentes y estilo de los capítulos 228–231](glosarios/mikadono/typeo_capitulos_228_231.md) (`reference_width: 960`): **`cuadro` y `cuadro_amplio` usan obligatoriamente `DKSnemand`** (como en `Yua-san`; usar `...` ASCII porque carece de `…` y `~`); los **textos simples** (`normal`, `dialogo_compacto`, `dialogo_amplio`, `pensamiento`, `pensamiento_recto`, `nube`, `negro`), **gritos** (`grito`, `enfasis`, `enfasis_italico`, `impacto`, `grito_intenso`, `grito_pincel_grande`) y **exteriores** (`exterior`, `exterior_grande`, `comentario_marginal`) usan **los mismos estilos de `mayonaka`** (`CCVictorySpeechLower-Regular`/`Italic`/`BdIt`, `CCTimSaleBrush` y `NeetsHandRegular` con `allow_neets_text: true` en formato oración); además incorpora las fuentes añadidas en los PSD 228–231 (`titulo_capitulo` en **`BerkshireSwash-Regular`** con formato `Home.NNN Título`, `declaracion_knewave` en `Knewave`, `emocion_temblorosa` en `KomikaBoo`, `confesion_suave` en `LadyNature`, `animo_comico` en `CCSlaphappy`, `anuncio_energetico` en `KomikaSlick`, `proclama_dramatica` en `FawnScript`, `suspiro_admiracion` en `CCBryanTalbot`, `sfx_grito` en `CCShoutOut-Bold`, y `formal` en `NewEraCasualRegular` para globos/cartelas achaflanadas). Usar **`Las Tres Emperatrices`** para `三帝` y limpiar sin traducir los reclamos editoriales de revista (`editorial_margen`).

## 2. Reservar y revisar en paquete (modo ahorro de tokens)

```powershell
$revision = New-Item -ItemType Directory -Path (Join-Path "$lote\.trabajo" ([guid]::NewGuid().ToString()))
$parche = Join-Path $revision.FullName 'parche.json'
$paquete = python "$revisorTradutotal" paquete "$lote" --carpeta $revision.FullName --limite 4 --esperar 30 --vista-unica | ConvertFrom-Json
```

Crea una carpeta temporal por sesión. Conserva el paquete en `$paquete` y muestra solo las rutas y campos que necesitas para la tanda. `lectura_vista` reúne la RAW y los IDs en una imagen. El paquete incluye los hashes, la reserva, las cajas originales y el estado de limpieza.

- Mantén un revisor por capítulo y reutiliza el perfil, el glosario y el contexto narrativo entre tandas. Si el usuario pide paralelizar, asigna páginas exclusivas y comparte las reglas del perfil y el contexto indispensables. El coordinador comprueba el estado y la continuidad en los registros aprobados.
- Si la cola está vacía, consulta `$paquete.producer` y `$paquete.errors`; si sigue `running`, espera con el mismo comando. Si se interrumpe la revisión, libera únicamente tus tokens vigentes con `python "$revisorTradutotal" liberar "$($r.page)" --token "$($r.token)"`.

Para cada tanda devuelta en `$paquete.pages`:

1. **Abre `lectura_vista` una vez** a resolución media. Recorre toda la página en orden narrativo y busca texto omitido. Para un ID de `ids_sin_etiqueta`, usa su `bbox` o pide `vista --ids --recorte x0,y0,x1,y1`. Para letra pequeña o dibujo cubierto por una etiqueta, usa `vista --raw --recorte x0,y0,x1,y1`.
2. **Abre `limpieza_vista` cuando exista.** Muestra avisos de tinta residual y zonas de GenFill.
3. **Aplica correcciones en bloque en un solo script PowerShell.**
   - Para cambios de geometría (`mask_edits`, `split`, `add`, `delete`), aplica con `coverage_reviewed: false` y **`--mantener-reserva --vista-dir $revision.FullName`**. Si el cambio es local, agrega **`--recorte x0,y0,x1,y1`** con espacio para inspeccionar su entorno. Usa el nuevo `project_sha256` con el mismo token.
   - Evita insertar `\n` manuales innecesarios en `translation`; deja que el compositor ajuste los renglones según el globo. Resuelve `tinta_residual` en `clean_residuals` o `retained_ink` (`{sha256: motivo}`) y confirma `genfill_confirmed: true` solo donde cruce dibujo, trama o contornos reales.
4. **Aprueba en una sola pasada.** `aplicar --validar-composicion` ya ejecuta internamente la validación de integridad de cuadros (la misma de `comprobar.py`) y la composición tipográfica antes de guardar, conservando el token si falla. Usa `comprobar.py` solo si necesitas diagnosticar un error puntual fuera de `aplicar`. Para dudas insalvables usa `needs_human_review: true` y `coverage_reviewed: false`.

## 3. Preparar Photoshop

**Apenas termine la revisión total** (productor completo con cero fallos, todas las páginas aprobadas y cero bloqueos o reservas), ejecuta primero el [control de cierre compartido](FLUJO_PROYECTO.md#4-verificar-y-generar-el-lanzador) y `python "$cierreTradutotal" "$lote"`, y **entrega de inmediato** el comando `& 'RUTA_ABSOLUTA_DE_Ejecutar-Final.ps1'` al usuario para que Photoshop comience a trabajar. El usuario decide cuándo ejecutarlo.

Inmediatamente después, **en paralelo mientras Photoshop procesa**, aplica el [glosario por serie](AGENTS.md#glosario-por-serie): crea `glossary` al crear un perfil y actualízalo con las formas confirmadas durante la revisión (incluidos los capítulos dentro de un tomo), junto con cualquier otra tarea pendiente de cierre. *(Es seguro porque `preparar_final.py` lee únicamente los `revision.json` aprobados del lote y no depende de cambios posteriores en `perfiles_manga_local.json`.)*

Si el perfil activa `scale_after_cleaning`, como COMITE, sigue [las dos etapas del lanzador compartido](FLUJO_PROYECTO.md#perfiles-con-escalado-entre-limpieza-y-typeo). Revisa los PSD limpios antes de escalar y vuelve a comprobar la limpieza al tamaño de entrega antes del typeo, según el perfil. El lanzador común guarda el typeo editable en `PSD finales` y conserva el avance de los PSD del mismo plan.

El cierre compartido guarda la composición editorial y sus comprobaciones en el plan. Si el usuario termina de corregir los PSD, aplica el [flujo de aprendizaje del proyecto](FLUJO_PROYECTO.md#aprender-de-los-psd-corregidos) con el `sesion.json` del mismo lanzador.

## Mantener Gemini actualizado

Cada mejora del motor, la revisión o la ejecución se incorpora al flujo compartido y se comprueba desde esta entrada en la misma tarea. Actualiza aquí los pasos, comandos o enlaces que cambien. Para mejoras de una serie, actualiza su perfil o su referencia vigente y comprueba que Gemini la consulta al seleccionar la serie. Usa siempre los scripts de la raíz de TRADUTOTAL y el mismo revisor para que ambos asistentes ejecuten la misma versión.

## Prompt reutilizable

```text
Usa GEMINI.md desde la raíz de TRADUTOTAL para preparar esta carpeta RAW o reanudar este lote: <RUTA>.
Aplica el perfil vigente y completa la revisión visual. Entrégame el comando PowerShell para Ejecutar-Final.ps1 con su ruta absoluta. Photoshop lo abriré yo.
```
