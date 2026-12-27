# monstruo · Referencia de typeo del capítulo 1

Usa estos criterios para imitar con fidelidad el estilo de rotulación del capítulo 1 (`C:\Users\USER\Downloads\Chapter 1\Chapter 1`, 34 páginas en 1115 × 1600 px y página 4 doble en 2230 × 1600 px). El catálogo normaliza la escala con `reference_width: 1115`. Consulta las capturas de referencia en [muestras_capitulo_01.png](muestras_capitulo_01.png).

| Estilo | Uso y muestra | Fuente PostScript | Tamaño @1115 px | Interlineado | Escala H | Color / Contorno |
| --- | --- | --- | --- | --- | --- | --- |
| `normal` | Diálogo estándar en óvalos blancos (pág. 3, 5, 6, 7, 9, 13, 29, 34). | `MeanwhileCC` (respaldo `MeanwhileRegular`) | 29 pt (`min_size_pt: 15`) | 104 % | 103 % | `[0, 0, 0]` |
| `dialogo_compacto` | Réplicas pequeñas, apartes o globos densos (pág. 9, 10, 12, 14, 29). | `MeanwhileCC` (respaldo `MeanwhileRegular`) | 18 pt (`min_size_pt: 13`) | 108 % | 105 % | `[0, 0, 0]` |
| `dialogo_amplio` | Frases cortas con aire en globos grandes (pág. 3, 7). | `MeanwhileCC` (respaldo `MeanwhileRegular`) | 36 pt (`min_size_pt: 22`) | 102 % | 103 % | `[0, 0, 0]` |
| `pensamiento` | Monólogo interior o pensamiento (pág. 23, 24). Firma visual clave en tinta gris oscura. | `MeanwhileCC` (respaldo `MeanwhileRegular`) | 25 pt (`min_size_pt: 16`) | 105 % | 103 % | `[85, 85, 85]` |
| `nube` | Diálogo en globo ondulado (pág. 30). | `MeanwhileCC` (respaldo `MeanwhileRegular`) | 29 pt (`min_size_pt: 15`) | 104 % | 103 % | `[0, 0, 0]` |
| `negro` | Globo negro con tinta blanca. | `MeanwhileCC` (respaldo `MeanwhileRegular`) | 29 pt (`min_size_pt: 15`) | 104 % | 103 % | `[255, 255, 255]` |
| `exterior` | Aparte o diálogo breve fuera de globo (pág. 12). | `MeanwhileCC` (respaldo `MeanwhileRegular`) | 21 pt (`min_size_pt: 13`) | 106 % | 103 % | `[0, 0, 0]`, contorno exterior automático (`outside_white_stroke_at_2000: 6`) |
| `enfasis` | Declaración firme o enfática en óvalo/globo (pág. 8, 22, 24, 25). | `Knewave` | 40 pt (`min_size_pt: 22`) | 105 % | 80 % | `[0, 0, 0]` |
| `grito` | Exclamación o grito estándar (pág. 6, 8, 12). | `Knewave` | 55 pt (`min_size_pt: 26`) | 103 % | 62 % | `[0, 0, 0]` |
| `grito_condensado` | Grito o revelación verticalmente condensada en globo alto (pág. 16, 21, 32, 36). | `Knewave` | 78 pt (`min_size_pt: 32`) | 100 % | 46 % | `[0, 0, 0]` |
| `grito_intenso` | Impacto gigante o frase clave de gran formato (pág. 20, 27). | `Knewave` | 112 pt (`min_size_pt: 54`) | 96 % | 52 % | `[0, 0, 0]` |
| `exterior_enfasis` | Frase enfática fuera de globo sobre dibujo o trama (pág. 12). | `Knewave` | 28 pt (`min_size_pt: 18`) | 104 % | 75 % | `[0, 0, 0]`, `stroke_white_px: 4` |
| `rotulo_panel` | Banner o rótulo de presentación dentro de viñeta (`LAS PROBLEMÁTICAS`, pág. 15). | `Knewave` | 88 pt (`min_size_pt: 42`) | 95 % | 54 % | `[0, 0, 0]`, `stroke_white_px: 4` |
| `cuadro` | Cartela narrativa rectangular (pág. 3, 5, 11, 23). | `BebasNeue` | 39 pt (`min_size_pt: 22`) | 85 % | 99 % | `[0, 0, 0]` |
| `etiqueta` | Etiquetas de comparativa, cuadros o formularios (pág. 10, 14, 18). | `BebasNeue` | 28 pt (`min_size_pt: 16`) | 86 % | 98 % | `[0, 0, 0]` |
| `exterior_narracion` | Narración suelta fuera de globo (pág. 24). | `BebasNeue` | 26 pt (`min_size_pt: 16`) | 88 % | 98 % | `[0, 0, 0]`, `stroke_white_px: 4` |
| `cierre_capitulo` | Frase editorial de cierre del capítulo (`UNA TORMENTA SE ACERCA...`, pág. 36). | `HotPotatoRegular` | 63 pt (`min_size_pt: 32`) | 92 % | 100 % | `[0, 0, 0]`, `stroke_white_px: 4` |
| `manuscrito` | Anotaciones escritas a mano en formularios o carteles (pág. 18, 36). | `ClaireHand-Bold` (respaldo `CCDearDiary-Totally`, `MeanwhileCC`) | 22 pt (`min_size_pt: 13`) | 108 % | 95 % | `[0, 0, 0]` |
| `titulo_capitulo` | Titular de portada a color (pág. 4: `UNA NUEVA HISTORIA`). | `BebasNeue` | 95 pt (`min_size_pt: 36`) | 92 % | 80 % | `[255, 130, 80]`, `stroke_black_px: 4` |

## Reglas tipográficas y editoriales

- **Mayúsculas obligatorias (`uppercase: true`)**: todos los estilos del perfil van en MAYÚSCULAS. `MeanwhileCC`, `BebasNeue` y `HotPotatoRegular` son nativamente all-caps y `Knewave` exige mayúsculas para replicar el trazo del capítulo 1.
- **Pensamientos en gris oscuro**: conservar `RGB [85, 85, 85]` (`#555555`) en `pensamiento` para mantener el contraste característico frente al diálogo normal negro (`[0, 0, 0]`).
- **Puntuación expresiva**: usar combinaciones fieles al capítulo 1: `'¡¿...?!'` (sorpresa), `'¡¡...!!'` (alarido/declaración), `'¡¡¿...?!!'` (reacción cómica exagerada), puntos suspensivos `'...'`, tilde `'~'` en cierres juguetones o cantados (`¡SENSEI~!`, `ASÍ~`, `JIMI-SENSEI~`) y tartamudeo con guion (`S-SÍ...`, `Q-QUÉ...`).
- **Comillas**: evitar `'«»'` en `MeanwhileCC` porque esa fuente no incluye comillas angulares; usar comillas rectas `"` o emplear `BebasNeue` cuando sea una cita de cartel.
- **Honoríficos**: conservar los honoríficos japoneses confirmados en el capítulo (`-sensei`, `-san`, `-chan`).
- **Guionado de renglones**: mantener enteras las palabras de hasta tres sílabas. Solo dividir por sílabas palabras de cuatro o más cuando el espacio del globo lo requiera, siempre con guion `-` visible al final del renglón.
- **Contorno exterior**: `outside_white_stroke_at_2000: 6` (~3.35 px a 1115 px) en `exterior` para escalar proporcionalmente a la resolución de entrega. En `exterior_enfasis`, `exterior_narracion`, `rotulo_panel` y `cierre_capitulo` se fija `stroke_white_px: 4`.

## Limpieza, SFX y portada

- **Preservar SFX del dibujo**: no limpiar ni re-typear onomatopeyas japonesas integradas en el arte (`クスクス`, `ざわっ…`, `フッ`, `うーむ…`, `ゴゴゴゴ`, `ボソッ…`, `ホッ…`).
- **Preservar globos de solo signos**: no limpiar ni re-typear globos que solo contienen puntuación (`……`, `…？`, `!?`, `...`).
- **Carteles de fondo vs. narrativos**: preservar los carteles ambientales no narrativos (pizarrón `自見太郎`, placa `職員室`, fachada `堂心陽産婦人科` en plano general). Traducir y rotular los carteles narrativos clave, como el cartel de puerta (pág. 16), los formularios del Instituto Femenino Kien (pág. 16 y 18) y el rótulo de clínica en el cierre (pág. 36: `CLÍNICA DE GINECOLOGÍA OBSTETRICIA DŌSHIN`).
- **Portada a color (pág. 4)**: el original usa degradado coral-naranja (`#FF6B5B` → `#FF9E44`) con contorno negro. El motor coloca `titulo_capitulo` en naranja `[255, 130, 80]` con `stroke_black_px: 4` como base editable para ajustar el degradado en Photoshop si hace falta.
- **Símbolos**: `NeetsHandRegular` queda reservada solo como fuente de símbolos (`♡♥♪★☆`) en `font_options.symbol_font`, nunca como fuente principal.
