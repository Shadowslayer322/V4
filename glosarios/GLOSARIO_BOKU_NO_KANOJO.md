# Glosario y Manual Tipográfico Milimétrico — *Boku no Kanojo wa Dekkawaii* (*Mi Novia es Grande y Linda*)

> **Reglas vigentes.** Español en formato oración. Se conservan las versalitas de cada fuente. Tamaños nominales a 1440 px, medidos en los PSD corregidos del capítulo 25. Óvalo y lobulado: Laffayette Comic Pro, 27/28 pt. Radial de impacto: CCSlaphappy, 66/58 pt. Grito dentado: Komika Boo, 47/45 pt. Las tablas del capítulo 24 son referencias históricas.

> Documento exclusivo para **Boku no Kanojo wa Dekkawaii** (*僕の彼女はデッカワイイ*).  
> Config asociada: [`config_boku_no_kanojo.json`](file:///c:/Users/USER/.gemini/antigravity/scratch/manga_auto_ps/config_boku_no_kanojo.json) · Glosario JSON: [`glosario_boku_no_kanojo.json`](file:///c:/Users/USER/.gemini/antigravity/scratch/manga_auto_ps/glosario_boku_no_kanojo.json)  
> Referencia auditada píxel a píxel: **Capítulo 24** (`001.jpg`–`022.jpg` RAW vs `1.jpg`–`22.jpg` typeada en `C:\Users\USER\Desktop\SCAN\BOKU NO KANOJO\24`, resoluciones `1393×2000 px` y `1426×2048 px`).

---

## 1. Tabla Maestra de las 7 Fuentes Reales y Sus Estilos

Todas las fuentes fueron identificadas por correlación de glifos (NCC `0.77–0.91`) contra las 2,054 fuentes instaladas en el sistema y verificadas con su `capH/pt` real a `72 DPI`, normalizadas al ancho de referencia `1440 px`:

| Estilo (`tipo_globo`) | Fuente instalada (PS Name) y archivo | `capH/pt` | `base_size_pt` `@1440px` | `leading_pct` | Escala H. | `faux_bold` | Color / Contorno | Casing de `texto_es` | Ejemplos en Cap. 24 |
|---|---|---|---|---|---|---|---|---|---|
| `normal` | `LaffayetteComicPro` (`Jaws Comic Pro JY.ttf`) | `0.910` | **`32`** (`22–33 pt`) | **`118%`** | `100%` | No | Negro `[0,0,0]` | **Sentence Case** | Pág. 4, 5, 6, 10, 11, 15, 17 |
| `enfasis` / `cuadro_shock` | `LaffayetteComicPro` (`Jaws Comic Pro JY.ttf`) | `0.910` | **`38`** / **`49`** | **`112%`** | `100%` | **Sí** | Negro `[0,0,0]` | **Sentence Case** | Pág. 6 (*"¿¿QUÉ DIJERON??"*), pág. 15 (*"ERES UN TIPAZO..."*) |
| `grito` / `grito_soft` / `grito_nervioso` | `CCCutthroat-LowerBoldItalic` (`CCCutthroat-LowerBoldItalic.otf`) | `0.950` | **`52`** / **`44`** / **`64`** | **`102%`** | **`66%`** | No | Negro (`5px` blanco en trama) | **TODO MAYÚSCULAS** | Pág. 3, 4, 6, 8 (*"¡¡UAA-AGH~!!"*), 11, 13, 14 |
| `grito_lower` | `CCCutthroat-LowerBoldItalic` (`CCCutthroat-LowerBoldItalic.otf`) | `0.950` | **`82`** | **`100%`** | **`62%`** | No | Negro + **`7px` blanco** | **todo minúsculas** | Pág. 2 (*"...están saliendo!?"*, inclinado `-28°`) |
| `cuadro_texto` / `narracion` | `AstounderRoundBB-Regular` (`Astounder Round BB.otf`) | `0.700` | **`42`** (`41.3 pt`) | **`85%`** | `100%` | No | Negro `[0,0,0]` | **Sentence Case** | Pág. 16 (*"QUE MI PRIMERA FOTO..."*), pág. 22 (*"NO PARECÍA HABER..."*) |
| `sol` / `impacto` / `grito_radial` | `AstounderRoundBB-Italic` (`Astounder Round BB Italic.otf`) | `0.700` | **`58`** (`48–95 pt`) | **`86%`** | **`78%`** | **Sí** | Negro `[0,0,0]` | **Sentence Case** | Pág. 7 (*"¡¿EEEH?!"*), 9, 10, 19 (*"¡¡PORQUE ELLA ES MI NOVIA...!!"*), 22 |
| `pensamiento` | `AstounderRoundBB-Italic` (`Astounder Round BB Italic.otf`) | `0.700` | **`46`** (`34–49 pt`) | **`86%`** | **`78%`** | No | Negro `[0,0,0]` | **Sentence Case** | Pág. 15 (*"YO... SOLO ESTABA..."*), 17, 18 (*"NO PARECE ENOJADA..."*) |
| `romantico` / `nube_cute` / `alegre` | `DailyWALKER` (`Daily WALKER Font by 7NTypes.otf`) | `0.950` | **`52`** (`49–55 pt`) | **`94%`** | **`68%`** | No | Negro `[0,0,0]` | **TODO MAYÚSCULAS** | Pág. 18 (*"ME HIZO MUY FELIZ."*), pág. 21 (todos los globos de Azu) |
| `fuera_de_globo` / `nerviosismo_soft` | `NeetsHandRegular` (`NeetsHand-Modificado.otf`) | `1.010` | **`34`** (`26–38 pt`) | **`100%`** | **`84%`** | No | Negro + **`5px` blanco** | **Sentence Case** | Pág. 8 (*"El ligue legendario"*), 11, 12, 16, 17, 19 (*"Fufu..."*), 20 |
| `fuera_de_globo_bold` | `NeetsHandRegular` (`NeetsHand-Modificado.otf`) | `1.010` | **`44`** (`40–52 pt`) | **`100%`** | **`82%`** | **Sí** | Negro + **`5px` blanco** | **Sentence Case** | Pág. 2, 5, 6, 7 (*"Por fin encajaron..."*), 8, 11, 12, 15, 18, 19 |
| `flotante_hueco` / `grito_hueco` | `NeetsHandRegular` (`NeetsHand-Modificado.otf`) | `1.010` | **`62`** (`44–80 pt`) | **`96%`** | **`88%`** | No | **Blanco `[255,255,255]` + `5px` negro** | **Sentence Case** | Pág. 6 (*"¡¡Dis-culpen!!"*), 14 (*"Aunque te hayas..."*), 16, 22 (*"Jejeje~"*) |
| `subtitulo_escena` / `cartel` | `DKBlackBamboo` (`DK Black Bamboo.ttf`) | `0.870` | **`70`** (`54–95 pt`) | **`92%`** | **`86%`** | No | Negro + **`6px` blanco** | **Sentence Case** | Pág. 2 (*"UN MALENTENDIDO COLOSAL"*), 7, 16 (*"1ER LUGAR"*), 17, 20 |

> [!IMPORTANT]
> **Bug tipográfico evitado en `AstounderRoundBB-BoldItalic`:**
> Nunca uses `AstounderRoundBB-BoldItalic` en español: su glifo `¡` flota muy por encima de la línea base. En su lugar, el estilo del Cap. 24 usa siempre **`AstounderRoundBB-Italic`** + **`faux_bold: true`** en Photoshop (`sol`, `impacto`, `grito_radial`).  
> Las 7 fuentes elegidas tienen **0 glifos faltantes** en español (`ÁÉÍÓÚÑáéíóúñ¿¡~♡♥♪★☆…`).

---

## 2. Cuándo Usar Cada Fuente (Matriz de Decisión)

1. **`LaffayetteComicPro` (`normal`, `enfasis`, `cuadro_shock`):**
   - **Cuándo:** Todo diálogo cotidiano en óvalos, círculos o nubes estándar de contorno liso.
   - **Variante `faux_bold`:** Cuando un globo normal o un recuadro rectangular blanco lleva carga de shock o emoción sincera (ej. pág. 6 `"¿¿QUÉ DIJERON??"`, pág. 15 `"ERES UN TIPAZO DE VERDAD."`).
2. **`CCCutthroat-LowerBoldItalic` (`grito`, `grito_soft`, `grito_nervioso`, `grito_lower`):**
   - **Cuándo:** Globos con picos, dientes de sierra, bordes temblorosos/ondulados de pánico o reclamos acalorados (pág. 3, 4, 6, 8, 11, 13, 14).
   - **Variante `grito_lower` (minúsculas + stroke `7px`):** Para el remate gigante e inclinado en minúsculas sobre un globo con trama punteada (pág. 2 `"...están saliendo!?"`).
3. **`AstounderRoundBB-Regular` (`cuadro_texto`, `narracion`):**
   - **Cuándo:** Única y exclusivamente en **cajas rectangulares blancas de narración** en primera persona (pág. 16 y pág. 22).
4. **`AstounderRoundBB-Italic` (`sol`, `impacto`, `pensamiento`):**
   - **Cuándo (`sol` / `impacto` + `faux_bold`):** Globos con **rayos radiales** o declaraciones de alto impacto (pág. 7 `"¡¿EEEH?!"`, pág. 9, 10, 19, 22).
   - **Cuándo (`pensamiento` sin `faux_bold`):** Monólogos internos de Komi, pensamientos sin cola o junto al borde de la viñeta (pág. 15, 17, 18).
5. **`DailyWALKER` (`romantico`, `nube_cute`, `alegre`):**
   - **Cuándo:** Reservada para **Azu en momentos dulces, sonrojados o de confesión romántica** (pág. 18 `"ME HIZO MUY FELIZ."` y toda la pág. 21 `"ES QUE, VERÁS..."`, `"KOMI-KUN SE VIO TAN GENIAL..."`, `"...QUE ME DISTRAJE POR LO LINDO QUE FUISTE..."`).
6. **`NeetsHandRegular` (`fuera_de_globo`, `fuera_de_globo_bold`, `flotante_hueco`):**
   - **Cuándo (`fuera_de_globo`):** Comentarios en letra pequeña fuera de globo, acotaciones con flecha, murmullos (`"Fufu..."`, `"El ligue legendario"`, `"Nos vemos."`, `"Tienes que fijarte por dónde caminas..."`).
   - **Cuándo (`fuera_de_globo_bold`):** Apartes medianos o remates cómicos más visibles (`"Por fin encajaron las piezas"`, `"Qué vergüenza"`, `"Tal vez... sí..."`, `"Ayame-chan~~"`, `'"Mi novia"'`, `"¡Me mata la curiosidad!!"`).
   - **Cuándo (`flotante_hueco`, blanco + borde negro `5px`):** Cuando el texto flotante de la RAW es **hueco con contorno** o cruza **cabello/fondo muy oscuro** (pág. 6 `"¡¡Dis-culpen!!"`, pág. 14 `"Aunque te hayas desviado bastante del tema..."`, pág. 16 `"¡¡Esta es sin duda la ganadora indiscutible!!"`, pág. 22 `"Jejeje~"`).
7. **`DKBlackBamboo` (`subtitulo_escena`, `cartel`):**
   - **Cuándo:** Subtítulos de cambio de escena que en la RAW llevan `■...` (pág. 2, 7, 17), avisos cómicos con corazones (pág. 20 `"FALTA DE ATENCIÓN AL FRENTE"`) y sellos/medallas cómicas (pág. 16 `"TORNEO DE PURIKURA 1ER LUGAR"`).

---

## 3. Cómo Estilizar Cada Fuente (Reglas Milimétricas)

- **Casing exacto por fuente:**
  - `LaffayetteComicPro` y `AstounderRoundBB-*` son **versalitas nativas**: escribe `texto_es` en **formato oración (Sentence Case)** para que las mayúsculas iniciales y nombres propios destaquen con mayor altura (`~13–19%` más altas).
  - `DKBlackBamboo` es **ALL-CAPS nativa** (`a/A = 0.99`).
  - `CCCutthroat-LowerBoldItalic` (`grito`, `grito_soft`, `grito_nervioso`) y `DailyWALKER` (`romantico`) son **bicamerales**: escribe `texto_es` **TODO EN MAYÚSCULAS** (excepto `grito_lower`, que va **todo en minúsculas** como `"...están saliendo!?"`).
  - `NeetsHandRegular` es **bicameral**: escribe siempre en **Sentence Case** natural (`"Tal vez... sí..."`, `"El ligue legendario"`).
- **Compresión horizontal (`horizontal_scale_pct`):**
  - `CCCutthroat-LowerBoldItalic`: **`62%–66%`** (es una fuente ancha; comprimirla al `66%` replica exactamente la silueta alta y nerviosa de los gritos del Cap. 24).
  - `DailyWALKER`: **`68%`** (replica la estética alta, estilizada y tierna de los globos de Azu).
  - `AstounderRoundBB-Italic`: **`78%`** (mantiene los bloques compactos dentro de los globos radiales).
  - `NeetsHandRegular`: **`82%–88%`**.
  - `DKBlackBamboo`: **`86%`**.
  - `LaffayetteComicPro` y `AstounderRoundBB-Regular`: **`100%`**.
- **Interlineado (`leading_pct`) compacto:**
  - `AstounderRoundBB-Regular`: **`85%`** (`85.0%` medido en págs. 16 y 22).
  - `AstounderRoundBB-Italic`: **`86%`** (deja las líneas muy juntas en `pensamiento` y `sol`).
  - `DKBlackBamboo`: **`92%`**.
  - `DailyWALKER`: **`94%`**.
  - `NeetsHandRegular`: **`100%`** (`96%` en `flotante_hueco`).
  - `CCCutthroat-LowerBoldItalic`: **`102%`**.
  - `LaffayetteComicPro`: **`118%`** (`112%` con `faux_bold`).
- **Trazos / Contornos (`stroke`):**
  - Texto negro flotante (`fuera_de_globo`, `fuera_de_globo_bold`) y texto en globo con trama/GenFill: **contorno blanco de `5 px`** (`6 px` en `subtitulo_escena`, `7 px` en `grito_lower`).
  - Texto blanco hueco (`flotante_hueco`): color `[255, 255, 255]` + **contorno negro de `5 px`** (`ps_worker.jsx` invierte automáticamente el contorno a negro `[0,0,0]` cuando `color` es blanco).
- **Rotación (`angulo`) y geometría:**
  - Si un texto flotante, sello o globo cómico está inclinado en la RAW (ej. pág. 2 `"...están saliendo!?"` a `-28°`, pág. 7 `"¡¿EEEH?!"` a `-10°`, pág. 16 `"¡¡Esta es sin duda..."` y `"TORNEO DE PURIKURA"`), pasar `angulo` en grados en el bloque.
  - Activar `ajustar_forma_globo: true` para que los globos ovalados formen diamante simétrico con aire blanco uniforme alrededor.
- **Puntuación expresiva del Cap. 24:**
  - Usar combinaciones dobles expresivas: `¡¿...?!`, `¡¡...!!`, `¿¿...??`.
  - Tartamudeos con `...` o `-` (`"P... POR SER COMO SOY..."`, `"S... sí..."`, `"¡N-NO ERA..."`).
  - Alargamientos con vocal repetida (`"Azuuu..."`, `"¡¿EEEH?!"`) y `~` (`"Jejeje~"`, `"PUES VERÁS~"`). *(Nota: si se desea conservar doble tilde `~~` literal como en `"Ayame-chan~~"`, tener en cuenta que `ps_worker.jsx` colapsa `~~` a `~` por regla global).*
  - En subtítulos de escena (`■...`), **eliminar siempre el cuadrado `■`** pero **conservar adornos** (`☆☆`, corazones dibujados).

---

## 4. Qué Se Limpia, Qué NO Se Limpia y Cómo (Auditoría RAW vs Typeada)

### Lo que SÍ se limpia y CÓMO

| Elemento en la RAW | Páginas Cap. 24 | Método exacto de limpieza |
|---|---|---|
| **Globos blancos lisos, dentados o de rayos** | Todas (2–22) | `fondo_globo: "blanco"` + `seed_globo` (relleno blanco sólido conservando contorno interior e ilustraciones/manos que invaden el globo). |
| **Globos grises / con trama de puntos (screentone)** | Pág. 2 (*"...están saliendo!?"*), pág. 14 (*"Perdónenme..."*, *"¿Seguirán siendo..."*) | **NUNCA usar blanco sólido.** Usar `fondo_globo: "sin_globo"` o `"transparente"` + `regiones_texto` ceñidas para **Relleno Generativo (GenFill)**, reconstruyendo la trama de puntos intacta; el texto lleva `5–7 px` de trazo blanco. |
| **Texto japonés flotante sobre viñeta / fondo dibujado / cabello** | Págs. 2, 5, 6, 7, 8, 11, 12, 14, 15, 16, 17, 18, 19, 20, 22 | `fondo_globo: "sin_globo"` + `regiones_texto` ceñidas por columna + **GenFill** (sin tocar gotitas de sudor, líneas de velocidad, flechas dibujadas ni corazones). |
| **Subtítulos de escena (`■...`)** | Pág. 2 (`■特大の誤解`), pág. 7 (`■Best Friend Forever☆☆`), pág. 17 (`■俺の私の`) | Limpiar toda la línea japonesa **incluyendo el símbolo `■`** con **GenFill** sobre el fondo dibujado, pero **sin borrar los adornos `☆☆`** ni corazones (pág. 20 conserva los corazones rodeando `前方不注意`). |
| **Insignia/medalla de torneo (`プリ大会 1位`)** | Pág. 16 | Limpiar solo el texto interior dentro de la cinta/medalla (conservando corona, laurel y bordes de la cinta) y typear en 3 líneas (`TORNEO DE / PURIKURA / 1ER LUGAR`). |
| **Portada: logo, promo, textos verticales y firma** | Pág. 1 (`001.jpg`) | Limpiar con **GenFill / retoque** el título `僕の彼女はデッカワイイ / MY GIRL FRIEND IS TOO CUTE!`, el recuadro promocional del tomo 4, las 2 columnas verticales de texto promocional sobre el abrigo y la nieve, y `presented by sanorin` abajo a la derecha. Colocar encima [`titulo.png`](file:///C:/Users/USER/Desktop/SCAN/BOKU%20NO%20KANOJO/titulo.png). |
| **Cabecera y pie editorial de revista** | Pág. 16 (`僕の彼女はデッカワイイ` arriba), pág. 22 (cintillo `◀◀◀次号につづく / 1月号11月27日(金)発売!!` + texto vertical promocional derecho) | Limpiar **sin traducir** (`solo_limpieza: true`): blanco sólido en la franja superior de pág. 16; GenFill / reconstrucción en el pie y margen derecho de pág. 22. |

### Lo que NO se limpia NUNCA

| Elemento en la RAW | Ejemplos observados en Cap. 24 | Regla |
|---|---|---|
| **Todos los SFX / onomatopeyas japonesas** | `ええ`, `ええっ`, `ハー…`, `ふう…`, `ほっ…`, `ふっ`, `うん`, `っ`, `ぺこ`, `ブバッ`, `ゴバサァッ!!`, `ズーン…`, `ガッ`, `はっ`, `ギュ…`, `わ…わぁ…` | **Prohibido limpiar, borrar o traducir.** Se conservan 100% originales en la RAW. |
| **Globos de solo signos / puntos suspensivos** | `……`, `…？`, `…！`, `…!?`, `!`, `!!!` (págs. 4, 6, 7, 9, 10, 12, 13, 15, 16, 18, 21) | **NO limpiar ni re-typear.** En este manga se dejan exactamente los glifos japoneses originales del autor. |
| **Carteles, letreros y UI del fondo** | `KIRARA`, `SHOKUPAN`, `KEN`, `NEW!`, `NO SMOKING`, `方舟歯科`, `休診のお知らせ` | **NO limpiar ni traducir.** |
| **Número de capítulo en portada** | Círculo `#24` (pág. 1) | **NO tocar.** Solo se cambia el título superior y se limpian los textos de revista. |

---

## 5. Glosario de Personajes y Tratamientos

| Japonés | Nombre oficial | Cómo se llaman entre sí | Notas de diálogo |
|---|---|---|---|
| **小見** (こみ) | **Komi** | Azu → **`Komi-kun`** · Ayame → **`Komichi`** · Ousaka → **`Komi`** | Protagonista. Tutea a Ousaka y Ayame; a Azu la llama **`Obinata-san`** incluso en diálogos emotivos (pág. 19). |
| **大日方 あず** (おびなた あず) | **Azu Obinata** (**Azu**) | Komi → **`Obinata-san`** · Ayame → **`Azu`** / **`Azuuu`** · Ousaka → **`Obinata-san`** / **`Azu`** | Protagonista femenina. Llama **`Komi-kun`** a Komi, **`Ayame-chan`** a Ayame y **`Ousaka-kun`** a Ousaka. |
| **逢坂** (おうさか) | **Ousaka** | Ayame → **`Ousaka-kun`** / **`Ousaka`** · Komi → **`Ousaka`** | Amigo pelirrojo. Habla coloquial y expresivo (`"tipazo"`, `"¿¿qué dijeron??"`). |
| **東藤 あやめ** (とうどう あやめ) | **Ayame Toudou** (**Ayame**) | Azu → **`Ayame-chan`** · Ousaka → **`Toudou-san`** / **`Ayame-chan`** · Komi → **`Toudou-san`** | Amiga de coleta oscura. Expresiva e intensa en malentendidos. |
| **陽菜** (ひな) | **Hina** | Mio → **`Hina`** / **`Hinaaa`** | Compañera de clase (cap. 25), fan de idols (*oshi*). |
| **澪** (みお) | **Mio** | Hina → **`Mio`** | Compañera de clase, amiga de Hina (cap. 25). |
| — | **Hermana menor de Komi** | Llama a Komi → **`Hermano`** (`お兄`) | Hermana pequeña de Komi (cap. 25), burlona y directa. |

- **Términos fijos adicionales:** `あずみゃん` → **`Azumyan`** (apodo de idol underground inventado para Azu en cap. 25).

---

## 6. Ejecución en Photoshop (Config Exclusiva)

```powershell
powershell -ExecutionPolicy Bypass -File "C:\Users\USER\.gemini\antigravity\scratch\manga_auto_ps\Ejecutar-Photoshop.ps1" -Ruta "<RUTA_TRABAJO_BOKU_NO_KANOJO>" -ConfigPath "C:\Users\USER\.gemini\antigravity\scratch\manga_auto_ps\config_boku_no_kanojo.json" -EsperarNuevas
```
