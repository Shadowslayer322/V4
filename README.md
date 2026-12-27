# TRADUTOTAL

Ejecuta Iniciar-TRADUTOTAL.ps1 para abrir el editor. Selecciona la serie en «Perfil de manga». Los modelos de detección y los siete perfiles vienen en el proyecto. El lanzador de la interfaz prepara un entorno Python local cuando se abre por primera vez.

## Procesar un capítulo con la IA de la sesión

Abre TRADUTOTAL como carpeta de trabajo e indica a la IA la ruta RAW o el lote existente. [FLUJO_PROYECTO.md](FLUJO_PROYECTO.md) contiene los comandos de inicio, reanudación, revisión y preparación del lanzador. El productor también puede iniciarse desde PowerShell.

    .\Iniciar-TRADUTOTAL.ps1 -Entrada "D:\Manga\cap01" -Perfil "Silver Mountain"

El comando utiliza Python con las dependencias de requirements.txt y escribe en trabajos. Cada página publicada contiene la RAW, la máscara de texto, la geometría y el JSON con unidades estables. La sesión revisora lee y traduce primero la RAW, coteja las máscaras, corrige los fallos y prepara los cuadros de párrafo. Los glosarios y las reglas importadas se encuentran en glosarios. La misma combinación de carpeta y perfil reanuda el trabajo.

## Ejecutar el resultado

El agente ejecuta el productor y espera la primera página publicada para comenzar la lectura visual. Las reglas comunes para GPT, Codex y Antigravity están en [AGENTS.md](AGENTS.md).

Tras completar la revisión, el agente ejecuta `python preparar_final.py LOTE` y entrega el comando de PowerShell del lanzador. Los PSD se guardan en `PSD finales` dentro del capítulo. El lanzador, los planes y las máscaras se guardan en `.trabajo/Photoshop`. Las revisiones posteriores usan una subcarpeta propia en `PSD finales` para conservar los PSD anteriores. Photoshop 2025 abre todas las RAW del capítulo antes de empezar la limpieza. Activa la primera página, la limpia, la rotula y guarda el PSD antes de pasar a la siguiente. Al cambiar de capítulo cierra los PSD que abrió para el anterior. Deja abiertos los PSD del último capítulo para su corrección. Al reanudar, reutiliza los PSD ya guardados de esa revisión. Los parámetros `--grupo` y `--accion` permiten seleccionar la acción de relleno generativo instalada.
El lanzador precarga las traducciones y las fuentes del lote al iniciar. Después de limpiar cada página, crea de una vez sus capas de texto pendientes, las ajusta y guarda el typeo en un solo guardado. Al reanudar, carga el último guardado de esa página. El registro de PowerShell incluye el tiempo de ajuste y guardado de cada página.

La preparación guarda los renglones, el tamaño y el nombre PostScript de la fuente con el plan de typeo. Photoshop coloca los renglones como texto de punto editable. Mide la tinta una sola vez cuando el bloque cabe y hace una reducción proporcional si lo necesita. Cada salto queda fijado en el texto. Los corazones, las estrellas y las notas musicales usan Neets Hand solo en esos caracteres.
