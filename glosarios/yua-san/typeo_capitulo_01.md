# Yua-san · PSD corregidos del capítulo 1

Comparación directa de los 22 PSD finales editados manualmente (`01.webp`–`25.webp`, incluyendo las dobles `02+03` y `18+19`) en `trabajos/第1話_30028b6861/PSD finales` contra las composiciones originales de `6ebcf001e616c8f9/plan_typeo.json`.

- **Total de capas analizadas:** 119 unidades originales + 2 capas extra añadidas manualmente (`06.webp` `¿Guuten..?' y `11.webp` `Ugh...`).
- **Unidades editadas:** 47 (0 unidades eliminadas).
- **Resolución base del capítulo:** `1284 × 1844 px` (dobles `2568 × 1844 px`), `72 ppp`. Medidas normalizadas al `reference_width: 960` del perfil.

## Tabla calibrada de estilos (`@960 px`)

| Estilo | Fuente | Tamaño (`@960 px`) | Interlineado / Escala H | Uso observado en el cap. 1 |
| --- | --- | --- | --- | --- |
| `normal` | `CCVictorySpeechLower-Regular` | `22 pt` (rango `17–29 pt`) | `118 %` / `103 %` | Diálogo estándar. Penalizar guiones innecesarios (`composition_weights.hyphens: 0.45`). |
| `cuadro` | `CCVictorySpeechLower-Italic` | `24 pt` (antes `21 pt`) | `118 %` / `102 %` | Narración en recuadros blancos (subido ~+19 % en 7/8 cuadros editados). `hyphens: 0.45`. |
| `cuadro_amplio` *(nuevo)* | `CCVictorySpeechLower-Italic` | `33 pt` | `118 %` / `102 %` | Recuadros narrativos grandes en portadas o páginas dobles (`02.webp/texto_0002_a,b`). |
| `pensamiento` | `CCVictorySpeechLower-Italic` | `21 pt` (antes `18 pt`) | `119 %` / `103 %` | Monólogo o pensamiento radial (los 4 editados subieron a `19.2–26.3 pt`). |
| `enfasis` | `CCVictorySpeechLower-BdIt` | `27 pt` | `116 %` / `100 %` | Reacciones y afirmaciones cortas (`14.webp/0003,0004`, `24.webp/0001`). Añadir trazo blanco `6 px` `@1284` **solo** si cruza líneas cinéticas o arte. |
| `grito` | `CCVictorySpeechLower-BdIt` | `29 pt` (antes `22 pt`) | `117 %` / `100 %` | Grito estándar (`15.webp/texto_0014` *"¡Cui-dado!"* = `29.1 pt`). |
| `grito_grande` *(nuevo)* | `CCVictorySpeechLower-BdIt` | `52 pt` | `117 %` / `100 %` | Exclamación o sobresalto enorme (`20.webp/texto_0001` *"¡Ha-uuu!"* = `52.9 pt`). |
| `exterior` | `CCVictorySpeechLower-Italic` | `18 pt` | `116 %` / `103 %` | Texto fuera de globo estándar. Trazo blanco fijado en `outside_white_stroke_at_2000: 9.35` (`6 px` `@1284 px`). |
| `exterior_grande` *(nuevo)* | `CCVictorySpeechLower-BdIt` | `57 pt` | `116 %` / `103 %` | Línea exterior dramática de gran formato (`22.webp/texto_0002` *"Estuvo cerca..."* = `57.3 pt`, trazo blanco `6 px` `@1284`). |
| `romantico` *(nuevo)* | `DailyWALKER` | `57 pt` (rango `40–62 pt`) | `105 %` / `103 %` | Momentos clave, tiernos o *cool* de Yua (`14.webp/0001` `40.1 pt` `99.2%`, `18.webp/0001` `57.3 pt`, `18.webp/0002` `62.4 pt`). |
| `comentario_marginal` | `NeetsHandRegular` (`allow_neets_text: true`) | `20 pt` (rango `18–31 pt`) | `116 %` / `103 %` | Susurros y apartes en **formato oración**: `06.webp` `¿Guuten..?` (`30.5 pt`) y `20.webp/texto_0008_a` `¿Hacia eso todas las noches?` (`18.3 pt`, `-3.4°`). |

## Criterios aprendidos para próximos capítulos

1. **No degradar clases por espacio:** `06.webp/texto_0003` (`Yua Ayanokouji-san.`) se había pasado a `dialogo_compacto` y el editor la restauró a `CCVictorySpeechLower-Italic` (`cuadro`, `23.9 pt`). `14.webp/texto_0003,0004` se pasaron a `CCVictorySpeechLower-BdIt` (`enfasis`). Si un texto no cabe, ajustar el cuadro o sus renglones antes que cambiar su rol.
2. **Menos guiones y renglones mejor aprovechados:** el editor eliminó cortes evitables (`ESTU-DIANDO` → `ESTUDIANDO`, `PREOCU-PA` → `PREOCUPA`, `PANTA-LONES`/`DEMA-SIADO` → enteros) y agrupó líneas cortas (`UN POCO DE AIRE FRESCO`). Se aplicó `composition_weights.hyphens: 0.45` en `normal`, `cuadro` y `cuadro_amplio`.
3. **Símbolos y susurros:** mantener `♥` con `NeetsHandRegular` (`16.webp/texto_0005` en renglón aparte). Cuando un globo termine en un murmullo aparte (ej. `ぐーてん…？`), separarlo en su propia capa `comentario_marginal` (`NeetsHandRegular`, formato oración).
4. **Cobertura y texto:** incluir mini-globos de reacción como `うっ…` (`11.webp` → `Ugh...`, añadido manualmente a `22 pt` `@960`). En `25.webp/texto_0001` se ajustó *"dos chicos adorables"* → *"dos personas adorables"* (Yua es adulta).
5. **Tratamiento:** ambos son amigos y se **tutean normalmente** (confirmado por el editor desde el extra 0.5; en el cap. 1 Suguru usaba *"usted"*). Se conservan los honoríficos `Yua-san` y `Suguru-kun`.
