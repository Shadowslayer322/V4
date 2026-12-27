# MANGAIA2: correspondencia con la RAW

Cada region de texto de la RAW conserva un ID, coordenadas y traduccion propios.
Los globos dobles, triples o de mas partes mantienen tantos bloques de texto
como regiones tenga el original, aunque compartan contorno o hablante.

Se puede traducir con el contexto de toda la conversacion, pero el resultado
se devuelve por ID. No concatenar los dialogos, no dividir la traduccion por
la mitad automaticamente y no mover frases de una region a otra.

El typeo crea un cuadro de parrafo por region. Los cuadros de un globo
conectado ocupan territorios separados dentro de su contorno. Una regeneracion
debe conservar todos los IDs y textos originales; si falta una correspondencia,
la pagina requiere correccion antes de ejecutar limpieza o typeo.

Las onomatopeyas fuera de globos se conservan. Las paginas sin dialogo no
necesitan globos artificiales. El relleno generativo se reserva para texto
fuera de globos o sobre fondos dibujados; los globos negros se limpian en negro.

La revision debe comprobar la seleccion real sobre la RAW, no solo que las
cajas sean validas. Incluir columnas completas, caracteres pequenos, puntos,
alargamientos y contornos de letra. El contorno del globo sigue su interior,
sin capturar rayos, cabello, manos ni ilustraciones cercanas. Si la RAW tiene
un corte en el borde, cerrar el contorno de forma conservadora o anotarlo
manualmente; no aceptar una caja de texto como contorno confirmado.

Las especificaciones completas y la version del motor forman parte de la
firma de cada pagina. Cambiar regiones, contornos o clasificacion obliga a
regenerar la pagina antes de entregarla. Las pruebas de cobertura y de dibujo
protegido complementan el cotejo visual; la auditoria geometrica no lo sustituye.

## Puntuacion y limpieza aprendidas en Tomo 3
- Puntuacion: usar comillas rectas `"..."` (nunca `«»`), guion `-` en cortes (nunca `—`) y tilde simple `~` (nunca `~~`).
- Trama gris (screentone/halftone): nunca limpiar con `fondo_globo:"blanco"` (deja parches blancos sobre la trama); usar `fondo_globo:"sin_globo"` / `"transparente"` con relleno generativo y `regiones_texto` ceñidas.
- Pantallas blancas de celular/chat: si el fondo del cuadro es blanco puro, preferir `fondo_globo:"blanco"` + `rect_globo` (pincel blanco) en lugar de relleno generativo, que suele deformar o borrar bordes de UI.
