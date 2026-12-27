# MIKADONO · Guía de fuentes y estilo de typeo (muestra cap. 228)

Referencia base del perfil **`MIKADONO`**, calibrada a partir de las 18 páginas de la muestra oficial en inglés de *Dealing with Mikadono Sisters Is a Breeze* (*Mikadono Sanshimai wa Angai, Choroi.*), capítulo 228:

- **Carpeta de muestra:** `C:\Users\USER\Downloads\home. 228 _ Dealing with Mikadono Sisters Is a Breeze _ Weeb Central`
- **Páginas analizadas:** `imgi_3_0228-002.png` a `imgi_20_0228-019.png` (18 páginas, `800 × 1148 px`)
- **Ancho de referencia del perfil:** `reference_width: 800`
- **Edición de referencia:** rotulado Shogakukan / VIZ Manga
- **Cobertura en español:** todas las fuentes principales y respaldos fueron verificados como instalados y con soporte completo de `áéíóúüñÁÉÍÓÚÜÑ¡¿~…"' - 0-9`.

## Tabla de estilos calibrados (`@800 px`)

| Estilo | Uso y muestra (cap. 228) | Fuente PostScript *(respaldos)* | Tamaño (`@800 px`) | `min_size_pt` | Interlineado | Escala H | Caso / Color / Trazo |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `normal` | Diálogo estándar en óvalos blancos (p.002 *MAN, YOU'RE ALMOST...*, p.003 *THINK YOU CAN GO AGAIN?*, p.017). | `SpinnerRackBB` *(`CCWildWordsInt-Roman`)* | 26 pt | 16 pt | 94 % | 100 % | Formato oración · `[0,0,0]` |
| `dialogo_compacto` | Réplicas pequeñas o globos densos (p.017 diálogo aeropuerto). | `SpinnerRackBB` *(`CCWildWordsInt-Roman`)* | 19 pt | 14 pt | 92 % | 100 % | Formato oración · `[0,0,0]` |
| `dialogo_amplio` | Réplicas cortas en globos amplios (p.012, p.018). | `SpinnerRackBB` *(`CCWildWordsInt-Roman`)* | 34 pt | 22 pt | 94 % | 100 % | Formato oración · `[0,0,0]` |
| `pensamiento` | Monólogo interior o globo de pensamiento con cola de burbujas (p.003 *GUESS THIS IS MY LIMIT...*, p.006, p.007, p.016). | `SpinnerRackBB-Italic` *(`CCWildWordsInt-Italic`)* | 24 pt | 16 pt | 92 % | 100 % | Formato oración · `[0,0,0]` |
| `cuadro` | Cartelas rectangulares de narración (p.003 *I KEPT AT IT...*, *I JUST DECIDED...*, p.004). | `SpinnerRackBB-Italic` *(`CCWildWordsInt-Italic`)* | 23 pt | 16 pt | 90 % | 100 % | Formato oración · `[0,0,0]` |
| `cuadro_amplio` | Cartelas narrativas grandes (p.004 *THE SKY I'D LOOK UP AT...*). | `SpinnerRackBB-Italic` *(`CCWildWordsInt-Italic`)* | 29 pt | 20 pt | 92 % | 100 % | Formato oración · `[0,0,0]` |
| `enfasis_italico` | Sorpresas y exclamaciones ligeras en cursiva gruesa (p.002 *SHIKA-TANI!*, p.015 *HE LEFT?*). | `SpinnerRackBB-BoldItalic` *(`CCWildWordsInt-BoldItalic`)* | 34 pt | 20 pt | 96 % | 100 % | Formato oración · `[0,0,0]` |
| `enfasis` | Declaraciones firmes y carga emocional media (p.010 *THAT'S WHY I CAME TO TELL YOU...*, p.016 *...YOU'RE GONNA LOSE...*). | `ToughAsNailsBB-Bold` *(`ActionFigureBB-Bold`, `CCShoutOut-Bold`)* | 34 pt | 20 pt | 98 % | 84 % | Formato oración · `[0,0,0]` |
| `grito` | Gritos fuertes y réplicas decisivas (p.003 *YES, COACH!*). | `ToughAsNailsBB-Bold` *(`ActionFigureBB-Bold`, `CCShoutOut-Bold`)* | 52 pt | 26 pt | 98 % | 82 % | Formato oración · `[0,0,0]` |
| `grito_intenso` | Gritos gigantes de clímax o globo completo (p.007 *YOU GOT THIS!!*, p.013 *I STILL TOTES LOVE HIM!!!*). | `ToughAsNailsBB-Bold` *(`ActionFigureBB-Bold`, `CCShoutOut-Bold`)* | 74 pt | 38 pt | 100 % | 80 % | Formato oración · `[0,0,0]` |
| `formal` | Parlamentos formales o de mayordomo en globos achaflanados/octogonales (p.015 *MASTER EIJI...*). | `NewEraCasualRegular` *(`ArialNarrow-Bold`, `SpinnerRackBB`)* | 21 pt | 14 pt | 92 % | 88 % | MAYÚSCULAS · `[0,0,0]` |
| `nube` | Globo ondulado de diálogo normal. | `SpinnerRackBB` *(`CCWildWordsInt-Roman`)* | 26 pt | 16 pt | 94 % | 100 % | Formato oración · `[0,0,0]` |
| `negro` | Globo negro con tinta blanca. | `SpinnerRackBB` *(`CCWildWordsInt-Roman`)* | 26 pt | 16 pt | 94 % | 100 % | Formato oración · `[255,255,255]` |
| `exterior` | Murmullos y acotaciones flotantes fuera de globo (p.015 *UH-HUH...*, p.017 *YU'S PUTTING GINGA...*). | `ClaireHand-Bold` *(`SFCartoonistHand-Bold`, `SpinnerRackBB`)* | 20 pt | 12 pt | 105 % | 96 % | MAYÚSCULAS · `[0,0,0]`, trazo blanco (`7 px @2000`, `stroke_white_px: 3`) |
| `exterior_grande` | Vítores o frases flotantes grandes (p.011 *YOU GOT THIS!*). | `ClaireHand-Bold` *(`SFCartoonistHand-Bold`, `SpinnerRackBB`)* | 28 pt | 16 pt | 104 % | 96 % | MAYÚSCULAS · `[0,0,0]`, trazo blanco (`stroke_white_px: 3`) |
| `manuscrito` | Subtítulos cursivos suaves o saltos temporales (p.017 *~a few days ago~*). | `SegoeScript` *(`BadScript-Regular`, `ClaireHand-Bold`)* | 24 pt | 14 pt | 110 % | 100 % | Formato oración · `[0,0,0]` |
| `ficha_personaje` | Recuadros rectangulares de presentación de personaje (p.003 *URARA SHIKATANI (EIGHTH GRADE)*). | `FranklinGothic-Medium` *(`Helvetica-Condensed`, `Roboto-Medium`)* | 23 pt | 14 pt | 125 % | 88 % | MAYÚSCULAS · `[0,0,0]` |
| `chat_mensaje` | Mensajes de pantalla o chat en teléfono (p.016 *Niko, did you want these sweets?*). | `HelveticaNeue-Medium` *(`Roboto-Medium`, `ArialMT`)* | 29 pt | 14 pt | 115 % | 100 % | Formato oración · `[0,0,0]` |
| `rotulo` | Empaques, tarjetas o letreros con remates serif (p.016–017 *Hanida Airport...*). | `Georgia` *(`TimesNewRomanPSMT`)* | 26 pt | 14 pt | 115 % | 100 % | Formato oración · `[0,0,0]` |
| `titulo_capitulo` | Título del capítulo en portada/inicio (p.002 *home.228 YOU GOT THIS.*). | `HelveticaNeue-Medium` *(`Roboto-Medium`, `FranklinGothic-Medium`)* | 27 pt | 16 pt | 108 % | 96 % | Formato oración · `[0,0,0]`, trazo blanco `3 px`, `force_horizontal: true` |
| `editorial_margen` | Créditos y textos editoriales gruesos en márgenes verticales u horizontales (p.002 *AYA HIRAKAWA*, p.019). | `DINNextW1G-Heavy` *(`Roboto-Bold`, `FranklinGothic-Medium`)* | 26 pt | 14 pt | 110 % | 92 % | MAYÚSCULAS · `[0,0,0]` |
| `nota_traduccion` | Notas pequeñas en el margen (p.009 *BANDANA: CERTAIN VICTORY*, p.017 *SIGN: HANIDA AIRPORT...*). | `FranklinGothic-Medium` *(`Roboto-Bold`)* | 12 pt | 9 pt | 110 % | 94 % | MAYÚSCULAS · `[0,0,0]`, `force_horizontal: true` |

## Regla de mayúsculas e `I` con barras

- **`SpinnerRackBB`**, **`SpinnerRackBB-Italic`**, **`SpinnerRackBB-BoldItalic`** y **`ToughAsNailsBB-Bold`** son fuentes *all-caps* con la regla clásica de cómic (`I` con barras transversales, `i` sin barras). Por eso los estilos que las usan llevan `uppercase: false`: al traducir en **formato oración**, todo se ve en mayúsculas de cómic pero la `I` con barras solo aparece al inicio de oración y en nombres propios (p. ej. `Inose`), igual que en la muestra oficial.
- **Exclusiones técnicas confirmadas:**
  - No usar `AstounderRoundBB-Bold` (su glifo `¡` mide `125×60` frente a `A=69×49`).
  - No usar `NeetsHandRegular` como fuente principal (le faltan `ü`/`Ü` y está restringida por `allow_neets_text`).

## Puntuación y composición

- Usar comillas rectas `"..."` y puntos suspensivos `...`.
- Conservar combinaciones expresivas en español: `¡¿...?!`, `¡¡...!!`, y guion de tartamudeo (`P-Pero...`).
- Mantener palabras de hasta tres sílabas enteras; admitir cortes silábicos limpios solo en palabras de cuatro o más sílabas.

## Limpieza y preservación de SFX

- No tocar globos que contengan únicamente signos (`……`, `…!`, `!?`) ni onomatopeyas (SFX) dibujadas.
- Limpiar sin traducir textos editoriales de revista cuando el lote no los requiera; cuando sí correspondan, usar `editorial_margen` o `titulo_capitulo`.
- En globos conectados (`doble`), separar cada lóbulo en su propio cuadro independiente.
- En textos fuera de globo (`exterior`, `exterior_grande`), aplicar trazo blanco exterior (`outside_white_stroke_at_2000: 7`).

## Glosario inicial confirmado

| Original | Español aprobado |
| --- | --- |
| `帝乃三姉妹は案外、チョロい。` | `Mikadono Sanshimai wa Angai, Choroi.` |
| `綾世 優` / `優` | `Yu Ayase` / `Yu` |
| `帝乃 一花` / `一花` | `Kazuki Mikadono` / `Kazuki` |
| `帝乃 二琥` / `二琥` | `Niko Mikadono` / `Niko` |
| `帝乃 三和` / `三和` | `Miwa Mikadono` / `Miwa` |
| `鹿谷 うらら` / `鹿谷` / `うらら` | `Urara Shikatani` / `Shikatani` / `Urara` |
| `猪瀬 英次` / `猪瀬` / `英次` | `Eiji Inose` / `Inose` / `Eiji` |
| `才華学園` | `Academia Saika` |
| `三帝` | `Las Tres Soberanas` |
| `羽田空港` | `Aeropuerto Hanida` |
| `銀河` | `Ginga` |
| `桜` | `Sakura` |
| `副会長` | `vicepresidente` |
| `会長` | `presidenta` |
| `必勝` | `Victoria segura` |
