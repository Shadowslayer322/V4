# EROGE · Guía de perfil, typeo, limpieza y glosario del capítulo 1

> **Flujo en dos etapas (`scale_after_cleaning: true`)**:
> 1. Ejecutar primero `& 'RUTA_ABSOLUTA_DE_Ejecutar-Final.ps1' -Etapa Limpieza` para guardar los PSD limpios en `PSD limpios` y pausar.
> 2. Escalar las copias de `PSD limpios` conservando proporción, nombres base y subcarpetas.
> 3. Ejecutar `& 'RUTA_ABSOLUTA_DE_Ejecutar-Final.ps1' -Etapa Typeo -Escaladas 'C:\ruta\a\las\paginas_escaladas'` para insertar las capas editables a tamaño final.

Usa estos criterios como referencia principal del perfil **`EROGE`** (`エロゲ好きな美少女は、エロゲみたいなこと全部シてほしい`). Las tipografías y estilos base fueron importados de **`Boku no Kanojo wa Dekkawaii`** (`reference_width: 1440 px`) y validados sobre los **37 lienzos** del capítulo 1 (`01.webp`–`38.webp`, con portada doble `02.webp` + `03.webp` de 1672 × 1200 px; páginas simples de 836 × 1200 px). **295** unidades de diálogo/rótulo y **27** unidades `role: "editorial"`.

## Tipos de globo, usos y fuentes confirmadas en el capítulo 1

| Estilo (`balloon_type_override`) | Uso y muestras reales del Cap. 1 | Fuente PostScript | Tamaño @1440 px | Interlineado | Escala H | Caso / Color / Contorno |
| --- | --- | --- | ---: | ---: | ---: | --- |
| `normal` (156) | Diálogo estándar en óvalos blancos, respuestas en francés (`Oui`, `Non`) y globos octagonales de llamada (`01.webp:texto_0002/0004/0005/0010/0011`, `02.webp:texto_0006/0027`, `04.webp`, `14.webp`, `20.webp:texto_0001`, `23.webp`, `38.webp`). | `LaffayetteComicPro` | 27 pt (`min_size_pt: 13`) | 103.7 % | 100 % | Formato oración (versalitas nativas) · `[0, 0, 0]` |
| `fuera_de_globo` (43) | Murmullos, narración breve, acotaciones o diálogos de fondo fuera de globo (`kind: "outside"`; `05.webp:texto_0009/0010`, `07.webp:texto_0013/0017/0018/0019`, `08.webp:texto_0002`, `17.webp`, `24.webp`, `28.webp:texto_0004/0008_b`, `32.webp:texto_0003`). | `NeetsHandRegular` *(resp. `LaffayetteComicPro` para `ü`/`Ü`)* | 37 pt (`min_size_pt: 15`) | 97.3 % | 84 % | Formato oración · `[0, 0, 0]`, `allow_neets_text: true`, girar con `typeo_rotation` si aplica |
| `cuadro_texto` (42) | Cartelas rectangulares de narración en primera persona (`05.webp:texto_0001/0002/0003/0005/0007_a/0007_b`, `06.webp:texto_0001/0002/0003/0007`, `07.webp:texto_0007_a/0007_b`, `09.webp`, `12.webp`, `13.webp`, `15.webp`, `18.webp`, `22.webp`). | `DKSnemand` | 35 pt (`min_size_pt: 16`) | 97.1 % | 100 % | Formato oración · `[0, 0, 0]` |
| `texto_integrado` (15) | Interfaces de PC/redes sociales, portadas de revista, texto en pantalla en perspectiva (`14.webp:texto_0001/0006/0011`, `24.webp:texto_0009/0011` con `typeo_rotation: -17°`, `35.webp`). | `MyriadPro-Regular` *(resp. `MyriadPro-Bold`)* | 39 pt (`min_size_pt: 15`) | 92.3 % | 100 % | Formato oración · `[0, 0, 0]` |
| `grito_soft` (12) | Globos ondulados/dentados de sobresalto, pánico o exclamación con más texto (`10.webp:texto_0002`, `16.webp:texto_0007`, `26.webp:texto_0001`, `27.webp:texto_0002`, `29.webp:texto_0007`, `30.webp:texto_0003a`, `32.webp:texto_0003`). | `KomikaBoo` | 41 pt (`min_size_pt: 15`) | 95.1 % | 66 % | Formato oración · `[0, 0, 0]` |
| `grito` (10) | Globos de picos/dentados y gritos fuertes (`26.webp:texto_0002`, `32.webp:texto_0002`, `33.webp:texto_0009`, `34.webp:texto_0001`, `36.webp`, `37.webp`). | `KomikaBoo` | 47 pt (`min_size_pt: 15`) | 95.7 % | 66 % | Formato oración · `[0, 0, 0]` |
| `enfasis` (7) | Diálogo firme o discurso apasionado/tsundere en globo liso o angular (`16.webp:texto_0001`, `21.webp:texto_0012`, `29.webp:texto_0001/0002/0006`, `32.webp`, `33.webp:texto_0002/0008`). | `LaffayetteComicPro` (`faux_bold`) | 38 pt | 112 % | 100 % | Formato oración · `[0, 0, 0]` |
| `fuera_de_globo_bold` (4) | Narración o remate enfático flotante fuera de globo (`kind: "outside"`; `04.webp:texto_0004/0006`, `35.webp:texto_0003/0006`). | `NeetsHandRegular` (`faux_bold`, resp. `LaffayetteComicPro`) | 45 pt (`min_size_pt: 15`) | 95.6 % | 82 % | Formato oración · `[0, 0, 0]`, `stroke_white_px: 5`, `allow_neets_text: true` |
| `nube_cute` (1) | Globo ondulado alegre/cariñoso (`08.webp:texto_0005` `"¡Yui-chan!"`). | `DailyWALKER` *(resp. `AstounderRoundBB-Regular`)* | 52 pt | 94 % | 68 % | Formato oración · `[0, 0, 0]` |
| `radial_pensamiento` (1) | Globo de rayos finos para pensamiento/monólogo (`21.webp:texto_0004`). | `CCSlaphappy` | 53 pt (`min_size_pt: 16`) | 84.9 % | 78 % | Formato oración · `[0, 0, 0]` |
| `sol` (1) | Estallido radial de impacto (`27.webp:texto_0003` `"¡¿...Eeeeeeh?!"`). | `CCSlaphappy` | 66 pt (`min_size_pt: 17`) | 87.9 % | 78 % | Formato oración · `[0, 0, 0]` |
| `romantico` (1) | Globo tierno/sugerente para frase especial (`37.webp:texto_0008` `"L'âme soeur"`). | `KomikaJam` | 44 pt (`min_size_pt: 16`) | 90.9 % | 75 % | Formato oración · `[0, 0, 0]` |
| `subtitulo_escena` (1) | Etiqueta de capítulo en portada (`02.webp:texto_0017` `"Cap. 1"`). | `DKBlackBamboo` | 84 pt (`min_size_pt: 15`) | 91.7 % | 75 % | Formato oración (all-caps nativo) · `[0, 0, 0]`, `stroke_white_px: 6` |
| `titulo_portada` (1) | Título del capítulo en portada doble (`02.webp:texto_0020` `"¡Hagamos juntos un juego erótico!♡"`). | `DKBlackBamboo` | 70 pt | 92 % | 86 % | Formato oración · `[0, 0, 0]`, `stroke_white_px: 6`, `♡` con `NeetsHandRegular` |

### Otros estilos importados disponibles en el perfil (sin uso o eventual en capítulos siguientes)
- `pensamiento` (`AstounderRoundBB-Italic`, 46 pt, H 78 %) — monólogo suave en borde de viñeta.
- `discontinuo` (`DKSmilingCat` + respaldo `AstounderRoundBB-Italic` porque `DKSmilingCat` carece de `¿` y `¡`, 46 pt, H 78 %) — susurro o imaginación en globo punteado.
- `grito_nervioso` / `grito_intenso` (`CCCutthroat-LowerBoldItalic`, 64 pt, H 66 %) — pánico cómico extremo.
- `flotante_hueco` / `fuera_de_globo_blanco` (`NeetsHandRegular`, solo `kind: "outside"`) — texto exterior blanco con contorno negro o sin contorno.
- `globo_negro` (`LaffayetteComicPro`, 32 pt, blanco `[255, 255, 255]`) — globo negro con tinta blanca.

## Criterios de traducción, tono y personajes

- **Idioma y estilo**: español latino en **formato oración** (respetando versalitas/mayúsculas propias de cada fuente). Comillas **rectas `"..."`** (nunca `«»`), tilde **simple `~`**, signos dobles expresivos (`¡¿...?!`, `¡¡...!!`, `¿¿...??`).
- **Expresiones en francés**: conservar literalmente en francés cuando Noel usa palabras/frases francesas con o sin furigana japonés (`Oui` / `はい`, `Non` / `いいえ`, `L'âme soeur` / `運命の人`).
- **Personajes y tratamientos**:
  - **Masato Akiba** (`秋葉 真人` / `あきば まさと`): protagonista masculino, 1.º de preparatoria, dibujante e ilustrador otaku. Tutea a Ayari y Yui; llama **`Lambert-san`** (`ランベールさん`) a Noel y la trata de **`usted`**.
  - **Noel Lambert** (`ノエル・ランベール`): estudiante francesa de intercambio, cool y formal por fuera pero fanática de los eroge por dentro. Llama a Masato **`Masato-san`** (`真人さん`) o por nombre completo **`Masato Akiba`** (`アキバマサト`, `30.webp`) y le habla siempre en **`usted`**.
  - **Ayari Akiba** (`秋葉 綾璃` / `あきば あやり`): hermanastra (`義妹`) de Masato, misma clase. Lo llama **`Hermano`** / **`hermano`** (`兄さん`) o **`Masato`** (`真人`, `19.webp`). Tuteo.
  - **Yui Torimi** (`鳥見 唯` / `とりみ ゆい`): amiga de la infancia de Masato (salón vecino), tipo *bokukko* (`僕` en japonés). Ayari la llama **`Yui-chan`** (`唯ちゃん`), Yui llama **`Aya`** (`アヤ`) a Ayari, y Masato la llama **`Yui`**. Tuteo.
  - **Tatsuya Akiba** (`秋葉 竜也` / `あきば たつや`) / **Akitatsu** (`アキタツ`): padre de Masato, creador de videojuegos que escribió el guion de `"Árbol del futuro del espejismo"` bajo el seudónimo **`Akitatsu`**.
  - **Dependiente / cliente de encargos**: llama a Masato **`Masato-kun`** (`真人くん`, `23.webp`, `25.webp`).

## Decisiones de limpieza y elementos editoriales

- **Portada doble (`02.webp` + `03.webp`, 1672 × 1200 px)**: conservar la ilustración y ambos globos de diálogo (`0006`, `0027`). Marcar como **`role: "editorial"`** (solo limpieza con GenFill, sin traducción ni typeo) las frases promocionales de revista (`普段はクールなフランス人美少女の正体は……エロゲオタク!?`, `えっちへの情熱がたぎるクリエイティブラブコメ開幕!!`), el recuadro promocional de la novela ligera (`原作小説①・②巻 GA文庫より好評発売中!!`), los créditos (`漫画：花辺める / 構成：松浦はこ / 原作：鏡遊 / キャラクター原案：瀬奈茅冬*`) y el logotipo japonés/inglés vertical. El título de capítulo (`第1話` → `"Cap. 1"` y `一緒にえっちなゲームを作りましょう♡` → `"¡Hagamos juntos un juego erótico!♡"`) sí se traduce y typea.
- **Sellos y pies editoriales (`role: "editorial"`)**: `新連載` y `外国からの転校生と秘密の関係…？` en `01.webp`; `♥ 美少女からの思わぬ提案に…？` en `38.webp`.
- **SFX y carteles de fondo preservados (`selected: false`)**: `パサ`, `スル…` (`01.webp`), `プチ`, `グッ` (`04.webp`), `ぽつ〜ん` (`05.webp`), `ム`, `ドン！` (`06.webp`), `ガラッ` (`17.webp`), `ドンッ`, `ズルッ` (`19.webp`), `スッ` (`20.webp`), `ピク` (`23.webp`), `ピッ`, `カチッ` (`24.webp`), `ぎょ` (`25.webp`), `ぴた` (`27.webp`), `すくっ` (`28.webp`), `ドヤ！` (`30.webp`), `ドキ` (`31.webp`), `ばっ` (`34.webp`), `ガタッ`, `ガシッ` (`37.webp`); créditos en inglés `STORY&SCENARIO AKITATSU` / `MUSIC MINAMI SUZUKI` (`15.webp`), cartel `JR 秋葉原駅 Akihabara Station` (`22.webp`) y UI decorativa `LOG` (`13.webp`).
- **Observaciones para revisión en PSD final**:
  - `14.webp:texto_0011`: portada de la revista `"Game-tsuu"` limpiada completa; si se desea rotular los titulares secundarios de la revista, añadir capas separadas en Photoshop.
  - `35.webp`: panel superior con frases eroge flotantes limpiadas; revisar visualmente si se desea añadir capas individuales extra para las frases cortas sin cuadro propio.

## Glosario confirmado (Capítulo 1)

| Japonés | Español aprobado | Notas |
| --- | --- | --- |
| 秋葉 真人（あきば まさと） | Masato Akiba | Protagonista masculino |
| ノエル・ランベール | Noel Lambert | Protagonista femenina; `ランベールさん` → `Lambert-san` |
| 秋葉 綾璃（あきば あやり） | Ayari Akiba | Hermanastra; `アヤ` → `Aya` |
| 鳥見 唯（とりみ ゆい） | Yui Torimi | Amiga de la infancia; `唯ちゃん` → `Yui-chan` |
| 秋葉 竜也（あきば たつや） | Tatsuya Akiba | Padre de Masato |
| アキタツ / AKITATSU | Akitatsu | Antiguo seudónimo de Tatsuya |
| 兄さん | Hermano / hermano | Tratamiento de Ayari hacia Masato |
| 真人さん | Masato-san | Tratamiento de Noel hacia Masato (en `usted`) |
| 真人くん | Masato-kun | Tratamiento del cliente/dependiente |
| Oui（はい） | Oui | Francés conservado de Noel |
| Non（いいえ） | Non | Francés conservado de Noel |
| L'âme soeur（運命の人） | L'âme soeur | Francés conservado ("alma gemela") |
| 蜃気楼の未来樹 | "Árbol del futuro del espejismo" | Novela visual creada por Masato/Akitatsu |
| シンミラ | "Shinmira" | Abreviatura de `蜃気楼の未来樹` |
| ミラージュ・ミラージュ | "Mirage Mirage" | Título de distribución en el extranjero |
| ゲーム通 / ゲム通 | "Game-tsuu" | Revista de videojuegos |
| 小田ビル / 「小田」 | edificio Oda / "Oda" | Antiguo apellido de Ayari |
| 開発室 | sala de desarrollo | Sala de trabajo |
| 秋葉原 / アキバ | Akihabara / Akiba | Barrio |
| 僕っ子 | "bokukko" | Arquetipo de chica que usa `僕` |
| エロゲ | eroge | Juego erótico |
| ギャルゲ | galge | Juego de citas bishoujo |
| ノベルゲーム | novela visual | Género |
| 一般向けのノベルゲーム | novela visual para todo público | Contraste con eroge |
| 健全なゲーム | juego sano | Sin contenido adulto |
| 美少女ゲーム | juego bishoujo | Género |
| 成人向けゲーム | juego para adultos | Género |
| インディーズゲーム | juego indie | Juego independiente |
| ゲーム制作 | crear videojuegos | Actividad |
| 義兄妹 | hermanastros | Relación de Masato y Ayari |
