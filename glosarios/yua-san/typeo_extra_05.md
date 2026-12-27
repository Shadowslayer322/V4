# Yua-san · PSD corregidos del extra 0.5

Comparación de los 13 PSD finales (`001.jpeg.psd`–`013.jpeg.psd`; 10 con texto y 3 sin texto) en `trabajos/0.5_96477d4cb4/PSD finales` contra las composiciones originales de `fcc638205c7d5d64/plan_typeo.json`, medida con `aprender_typeo.py` y verificada con `psd_tools`.

- **Total de capas analizadas:** 33 unidades planeadas (`010`, `012` y `013` sin capas de texto).
- **Unidades editadas:** 32 (más `002.jpeg/texto_0003` duplicada conservando el nombre `texto_0002_TYPEO` para heredar el estilo `DulceChico`).
- **Resoluciones del lote:** `769–841 × 1199–1200 px`, `72 ppp`. Medidas normalizadas al `reference_width: 960` del perfil.

## Tabla calibrada de estilos observados (`@960 px`)

| Estilo / Nuevo nombre | Fuente | Tamaño (`@960 px`) | Interlineado / Escala H | Uso observado en el extra 0.5 |
| --- | --- | --- | --- | --- |
| `voz_yua` *(nuevo)* | `DulceChico` | `22 pt` (rango `22–25.1 pt`) | `84 %` (`81.9–86.4 %`) / `103 %` | Diálogos destacados / principales de Yua (9 capas en 6 págs.: `002/0002,0003`, `003/0001`, `006/0001,0002`, `007/0001`, `009/0002`, `011/0001_a,b`). **No** mezclar su interlineado (`83–84 %`) con `normal` (`CCVictorySpeechLower-Regular`, `118 %`). |
| `pensamiento_reaccion` *(nuevo)* | `CCSlaphappy` | `24 pt` (rango `21.0–26.4 pt`) | `93 %` (`91.6–94.6 %`) / `103 %` | Globos ondulados/radiales cómicos o de shock (`002/0004` `26.4 pt`, `004/0002` `21.0 pt`). Se conserva `pensamiento` (`CCVictorySpeechLower-Italic`) del cap. 1. |
| `cuadro_etiqueta` *(nuevo)* | `DKSnemand` | `25 pt` (rango `21.6–28.5 pt`) | `105 %` (`99.2–118 %`) / `102 %` | Etiqueta corta (`004/0008` `"De PREPARATORIA"`) y recuadro narrativo sobre tono translúcido (`011/0003`, con trazo blanco `3 px` `@841`). Se conserva `cuadro` (`CCVictorySpeechLower-Italic`) del cap. 1. |
| `exterior_knewave` *(nuevo)* | `Knewave` | `52 pt` (`52.5 pt`) | `96 %` (`96.1 %`) / `103 %` | Frase exterior dramática/impactante en formato oración con trazo blanco `5 px` (`005/0001`). Se conserva `exterior_grande` (`CCVictorySpeechLower-BdIt`) del cap. 1. |
| `normal` | `CCVictorySpeechLower-Regular` | `22 pt` | `118 %` / `103 %` | Diálogo estándar de Suguru y secundarios (`001`, `004`, `005`, `006`, `008`, `009`). |
| `normal` → cursiva puntual | `CCVictorySpeechLower-Italic` | `22 pt` | `118 %` / `103 %` | Reacción exaltada/incrédula en globo picudo (`009/0003`). |

## Criterios aprendidos para próximos capítulos

1. **No aplicar `aprender_typeo.py --aplicar` a ciegas en esta serie:** `aprendizaje_typeo.json` propuso `normal.leading_pct: 83.41` porque los 6 diálogos de Yua con `DulceChico` conservaron `balloon_type: "normal"`. Ese interlineado pertenece a `voz_yua` (`DulceChico`), mientras que `normal` (`CCVictorySpeechLower-Regular`) se mantiene en `118 %`.
2. **Voz propia de Yua (`voz_yua`):** usar `DulceChico` (`22–25 pt @960`, interlineado `84 %`, escala H `103 %`) en sus intervenciones principales/coquetas en primer plano; en burbujas breves de fondo o respuesta rápida el editor también aceptó `CCVictorySpeechLower-Regular`.
3. **Menos renglones y cajas mejor aprovechadas:** el editor agrupó sistemáticamente líneas cortas en menos renglones más anchos (`001/0008_a`, `002/0002`, `004/0003`, `004/0015`, `005/0001`, `009/0003`, `011/0001_b`, `011/0003`) y eliminó el guion en `002/0004` (`ATRE-VIDO...` → `ATREVIDO...`). En `003/0005` dejó la pausa `EH...` en su propia línea.
4. **Ajustes puntuales de texto a revisar/recordar:**
   - `004/0008`: `"Preparatoria"` → `"De PREPARATORIA"` (etiqueta corta con preposición).
   - `009/0005`: `"DAÑADOS"` → `"RAZGADOS"` *(ortografía correcta: **rasgados**; se registró en el glosario como `jeans rasgados`)*.
   - `005/0002`: `"¿DIJO ALGO?"` → `"¿DIJISTE ALGO?"` *(regla definitiva confirmada por el editor: ambos son amigos y se **tutean normalmente** de aquí en adelante, conservando `Yua-san` y `Suguru-kun`)*.
