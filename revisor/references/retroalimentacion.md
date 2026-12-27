# Retroalimentación Viva del OCR Local (`capikoma-ocr-local`)

Este documento se actualiza automáticamente con `scripts/registrar_error_ocr.py` cada vez que la IA verifica visualmente un lote generado por el OCR local.
**Regla de uso:** Léelo al iniciar una revisión visual para anticipar los fallos recurrentes del detector y aplicar los parches correctos (`mask_edits`, `split`, `add`, `delete`, `update`).

- **Total de incidencias registradas:** 153
- **Última actualización:** 2026-12-16 23:26 UTC

## Frecuencia por categoría

| Categoría | Casos | Módulo principal | Descripción |
|---|---:|---|---|
| `marca_minuscula` | 0 | `` | Componente diminuto confirmado como ruido o dibujo. |
| `mancha_compacta` | 0 | `` | La selección cubre fondo o arte en lugar de seguir las letras. |
| `omision_texto` | 27 | `capikoma-ocr-local/motor.py (umbral/componentes)` | Texto real no detectado por Capikoma (globos pequeños, texto bordeado, títulos, dígitos). |
| `falsa_deteccion_arte` | 42 | `capikoma-ocr-local/motor.py + preparacion.py` | Trazo de dibujo, ojo, cabello, ropa o trama capturado como texto. |
| `sfx_mal_clasificado` | 11 | `capikoma-ocr-local/detectar_globos.py + preparacion.py` | SFX exterior incluido como diálogo o diálogo real descartado como external_sfx. |
| `trama_como_blanco` | 1 | `capikoma-ocr-local/preparacion.py + limpieza_ps.py` | Globo o recuadro con trama/screentone clasificado como relleno blanco sólido en lugar de generativo. |
| `globo_negro_fallido` | 2 | `capikoma-ocr-local/motor.py + preparacion.py` | Globo negro o texto blanco sobre fondo oscuro mal detectado o invertido. |
| `globo_conectado_fusionado` | 19 | `capikoma-ocr-local/motor.py + typeo_geometria.py` | Globos dobles/multilóbulo fusionados en una sola unidad o con cajas invadiéndose. |
| `furigana_cortado` | 2 | `capikoma-ocr-local/motor.py (agrupación) + preparacion.py` | Furigana o signos finales (！？…っ) fuera de text_bbox o recortados en la máscara. |
| `error_lectura_ocr` | 27 | `capikoma-ocr-local/motor.py (lectura CTC/orientación)` | Texto japonés/latino mal leído por ocr-ja-manga-v6 / ocr-latin-capikoma-1. |
| `cartela_titulo` | 6 | `puente_ocr_local.py / titulos_noa.py` | Cartela de capítulo (FILE.0XX / título editorial) omitida, rota o sin separar del arte. |
| `contorno_globo_o_borde` | 5 | `capikoma-ocr-local/ballons_adapter.py + preparacion.py` | Contorno de Koharu abierto, deformado sobre borde de página o capturando picos/rayos. |
| `cuadro_typeo` | 5 | `capikoma-ocr-local/typeo_geometria.py` | Cuadro de typeo (typeo_frame / typeo_bbox) desalineado, muy estrecho o sin stroke_px sobre dibujo. |
| `orden_lectura` | 6 | `capikoma-ocr-local/motor.py / preparacion.py` | Orden RTL de paneles o globos invertido. |

## Reglas aprendidas y mejoras pendientes por módulo

### `capikoma-ocr-local/ballons_adapter.py + preparacion.py` (5 casos)
- **Reglas para la revisión IA:**
  - Recortar el bbox de texto cuando mechones inferiores entren al contorno y remover su máscara.
  - Restringir al polígono interior limpio con add_ink sobre el texto real y remover cualquier parte del rostro o contorno.
  - Aplicar 'remove' sobre el poligono de cabello/lineas radiales ajenas al texto.
  - Verificar limites superiores de globos cercanos al borde de viñeta y limpiar arte invasivo
  - Recortar falsos exteriores que fusionan glifos y dedos y verificar el contorno del globo
- **Mejoras sugeridas al código/OCR local:**
  - Restringir text_bbox a componentes conectados de glifos con altura/ancho consistente cuando entren trazos de cabello por la base.
  - Separar contornos gruesos de globo de trazos grandes internos y no extender outside hasta boca o ojos adyacentes.

### `capikoma-ocr-local/detectar_globos.py + preparacion.py` (11 casos)
- **Reglas para la revisión IA:**
  - Inspeccionar todas las unidades con selected=False dentro de globos blancos antes de aprobar cobertura.
  - Eliminar todo SFX fuera de globo (BARN!!, ハッ, うぅ) que quede en outside selected=True.
  - Reactivar gritos encerrados dentro de globos dentados aunque tengan trama gris (usar kind=outside + stroke_px=5).
  - Eliminar rotulado artístico decorativo que cruce dedos/ropa para evitar borrado destructivo de GenFill.
  - Recortar con op=remove las onomatopeyas dibujadas sobre recuadros UI de celular.
  - Separar monologo superior, reactivar dialogo tartamudeado con 'add_ink' y excluir/eliminar 'じめ…' y 'カラッ'.
  - Remover mascara de 0010 sobre chibi y reactivar 0011 completo.
  - Limpiar mascara de SFX adyacente y anadir globos omitidos.
  - Eliminar SFX estilizados sobre prendas aunque el OCR devuelva kanji/letras sueltas
  - Si una propuesta cruza un globo y un SFX externo, recortar la tinta al diálogo antes de tipografiar.
  - Excluir la detección vacía que corresponde a WHOOOM y conservar el SFX tras contrastarlo con la RAW.
- **Mejoras sugeridas al código/OCR local:**
  - Evitar deseleccionar unidades cuyo centro caiga claramente dentro de una instancia bubble_white de Koharu.
  - Ampliar detección de SFX rotulados en inglés y onomatopeyas sueltas fuera de globo.
  - No marcar como external_sfx las unidades cuya envolvente esté rodeada por picos de globo dentado.
  - Filtrar letras decorativas huecas de ancho horizontal amplio sobre dibujo del personaje.
  - Separar trazos rotados grandes sobre elementos UI de texto horizontal pequeño impreso.

### `capikoma-ocr-local/motor.py (agrupación) + preparacion.py` (2 casos)
- **Reglas para la revisión IA:**
  - Revisar siempre signos finales pequeños o apilados (!?!?, …) al contrastar source_text con raw.png.
  - Revisar puntos al fin de cada columna por separado y reparar con polígonos ceñidos al punto.
- **Mejoras sugeridas al código/OCR local:**
  - Ajustar el umbral de altura mínima de línea/símbolo en motor.py para signos apilados al pie de columna.

### `capikoma-ocr-local/motor.py (lectura CTC/orientación)` (27 casos)
- **Reglas para la revisión IA:**
  - Cuando source_text llegue vacío en una unidad con texto visible, transcribir manualmente en el parche update.
  - Verificar terminaciones っ vs つ y vocales pequeñas ぁぃぅぇぉ (ej. 見習ぇ -> 見習え) en gritos.
  - Revisar todo source_text vacío y transcribir columnas completas de derecha a izquierda.
  - Resolver todo [?] mirando la RAW original y actualizar source_text.
  - Revisar todo source_text numérico o [?] sobre gritos grandes.
  - Verificar siempre los globos pequeños con 2-5 caracteres contra raw.png.
  - Confirmar en raw.png las repeticiones vocálicas emotivas en hiragana vs katakana.
  - Inspeccionar visualmente todo outside de texto blanco sobre fondo negro; el OCR local suele alucinar hiragana/kanji.
  - Verificar visualmente la cantidad real de columnas en el globo para evitar frases duplicadas.
  - Leer siempre todas las columnas dentro del globo en raw.png aunque el OCR local solo capture la derecha.
  - Revisar unidades excluidas pegadas al margen superior derecho de diálogos outside y rescatarlas con add_ink.
  - Leer visualmente los globos que crucen el borde del cabello con trama.
  - Confirmar en raw.png toda interjección corta dentro de globo cuando el OCR local devuelva solo 1-2 trazos sin sentido.
  - Verificar visualmente la parte superior de cada columna vertical y rescatar caracteres cortados con add_ink.
  - Corregir lectura manual a '?'.
  - Corregir lectura manual y anadir 'add_ink' para los puntos finales.
  - Corregir a 50cm y なんでぇ！？ y separar balloon_polygon/placement_bbox en lobulos 0005/0006.
  - Corregir lectura manual tras inspeccionar RAW.
  - Corregir lectura a 50cm y eliminar numero de pagina.
  - Corregir lectura manual y asegurar cobertura de tinta con 'add_ink'.
  - Corregir lectura manual en bloque principal y eliminar arte/SFX estilizado.
  - Corregir lectura manual revisando RAW.
  - Verificar siempre cadenas con '●' contra el RAW
  - No mezclar dialogo de personaje con titulos decorativos sobre arte
  - Revisar siempre anotaciones manuscritas y mini-globos chibi
  - Revisar unidades outside sobre tramas suaves contra el RAW
  - Reunificar fragmentos dentro de un mismo globo pequeno antes de traducir
- **Mejoras sugeridas al código/OCR local:**
  - Revisar filtrado de líneas gruesas o escala de recorte antes del CTC en capikoma-ocr-local/motor.py.
  - Calibrar normalización post-CTC o contexto de puntuación/tamaño relativo de glifo en motor.py.
  - Registrar fallos de ocr-lines-v5-mobile cuando una ROI multivértice no segmenta columnas verticales.
  - Revisar recorte vertical para columnas de 3 caracteres con trazo largo ー.
  - Mejorar preprocesado o umbral de columnas grandes en motor.py.
  - Aplicar padding/escala extra en recortes pequeños antes de pasar por ocr-ja-manga-v6.
  - Usar contexto de estilo/línea adyacente antes de consolidar hiragana repetido.
  - Detectar texto blanco con halo oscuro en unidades outside e invertir contraste antes del OCR.
  - Deduplicar lecturas de subregiones con alto solapamiento IoU antes de concatenar en RTL.
  - Verificar que todas las columnas de tinta dentro del polígono del globo participen en la lectura OCR.
  - Evitar separar un único kanji alineado con la primera columna de un diálogo multi-línea.
  - Normalizar contraste del fondo tramado antes de inferir OCR dentro del globo.
  - Reintentar reconocimiento OCR con padding adicional en globos alargados con pocos caracteres.
  - Validar que el bbox superior cubra todos los componentes oscuros centrados dentro del contorno superior del globo.

### `capikoma-ocr-local/motor.py (umbral/componentes)` (27 casos)
- **Reglas para la revisión IA:**
  - Revisar globos internos o minidiagramas en la RAW completa; añadir omisiones con action=add y add_ink.
  - En gritos con prolongación ー―― verificar cobertura completa del trazo vertical en texto.png.
  - Revisar globos blancos pequeños vacíos en geometria.png y añadir unidad manualmente con add_ink.
  - Cruzar todos los balloon_instances vacíos contra geometria.png; si contienen puntos suspensivos oscuros centrados, agregar unidad puntos con add_ink.
  - Inspeccionar todo globo con sel=False y rectificar text_bbox + add_ink si contiene texto de diálogo real.
  - Revisar leyendas UI hermanas excluidas en paneles consecutivos y reactivarlas con add_ink.
  - Inspeccionar visualmente alrededor de globos principales por globos secundarios tenues con risas cortas y añadirlos como outside.
  - Reactivar unidad con bbox completo para '翌日', 'add_ink' y override 'cuadro_texto'.
  - Reactivar unidad como 'bubble_white' y aplicar 'add_ink' sobre la tinta de 'いやっ'.
  - Anadir globo manualmente con 'add_ink' y poligono/rectangulo manual.
  - Anadir globo manualmente midiendo tinta real de '……' con 'add_ink'.
  - Medir bordes de vineta y coordenadas exactas en raw.png para reactivar con 'add_ink' y separar lobulos por cintura.
  - Anadir globo '……' midiendo tinta en raw.png y corregir 'この唐揚げ美味いですよ'.
  - Anadir globos faltantes con 'add_oval'.
  - Anadir globos con 'add_oval' y particionar lobulos automaticamente.
  - Revisar unidades naranjas en bordes de viñeta y verificar puntos de '……' completos
  - Revisar inicio superior de globos estrechos en borde de pagina
  - Inspeccionar globos naranjas reales y dividir graficos en etiquetas individuales
  - Revisar siempre ovalos de '……' y mini-globos cerca de personajes de cuerpo entero
  - Comprobar dónde termina la prolongación de voz en la RAW; cubrir toda la tinta sin extenderse al borde del globo.
  - Contrastar el trazo del círculo completo antes de limpiar un numeral sobre trama.
  - Ampliar la máscara de las columnas sobre dibujo y recuperar los caracteres omitidos con polígonos ceñidos.
  - Comprobar trazos negros interiores junto al borde y añadir tinta por carácter para preservar la silueta.
  - Ampliar los gritos sobre trama y verificar cada trazo de las letras antes de cerrar la máscara.
  - Inspeccionar toda la RAW por globos pequenos de puntos suspensivos y onomatopeyas habladas cortas omitidas y rescatarlas con add_ink
- **Mejoras sugeridas al código/OCR local:**
  - Ajustar sensibilidad de detección para glifos pequeños dentro de viñetas explicativas/diagramas.
  - Permitir trazos verticales largos dentro de globos/gritos en motor.py.
  - Rescatar globos pequeños sin caja de texto cuando contengan tinta oscura de puntos suspensivos.
  - Rescatar automáticamente balloon_instances sin unidad que tengan componente de tinta vertical centrado.
  - No autoexcluir unidades dentro de balloon_instances válidas cuando existan trazos oscuros internos en columna.
  - Mantener coherencia de selección en bloques horizontales cortos sobre fondos de foto de red social.
  - Bajar umbral de detección sobre contornos tenues/punteados fuera de globos blancos puros.
  - Rescatar componentes de puntos verticales alineados y kana breves dentro de globos blancos

### `capikoma-ocr-local/motor.py + preparacion.py` (44 casos)
- **Reglas para la revisión IA:**
  - Eliminar con action=delete toda detección diminuta fuera de globo sobre cabello, ojos o líneas de viñeta.
  - Eliminar detecciones outside [?] sobre calzado, ropa o accesorios.
  - Inspeccionar cualquier outside con ocr=[?] sobre fondos negros; eliminar si corresponde a extremidades/ropa blanca.
  - Convertir a kind=bubble_black con balloon_polygon contenido y limpiar invasión al rostro con remove.
  - Eliminar cualquier detección outside debajo de picos/colas de globo.
  - Eliminar falsas detecciones sobre marcos decorativos, manos u ojos y limpiar invaciones de cabello con remove.
  - Eliminar cualquier unidad outside en borde inferior con 1-3 dígitos que corresponda a folio de página.
  - Cuando un globo incluya rostro chibi u ornamento pegado en el borde, conservar el diálogo, remover la zona gráfica con op=remove y recalcular placement_bbox.
  - Eliminar detecciones outside de 1 kanji sobre frente/rostro correspondientes a símbolos de emoción.
  - Leer visualmente desde raw.png todo globo negro con [?] antes de traducir.
  - Eliminar cualquier micro-unidad contenida dentro de una unidad outside mayor ya seleccionada.
  - Eliminar cualquier caja outside sobre zapatos/cordones/hebillas con lectura de 1 letra.
  - Eliminar detecciones outside sobre boca o rostro del personaje.
  - Eliminar siempre cajas outside con [?] que sigan el contorno curvo del brillo del cabello.
  - Eliminar detecciones outside de 1 kana sobre mini-cabezas chibi.
  - Eliminar siempre unidades outside [?] sobre figuras chibi decorativas.
  - Eliminar cajas outside minúsculas (<25px) sobre arquitectura de edificios en el pie.
  - Cortar líneas cinéticas en y superior del globo, devolver columnas robadas con add_ink al globo vecino y borrar trazos sobre ropa.
  - Eliminar fragmentos recortados de UI en fondos de flashback y arcos en borde de cabello.
  - Remover siempre fotografías incrustadas en tarjetas UI de teléfono y eliminar corazones decorativos.
  - Recortar rótulos arquitectónicos/estaciones de tren del bbox narrativo mediante op=remove.
  - Recortar cualquier diagrama con rostros chibi/flechas del bbox de diálogo y eliminar falsos positivos en mangas o manos.
  - Eliminar falsas detecciones de arte con 'delete'.
  - Eliminar falsas detecciones de arte y separar tres lobulos conectados en su cintura.
  - Eliminar flecha de diagrama y SFX de chibis conservando solo etiquetas '①' y '②'.
  - Eliminar falsas detecciones y SFX puros con 'delete'.
  - Eliminar falsas detecciones de portada manteniendo solo cartela FILE.095.
  - Eliminar detecciones de arte/UI con 'delete'.
  - Eliminar falsas detecciones y fusionar tinta de '！？' en texto_0018.
  - Eliminar deteccion gigante y anadir ambos globos con 'add_oval'.
  - Eliminar falsas detecciones de arte.
  - No fusionar unidades outside si cruzan cabello o onomatopeyas grandes; rescatar micro-globos por separado
  - Descartar detecciones [?] sobre cabezas chibi y verificar texto grueso junto a signos
  - Descartar mascaras sobre accesorios/correas con etiqueta [?]
  - Filtrar corazones decorativos dispersos y verificar columnas derechas con letras latinas
  - Descartar logos en bolsas y numeros de pagina; limpiar furigana duplicado
  - Eliminar tramas de estrellas y separar dialogo en globo de subtitulos manuscritos
  - Comparar trazos curvos y cruzados en zapatos con el atuendo en la RAW antes de aprobar texto exterior.
  - Contrastar unidades exteriores de portadas y escenas de lluvia con la RAW y excluir los elementos gráficos
  - Cuando una detección une un globo con SFX y dibujo, restringir la máscara a la tinta del diálogo con keep_inside y revisar el fondo local.
  - Eliminar detecciones sobre rasgos faciales, estrellas de fondo, sudor y UI de flashback detras de dibujos; aislar globos reales superpuestos
- **Mejoras sugeridas al código/OCR local:**
  - Filtrar componentes outside con área/ancho menor a umbral mínimo o confianza baja en motor.py.
  - Descartar outside con puntuación/confianza CTC nula ([?]) sobre zonas de dibujo.
  - Filtrar regiones outside de tinta blanca cuya lectura CTC devuelve [?] o baja confianza.
  - Añadir respaldo de globos negros para exclamaciones blancas sobre fondo negro cuando Koharu no los detecte.
  - Excluir segmentos conectados o cercanos al contorno/cola de un globo Koharu cuando el OCR lee un único carácter.
  - Filtrar repeticiones simétricas en bordes decorativos y mejorar separación tinta/cabello en fondos oscuros.
  - Filtrar folios numéricos aislados en margen inferior (y > height*0.92, texto puramente numérico <= 3 dígitos).
  - Filtrar componentes fuera del contorno interior del globo al agrupar cajas de texto.
  - Descartar cajas outside diminutas de un solo carácter con baja densidad de trazo caligráfico estándar.
  - Invertir luminancia antes de pasar al OCR cuando kind==bubble_black.
  - Aplicar supresión NMS / contención estricta antes de emitir unidades outside finales.
  - Excluir regiones estrechas repetitivas sobre calzado oscuro sin densidad textual vertical.
  - Validar contraste/uniformidad tipográfica antes de aceptar un solo carácter latino en panel.
  - Filtrar curvas largas monocromáticas sobre bordes de cabello sin trazos cruzados de caracteres.
  - Rechazar cajas outside sobre grupos circulares pequeños con patrón facial chibi.
  - Filtrar regiones outside [?] sin glifos reales que contengan trazos radiales o faciales de chibi.
  - Filtrar cajas outside diminutas repetitivas sobre entramado arquitectónico de fondo.
  - Limitar la expansión vertical de cajas outside cuando intersecten líneas de acción en el margen superior del panel.
  - Excluir texto UI de fondo con baja densidad o cortado por bordes de otros globos/personajes.
  - Excluir subregiones densas cuadradas/fotográficas dentro de bloques UI de redes sociales.
  - No agrupar texto horizontal en carteles del fondo dentro de columnas verticales narrativas superiores.
  - Separar columnas de texto limpias en borde de viñeta de diagramas gráficos adyacentes con flechas e iconos.
  - Filtrar trazos faciales aislados, patrones repetitivos de estrellas y capas de flashback de baja opacidad detras de objetos

### `capikoma-ocr-local/motor.py + typeo_geometria.py` (19 casos)
- **Reglas para la revisión IA:**
  - Separar siempre globos dobles/multilóbulo con action=split, mask_edits keep_inside por lóbulo y balloon_polygon independiente.
  - Aplicar split por lóbulo y comprobar que typeo_frame cubra todas las columnas dentro de cada mitad.
  - Separar hablantes distintos con split y reconstruir kind=bubble_white cuando el fondo del globo es blanco.
  - Dividir con split cada bloque de pensamiento o globo contiguo y asignar stroke_px=5 a textos fuera de globo.
  - Dividir diagonalmente con children + keep_inside siguiendo el cuello entre lóbulos y asignar transcripción y traducción a cada hijo.
  - Separar en x=362 con children + keep_inside antes de traducir.
  - Dividir verticalmente por la cintura y aplicar op=remove sobre rostro chibi y corazones antes de validar.
  - Separar en dos unidades con 'split', 'keep_inside' y mayor rectangulo inscrito independiente.
  - Separar en 'texto_0014_a' y 'texto_0014_b' por cintura horizontal.
  - Dividir con 'split' en x=880 y aplicar 'add_ink' en lobulo izquierdo.
  - Aplicar split en N ejes (cuts=[735,950]) y borrar SFX.
  - Dividir por eje Y y fusionar 'だめ…？' con 'add_ink'.
  - Verificar cada cavidad de los globos unidos mediante lectura independiente y asignar un cuadro por intervención.
  - Separar lóbulos por zona de tinta y encajar un cuadro de rotulación en cada interior
  - Reservar cuadros y máscaras independientes para el texto principal, el grito central y el aparte del lóbulo izquierdo.
  - Dividir cada cavidad conectada o burbuja tramada adyacente con split + keep_inside antes de traducir
- **Mejoras sugeridas al código/OCR local:**
  - Reforzar la separación por cuello/estrechamiento de lóbulos en typeo_geometria.py / preparacion.py cuando hay 2 grupos de columnas.
  - Mejorar separación de globos conectados en preparacion.py cuando dos clusters de texto están separados por un estrechamiento.
  - Separar clusters de texto pertenecientes a globos contiguos aunque Koharu no cierre el contorno.
  - Limitar la distancia horizontal máxima de fusión en motor.py cuando hay saltos de panel o columnas separadas.
  - Detectar cinturas diagonales entre dos columnas de texto dentro de polígonos bilobulados.
  - Dividir polígonos bilobulados horizontales cuando existan dos columnas claramente separadas con cuello intermedio.
  - Detectar rostros chibi insertados en cuellos de globos bilobulados y excluirlos del contorno interior.
  - Separar contornos por cintura y evitar fusionar globos tramados adyacentes

### `capikoma-ocr-local/motor.py / preparacion.py` (6 casos)
- **Reglas para la revisión IA:**
  - En diagramas/notas con texto mixto vertical+horizontal, separar o corregir el orden y transcribir kanji pequeños desde la RAW.
  - Unir cada publicación horizontal de timeline UI con add_ink sobre la fila completa y eliminar los micro-fragmentos.
  - Fusionar en texto_0002 con 'add_ink' y eliminar fragmentos texto_0003/0004.
  - Fusionar texto completo en texto_0011 con 'add_ink' y rescatar '……'.
  - Separar bloques outside cuando pertenecen a columnas/pensamientos separados
  - Verificar lectura vertical derecha-a-izquierda en globos chibi de dos columnas
- **Mejoras sugeridas al código/OCR local:**
  - Separar componentes horizontales y verticales de distinta escala en zonas outside dentro de motor.py.
  - Aumentar umbral de fusión horizontal en bloques de UI horizontales cuando compartan línea base Y.

### `capikoma-ocr-local/preparacion.py + limpieza_ps.py` (1 casos)
- **Reglas para la revisión IA:**
  - Cambiar siempre a kind=outside (GenFill) y stroke_px=5 cuando el globo tenga trama o rayos.
- **Mejoras sugeridas al código/OCR local:**
  - Verificar densidad de gris/semitono dentro de balloon_polygon antes de asignar solid_white en preparacion.py.

### `capikoma-ocr-local/typeo_geometria.py` (5 casos)
- **Reglas para la revisión IA:**
  - Separar tarjetas UI con candado/avatar del globo inferior removiendo la tarjeta si está en inglés o aislándola en twitter_alt.
  - Dividir horizontalmente UI y diálogo y convertir la parte UI en kind=outside twitter_alt.
  - Dividir contorno por cintura y recalcular mayor rectangulo inscrito independiente + 'add_ink'.
  - Separar contornos/placement_bbox por cintura, corregir '50cm' y '……', y aislar mini-globo flashback.
  - Dividir cada contorno conectado por cintura y recalcular mayor rectangulo inscrito independiente.
- **Mejoras sugeridas al código/OCR local:**
  - No agrupar cajas rectangulares de UI de perfil dentro de globos de diálogo adyacentes.
  - Separar líneas horizontales tipo UI de columnas verticales de globo contiguas.

### `puente_ocr_local.py / titulos_noa.py` (6 casos)
- **Reglas para la revisión IA:**
  - En portadas FILE.0XX añadir add_exact con poligono_titulo_noa o polígono manual completo.
  - En portadas FILE.0XX limpiar el cuadro decorativo mezclado, usar poligono_titulo_noa + add_exact y descartar ventanas SNS decorativas cortadas de fondo.
  - Usar titulo para portadas FILE.XXX y auto-particionar colisiones bw
  - En portadas FILE.XXX limpiar puntos de marco y usar titulo_noa
  - Comparar la máscara de las cartelas con la RAW antes de borrar su contorno.
- **Mejoras sugeridas al código/OCR local:**
  - Integrar detector de cartela titulos_noa en puente/preparacion cuando la serie sea Noa-senpai.
  - Priorizar plantilla FILE antes de agrupar cajas outside cercanas en portadas de capítulo.

## Casos reales verificados (últimos 40)

| Fecha | Serie / Pág. | Unidad | Categoría | OCR Local | Corrección IA | Acción parche | Causa probable |
|---|---|---|---|---|---|---|---|
| 2026-12-16 | Noa-senpai wa Tomodachi · 97/158.jpg | texto_0014 | `error_lectura_ocr` | かんばったっもりのデザイラ… | がんばったつもりのデザインラフ… (+ corregir texto_0022 '買い物行 | `ocr en texto_0014, texto_0022, texto_0023 + add_oval 'はい'` | Tipografia manuscrita finita confundio 'つ'/'ン'/'フ' y dialogos pequeños |
| 2026-12-16 | Noa-senpai wa Tomodachi · 97/160.jpg | texto_0021 | `omision_texto` | (descartado sel=False) + texto_0028 'ねっ！' + e | Reactivar 'へえ…' y 'ねっ！', separar etiquetas de | `reactivar texto_0021/0028 + add_oval etiquetas + del texto_0027` | Globos cortos en bordes y etiquetas alrededor de grafico circular auto |
| 2026-12-16 | Noa-senpai wa Tomodachi · 97/161.jpg | texto_0015 | `falsa_deteccion_arte` | [?] | Correa negra de bolso detectada como texto; l | `del texto_0015 + ocr limpio en texto_0005` | Correa diagonal negra de mochila y encaje decorativo cercanos a texto |
| 2026-12-16 | Noa-senpai wa Tomodachi · 97/162.jpg | texto_0012 | `falsa_deteccion_arte` | 3 / B / Q + そ8D + recorte 'AD' en texto_0008 | Eliminar corazones flotantes y mitad inferior | `del 0002/0012/0017/0019 + ocr AD en texto_0008` | Corazones pequeños clasificados como caracteres sueltos y borde derech |
| 2026-12-16 | Noa-senpai wa Tomodachi · 97/163.jpg | globos_cortos | `omision_texto` | (3 globos omitidos) | Agregar '……' (izquierda arriba), '……' (junto  | `3x add_oval ('……', '……', 'はい…')` | Ovalo izquierdo de puntos y mini-globos con contorno discontinuo omiti |
| 2026-12-16 | Noa-senpai wa Tomodachi · 97/164.jpg | texto_0003 | `sfx_mal_clasificado` | DO木 / 人 / わ いいC) いよお どれも | Descartar SFX gigantes 'じゃんっ！'/'じゃんっ！！' sobre | `del texto_0003/0004 + ocr texto_0005 + add_oval 'う…'` | Onomatopeyas grandes sobre tramas de ropa incluidas como outside y cor |
| 2026-12-16 | Noa-senpai wa Tomodachi · 97/168.jpg | texto_0012 | `falsa_deteccion_arte` | A.E / 166 | Eliminar logotipo de bolsa 'A.E' (texto_0012) | `del texto_0012/0015 + ocr texto_0006` | Marca impresa sobre bolsa de compras, numero de pagina y lectura liter |
| 2026-12-16 | Noa-senpai wa Tomodachi · 98/169.jpg | texto_0008 | `cartela_titulo` | FILE.O98理人とのあ先輩の影響 + puntos del marco como te | Aplicar poligono_titulo_noa y eliminar 6 punt | `del 0001,0002,0004..0007 + titulo texto_0008` | Marco decorativo punteado leido como 'O/●/の' y cartela de titulo tipo  |
| 2026-12-16 | Noa-senpai wa Tomodachi · 98/171.jpg | texto_0008 | `contorno_globo_o_borde` | 特別親友になって調子乗っちゃったの〜っ！！ (mascara invade dedos e | Limpiar dedos de Noa capturados arriba de la  | `rm_mask dedos en texto_0008 + del texto_0001/0003` | Cola/borde superior del globo cruzo el marco de viñeta y capturo los d |
| 2026-12-16 | Noa-senpai wa Tomodachi · 98/172.jpg | texto_0006 | `error_lectura_ocr` | 他人の誰んりか… | 他人の服なんて気にしないか… | `ocr -> '他人の服なんて気にしないか…'` | Texto sobre fondo ligeramente tramado leido con kanji/kana corruptos ( |
| 2026-12-16 | Noa-senpai wa Tomodachi · 98/173.jpg | texto_0011 | `falsa_deteccion_arte` | ☆ ☆ ☆ ☆☆ ☆ ☆ ☆☆ ☆ ☆ ★☆☆ 4☆ + texto_0035 'アほぉ〜 | Eliminar estrellas de fondo (texto_0011), sep | `del texto_0011/0035 + add_ink texto_0033 + add_oval subtitulo` | Patron de estrellitas clasificado como outside y fusion del globo con  |
| 2026-12-16 | Noa-senpai wa Tomodachi · 98/176.jpg | texto_0005 | `error_lectura_ocr` | fragmentacion en 0005..0008 ('え','え','●','怖●' | Unificar globo 'ええ… 怖…' y corregir rotulo '若い | `del 0005..0008 + add_oval 'ええ… 怖…' + ocr texto_0013` | Globo pequeño con trazos espaciados fragmentado en cuatro detecciones  |
| 2026-12-16 | Noa · 89/005 | texto_0010 | `falsa_deteccion_arte` | - | Excluir calzado | `update` | - |
| 2026-12-16 | Noa · 89/005 | texto_0003 | `globo_conectado_fusionado` | - | Separar los dos parlamentos en la cintura del | `update` | - |
| 2026-12-16 | Noa · 89/005 | texto_0013 | `sfx_mal_clasificado` | - | Conservar el diálogo del globo y retirar los  | `update` | - |
| 2026-12-16 | Noa-senpai wa Tomodachi. · 94/109.jpg | texto_0005, texto_0012 | `furigana_cortado` | - | Se agregaron cinco puntos suspensivos omitido | `add_ink` | - |
| 2026-12-16 | Noa-senpai wa Tomodachi. · 94/111.jpg | texto_0009 | `omision_texto` | - | Se completó el trazo ondulado final de うぇ〜. | `add_ink` | - |
| 2026-12-16 | Morino-san · 15/01 y 15/11 | 01: 0003-0005; 11: 0002-0005 | `falsa_deteccion_arte` | - | Excluir el mango del paraguas, la interfaz es | `delete` | - |
| 2026-12-16 | Morino-san · 15/04 y 15/06 | 04: 0015; 06: 0003 | `globo_conectado_fusionado` | - | Separar los parlamentos y conservar el estorn | `update+add` | - |
| 2026-12-16 | Morino-san · 15/08 | texto_0003 | `contorno_globo_o_borde` | - | Restaurar el globo de Hm? y retirar la máscar | `update+keep_inside` | - |
| 2026-12-16 | Salamander · 14/02.jpg | texto_0002 | `falsa_deteccion_arte` | - | - | `keep_inside` | - |
| 2026-12-16 | Salamander · 14/14.jpg | texto_0007 | `sfx_mal_clasificado` | - | - | `delete` | - |
| 2026-12-16 | Noa-senpai · 94/103.jpg | texto_0010 | `omision_texto` | - | Completar el numeral 1 y su círculo en la más | `update` | - |
| 2026-12-16 | Noa-senpai · 94/114.jpg | texto_0002 | `omision_texto` | - | Recuperar ambos trazos de い sin añadir las lí | `update` | - |
| 2026-12-16 | Noa-senpai · 98.5/189.jpg | texto_0005 | `omision_texto` | - | Completar las dos columnas de texto cerca de  | `update` | - |
| 2026-12-16 | Noa-senpai · 79/006.jpg | texto_0001 | `cartela_titulo` | - | Ceñir la máscara a la tinta del título japoné | `update` | - |
| 2026-12-16 | Noa-senpai · 79/007.jpg | texto_0005 | `omision_texto` | - | Recuperar trazos de ほ, de la vocal prolongada | `update` | - |
| 2026-12-16 | Noa-senpai · 79/009.jpg | texto_0011 | `globo_conectado_fusionado` | - | Dividir la detección en tres intervenciones y | `update` | - |
| 2026-12-16 | Noa-senpai wa Tomodachi. · 80/026,031,032,034 | …… omitidos | `omision_texto` | (omitido) | Anadir globos blancos pequeños de puntos '……' | `add+add_ink` | Globos ovalados pequenos con solo puntos suspensivos verticales omitid |
| 2026-12-16 | Noa-senpai wa Tomodachi. · 80/030,032 | 030:texto_0007; 032:texto_0010 | `globo_conectado_fusionado` | Fusión de globo y outside | Separar lobulo/globo de dialogo o grito exter | `split+keep_inside` | Proximidad entre globo de Rihito y texto/grito adyacente de Noa o Mits |
| 2026-12-16 | Noa-senpai wa Tomodachi. · 80/032,033 | 032:texto_0007,0001; 033:0001,0002 | `falsa_deteccion_arte` | akenma + cabello/manos | Eliminar logo 'akenma', remover cabeza chibi  | `delete+keep_inside+add_ink` | Logotipo en ropa, cabeza chibi sobre borde de globo y trazos de cabell |
| 2026-12-16 | Noa-senpai wa Tomodachi. · 80/035,036,037,039,040,041 | globos …… y outside excluidos | `omision_texto` | (omitidos o sel=False / recorte de vocales o  | Añadir globos …… omitidos (035,036,037x2), co | `add+add_ink+reactivar` | Globos pequeños con solo puntos suspensivos verticales omitidos y diál |
| 2026-12-16 | Noa-senpai wa Tomodachi. · 80/035,038,039 | 035:0003,0008; 038:0007; 039:0002,0006 | `globo_conectado_fusionado` | Globos bilobulados en una unidad | Separar lóbulos por cintura X/Y con split + k | `split+keep_inside` | Dos cavidades conectadas por cuello estrecho fusionadas en un solo pol |
| 2026-12-16 | Noa-senpai wa Tomodachi. · 80/035,036,037,038,041 | 035:0012; 036:0011-0013; 037:0011; 041:0001,0002,0013,0015 | `falsa_deteccion_arte` | Chibi, folio 34, iconos de UI y decoraciones | Recortar chibi/flecha en 035:0012 con keep_in | `delete+keep_inside` | Iconos gráficos de buscador/foro UI, rostro chibi pegado a etiqueta y  |
| 2026-12-16 | Noa-senpai wa Tomodachi. · 81/042.jpg | texto_0011,texto_0002,0003,0008,0009 | `cartela_titulo` | Cartela FILE.081 mezclada con marco y detecci | Aislar interior blanco de pildora de titulo c | `delete+keep_inside+titulo_portada` | Marco ornamental y naipes en portada clasificados como texto exterior |
| 2026-12-16 | Noa-senpai wa Tomodachi. · 81/045,048,050 | 045:0001,0009,0011; 048:0007,0011; 050:0004,0008 | `globo_conectado_fusionado` | Globos bilobulados y burst unido fusionados e | Separar lobulos por cintura con split+keep_in | `split+keep_inside+add` | Dos cavidades conectadas por cuello o proximidad al cabello agrupadas  |
| 2026-12-16 | Noa-senpai wa Tomodachi. · 81/044,045,047,048,049 | 044:0010,0011; 045:0007; 047:0013; 048:0016; 049:0010,0011 | `falsa_deteccion_arte` | Oreja, celular, camiseta Let me 9, gafete, fo | Eliminar falsas detecciones y aislar globos d | `delete+keep_inside` | Elementos de dibujo y folios cercanos a globos incluidos en mascaras |
| 2026-12-16 | Noa-senpai wa Tomodachi. · 81/052,053,054,056 | 052:0004; 053:0001,0012; 054:0001,0014; 056:0001 | `globo_conectado_fusionado` | Globos bilobulados y 4 burbujas tramadas fusi | Separar lobulos por cintura X con split+keep_ | `split+keep_inside` | Globos conectados por cintura o cercania sobre trama agrupados en una  |
| 2026-12-16 | Noa-senpai wa Tomodachi. · 81/054,056,057,058 | 054:0006,0007,0010-0013,0020; 056:0010,0012,0020; 057:0049,0064; 058:0005,0006,0008 | `falsa_deteccion_arte` | Rostro de Rihito, estrellas de fondo, UI de f | Eliminar falsas detecciones y aislar globo bl | `delete+keep_inside` | Trazos faciales simples, tramas de estrellas y texto tenue de collage  |
| 2026-12-16 | Noa-senpai wa Tomodachi. · 81/051,053,057,058,059 | 051:0013,0014; 053:0015,0016; 057:0047,0062,0086; 058:0021; 059:0009,0010 | `omision_texto` | (omitido o parcial sin puntos/すっ) | Anadir globos de puntos suspensivos y respira | `add+add_ink+merge` | Globos pequenos con solo puntos verticales o dos kanas cortos descarta |
