# MIKADONO · Guía de fuentes y estilo de typeo (capítulos 228–231 corregidos)

Referencia vigente del perfil **`MIKADONO`**, consolidada tras revisar los 76 PSD finales editados manualmente de *Mikadono Sanshimai wa Angai, Choroi.* (capítulos 228, 229, 230 y 231) en `trabajos/MIKA_283b31e6f8/PSD finales` y las exportaciones en `C:\Users\USER\Desktop\SCAN\MIKADONO`.

- **Resolución base analizada:** `1114 × 1600 px` (página simple, 75 PSD) y `2228 × 1600 px` (doble, 1 PSD).
- **Ancho de referencia del perfil:** `reference_width: 960` (unificado con `mayonaka` y `Yua-san`).
- **Referencia anterior:** [typeo_muestra_228.md](typeo_muestra_228.md) (histórico `reference_width: 800`, familia `SpinnerRackBB`/`ToughAsNailsBB-Bold`/`ClaireHand-Bold`, reemplazada por las reglas vigentes).

## Reglas base solicitadas

1. **Cuadros de texto / cartelas narrativas (`cuadro`, `cuadro_amplio`):** obligatoriamente **`DKSnemand`** (igual que en `Yua-san`, confirmado en `229/002`, `229/006` y `230/023`).
2. **Textos simples, gritos y exteriores:** mismos estilos y medidas de **`mayonaka`** (`CCVictorySpeechLower-Regular`, `CCVictorySpeechLower-Italic`, `CCVictorySpeechLower-BdIt`, `CCTimSaleBrush` y `NeetsHandRegular` con `allow_neets_text: true`).
3. **Fuentes adicionales añadidas en los PSD 228–231:** incorporadas como estilos dedicados en `perfiles_manga_local.json` con las medidas calibradas `@960 px`.

## Estilos base (`@960 px`)

| Estilo | Fuente PostScript | Tamaño (`@960 px`) | Interlineado / Escala H | Caso / Color / Trazo | Origen y uso |
| --- | --- | --- | --- | --- | --- |
| `normal` | `CCVictorySpeechLower-Regular` | `22 pt` | `118 %` / `103 %` | MAYÚSCULAS · `[0,0,0]` | Igual a `mayonaka` · diálogo estándar. |
| `dialogo_compacto` | `CCVictorySpeechLower-Regular` | `18 pt` | `115 %` / `103 %` | MAYÚSCULAS · `[0,0,0]` | Igual a `mayonaka` · globos densos o pequeños. |
| `dialogo_amplio` | `CCVictorySpeechLower-Regular` | `31 pt` | `119 %` / `103 %` | MAYÚSCULAS · `[0,0,0]` | Igual a `mayonaka` · réplicas breves amplias. |
| `pensamiento` | `CCVictorySpeechLower-Italic` | `18 pt` | `119 %` / `103 %` | MAYÚSCULAS · `[0,0,0]` | Igual a `mayonaka` · monólogo interior. |
| `pensamiento_recto` | `CCVictorySpeechLower-Regular` | `18 pt` | `119 %` / `103 %` | MAYÚSCULAS · `[0,0,0]` | Igual a `mayonaka` · monólogo tranquilo recto. |
| `nube` | `CCVictorySpeechLower-Regular` | `22 pt` | `118 %` / `103 %` | MAYÚSCULAS · `[0,0,0]` | Globo ondulado estándar. |
| `negro` | `CCVictorySpeechLower-Regular` | `20 pt` | `118 %` / `103 %` | MAYÚSCULAS · `[255,255,255]` | Igual a `mayonaka` · globo negro. |
| `cuadro` | **`DKSnemand`** *(obligatoria)* | `25 pt` | `96 %` / `100 %` | MAYÚSCULAS · `[0,0,0]` · `hyphens: 0.45` | Igual a `Yua-san` · cartelas narrativas (`229/002`, `229/006`, `230/023`). |
| `cuadro_amplio` | **`DKSnemand`** *(obligatoria)* | `35 pt` | `97 %` / `100 %` | MAYÚSCULAS · `[0,0,0]` · `hyphens: 0.45` | Igual a `Yua-san` · cartelas narrativas amplias. |
| `grito` | `CCVictorySpeechLower-BdIt` | `22 pt` | `117 %` / `100 %` | MAYÚSCULAS · `[0,0,0]` | Igual a `mayonaka` · gritos estándar. |
| `enfasis` / `enfasis_italico` | `CCVictorySpeechLower-BdIt` | `27 pt` | `116 %` / `100 %` | MAYÚSCULAS · `[0,0,0]` | Igual a `mayonaka` · declaraciones firmes / énfasis (`enfasis_italico` mantenido como alias compatible). |
| `impacto` | `CCVictorySpeechLower-BdIt` | `34 pt` | `112 %` / `102 %` | MAYÚSCULAS · `[0,0,0]` | Igual a `mayonaka` · reacciones cortas fuertes. |
| `grito_intenso` | `CCTimSaleBrush` | `96 pt` (`min 54`) | `91 %` / `56 %` | MAYÚSCULAS · `[0,0,0]` | Igual a `mayonaka` · gritos de pincel. |
| `grito_pincel_grande` | `CCTimSaleBrush` | `126 pt` (`min 79`) | `92 %` / `56 %` | MAYÚSCULAS · `[0,0,0]` | Igual a `mayonaka` · alaridos gigantes de pincel. |
| `exterior` | `CCVictorySpeechLower-Italic` | `18 pt` | `116 %` / `103 %` | MAYÚSCULAS · `[0,0,0]` · trazo blanco `3 px` | Igual a `mayonaka` · texto flotante fuera de globo. |
| `exterior_grande` | `CCVictorySpeechLower-BdIt` | `34 pt` | `112 %` / `100 %` | MAYÚSCULAS · `[0,0,0]` · trazo blanco `4 px` | Exteriores de mayor énfasis o peso emocional. |
| `comentario_marginal` | `NeetsHandRegular` | `20 pt` | `116 %` / `103 %` | Formato oración · `[0,0,0]` · trazo blanco `3 px` | Igual a `mayonaka` (`allow_neets_text: true`) · murmullos, apartes y reacciones cómicas fuera de globo (`228/014`, `228/016`, `229/002`, `229/006`, `229/007`, `229/008`, `229/009`, `229/012`, `231/010`, `231/018`). |

## Fuentes adicionales incorporadas desde los PSD 228–231 (`@960 px`)

| Estilo | Fuente PostScript | Tamaño (`@960 px`) | Interlineado / Escala H | Caso / Trazo | Cuándo usarla y ejemplos observados |
| --- | --- | --- | --- | --- | --- |
| `titulo_capitulo` | `BerkshireSwash-Regular` | `38 pt` (`min 22`) | `108 %` / `96 %` | Formato oración · trazo blanco `3 px` · `force_horizontal` | Títulos de capítulo en portada/inicio (`228/001`, `229/001`, `230/001`, `231/001`: `Home.228 ¡Tú puedes!`, `Home.230 ¡Corre, corre!`, `Home 231: La encrucijada de Miwa`). |
| `declaracion_knewave` | `Knewave` | `49 pt` (`min 28`) | `91 %` / `70 %` | MAYÚSCULAS (`FontCaps=2`) | Declaraciones decisivas o emocionales destacadas (`228/009` *Vine a decirte "¡tú puedes!"*, `229/012`, `230/019` *¿Podrías... esperar por mí?*, `231/015`). |
| `emocion_temblorosa` | `KomikaBoo` | `23 pt` (`min 16`) | `94 %` / `100 %` | Formato oración | Timidez, sonrojo, gratitud o nerviosismo cómico (`229/012` *¿N-No se pudo...?*, `229/016` *De verdad, muchas gracias a todos...*, `231/009` *¡N-No estoy sonrojada!*). |
| `confesion_suave` | `LadyNature` | `38 pt` (`min 22`) | `89 %` / `100 %` | Formato oración | Confesiones sinceras, ternura o admiración emotiva (`230/015` *La verdad es que me gustaba todo de ti.*, `231/011` *¡Es tan genial...!*, `231/016` *¡Lo lograste, Miwa!*). |
| `animo_comico` | `CCSlaphappy` | `31 pt` (`min 18`) | `94 %` / `100 %` | Formato oración | Entusiasmo, chiste o reacciones cómicas (`228/005` *¡Vamos a animar a Urara!*, `228/014` *Qué exagerado.*, `229/001`, `229/015`). |
| `anuncio_energetico` | `KomikaSlick` | `31 pt` (`min 18`) | `92 %` / `75 %` | Formato oración | Exclamaciones alegres rápidas (`228/017` *¡...Ya acabé!*, *¡Kazuki-san!*). |
| `proclama_dramatica` | `FawnScript` | `42 pt` (`min 24`) | `94 %` / `100 %` | MAYÚSCULAS (`FontCaps=2`) | Proclamas solemnes o dramáticas (`231/008` *Esto será una encrucijada para ti, ¡y también para el mundo del shogi!*). |
| `suspiro_admiracion` | `CCBryanTalbot` | `23 pt` (`min 16`) | `108 %` / `75 %` | Formato oración | Suspiros o elogios suaves (`231/011` *Ese encanto adulto...*). |
| `sfx_grito` | `CCShoutOut-Bold` | `96 pt` (`min 40`) | `94 %` / `100 %` | MAYÚSCULAS | Gritos/SFX gigantes sobre ilustración (`229/014` *¡KYAAAAAA!*). |

## Estilos utilitarios conservados (`@960 px`)

| Estilo | Fuente PostScript *(respaldos)* | Tamaño (`@960 px`) | Interlineado / Escala H | Caso / Uso |
| --- | --- | --- | --- | --- |
| `formal` | `NewEraCasualRegular` *(`ArialNarrow-Bold`)* | `25 pt` (`min 17`) | `92 %` / `88 %` | MAYÚSCULAS · parlamentos formales y globos/cartelas achaflanadas/octogonales (13 capas, incl. `231/018`). |
| `manuscrito` | `SegoeScript` *(`BadScript-Regular`)* | `29 pt` (`min 17`) | `110 %` / `100 %` | Formato oración · subtítulos cursivos suaves (`~hace unos días~`). |
| `ficha_personaje` | `FranklinGothic-Medium` *(`Helvetica-Condensed`, `Roboto-Medium`)* | `25 pt` (`min 16`) | `120 %` / `88 %` | MAYÚSCULAS · recuadros de presentación de personaje. |
| `chat_mensaje` | `HelveticaNeue-Medium` *(`Roboto-Medium`, `ArialMT`)* | `30 pt` (`min 16`) | `115 %` / `100 %` | Formato oración · mensajes de pantalla o chat. |
| `rotulo` | `Georgia` *(`TimesNewRomanPSMT`)* | `30 pt` (`min 17`) | `115 %` / `100 %` | Formato oración · letreros, tarjetas o empaques serif. |
| `editorial_margen` | `DINNextW1G-Heavy` *(`Roboto-Bold`, `FranklinGothic-Medium`)* | `31 pt` (`min 17`) | `110 %` / `92 %` | MAYÚSCULAS · reclamos editoriales (solo si se decide conservar; **por defecto limpiar sin traducir**). |
| `nota_traduccion` | `FranklinGothic-Medium` *(`Roboto-Bold`)* | `14 pt` (`min 11`) | `110 %` / `94 %` | MAYÚSCULAS · notas pequeñas en margen, `force_horizontal: true`. |

## Reglas editoriales, glosario y limpieza confirmadas

- **Glosario corregido:** **`三帝` → `Las Tres Emperatrices`** (confirmado en `228/017` y `229/016`, reemplazando `Las Tres Soberanas`).
- **Títulos de capítulo:** usar formato **`Home.NNN Título`** (o `Home NNN: Título`) en `BerkshireSwash-Regular`; no usar `Capítulo NNN.`.
- **Limpieza editorial:** limpiar **sin traducir** los reclamos de revista, resúmenes `前号まで` y cierres editoriales (`editorial_margen`); en los caps. 228–230 el editor retiró las 9 capas editoriales generadas.
- **Globos conectados y puntuación:** separar en capas independientes dos frases distintas aunque compartan contorno (`228/014`, `229/003`, `229/010`, `229/011`, `229/016`, `229/017`, `231/010`). Omitir raya inicial `—` innecesaria en pensamientos (`228/005`).
- **Cobertura de glifos verificada:**
  - `DKSnemand`: **carece de `…` y `~`** — usar siempre `...` (tres puntos ASCII).
  - `NeetsHandRegular`: **carece de `ü` y `Ü`** — mantener restringida a `comentario_marginal` (`allow_neets_text: true`).
  - El resto de las fuentes principales tienen cobertura española completa (`áéíóúüñÁÉÍÓÚÜÑ¡¿…~-0-9`).
