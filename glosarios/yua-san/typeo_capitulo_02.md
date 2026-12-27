# Yua-san · PSD corregidos del capítulo 2 (`第2話`)

Comparación de los 24 PSD finales editados manualmente (`01.webp.psd`–`24.webp.psd`) en `trabajos/第2話_dae98c620f/PSD finales` contra las composiciones originales de `0c8e23b5f6ae345b/plan_typeo.json`, complementada con las correcciones expresas del editor.

- **Resolución base del capítulo:** `1284 × 1844 px`, `72 ppp`. Medidas normalizadas al `reference_width: 960` del perfil.
- **Unión de página doble corregida:** `20.webp` y `21.webp` **son una ilustración doble** continua de fondo claro (`std=0.129/0.151`, `corr=0.594`, `mae=0.064`, `overlap<0.8=0.110`, `soft_overlap<0.92=0.324`). Se mejoró `lotes.py` (`plan_pages`) con la rama `bright_spread` para detectarlas automáticamente.
- **Informe COM:** `aprender_typeo.py` generó `aprendizaje_typeo.json` (87 diferencias detectadas); los tamaños efectivos se midieron considerando la matriz de transformación (`transform`) con `psd_tools` porque Photoshop escala cuadros con *Transformación libre*.

## Reglas obligatorias y estilos calibrados (`@960 px`)

| Estilo | Fuente | Tamaño (`@960 px`) | Interlineado / Escala H | Regla confirmada tras cap. 2 |
| --- | --- | --- | --- | --- |
| `cuadro` | **`DKSnemand`** *(obligatoria)* | `25 pt` | `96 %` / `100 %` | **Nunca** usar `CCVictorySpeechLower-Italic` en cuadros de texto/narrativos; siempre `DKSnemand`. `uppercase: true`, `exact_font: true`, `hyphens: 0.45`. |
| `cuadro_amplio` | **`DKSnemand`** *(obligatoria)* | `35 pt` | `97 %` / `100 %` | Recuadros narrativos amplios en portadas o páginas dobles. `uppercase: true`, `exact_font: true`, `hyphens: 0.45`. |
| `voz_yua` | `DulceChico` | `31 pt` *(mediana `31.6`, rango `23.9–48.9 pt` en 24 capas)* | `84 %` / `103 %` | **Uso selectivo:** NO es la fuente por defecto de Yua. Cuando Yua habla o grita normalmente usa `normal` (`CCVictorySpeechLower-Regular`) o `grito` (`CCVictorySpeechLower-BdIt`). Reservar `DulceChico` solo para momentos de genialidad, coqueteo, romance o poses donde realmente encaje. |
| `comentario_marginal` | `NeetsHandRegular` (`allow_neets_text: true`) | `26 pt` *(rango `20–35 pt`)* | `116 %` / `103 %` | Comentarios extra, susurros y **textos cortos fuera de globo** (ej. `04.webp/0010_a,b` *"Hola." / "Sí, Hola."* a `35.1 / 28.7 pt`, `24.webp/0008_a` *"¡Muchas gracias!"* a `29.0 pt`), en formato oración. |
| `pensamiento_reaccion` | `CCSlaphappy` | `28 pt` *(cap. 2: `30.6–31.7 pt`)* | `93 %` / `103 %` | Globos ondulados/radiales cómicos o de shock (`08.webp/0002`, `14.webp/0009`). |
| `normal` | `CCVictorySpeechLower-Regular` | `22 pt` | `118 %` / `103 %` | Diálogo estándar de Suguru, secundarios y diálogos normales de Yua. |
| `pensamiento` | `CCVictorySpeechLower-Italic` | `21 pt` | `119 %` / `103 %` | Monólogo o pensamiento interior estándar. |
| `grito` / `grito_grande` | `CCVictorySpeechLower-BdIt` | `29 pt` / `52 pt` | `117 %` / `100 %` | Gritos estándar y de gran impacto (incluidos los gritos normales de Yua). |
| `enfasis` | `CCVictorySpeechLower-BdIt` | `27 pt` | `116 %` / `100 %` | Reacciones y afirmaciones cortas (`24.webp/0007` *"¡AH!"*). |
| `romantico` | `DailyWALKER` | `57 pt` | `105 %` / `103 %` | Momentos clave, tiernos o *cool* de Yua (`18.webp/0001` `46.9 pt`). |
| `exterior_knewave` | `Knewave` | `52 pt` *(cap. 2: `65.9 pt`)* | `96 %` / `103 %` | Frase exterior impactante en formato oración (`12.webp/0007`). |

## Otros recursos editoriales observados en cap. 2

- **Carteles y promociones (`08.webp`):** `CCSavageSword-Regular` (`48.5 pt @960`) para título del reto, `DKJalebi` (`27.4 pt @960`) para subtítulo y `CCSignLanguage-Regular` (`27.2 pt @960`) para la franja de premio.
- **Notas al pie (`02.webp`):** `Mywriting` (`14.8 pt @960`) para acotación cultural *(Jagariko es una marca japonesa de palitos de papa)*.
- **Portada (`03.webp`):** `CCSignLanguage-Regular` (`35.7 pt @960`) para rótulo vertical `CAPÍ` / `TULO`.
- **Composición:** el editor volvió a agrupar líneas cortas (`02/0002,0006`, `04/0002_a,b,0003`, `07/0002,0008_b,0014`, `09/0007,0008`, `11/0001,0002`, `21/0004,0008`, `23/0003`) y conservó el tuteo mutuo (`Yua-san` / `Suguru-kun`).

## Mejoras aplicadas al motor a partir del cap. 2

1. **Detección de dobles claras (`lotes.py` → `plan_pages`):** añadida la rama `bright_spread` (`overlap >= 0.09`, `soft_overlap >= 0.25`, `corr >= 0.57`, `mae <= 0.09`), validada en `Yua-san` (`20+21` de `第2話`, `02+03` y `18+19` de `第1話`) y en los demás lotes sin falsos positivos (`hizuki 6` `0352+0353`, `MAKAI TENRYOU 2` `022+023`, `SILVER MOUNTAIN 67` `008+009`).
2. **Limpieza: menos falsos GenFill en globos blancos (`fondo_globo.py` y `limpieza_ps.py`):**
   - `verificar_fondo_local` incorpora un anillo ceñido (`7×7` e inmediato `3×3`) con guardia anti-trazo pegado (`>12 px`) para que líneas radiales periféricas en globos blancos no disparen GenFill.
   - `split_local_solid` tolera roces diminutos aislados (`<=6 px`) en el halo del `padding` manteniendo GenFill ante trazos o tramas reales.
   - Resultado directo en `第2話`: reducción de `27` a `22` unidades GenFill (rescatadas a relleno sólido `06/0006`, `08/0002`, `08/0010`, `13/0010` y `19/0008`, conservando intactos todos los cintillos, carteles y textos sobre dibujo real).
