# TRADUTOTAL

## Dónde continuar según el pedido

| Pedido | Consultar |
| --- | --- |
| Empezar o reanudar un lote | La etapa correspondiente de [FLUJO_PROYECTO.md](FLUJO_PROYECTO.md) y, si el lote existe, su `lote.json`. |
| Revisar o corregir páginas | [revisor/SKILL.md](revisor/SKILL.md), el perfil de la serie y las páginas afectadas. |
| Cambiar fuentes, glosario, traducción o clases visuales de una serie | Solo su entrada en `perfiles_manga_local.json` y las referencias que esa entrada indique. |
| Mejorar detección, globos conectados o máscaras | La etapa afectada en `preparacion.py`, `typeo_geometria.py` o `revision_lote.py`, con sus pruebas. |
| Mejorar limpieza o GenFill | `fondo_globo.py`, `limpieza_ps.py` y, si cambia la ejecución, `photoshop/limpiar_lienzos.jsx`. |
| Mejorar cuadros, tamaños, contornos o ejecución de typeo | La etapa afectada en `typeo_geometria.py`, `typeo_previo.py`, `photoshop/importar_areas.jsx` o `Ejecutar-Final.ps1`. |

Cuando el usuario indique una corrección puntual, empieza en la entrada correspondiente y amplía la lectura solo si la corrección afecta otra etapa. Usa los archivos vigentes como referencia para retomar el trabajo.

## Mantener Gemini actualizado

En cada mejora de TRADUTOTAL, comprueba [GEMINI.md](GEMINI.md) antes de cerrar la tarea. Si cambian pasos, comandos, controles de revisión o rutas, actualiza esa entrada junto con el procedimiento compartido. Si cambia el motor o el perfil de una serie, comprueba que Gemini sigue apuntando al mismo código y al perfil vigente. La entrada de Gemini usa los scripts, el revisor y los perfiles de TRADUTOTAL como fuente común.

Gemini y Antigravity deben ejecutar el código de TRADUTOTAL desde la raíz de este proyecto, también cuando la RAW venga de una carpeta externa o de un proyecto anterior. Trata la ruta de la RAW como entrada. Usa la inicialización de terminal de [GEMINI.md](GEMINI.md#fijar-el-proyecto-antes-de-ejecutar) en cada sesión de trabajo de Gemini.

## Procesar un capítulo o tomo

Desde la raíz de TRADUTOTAL, usar la terminal y el visor de imágenes de la sesión. La entrada puede ser una carpeta RAW o un lote existente. Si el usuario pide reanudar, conservar el lote y consultar su `lote.json` para obtener la RAW original y el estado actual.

1. Identificar la serie por la ruta y el chat. Elegir su perfil exacto en `perfiles_manga_local.json` y aplicar su idioma de origen, sus estilos y su glosario. Consultar el glosario separado de esa serie si existe. Preguntar solo si la ruta es inaccesible, la serie sigue siendo ambigua o falta un perfil aplicable.
2. Para un lote nuevo ejecutar `python -u procesar.py "$raw" --perfil "$perfil"` en una terminal concurrente. Usar la ruta que imprime como «Cola de revisión». Si ya hay un productor activo, consumir su cola. Si se interrumpió, usar el mismo comando con `--salida "$lote"` y la RAW registrada en `lote.json`. Si figura `complete` y `failed` es `0`, pasar directamente a la cola.
3. Ejecutar `python revision_lote.py paquete "$lote" --carpeta "$tmp" --limite 4 --esperar 30 --vista-unica`. Abrir una vez `lectura_vista` por página y consultar `limpieza_vista` cuando el paquete la genere por alertas o GenFill. Para un ID sin etiqueta, letra dudosa o máscara concreta, pedir solo un recorte en coordenadas originales. Conservar el paquete en PowerShell y mostrar solo los campos de trabajo necesarios. Mantener un revisor por capítulo para reutilizar el contexto de traducción. Si se trabaja en paralelo por preferencia del usuario, repartir páginas exclusivas y pasar a cada revisor el perfil resumido y el contexto indispensable. El coordinador verifica estados y continuidad con los registros aprobados.
   - Aplicar un parche por página con `--validar-composicion`. Para geometría intermedia, conservar la reserva con `--mantener-reserva --vista-dir "$tmp"` y usar `--recorte x0,y0,x1,y1` si el cambio y su entorno caben en esa región. Resolver tinta residual confirmada con `clean_residuals` en la aprobación. Reabrir aprobadas solo para una corrección concreta con `siguiente --reabrir --prefijo "$paginaRelativa"`. Si se interrumpe la revisión, liberar únicamente los tokens propios.
4. Cuando el productor termine con `status=complete` y `failed=0`, comprobar que todas las páginas del lote estén aprobadas y que no queden bloqueos ni reservas. **Apenas termine la revisión total**, ejecutar de inmediato `python preparar_final.py "$lote"` (si falla, resolver lo que indique y repetir) y **entregar al instante** `& 'RUTA_ABSOLUTA_DE_Ejecutar-Final.ps1'` al usuario para que Photoshop empiece a trabajar. Inmediatamente después, **en paralelo mientras corre Photoshop**, actualizar el glosario de la serie y completar cualquier tarea de cierre restante. El usuario decide cuándo ejecutar el lanzador.

## Glosario por serie

- Al crear un perfil en `perfiles_manga_local.json`, crea su campo `glossary` y registra los términos confirmados en el material de referencia. Si todavía no hay términos confirmados, inicialízalo vacío y complétalo con el primer capítulo.
- Consulta el glosario vigente antes de traducir. Durante la revisión recoge los nombres, tratamientos, lugares, cargos, técnicas y términos propios que se confirmen. Apenas termine la revisión total y entregues el lanzador de Photoshop, guarda **en paralelo mientras corre Photoshop** las entradas nuevas y correcciones confirmadas en el perfil de esa serie (y en su glosario separado si ya usa uno), incluso dentro de un tomo.
- Guarda cada entrada con el término original y la forma aprobada en español. Verifica que coincida con la traducción revisada y conserva las entradas vigentes que no hayan cambiado.

## Flujo común para todos los mangas y capítulos

- Conserva un lienzo por página simple de la RAW. Une dos archivos únicamente cuando sean las dos mitades de una misma ilustración doble. Si una página se revisa con una vista de solo texto o se omiten viñetas de una edición, identifica cada página por separado y conserva su numeración y sus coordenadas originales.

- Verificar la vista del plan de limpieza sin typeo antes de aprobar. El motor absorbe puntas conectadas a trazos ya cubiertos por relleno sólido dentro de globos planos verificados y descarta roces de 1–2 px con su borde. Revisar los avisos de tinta aislada para decidir qué signos o detalles se conservan. Recorrer la RAW para encontrar bloques completos omitidos, en especial en portadas, dobles y cierres. Los rótulos narrativos sobre ilustración también necesitan máscara y typeo.
- Mantener enteras las palabras de hasta tres sílabas. La composición admite dividir por sílabas palabras de cuatro o más si hace falta.

- Preparar cada lote con el lanzador y los scripts compartidos de la raíz del proyecto. Aplicar por defecto las correcciones y mejoras al motor general para que las hereden todos los mangas, incluso los lotes sin perfil. Esto incluye la detección y separación de intervenciones, las máscaras, la limpieza y el uso de GenFill, la composición y verificación del typeo, el escalado y la exportación.
- Guardar en el perfil de cada manga las ayudas específicas para reconocer y clasificar sus tipos de globo, sus tipografías y estilos, su glosario y sus criterios de traducción, como nombres, terminología, tono y tratamiento de los personajes. La detección general de globos y la separación de lóbulos conectados pertenecen al motor.
- Antes de entregar el comando final, revisar en cada página la traducción, las máscaras y la ubicación de los lienzos de typeo. Comprobar que el texto quede centrado según el perfil y dentro de su zona prevista, con la fuente correspondiente. Resolver los errores de revisión antes de ejecutar Photoshop.
- Componer los renglones según el espacio y la forma del globo. Comparar primero palabras completas y cortes silábicos válidos al tamaño del perfil. Preferir un corte que mejore la composición antes de reducir la letra. El guion de composición va al final del renglón. Conservar los saltos intencionales, la puntuación y los acentos, y revisar el centrado según la tinta visible.
- Al ejecutar el lanzador, Photoshop abre todos los lienzos del capítulo antes de comenzar. Procesa en orden: limpia la primera página, hace el typeo y guarda el PSD antes de avanzar a la siguiente. Las operaciones de apertura y guardado del lanzador se ejecutan con los diálogos de Photoshop desactivados.
- Precargar las traducciones y las fuentes del lote al iniciar. Después de limpiar cada página, cargar juntas sus capas de texto pendientes, ajustarlas a sus globos y guardar el typeo una vez al finalizar la página.
- Dejar cada capa editable y suelta en el nivel principal del PSD, como texto de párrafo dentro de un cuadro redimensionable de Photoshop. Comprobar el tipo de capa en el PSD antes de dar por terminado el typeo.
- Revisar el typeo renderizado a la resolución de entrega. Comparar el tamaño visible con el estilo del perfil y con globos vecinos del mismo tipo. Aprovechar el área útil del globo, ajustar el ancho del cuadro y recomponer renglones antes de reducir la letra. Revisar los textos demasiado pequeños aunque quepan, y corregirlos antes de aprobar la página.
- Aplicar trazo exterior a los textos fuera de globos y cartelas. El motor usa blanco con tinta oscura y negro con tinta clara. Comprobar sobre la ilustración que el efecto esté presente y tenga grosor suficiente.
- Revisar los avisos de globos conectados antes de aprobar la página. Separar las intervenciones de lóbulos distintos y asignarles cuadros independientes.
- Reservar GenFill para máscaras revisadas que toquen trama, dibujo o un cambio de color que deba reconstruirse. Resolver con relleno sólido los fondos planos verificados y con correcciones de máscara los márgenes que cruzan un borde.
- Preparar los renglones y el tamaño con las fuentes del perfil antes de entregar PowerShell. Photoshop comprueba el ajuste con la tinta real. Usar Neets Hand para los corazones, estrellas y notas musicales. Solo un estilo exterior con `allow_neets_text` puede usarla como fuente principal. Comprobar las fuentes contra el perfil.
- Guardar los PSD terminados en la carpeta `PSD finales` del capítulo. Guardar el lanzador, los planes y las máscaras internas bajo `.trabajo/Photoshop`. Conservar los PSD previos si se prepara otra versión del mismo lote.
- Al reanudar, continuar desde el avance guardado en los PSD del mismo plan. Empezar de cero con los PSD existentes solo si el usuario lo pide expresamente para ese lote.
