# Perfil actual: revision nativa por cola

Los lotes nuevos usan revision_lote.py y entregan raw.png, texto.png,
geometria.png, deteccion.npz y revision.json, todos a resolucion original,
mas completo.json como control de publicacion e integridad.

Revisar solo paginas publicadas en paginas/, nunca .trabajo. Reservar 5 paginas
con siguiente --limite 5 --esperar 30; mirar primero la RAW y despues la vista
nativa generada temporalmente con vista. Consultar fichas por ID, no JSON completos.
Corregir con aplicar y hashes de version; liberar solo la reserva propia.
Esperar las siguientes paginas mientras lote.json indique running, y no confundir
paginas reservadas o bloqueadas con una cola terminada.

La skill local de este proyecto esta en
../work/personal-skills/revisar-lienzos/SKILL.md. Esta validada y probada localmente;
la instalacion personal automatica no pudo completarse por falta de acceso.
Se puede leer y aplicar directamente aqui sin afirmar que esta instalada.
Su contrato de datos y comprobador se encuentran en ese mismo directorio.

El formato anterior descrito debajo solo corresponde a exportaciones -Completo.
No mezclar sus nombres de archivo ni regenerar paginas ya revisadas para cambiar
su perfil. No se ha conectado un servicio de IA en segundo plano: la IA consume
esta cola desde una conversacion activa autorizada.

# Revisión visual y preparación para Photoshop 2025

**Regla de corrección: conservar el lienzo que entrega el detector.** La revisión
solo suma partes de texto omitidas o resta partes incorrectas. No sustituye
letras por un rectángulo, no rellena los huecos de los caracteres y no cambia
la forma de una máscara correcta. Cambiar un globo o su caja de typeo no altera
la máscara de texto. La galería muestra primero los contornos de las máscaras;
las áreas de traducción se consultan por separado.

La revisión rápida combina el texto en verde y el borde del globo en morado,
como referencia visual, en `revision_lienzos.png`. Las máscaras reales están
separadas: `lienzos/` contiene texto y `globos/` contiene un lienzo recortado
por globo; `globos.json` conserva sus coordenadas y el vínculo con cada texto.

En globos con picos, manchas, salpicaduras o bordes irregulares se selecciona
solo el cuerpo interior: círculo, óvalo o forma interior suave. No se persiguen
los adornos exteriores. El ajuste del interior no cambia la máscara del texto.

`mask_edits` registra los ajustes explícitos de cada unidad:

```json
[
  {"op":"remove", "polygon":[[10,10],[20,10],[20,20],[10,20]]},
  {"op":"add_ink", "polygon":[[50,10],[80,10],[80,60],[50,60]], "polarity":"dark", "threshold":165}
]
```

`add_ink` añade únicamente píxeles de tinta dentro de la zona revisada, con el
margen original; no pinta el rectángulo completo. `add_exact` añade un trazo
dibujado expresamente. `keep_inside` recorta una detección que mezcló texto y
dibujo, conservando la forma de los píxeles que permanecen. `text_polygon` es
metadato de la zona y ya no reemplaza la máscara.

| Geometría | Finalidad |
| --- | --- |
| `text_bbox`, `text_polygon` | Texto original, incluidos furigana y contornos. |
| `mask`, `clean_bbox` | Contorno y margen del detector, con adiciones/restas locales explícitas. |
| `balloon_polygon`, `balloon_mask` | Contorno/interior del globo, independiente de las letras. |
| `placement_bbox` | Cuadro contenedor de la traducción, verificado dentro del globo. |

En globos abiertos, con rayos o conectados al dibujo puede no existir un borde
cerrado recuperable. Se registra un **área interior conservadora**, sin presentar
esa aproximación como contorno exacto. Los exteriores llevan una caja más
amplia de typeo y una operación de limpieza localizada marcada para relleno
generativo. El difuminado se aplicará al ejecutar ese relleno, no al modificar
la máscara original. Los negros usan `solid_black`; los blancos `solid_white`.

## Cómo interviene la IA

El programa local no llama automáticamente a esta conversación ni incluye una
cuenta o clave de un modelo visual. Los lotes crean candidatos y archivos que
**yo puedo revisar desde esta conversación** cuando me indicas su carpeta.
Aquí ya se revisaron las 20 páginas del capítulo 34. No se envían páginas
a servicios externos desde el código.

1. El lote crea `proyecto_ps.json`, `revision_ps.jpg` y `solicitud_revision.json`.
2. La revisión visual contrasta la página completa con los contornos: busca
   omisiones, invasión del dibujo, SFX exteriores y diálogos conectados.
3. La IA genera una corrección JSON vinculada al hash de la imagen y del proyecto.
4. **Aplicar corrección IA** valida ese archivo. Permite agregar, ajustar,
   excluir o separar unidades, manteniendo identificadores para sus traducciones.
5. **Exportar plan PS** escribe `plan_photoshop.json` y la galería
   `revision_capitulo.html`. Las páginas pendientes no habilitan el plan.

Para lotes anteriores:

```powershell
python preparacion.py C:\ruta\lote --preparar
python preparacion.py C:\ruta\lote --correcciones C:\ruta\correcciones
```

Las correcciones repiten la estructura bajo `paginas`: por ejemplo,
`correcciones/cap01/001.jpg/correccion.json`. No apliques dos veces el mismo
archivo: la primera aplicación cambia el hash del proyecto.

## Protocolo de corrección

Parte de `solicitud_revision.json`, sin inventar los hashes:

```json
{
  "base_sha256": "HASH_DEL_PROYECTO_ACTUAL",
  "image_sha256": "HASH_DE_LA_IMAGEN",
  "reviewer": "assistant",
  "coverage_reviewed": true,
  "changes": [
    {"action": "approve", "id": "texto_0001"},
    {"action": "delete", "id": "texto_0002", "reason": "SFX fuera de globo"}
  ]
}
```

`update` corrige tipo, selección, cajas, polígonos, `mask_edits`, lectura o traducción.
`add` necesita ID nuevo y geometría completa. `split` necesita `children`, cada
uno con ID propio, máscara y área de typeo; elimina lecturas y traducciones
heredadas para evitar intercambiarlas. Las coordenadas son píxeles originales:
cajas `[x0,y0,x1,y1]` con final exclusivo y polígonos `[[x,y],…]`.

Las unidades no revisadas siguen pendientes aunque se marque la cobertura.
`coverage_reviewed` significa que se inspeccionó la página completa, incluidas
las zonas que el detector no propuso. No significa que el modelo haya aprendido.

## Salidas y reanudación

`mascara.png`, `lienzos/`, `lienzos.json` y `textos.json` son las salidas
corregidas. `mascara_ps.png` y `ps_mascaras/` son las selecciones para PS.
`deteccion_original.json` y `deteccion_original.npz` conservan solo la referencia
inicial, no la máscara final. La máscara editada ya incorpora el margen;
su formato indica `padding: 0` para no ampliarla dos veces.

Una página revisada de la misma imagen no se sobrescribe al cambiar detector
u opciones. `--rehacer` permite sustituirla expresamente. Si sus archivos están
dañados o modificados, el lote informa el error y conserva la corrección. Se
pueden reconstruir las máscaras desde `proyecto_ps.json` con `write_project`.

## Photoshop

Abre `photoshop/importar_areas.jsx` desde Archivo → Secuencias de comandos →
Explorar en Photoshop 2025. Selecciona el plan y una carpeta nueva de salida.
Crea duplicados, contornos y cuadros de **texto de párrafo**, guarda PSD de
preparación y cierra solo sus propios documentos. Los documentos del usuario
que ya estuvieran abiertos se conservan.

El importador prepara geometría: **todavía no ejecuta limpieza, traducción,
relleno generativo ni ajuste final de tipografía**. Las capas sin traducción
quedan ocultas y se identifican como pendientes. Una traducción añadida al JSON
se importa como borrador, sujeto a validación de tamaño, fuente y desbordes.
El JSX no se ejecutó en Photoshop en esta sesión.

`simulacion_relleno_solido.jpg` es una comprobación de máscaras blancas y negras,
no una página final. Los exteriores requieren redibujo. Títulos, autores y
anuncios excluidos del guion necesitan una etapa editorial aparte para quitarlos.
