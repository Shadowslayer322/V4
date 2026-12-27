---
name: revisar-tradutotal
description: Revisar la cola RAW de TRADUTOTAL y validar traducción, limpieza y typeo antes de generar el lanzador.
---

# Revisar páginas reservadas

Trabaja desde la raíz de TRADUTOTAL. Usa el perfil del lote para determinar el idioma de origen, el glosario, las reglas de la serie y la tipografía. Lee una vez el glosario separado si existe y las reglas aplicables de `revisor/references/retroalimentacion.md`. El productor puede seguir en otra terminal mientras revisas.

Si el perfil tiene `visual_examples`, abre ese archivo una vez al iniciar la clasificación. Usa sus recortes, rasgos y fuentes para comparar casos dudosos de la RAW. Guarda la clase confirmada en `balloon_type_override`. Distingue la forma del globo y el uso del texto (diálogo, pensamiento, grito, rótulo, texto integrado o SFX).

Registra durante la revisión los términos propios y sus formas en español confirmadas con la RAW y la traducción aprobada. Al cerrar cada capítulo, integra esas entradas y correcciones en `glossary` del perfil vigente según [el glosario por serie](../AGENTS.md#glosario-por-serie).

## Revisión de solo texto

Usa la vista de solo texto para localizar, leer y traducir unidades concretas en sus coordenadas originales. Selecciona los IDs de los globos que puedas aislar y ejecuta `python revision_lote.py vista PAGINA VISTA-AUXILIAR.png --solo-texto --unidad texto_0001`. Puedes repetir `--unidad`. Guarda la vista en un PNG nuevo dentro de la carpeta temporal de revisión.

La vista devuelve la tinta aislada, el cuadro de texto y el cuadro previsto de cada lienzo. Usa el ID para registrar la lectura y la traducción en el parche de la página original. El plan de Photoshop sigue trabajando sobre la RAW con su dibujo y usa las máscaras de limpieza revisadas por el flujo habitual. Guarda la vista auxiliar en la carpeta de revisión para que quede fuera de las entradas del lote.

## Un ciclo por página

Haz una pasada de cobertura por la RAW independiente de las propuestas del detector. Recorre también ambas mitades de las dobles, los fondos de portada y las viñetas finales. Los nombres, cargos, epítetos, identificaciones y técnicas nombradas sobre el arte son texto narrativo. Añade una unidad con máscara, traducción y cuadro por cada bloque omitido. La caligrafía grande y estar fuera de globo no son motivos para conservar japonés. Distingue esos rótulos de las onomatopeyas dibujadas.

1. **Lee toda la página.** Abre `lectura_vista` y recorre las viñetas en orden narrativo. Asocia cada intervención con su ID y busca bloques omitidos. Traduce al español latino con el perfil y el glosario.
2. **Comprueba máscaras y cuadros.** Abre `limpieza_vista` cuando exista. Revisa la cobertura de letras, furigana y signos, separa lóbulos conectados y comprueba marcos y estilos. Usa recortes o `ficha` para dudas concretas.
3. **Agrupa los cambios por página.** Para corregir geometría aplica con `coverage_reviewed: false` y conserva la reserva. Comprueba la vista nueva, con recorte si el cambio es local. Si solo cambió la traducción y la vista está verificada, aprueba en ese mismo parche.
4. **Aprueba con `--validar-composicion`.** Verifica la integridad de cuadros y la composición en la misma llamada. Si una duda concreta impide aprobar, usa `needs_human_review: true` y `coverage_reviewed: false`, con la duda en `note`. Termina la tanda antes de reservar otra.

**Qué abrir.** Usa la imagen `lectura_vista` del paquete y la limpieza cuando exista. Consulta los IDs y cajas del paquete. Para una duda concreta, amplía solo el recorte afectado. Consulta `REVISOR_IA.md` si necesitas la sintaxis de máscaras. Registra fallos de OCR cuando aporten una regla nueva.

**Limpieza.** Usa blanco, negro o gris muestreado cuando el motor compruebe que el fondo junto a la tinta es uniforme. Confirma GenFill solo donde la máscara toque trama, dibujo o cambios de color que deban reconstruirse. Ante un globo abierto o transparente, ajusta `balloon_polygon`, `placement_bbox` y `kind` cuando la RAW permita identificar su forma. Comprueba que la máscara respete el arte entre letras.

Cuando el perfil indique solo limpieza, marca `role: editorial` para conservar la máscara y omitir traducción y typeo. Cuando el perfil indique conservar SFX o globos de solo signos, usa `selected: false` para esas unidades. Si la detección es mixta, quita de la máscara la tinta que debe permanecer en la RAW.

**Typeo.** Confirma la clase, los saltos intencionales y el cuadro útil. El motor compara palabras enteras y cortes válidos al tamaño del perfil. Conserva completas las palabras de hasta tres sílabas y los términos protegidos. Si el cierre marca desborde, corrige el cuadro o los renglones. Con la traducción ya guardada, usa `comprobar.py --pagina "$($r.page)" --composicion` para validar esa página y guardar su composición en caché. Usa Neets Hand para los símbolos previstos. Como fuente principal del exterior, requiere `allow_neets_text`.

Revisa en la RAW cada aviso `possible_connected_balloon`. Si hay intervenciones distintas, usa `split` con un contorno y cuadro por hijo y conserva el orden de lectura. Si la RAW confirma una sola intervención, registra `connected_balloon_reviewed: true` en el parche de esa unidad. Revisa el fondo real junto a la tinta antes de autorizar GenFill.

Para cada candidato a GenFill, compara la máscara con la RAW ampliada. Marca `genfill_confirmed: true` en el parche solo si la selección cruza trama, líneas del dibujo o un cambio de color que deba reconstruirse. Corrige máscaras que arrastren un borde por su margen. Si el fondo bajo la tinta es uniforme, ajusta la geometría o confirma el color en vez de usar GenFill. Un cruce de dos rellenos sólidos se resuelve ajustando sus máscaras.

Usa las referencias de RD indicadas por el usuario en el perfil de Hermanas Brujas. Una selección confirmada como RD que deba reconstruirse entera admite `cleaning_override: "genfill"` junto con `genfill_confirmed: true`. Revisa el color de la **tinta de las letras** contra la RAW, incluidos negro y blanco. Si el muestreo toma color de la ilustración, fija `text_color_override` con los tres canales RGB de la letra. Para un título con varios colores, distingue los bloques de color en capas editables y conserva su alineación en el PSD.

Para las frases de impacto fuera de globo como las dos de la página 034, selecciona `impacto_knewave` en Hermanas Brujas. Usar Knewave a 22 pt, interlineado de 20 pt y texto horizontal con giro de 0°, aunque el japonés esté en vertical. Ajusta el cuadro o los renglones para conservar el tamaño. En este perfil, Knewave siempre se usa en mayúsculas y con escala horizontal del 75 %.

En texto exterior, usa `typeo_rotation` para conservar la inclinación de la RAW en el typeo horizontal. Un ángulo positivo baja hacia la derecha y uno negativo sube. Usa `0` cuando el texto esté recto o solo siga la escritura vertical normal del original. Mide la línea de lectura y confirma el ángulo con la línea naranja de la vista.

Cuando una palabra de pincel roza el marco del globo, revisa también los lados que se ven limpios en la previsualización. Conserva las líneas continuas del contorno y del dibujo. Separa la tinta interior plana de los pocos puntos que requieren reconstrucción. Si un estilo se apoya en una interfaz, comprueba con la referencia del perfil cuáles rótulos pertenecen a la captura y cuáles van en cartelas traducidas.

## Comandos de PowerShell (modo paquete — ahorro de tokens)

Reserva de 3 a 4 páginas con `paquete --vista-unica`. `lectura_vista` reúne la RAW y los IDs. `limpieza_vista` se genera cuando hay alertas o GenFill. Mantén el paquete en PowerShell y muestra solo las rutas, hashes o unidades que vas a usar.

```powershell
$revision = New-Item -ItemType Directory -Path (Join-Path "$lote\.trabajo" ([guid]::NewGuid().ToString()))
$parche = Join-Path $revision.FullName 'parche.json'
$paquete = python revision_lote.py paquete "$lote" --carpeta $revision.FullName --limite 4 --esperar 30 --vista-unica | ConvertFrom-Json
```

Para cada página `$r` en `$paquete.pages`:
1. Abre `$r.lectura_vista` una sola vez. Recorre toda la RAW en orden narrativo para encontrar texto omitido. Resuelve cada ID de `ids_sin_etiqueta` con su `bbox` o con `vista --ids --recorte`. Si una letra o zona del dibujo necesita ampliación, usa `vista --raw --recorte` en coordenadas originales.
2. Abre `$r.limpieza_vista` cuando exista y verifica la tinta señalada y las áreas de GenFill.
3. Aplica cambios intermedios con `coverage_reviewed = $false` y **`--mantener-reserva --vista-dir $revision.FullName`**. Agrega `--recorte x0,y0,x1,y1` si puedes verificar el cambio y su entorno en esa región. La respuesta conserva la reserva y devuelve el nuevo `project_sha256`.
4. Para aprobar, aplica un único parche por página (o un bloque PowerShell para todas las páginas de la tanda) con `--validar-composicion`, que ya verifica internamente integridad de cuadros (misma validación que `comprobar.py`) y composición antes de guardar:

```powershell
$datos = @{
    base_sha256 = $r.project_sha256
    image_sha256 = $r.image_sha256
    reviewer = 'assistant'
    coverage_reviewed = $true
    changes = @($cambios)
}
[IO.File]::WriteAllText($parche, ($datos | ConvertTo-Json -Depth 32), [Text.UTF8Encoding]::new($false))
# Para cambios intermedios de geometría (coverage_reviewed = $false):
# python revision_lote.py aplicar "$($r.page)" "$parche" --token "$($r.token)" --mantener-reserva --vista-dir $revision.FullName
python revision_lote.py aplicar "$($r.page)" "$parche" --token "$($r.token)" --validar-composicion
```

Reutiliza el mismo revisor entre tandas del capítulo. Si se solicita revisar en paralelo, comparte las reglas esenciales, asigna páginas exclusivas y usa los estados de revisión para coordinar el cierre.

Si la cola viene vacía, consulta `$paquete.producer` y `$paquete.errors`. Mientras el productor siga activo, vuelve a esperar con `paquete`. Si se detuvo, retoma el mismo lote según `AGENTS.md`.

- `update` guarda `id`, `source_text` y `translation`. `approve` sirve para una unidad ya correcta y con texto completo. `delete` requiere `reason`. `add` requiere un ID nuevo, lectura, traducción y geometría de la RAW.
- Para `split`, indica una corrección de máscara para cada hijo y añade un `update` por cada ID nuevo después del `split` en el mismo parche. El comando limpia el texto heredado al separar y recalcula automáticamente `text_bbox` desde la máscara recortada de cada hijo cuando no se indica. Las cajas son `[x0,y0,x1,y1]` en píxeles originales, con extremo final exclusivo.
- `clean_residuals` acepta la lista de hashes `sha256` de avisos `tinta_residual` confirmados como tinta de texto para añadir `add_ink` y aprobar en una sola pasada (no puede compartir hashes con `retained_ink`).
- `--validar-composicion` comprueba la composición de todas las unidades de la página antes de guardar; si alguna desborda, devuelve todos los IDs afectados juntos y conserva la reserva para corregir con el mismo token.
- `aplicar` consume el token al guardar. Para volver a una página pendiente, usa `python revision_lote.py siguiente "$lote" --limite 1 --esperar 0 --prefijo "$paginaRelativa"`. Si ya había sido aprobada, añade `--reabrir`. Usa el token y el hash de la nueva reserva. Si la vista corregida está bien, aplica `changes = @()` con cobertura aprobada.
- Para interrumpir, ejecuta `python revision_lote.py liberar "$($r.page)" --token "$($r.token)"` solo con reservas propias todavía vigentes.
- Cuando termine el productor y todas las páginas queden aprobadas, ejecuta de inmediato `python preparar_final.py "$lote"` y entrega enseguida el comando de PowerShell que apunta al lanzador devuelto para que Photoshop empiece a trabajar. Acto seguido, **en paralelo mientras corre Photoshop**, actualiza el glosario del perfil y cierra cualquier tarea pendiente.
