# Glosario y Análisis Tipográfico Oficial — *Silver Mountain* (シルバーマウンテン)

> Documento exclusivo para **Silver Mountain** (*Kazuhiro Fujita*).  
> Config asociada: [`config_silver_mountain.json`](file:///c:/Users/USER/.gemini/antigravity/scratch/manga_auto_ps/config_silver_mountain.json) · Glosario JSON: [`glosario_silver_mountain.json`](file:///c:/Users/USER/.gemini/antigravity/scratch/manga_auto_ps/glosario_silver_mountain.json)  
> Referencia analizada píxel a píxel: **Capítulo 18** (*Worms Organization* — Typer: Yamireko; `1222×1920 px` página simple / `2444×1920 px` página doble).

---

## 1. Tabla Maestra de Fuentes, Tamaños e Interlineado

| Estilo (`tipo_globo`) | Forma de globo / uso | Fuente instalada (PS Name) | `pt` @1222px → `base_size_pt` @1440px | `leading_pct` (`lead / capH`) | Escala H. obs. en Cap. 18 | Contorno / Color | Ejemplos en Cap. 18 |
|---|---|---|---|---|---|---|---|
| `normal` | Óvalo vertical liso (diálogo estándar) | `CCVictorySpeech` | `20.3–23.7` → **`30`** | **`100%`** (`1.25×`) | `100%` | Negro `[0,0,0]` | Pág. 8, 9, 10 |
| `pensamiento` | Óvalo liso (susurro cómplice / pensamiento) | `CCVictorySpeech-Italic` | `28.0` → **`32`** | **`102%`** (`1.27×`) | `100%` | Negro `[0,0,0]` | Pág. 8 (*"Tienes razón, Ati..."*) |
| `grito_soft` / `accion_geo` | Globo con líneas cinéticas radiales (combate) | `CCMegaCityDowntown-HvIt` | `31.6–32.9` → **`40`** | **`94%`** (`1.22×`) | `85–100%` | Negro `[0,0,0]` | Pág. 4–5 (mago / Saida) |
| `fuera_de_globo` | Aparte pequeño sin globo cerrado | `CCMegaCityDowntown-BoldItalic` | `21.1` → **`26`** | **`100%`** (`1.32×`) | `100%` | Blanco `3px` | Pág. 12 (4 apartes inf.) |
| `titulo_portada` | Título y subtítulo flotante de capítulo | `CCMegaCityDowntown-HvIt` | `63.8` → **`74`** | **`82%`** (`1.04×`) | `100%` | Blanco `5px`, centro | Pág. 4 (*Capítulo 3...*) |
| `grito` | Globo con picos / estallido / nube festoneada | `BeatDownBB` | `42.1–51.8` → **`54`** | **`92%`** (`1.20×`) | `75–85%` | Negro `[0,0,0]` | Pág. 4 der., 6, 13, 15, 19 |
| `impacto` / `enfasis` | Exclamación fuerte o golpe verbal | `BeatDownBB` | `42.1–45.0` → **`52`** | **`92%`** (`1.20×`) | `75–85%` | Negro `[0,0,0]` | Pág. 5, 13 |
| `narracion` / `cuadro_texto` / `sol` | Óvalo liso de narración dramática, proverbios o voz fría | `BeatDownBB` | `32.9–46.1` → **`46`** | **`90%`** (`1.17×`) | `75–85%` | Negro `[0,0,0]` | Pág. 7, 12, 17, 19, 20 |
| `cancion` / `alegre` / `nube_cute` | Globo ovalado/alargado de canto con `♪` | `BeatDownBB` | `44.7` → **`52`** | **`93%`** (`1.22×`) | `72%` | Negro `[0,0,0]` | Pág. 9–10 (*"Oh, Ginebra..."*) |
| `verguenza` | Globo ondulado/tembloroso (pánico, llanto, culpa) | `DearlyDepartedBB` | `31.7–48.8` → **`48`** | **`95%`** (`1.20×`) | `55–65%` | Negro `[0,0,0]` | Pág. 14, 15, 17 |
| `nerviosismo_soft` / `llamada` | Tartamudeo o susurro tembloroso corto | `DearlyDepartedBB` | `~32–35` → **`40`** | **`96%`** (`1.17×`) | `55–65%` | Negro `[0,0,0]` | Pág. 17 (*¡Hii...!*), 19 (*P-papá...*) |
| `terror_2` | Globo estrecho/alargado de amenaza helada o shock | `DearlyDepartedBB` | `57.8–113.4` → **`68`** | **`104%`** (`1.27–1.33×`) | `50–55%` | Negro `[0,0,0]` | Pág. 18 (mago + *"Sí."*) |
| `terror` / `grito_intenso` / `grito_nervioso` | Globo vertical de pesadilla o alarido extremo (1–2 palabras) | `CCShoutOut-Heavy` | `95–119` → **`120`** (`112`) | **`88%`** (`0.93×`) | `45–50%` | Negro `[0,0,0]` | Pág. 6, 8, 9, 19 (*¡¡PAPÁÁÁ!!*) |
| `puntos` | Globos de solo puntos suspensivos (`...`) | `LaffayetteComicPro` | `20–24` → **`30`** | **`100%`** | `100%` | Negro `[0,0,0]` | Globos de `...` |
| `globo_negro` | Globo negro con texto blanco | `CCVictorySpeech` | `20–24` → **`30`** | **`100%`** | `100%` | Texto blanco `[255,255,255]` | Fondos invertidos |

---

## 2. Análisis de Relación Tamaño / Interlineado (`leading_pct`)

El estudio sobre las fuentes reales reveló por qué cada tipo de globo mantiene una lectura tan equilibrada pese a tener alturas de mayúscula (`capH / pt`) distintas:

1. **Bloque de diálogo limpio (`CCVictorySpeech`, `capH/pt = 0.79`)**
   - Un `leading_pct` de **`100%`–`102%`** equivale visualmente a **`1.25×`–`1.27×`** la altura real de las letras (`capH`), dejando aire limpio entre renglones dentro de óvalos amplios.
2. **Acción geométrica y títulos (`CCMegaCityDowntown-HvIt` / `BoldItalic`, `capH/pt = 0.76`)**
   - En globos de combate (`grito_soft`): **`94%`** (`1.22×` visual), manteniendo bloques compactos y veloces.
   - En títulos flotantes (`titulo_portada`): **`82%`** (`1.04×` visual) para que `CAPÍTULO X` y `PARTE Y` formen una sola masa compacta sobre el fondo dibujado, protegida con contorno blanco de `5px`.
   - En apartes pequeños sin globo (`fuera_de_globo`): **`100%`** (`1.32×` visual) con contorno blanco de `3px` para máxima legibilidad sobre tramas grises.
3. **Pincel dramático y gritos (`BeatDownBB`, `capH/pt = 0.76`)**
   - Trabaja con interlineado cerrado de **`90%`–`93%`** (`1.17×`–`1.22×` visual sobre `capH`). Esa densidad vertical evita que las líneas se separen demasiado en globos altos de *Kazuhiro Fujita* (que suelen ser óvalos estrechos o nubes festoneadas verticales).
4. **Nerviosismo, llanto y terror frío (`DearlyDepartedBB`, `capH/pt = 0.82`)**
   - Al tener `capH/pt` más alto (`0.82`), **`95%`–`96%`** produce una separación visual de **`1.15×`–`1.20×`** sobre `capH` en `verguenza`. En `terror_2` (globos largos de amenaza helada), sube a **`104%`** (`1.27×`–`1.33×` visual) para resaltar el contraste entre letras altas y un trazo tembloroso vertical.
5. **Alaridos extremos (`CCShoutOut-Heavy`, `capH/pt = 0.95`)**
   - Sus glifos ocupan casi el `95%` del cuerpo de punto; por eso **`88%`** (`0.93×` sobre `capH`) apila 2 líneas de grito (`AAAA / AH...`) casi pegadas, replicando el bloque vertical macizo de Cap. 18 pág. 9.

---

## 3. Reglas de Typeo por Forma del Globo y Casing

### 3.1 Casing y comportamiento de cada fuente
- **`CCVictorySpeech`**, **`CCVictorySpeech-Italic`**, **`BeatDownBB`** y **`CCShoutOut-Heavy`**: son **ALL-CAPS nativas**. Escribir `texto_es` en formato oración normal produce automáticamente mayúsculas limpias.
- **`DearlyDepartedBB`**: es **versalita nativa (small-caps)**. Al escribir `texto_es` en formato oración, la inicial y los nombres propios se ven ligeramente más altos que el resto (idéntico a Cap. 18 pág. 14: *"Justo..."*, *"Aunque..."*, *"Porque..."*, *"Sí."*).
- **`CCMegaCityDowntown-HvIt` / `BoldItalic` (ATENCIÓN)**: es **bicameral** (tiene minúsculas reales). Para los estilos `titulo_portada`, `grito_soft`, `accion_geo` y `fuera_de_globo`, escribe `texto_es` **TODO EN MAYÚSCULAS** si deseas igualar el aspecto del Cap. 18 (ya que `ps_worker.jsx` no aplica transformación `AllCaps` automática).

### 3.2 Composición según la geometría del globo
1. **Óvalo vertical liso (diálogo cotidiano):** usar `normal` (`CCVictorySpeech`), activar `perfil_globo` + ajuste en diamante (`ajustar_forma_globo: true`) y dejar márgenes blancos amplios (~15–22% alrededor del texto).
2. **Óvalo liso con carga dramática / proverbio / voz fría:** aunque el borde sea liso, si el texto es narración del pasado, cita con comillas o amenaza fría del villano, usar `narracion` (`BeatDownBB` 46pt, 90%) o `terror_2` (`DearlyDepartedBB` 68pt, 104%).
3. **Globos dobles o conectados:** definir un `seed_globo` (o `poligono_globo_manual`) independiente por cada lóbulo para que cada óvalo forme su propio diamante sin invadir la unión.
4. **Globos de picos / estallido / nube festoneada:** usar `grito` / `impacto` (`BeatDownBB`), llenando bien el corazón del globo sin pisar los picos interiores.
5. **Globos con líneas radiales de acción:** usar `grito_soft` / `accion_geo` (`CCMegaCityDowntown-HvIt`).
6. **Globos ondulados / temblorosos:** usar `verguenza` (`DearlyDepartedBB`), o `nerviosismo_soft` en frases cortas de tartamudeo.
7. **Silabeo en español:** mantener activo el silabeo automático con guion en Photoshop (`SACA-RÁS`, `VENDÉR-SELO`, `CONSUMIEN-DOSE`), igual que en el Cap. 18.
8. **Escala horizontal observada:** en el Cap. 18, Yamireko comprime horizontalmente en Photoshop los globos muy estrechos (`~72–85%` en `BeatDownBB`, `~50–65%` en `DearlyDepartedBB`, `~45–50%` en `CCShoutOut-Heavy`). `ps_worker.jsx` se deja intacto (`100%`), compensando con `base_size_pt`, `perfil_globo` y reducción automática por `bounds`.
9. **Regla estricta de SFX:** **NO** limpiar, borrar ni traducir ningún SFX japonés (`ゴホォッ`, `ドカッ`, `ガラ`, `ダッ`, `ザザザ`, `チュポン`, `ぐぐ`, `ぽん`, `すー`, `コク`, `よじよじ`, `ぎゅ`, `わぁぁ`, `うおお`, `ゴウアアア`, `ドン`, `ほっ`).

---

## 4. Glosario de Personajes y Términos Fijos

### Personajes
| Japonés / Origen | Nombre oficial | Rol y notas de habla |
|---|---|---|
| 拝郷 銀兵衛 / ギン / 寅吉 | **Ginbei Haigou** (**Gin** / **Torakichi**) | Protagonista. Maestro marcial y osteópata de 85 años rejuvenecido a niño de 10 años en *Rakai*. Habla firme y sereno como veterano. |
| 佐伯 兵頭 / ヒョード | **Hyoudou Saeki** (**Hyoudou**) | Rival de 84 años (ex gran maestro de la Asociación Marcial Saeki), rejuvenecido a niño. Tono burlón y despreocupado. |
| サイッダ | **Saida** | Joven del pueblo de los *Tuatha* (incapaz de mentir, envejecimiento lento) y soldado/hechicera. Mantener grafía **`Saida`** (Cap. 18). |
| — | **Ati** | Ex camarera de taberna; acoge a Saida junto con Stec para venderla. Coplas con `cancion`; en pánico usa `verguenza`. |
| — | **Stec** | Marido de Ati; rudo y codicioso, llama *"mocoso"* o *"mina de oro"* a Saida. |
| — | **Anciana vecina (narradora)** | Vecina hechicera que enseñó magia a Saida y relata su historia. |
| — | **Hechicero / Mago del sombrero puntiagudo** | Antagonista esclavista de fuego; habla con calma cruel (`BeatDownBB` / `DearlyDepartedBB`) o tensión de combate (`CCMegaCityDowntown-HvIt`). |
| カティグニス | **Katignis** | Objetivo buscado en la isla por la *Secta del Veneno Sagrado* (Cap. 6 RAW). |
| 二十郎 / 天狗 | **Nijuurou** / **Tengu** | Entidad sobrenatural que arrebata los años de vida a Ginbei y Hyoudou. |
| イラーリア | **Ilaria** | Contramaestre del barco *Frazetta*; pertenece a la tribu guerrera *Zanie*. |
| ジャイ | **Jai** | Muchacho a bordo del *Frazetta*. |
| 炎のジョフリド | **Joffrid de las Llamas** (**Joffrid**) | Hechicero esclavista de fuego (antagonista del Vol. 3); usó a Saida hace ~20 años. |
| ゼナー / ゼノ | **Zenar** / **Zeno** | Comandante de la Guardia del *Gran Ducado de Arkev* y amigo de infancia de Saida. |
| ウォーナ | **Wona** | Niña del pueblo de los *Tuatha* protegida por Saida (quien la llama *«mi ama»* / *«mi señora»*). |
| 琴代 | **Kotoyo** | Difunta esposa de Ginbei (hija del maestro del *Dojo Yamaguchi*); Saeki la llama *«señora Kotoyo»*. |
| タカヤベルネ | **Takayaberne** | *Rey Espíritu del Corte* (`切断の精霊王`), entidad invocada por Saida. |
| ジルザオーナ | **Jilzaona** | Anciana invocadora encapuchada que realiza el rito de la *Tierra de la Eterna Juventud*. |
| 山口先生 | **Maestro Yamaguchi** | Maestro del *Dojo Yamaguchi* (jujutsu clásico y kenpo chino) y padre de Kotoyo. |
| ダーナロス | **Danaros** | Integrante del *Primer Escuadrón Mágico* enviado tras Saida. |
| ティグニス | **Tignis** | Hermano menor de *Katignis*; dragón aliado de Saida. |
| ポーロック | **Porlock** | Sumo sacerdote y hechicero presumido; crea el *Orbe de Piedra Blanca* para animar el mascarón de proa. |

### Términos fijos y títulos
- **golpe en avance** (`追い突き`)
- **golpe de puño recto** (`正拳突き`)
- **mascarón de proa** (`船首像`)
- **masaje tok sen** (`トークセン`)
- **fruto de basha** (`バシャの実`)
- **Frazetta** (`フラゼッ太`)
- **Formato de capítulos:** `Capítulo {arco}: "{titulo_arco}" — Parte {parte}: {subtitulo}` (ej. `Capítulo 3: "La mentira de Saida" / Parte 6: Ati y Stec`).
- **Rakai (`螺界`)**: *Rakai*
- **Tuatha (`トゥアハ`)**: *Tuatha* / *pueblo de los Tuatha* / *hijo de los Tuatha*
- **Secta del Veneno Sagrado (`聖毒派`)**: *Secta del Veneno Sagrado*
- **Cazarrecompensas (`賞金稼ぎ`)**: *cazarrecompensas*
- **Gran Ducado de Arkev (`アーケヴ大公国`)** · **Dojo Yamaguchi (`山口道場`)** · **Tierra de la Eterna Juventud (`常若の国`)**
- **arte mágica (`魔行`)** · **«Sustento Sagrado» (`「聖糧」`)** · **Espada a distancia (`遠当ての剣`)** · **Hekisou Madou / «Muro» (`壁創マドー / 「壁」`)**
- **rito de «Volvamos ya a la Tierra de la Eterna Juventud» (`「帰りなん いざ 常若の国」の儀`)** · **arte de los espíritus (`精霊の術`)**
- **flores de durazno (`桃の花`)**: significado floral *«invencible bajo el cielo»* (`天下無敵`).
- **Sindicato de Esclavistas de Girelmo** / **Comité de Traficantes de Cavos**: mantener exacto.
- **Barco Frazetta (`フラゼッタ号`)** · **Tribu Zanie (`ザニエ`)** · **Asociación Marcial Saeki (`佐伯武道会`)**
- **Cartílago tiroides / nuez de Adán** · **artes mágicas** · **sándwiches de pepino**
- **Orbe de Piedra Blanca (`白石の玉`)** · **Primer Escuadrón Mágico (`魔道第一部隊`)** · **Sello de Autorización (`認可印`)** · **Puerto Beksinski (`ベクシンスキ港`)** · **Dragón Enmascarado (`お面竜`)**

---

## 5. Ejecución en Photoshop (con Config Exclusiva)

```powershell
powershell -ExecutionPolicy Bypass -File "C:\Users\USER\.gemini\antigravity\scratch\manga_auto_ps\Ejecutar-Photoshop.ps1" -Ruta "<RUTA_TRABAJO_SILVER_MOUNTAIN>" -ConfigPath "C:\Users\USER\.gemini\antigravity\scratch\manga_auto_ps\config_silver_mountain.json" -EsperarNuevas
```
