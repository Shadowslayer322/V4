# monstruo · PSD corregidos del capítulo 2

Usa estos criterios como referencia principal del perfil **`monstruo`**. Se obtuvieron comparando los **32 PSD corregidos** del capítulo 2 (`PSD finales\page_0297.jpeg.psd` – `page_0328.jpeg.psd`, 1115 × 1600 px, 72 ppp) con la RAW y el plan de typeo (`198` capas visibles). El catálogo mantiene `reference_width: 1115`. Consulta las muestras visuales en [muestras_capitulo_02.png](muestras_capitulo_02.png) y la referencia previa del capítulo 1 en [typeo_capitulo_01.md](typeo_capitulo_01.md) para las clases que solo aparecieron allí (`pensamiento`, `cuadro`, `cierre_capitulo`, `rotulo_panel`, `manuscrito`, `titulo_capitulo`).

| Estilo | Uso y muestra | Fuente PostScript | Tamaño @1115 px | Interlineado | Escala H | Caso / Color / Contorno |
| --- | --- | --- | --- | --- | --- | --- |
| `normal` | Diálogo estándar en óvalos blancos (mediana real: 25.3 pt en 129 capas). | `MeanwhileCC` *(resp. `MeanwhileRegular`)* | 27 pt (`min_size_pt: 15`) | 104 % | 103 % | MAYÚSCULAS · `[0, 0, 0]` |
| `dialogo_compacto` | Réplicas pequeñas, susurros o globos densos (p.301, 321). | `MeanwhileCC` *(resp. `MeanwhileRegular`)* | 18 pt (`min_size_pt: 13`) | 108 % | 105 % | MAYÚSCULAS · `[0, 0, 0]` |
| `dialogo_amplio` | Réplicas breves en globos grandes (p.297, 313, 326, 328; mediana real 47.2 pt). | `MeanwhileCC` *(resp. `MeanwhileRegular`)* | 46 pt (`min_size_pt: 28`) | 102 % | 103 % | MAYÚSCULAS · `[0, 0, 0]` |
| `dialogo_italico` | Comentario irónico, chibi o acotación en globo (p.319 `¿NO ES PÉSIMA MINTIENDO...?`). | `MeanwhileCC-Italic` | 22 pt (`min_size_pt: 14`) | 104 % | 103 % | MAYÚSCULAS · `[0, 0, 0]` |
| `pensamiento` | Monólogo interior o pensamiento (Cap. 1, p.23–24). Firma visual gris oscura. | `MeanwhileCC` *(resp. `MeanwhileRegular`)* | 25 pt (`min_size_pt: 16`) | 105 % | 103 % | MAYÚSCULAS · **`[85, 85, 85]`** |
| `nube` | Globo ondulado (p.310, 311, 327; mediana real 28.3 pt). | `MeanwhileCC` *(resp. `MeanwhileRegular`)* | 29 pt (`min_size_pt: 18`) | 104 % | 103 % | MAYÚSCULAS · `[0, 0, 0]` |
| `negro` | Globo negro con tinta blanca. | `MeanwhileCC` *(resp. `MeanwhileRegular`)* | 29 pt (`min_size_pt: 15`) | 104 % | 103 % | MAYÚSCULAS · `[255, 255, 255]` |
| `revelacion_grave` | Revelación seria, fría o solemne (p.304: 39.5 y 57.5 pt). | `DKDisplayPatrol-Regular` *(resp. `CCMarianChurchland-Bold` para `4`/`5`)* | 48 pt (`min_size_pt: 28`) | 80 % | 82 % | MAYÚSCULAS · `[0, 0, 0]` |
| `exterior` | Aparte o comentario marginal manuscrito sobre el dibujo (p.300, 307, 318). | `NeetsHandRegular` *(resp. `MeanwhileCC` para `ü`/`;`)* | 22 pt (`min_size_pt: 14`) | 106 % | 100 % | **Sentence Case** · `[0, 0, 0]`, borde blanco exterior (`outside_white_stroke_at_2000: 6`) |
| `exterior_dialogo` | Diálogo suelto o gritado fuera de globo (Cap. 1, p.12). | `MeanwhileCC` *(resp. `MeanwhileRegular`)* | 21 pt (`min_size_pt: 13`) | 106 % | 103 % | MAYÚSCULAS · `[0, 0, 0]`, borde blanco exterior |
| `enfasis` | Declaración firme o enfática (mediana real 35.9 pt en 19 capas). | `Knewave` | 38 pt (`min_size_pt: 22`) | 105 % | 80 % | MAYÚSCULAS · `[0, 0, 0]` |
| `grito` | Exclamación o grito estándar (mediana real 42.3 pt en 12 capas). | `Knewave` | 46 pt (`min_size_pt: 26`) | 103 % | 62 % | MAYÚSCULAS · `[0, 0, 0]` |
| `grito_condensado` | Grito o revelación vertical de alto impacto (p.305, 323, 324, 325; mediana 80.3 pt). | `Knewave` | 82 pt (`min_size_pt: 42`) | 100 % | 46 % | MAYÚSCULAS · `[0, 0, 0]` |
| `grito_intenso` | Impacto gigante de gran formato (Cap. 1, p.20, 27). | `Knewave` | 112 pt (`min_size_pt: 54`) | 96 % | 52 % | MAYÚSCULAS · `[0, 0, 0]` |
| `exterior_enfasis` | Énfasis fuera de globo (p.305: `EMBARAZO` / `PADRES` en blanco + borde negro 4 px). | `Knewave` | 34 pt (`min_size_pt: 20`) | 104 % | 75 % | MAYÚSCULAS · `[0, 0, 0]`, `stroke_white_px: 4` |
| `rotulo_panel` | Banner o rótulo dentro de viñeta (Cap. 1, p.15). | `Knewave` | 88 pt (`min_size_pt: 42`) | 95 % | 54 % | MAYÚSCULAS · `[0, 0, 0]`, `stroke_white_px: 4` |
| `cuadro` | Cartela narrativa rectangular (Cap. 1, p.3, 5, 11, 23). | `BebasNeue` | 39 pt (`min_size_pt: 22`) | 85 % | 99 % | MAYÚSCULAS · `[0, 0, 0]` |
| `etiqueta` | Etiqueta de comparativa, tabla o cartel narrativo (p.300 `PREJUICIO`, p.310 clínica). | `BebasNeue` | 30 pt (`min_size_pt: 16`) | 86 % | 98 % | MAYÚSCULAS · `[0, 0, 0]` |
| `exterior_narracion` | Narración suelta fuera de globo (p.310, 319). | `BebasNeue` | 26 pt (`min_size_pt: 16`) | 88 % | 98 % | MAYÚSCULAS · `[0, 0, 0]`, `stroke_white_px: 4` |
| `cierre_capitulo` | Frase editorial de cierre (Cap. 1, p.36). | `HotPotatoRegular` | 63 pt (`min_size_pt: 32`) | 92 % | 100 % | MAYÚSCULAS · `[0, 0, 0]`, `stroke_white_px: 4` |
| `manuscrito` | Anotaciones manuscritas dentro de formularios o carteles (Cap. 1, p.18, 36). | `ClaireHand-Bold` *(resp. `CCDearDiary-Totally`, `MeanwhileCC`)* | 22 pt (`min_size_pt: 13`) | 108 % | 95 % | MAYÚSCULAS · `[0, 0, 0]` |
| `titulo_capitulo` | Titular de portada a color (Cap. 1, p.4). | `BebasNeue` | 95 pt (`min_size_pt: 36`) | 92 % | 80 % | MAYÚSCULAS · `[255, 130, 80]`, `stroke_black_px: 4` |
| `titulo_capitulo_bn` | Título de capítulo en un solo renglón al pie de portada B/N (p.298). | `BebasNeue` | 69 pt (`min_size_pt: 36`) | 88 % | 98 % | MAYÚSCULAS · `[0, 0, 0]`, `stroke_white_px: 4`, `force_horizontal: true` |

## Limpieza y decisiones editoriales

- **Añadidos editoriales de revista (`REX`)**: marcar siempre con **`role: "editorial"`** (limpiar **sin traducir ni typear**):
  - Franjas verticales `◆...` de apertura y cierre (ej. `p.297 ◆自見がいたその場所にあったのは——。`, `p.328 ◆とんでもない爆弾発言が飛び出した…!?`).
  - Reclamos promocionales de tomos (`1~16巻発売中`), frases promocionales de portada (`p.298`), crédito del autor (`英貴`) y pies editoriales `REX X月号(発売日)に続く`.
- **Portada B/N (`p.298`)**: limpiar el logo japonés (`2年A組のモンスター`) para colocar encima el logotipo en español (**`EL MONSTRUO DE LA CLASE 2-A`**), y dejar el título de capítulo en un solo renglón centrado abajo con `titulo_capitulo_bn` (`CAPÍTULO 2: SENSEI, ¿ACASO CON UNA ALUMNA...?`).
- **Halo/contorno blanco en globos semitransparentes o sobre trama**: cuando el texto cruce dibujo, cabello o trama (`p.299`, `p.303`, `p.304`, `p.305`, `p.308`, `p.311`, `p.314`, `p.322`), aplicar **`OuterGlow` blanco de 5 px (choke/spread 100 %)** o **`Stroke` blanco de 3–5 px** para garantizar contraste limpio. En texto blanco sobre negro (`p.305 EMBARAZO` / `PADRES`), usar trazo negro exterior de 4 px.
- **Separación de globos dobles/compuestos**: revisar con rigor globos de dos frases o dos lóbulos (`p.300 texto_0003`, `p.316 texto_0025_c`, `p.319 texto_0001` y `texto_0002_d`) y micro-globos en bordes (`p.319 ah-`).
- **Cortes tras guion en honoríficos**: en óvalos estrechos, dividir tras el guion (`JIMI-\nSENSEI`, `YAMAFUJI-\nSAN`, `JIMI-\nSEN`) para aprovechar el ancho útil y mantener el tamaño grande.
- **Reglas de idioma y símbolos**:
  - Solo `exterior` (`NeetsHandRegular`) va en **Sentence Case** (`uppercase: false`); los otros 22 estilos van en **MAYÚSCULAS**.
  - Evitar `'«»'` en `MeanwhileCC` (usar comillas rectas `"`).
  - En `revelacion_grave`, `DKDisplayPatrol-Regular` no contiene `4`, `5` ni `…`; el respaldo `CCMarianChurchland-Bold` cubre dígitos y `typeo_previo.py` sustituye `…` por `...`.
  - Glosario confirmado intacto en los PSD del Cap. 2: **`SUEZONO`** (`季園`, furigana `すえぞの`), **`JIMI-SEN`** (`自見先`), **`YAMAFUJI SHION`** (`山藤紫苑`), **`TENJIKU-SENSEI`** (`天竺先生`), **`TSUKISHITA-SAN`** (`月下さん`), **`PAPA-KATSU`** (`パパ活`), **`ERIKA`**, **`TSUBAKI`**, **`LENGUA`** (`現国`).
- **Preservar SFX y signos**: mantener intactas onomatopeyas dibujadas, globos de solo puntuación (`……`, `…？`, `!?`) y carteles de fondo no narrativos (pizarrón, placa `2-A`, fachada en plano general).
